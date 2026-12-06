// Checks for the frame player (issue #23), against the test frames from scripts/test-frames.mjs,
// which tests/global-setup.mjs makes before the checks. The player names the image it last drew in
// the scene's data-frame, relative to the manifest; these checks record every name it draws.

import { test, expect } from '@playwright/test';

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];

const still = (id) => new RegExp(`^stills/\\d+/${id}\\.svg$`);

// Records every value of the scene's data-frame from the start.
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.__frames = [];
    document.addEventListener('DOMContentLoaded', () => {
      const scene = document.querySelector('.scene');
      new MutationObserver(() => window.__frames.push(scene.dataset.frame)).observe(scene, {
        attributes: true,
        attributeFilter: ['data-frame'],
      });
    });
  });
});

const drawn = (page) => page.evaluate(() => window.__frames);
const forget = (page) => page.evaluate(() => (window.__frames = []));
const frame = (page) => page.locator('.scene').getAttribute('data-frame');
const expectStill = (page, id) => expect.poll(() => frame(page), { timeout: 5000 }).toMatch(still(id));

// The frame numbers drawn from one move, in the order drawn.
const numbers = (names, move) =>
  names
    .map((name) => name?.match(new RegExp(`^moves/\\d+/${move}/(\\d+)\\.svg$`)))
    .filter(Boolean)
    .map((m) => Number(m[1]));

const ascending = (list) => list.every((n, i) => i === 0 || n >= list[i - 1]);
const descending = (list) => list.every((n, i) => i === 0 || n <= list[i - 1]);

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
    await expectStill(page, 'engines');
    expect((await drawn(page)).filter((name) => name?.startsWith('moves/'))).toEqual([]);
  });

  test('plays the move to the next stop, then shows its still', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'structure');
    const played = numbers(await drawn(page), 'drawing-structure');
    expect(played.length).toBeGreaterThanOrEqual(3);
    expect(ascending(played)).toBe(true);
    expect((await drawn(page)).some((name) => name?.startsWith('fade:'))).toBe(false);
  });

  test('plays the same move backwards to the stop before', async ({ page }) => {
    await page.goto('/#structure');
    await expectStill(page, 'structure');
    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'drawing');
    const played = numbers(await drawn(page), 'drawing-structure');
    expect(played.length).toBeGreaterThanOrEqual(3);
    expect(descending(played)).toBe(true);
  });

  test('takes off forwards, and comes back along the runway by a move of its own', async ({ page }) => {
    await page.goto('/#complete');
    await expectStill(page, 'complete');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expectStill(page, 'contact');
    const takeoff = numbers(await drawn(page), 'takeoff');
    expect(takeoff.length).toBeGreaterThanOrEqual(3);
    expect(ascending(takeoff)).toBe(true);

    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'complete');
    const names = await drawn(page);
    expect(numbers(names, 'takeoff')).toEqual([]);
    const back = numbers(names, 'return');
    expect(back.length).toBeGreaterThanOrEqual(3);
    expect(ascending(back)).toBe(true);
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
    const names = await drawn(page);
    expect(numbers(names, 'drawing-structure').length).toBeGreaterThan(0);
    expect(numbers(names, 'structure-systems').length).toBeGreaterThan(0);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
  });

  test('turns a move back when the visitor goes back during it', async ({ page }) => {
    await page.goto('/');
    await expectStill(page, 'drawing');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expect.poll(async () => numbers(await drawn(page), 'drawing-structure').length).toBeGreaterThan(0);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'drawing');
    const names = await drawn(page);
    expect(names.some((name) => name?.startsWith('fade:'))).toBe(false);
    expect(names.some((name) => still('structure').test(name))).toBe(false);
  });

  test('does not play the takeoff backwards when the visitor goes back during it', async ({ page }) => {
    await page.goto('/#complete');
    await expectStill(page, 'complete');
    await forget(page);
    await page.keyboard.press('ArrowDown');
    await expect.poll(async () => numbers(await drawn(page), 'takeoff').length).toBeGreaterThan(1);
    await forget(page);
    await page.keyboard.press('ArrowUp');
    await expectStill(page, 'complete');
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
    await page.keyboard.press('ArrowDown');
    await expect.poll(async () => numbers(await drawn(page), 'drawing-structure').length).toBeGreaterThan(0);
    // Moving: the camera rests nowhere, so neither stop's lines show.
    await expect(scene).not.toHaveAttribute('data-rest', /./);
    await expect(scene).toHaveAttribute('data-stage', '1');
    await expectStill(page, 'structure');
    await expect(scene).toHaveAttribute('data-rest', '1');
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
