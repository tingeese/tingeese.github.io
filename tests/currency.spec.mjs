// The prices at A are written in dollars and shown in euros, at the same numbers, to a visitor
// whose time zone uses the euro (Robert, 2026-12-21). Without script they stay in dollars.

import { test, expect } from '@playwright/test';

const prices = (page) => page.locator('[data-price]').allTextContents();

test.describe('prices in a US time zone', () => {
  test.use({ timezoneId: 'America/Los_Angeles' });
  test('stay in dollars', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('[data-price]').first()).toHaveText('$2,500');
    expect(await prices(page)).toEqual(['$2,500', '$8,000']);
  });
});

test.describe('prices in a euro time zone', () => {
  test.use({ timezoneId: 'Europe/Paris' });
  test('show the same numbers in euros', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('[data-price]').first()).toHaveText('€2,500');
    expect(await prices(page)).toEqual(['€2,500', '€8,000']);
  });
});

test.describe('prices in a European time zone outside the euro', () => {
  test.use({ timezoneId: 'Europe/London' });
  test('stay in dollars', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('load');
    expect(await prices(page)).toEqual(['$2,500', '$8,000']);
  });
});

test.describe('prices without script', () => {
  test.use({ timezoneId: 'Europe/Paris', javaScriptEnabled: false });
  test('stay in dollars', async ({ page }) => {
    await page.goto('/');
    expect(await prices(page)).toEqual(['$2,500', '$8,000']);
  });
});
