// Checks for the page's layout (issue #21, and the phone view, #39): the scene box keeps the shape
// the frames are rendered for, each stop's text fits on one screen beside or under the sheet, every
// stop has a text alternative for its scene, and the sheet never hides the text or a focused link.

import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];

// Desktop windows from a 13" laptop to an ultrawide monitor, including short and tall ones.
const desktops = [
  { width: 1280, height: 720 },
  { width: 1280, height: 640 },
  { width: 1440, height: 900 },
  { width: 1920, height: 1080 },
  { width: 2560, height: 1440 },
  { width: 3440, height: 1000 },
  { width: 1000, height: 1100 },
];

// Phones on end and on their side, from the 320px iPhone SE to a large iPhone, and an iPad on end.
const phones = [
  { width: 320, height: 568 },
  { width: 360, height: 640 },
  { width: 375, height: 667 },
  { width: 360, height: 780 },
  { width: 390, height: 844 },
  { width: 430, height: 932 },
  { width: 768, height: 1024 },
  { width: 568, height: 320 },
  { width: 667, height: 375 },
  { width: 844, height: 390 },
  { width: 932, height: 430 },
];

const windows = [...desktops, ...phones];

const size = (s) => `${s.width}x${s.height}`;

test.describe('scene box', () => {
  for (const viewport of windows) {
    test(`stays between 1.2:1 and 1.8:1, inside the frame, at ${size(viewport)}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.goto('/');
      const { scene, area } = await page.evaluate(() => {
        const box = (sel) => {
          const r = document.querySelector(sel).getBoundingClientRect();
          return { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height };
        };
        return { scene: box('.scene'), area: box('.ac') };
      });
      const ratio = scene.width / scene.height;
      expect(ratio).toBeGreaterThanOrEqual(1.2 - 0.01);
      expect(ratio).toBeLessThanOrEqual(1.8 + 0.01);
      expect(scene.left).toBeGreaterThanOrEqual(area.left - 0.5);
      expect(scene.right).toBeLessThanOrEqual(area.right + 0.5);
      expect(scene.top).toBeGreaterThanOrEqual(area.top - 0.5);
      expect(scene.bottom).toBeLessThanOrEqual(area.bottom + 0.5);
      // It fills the frame in one direction: capped on one side only.
      const fills = Math.abs(scene.width - area.width) < 1 || Math.abs(scene.height - area.height) < 1;
      expect(fills).toBe(true);
    });
  }

  test('is hidden from assistive technology, and every stop describes its scene', async ({ page }) => {
    await page.goto('/');
    // Every layer of the scene is hidden; only the Pause button for the engines' loop (#61) is not.
    const exposed = await page.evaluate(() =>
      [...document.querySelectorAll('.scene > *')]
        .filter((el) => el.getAttribute('aria-hidden') !== 'true' && !(el.matches('img') && el.getAttribute('alt') === ''))
        .map((el) => el.className),
    );
    expect(exposed).toEqual(['loop-toggle']);
    for (const id of stops) {
      const alt = page.locator(`#${id} .scene-alt`);
      await expect(alt).toHaveCount(1);
      await expect(alt).toHaveText(/^Scene: .{20,}/);
    }
  });
});

test.describe('stops', () => {
  for (const viewport of windows) {
    test(`each fits its text in the notes area at ${size(viewport)}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.goto('/');
      await page.evaluate(() => document.fonts.ready);
      const overflowing = await page.evaluate(() =>
        [...document.querySelectorAll('.note')]
          .filter((note) => {
            const bottom = note.getBoundingClientRect().bottom;
            const children = [...note.children].filter((el) => getComputedStyle(el).display !== 'none');
            return note.scrollHeight > note.clientHeight + 1 || children.some((el) => el.getBoundingClientRect().bottom > bottom + 1);
          })
          .map((note) => note.parentElement.id),
      );
      expect(overflowing).toEqual([]);
    });
  }

  for (const id of stops) {
    test(`#${id} is one screen, with the title block and revision table on screen`, async ({ page }) => {
      await page.goto(`/#${id}`);
      const stop = page.locator(`#${id}`);
      const viewport = page.viewportSize();
      // The browser can jump to the link's stop a moment after the page has loaded.
      await expect.poll(async () => Math.abs((await stop.boundingBox()).y)).toBeLessThan(1);
      const box = await stop.boundingBox();
      expect(Math.abs(box.height - viewport.height)).toBeLessThan(1);
      await expect(stop.getByRole('heading', { level: 2 })).toBeInViewport();
      await expect(page.getByRole('heading', { level: 1 })).toBeInViewport();
      await expect(page.getByRole('navigation', { name: 'Stages' })).toBeInViewport();
    });
  }
});

test.describe('revision table', () => {
  // The same rule as PageSpeed Insights: 24 by 24 px, or as much clear space. axe leaves it out
  // unless it is asked for by name.
  for (const viewport of windows) {
    test(`has links large enough to press at ${size(viewport)}`, async ({ page }) => {
      await page.setViewportSize(viewport);
      await page.goto('/');
      const results = await new AxeBuilder({ page }).include('.rev').withRules(['target-size']).analyze();
      expect(results.violations).toEqual([]);
      expect(results.passes.map((rule) => rule.id)).toEqual(['target-size']);
    });
  }

  test('takes the keyboard to each stop', async ({ page }) => {
    await page.goto('/');
    const links = page.getByRole('navigation', { name: 'Stages' }).getByRole('link');
    await expect(links).toHaveCount(stops.length);
    for (const [i, id] of stops.entries()) {
      await links.nth(i).focus();
      await page.keyboard.press('Enter');
      await expect(page).toHaveURL(new RegExp(`#${id}$`));
      await expect.poll(async () => Math.abs((await page.locator(`#${id}`).boundingBox()).y)).toBeLessThan(1);
    }
  });
});

for (const viewport of [null, { width: 390, height: 844 }, { width: 844, height: 390 }]) {
  test(`keeps every focused link clear of the sheet${viewport ? ` at ${size(viewport)}` : ''}`, async ({ page, browserName }) => {
    // WebKit on macOS only tabs to links when "Press Tab to highlight each item" is set.
    test.skip(browserName === 'webkit', 'WebKit does not tab to links by default');
    if (viewport) await page.setViewportSize(viewport);
    await page.goto('/');
    // The phone view hides the stops' Next links, so only the links on show take focus.
    const links = await page.locator('a[href]:visible').count();
    for (let i = 0; i < links; i++) {
      await page.keyboard.press('Tab');
      // The page may scroll smoothly to the link's stop: check once it has arrived.
      const clear = () =>
        page.evaluate(() => {
          const link = document.activeElement;
          // The first line of the link: on a phone a link can wrap, and the middle of its box
          // can fall between its lines.
          const r = link.getClientRects()[0];
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { text: link.textContent.trim(), clear: !!hit && link.contains(hit) };
        });
      const text = (await clear()).text;
      await expect.poll(clear, { message: `"${text}" is covered` }).toEqual({ text, clear: true });
    }
  });
}

// The sheet at A and B (#111): every figure on the dimension lines whole inside the scene box,
// clear of the caption and of each other, at every desktop and phone size. The caption names the view, so
// the sheet has no view label of its own (Robert, 2026-12-21).
test.describe('sheet', () => {
  for (const viewport of windows) {
    for (const [stop, cls] of [['drawing', 'dim-a'], ['structure', 'dim-b']]) {
      test(`#${stop}'s lettering is inside the scene box, at ${size(viewport)}`, async ({ page }) => {
        await page.setViewportSize(viewport);
        await page.goto(`/#${stop}`);
        await page.evaluate(() => document.fonts.ready);
        const { scene, cap, texts } = await page.evaluate((cls) => {
          const box = (el) => {
            const r = el.getBoundingClientRect();
            return { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
          };
          const g = document.querySelector(`.${cls}`);
          return {
            scene: box(document.querySelector('.scene')),
            cap: box(document.querySelector('.cap')),
            texts: [...g.querySelectorAll('text')].map((t) => ({ text: t.textContent, ...box(t) })),
          };
        }, cls);
        const overlap = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
        for (const t of texts) {
          expect(t.left, t.text).toBeGreaterThanOrEqual(scene.left);
          expect(t.right, t.text).toBeLessThanOrEqual(scene.right);
          expect(t.top, t.text).toBeGreaterThanOrEqual(scene.top);
          expect(t.bottom, t.text).toBeLessThanOrEqual(scene.bottom);
          expect(overlap(t, cap), `${t.text} is clear of the caption`).toBe(false);
          for (const u of texts) if (u !== t) expect(overlap(t, u), `${t.text} and ${u.text}`).toBe(false);
        }
      });
    }
  }
});

test('preloads the body text\'s font, and asks for it once', async ({ page }) => {
  const asked = [];
  page.on('request', (request) => {
    if (request.url().endsWith('.woff2')) asked.push(new URL(request.url()).pathname);
  });
  await page.goto('/');
  await page.evaluate(() => document.fonts.ready);
  const preloads = await page.locator('link[rel="preload"][as="font"]').evaluateAll((links) => links.map((l) => l.getAttribute('href')));
  expect(preloads).toEqual(['/fonts/barlow/Barlow-400.woff2']);
  // A preload that the stylesheet's own request does not match is downloaded twice.
  expect(asked.filter((path) => path === preloads[0])).toHaveLength(1);
  const text = await page.locator('main .note p:not(.eyebrow):not(.scene-alt)').first().evaluate((el) => {
    const { fontFamily, fontWeight, fontStyle } = getComputedStyle(el);
    return { fontFamily: fontFamily.split(',')[0].replaceAll('"', ''), fontWeight, fontStyle };
  });
  expect(text).toEqual({ fontFamily: 'Barlow', fontWeight: '400', fontStyle: 'normal' });
});
