// Checks for the overlays on the scene (issue #25): the blue and the grid feather out stage by
// stage, the dimension lines show only while the camera rests at A and B, the
// caption names the view (none at the takeoff), all of it follows the keyboard, and with reduced motion every change
// is instant.

import { readFileSync } from 'node:fs';

import { test, expect } from '@playwright/test';

// The figures lettered on the sheet at A and B (#111), as the model's build writes them.
const { lettered } = JSON.parse(readFileSync(new URL('../blender/sheet.json', import.meta.url), 'utf8'));
const figures = { drawing: [lettered.span, lettered.length], structure: [lettered.length, lettered.height] };

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];
const captions = [
  'VIEW A PLAN VIEW',
  'VIEW B SIDE ELEVATION',
  'VIEW C FLIGHT DECK, CONTROLS AND INSTRUMENTS',
  'VIEW D FORWARD FUSELAGE AND WING SKIN',
  'VIEW E FRONT VIEW, ENGINES INSTALLED',
  'VIEW F TOP VIEW',
  null,
];

// What the overlays show at a stop, read from the page.
const overlays = (page) =>
  page.evaluate(() => {
    const opacity = (sel) => Number(getComputedStyle(document.querySelector(sel)).opacity);
    const shadow = getComputedStyle(document.querySelector('.blue')).boxShadow;
    // The blue's spread, the last length in "rgb(...) 0px 0px <blur> <spread> inset".
    const lengths = shadow.replace(/rgba?\([^)]*\)/, '').match(/-?[\d.]+px/g).map(parseFloat);
    return {
      spread: lengths[3],
      grid: opacity('.grid'),
      a: opacity('.dim-a'),
      b: opacity('.dim-b'),
      caption: (() => {
        const cap = document.querySelector('.cap');
        return getComputedStyle(cap).display === 'none' ? null : cap.textContent.replace(/\s+/g, ' ').trim();
      })(),
    };
  });

// At A and B the frames are blueprint blue themselves, so the blue is a band at the edge that
// leaves the lines clear (#28); from C it spreads in from the edge, then thins stage by stage to
// the band again.
function expectStage(o, i) {
  if (i <= 1) {
    expect(o.spread).toBe(0);
    expect(o.grid).toBe(1);
  } else if (i <= 4) {
    expect(o.spread).toBeGreaterThan(0);
    expect(o.spread).toBeLessThan(200);
    expect(o.grid).toBeGreaterThan(0);
    expect(o.grid).toBeLessThan(1);
  } else {
    expect(o.spread).toBe(0);
    expect(o.grid).toBe(0);
  }
  expect(o.a).toBe(i === 0 ? 1 : 0);
  expect(o.b).toBe(i === 1 ? 1 : 0);
  expect(o.caption).toBe(captions[i]);
}

for (const reducedMotion of ['no-preference', 'reduce']) {
  test.describe(`reduced motion: ${reducedMotion}`, () => {
    test.beforeEach(async ({ page }) => {
      await page.emulateMedia({ reducedMotion });
    });

    for (const [i, id] of stops.entries()) {
      test(`a link to ${id} opens on its overlays, with nothing moving`, async ({ page }) => {
        await page.goto(`/#${id}`);
        await expect(page.locator('.scene')).toHaveAttribute('data-stage', String(i));
        // Arriving is not a move: no fade runs, so the overlays are already in place.
        expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
        expectStage(await overlays(page), i);
      });
    }

    test('the sheet letters its figures at A and B, and each stop describes them', async ({ page }) => {
      await page.goto('/');
      for (const [i, id] of ['drawing', 'structure'].entries()) {
        if (i) await page.keyboard.press('ArrowDown');
        await expect(page.locator('.scene')).toHaveAttribute('data-rest', String(i));
        const g = page.locator(`.dim-${'ab'[i]}`);
        await expect.poll(async () => Number(await g.evaluate((el) => getComputedStyle(el).opacity)), { timeout: 5000 }).toBe(1);
        // The figures are on the sheet, B's height with them, and no view label: the caption
        // names the view.
        const texts = await g.locator('text').allTextContents();
        expect(texts.filter((t) => /\d/.test(t)).sort()).toEqual([...figures[id]].sort());
        expect(texts).not.toContain(i ? 'Side elevation' : 'Plan view');
        if (i) await expect(g.locator('.height text')).toHaveText(lettered.height);
        // The sheet is hidden from assistive technology: the stop's description gives the figures.
        for (const f of figures[id]) await expect(page.locator(`#${id} .scene-alt`)).toContainText(f);
      }
    });

    test('the overlays follow the keyboard from stop to stop', async ({ page }) => {
      await page.goto('/');
      for (let i = 1; i < stops.length; i++) {
        await page.keyboard.press('ArrowDown');
        await expect(page.locator('.scene')).toHaveAttribute('data-stage', String(i));
        await expect.poll(async () => {
          try {
            expectStage(await overlays(page), i);
            return true;
          } catch {
            return false;
          }
        }, { timeout: 5000 }).toBe(true);
      }
      await page.keyboard.press('Home');
      await expect.poll(async () => (await overlays(page)).a, { timeout: 5000 }).toBe(1);
    });
  });
}

test('the overlays fade without reduced motion and change at once with it', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('data-smooth', '');
  await page.keyboard.press('ArrowDown');
  // The camera leaves A: A's dimension lines fade out and B's wait to fade in.
  await expect(page.locator('.scene')).toHaveAttribute('data-fade', '');
  await expect(page.locator('.scene')).toHaveAttribute('data-rest', '1');
  expect(await page.evaluate(() => document.getAnimations().length)).toBeGreaterThan(0);
  await page.keyboard.press('ArrowDown');
  await expect(page.locator('.scene')).toHaveAttribute('data-stage', '2');
  // The blue spreads in from the edge as a fade, not at once.
  expect(
    await page.evaluate(() =>
      document.getAnimations().some((a) => a.transitionProperty === 'box-shadow'),
    ),
  ).toBe(true);

  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.evaluate(() => {
    window.addEventListener('keydown', () => (window.homeAt = performance.now()), { once: true });
  });
  await page.keyboard.press('Home');
  await expect(page.locator('.scene')).toHaveAttribute('data-stage', '0');
  // WebKit can start a fade in the frame where reduced motion is turned on; js/overlays.js stops
  // it at the next frame. The limit is counted in frames, not milliseconds: while the frame player
  // decodes frames, one frame can take over 250 ms. Going back from stage 2, the blue fades for
  // 1.7 s, so a fade that was not stopped would still be running when the frames have passed.
  const settled = await page.evaluate(async () => {
    const frame = () => new Promise((resolve) => requestAnimationFrame(resolve));
    // Two frames at least, so a fade WebKit starts at its next style update is seen; then up to
    // two more for js/overlays.js to stop it.
    await frame();
    await frame();
    for (let n = 0; n < 2 && document.getAnimations().length > 0; n++) await frame();
    return {
      animations: document.getAnimations().length,
      elapsed: performance.now() - window.homeAt,
    };
  });
  expect(settled.animations).toBe(0);
  // The fades stopped, rather than ending on their own.
  expect(settled.elapsed).toBeLessThan(1700);
  expectStage(await overlays(page), 0);
});

test('a reload at a later stop opens on its overlays, with nothing moving', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto('/');
  await page.keyboard.press('End');
  await expect(page.locator('.scene')).toHaveAttribute('data-stage', String(stops.length - 1));
  await page.waitForTimeout(2500);
  await page.reload();
  // The browser puts the page back where it was, at its own moment.
  await expect(page.locator('.scene')).toHaveAttribute('data-stage', String(stops.length - 1));
  await expect(page.locator('.scene')).not.toHaveAttribute('data-fade', '');
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});
