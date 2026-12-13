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
// come from each change's old value where several changes arrive together, so none is missed.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.__log = [];
    document.addEventListener('DOMContentLoaded', () => {
      const scene = document.querySelector('.scene');
      new MutationObserver((records) => {
        records.forEach((record, i) => {
          const name = record.attributeName;
          const later = records.slice(i + 1).find((r) => r.attributeName === name);
          window.__log.push([name, later ? later.oldValue : scene.getAttribute(name)]);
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
// Up and then down: a move turned back.
const turned = (list) => {
  const top = list.indexOf(Math.max(...list));
  return ascending(list.slice(0, top + 1)) && descending(list.slice(top));
};

// Checks that since forget() the scene went to stop `to` by the camera move `move`, and not by a
// cross-fade or a jump; `order` is ascending for its frames played forwards, descending backwards.
// A move is paced by the clock, so a slow browser drops its frames (#138) and may draw a few of
// them, one or none: these checks do not count them. The player clears data-rest as a move or a
// cross-fade starts and sets it when the scene settles, where a jump settles at once; a cross-fade
// draws a fade: frame at its first animation frame, however slow the browser. So one move is
// data-rest cleared once and then set to `to`, with no fade: frame, and the frames drawn, if any,
// all the move's and in its order. Two or more frames show the direction.
async function expectMove(page, move, to, order) {
  // Polled: the move's last frame can be the still of `to`, drawn before the scene settles.
  await expect.poll(() => rests(page)).toEqual([null, String(stops.indexOf(to))]);
  const names = await drawn(page);
  expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
  const played = numbers(names, move);
  expect(names.filter((name) => name?.startsWith('moves/'))).toHaveLength(played.length);
  expect(order(played)).toBe(true);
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
    // The time from the key to the still of B, read in the page, so the checks' own round trips to
    // the busy page do not count.
    await page.evaluate((pattern) => {
      const scene = document.querySelector('.scene');
      window.addEventListener('keydown', () => (window.__keyAt = performance.now()), { capture: true, once: true });
      new MutationObserver(() => {
        if (window.__took === undefined && new RegExp(pattern).test(scene.dataset.frame)) {
          window.__took = performance.now() - window.__keyAt;
        }
      }).observe(scene, { attributes: true, attributeFilter: ['data-frame'] });
    }, still('structure').source);
    await page.keyboard.press('ArrowDown');
    await expect.poll(() => page.evaluate(() => window.__took)).toBeDefined();
    const took = await page.evaluate(() => window.__took);
    console.log(`move on a slow main thread: ${Math.round(took)} ms`);
    // The move is 960 ms. Paced by frames, at most 100 ms of it a frame, it needs ten frames or
    // more: 4 s or more here, however fast the machine (4.4 s and over on a Mac in all three
    // browsers). Paced by the clock it ends at the first frame after its 960 ms, drawn after that
    // frame's 400 ms: 1.6 s on the Mac. 3 s fails only if the browser's own work grows past 0.6 s a
    // frame on top of the 400 ms.
    expect(took).toBeLessThan(3000);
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
    await expectStill(page, 'systems');
    // Two moves, one after the other: at rest at B between them, however briefly, and no cross-fade.
    await expect.poll(() => rests(page)).toEqual([null, '1', null, '2']);
    const names = await drawn(page);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
    const first = names.findLastIndex((name) => /^moves\/\d+\/drawing-structure\//.test(name ?? ''));
    const second = names.findIndex((name) => /^moves\/\d+\/structure-systems\//.test(name ?? ''));
    if (first >= 0 && second >= 0) expect(first).toBeLessThan(second);
    expect(ascending(numbers(names, 'drawing-structure'))).toBe(true);
    expect(ascending(numbers(names, 'structure-systems'))).toBe(true);
  });

  test('turns a move back when the visitor goes back during it', async ({ page }) => {
    // A minute's move, so the key comes during it however slowly the browser draws. The way back
    // takes as long as the way there had taken.
    await slowMoves(page, ['drawing-structure']);
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expect(page.locator('.scene')).not.toHaveAttribute('data-rest', /./);
    await page.waitForTimeout(300);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'drawing');
    await expectMove(page, 'drawing-structure', 'drawing', turned);
    expect((await drawn(page)).some((name) => still('structure').test(name))).toBe(false);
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
