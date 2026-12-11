// Checks the frame encoder (scripts/encode-frames.mjs) against small sets of masters it makes
// itself: the tiers chosen for a set, every tier of every frame written at its size and in its
// format, the manifest in the format the page's frame player reads, the stop on a master that is
// missing or the wrong size, encoding only what is stale, and the measured sizes. Run with
// `npm run check:faces` (`node --test "scripts/*.test.mjs"`).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';

import sharp from 'sharp';

import { encode, files, masters, measure, tiersFor } from './encode-frames.mjs';

const height = (w) => Math.round(w / 1.44 / 2) * 2;

// A set of masters as blender/aircraft.py --frames writes it: two stops, one move of two frames
// between them and one loop of two frames, 16-bit PNG.
const sequence = (still, move) => ({
  format: 1,
  aspect: 1.44,
  fps: 24,
  widths: { still, move },
  stops: ['drawing', 'structure'],
  moves: [{ from: 'drawing', to: 'structure', name: 'drawing-structure', frames: 2, ms: 125 }],
  loops: [{ stop: 'structure', frames: 2, ms: 83 }],
  samples: 64,
  lines: 'single',
  commit: 'abc1234',
});

async function makeSet(t, still, move) {
  const root = mkdtempSync(join(tmpdir(), 'frames-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const seq = sequence(still, move);
  mkdirSync(join(root, 'masters'), { recursive: true });
  writeFileSync(join(root, 'masters', 'sequence.json'), JSON.stringify(seq));
  for (const [i, m] of masters(seq).entries()) {
    const file = join(root, 'masters', m.path);
    mkdirSync(dirname(file), { recursive: true });
    // A gradient, a different colour for each frame, so the files differ in size and content.
    const w = m.width;
    const h = height(w);
    const row = Buffer.alloc(w * 3 * 2);
    for (let x = 0; x < w; x++) {
      for (let c = 0; c < 3; c++) row.writeUInt16LE(Math.round((65535 * x * ((i + c) % 3 + 1)) / (3 * w)), (x * 3 + c) * 2);
    }
    const raw = Buffer.concat(Array.from({ length: h }, () => row));
    await sharp(raw, { raw: { width: w, height: h, channels: 3, depth: 'ushort' } }).png().toFile(file);
  }
  return root;
}

test('the tiers are the plan\'s that are no wider than the masters', () => {
  assert.deepEqual(tiersFor(sequence(2560, 1440)), { still: [1280, 1920, 2560], move: [960, 1440] });
  assert.deepEqual(tiersFor(sequence(1920, 1440)), { still: [1280, 1920], move: [960, 1440] });
  assert.deepEqual(tiersFor(sequence(1280, 960)), { still: [1280], move: [960] });
  // Masters narrower than the smallest tier, for a quick look: their own width.
  assert.deepEqual(tiersFor(sequence(640, 480)), { still: [640], move: [480] });
});

test('the masters a sequence names', () => {
  assert.deepEqual(masters(sequence(1280, 960)), [
    { kind: 'still', path: 'stills/drawing.png', width: 1280 },
    { kind: 'still', path: 'stills/structure.png', width: 1280 },
    { kind: 'move', path: 'moves/drawing-structure/001.png', width: 960 },
    { kind: 'move', path: 'moves/drawing-structure/002.png', width: 960 },
    { kind: 'loop', path: 'loops/structure/001.png', width: 1280 },
    { kind: 'loop', path: 'loops/structure/002.png', width: 1280 },
  ]);
});

test('writes every tier of every frame and the manifest the player reads', async (t) => {
  const root = await makeSet(t, 1920, 960);
  const result = await encode(root, { format: 'webp' });
  const to = join(root, 'frames');
  assert.equal(result.to, to);

  const manifest = JSON.parse(readFileSync(join(to, 'manifest.json'), 'utf8'));
  assert.deepEqual(manifest, {
    format: 1,
    aspect: 1.44,
    tiers: { still: [1280, 1920], move: [960] },
    stills: { drawing: 'stills/{w}/drawing.webp', structure: 'stills/{w}/structure.webp' },
    moves: [{ from: 'drawing', to: 'structure', frames: 2, ms: 125, src: 'moves/{w}/drawing-structure/{n}.webp' }],
    loops: [{ stop: 'structure', frames: 2, ms: 83, src: 'loops/{w}/structure/{n}.webp' }],
  });

  // Two stills and two loop frames at two tiers, two move frames at one.
  const listed = files(manifest);
  assert.equal(listed.length, 10);
  assert.equal(result.encoded, 10);
  for (const f of listed) {
    const meta = await sharp(join(to, f.path)).metadata();
    assert.equal(meta.format, 'webp', f.path);
    assert.equal(meta.width, f.width, f.path);
    assert.equal(meta.height, height(f.width), f.path);
  }
  assert.ok(listed.some((f) => f.path === 'stills/1280/drawing.webp'));
  assert.ok(listed.some((f) => f.path === 'moves/960/drawing-structure/002.webp'));
  assert.ok(listed.some((f) => f.path === 'loops/1920/structure/001.webp'));
});

test('encodes only what is missing or older than its master', async (t) => {
  const root = await makeSet(t, 1280, 960);
  assert.equal((await encode(root, { format: 'webp' })).encoded, 6);
  assert.equal((await encode(root, { format: 'webp' })).encoded, 0);
  const soon = new Date(Date.now() + 60_000);
  utimesSync(join(root, 'masters', 'stills', 'drawing.png'), soon, soon);
  assert.equal((await encode(root, { format: 'webp' })).encoded, 1);
});

test('stops on a missing master, and writes no manifest', async (t) => {
  const root = await makeSet(t, 1280, 960);
  rmSync(join(root, 'masters', 'moves', 'drawing-structure', '002.png'));
  await assert.rejects(encode(root, { format: 'webp' }), /moves\/drawing-structure\/002\.png/);
  assert.equal(existsSync(join(root, 'frames', 'manifest.json')), false);

  // To look at part of a sweep in the page: the manifest still names every frame.
  const result = await encode(root, { format: 'webp', allowMissing: true });
  assert.equal(result.encoded, 5);
  assert.deepEqual(result.missing, ['moves/drawing-structure/002.png']);
  const manifest = JSON.parse(readFileSync(join(root, 'frames', 'manifest.json'), 'utf8'));
  assert.equal(manifest.moves[0].frames, 2);
});

test('stops on a master of the wrong size', async (t) => {
  const root = await makeSet(t, 1280, 960);
  await sharp({ create: { width: 640, height: 444, channels: 3, background: '#123' } })
    .png()
    .toFile(join(root, 'masters', 'stills', 'structure.png'));
  await assert.rejects(encode(root, { format: 'webp' }), /stills\/structure\.png.*640 × 444.*1280 × 888/s);
});

test('stops without a sequence', async (t) => {
  const root = mkdtempSync(join(tmpdir(), 'frames-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  await assert.rejects(encode(root, { format: 'webp' }), /sequence\.json/);
});

test('writes AVIF unless told otherwise, and to another folder when given one', async (t) => {
  const root = await makeSet(t, 320, 240);
  const to = join(root, 'frames-avif');
  const result = await encode(root, { to });
  assert.equal(result.encoded, 6);
  const manifest = JSON.parse(readFileSync(join(to, 'manifest.json'), 'utf8'));
  assert.deepEqual(manifest.tiers, { still: [320], move: [240] });
  assert.equal(manifest.stills.drawing, 'stills/{w}/drawing.avif');
  const meta = await sharp(join(to, 'moves', '240', 'drawing-structure', '001.avif')).metadata();
  assert.equal(meta.format, 'heif');
  assert.equal(meta.compression, 'av1');
  assert.equal(meta.width, 240);
});

test('refuses a format it does not write', async (t) => {
  const root = await makeSet(t, 320, 240);
  await assert.rejects(encode(root, { format: 'jpeg' }), /webp or avif/);
});

test('measures each tier and what a visit downloads', async (t) => {
  const root = await makeSet(t, 1920, 960);
  const { to } = await encode(root, { format: 'webp' });
  const sizes = await measure(to);
  const bytes = (...parts) => statSync(join(to, ...parts)).size;

  const stills1280 = bytes('stills', '1280', 'drawing.webp') + bytes('stills', '1280', 'structure.webp');
  const loops1280 = bytes('loops', '1280', 'structure', '001.webp') + bytes('loops', '1280', 'structure', '002.webp');
  const moves960 = bytes('moves', '960', 'drawing-structure', '001.webp') + bytes('moves', '960', 'drawing-structure', '002.webp');
  assert.deepEqual(sizes.tiers.still[1280], { stills: { files: 2, bytes: stills1280 }, loops: { files: 2, bytes: loops1280 } });
  assert.deepEqual(sizes.tiers.move[960], { moves: { files: 2, bytes: moves960 } });

  // One visit for each still tier, narrowest first, with the move tier the plan pairs with it (the
  // widest move tier when there are fewer of them), and the stills alone with reduced motion.
  assert.deepEqual(
    sizes.visits.map((v) => [v.still, v.move]),
    [[1280, 960], [1920, 960]],
  );
  assert.equal(sizes.visits[0].bytes, stills1280 + loops1280 + moves960);
  assert.equal(sizes.visits[0].reduced, stills1280);
  assert.equal(sizes.total.files, 10);
  const manifest = JSON.parse(readFileSync(join(to, 'manifest.json'), 'utf8'));
  assert.equal(sizes.total.bytes, files(manifest).reduce((n, f) => n + bytes(f.path), 0));
  assert.deepEqual(JSON.parse(readFileSync(join(to, 'sizes.json'), 'utf8')).visits, sizes.visits);
});
