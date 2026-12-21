// Checks for the frame player (issue #23), against the test frames from scripts/test-frames.mjs,
// which tests/global-setup.mjs makes before the checks. The player names the image it last drew in
// the scene's data-frame, relative to the manifest; these checks record every name it draws.

import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];

const still = (id) => new RegExp(`^stills/\\d+/${id}\\.svg$`);
// At rest at a stop: its still, or a frame of its loop (#61) at E and F.
const rest = (id) => new RegExp(`^(stills/\\d+/${id}\\.svg|loops/\\d+/${id}/\\d+\\.svg)$`);

// Records every value of the scene's data-frame and data-rest from the start, in order. The values
// come from each change's old value where several changes arrive together, so none is missed. Each
// entry also holds the number of animation frames the browser had run by then, and the time. The
// log has the keys pressed too, as 'keydown'.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.__log = [];
    window.__ticks = 0;
    const tick = () => {
      window.__ticks += 1;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    window.addEventListener('keydown', () => window.__log.push(['keydown', null, window.__ticks, performance.now()]), {
      capture: true,
    });
    document.addEventListener('DOMContentLoaded', () => {
      const scene = document.querySelector('.scene');
      new MutationObserver((records) => {
        records.forEach((record, i) => {
          const name = record.attributeName;
          const later = records.slice(i + 1).find((r) => r.attributeName === name);
          window.__log.push([name, later ? later.oldValue : scene.getAttribute(name), window.__ticks, performance.now()]);
        });
      }).observe(scene, {
        attributes: true,
        attributeFilter: ['data-frame', 'data-rest'],
        attributeOldValue: true,
      });
    });
  });
});

const log = (page) => page.evaluate(() => window.__log);
// The images drawn, by name, and undefined where data-frame was removed.
const drawn = async (page) => (await log(page)).filter(([name]) => name === 'data-frame').map(([, v]) => v ?? undefined);
// The values data-rest took from the first time the camera left a stop, with repeats dropped: null
// while it rests nowhere. (Before that the player may set the stop it rests at again, as a better
// image loads.)
const rests = async (page) => {
  const values = (await log(page)).filter(([name]) => name === 'data-rest').map(([, v]) => v);
  const left = values.indexOf(null);
  return left < 0 ? [] : values.slice(left).filter((v, i, all) => i === 0 || v !== all[i - 1]);
};
const forget = (page) => page.evaluate(() => (window.__log = []));
// Forgets as the page receives the next key, before it acts on it. During a move the player can draw
// more frames between forget() and the key.
const forgetAtKey = (page) =>
  page.evaluate(() => {
    window.addEventListener('keydown', () => (window.__log = []), { capture: true, once: true });
  });
const frame = (page) => page.locator('.scene').getAttribute('data-frame');
const expectStill = (page, id, timeout = 5000) => expect.poll(() => frame(page), { timeout }).toMatch(still(id));
const expectRest = (page, id) => expect.poll(() => frame(page), { timeout: 5000 }).toMatch(rest(id));

// The frame numbers drawn from one move, in the order drawn.
const numbers = (names, move) =>
  names
    .map((name) => name?.match(new RegExp(`^moves/\\d+/${move}/(\\d+)\\.svg$`)))
    .filter(Boolean)
    .map((m) => Number(m[1]));

const ascending = (list) => list.every((n, i) => i === 0 || n >= list[i - 1]);
const descending = (list) => list.every((n, i) => i === 0 || n <= list[i - 1]);

// The log's entries for the camera leaving its stop (data-rest cleared, the first time since
// forget()) and for its arrival at stop `to` after that.
async function span(page, to) {
  const entries = (await log(page)).filter(([name]) => name === 'data-rest');
  const left = entries.findIndex(([, v]) => v === null);
  const arrived = entries.findIndex(([, v], i) => i > left && v === String(stops.indexOf(to)));
  return { left: entries[left], arrived: entries[arrived] };
}

// Checks that since forget() the scene went to stop `to` by the camera move `move`, and not by a
// cross-fade or a jump; `order` is ascending for its frames played forwards, descending backwards.
// The player clears data-rest as a move or a cross-fade starts and sets it when the scene settles,
// where a jump settles at once; a cross-fade draws a fade: frame at its first animation frame,
// however slow the browser. So one move is data-rest cleared once and then set to `to`, with no
// fade: frame, and the frames drawn all the move's and in its order.
// A move is paced by the clock, so a slow browser drops its frames (#138): with one long stall it
// draws none, and in the few frames it draws a frame may not have loaded yet. So the frames it
// must draw follow the animation frames the browser ran during the move, not a frame rate: none
// on a slow browser, and three of them once it ran thirty, by when the move's 960 ms have gone at
// least a quarter of the way even at 120 frames a second (`most` lowers that for a move made to
// last longer).
const least = (ticks, most = 3) => (ticks >= 30 ? most : 0);

async function expectMove(page, move, to, order, most = 3) {
  // Polled: the move's last frame can be the still of `to`, drawn before the scene settles.
  await expect.poll(() => rests(page)).toEqual([null, String(stops.indexOf(to))]);
  const names = await drawn(page);
  expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
  const played = numbers(names, move);
  expect(names.filter((name) => name?.startsWith('moves/'))).toHaveLength(played.length);
  expect(order(played)).toBe(true);
  const { left, arrived } = await span(page, to);
  const ticks = arrived[2] - left[2];
  expect(new Set(played).size, `${move} in ${ticks} animation frames`).toBeGreaterThanOrEqual(least(ticks, most));
}

// Makes the named moves in the manifest last a minute, so a test can act during one however slowly
// the browser draws.
const slowMoves = (page, names) =>
  page.route('**/frames/manifest.json', async (route) => {
    const response = await route.fetch();
    const manifest = await response.json();
    for (const move of manifest.moves) if (names.some((name) => move.src.includes(`/${name}/`))) move.ms = 60000;
    await route.fulfill({ response, json: manifest });
  });

test.describe('without reduced motion', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'no-preference' });
  });

  test('shows the first stop\'s still on arrival, drawn on the canvas', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    const painted = await page.evaluate(() => {
      const canvas = document.querySelector('.scene canvas');
      const pixel = canvas.getContext('2d').getImageData(canvas.width / 2, 2, 1, 1).data;
      return pixel[3];
    });
    expect(painted).toBe(255);
  });

  test('shows the still of the stop a link arrives at, with no move', async ({ page }) => {
    await page.goto('/#engines');
    await expectRest(page, 'engines');
    expect((await drawn(page)).filter((name) => name?.startsWith('moves/'))).toEqual([]);
  });

  test('plays the move to the next stop, then shows its still', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'structure');
    await expectMove(page, 'drawing-structure', 'structure', ascending);
  });

  test('ends a move on time when the browser draws few frames a second', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    // From here every animation frame costs 400 ms of main-thread work: a browser drawing about two
    // frames a second, as CI's WebKit sometimes does (#138).
    await page.evaluate(() => {
      const tick = () => {
        const end = performance.now() + 400;
        while (performance.now() < end);
        requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
    // The animation frames from the key to the still of B, counted in the page, and the time.
    await page.evaluate((pattern) => {
      const scene = document.querySelector('.scene');
      window.addEventListener('keydown', () => (window.__key = [window.__ticks, performance.now()]), {
        capture: true,
        once: true,
      });
      new MutationObserver(() => {
        if (window.__took === undefined && new RegExp(pattern).test(scene.dataset.frame)) {
          window.__took = [window.__ticks - window.__key[0], performance.now() - window.__key[1]];
        }
      }).observe(scene, { attributes: true, attributeFilter: ['data-frame'] });
    }, still('structure').source);
    await page.keyboard.press('ArrowDown');
    // Until B's still, or until the move has had eight frames without it.
    let result;
    await expect
      .poll(async () => {
        result = await page.evaluate(() => {
          const ticks = window.__ticks - window.__key[0];
          return window.__took ?? (ticks >= 8 ? [ticks, undefined] : undefined);
        });
        return result;
      })
      .toBeDefined();
    const [ticks, took] = result;
    console.log(`move on a slow main thread: ${ticks} animation frames, ${took === undefined ? 'no still of B yet' : `${Math.round(took)} ms`}`);
    // The move is 960 ms. Paced by frames, at most 100 ms of it a frame, it needs ten frames or
    // more, however fast or slow the machine. Paced by the clock it ends at the first frame after
    // its 960 ms, and every frame here takes 400 ms or more: four frames, five as counted, at most,
    // and fewer the slower the browser or the longer a stall. Counted, not timed, so slowness
    // cannot fail it.
    expect(ticks).toBeLessThan(8);
  });

  test('plays the same move backwards to the stop before', async ({ page }) => {
    await page.goto('/#structure');
    await expectStill(page, 'structure');
    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'drawing');
    await expectMove(page, 'drawing-structure', 'drawing', descending);
  });

  test('takes off forwards, and comes back along the runway by a move of its own', async ({ page }) => {
    await page.goto('/#complete');
    await expectRest(page, 'complete');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'contact');
    await expectMove(page, 'takeoff', 'contact', ascending);

    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectRest(page, 'complete');
    await expectMove(page, 'return', 'complete', ascending);
  });

  test('cross-fades on a jump with End, Home or the revision table', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    const jumps = [
      [() => page.keyboard.press('End'), 'contact'],
      [() => page.keyboard.press('Home'), 'drawing'],
      [() => page.getByRole('navigation', { name: 'Stages' }).getByRole('link').nth(3).click(), 'skin'],
    ];
    for (const [jump, id] of jumps) {
      await forget(page);
      await jump();
      await expectStill(page, id);
      const names = await drawn(page);
      expect(names.some((name) => name === `fade:${names.at(-1)}`)).toBe(true);
      expect(names.filter((name) => name?.startsWith('moves/'))).toEqual([]);
    }
  });

  test('goes on to the newest stop, one stop further, by the next move', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await page.keyboard.press('ArrowDown');
    // Two moves, one after the other: about 2 s, and each ends at the first frame after its 960 ms,
    // so at one frame a second, as CI's WebKit can draw, they take about 4 s before the checks'
    // round trips to the busy page.
    await expectStill(page, 'systems', 10000);
    // At rest at B between them, however briefly, and no cross-fade.
    await expect.poll(() => rests(page)).toEqual([null, '1', null, '2']);
    const names = await drawn(page);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
    const first = names.findLastIndex((name) => /^moves\/\d+\/drawing-structure\//.test(name ?? ''));
    const second = names.findIndex((name) => /^moves\/\d+\/structure-systems\//.test(name ?? ''));
    if (first >= 0 && second >= 0) expect(first).toBeLessThan(second);
    expect(ascending(numbers(names, 'drawing-structure'))).toBe(true);
    expect(ascending(numbers(names, 'structure-systems'))).toBe(true);
    // Each move drew its frames as expectMove() requires, for the animation frames it ran.
    const entries = (await log(page)).filter(([name]) => name === 'data-rest');
    const at = (value, after) => entries.findIndex(([, v], i) => i > after && v === value);
    const left1 = at(null, -1);
    const arrived1 = at('1', left1);
    const left2 = at(null, arrived1);
    const arrived2 = at('2', left2);
    for (const [move, from, to] of [
      ['drawing-structure', left1, arrived1],
      ['structure-systems', left2, arrived2],
    ]) {
      const ticks = entries[to][2] - entries[from][2];
      expect(new Set(numbers(names, move)).size, `${move} in ${ticks} animation frames`).toBeGreaterThanOrEqual(least(ticks));
    }
  });

  test('turns a move back when the visitor goes back during it', async ({ page }) => {
    // A minute's move, so the key comes during it however slowly the browser draws. The way back
    // takes as long as the way there had taken.
    await slowMoves(page, ['drawing-structure']);
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    // Not asked of the page, which on a slow browser would make the way there, and so the way
    // back, a round trip longer: the move started as the page took the key.
    await page.waitForTimeout(300);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'drawing');
    // Only the move's first frames: a minute's move went less than half way, and came back.
    await expectMove(page, 'drawing-structure', 'drawing', (list) => list.every((n) => n <= 6), 1);
    expect((await drawn(page)).some((name) => still('structure').test(name))).toBe(false);
    // Played backwards, paced by the clock, the way back takes as long as the way there had taken:
    // 300 ms or more. A jump back would settle at once. The way there can lose part of the frame it
    // starts in, where the frame's time is before the key's.
    const { left, arrived } = await span(page, 'drawing');
    const keyAt = (await log(page)).filter(([name]) => name === 'keydown').at(-1)[3];
    const there = keyAt - left[3];
    const back = arrived[3] - keyAt;
    console.log(`turned back: ${Math.round(there)} ms there, ${Math.round(back)} ms back`);
    expect(back).toBeGreaterThan(0.8 * there);
  });

  test('does not play the takeoff backwards when the visitor goes back during it', async ({ page }) => {
    // A minute's takeoff, so the key comes during it however slowly the browser draws.
    await slowMoves(page, ['takeoff']);
    await page.goto('/#complete');
    await expectRest(page, 'complete');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expect(page.locator('.scene')).not.toHaveAttribute('data-rest', /./);
    await page.waitForTimeout(300);
    await forgetAtKey(page);
    await page.keyboard.press('ArrowUp');
    // Until the scene settles at F again: the takeoff may not have drawn a frame yet, so F's still
    // can be on screen before the cross-fade has drawn anything.
    await expect.poll(async () => (await log(page)).some(([name, v]) => name === 'data-rest' && v === '5')).toBe(true);
    await expectRest(page, 'complete');
    const names = await drawn(page);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(true);
    expect(numbers(names, 'takeoff')).toEqual([]);
  });

  test('keeps the dimension lines back until the camera rests', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    const scene = page.locator('.scene');
    await expect(scene).toHaveAttribute('data-player', '');
    await expect(scene).toHaveAttribute('data-rest', '0');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expect(scene).toHaveAttribute('data-stage', '1');
    await expectStill(page, 'structure');
    await expect(scene).toHaveAttribute('data-rest', '1');
    // Moving, the camera rested nowhere, so neither stop's lines showed: data-rest was cleared
    // for every frame of the move that was drawn.
    await expectMove(page, 'drawing-structure', 'structure', ascending);
    let rest = '0';
    for (const [name, value] of await log(page)) {
      if (name === 'data-rest') rest = value;
      else if (value?.startsWith('moves/')) expect(rest).toBeNull();
    }
  });

  test('picks the smallest tier at least as wide as the frame is shown', async ({ page }) => {
    for (const viewport of [
      { width: 1280, height: 720 },
      { width: 2560, height: 1440 },
    ]) {
      await page.setViewportSize(viewport);
      // Not the first stop, whose still the browser picks from the HTML's srcset (#24).
      await page.goto('/#skin');
      await expectStill(page, 'skin');
      const wanted = await page.evaluate(() => {
        const { width, height } = document.querySelector('.scene').getBoundingClientRect();
        const shown = Math.max(Math.round(width * devicePixelRatio), Math.round(height * devicePixelRatio) * 1.44);
        return [1280, 1920, 2560].find((w) => w >= shown) ?? 2560;
      });
      await expect.poll(() => frame(page)).toBe(`stills/${wanted}/skin.svg`);
    }
  });
});

// A navigator.connection of the given values, before the page's scripts run, in every browser.
const withConnection = (page, values) =>
  page.addInitScript((values) => {
    const connection = Object.assign(new EventTarget(), values);
    Object.defineProperty(Navigator.prototype, 'connection', { configurable: true, get: () => connection });
  }, values);

// Records the URLs of the frames the page asks for, by kind: moves/ or loops/.
const askedFor = (page, kind) => {
  const asked = [];
  page.on('request', (request) => {
    if (request.url().includes(`/frames/${kind}/`)) asked.push(request.url());
  });
  return asked;
};

// Steps through stops by keyboard and checks that each is reached by a cross-fade or at once, with
// no move frame drawn.
async function expectStillsOnly(page) {
  await page.goto('/');
  await expectStill(page, 'drawing');
  for (const [key, id] of [
    ['ArrowDown', 'structure'],
    ['ArrowDown', 'systems'],
    ['End', 'contact'],
    ['ArrowUp', 'complete'],
  ]) {
    await page.keyboard.press(key);
    await expectRest(page, id);
  }
  // Give the player time to load anything more it wants.
  await page.waitForTimeout(500);
  expect((await drawn(page)).filter((name) => name && /^moves\//.test(name))).toEqual([]);
}

test.describe('on a phone, a slow connection and when saving data', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'no-preference' });
  });

  // The phone view (#39) plays the moves like any other screen (Robert, 2026-12-21).
  for (const viewport of [{ width: 390, height: 844 }, { width: 844, height: 390 }]) {
    test(`plays the moves on a phone, at ${viewport.width}x${viewport.height}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.goto('/');
      await expectStill(page, 'drawing');
      await forget(page);
      await page.keyboard.press('ArrowDown');
      await expectStill(page, 'structure');
      await expectMove(page, 'drawing-structure', 'structure', ascending);
      await expect(page.locator('.scene')).not.toHaveAttribute('data-stills');
    });
  }

  test('plays the moves on a fast connection the browser describes', async ({ page }) => {
    await withConnection(page, { saveData: false, effectiveType: '4g', downlink: 10 });
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'structure');
    await expectMove(page, 'drawing-structure', 'structure', ascending);
  });

  test('cross-fades between stills with Save-Data, and asks for no move or loop frame', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await withConnection(page, { saveData: true, effectiveType: '4g', downlink: 10 });
    const moves = askedFor(page, 'moves');
    const loops = askedFor(page, 'loops');
    await expectStillsOnly(page);
    await expect(page.locator('.scene')).toHaveAttribute('data-stills', 'save-data');
    // At F, a stop with a loop: the still, and no Pause button.
    await expect(page.locator('.loop-toggle')).toBeHidden();
    expect(moves).toEqual([]);
    expect(loops).toEqual([]);
  });

  test('cross-fades between stills with prefers-reduced-data', async ({ page }) => {
    await page.addInitScript(() => {
      const real = window.matchMedia.bind(window);
      window.matchMedia = (query) => {
        if (!query.includes('prefers-reduced-data')) return real(query);
        const list = Object.assign(new EventTarget(), { matches: true, media: query });
        list.addListener = () => {};
        list.removeListener = () => {};
        return list;
      };
    });
    const moves = askedFor(page, 'moves');
    await expectStillsOnly(page);
    await expect(page.locator('.scene')).toHaveAttribute('data-stills', 'save-data');
    expect(moves).toEqual([]);
  });

  for (const values of [{ effectiveType: '2g', downlink: 0.2 }, { effectiveType: '4g', downlink: 0.5 }]) {
    test(`cross-fades between stills on a connection the browser calls slow (${values.effectiveType}, ${values.downlink} Mbps), and still plays the loops`, async ({ page }) => {
      await withConnection(page, { saveData: false, ...values });
      const moves = askedFor(page, 'moves');
      const loops = askedFor(page, 'loops');
      await expectStillsOnly(page);
      await expect(page.locator('.scene')).toHaveAttribute('data-stills', 'slow');
      expect(moves).toEqual([]);
      await expect.poll(() => loops.length).toBeGreaterThan(0);
      await expect(page.locator('.loop-toggle')).toBeVisible();
    });
  }

  test('stops playing and loading the moves when their frames arrive slowly', async ({ page }) => {
    // Every move frame takes 4 s, so six at a time come at 1.5 a second, under the 2 a second the
    // player wants: it judges after 6 s.
    await page.route('**/frames/moves/**', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 4000));
      await route.continue().catch(() => {});
    });
    const moves = askedFor(page, 'moves');
    await page.goto('/');
    await expectStill(page, 'drawing');
    await expect(page.locator('.scene')).toHaveAttribute('data-stills', 'slow', { timeout: 10000 });
    const asked = moves.length;
    expect(asked).toBeGreaterThan(0);
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'structure');
    const names = await drawn(page);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(true);
    expect(names.filter((name) => name?.startsWith('moves/'))).toEqual([]);
    await page.waitForTimeout(500);
    expect(moves.length).toBe(asked);
  });
});

test.describe('with reduced motion', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
  });

  test('shows stills only, and never asks for a move\'s frames', async ({ page }) => {
    const asked = [];
    page.on('request', (request) => {
      if (request.url().includes('/frames/moves/')) asked.push(request.url());
    });
    await page.goto('/');
    await expectStill(page, 'drawing');
    const keys = [
      ['ArrowDown', 'structure'],
      ['End', 'contact'],
      ['ArrowUp', 'complete'],
      ['ArrowDown', 'contact'],
      ['Home', 'drawing'],
    ];
    for (const [key, id] of keys) {
      await page.keyboard.press(key);
      await expect.poll(() => frame(page), { timeout: 1000 }).toMatch(still(id));
    }
    expect((await drawn(page)).filter((name) => !still('\\w+').test(name))).toEqual([]);
    expect(asked).toEqual([]);
  });
});

test.describe('with no manifest', () => {
  test('leaves the scene box empty, and the page works as before', async ({ page }) => {
    await page.route('**/frames/manifest.json', (route) => route.fulfill({ status: 404, body: 'Not found' }));
    await page.goto('/');
    await expect(page.locator('main p').first()).toBeVisible();
    await page.keyboard.press('ArrowDown');
    await expect
      .poll(() => page.evaluate(() => Math.abs(document.querySelector('#structure').getBoundingClientRect().top) < 1))
      .toBe(true);
    await expect(page.getByRole('navigation', { name: 'Stages' }).getByRole('link').nth(1)).toHaveAttribute('aria-current', 'step');
    await expect(page.locator('.scene canvas')).toHaveCount(0);
    expect(await frame(page)).toBeNull();
  });

  test('ignores a manifest it cannot read', async ({ page }) => {
    await page.route('**/frames/manifest.json', (route) => route.fulfill({ status: 200, contentType: 'application/json', body: '{"format": 99}' }));
    await page.goto('/');
    await page.keyboard.press('ArrowDown');
    await expect(page.locator('.scene canvas')).toHaveCount(0);
  });
});

test.describe('with a stop missing from the manifest', () => {
  test('leaves the box empty at that stop rather than show another', async ({ page }) => {
    await page.route('**/frames/manifest.json', async (route) => {
      const response = await route.fetch();
      const manifest = await response.json();
      delete manifest.stills.skin;
      await route.fulfill({ response, json: manifest });
    });
    await page.goto('/#systems');
    await expectStill(page, 'systems');
    await page.getByRole('navigation', { name: 'Stages' }).getByRole('link').nth(3).click();
    await expect.poll(() => frame(page)).toBeNull();
    await page.getByRole('navigation', { name: 'Stages' }).getByRole('link').nth(0).click();
    await expectStill(page, 'drawing');
  });
});

test('every stop has a still in the test manifest', async ({ request }) => {
  const manifest = await (await request.get('/frames/manifest.json')).json();
  expect(Object.keys(manifest.stills)).toEqual(stops);
});

// ---------- Engine-running loops at E and F (#61) ----------

// The frame numbers drawn from a stop's loop, in the order drawn.
const loopNumbers = (names, stop) =>
  names
    .map((name) => name?.match(new RegExp(`^loops/\\d+/${stop}/(\\d+)\\.svg$`)))
    .filter(Boolean)
    .map((m) => Number(m[1]));

const toggle = (page) => page.locator('.scene .loop-toggle');
const looped = (page, stop) => expect.poll(async () => loopNumbers(await drawn(page), stop).length, { timeout: 5000 }).toBeGreaterThan(2);

// Gives the Pause button focus by Tab, as a visitor would: it comes next after the revision
// table. WebKit on macOS does not tab to buttons by default, so there it is focused directly.
async function tabToToggle(page, browserName) {
  if (browserName === 'webkit') {
    await toggle(page).focus();
    return;
  }
  await page.locator('.rev a').last().focus();
  await page.keyboard.press('Tab');
  await expect(toggle(page)).toBeFocused();
}

test.describe('engine loops', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'no-preference' });
  });

  test('plays the loop at E and at F over and over while resting there, at the still tier', async ({ page }) => {
    for (const stop of ['engines', 'complete']) {
      await page.goto(`/#${stop}`);
      await expect
        .poll(async () => {
          const n = loopNumbers(await drawn(page), stop);
          // Wrapped round: frame 1 drawn after the last.
          return n.some((x, i) => x === 1 && n[i - 1] === 8);
        }, { timeout: 5000 })
        .toBe(true);
      const names = (await drawn(page)).filter(Boolean);
      const stillTier = names.find((name) => still(stop).test(name))?.split('/')[1];
      const loopTiers = new Set(names.filter((name) => name.startsWith('loops/')).map((name) => name.split('/')[1]));
      expect([...loopTiers]).toEqual([stillTier]);
      await expect(page.locator('.scene')).toHaveAttribute('data-rest', String(stops.indexOf(stop)));
    }
  });

  test('waits for the stop\'s still before playing its loop, however soon the loop\'s frames load', async ({ page }) => {
    await page.route('**/frames/stills/*/engines.svg', () => {});
    const loops = [];
    page.on('requestfinished', (request) => {
      if (/\/frames\/loops\/\d+\/engines\//.test(request.url())) loops.push(request.url());
    });
    await page.goto('/#engines', { waitUntil: 'domcontentloaded' });  // the held still holds up load
    await expect(page.locator('.scene')).toHaveAttribute('data-rest', String(stops.indexOf('engines')));
    await expect.poll(() => loops.length, { timeout: 10000 }).toBe(8);
    await page.waitForTimeout(300);
    expect(loopNumbers(await drawn(page), 'engines')).toEqual([]);
  });

  for (const colorScheme of ['light', 'dark']) {
    test(`passes axe with the Pause button showing (${colorScheme})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme });
      await page.goto('/#engines');
      await expect(toggle(page)).toBeVisible();
      const results = await new AxeBuilder({ page }).analyze();
      expect(results.violations).toEqual([]);
    });
  }

  test('shows the Pause button only at E and F', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    for (const [i, id] of stops.entries()) {
      if (i > 0) await page.keyboard.press('ArrowDown');
      await expect(page.locator('.scene')).toHaveAttribute('data-stage', String(i));
      if (id === 'engines' || id === 'complete') await expect(toggle(page)).toBeVisible();
      else await expect(toggle(page)).toBeHidden();
    }
  });

  test('pauses on the still and plays again by keyboard, with a visible focus outline', async ({ page, browserName }) => {
    await page.goto('/#engines');
    await looped(page, 'engines');
    await tabToToggle(page, browserName);
    expect(await toggle(page).evaluate((el) => getComputedStyle(el).outlineStyle)).not.toBe('none');
    await expect(toggle(page)).toHaveAccessibleName('Pause the engines');

    await page.keyboard.press('Enter');
    await expectStill(page, 'engines');
    await expect(toggle(page)).toHaveText('Play');
    await expect(toggle(page)).toHaveAccessibleName('Play the engines');
    await forget(page);
    await page.waitForTimeout(1000);
    expect(loopNumbers(await drawn(page), 'engines')).toEqual([]);

    await page.keyboard.press(' ');
    await looped(page, 'engines');
    await expect(toggle(page)).toHaveText('Pause');
    // Space pressed the button and did not move the page.
    await expect(page.locator('.scene')).toHaveAttribute('data-stage', '4');
  });

  test('stays paused at F after pausing at E; the arrow keys still move, taking focus to the stop', async ({ page, browserName }) => {
    await page.goto('/#engines');
    await looped(page, 'engines');
    await tabToToggle(page, browserName);
    await page.keyboard.press('Enter');
    await expectStill(page, 'engines');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'complete');
    await expect(page.locator('#complete')).toBeFocused();
    await expectMove(page, 'engines-complete', 'complete', ascending);
    await page.waitForTimeout(1000);
    expect(loopNumbers(await drawn(page), 'complete')).toEqual([]);
    await expect(toggle(page)).toHaveText('Play');
  });

  test('takes focus to the stop when the visitor scrolls away from the button\'s stops', async ({ page, browserName }) => {
    await page.goto('/#complete');
    await looped(page, 'complete');
    await tabToToggle(page, browserName);
    await page.locator('#contact').scrollIntoViewIfNeeded();
    await page.mouse.wheel(0, 10);
    await expect(toggle(page)).toBeHidden();
    await expect(page.locator('#contact')).toBeFocused();
  });

  test('leaves a loop by the move to a neighbour, and by a cross-fade on a jump', async ({ page }) => {
    await page.goto('/#engines');
    await looped(page, 'engines');
    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'skin');
    await expectMove(page, 'skin-engines', 'skin', descending);

    await page.keyboard.press('ArrowDown');
    await looped(page, 'engines');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectRest(page, 'complete');
    await expectMove(page, 'engines-complete', 'complete', ascending);

    await looped(page, 'complete');
    await forget(page);
    await page.keyboard.press('Home');
    await expectStill(page, 'drawing');
    const names = await drawn(page);
    expect(names.some((name) => name === `fade:${names.at(-1)}`)).toBe(true);
    expect(names.filter((name) => name?.startsWith('moves/'))).toEqual([]);
  });

  test('stops on the still and hides the button when reduced motion is turned on', async ({ page }) => {
    await page.goto('/#engines');
    await looped(page, 'engines');
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await expectStill(page, 'engines');
    await expect(toggle(page)).toBeHidden();
    await forget(page);
    await page.waitForTimeout(1000);
    expect(loopNumbers(await drawn(page), 'engines')).toEqual([]);
  });
});

test.describe('engine loops with reduced motion', () => {
  test.beforeEach(async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
  });

  test('shows the stills at E and F, with no button, and never asks for a loop frame', async ({ page }) => {
    const asked = [];
    page.on('request', (request) => {
      if (request.url().includes('/frames/loops/')) asked.push(request.url());
    });
    await page.goto('/#engines');
    await expectStill(page, 'engines');
    await expect(toggle(page)).toBeHidden();
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'complete');
    await expect(toggle(page)).toBeHidden();
    await page.waitForTimeout(1000);
    expect((await drawn(page)).filter((name) => name && !still('\\w+').test(name))).toEqual([]);
    expect(asked).toEqual([]);
  });
});
