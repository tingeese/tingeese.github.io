// Checks for the loading order (issue #24), against the test frames from scripts/test-frames.mjs:
// the first still is in the HTML and shows before the frame player starts, the other stills load
// next, nearest the stop first, then every fourth frame of the moves, then the rest, then the
// loops' frames (#61), and the player draws the nearest frame that has loaded.

import { test, expect } from '@playwright/test';

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];
const frame = (page) => page.locator('.scene').getAttribute('data-frame');
const still = (id) => new RegExp(`^stills/\\d+/${id}\\.svg$`);
const expectStill = (page, id) => expect.poll(() => frame(page), { timeout: 5000 }).toMatch(still(id));

// The paths asked for under /frames/, in the order asked.
function record(page) {
  const asked = [];
  page.on('request', (request) => {
    const { pathname } = new URL(request.url());
    if (pathname.startsWith('/frames/')) asked.push(pathname.slice('/frames/'.length));
  });
  return asked;
}

const stillOf = (path) => path.match(/^stills\/\d+\/(\w+)\.svg$/)?.[1];
const frameOf = (path) => {
  const m = path.match(/^moves\/\d+\/([\w-]+)\/(\d+)\.svg$/);
  return m && { move: m[1], n: Number(m[2]) };
};
const loopOf = (path) => path.match(/^loops\/\d+\/(\w+)\/\d+\.svg$/)?.[1];

test.beforeEach(async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' });
});

test('the first still in the HTML is the manifest\'s first still at each tier', async ({ request }) => {
  const manifest = await (await request.get('/frames/manifest.json')).json();
  const html = await (await request.get('/')).text();
  const listed = html.match(/srcset="([^"]+)"/)[1].split(',').map((s) => s.trim().split(/\s+/));
  expect(listed.map(([, w]) => w)).toEqual(manifest.tiers.still.map((w) => `${w}w`));
  for (const [src, w] of listed) {
    expect(src).toBe(`/frames/${manifest.stills.drawing.replace('{w}', w.slice(0, -1))}`);
  }
});

test.describe('without script', () => {
  test.use({ javaScriptEnabled: false });

  test('shows the first still from the HTML', async ({ page }) => {
    await page.goto('/');
    const first = page.locator('.scene .first');
    await expect(first).toBeVisible();
    await expect.poll(() => first.evaluate((img) => img.complete && img.naturalWidth)).toBeGreaterThan(0);
  });

  test('hides it when a link arrives at another stop', async ({ page }) => {
    await page.goto('/#engines');
    await expect(page.locator('.scene .first')).toBeHidden();
  });
});

test('asks for the first still before the manifest, and the player takes it over', async ({ page }) => {
  const asked = record(page);
  await page.goto('/');
  await expectStill(page, 'drawing');
  expect(stillOf(asked[0])).toBe('drawing');
  expect(asked.indexOf('manifest.json')).toBeGreaterThan(0);
  // The player draws the same image, rather than asking for the still again.
  expect(asked.filter((path) => stillOf(path) === 'drawing')).toHaveLength(1);
  await expect(page.locator('.scene .first')).toHaveCount(0);
  await expect(page.locator('.scene canvas')).toHaveCount(1);
});

test('removes the first still when there is no manifest', async ({ page }) => {
  await page.route('**/frames/manifest.json', (route) => route.fulfill({ status: 404, body: 'Not found' }));
  await page.goto('/');
  await expect(page.locator('.scene .first')).toHaveCount(0);
  await expect(page.locator('.scene canvas')).toHaveCount(0);
});

test('hides the first still when a link arrives at another stop, until that stop is drawn', async ({ page }) => {
  await page.route('**/frames/stills/*/engines.svg', () => {});
  await page.goto('/#engines', { waitUntil: 'domcontentloaded' });
  // WebKit can mark the first stop before it jumps to the link's: wait for the jump.
  await expect(page.locator('.scene')).toHaveAttribute('data-stage', '4');
  await expect(page.locator('.scene .first')).toBeHidden();
  await expect.poll(() => frame(page)).toBeNull();
});

test('loads the stills nearest first, then every fourth frame, nearest moves first, then the rest, then the loops', async ({ page }) => {
  const asked = record(page);
  // Hold the manifest back until the visitor has gone to the last stop, so the player starts there.
  let release;
  const held = new Promise((resolve) => (release = resolve));
  await page.route('**/frames/manifest.json', async (route) => {
    await held;
    await route.continue();
  });
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await page.locator('main p').first().waitFor();
  await page.keyboard.press('End');
  await expect(page.getByRole('navigation', { name: 'Stages' }).getByRole('link').last()).toHaveAttribute('aria-current', 'step');
  release();
  await expectStill(page, 'contact');
  const total = (await (await page.request.get('/frames/manifest.json')).json()).moves.reduce((n, m) => n + m.frames, 0);
  await expect.poll(() => asked.filter(frameOf).length, { timeout: 15000 }).toBe(total);

  // The first still comes from the HTML, before the player starts; then the player's stills.
  const stills = asked.map(stillOf).filter(Boolean);
  expect(stills[0]).toBe('drawing');
  expect(stills.slice(1)).toEqual(['contact', 'complete', 'engines', 'skin', 'systems', 'structure']);
  expect(asked.findLastIndex(stillOf)).toBeLessThan(asked.findIndex(frameOf));

  const frames = asked.map(frameOf).filter(Boolean);
  expect(frames.findLastIndex((f) => f.n % 4 === 0)).toBeLessThan(frames.findIndex((f) => f.n % 4 !== 0));
  // The moves at the last stop come first: the return along the runway, then the takeoff, then
  // the move into F.
  const order = [...new Set(frames.map((f) => f.move))];
  expect(order.slice(0, 3)).toEqual(['return', 'takeoff', 'engines-complete']);
  expect(order.at(-1)).toBe('drawing-structure');

  // Then the loops (#61), after every move's frames, the nearest stop's first.
  const loops = (await (await page.request.get('/frames/manifest.json')).json()).loops;
  const loopTotal = loops.reduce((n, l) => n + l.frames, 0);
  await expect.poll(() => asked.filter(loopOf).length, { timeout: 15000 }).toBe(loopTotal);
  expect(asked.findLastIndex(frameOf)).toBeLessThan(asked.findIndex(loopOf));
  expect([...new Set(asked.map(loopOf).filter(Boolean))]).toEqual(['complete', 'engines']);
});

// Until the visitor moves, the frames asked for are those the stop on screen can use.
for (const [hash, id, moves, loops] of [
  ['', 'drawing', ['drawing-structure'], []],
  ['#engines', 'engines', ['skin-engines', 'engines-complete'], ['engines']],
]) {
  test(`loads only the moves and loop at ${id} until the visitor moves, then the rest`, async ({ page }) => {
    const asked = record(page);
    const manifest = await (await page.request.get('/frames/manifest.json')).json();
    const count = (list) => list.reduce((n, item) => n + item.frames, 0);
    await page.goto(`/${hash}`);
    await expect(page.locator('.scene')).toHaveAttribute('data-rest', String(stops.indexOf(id)));
    const own = manifest.moves.filter((m) => m.from === id || m.to === id);
    const ownLoops = manifest.loops.filter((l) => l.stop === id);
    // On arriving by a link a browser can mark the first stop before it jumps to the link's, and so
    // ask for that stop's move too.
    const askedMoves = () => asked.map(frameOf).filter((f) => f && (moves.includes(f.move) || f.move !== 'drawing-structure'));
    await expect.poll(() => askedMoves().length, { timeout: 15000 }).toBe(count(own));
    await expect.poll(() => asked.filter(loopOf).length, { timeout: 15000 }).toBe(count(ownLoops));
    // Longer than the player's measure of a slow connection (6 s), which waiting must not trip.
    await page.waitForTimeout(6500);
    expect([...new Set(askedMoves().map((f) => f.move))].sort()).toEqual([...moves].sort());
    expect([...new Set(asked.map(loopOf).filter(Boolean))]).toEqual(loops);
    expect(new Set(asked.map(stillOf).filter(Boolean)).size).toBe(7);
    await expect(page.locator('.scene')).not.toHaveAttribute('data-stills');

    // Any key counts, as a touch or the wheel does.
    await page.keyboard.press('Shift');
    await expect.poll(() => asked.filter(frameOf).length, { timeout: 15000 }).toBe(count(manifest.moves));
    await expect.poll(() => asked.filter(loopOf).length, { timeout: 15000 }).toBe(count(manifest.loops));
  });
}

test('does not take a wait with too few frames to judge for a slow connection', async ({ page }) => {
  // One frame fewer than the player needs to judge by.
  await page.route('**/frames/manifest.json', async (route) => {
    const manifest = await (await route.fetch()).json();
    for (const move of manifest.moves) move.frames = 11;
    await route.fulfill({ json: manifest });
  });
  const asked = record(page);
  await page.goto('/');
  await expect.poll(() => asked.filter(frameOf).length, { timeout: 15000 }).toBe(11);
  await page.waitForTimeout(6500);
  await expect(page.locator('.scene')).not.toHaveAttribute('data-stills');
});

test('draws the nearest loaded frame while the rest are still loading', async ({ page }) => {
  // Only every fourth frame ever arrives.
  await page.route(/\/frames\/moves\/.*\/(\d+)\.svg$/, (route) => {
    const n = Number(route.request().url().match(/(\d+)\.svg$/)[1]);
    if (n % 4 === 0) route.continue();
    else route.abort();
  });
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
  await page.goto('/');
  await expectStill(page, 'drawing');
  await expect
    .poll(() => page.evaluate(() => performance.getEntriesByType('resource').filter((e) => /drawing-structure\/0(04|08|12)\.svg$/.test(e.name)).length))
    .toBeGreaterThanOrEqual(3);
  await page.evaluate(() => (window.__frames = []));
  await page.keyboard.press('ArrowDown');
  await expectStill(page, 'structure');
  const names = await page.evaluate(() => window.__frames);
  const played = names.map((name) => name && frameOf(name)).filter(Boolean);
  expect(played.length).toBeGreaterThanOrEqual(2);
  expect(played.every((f) => f.move === 'drawing-structure' && f.n % 4 === 0)).toBe(true);
  expect(played.map((f) => f.n)).toEqual([...played.map((f) => f.n)].sort((a, b) => a - b));
});
