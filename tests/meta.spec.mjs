// Checks what the site tells crawlers and link previews: the 404 page, robots.txt, the sitemap
// and the page's Open Graph and X card tags. The 404 page's axe, keyboard and reduced-motion
// checks are in site.spec.mjs with the other pages.

import { test, expect } from '@playwright/test';

test.describe('an address with no page', () => {
  // The old Zola site's addresses: its pictures and its stylesheet are gone.
  for (const path of ['/no-such-sheet/', '/images/goose_solo.png', '/processed_images/qx.81147bc4c83e5585.png', '/css/style.css']) {
    test(`${path} answers 404 with the 404 page`, async ({ page }) => {
      const response = await page.goto(path);
      expect(response.status()).toBe(404);
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
      await expect(page.getByRole('link', { name: 'Back to tingeese.dev' })).toHaveAttribute('href', '/');
      await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex');
    });
  }

  test('loads its styles and fonts at any depth', async ({ page }) => {
    const failed = [];
    page.on('response', (r) => {
      if (r.status() >= 400 && !r.url().endsWith('/a/b/c')) failed.push(r.url());
    });
    await page.goto('/a/b/c', { waitUntil: 'networkidle' });
    expect(failed).toEqual([]);
    const font = await page.getByRole('heading', { level: 1 }).evaluate((el) => getComputedStyle(el).fontFamily);
    expect(font).toContain('Barlow Condensed');
  });
});

test.describe('robots.txt', () => {
  async function groups(request) {
    const response = await request.get('/robots.txt');
    expect(response.ok()).toBe(true);
    expect(response.headers()['content-type']).toContain('text/plain');
    // Each group: the user agents named together, then their rules.
    const out = [];
    let group = null;
    for (const raw of (await response.text()).split('\n')) {
      const line = raw.replace(/#.*/, '').trim();
      if (!line) continue;
      const [key, ...rest] = line.split(':');
      const value = rest.join(':').trim();
      if (key.toLowerCase() === 'user-agent') {
        if (!group || group.rules.length) out.push((group = { agents: [], rules: [] }));
        group.agents.push(value.toLowerCase());
      } else if (group) {
        group.rules.push(`${key.toLowerCase()}: ${value}`);
      }
    }
    return out;
  }

  const rulesFor = (all, agent) => (all.find((g) => g.agents.includes(agent.toLowerCase())) ?? all.find((g) => g.agents.includes('*'))).rules;

  test('lets search engines and AI search indexes crawl', async ({ request }) => {
    const all = await groups(request);
    for (const agent of ['Googlebot', 'Bingbot', 'DuckDuckBot', 'Applebot', 'OAI-SearchBot', 'Claude-SearchBot', 'PerplexityBot']) {
      expect(rulesFor(all, agent), agent).not.toContain('disallow: /');
    }
  });

  test('lets assistants fetch a page for a person', async ({ request }) => {
    const all = await groups(request);
    for (const agent of ['ChatGPT-User', 'Claude-User', 'Perplexity-User', 'MistralAI-User', 'DuckAssistBot']) {
      expect(rulesFor(all, agent), agent).not.toContain('disallow: /');
    }
  });

  test('keeps out AI training crawlers', async ({ request }) => {
    const all = await groups(request);
    for (const agent of ['GPTBot', 'ClaudeBot', 'Google-Extended', 'Applebot-Extended', 'CCBot', 'meta-externalagent', 'Bytespider']) {
      expect(rulesFor(all, agent), agent).toContain('disallow: /');
    }
    expect(rulesFor(all, '*')).toContain('content-signal: search=yes, ai-input=yes, ai-train=no');
  });

  test('names the sitemap', async ({ request }) => {
    expect(await (await request.get('/robots.txt')).text()).toContain('Sitemap: https://tingeese.dev/sitemap.xml');
  });
});

test('the sitemap lists the page and the legal page, and nothing else', async ({ request }) => {
  const response = await request.get('/sitemap.xml');
  expect(response.ok()).toBe(true);
  const locs = [...(await response.text()).matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => m[1]);
  expect(locs).toEqual(['https://tingeese.dev/', 'https://tingeese.dev/legal/']);
});

test.describe('the link preview', () => {
  test('has Open Graph and X card tags', async ({ page }) => {
    await page.goto('/', { waitUntil: 'commit' });
    const meta = await page.locator('meta[property^="og:"], meta[name^="twitter:"]').evaluateAll((tags) =>
      Object.fromEntries(tags.map((t) => [t.getAttribute('property') ?? t.getAttribute('name'), t.getAttribute('content')])),
    );
    expect(meta).toMatchObject({
      'og:type': 'website',
      'og:url': 'https://tingeese.dev/',
      'og:title': await page.title(),
      'og:image': 'https://tingeese.dev/social.jpg',
      'og:image:width': '1200',
      'og:image:height': '630',
      'twitter:card': 'summary_large_image',
    });
    expect(meta['og:description']).toBeTruthy();
    expect(meta['og:image:alt']).toBeTruthy();
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', meta['og:url']);
  });

  test('its image is served at the size the tags give', async ({ page, request }) => {
    const response = await request.get('/social.jpg');
    expect(response.ok()).toBe(true);
    expect(response.headers()['content-type']).toBe('image/jpeg');
    const body = await response.body();
    expect(body.length).toBeLessThan(300 * 1024);
    await page.goto('/', { waitUntil: 'commit' });
    const size = await page.evaluate(async (b64) => {
      const img = new Image();
      img.src = `data:image/jpeg;base64,${b64}`;
      await img.decode();
      return [img.naturalWidth, img.naturalHeight];
    }, body.toString('base64'));
    expect(size).toEqual([1200, 630]);
  });
});
