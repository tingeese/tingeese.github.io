// Checks the instrument faces script (scripts/instrument-faces.mjs): every instrument and placard in
// blender/flight_deck/instruments.json has a drawing, a face renders at full size with alpha, the
// plate reads NC2021 and no drawing carries a maker's name. Run with `npm run check:faces`
// (`node --test "scripts/*.test.mjs"`).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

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

test('no maker names', () => {
  for (const id of ids) {
    for (const part of parts(id)) {
      for (const layer of ['color', 'paint', 'lume', 'age']) {
        assert.doesNotMatch(drawings[id]({ part, layer }), /pioneer|kollsman|weston|ford/i, `${id} ${part} ${layer}`);
      }
    }
  }
});
