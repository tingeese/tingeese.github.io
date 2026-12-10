// Checks the instrument faces script (scripts/instrument-faces.mjs): every instrument and placard in
// blender/flight_deck/instruments.json has a drawing, a face renders at full size with alpha, the
// plate and the registration read NC2021, the runway's address is whole, and no drawing carries a maker's name. Run with `npm run check:faces`
// (`node --test "scripts/*.test.mjs"`).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

import { chromium } from '@playwright/test';

import { drawings, parts, render } from './instrument-faces.mjs';

const list = JSON.parse(
  readFileSync(resolve(import.meta.dirname, '..', 'blender', 'flight_deck', 'instruments.json'), 'utf8'),
);
const ids = [...list.instruments, ...list.placards].map((i) => i.id);

// Width, height and colour type from a PNG's IHDR chunk.
function ihdr(file) {
  const b = readFileSync(file);
  return { width: b.readUInt32BE(16), height: b.readUInt32BE(20), colourType: b[25] };
}

// A PNG's pixels, read back through Chromium's canvas (Node has no PNG decoder of its own).
async function decode(file, script) {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    const data = readFileSync(file).toString('base64');
    return await page.evaluate(async ([src, body]) => {
      const img = new Image();
      img.src = src;
      await img.decode();
      const c = document.createElement('canvas');
      c.width = img.width;
      c.height = img.height;
      const g = c.getContext('2d');
      g.drawImage(img, 0, 0);
      return new Function('g', 'c', body)(g, c);
    }, [`data:image/png;base64,${data}`, script]);
  } finally {
    await browser.close();
  }
}
const pixel = (file, x, y) => decode(file, `return [...g.getImageData(${x}, ${y}, 1, 1).data];`);
const row = (file, y) => decode(file, `const d = g.getImageData(0, ${y}, c.width, 1).data; return [...d].filter((_, i) => i % 4 === 0);`);

test('every instrument and placard in instruments.json has a drawing', () => {
  for (const id of ids) assert.equal(typeof drawings[id], 'function', `no drawing for ${id}`);
});

test('a face renders at 4096 square with alpha', async () => {
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(['airspeed'], out);
    assert.deepEqual(ihdr(join(out, 'airspeed.png')), { width: 4096, height: 4096, colourType: 6 });
    // The masks and needles are half size, to spare Blender's memory (R16).
    for (const mask of ['paint', 'lume', 'age']) {
      const { width, height } = ihdr(join(out, `airspeed-${mask}.png`));
      assert.deepEqual([width, height], [2048, 2048], mask);
    }
    const [needle] = manifest.instruments.airspeed.needles;
    const n = ihdr(join(out, needle.file));
    assert.deepEqual([n.width, n.height, n.colourType], [needle.width, needle.height, 6]);
    assert.ok(n.height > 2 * n.width, 'the needle is cut to a tall strip');
    assert.ok(needle.pivot[0] > 0 && needle.pivot[0] < n.width && needle.pivot[1] > 0 && needle.pivot[1] < n.height);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('the plate reads NC2021', () => {
  assert.match(drawings.plate(), />NC2021</);
});

// The registration (#31) is paint on the skin, not a plate: set in Barlow SemiBold, never drawn by
// hand, black on a clear ground so the metal shows round the letters.
test('the registration reads NC2021 in Barlow on a clear ground', async () => {
  const svg = drawings.registration();
  assert.match(svg, />NC2021</);
  assert.match(svg, /font-family="Barlow"/);
  assert.match(svg, /font-weight="600"/);
  assert.doesNotMatch(svg, /<rect/, 'no ground');
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(['registration'], out);
    const entry = manifest.placards.registration;
    assert.deepEqual([entry.file, entry.paint], ['registration.png', 'registration-paint.png']);
    assert.deepEqual(ihdr(join(out, entry.file)), { width: 4096, height: 683, colourType: 6 });
    const corner = await pixel(join(out, entry.file), 2, 2);
    assert.equal(corner[3], 0, 'the ground is clear');
    const paint = await pixel(join(out, entry.paint), 2, 2);
    assert.equal(paint[0], 0, 'no paint at the corner');
    // Somewhere along the middle line there is paint: a letter's stroke.
    const line = await row(join(out, entry.paint), Math.round(entry.maskHeight / 2));
    assert.ok(line.some((v) => v > 200), 'the letters are in the mask');
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

// The address painted on the runway (#33): set in Barlow Condensed (Robert, 2026-12-09), white on a
// clear ground, whole inside its image, so none of it is cut off at the ends.
test('the runway address reads HELLO@TINGEESE.DEV in Barlow Condensed, whole', async () => {
  const svg = drawings.address();
  assert.match(svg, />HELLO@TINGEESE\.DEV</);
  assert.match(svg, /font-family="Barlow Condensed"/);
  assert.doesNotMatch(svg, /<rect/, 'no ground');
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(['address'], out);
    const entry = manifest.placards.address;
    assert.deepEqual(ihdr(join(out, entry.file)), { width: 4096, height: 378, colourType: 6 });
    // Along the letters' middle, the paint starts and ends inside the image, with a margin at each
    // end, and spans most of it.
    const alpha = await decode(join(out, entry.file),
      `const d = g.getImageData(0, Math.round(c.height / 2), c.width, 1).data; return [...d].filter((_, i) => i % 4 === 3);`);
    const first = alpha.findIndex((v) => v > 128);
    const last = alpha.findLastIndex((v) => v > 128);
    assert.ok(first > 40 && last < alpha.length - 40, `the address is whole (paint from ${first} to ${last})`);
    assert.ok(last - first > 0.7 * alpha.length, 'the address fills most of its width');
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

// The lettering in the workshop (#82): the wording Robert approved (2026-12-10), set in Barlow Condensed
// on a clear ground, each line whole inside its image.
test('the lettering in the workshop is the approved wording, whole', async () => {
  const approved = {
    rivet_crate: ['PELLOW &amp; STRAKE', 'DURALUMIN RIVETS'],
    tool_stores: ['TOOL STORES'],
    shop_notices: ['SHOP NOTICES'],
    chalk_station: ['STA. 4'],
  };
  assert.deepEqual(list.placards.filter((p) => p.where === 'workshop').map((p) => p.id), Object.keys(approved));
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(Object.keys(approved), out);
    for (const [id, lines] of Object.entries(approved)) {
      const svg = drawings[id]();
      assert.deepEqual([...svg.matchAll(/>([^<>\n]+)<\/text>/g)].map((m) => m[1]), lines, id);
      assert.match(svg, /font-family="Barlow Condensed"/);
      assert.doesNotMatch(svg, /<rect/, 'no ground');
      // No paint on the image's border, so nothing is cut off, and some inside it.
      const [border, inside] = await decode(join(out, manifest.placards[id].file),
        `const d = g.getImageData(0, 0, c.width, c.height).data; let b = 0; let n = 0;
         for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
           if (d[(y * c.width + x) * 4 + 3] < 8) continue;
           n++; if (x < 8 || y < 8 || x >= c.width - 8 || y >= c.height - 8) b++;
         } return [b, n / (c.width * c.height)];`);
      assert.equal(border, 0, `${id} is cut off`);
      assert.ok(inside > 0.1, `${id} has little paint (${inside})`);
    }
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test('no maker names', () => {
  for (const id of ids) {
    for (const part of parts(id)) {
      for (const layer of ['color', 'paint', 'lume', 'age']) {
        assert.doesNotMatch(drawings[id]({ part, layer }), /pioneer|kollsman|weston|ford/i, `${id} ${part} ${layer}`);
      }
    }
  }
});
