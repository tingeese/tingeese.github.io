// Checks for the rules in CLAUDE.md that hold for every page: axe passes, nothing is requested
// from another host, the text is on screen at once, everything works by keyboard, and reduced
// motion is respected. Add each new page to `pages`.

import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

// The 404 page is checked at an address with no file, as GitHub Pages serves it.
const pages = ['/', '/legal/', '/no-such-sheet/'];

for (const path of pages) {
  test.describe(`page ${path}`, () => {
    for (const colorScheme of ['light', 'dark']) {
      for (const reducedMotion of ['no-preference', 'reduce']) {
        test(`passes axe (${colorScheme}, reduced motion: ${reducedMotion})`, async ({ page }) => {
          await page.emulateMedia({ colorScheme, reducedMotion });
          await page.goto(path);
          const results = await new AxeBuilder({ page }).analyze();
          expect(results.violations).toEqual([]);
        });
      }
    }

    // The phone view (#39), on end and on its side.
    for (const viewport of [{ width: 390, height: 844 }, { width: 844, height: 390 }]) {
      test(`passes axe on a phone, ${viewport.width}x${viewport.height}`, async ({ page }) => {
        await page.setViewportSize(viewport);
        await page.goto(path);
        const results = await new AxeBuilder({ page }).analyze();
        expect(results.violations).toEqual([]);
      });
    }

    test('makes no third-party requests', async ({ page, baseURL }) => {
      const origin = new URL(baseURL).origin;
      const elsewhere = [];
      page.on('request', (request) => {
        const url = new URL(request.url());
        if (url.protocol !== 'data:' && url.origin !== origin) elsewhere.push(request.url());
      });
      await page.goto(path, { waitUntil: 'networkidle' });
      expect(elsewhere).toEqual([]);
    });

    test('links icons that the site serves', async ({ page, request }) => {
      await page.goto(path, { waitUntil: 'commit' });
      const hrefs = await page.locator('link[rel="icon"], link[rel="apple-touch-icon"]').evaluateAll((links) => links.map((l) => l.getAttribute('href')));
      expect(hrefs).toEqual(['/favicon.ico', '/favicon.svg', '/apple-touch-icon.png']);
      for (const href of hrefs) expect((await request.get(href)).ok(), href).toBe(true);
    });

    test('shows its heading and text on arrival', async ({ page }) => {
      await page.goto(path, { waitUntil: 'commit' });
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      await expect(page.locator('main p').first()).toBeVisible();
    });

    test('reaches every link by keyboard, with a visible focus outline', async ({ page, browserName }) => {
      // WebKit on macOS only tabs to links when "Press Tab to highlight each item" is set.
      test.skip(browserName === 'webkit', 'WebKit does not tab to links by default');
      await page.goto(path);
      const links = await page.locator('a[href]').count();
      for (let i = 0; i < links; i++) {
        await page.keyboard.press('Tab');
        const focused = page.locator(':focus');
        await expect(focused).toHaveJSProperty('tagName', 'A');
        const outline = await focused.evaluate((el) => getComputedStyle(el).outlineStyle);
        expect(outline).not.toBe('none');
      }
    });

    test('runs no animation or transition with reduced motion', async ({ page }) => {
      await page.emulateMedia({ reducedMotion: 'reduce' });
      await page.goto(path);
      const moving = await page.evaluate(() =>
        [...document.querySelectorAll('*')]
          .filter((el) => {
            const style = getComputedStyle(el);
            const seconds = (list) => list.split(',').some((t) => parseFloat(t) > 0);
            return (
              (style.animationName !== 'none' && seconds(style.animationDuration)) ||
              seconds(style.transitionDuration)
            );
          })
          .map((el) => el.tagName.toLowerCase() + (el.id ? `#${el.id}` : '')),
      );
      expect(moving).toEqual([]);
    });
  });
}

test.describe('the old About page', () => {
  for (const path of ['/about/', '/about']) {
    test(`${path} redirects to the home page`, async ({ page }) => {
      await page.goto(path);
      await expect(page).toHaveURL('/');
    });
  }

  test('passes axe before it redirects', async ({ page }) => {
    // Remove the meta refresh so the redirect page stays put long enough to be checked.
    await page.route('**/about/', async (route) => {
      const response = await route.fetch();
      const body = (await response.text()).replace(/<meta http-equiv="refresh"[^>]*>/, '');
      await route.fulfill({ response, body });
    });
    await page.goto('/about/');
    await expect(page.getByRole('link', { name: 'tingeese.dev' })).toBeVisible();
    const results = await new AxeBuilder({ page }).analyze();
    expect(results.violations).toEqual([]);
  });
});

test('opens the booking links in a new tab, and says so to screen readers', async ({ page }) => {
  await page.goto('/');
  const links = page.locator('a[href^="https://calendly.com/"]');
  await expect(links).toHaveCount(2);
  for (const link of await links.all()) {
    await expect(link).toHaveAttribute('target', '_blank');
    await expect(link).toHaveAttribute('rel', /noopener/);
    await expect(link).toHaveAccessibleName('Book a free consultation (opens in a new tab)');
  }
});

test('links the legal page from the takeoff and from the 404 page', async ({ page }) => {
  for (const path of ['/#contact', '/no-such-sheet/']) {
    await page.goto(path);
    const link = page.getByRole('link', { name: 'Legal and privacy' });
    await expect(link).toBeInViewport();
    await link.click();
    await expect(page).toHaveURL('/legal/');
    await expect(page.getByRole('heading', { level: 2, name: 'Privacy' })).toBeVisible();
  }
});
