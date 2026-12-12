// Checks the instrument faces script (scripts/instrument-faces.mjs): every instrument and placard in
// blender/flight_deck/instruments.json has a drawing, a face renders at full size with alpha, the
// plate and the registration, the fuselage's and the wing's (#114), read NC2021, the runway's address is whole, the mark is the chosen one
// (the goose's outline as published and the name in Josefin Sans), and no drawing carries a maker's name. Run with `npm run check:faces`
// (`node --test "scripts/*.test.mjs"`).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

import { chromium } from '@playwright/test';

import { drawings, parts, render, FONT_CSS, GOOSE, JOSEFIN, MARK } from './instrument-faces.mjs';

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

// The registration on the top of the starboard wing (#114): the fuselage's, in the same type and
// black paint, at the wing's own size from its entry in instruments.json, whole inside its image.
test('the wing\'s registration reads NC2021 as the fuselage\'s does, whole, at its own size', async () => {
  const svg = drawings.registration_wing();
  assert.match(svg, />NC2021</);
  assert.match(svg, /font-family="Barlow"/);
  assert.match(svg, /font-weight="600"/);
  assert.doesNotMatch(svg, /<rect/, 'no ground');
  // The same paint, and capitals the same share of the height, as the fuselage's.
  const fill = (s) => /fill="([^"]+)"/.exec(s)[1];
  assert.equal(fill(svg), fill(drawings.registration()));
  const share = (s) => Number(/font-size="([^"]+)"/.exec(s)[1]) / Number(/viewBox="0 0 [\d.]+ ([\d.]+)"/.exec(s)[1]);
  assert.ok(Math.abs(share(svg) - share(drawings.registration())) < 1e-3);
  const entry = list.placards.find((p) => p.id === 'registration_wing');
  assert.equal(entry.where, 'skin');
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(['registration_wing'], out);
    const e = manifest.placards.registration_wing;
    assert.deepEqual([e.file, e.paint], ['registration_wing.png', 'registration_wing-paint.png']);
    assert.deepEqual(ihdr(join(out, e.file)), { width: 4096, height: Math.round((4096 * entry.h) / entry.w), colourType: 6 });
    assert.equal((await pixel(join(out, e.file), 2, 2))[3], 0, 'the ground is clear');
    // Along the letters' middle the paint starts and ends inside the image, with a margin at each end.
    const span = await decode(join(out, e.paint),
      `const d = g.getImageData(0, Math.round(c.height / 2), c.width, 1).data;
       const r = [...d].filter((_, i) => i % 4 === 0);
       return [r.findIndex((v) => v > 128) / c.width, r.findLastIndex((v) => v > 128) / c.width];`);
    assert.ok(span[0] > 0.02 && span[1] < 0.98 && span[1] - span[0] > 0.8, `the letters are whole (paint from ${span})`);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

// The message painted on the runway (#33): GET IN TOUCH! above the address (Robert, 2026-12-11,
// #100), two lines of the same letter height in Barlow Condensed (Robert, 2026-12-09), white on a
// clear ground, each whole inside the image, so none of it is cut off.
test('the runway reads GET IN TOUCH! above HELLO@TINGEESE.DEV in Barlow Condensed, whole', async () => {
  const svg = drawings.address();
  assert.deepEqual([...svg.matchAll(/>([^<>\n]+)<\/text>/g)].map((m) => m[1]), ['GET IN TOUCH!', 'HELLO@TINGEESE.DEV']);
  assert.match(svg, /font-family="Barlow Condensed"/);
  assert.equal(new Set([...svg.matchAll(/font-size="([^"]+)"/g)].map((m) => m[1])).size, 1, 'one letter height');
  assert.doesNotMatch(svg, /<rect/, 'no ground');
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(['address'], out);
    const entry = manifest.placards.address;
    assert.deepEqual(ihdr(join(out, entry.file)), { width: 4096, height: 851, colourType: 6 });
    // Where the paint starts and ends along a row, as shares of the image's width; null if the row is clear.
    const span = (at) => decode(join(out, entry.file),
      `const d = g.getImageData(0, Math.round(c.height * ${at}), c.width, 1).data;
       const a = [...d].filter((_, i) => i % 4 === 3);
       const first = a.findIndex((v) => v > 128);
       return first < 0 ? null : [first / c.width, a.findLastIndex((v) => v > 128) / c.width];`);
    // Along the middle of each line's letters, the paint starts and ends inside the image, with a
    // margin at each end. The address spans most of the width; the words above it are shorter, and
    // centred on it.
    const [top, foot] = [await span(0.25), await span(0.75)];
    assert.ok(foot[0] > 0.01 && foot[1] < 0.99, `the address is whole (paint from ${foot})`);
    assert.ok(foot[1] - foot[0] > 0.7, 'the address fills most of its width');
    assert.ok(top[0] > foot[0] + 0.05 && top[1] < foot[1] - 0.05, `the words above are the shorter line (paint from ${top})`);
    assert.ok(Math.abs(top[0] + top[1] - 1) < 0.01, `the words above are centred (paint from ${top})`);
    // Clear asphalt between the lines and at the head and the foot.
    for (const at of [0.01, 0.5, 0.99]) assert.equal(await span(at), null, `paint at ${at} of the height`);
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

// The mark (#34): Robert chose it (2026-12-11) from design/mark-options.html. TIN GEESE in Josefin
// Sans SemiBold with the goose, in the band's blue with a yellow block shade. Nothing in it is drawn
// here: the goose is the published outline, and the letters are the typeface's.
const MARKS = ['mark_nose', 'mark_nose_starboard', 'mark_hangar'];
const publishedGoose = () => {
  const svg = readFileSync(resolve(import.meta.dirname, '..', 'blender', 'brand', 'goose.svg'), 'utf8');
  return [...svg.matchAll(/<path d="([^"]+)"/g)].map((m) => m[1].replace(/\s+/g, ' '));
};

test('the mark is the published goose and TIN GEESE in Josefin Sans, in blue with a yellow shade', () => {
  const [bird] = publishedGoose();
  assert.equal(GOOSE.d, bird, 'the outline is the file\'s, unchanged');
  for (const id of MARKS) {
    const svg = drawings[id]();
    const paths = [...svg.matchAll(/<path ([^>]*)>/g)].map((m) => m[1]);
    const geese = paths.filter((a) => a.includes('class="goose"'));
    assert.equal(geese.length, MARK.steps + 1, `${id}: the goose and its shade`);
    for (const a of geese) assert.ok(a.includes(` d="${bird}"`), `${id}: a goose that is not the published outline`);
    // Any other path is a line the name is set along, and paints nothing.
    for (const a of paths.filter((x) => !geese.includes(x))) assert.match(a, /fill="none"/, id);
    assert.doesNotMatch(svg, /<(rect|circle|ellipse|polygon|polyline|line|image|use)\b/, `${id}: nothing else is drawn`);
    const set = [...svg.matchAll(/>([^<>\n]+)<\/text(Path)?>/g)].map((m) => m[1]);
    const name = id === 'mark_hangar' ? ['TIN', 'GEESE'] : ['TIN GEESE'];
    assert.deepEqual(set, Array.from({ length: MARK.steps + 1 }, () => name).flat(), id);
    assert.match(svg, /font-family="Josefin Sans" font-weight="600"/);
    assert.doesNotMatch(svg, /font-family="(?!Josefin Sans")/, `${id}: one typeface`);
    assert.deepEqual([...new Set([...svg.matchAll(/fill="(#[0-9a-f]+)"/g)].map((m) => m[1]))].sort(), ['#1c3f7d', '#f5d76e'], id);
  }
  // The goose flies forward on both sides: unmirrored on the port side, mirrored on the starboard.
  assert.doesNotMatch(drawings.mark_nose(), /scale\(-/);
  assert.match(drawings.mark_nose_starboard(), /class="goose" transform="translate\([^)]*\) scale\(-/);
  assert.deepEqual([MARK.ink, MARK.shade], ['#1c3f7d', '#f5d76e']);
});

test('the mark\'s measures of Josefin Sans and of the goose are the browser\'s', async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.setContent(`<!DOCTYPE html><style>${FONT_CSS}</style><svg xmlns="http://www.w3.org/2000/svg">`
      + `<path id="goose" d="${GOOSE.d}"/></svg>`);
    const got = await page.evaluate(async (words) => {
      await document.fonts.load('600 100px "Josefin Sans"');
      const g = document.createElement('canvas').getContext('2d');
      g.font = '600 100px "Josefin Sans"';
      const b = document.getElementById('goose').getBBox(); // in tenths of the file's units, y upwards
      return {
        loaded: document.fonts.check('600 100px "Josefin Sans"'),
        caps: g.measureText('H').actualBoundingBoxAscent / 100,
        runs: Object.fromEntries(words.map((w) => [w, g.measureText(w).width / 100])),
        goose: { x: b.x / 10, y: 880 - (b.y + b.height) / 10, w: b.width / 10, h: b.height / 10 },
      };
    }, ['TIN GEESE', 'TIN', 'GEESE']);
    assert.ok(got.loaded, 'Josefin Sans loaded');
    const near = (a, b, what) => assert.ok(Math.abs(a - b) <= 0.003 * Math.abs(b), `${what}: ${a}, not ${b}`);
    near(JOSEFIN.caps, got.caps, 'the capitals\' height');
    for (const [w, run] of Object.entries(got.runs)) near(JOSEFIN[w], run, w);
    for (const k of ['w', 'h']) near(GOOSE[k], got.goose[k], `the goose's ${k}`);
    for (const k of ['x', 'y']) assert.ok(Math.abs(GOOSE[k] - got.goose[k]) < 0.5, `the goose's ${k}`);
  } finally {
    await browser.close();
  }
});

test('the mark renders whole on a clear ground, the goose ahead of the name on each side', async () => {
  const out = mkdtempSync(join(tmpdir(), 'faces-'));
  try {
    const manifest = await render(MARKS, out);
    for (const id of MARKS) {
      const entry = manifest.placards[id];
      assert.deepEqual([entry.file, entry.paint, entry.age], [`${id}.png`, `${id}-paint.png`, undefined]);
      assert.equal(ihdr(join(out, entry.file)).colourType, 6, 'colour with alpha');
      // No paint on the image's border, and the paint's middle along it: the goose is taller than
      // the letters, so the rows above the letters hold only the goose.
      const [border, share, wing] = await decode(join(out, entry.file),
        `const d = g.getImageData(0, 0, c.width, c.height).data; let b = 0; let n = 0; let sx = 0; let sn = 0;
         const top = [];
         for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
           if (d[(y * c.width + x) * 4 + 3] < 8) continue;
           n++; top.push([x, y]);
           if (x < 8 || y < 8 || x >= c.width - 8 || y >= c.height - 8) b++;
         }
         const y0 = Math.min(...top.map((p) => p[1]).filter((_, i) => i % 97 === 0));
         for (const [x, y] of top) if (y < y0 + 0.25 * c.height) { sx += x; sn++; }
         return [b, n / (c.width * c.height), sx / sn / c.width];`);
      assert.equal(border, 0, `${id} is cut off`);
      assert.ok(share > 0.15, `${id} has little paint (${share})`);
      const where = { mark_nose: [0.1, 0.3], mark_nose_starboard: [0.7, 0.9], mark_hangar: [0.4, 0.6] }[id];
      assert.ok(wing > where[0] && wing < where[1], `${id}: the goose's wing is at ${wing.toFixed(2)} of the width`);
      const paint = await pixel(join(out, entry.paint), 2, 2);
      assert.equal(paint[0], 0, 'no paint at the corner of the mask');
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
