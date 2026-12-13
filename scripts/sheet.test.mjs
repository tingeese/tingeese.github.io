// Checks the sheet at A and B (#111): the dimension lines and the ground line in site/index.html
// against the numbers the model's build writes, blender/sheet.json (blender/aircraft.py's sheet()),
// so the page cannot drift from the model again: the SVG's numbers were copied by hand three
// times, and the ground line was missed each time. Run with `npm run check:faces`
// (`node --test "scripts/*.test.mjs"`), part of `npm run check`.
//
// Each dimension in the SVG is a <g> named for what it measures (span, length, height), holding
// its extension lines (.ext), its dimension line (.line), its arrowheads (.head) and its figure.
// The extension lines stand at the model's extreme points, the dimension line runs between them,
// the arrowheads' tips are on its ends and the figure is the one lettered. At B the ground line
// (.datum) stands at the ground, and is also the height's lower extension line.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const sheet = JSON.parse(readFileSync(join(root, 'blender', 'sheet.json'), 'utf8'));
const html = readFileSync(join(root, 'site', 'index.html'), 'utf8');

// Both are to a tenth of a frame unit: they agree to half of that.
const NEAR = 0.051;
// An extension line stops short of the point it measures from, by a gap of at least GAP[0] and at
// most GAP[1] frame units, so it does not touch the drawing; the gap is larger where the line must
// pass a propeller or the gear on its way (B's nose).
const GAP = [3, 140];

// The element that starts at `open`, to its matching close tag.
function element(text, open) {
  const start = text.indexOf(open);
  if (start < 0) return null;
  const tag = open.match(/^<(\w+)/)[1];
  const re = new RegExp(`<${tag}\\b|</${tag}>`, 'g');
  re.lastIndex = start + 1;
  let depth = 1;
  for (let m; (m = re.exec(text)); ) {
    depth += m[0].startsWith('</') ? -1 : 1;
    if (depth === 0) return text.slice(start, m.index + m[0].length);
  }
  return null;
}

// A path's subpaths, each as its absolute points: M, L, H and V absolute, l, h and v relative, z.
function subpaths(d) {
  const out = [];
  let x = 0;
  let y = 0;
  for (const [, cmd, args] of d.matchAll(/([MLHVZmlhvz])([^MLHVZmlhvz]*)/g)) {
    const n = args.trim() ? args.trim().split(/[\s,]+/).map(Number) : [];
    if (cmd === 'M') {
      [x, y] = n;
      out.push([[x, y]]);
      continue;
    }
    if (cmd === 'z' || cmd === 'Z') continue;
    if (cmd === 'L') [x, y] = n;
    else if (cmd === 'l') [x, y] = [x + n[0], y + n[1]];
    else if (cmd === 'H') x = n[0];
    else if (cmd === 'h') x += n[0];
    else if (cmd === 'V') y = n[0];
    else if (cmd === 'v') y += n[0];
    out.at(-1).push([x, y]);
  }
  return out;
}

const paths = (g, cls) =>
  [...g.matchAll(new RegExp(`<path class="${cls}" d="([^"]*)"`, 'g'))].flatMap((m) => subpaths(m[1]));

const text = (g) => g.match(/<text\b[^>]*>([^<]*)<\/text>/)?.[1];

function group(stop, name) {
  const dim = element(html, `<g class="dim dim-${stop}">`);
  assert.ok(dim, `site/index.html has the dimension lines at ${stop.toUpperCase()}`);
  const g = element(dim, `<g class="${name}">`);
  assert.ok(g, `the dimension lines at ${stop.toUpperCase()} have the ${name}`);
  return { dim, g };
}

const near = (a, b, what) => assert.ok(Math.abs(a - b) <= NEAR, `${what}: the page has ${a}, the model ${b}`);

// A dimension measured along axis (0, x; 1, y) between the model's points `from` and `to`, with
// its extension lines across that axis. Returns where its dimension line runs across it.
function dimension(g, from, to, axis, label, ends = [from, to]) {
  const across = 1 - axis;
  const [line, ...extra] = paths(g, 'line');
  assert.equal(extra.length, 0, `${label}: one dimension line`);
  assert.equal(line.length, 2, `${label}: the dimension line is straight`);
  near(line[0][across], line[1][across], `${label}: the dimension line runs along the measure`);
  const c = line[0][across];
  near(Math.min(line[0][axis], line[1][axis]), from[axis], `${label}: the dimension line's start`);
  near(Math.max(line[0][axis], line[1][axis]), to[axis], `${label}: the dimension line's end`);
  const heads = paths(g, 'head').map((p) => p[0]);
  assert.equal(heads.length, 2, `${label}: two arrowheads`);
  for (const p of [from, to]) {
    assert.ok(
      heads.some((h) => Math.abs(h[axis] - p[axis]) <= NEAR && Math.abs(h[across] - c) <= NEAR),
      `${label}: an arrowhead's tip on the dimension line at ${p[axis]}`,
    );
  }
  const ext = paths(g, 'ext');
  assert.equal(ext.length, ends.length, `${label}: ${ends.length} extension line(s)`);
  for (const p of ends) {
    const e = ext.find((s) => s.every((q) => Math.abs(q[axis] - p[axis]) <= NEAR));
    assert.ok(e, `${label}: an extension line at ${p[axis]}, the model's ${p === from ? 'first' : 'last'} point`);
    assert.equal(e.length, 2, `${label}: the extension line at ${p[axis]} is straight`);
    const [a, b] = e.map((q) => q[across]).sort((u, v) => u - v);
    assert.ok(a <= c && c <= b, `${label}: the extension line at ${p[axis]} reaches the dimension line`);
    const gap = Math.min(Math.abs(a - p[across]), Math.abs(b - p[across]));
    const inside = a < p[across] && p[across] < b;
    assert.ok(
      !inside && gap >= GAP[0] && gap <= GAP[1],
      `${label}: the extension line at ${p[axis]} stops ${GAP[0]} to ${GAP[1]} units short of the model's point ` +
        `(${p[across]}), not at ${a} to ${b}`,
    );
  }
  return c;
}

test('the sheet\'s numbers are the model\'s, for every line', () => {
  for (const [stop, lines] of [['drawing', ['span', 'length']], ['structure', ['length', 'height']]]) {
    for (const line of lines) assert.ok(sheet[stop][line], `blender/sheet.json has ${stop}'s ${line}`);
  }
  assert.ok(Number.isFinite(sheet.structure.ground));
});

test('A\'s span runs between the wingtips, lettered with the span', () => {
  const { g } = group('a', 'span');
  const s = sheet.drawing.span;
  dimension(g, s.from.at, s.to.at, 0, 'A\'s span');
  assert.equal(text(g), sheet.lettered.span);
});

test('A\'s length runs from the nose to the tail, lettered with the length', () => {
  const { g } = group('a', 'length');
  const s = sheet.drawing.length;
  dimension(g, s.from.at, s.to.at, 1, 'A\'s length');
  assert.equal(text(g), sheet.lettered.length);
});

test('A\'s centreline is the aircraft\'s', () => {
  const { dim } = group('a', 'span');
  const datum = paths(dim, 'datum');
  assert.equal(datum.length, 1, 'one centreline');
  const s = sheet.drawing.span;
  for (const p of datum[0]) near(p[0], (s.from.at[0] + s.to.at[0]) / 2, 'A\'s centreline');
});

test('B\'s ground line is at the wheels', () => {
  const { dim } = group('b', 'length');
  const datum = paths(dim, 'datum');
  assert.equal(datum.length, 1, 'one ground line');
  for (const p of datum[0]) near(p[1], sheet.structure.ground, 'B\'s ground line');
  // The wheels stand on the ground: the drawing's lowest point is within a unit of it.
  assert.ok(Math.abs(sheet.structure.lowest.at[1] - sheet.structure.ground) <= 1, 'the wheels are on the ground');
});

test('B\'s length runs from the nose to the tail, lettered with the length', () => {
  const { g } = group('b', 'length');
  const s = sheet.structure.length;
  dimension(g, s.from.at, s.to.at, 0, 'B\'s length');
  assert.equal(text(g), sheet.lettered.length);
});

test('B\'s height runs from the ground line to the top, lettered with the height', () => {
  const { dim, g } = group('b', 'height');
  const top = sheet.structure.height.top.at;
  const ground = [top[0], sheet.structure.ground];
  // Its lower extension line is the ground line, which must reach past its dimension line.
  const c = dimension(g, top, ground, 1, 'B\'s height', [top]);
  const datum = paths(dim, 'datum')[0];
  const xs = datum.map((p) => p[0]).sort((a, b) => a - b);
  assert.ok(xs[0] <= c && c <= xs[1], 'the ground line reaches the height\'s dimension line');
  assert.equal(text(g), sheet.lettered.height);
});
