// Checks for the scroll behaviour (issue #22): the page settles on stops, the revision table and
// title block follow the current stop, the keys move between stops, scrolling is never held back,
// and with reduced motion every move is instant.

import { test, expect } from '@playwright/test';

const stops = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact'];
const sheets = ['1 of 6', '2 of 6', '3 of 6', '4 of 6', '5 of 6', '6 of 6', '6 of 6'];
const revs = ['A', 'B', 'C', 'D', 'E', 'F', 'F'];

// The index of the stop at the top of the window, or -1 when the page is between stops.
const settledStop = (page) =>
  page.evaluate(() => {
    const all = [...document.querySelectorAll('main > .stop')];
    return all.findIndex((s) => Math.abs(s.getBoundingClientRect().top) < 1);
  });

const expectAt = (page, i) => expect.poll(() => settledStop(page), { timeout: 5000 }).toBe(i);

async function expectCurrent(page, i) {
  const nav = page.getByRole('navigation', { name: 'Stages' });
  await expect(nav.locator('a[aria-current="step"]')).toHaveCount(1);
  await expect(nav.getByRole('link').nth(i)).toHaveAttribute('aria-current', 'step');
  await expect(page.locator('[data-sheet]')).toHaveText(sheets[i]);
  await expect(page.locator('[data-rev]')).toHaveText(revs[i]);
}

for (const reducedMotion of ['no-preference', 'reduce']) {
  test.describe(`reduced motion: ${reducedMotion}`, () => {
    test.beforeEach(async ({ page }) => {
      await page.emulateMedia({ reducedMotion });
    });

    test('marks the first stop as current on arrival', async ({ page }) => {
      await page.goto('/');
      await expectCurrent(page, 0);
    });

    test('marks the stop a link to it arrives at', async ({ page }) => {
      await page.goto('/#engines');
      await expectAt(page, 4);
      await expectCurrent(page, 4);
    });

    // The browser's jump to the stop is followed by a scroll event at its next rendered frame,
    // which a busy machine can put off for seconds: CI's WebKit did, for more than five. The page
    // must not need that event to know where it is. Here it never comes.
    test('marks the stop a link to it arrives at without waiting for a scroll event', async ({ page }) => {
      await page.addInitScript(() => {
        window.addEventListener('scroll', (e) => e.stopImmediatePropagation(), { capture: true });
      });
      await page.goto('/#engines');
      await expectAt(page, 4);
      await expectCurrent(page, 4);
    });

    test('moves one stop with Arrow keys, Page Up, Page Down and Space', async ({ page }) => {
      await page.goto('/');
      const steps = [
        ['ArrowDown', 1],
        ['PageDown', 2],
        ['Space', 3],
        ['ArrowUp', 2],
        ['PageUp', 1],
        ['Shift+Space', 0],
      ];
      for (const [key, i] of steps) {
        await page.keyboard.press(key);
        await expectAt(page, i);
        await expectCurrent(page, i);
      }
    });

    test('goes back at once when a key reverses a move just started', async ({ page }) => {
      await page.goto('/');
      await expect(page.locator('html')).toHaveAttribute('data-smooth', '');
      await page.keyboard.press('ArrowDown');
      await page.keyboard.press('ArrowUp');
      await expectAt(page, 0);
      await page.waitForTimeout(800);
      await expectAt(page, 0);
      await expectCurrent(page, 0);
    });

    test('goes to the last stop with End and the first with Home', async ({ page }) => {
      await page.goto('/');
      await page.keyboard.press('End');
      await expectAt(page, stops.length - 1);
      await expectCurrent(page, stops.length - 1);
      await page.keyboard.press('Home');
      await expectAt(page, 0);
      await expectCurrent(page, 0);
    });

    test('stops at the ends', async ({ page }) => {
      await page.goto('/');
      await page.keyboard.press('ArrowUp');
      await expectAt(page, 0);
      await page.keyboard.press('End');
      await expectAt(page, stops.length - 1);
      await page.keyboard.press('ArrowDown');
      await expectAt(page, stops.length - 1);
    });

    test('moves the keyboard focus to the stop it moves to', async ({ page, browserName }) => {
      await page.goto('/');
      await page.locator('#drawing a.next').focus();
      await expectAt(page, 0);
      await page.keyboard.press('ArrowDown');
      await expectAt(page, 1);
      await expect(page.locator('#structure')).toBeFocused();
      // The next Tab goes to the first link in the stop on screen. WebKit on macOS only tabs to
      // links when "Press Tab to highlight each item" is set.
      if (browserName === 'webkit') return;
      await page.keyboard.press('Tab');
      await expect(page.locator(':focus')).toHaveJSProperty('tagName', 'A');
      await expect(page.locator(':focus')).toBeInViewport();
      await expectAt(page, 1);
    });

    test('takes the revision table to each stop and marks it', async ({ page }) => {
      await page.goto('/');
      const links = page.getByRole('navigation', { name: 'Stages' }).getByRole('link');
      for (const i of [5, 2, 6, 0]) {
        await links.nth(i).click();
        await expectAt(page, i);
        await expectCurrent(page, i);
      }
    });

    test('settles on a stop after a partial scroll, which it does not cancel', async ({ page }) => {
      await page.goto('/');
      const height = page.viewportSize().height;
      await page.mouse.move(200, 200);
      await page.mouse.wheel(0, height * 0.7);
      await expectAt(page, 1);
      await expectCurrent(page, 1);
      await page.mouse.wheel(0, -height * 0.7);
      await expectAt(page, 0);
      await expectCurrent(page, 0);
    });
  });
}

test('scrolls smoothly without reduced motion and instantly with it', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto('/');
  // Smooth scrolling starts once the page has arrived, so a link to a stop opens on it at once.
  await expect(page.locator('html')).toHaveAttribute('data-smooth', '');
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior)).toBe('smooth');
  await page.emulateMedia({ reducedMotion: 'reduce' });
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).scrollBehavior)).toBe('auto');
  // With reduced motion a key lands on the next stop at once, with no scroll in between.
  await page.keyboard.press('End');
  expect(await settledStop(page)).toBe(stops.length - 1);
});
