// Draws the flight deck's printed artwork (#30): the instrument faces, their needles, the attitude
// indicator's ball, the placards and the registration plate; and the registration painted on the
// skin (#31), on the aft fuselage and, at a size of its own, on the top of the starboard wing
// (#114), the address painted on the runway (#33), the workshop's lettering (#82) and the mark on
// the nose and the hangar (#34: the goose and the name). Each is drawn as SVG from the list in blender/flight_deck/instruments.json and rendered
// by Playwright's Chromium into the git-ignored renders/faces/, with masks for the Blender materials
// and faces.json, which lists every file. The registration, the address, the workshop's lettering and the mark have a colour image and a paint mask only.
//
// Usage: npm run faces                      renders everything into renders/faces/
//        npm run faces -- --sheet FILE      also writes a contact sheet of the faces at rest
//
// Each face is a 1000-unit square, its dial a disc of radius 500 at the centre, drawn at 4096 px:
//   <id>.png          the face's colour, transparent outside the dial
//   <id>-paint.png    white where there is printed paint (scales, numerals, legends, arcs)
//   <id>-lume.png     white where the paint is luminous
//   <id>-age.png      how much the face has yellowed and worn, black for none
//   <id>-needle.png   the main needle, pointing up, cut to a strip round it; its pivot's pixel is
//                     in faces.json. Further needles are <id>-needle-<name>.png
// The colour faces are 4096 px; the masks and needles 2048 px to the dial (MASK).
// The masks are the same SVG with a style switched (layerCss). Angles in faces.json are degrees
// clockwise from twelve o'clock, as seen from the front. No face carries a maker's name.

import { chromium } from '@playwright/test';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const ROOT = resolve(import.meta.dirname, '..');
const LIST = JSON.parse(readFileSync(join(ROOT, 'blender', 'flight_deck', 'instruments.json'), 'utf8'));
const OUT = join(ROOT, 'renders', 'faces');
const FONT_DIR = join(ROOT, 'site', 'fonts', 'barlow-condensed');
const BARLOW_FILE = join(ROOT, 'site', 'fonts', 'barlow', 'Barlow-600.woff2');
const JOSEFIN_FILE = join(ROOT, 'site', 'fonts', 'josefin-sans', 'JosefinSans-wght.ttf');
// The panel's width, from layout.py, to place the engine headers over their columns.
const PANEL_W = (() => {
  const layout = readFileSync(join(ROOT, 'blender', 'flight_deck', 'layout.py'), 'utf8');
  const found = /^PANEL_W = ([\d.]+)/m.exec(layout);
  if (!found) throw new Error('instrument-faces: no "PANEL_W = <metres>" line in blender/flight_deck/layout.py');
  return Number(found[1]);
})();

export const SIZE = 4096; // the colour faces and placards, on the long side
export const MASK = 2048; // the masks and needles: Blender holds every image as 8-bit RGBA (R16)
const C = 500; // the dial's centre, in face units
const FIELD_FT = 650; // the field's height, which the altimeter reads at rest
const AMBIENT_C = 22; // the thermometers' reading at rest

// Colours. The print is a slightly warm off-white, the luminous paint a little yellower.
const INK = {
  face: '#141414', faceEdge: '#0c0c0c', print: '#e9e4d6', lume: '#e0d9b2',
  green: '#3f8a4d', yellow: '#d6aa2c', red: '#c03a2d',
  sky: '#4f86b8', skyHigh: '#2c5a8c', ground: '#7a5434', groundLow: '#4f3520',
};
const FONT = "'Barlow Condensed'";

// ---------------------------------------------------------------------------------------------
// Geometry and SVG helpers

const f = (n) => Number(n.toFixed(2));
// The point at radius r and angle a (degrees clockwise from up) about the dial's centre.
function pol(r, a, cx = C, cy = C) {
  const t = (a * Math.PI) / 180;
  return [f(cx + r * Math.sin(t)), f(cy - r * Math.cos(t))];
}
function arc(r, a0, a1) {
  const [x0, y0] = pol(r, a0);
  const [x1, y1] = pol(r, a1);
  return `M${x0} ${y0}A${r} ${r} 0 ${Math.abs(a1 - a0) > 180 ? 1 : 0} ${a1 > a0 ? 1 : 0} ${x1} ${y1}`;
}
// An annular sector from angle a0 to a1 between radii r0 and r1.
function sector(r0, r1, a0, a1) {
  const [x0, y0] = pol(r1, a0);
  const [x1, y1] = pol(r1, a1);
  const [x2, y2] = pol(r0, a1);
  const [x3, y3] = pol(r0, a0);
  const big = Math.abs(a1 - a0) > 180 ? 1 : 0;
  return `M${x0} ${y0}A${r1} ${r1} 0 ${big} 1 ${x1} ${y1}L${x2} ${y2}A${r0} ${r0} 0 ${big} 0 ${x3} ${y3}Z`;
}
function text(x, y, s, size, { cls = 'paint', weight = 600, anchor = 'middle', spacing = 0, fill = INK.print, rotate = 0 } = {}) {
  const t = rotate ? ` transform="rotate(${rotate} ${x} ${y})"` : '';
  return `<text class="${cls}" x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}"` +
    ` dominant-baseline="central" letter-spacing="${spacing}" fill="${fill}"${t}>${s}</text>`;
}
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');

// A seeded random number generator, so a face's wear is the same on every run.
function random(seedText) {
  let h = 2166136261;
  for (const ch of seedText) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// A scale: values v0 to v1 laid from angle a0 to a1. Piecewise when given more stops.
function scale(...stops) {
  const at = (v) => {
    for (let i = 1; i < stops.length; i += 1) {
      const [va, aa] = stops[i - 1];
      const [vb, ab] = stops[i];
      if (v <= vb || i === stops.length - 1) return aa + ((v - va) / (vb - va)) * (ab - aa);
    }
    return stops[0][1];
  };
  return { at, v0: stops[0][0], v1: stops.at(-1)[0], a0: stops[0][1], a1: stops.at(-1)[1] };
}

// Graduations: tick marks every `step` from `from` to `to`, skipping values `skip` already marks.
function ticks(sc, { from = sc.v0, to = sc.v1, step, r0, r1 = 430, w, skip = [], cls = 'paint' }) {
  const out = [];
  const n = Math.round((to - from) / step);
  for (let i = 0; i <= n; i += 1) {
    const v = from + i * step;
    if (skip.some((s) => Math.abs(((v - from) / s) - Math.round((v - from) / s)) < 1e-6)) continue;
    const [x0, y0] = pol(r0, sc.at(v));
    const [x1, y1] = pol(r1, sc.at(v));
    out.push(`M${x0} ${y0}L${x1} ${y1}`);
  }
  return `<path class="${cls}" d="${out.join('')}" stroke="${INK.print}" stroke-width="${w}" fill="none"/>`;
}
function numerals(sc, values, r, size, { label = (v) => String(v), cls = 'paint lume', fill = INK.lume, weight = 600 } = {}) {
  return values.map((v) => {
    const [x, y] = pol(r, sc.at(v));
    return text(x, y, label(v), size, { cls, fill, weight });
  }).join('');
}
// A coloured range arc on the outside of the graduations, under the ticks.
function band(sc, v0, v1, color, r0 = 418, r1 = 444) {
  return `<path class="paint" d="${sector(r0, r1, sc.at(v0), sc.at(v1))}" fill="${color}"/>`;
}
// A radial limit line, such as the never-exceed speed.
function limit(sc, v, color = INK.red, r0 = 360, r1 = 450, w = 11) {
  const [x0, y0] = pol(r0, sc.at(v));
  const [x1, y1] = pol(r1, sc.at(v));
  return `<path class="paint" d="M${x0} ${y0}L${x1} ${y1}" stroke="${color}" stroke-width="${w}" fill="none"/>`;
}
// A legend: lines of small capitals centred on the dial from y0, line by line.
function legend(lines, y0, size = 36, x = C, gap = 1.25, weight = 500) {
  return lines.map((l, i) => text(x, f(y0 + i * size * gap), esc(l), size, { weight, spacing: size * 0.06 })).join('');
}
// The json legend broken into lines before each of the given words.
function split(legendText, ...breaks) {
  let lines = [legendText];
  for (const b of breaks) {
    lines = lines.flatMap((l) => {
      const i = l.indexOf(b);
      return i > 0 ? [l.slice(0, i).trim(), l.slice(i).trim()] : [l];
    });
  }
  return lines;
}

// A slotted screw head printed on the face where the dial is held to the movement: domed nickel.
function screw(x, y, r, slot) {
  return `<g class="screw"><circle cx="${x}" cy="${y}" r="${r + 2.5}" fill="#050505"/>` +
    `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#nickel)"/>` +
    `<path d="M${f(x - r * 0.92)} ${y}L${f(x + r * 0.92)} ${y}" stroke="#1d1d1b" stroke-width="${f(r * 0.26)}"` +
    ` transform="rotate(${slot} ${x} ${y})"/></g>`;
}
function screws(angles, rnd, r = 470, size = 15) {
  return angles.map((a) => screw(...pol(r, a), size, Math.round(rnd() * 180))).join('');
}

// ---------------------------------------------------------------------------------------------
// Layers. The masks are the same drawing with this style switched in.

function layerCss(layer) {
  if (layer === 'color') return '.age-only{display:none}';
  const colorOnly = '.color-only{display:none}';
  const grey = { paint: ['#fff', '#000'], lume: ['#000', '#fff'], age: ['#3a3a3a', '#7a7a7a'] }[layer];
  return `.art *{fill:#000!important;stroke:#000!important}
    .art .paint,.art .paint *{fill:${grey[0]}!important;stroke:${grey[0]}!important}
    .art .lume,.art .lume *{fill:${layer === 'paint' ? '#fff' : grey[1]}!important;stroke:${layer === 'paint' ? '#fff' : grey[1]}!important}
    .art [fill=none]{fill:none!important}.art [stroke=none]{stroke:none!important}
    ${colorOnly}${layer === 'age' ? '' : '.age-only{display:none}'}`;
}

const DEFS = `
  <radialGradient id="faceGround" cx="0.5" cy="0.45" r="0.55">
    <stop offset="0" stop-color="${INK.face}"/><stop offset="0.85" stop-color="${INK.face}"/>
    <stop offset="1" stop-color="${INK.faceEdge}"/></radialGradient>
  <radialGradient id="nickel" cx="0.38" cy="0.32" r="0.75">
    <stop offset="0" stop-color="#e4e2dc"/><stop offset="0.45" stop-color="#9c9a94"/>
    <stop offset="1" stop-color="#3e3d3a"/></radialGradient>
  <radialGradient id="hub" cx="0.4" cy="0.35" r="0.7">
    <stop offset="0" stop-color="#5a5a58"/><stop offset="0.6" stop-color="#1f1f1e"/>
    <stop offset="1" stop-color="#0a0a0a"/></radialGradient>
  <radialGradient id="ageEdge" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="#101010"/><stop offset="0.7" stop-color="#181818"/>
    <stop offset="0.9" stop-color="#2c2c2c"/><stop offset="1" stop-color="#4a4a4a"/></radialGradient>`;

// The yellowing and wear, drawn only in the age layer: more at the rim, under the bezel's gasket,
// in soft uneven patches where the varnish has browned, with a few fine specks and scratches.
function ageOverlay(seed, w = 1000, h = 1000, clip = 'url(#dial)') {
  const rnd = random(`${seed} age`);
  const specks = Array.from({ length: 70 }, () =>
    `<circle cx="${f(rnd() * w)}" cy="${f(rnd() * h)}" r="${f(0.6 + rnd() * 1.8)}" fill="#6e6e6e"/>`).join('');
  const scratches = Array.from({ length: 5 }, () => {
    const x = rnd() * w;
    const y = rnd() * h;
    const a = rnd() * Math.PI;
    const l = 30 + rnd() * 90;
    return `<path d="M${f(x)} ${f(y)}q${f(Math.cos(a) * l / 2)} ${f(Math.sin(a) * l / 2 + 6)} ${f(Math.cos(a) * l)} ${f(Math.sin(a) * l)}"` +
      ' stroke="#4c4c4c" stroke-width="0.7" fill="none"/>';
  }).join('');
  const s = Math.floor(rnd() * 1000);
  return `<g class="age-only" clip-path="${clip}" style="mix-blend-mode:screen">
    <filter id="patches" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse">
      <feTurbulence type="fractalNoise" baseFrequency="${(4.5 / Math.max(w, h)).toPrecision(3)}" numOctaves="4" seed="${s}"/>
      <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  3.2 0 0 0 -1.35"/>
    </filter>
    ${w === h ? `<circle cx="${C}" cy="${C}" r="500" fill="url(#ageEdge)"/>` : `<rect width="${w}" height="${h}" fill="#1c1c1c"/>`}
    <rect width="${w}" height="${h}" filter="url(#patches)" style="opacity:0.16"/>
    ${specks}${scratches}</g>`;
}

// Print is never quite crisp: its edges wander a little and soften. k is the drawing's units per
// face unit (a face is about 10 units to the millimetre).
function ink(w, h, k) {
  return `<filter id="ink" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse">
    <feTurbulence type="fractalNoise" baseFrequency="${f(0.35 / k)}" numOctaves="1" seed="3" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="${f(0.55 * k)}" xChannelSelector="R" yChannelSelector="G"/>
    <feGaussianBlur stdDeviation="${f(0.3 * k)}"/></filter>`;
}
// The fine grain of the face's matt black paint, in the colour only.
function grain(w, h, k) {
  return `<g class="color-only"><filter id="grain" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse">
    <feTurbulence type="fractalNoise" baseFrequency="${f(0.6 / k)}" numOctaves="2" seed="11"/>
    <feColorMatrix type="saturate" values="0"/></filter>
    <rect width="${w}" height="${h}" filter="url(#grain)" style="opacity:0.035"/></g>`;
}

// A whole face: the dial, its artwork and the age overlay, as a standalone SVG.
function faceSvg(id, layer, art, { ground = true, screwAngles = [] } = {}) {
  const px = layer === 'color' ? SIZE : MASK;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="${px}" height="${px}" font-family="${FONT}">
  <defs>${DEFS}${ink(1000, 1000, 1)}<clipPath id="dial"><circle cx="${C}" cy="${C}" r="500"/></clipPath></defs>
  <style>${layerCss(layer)}</style>
  <g class="art" clip-path="url(#dial)">
    ${ground ? `<circle cx="${C}" cy="${C}" r="500" fill="url(#faceGround)"/>${grain(1000, 1000, 0.35)}` : ''}
    <g filter="url(#ink)">${art}</g>${screws(screwAngles, random(`${id} screws`))}
  </g>
  ${ageOverlay(id)}
</svg>`;
}

// ---------------------------------------------------------------------------------------------
// Needles: off-white with a luminous insert, a counterweighted tail and a black hub.

function needleArt(style, length) {
  const L = length;
  const body = INK.print;
  const hub = `<circle cx="${C}" cy="${C}" r="34" fill="url(#hub)"/><circle cx="${C}" cy="${C}" r="11" fill="url(#nickel)"/>`;
  switch (style) {
    case 'sword': // a tapered pointer with a luminous insert and a disc counterweight
      return `<path class="paint" d="M${C - 13} ${C}L${C - 4.5} ${C - L + 22}L${C} ${C - L}L${C + 4.5} ${C - L + 22}L${C + 13} ${C}` +
        `L${C + 8} ${C + 58}L${C - 8} ${C + 58}Z" fill="${body}"/>` +
        `<path class="paint lume" d="M${C - 6} ${C - L * 0.35}L${C - 3} ${C - L + 34}L${C + 3} ${C - L + 34}L${C + 6} ${C - L * 0.35}Z" fill="${INK.lume}"/>` +
        `<circle class="paint" cx="${C}" cy="${C + 60}" r="17" fill="${body}"/>${hub}`;
    case 'arrow': // the altimeter's short, broad thousands pointer
      return `<path class="paint" d="M${C - 18} ${C}L${C - 16} ${C - L + 70}L${C - 34} ${C - L + 70}L${C} ${C - L}L${C + 34} ${C - L + 70}` +
        `L${C + 16} ${C - L + 70}L${C + 18} ${C}L${C + 12} ${C + 70}L${C - 12} ${C + 70}Z" fill="${body}"/>` +
        `<path class="paint lume" d="M${C - 8} ${C - 60}L${C - 8} ${C - L + 80}L${C + 8} ${C - L + 80}L${C + 8} ${C - 60}Z" fill="${INK.lume}"/>${hub}`;
    case 'hour': // a clock's spade hour hand
      return `<path class="paint" d="M${C - 11} ${C + 60}L${C - 11} ${C - L + 95}C${C - 38} ${C - L + 80} ${C - 22} ${C - L + 30} ${C} ${C - L}` +
        `C${C + 22} ${C - L + 30} ${C + 38} ${C - L + 80} ${C + 11} ${C - L + 95}L${C + 11} ${C + 60}Z" fill="${body}"/>` +
        `<path class="paint lume" d="M${C} ${C - L + 22}C${C - 16} ${C - L + 45} ${C - 18} ${C - L + 75} ${C} ${C - L + 82}` +
        `C${C + 18} ${C - L + 75} ${C + 16} ${C - L + 45} ${C} ${C - L + 22}Z" fill="${INK.lume}"/>${hub}`;
    case 'minute': // a clock's long minute hand
      return `<path class="paint" d="M${C - 9} ${C + 70}L${C - 8} ${C - L + 40}L${C} ${C - L}L${C + 8} ${C - L + 40}L${C + 9} ${C + 70}Z" fill="${body}"/>` +
        `<path class="paint lume" d="M${C - 4} ${C - 70}L${C - 4} ${C - L + 50}L${C + 4} ${C - L + 50}L${C + 4} ${C - 70}Z" fill="${INK.lume}"/>${hub}`;
    case 'second': // a fine sweep hand with a counterweight
      return `<path class="paint" d="M${C - 2.2} ${C + 110}L${C - 2.2} ${C - L}L${C + 2.2} ${C - L}L${C + 2.2} ${C + 110}Z" fill="${INK.red}"/>` +
        `<circle class="paint" cx="${C}" cy="${C + 105}" r="13" fill="${INK.red}"/>` +
        `<circle cx="${C}" cy="${C}" r="16" fill="url(#hub)"/><circle cx="${C}" cy="${C}" r="6" fill="url(#nickel)"/>`;
    case 'turn': // the turn needle: long, slender and weighted below the pivot
      return `<path class="paint" d="M${C - 10} ${C}L${C - 3} ${C - L}L${C + 3} ${C - L}L${C + 10} ${C}L${C + 14} ${C + 70}L${C - 14} ${C + 70}Z" fill="${body}"/>` +
        `<path class="paint lume" d="M${C - 4} ${C - L * 0.4}L${C - 2} ${C - L + 12}L${C + 2} ${C - L + 12}L${C + 4} ${C - L * 0.4}Z" fill="${INK.lume}"/>${hub}`;
    default:
      throw new Error(`no needle style ${style}`);
  }
}
// Each needle is cut to a tall strip round it, at the masks' scale: half its width and how far its
// tail reaches below the pivot, in face units.
const NEEDLE_BOX = {
  sword: [36, 80], arrow: [36, 72], hour: [36, 62], minute: [36, 72], second: [18, 120], turn: [36, 72],
};
// The strip's size in pixels, its viewBox, and the pivot in the image's own pixels.
function needleBox(needle) {
  const k = MASK / 1000;
  const [hw, tail] = NEEDLE_BOX[needle.style];
  const top = needle.length + 4;
  const width = Math.ceil(2 * hw * k);
  const height = Math.ceil((top + tail) * k);
  return { width, height, viewBox: `${C - hw} ${C - top} ${width / k} ${height / k}`, pivot: [f(hw * k), f(top * k)] };
}
function needleSvg(id, needle, layer) {
  const box = needleBox(needle);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box.viewBox}" width="${box.width}" height="${box.height}">
  <defs>${DEFS}</defs><style>${layerCss(layer)}</style>
  <g class="art">${needleArt(needle.style, needle.length)}</g></svg>`;
}

// ---------------------------------------------------------------------------------------------
// The dials, one function per kind. Each returns { art, scale, needles, printRadius }, where
// scale is { values, angles } and each needle { name, style, length, value, angle }.

const engineHours = (id) => {
  const rnd = random(`${id} hours`);
  return String(Math.floor(200 + rnd() * 1800)).padStart(4, '0') + String(Math.floor(rnd() * 10));
};
// An engine-hours counter: a small window of drum digits, the last (tenths) white on black.
function counter(digits, y) {
  const w = 34;
  const x0 = C - (digits.length * w) / 2;
  const cells = [...digits].map((d, i) => {
    const last = i === digits.length - 1;
    return `<rect x="${x0 + i * w + 2}" y="${y - 24}" width="${w - 4}" height="48" fill="${last ? INK.print : '#060606'}"/>` +
      text(x0 + i * w + w / 2, y + 1, d, 38, { cls: last ? '' : 'paint', fill: last ? '#111' : INK.print, weight: 500 });
  }).join('');
  return `<rect x="${x0 - 6}" y="${y - 30}" width="${digits.length * w + 12}" height="60" rx="5" fill="#000" stroke="#2a2a2a" stroke-width="2"/>${cells}`;
}

const needle = (name, style, length, value, sc) => ({ name, style, length, value, angle: f(((sc.at(value) % 360) + 360) % 360) });
const scaleOut = (sc) => ({ values: [sc.v0, sc.v1], angles: [f(sc.a0), f(sc.a1)] });
const range = (a, b, step) => Array.from({ length: Math.round((b - a) / step) + 1 }, (_, i) => f(a + i * step));

const KINDS = {
  airspeed(inst) {
    // 40 to 160 m.p.h. open across most of the dial; below 40 the scale is closed up to the stop.
    const sc = scale([0, 0], [40, 28], [160, 330]);
    const art = band(sc, 64, 120, INK.green) + band(sc, 120, 145, INK.yellow) +
      ticks(sc, { from: 40, to: 160, step: 2, r0: 404, w: 3, skip: [10] }) +
      ticks(sc, { from: 40, to: 160, step: 10, r0: 372, w: 7, skip: [20] }) +
      ticks(sc, { from: 40, to: 160, step: 20, r0: 360, w: 9 }) +
      ticks(sc, { from: 0, to: 30, step: 10, r0: 412, w: 3 }) +
      limit(sc, 145) +
      numerals(sc, range(40, 160, 20), 300, 82) +
      legend(split(inst.legend, 'M.P.H.'), 600, 40);
    return { art, sc, needles: [needle('main', 'sword', 425, 0, sc)], screws: [180 - 15, 180 + 15] };
  },

  altimeter(inst) {
    // Two pointers: the long one goes round once a thousand feet, the short one once ten thousand.
    const sc = scale([0, 0], [10, 360]);
    const kft = scale([0, 0], [1000, 360]);
    const tenK = scale([0, 0], [10000, 360]);
    const window = `<rect x="596" y="472" width="182" height="56" rx="4" fill="#050505" stroke="#2c2c2c" stroke-width="3"/>` +
      `<g clip-path="url(#baro)">${[['29.8', 630], ['29.9', 687], ['30.0', 744]].map(([s, x]) => text(x, 501, s, 28, { weight: 500 })).join('')}` +
      `${[658.5, 715.5].map((x) => `<path class="paint" d="M${x} 474v9" stroke="${INK.print}" stroke-width="2"/>`).join('')}</g>` +
      `<path class="paint" d="M687 462l-8 -12h16z" fill="${INK.print}"/>` +
      text(687, 548, 'IN. HG.', 20, { weight: 500, spacing: 1 });
    const art = `<defs><clipPath id="baro"><rect x="598" y="474" width="178" height="52"/></clipPath></defs>` +
      ticks(sc, { step: 0.2, r0: 404, w: 3, skip: [1] }) +
      ticks(sc, { step: 0.5, r0: 390, w: 4, skip: [1] }) +
      ticks(sc, { step: 1, r0: 362, w: 9 }) +
      numerals(sc, range(0, 9, 1), 308, 96) +
      // The legend sits low, clear of both pointers at the field's height.
      legend(split(inst.legend, 'FEET').slice(0, 1), 636, 38) + legend(split(inst.legend, 'FEET').slice(1), 684, 34) +
      text(C, 726, '1000 FT.', 26, { weight: 500, spacing: 1.5 }) + window;
    return {
      art, sc: kft,
      needles: [needle('main', 'sword', 425, FIELD_FT, kft), needle('thousands', 'arrow', 270, FIELD_FT, tenK)],
      screws: [45, 225],
    };
  },

  attitude() {
    // The fixed face: a black mask round the window onto the ball, a bank scale, and the
    // miniature aircraft. Transparent in the window.
    const rw = 330;
    const bank = [-90, -60, -30, -20, -10, 10, 20, 30, 60, 90].map((a) => {
      const big = Math.abs(a) % 30 === 0;
      const [x0, y0] = pol(rw + 8, a);
      const [x1, y1] = pol(rw + (big ? 70 : 42), a);
      return `M${x0} ${y0}L${x1} ${y1}`;
    }).join('');
    const index = `<path class="paint lume" d="M${C} ${C - rw - 6}l-18 -36h36z" fill="${INK.lume}"/>`;
    const ring = `<path d="M0 0H1000V1000H0Z${`M${C} ${C - rw}a${rw} ${rw} 0 1 0 0.01 0Z`}" fill-rule="evenodd" fill="url(#faceGround)"/>`;
    const depth = `<circle cx="${C}" cy="${C}" r="${rw}" fill="url(#window)"/>` +
      `<circle cx="${C}" cy="${C}" r="${rw + 2}" fill="none" stroke="#2b2b2a" stroke-width="5"/>`;
    const plane = `<g class="paint lume" fill="${INK.lume}">` +
      `<path d="M${C - 200} ${C - 5}h150l22 16h56l22 -16h150v12h-142l-26 22h-62l-26 -22h-144z"/>` +
      `<circle cx="${C}" cy="${C + 3}" r="11"/><path d="M${C - 4} ${C - 8}h8v-46l-4 -6l-4 6z"/></g>`;
    const art = `<defs><radialGradient id="window" cx="0.5" cy="0.5" r="0.5">
        <stop offset="0.82" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.55"/>
      </radialGradient></defs>` + ring + depth +
      `<path class="paint" d="${bank}" stroke="${INK.print}" stroke-width="7" fill="none"/>` +
      text(...pol(rw + 105, -30), '30', 34, { cls: 'paint lume', fill: INK.lume }) +
      text(...pol(rw + 105, 30), '30', 34, { cls: 'paint lume', fill: INK.lume }) +
      text(...pol(rw + 105, -60), '60', 34, { cls: 'paint lume', fill: INK.lume }) +
      text(...pol(rw + 105, 60), '60', 34, { cls: 'paint lume', fill: INK.lume }) + index + plane;
    return { art, sc: null, needles: [], screws: [135, 225], ground: false, window: f(rw / 500) };
  },

  turn_bank(inst) {
    // The turn needle swings from the centre over the doghouse marks; the ball sits in its curved
    // glass tube below.
    const sc = scale([-1, -40], [1, 40]);
    const dog = (a) => {
      const [x, y] = pol(400, a);
      return `<path class="paint lume" d="M${x - 16} ${y + 26}v-28l16 -14l16 14v28z" fill="none" stroke="${INK.lume}" stroke-width="6" transform="rotate(${a} ${x} ${y})"/>`;
    };
    const R = 920;
    const cy = 760 - R;
    const tubeArc = (r) => {
      const a = 12;
      return `M${f(C - r * Math.sin(a * Math.PI / 180))} ${f(cy + r * Math.cos(a * Math.PI / 180))}` +
        `A${r} ${r} 0 0 0 ${f(C + r * Math.sin(a * Math.PI / 180))} ${f(cy + r * Math.cos(a * Math.PI / 180))}`;
    };
    const tube = `<path d="${tubeArc(R)}" stroke="#d8d4c8" stroke-width="66" stroke-linecap="round" fill="none"/>` +
      `<path d="${tubeArc(R)}" stroke="url(#liquid)" stroke-width="58" stroke-linecap="round" fill="none"/>` +
      `<path class="paint" d="M${C - 33} 712v96M${C + 33} 712v96" stroke="${INK.print}" stroke-width="4" fill="none"/>` +
      `<circle cx="${C}" cy="760" r="27" fill="url(#ball)"/>`;
    const art = `<defs><linearGradient id="liquid" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#3b3a33"/><stop offset="0.5" stop-color="#1e1d19"/><stop offset="1" stop-color="#2d2b25"/></linearGradient>
      <radialGradient id="ball" cx="0.38" cy="0.32" r="0.7"><stop offset="0" stop-color="#77756f"/>
        <stop offset="0.35" stop-color="#1c1c1b"/><stop offset="1" stop-color="#000"/></radialGradient></defs>` +
      dog(0) + dog(-17) + dog(17) +
      text(...pol(330, -56), 'L', 64, { cls: 'paint lume', fill: INK.lume }) +
      text(...pol(330, 56), 'R', 64, { cls: 'paint lume', fill: INK.lume }) +
      legend(split(inst.legend), 610, 40) + tube;
    return { art, sc, needles: [needle('main', 'turn', 410, 0, sc)], screws: [90, 270] };
  },

  clock() {
    const sc = scale([0, 0], [60, 360]);
    const hours = scale([0, 0], [12, 360]);
    const art = ticks(sc, { step: 1, r0: 404, w: 4, skip: [5] }) +
      ticks(sc, { step: 5, r0: 376, w: 9, skip: [15] }) +
      ticks(sc, { step: 15, r0: 360, w: 12 }) +
      numerals(hours, range(1, 12, 1), 316, 84);
    // 10:10 and some seconds: the clock runs on the ground.
    const [h, m, s] = [10, 10, 37];
    return {
      art, sc: hours,
      needles: [
        { name: 'main', style: 'hour', length: 250, value: h + m / 60, angle: f(hours.at(h + m / 60)) },
        { name: 'minute', style: 'minute', length: 375, value: m, angle: f(sc.at(m)) },
        { name: 'second', style: 'second', length: 410, value: s, angle: f(sc.at(s)) },
      ],
      screws: [180 - 12, 180 + 12],
    };
  },

  climb(inst) {
    // Zero at nine o'clock; climb reads clockwise above it and descent anticlockwise below.
    const sc = scale([-20, 100], [0, 270], [20, 440]);
    const art = ticks(sc, { step: 1, r0: 404, w: 3, skip: [5] }) +
      ticks(sc, { step: 5, r0: 366, w: 9 }) +
      numerals(sc, [-20, -15, -10, -5, 0, 5, 10, 15, 20], 312, 84, { label: (v) => String(Math.abs(v)) }) +
      text(...pol(232, 305), 'UP', 34, { weight: 500, spacing: 2 }) +
      text(...pol(232, 235), 'DOWN', 34, { weight: 500, spacing: 2 }) +
      `<path class="paint" d="${arc(196, 287, 323)}" stroke="${INK.print}" stroke-width="3" fill="none"/>` +
      `<path class="paint" d="${arc(196, 253, 217)}" stroke="${INK.print}" stroke-width="3" fill="none"/>` +
      legend(split(inst.legend, '100').slice(0, 1), 395, 38) +
      legend(split(inst.legend, '100').slice(1), 610, 30);
    return { art, sc, needles: [needle('main', 'sword', 425, 0, sc)], screws: [90 - 10, 90 + 10] };
  },

  suction(inst) {
    const sc = scale([0, -135], [10, 135]);
    const art = band(sc, 4, 5, INK.green) +
      ticks(sc, { step: 0.2, r0: 404, w: 3.5, skip: [1] }) +
      ticks(sc, { step: 1, r0: 362, w: 9 }) +
      numerals(sc, range(0, 10, 2), 300, 92) +
      legend(split(inst.legend, 'IN.'), 345, 44);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 20, 180 + 20] };
  },

  ammeter(inst) {
    const sc = scale([-30, -60], [30, 60]);
    const art = ticks(sc, { step: 2, r0: 400, w: 4, skip: [10] }) +
      ticks(sc, { step: 10, r0: 360, w: 10 }) +
      numerals(sc, range(-30, 30, 10), 300, 76, { label: (v) => String(Math.abs(v)) }) +
      text(...pol(355, -78), '−', 64) + text(...pol(355, 78), '+', 64) +
      legend(split(inst.legend), 610, 46);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 30, 180 + 30] };
  },

  thermometer(inst) {
    const [lo, hi] = inst.range;
    const sc = scale([lo, -125], [hi, 125]);
    const carb = inst.id === 'carb_air';
    // The carburettor's air: icing risk in yellow, the normal range in green to the placard's 40.
    const arcs = carb ? band(sc, -10, 15, INK.yellow) + band(sc, 15, 40, INK.green) + limit(sc, 40) : '';
    const art = arcs +
      ticks(sc, { step: 2, r0: 404, w: 3.5, skip: [10] }) +
      ticks(sc, { step: 10, r0: 362, w: 9 }) +
      numerals(sc, range(lo, hi, 10).filter((v) => v % 20 === 0), 296, 84) +
      legend(split(inst.legend, ' C').map((l) => l.replace(/^C$/, '°C')), 610, 42);
    return { art, sc, needles: [needle('main', 'sword', 420, AMBIENT_C, sc)], screws: [180 - 20, 180 + 20] };
  },

  tachometer(inst) {
    const sc = scale([0, -150], [2500, 150]);
    const art = band(sc, 1200, 1900, INK.green) +
      ticks(sc, { step: 50, r0: 406, w: 3, skip: [100] }) +
      ticks(sc, { step: 100, r0: 390, w: 4.5, skip: [500] }) +
      ticks(sc, { step: 500, r0: 358, w: 10 }) +
      limit(sc, 2000) +
      numerals(sc, range(0, 2500, 500), 298, 88, { label: (v) => String(v / 100) }) +
      legend(split(inst.legend), 330, 44) + text(C, 382, '× 100', 32, { weight: 500 }) +
      counter(engineHours(inst.id), 650);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 18, 180 + 18] };
  },

  oil_pressure(inst) {
    const sc = scale([0, -135], [150, 135]);
    const art = band(sc, 40, 60, INK.yellow) + band(sc, 60, 90, INK.green) +
      ticks(sc, { step: 5, r0: 404, w: 3.5, skip: [25] }) +
      ticks(sc, { step: 25, r0: 362, w: 9 }) +
      limit(sc, 100) +
      numerals(sc, range(0, 150, 25), 296, 76) +
      legend(split(inst.legend, 'LBS.'), 345, 42);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 20, 180 + 20] };
  },

  oil_temperature(inst) {
    const sc = scale([0, -135], [120, 135]);
    const art = band(sc, 20, 40, INK.yellow) + band(sc, 40, 85, INK.green) +
      ticks(sc, { step: 2, r0: 404, w: 3.5, skip: [10] }) +
      ticks(sc, { step: 10, r0: 370, w: 6, skip: [20] }) +
      ticks(sc, { step: 20, r0: 358, w: 10 }) +
      limit(sc, 95) +
      numerals(sc, range(0, 120, 20), 296, 82) +
      legend(split(inst.legend, ' C').map((l) => l.replace(/^C$/, '°C')), 600, 42);
    return { art, sc, needles: [needle('main', 'sword', 420, AMBIENT_C, sc)], screws: [180 - 20, 180 + 20] };
  },

  fuel_pressure(inst) {
    const sc = scale([0, -135], [10, 135]);
    const art = band(sc, 3, 5, INK.green) +
      ticks(sc, { step: 0.2, r0: 404, w: 3.5, skip: [1] }) +
      ticks(sc, { step: 1, r0: 362, w: 9 }) +
      limit(sc, 2.5) + limit(sc, 6) +
      numerals(sc, range(0, 10, 2), 296, 90) +
      legend(split(inst.legend, 'LBS.', 'ENGINE').slice(0, 2), 335, 38) +
      legend(split(inst.legend, 'LBS.', 'ENGINE').slice(2), 640, 38);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 20, 180 + 20] };
  },

  fuel_quantity(inst) {
    const sc = scale([0, -60], [1, 60]);
    const labels = { 0: 'E', 0.25: '¼', 0.5: '½', 0.75: '¾', 1: 'F' };
    const art = band(sc, 0, 0.125, INK.red) +
      ticks(sc, { step: 0.0625, r0: 404, w: 4, skip: [0.25] }) +
      ticks(sc, { step: 0.25, r0: 360, w: 10 }) +
      numerals(sc, [0, 0.25, 0.5, 0.75, 1], 296, 88, { label: (v) => labels[v] }) +
      legend(split(inst.legend, inst.legend.split(' ').at(-1)), 600, 50);
    const level = inst.id === 'fuel_left' ? 0.72 : 0.68;
    return { art, sc, needles: [needle('main', 'sword', 420, level, sc)], screws: [180 - 35, 180 + 35] };
  },

  stabilizer(inst) {
    // The stabilizer's setting from the crank: neutral at the top.
    const sc = scale([-1, -60], [1, 60]);
    const name = inst.legend.split(' NOSE')[0];
    const art = ticks(sc, { step: 0.1, r0: 404, w: 4, skip: [0.5] }) +
      ticks(sc, { step: 0.5, r0: 362, w: 10 }) +
      text(...pol(300, 0), '0', 70, { cls: 'paint lume', fill: INK.lume }) +
      legend(['NOSE', 'DOWN'], pol(285, -48)[1] - 22, 38, pol(285, -48)[0]) +
      legend(['NOSE', 'UP'], pol(285, 48)[1] - 22, 38, pol(285, 48)[0]) +
      legend([name], 600, 44);
    return { art, sc, needles: [needle('main', 'sword', 420, 0, sc)], screws: [180 - 30, 180 + 30] };
  },
};

// The instruments, each drawn once and kept.
const dials = new Map();
function dial(inst) {
  if (!dials.has(inst.id)) {
    const kind = KINDS[inst.kind];
    if (!kind) throw new Error(`no drawing for the kind ${inst.kind} (${inst.id})`);
    dials.set(inst.id, kind(inst));
  }
  return dials.get(inst.id);
}

// ---------------------------------------------------------------------------------------------
// The attitude indicator's ball: sky and ground as an equirectangular image, the front (straight
// ahead) at its centre, with a white horizon and pitch marks every 5 degrees to 20.

function ballSvg() {
  const W = 4096;
  const H = 2048;
  const y = (pitch) => f(H / 2 - (pitch / 180) * H);
  const px = (deg) => (deg / 360) * W;
  const marks = [5, 10, 15, 20, -5, -10, -15, -20].map((p) => {
    const half = px(Math.abs(p) % 10 === 0 ? 22 : 12);
    const label = Math.abs(p) % 10 === 0
      ? text(W / 2 - half - 44, y(p), String(Math.abs(p)), 44, { weight: 600 }) + text(W / 2 + half + 44, y(p), String(Math.abs(p)), 44, { weight: 600 })
      : '';
    return `<path d="M${W / 2 - half} ${y(p)}H${W / 2 + half}" stroke="${INK.print}" stroke-width="7"/>${label}`;
  }).join('');
  // Bank lines on the ground half radiate from the vanishing point, as on period horizon balls.
  const rays = [-40, -20, 20, 40].map((d) => `<path d="M${W / 2} ${H / 2}L${W / 2 + px(d)} ${y(-35)}" stroke="${INK.print}" stroke-width="5" opacity="0.8"/>`).join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-family="${FONT}">
  <defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${INK.skyHigh}"/><stop offset="1" stop-color="${INK.sky}"/></linearGradient>
    <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${INK.ground}"/><stop offset="1" stop-color="${INK.groundLow}"/></linearGradient></defs>
  <rect width="${W}" height="${H / 2}" fill="url(#sky)"/>
  <rect y="${H / 2}" width="${W}" height="${H / 2}" fill="url(#ground)"/>
  ${rays}
  <path d="M0 ${H / 2}H${W}" stroke="${INK.print}" stroke-width="12"/>
  ${marks}
</svg>`;
}

// ---------------------------------------------------------------------------------------------
// Placards: plates at their own aspect, in millimetres, with the wording from instruments.json.

const PLACARD_STYLE = {
  // ground, lettering, letter height (mm), screws at the ends
  plate: { ground: '#111111', ink: INK.print, size: 15, screws: true, weight: 600, spacing: 2.4 },
  speeds: { ground: '#111111', ink: INK.print, size: 7.2 },
  fuel_caution: { ground: '#111111', ink: INK.print, size: 5.6 },
  inlet: { ground: '#111111', ink: INK.print, size: 5.8 },
  engine_headers: { ground: '#111111', ink: INK.print, size: 9, weight: 600, spacing: 0.8 },
  switch_box: { ground: '#111111', ink: INK.print, size: 7 },
  mixture: { ground: '#a8281f', ink: '#f1ece0', size: 12, weight: 600, spacing: 1.2 },
  throttles: { ground: '#b9bbb8', ink: '#141414', size: 8.5, weight: 600, spacing: 0.8, metal: true },
  hatch_left: { ground: '#e7e5df', ink: '#1a1a1a', size: 12, spacing: 1.4 },
  hatch_right: { ground: '#e7e5df', ink: '#1a1a1a', size: 12, spacing: 1.4 },
  // The registration (#31): paint on the skin, not a plate. No ground and no screws, so the metal
  // shows round the letters; black paint, in Barlow SemiBold (not the condensed face), its capitals
  // the full height less 8%, a little spaced.
  registration: { ground: null, ink: '#111', capHeight: 0.92, weight: 600, spacing: 0.06, family: 'Barlow' },
  // The message painted on the runway (#33): GET IN TOUCH! above the address (Robert, 2026-12-11,
  // #100), in white runway paint in Barlow Condensed SemiBold, the frame lettering's face (Robert,
  // 2026-12-09). blender/surroundings/runway.py stretches it along the runway; here it is drawn in
  // its own proportions. Both lines' capitals are 32% of the height, the 1.73 m the address had
  // alone, which leaves the @'s tail clear of the foot.
  address: { ground: null, ink: '#f1f0ea', capHeight: [0.32, 0.32], weight: 600, spacing: 0.05, family: 'Barlow Condensed' },
  // The lettering in the workshop (#82; approved, Robert, 2026-12-10): ink on the rivet crate, paint on the
  // wall over the parts rack and on the notice board, and chalk on the floor. capHeight is each
  // line's, as a share of the height.
  rivet_crate: { ground: null, ink: '#1d1a17', capHeight: [0.32, 0.26], weight: 600, spacing: 0.04, family: 'Barlow Condensed' },
  tool_stores: { ground: null, ink: '#e8e4d8', capHeight: 0.75, weight: 600, spacing: 0.08, family: 'Barlow Condensed' },
  shop_notices: { ground: null, ink: '#ece4cc', capHeight: 0.7, weight: 600, spacing: 0.08, family: 'Barlow Condensed' },
  chalk_station: { ground: null, ink: '#e9e8e2', capHeight: 0.75, weight: 500, spacing: 0.06, family: 'Barlow Condensed' },
  // The mark (#34), below: on the nose's port side, mirrored on its starboard side so the goose
  // flies forward on both, and along the roof's curve on the hangar's gable.
  mark_nose: { ground: null, mark: 'line' },
  mark_nose_starboard: { ground: null, mark: 'line', mirrored: true },
  mark_hangar: { ground: null, mark: 'arc' },
};
// The registration on the top of the starboard wing (#114): the fuselage's type and paint, at the
// wing's size (its entry's w and h in instruments.json).
PLACARD_STYLE.registration_wing = PLACARD_STYLE.registration;

// Barlow's capitals, as a share of the font size (its capHeight, 700 of 1000 units); Barlow
// Condensed's are the same.
const BARLOW_CAPS = 0.7;

// Paint on a surface (the registration, the address, the workshop's lettering): the letters alone on a
// clear ground, in the colour; white on black in the paint mask. One line, or several parted by
// newlines, each with its own capHeight, with equal gaps between them and half as much above and
// below. Each is set with its baseline placed by its capitals, centred; the letter spacing after the
// last letter is made up so they sit centred.
function paintSvg(p, st, layer) {
  const W = f(p.w * 1000);
  const H = f(p.h * 1000);
  const [pw, ph] = placardPixels(p, layer === 'color' ? SIZE : MASK);
  const lines = p.text.split('\n');
  const caps = [st.capHeight].flat().map((c) => c * H);
  if (caps.length !== lines.length) throw new Error(`${p.id}: ${lines.length} lines and ${caps.length} cap heights`);
  const gap = (H - caps.reduce((a, b) => a + b, 0)) / lines.length;
  const fill = layer === 'color' ? st.ink : '#fff';
  let y = -gap / 2;
  const set = lines.map((line, i) => {
    y += gap + caps[i];
    const size = caps[i] / BARLOW_CAPS;
    return `<text x="${f(W / 2 + (size * st.spacing) / 2)}" y="${f(y)}" font-family="${st.family}" font-size="${f(size)}"` +
      ` font-weight="${st.weight}" letter-spacing="${st.spacing}em" text-anchor="middle" fill="${fill}">${esc(line)}</text>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${pw}" height="${ph}">
  ${set.join('\n  ')}
</svg>`;
}

// ---------------------------------------------------------------------------------------------
// The mark (#34): the goose and the name, painted on the nose's sides and on the hangar's gable.
// Robert chose it (2026-12-11) from the options in design/mark-options.html: TIN GEESE in Josefin
// Sans SemiBold, openly spaced, the name and the goose in the band's blue, with a yellow block
// shade; the goose ahead of the name on the nose, and between the words on the hangar. The goose
// is Andy Wilson's outline (blender/brand/, CC0), scaled, placed and mirrored but not redrawn. The
// letters are the typeface's own, and the shade is the same shapes again, stepped down and to the
// right. The sizes here are in capitals' heights.

export const MARK = {
  ink: '#1c3f7d', // the band's blue: the page's --paper
  shade: '#f5d76e', // the page's --pencil
  spacing: 0.06, // between the letters, in ems
  goose: 2.25, // the goose's height
  ahead: 0.5, // from the goose to the name, on one line
  between: 0.45, // from the goose to the word either side of it
  depth: 0.12, // how far the shade reaches, down and to the right
  steps: 12, // the copies that fill it
  margin: 0.15, // left clear round the paint in the image
};
// Josefin Sans SemiBold as Chromium sets it, in ems: its capitals' height, and how far each piece
// of the name runs without letter spacing. The test measures them again.
export const JOSEFIN = { caps: 0.7282, 'TIN GEESE': 5.3754, TIN: 1.744, GEESE: 3.3118 };
// The goose's outline, and its box in the file's 1536 by 880 (the test measures it again). The
// file's first path is the bird; its second is a stray dot from the tracing, left out.
export const GOOSE = {
  d: readFileSync(join(ROOT, 'blender', 'brand', 'goose.svg'), 'utf8').match(/<path d="([^"]+)"/)[1].replace(/\s+/g, ' '),
  x: 0.19, y: 0.29, w: 1535.8, h: 759.44,
};

// The mark in its image, W by H millimetres: { k, art }, where k is a capital's height in
// millimetres and art(fill) is the goose and the name in one colour.
function markLayout(p, st, W, H) {
  const size = 1 / JOSEFIN.caps; // the font size
  const run = (s) => (JOSEFIN[s] + MARK.spacing * (s.length - 1)) * size;
  const gh = MARK.goose;
  const gw = (gh * GOOSE.w) / GOOSE.h;
  // The goose with its box's top left at (x, y), in millimetres: mirrored, it flies to the right.
  const goose = (k, x, y, mirrored, turn = '') => (fill) => {
    const s = (gw * k) / GOOSE.w;
    const place = mirrored
      ? `translate(${f(x + gw * k + GOOSE.x * s)} ${f(y - GOOSE.y * s)}) scale(${-s} ${s})`
      : `translate(${f(x - GOOSE.x * s)} ${f(y - GOOSE.y * s)}) scale(${s})`;
    return `<path class="goose" transform="${turn}${place} translate(0 880) scale(.1 -.1)" d="${GOOSE.d}" fill="${fill}"/>`;
  };
  const font = (k) => `font-family="Josefin Sans" font-weight="600" font-size="${f(size * k)}" letter-spacing="${MARK.spacing}em"`;
  if (st.mark === 'line') {
    // One line: the goose ahead of the name, its foot on the baseline. The mark fills the image,
    // less the margin, with room for the shade.
    const name = run(p.text);
    const w = gw + MARK.ahead + name;
    const k = Math.min(W / (w + MARK.depth + 2 * MARK.margin), H / (gh + MARK.depth + 2 * MARK.margin));
    const x0 = (W - (w + MARK.depth) * k) / 2;
    const y0 = (H - (gh + MARK.depth) * k) / 2;
    const bird = goose(k, st.mirrored ? x0 + (name + MARK.ahead) * k : x0, y0, st.mirrored);
    const tx = st.mirrored ? x0 : x0 + (gw + MARK.ahead) * k;
    const word = (fill) => `<text x="${f(tx)}" y="${f(y0 + gh * k)}" ${font(k)} textLength="${f(name * k)}" lengthAdjust="spacing" fill="${fill}">${esc(p.text)}</text>`;
    return { k, art: (fill) => bird(fill) + word(fill) };
  }
  // Along an arc (the hangar's gable, whose roof it follows): the goose at the crown, its foot on
  // the baseline, and a word either side on the same curve. The placard gives the capitals'
  // height (cap), the baseline's radius, and the baseline's depth below the image's top at the
  // crown, in metres; the whole is turned so its two ends are level.
  const [a, b] = p.text.split(' ');
  const k = p.cap * 1000;
  const R = p.radius * 1000;
  const cx = W / 2;
  const cy = p.baseline * 1000 + R;
  const ag = ((gw / 2 + MARK.between) * k) / R;
  const wa = run(a) * k;
  const wb = run(b) * k;
  const turn = (wa - wb) / (2 * R);
  const arcText = (id, s, w, mid) => {
    const h = w / (2 * R) + 0.02;
    const pt = (t) => `${f(cx + R * Math.sin(t))} ${f(cy - R * Math.cos(t))}`;
    const path = `<path id="${id}" d="M${pt(mid - h)} A${R} ${R} 0 0 1 ${pt(mid + h)}" fill="none"/>`;
    const start = h * R + (MARK.spacing * size * k) / 2; // the last letter's spacing made up, so it is centred
    return [path, (fill) => `<text ${font(k)} fill="${fill}"><textPath href="#${id}" startOffset="${f(start)}" text-anchor="middle">${esc(s)}</textPath></text>`];
  };
  const [pa, ta] = arcText(`${p.id}-a`, a, wa, -(ag + wa / (2 * R)) + turn);
  const [pb, tb] = arcText(`${p.id}-b`, b, wb, ag + wb / (2 * R) + turn);
  const bird = goose(k, cx - (gw * k) / 2, cy - R - gh * k, false, `rotate(${((turn * 180) / Math.PI).toFixed(4)} ${f(cx)} ${f(cy)}) `);
  return { k, defs: pa + pb, art: (fill) => ta(fill) + bird(fill) + tb(fill) };
}

// The mark's image: the shade's copies and then the goose and the name over them, on a clear
// ground; white on black in the paint mask.
function markSvg(p, st, layer) {
  const W = f(p.w * 1000);
  const H = f(p.h * 1000);
  const [pw, ph] = placardPixels(p, layer === 'color' ? SIZE : MASK);
  const { k, art, defs = '' } = markLayout(p, st, W, H);
  const [ink, shade] = layer === 'color' ? [MARK.ink, MARK.shade] : ['#fff', '#fff'];
  const d = MARK.depth * k;
  const steps = Array.from({ length: MARK.steps }, (_, i) => (d * (MARK.steps - i)) / MARK.steps)
    .map((t) => `<g transform="translate(${f(t)} ${f(t)})">${art(shade)}</g>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${pw}" height="${ph}">
  <defs>${defs}</defs>
  <g class="shade">${steps.join('')}</g>
  <g class="ink">${art(ink)}</g>
</svg>`;
}

function placardArt(p, st, W, H) {
  const t = (x, y, s, size = st.size, anchor = 'middle') =>
    text(f(x), f(y), esc(s), size, { anchor, weight: st.weight ?? 500, fill: st.ink, spacing: st.spacing ?? 0.5 });
  const lines = (x, block, size = st.size, yc = H / 2) => block.map((l, i) =>
    t(x, yc + (i - (block.length - 1) / 2) * size * 1.22, l, size)).join('');
  switch (p.id) {
    case 'engine_headers': {
      // Each header over its column: the columns' centres from the engine instruments' u.
      const cols = ['tach_1', 'tach_2', 'tach_3'].map((id) => LIST.instruments.find((i) => i.id === id).u);
      return p.text.split('|').map((s, i) => t(W / 2 + ((cols[i] - p.u) * PANEL_W * 1000) / 2, H / 2, s)).join('');
    }
    case 'switch_box':
      return p.text.split('|').map((s, i) => lines(((i + 0.5) * W) / 3, s.split(' '))).join('');
    case 'mixture': { // RICH at the top, LEAN at the foot, an arrow between
      const [a, b] = p.text.split('|');
      return t(W / 2, H * 0.14, a) + t(W / 2, H * 0.86, b) +
        `<path class="paint" d="M${W / 2} ${H * 0.25}V${H * 0.75}M${W / 2 - 4} ${H * 0.3}l4 -6l4 6M${W / 2 - 4} ${H * 0.7}l4 6l4 -6"` +
        ` stroke="${st.ink}" stroke-width="1.2" fill="none"/>`;
    }
    case 'throttles': { // OPEN forward (the top), CLOSED aft
      const [a, b] = p.text.split('|');
      return t(W / 2, H * 0.27, a) + t(W / 2, H * 0.73, b) +
        `<path class="paint" d="M${W * 0.1} ${H * 0.5}H${W * 0.9}" stroke="${st.ink}" stroke-width="0.8"/>`;
    }
    default:
      return lines(W / 2, p.text.split('\n'));
  }
}

function placardSvg(p, layer) {
  const st = PLACARD_STYLE[p.id];
  if (!st) throw new Error(`no style for the placard ${p.id}`);
  if (st.mark) return markSvg(p, st, layer);
  if (st.ground === null) return paintSvg(p, st, layer);
  const W = f(p.w * 1000);
  const H = f(p.h * 1000);
  const [pw, ph] = placardPixels(p, layer === 'color' ? SIZE : MASK);
  const screwR = Math.min(H * 0.12, 2.2);
  const ends = st.screws ? [screwR * 2.4, W - screwR * 2.4].map((x) => screw(f(x), f(H / 2), f(screwR), 30 + x)).join('') : '';
  const metal = st.metal ? `<rect width="${W}" height="${H}" fill="url(#brushed)" opacity="0.5"/>` : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${pw}" height="${ph}" font-family="${FONT}">
  <defs>${DEFS}${ink(W, H, 0.1)}<clipPath id="plate"><rect width="${W}" height="${H}" rx="${f(Math.min(W, H) * 0.06)}"/></clipPath>
    <linearGradient id="brushed" x1="0" y1="0" x2="1" y2="0.2">
      <stop offset="0" stop-color="#fff"/><stop offset="0.3" stop-color="#888"/><stop offset="0.55" stop-color="#ddd"/>
      <stop offset="0.8" stop-color="#777"/><stop offset="1" stop-color="#ccc"/></linearGradient></defs>
  <style>${layerCss(layer)}</style>
  <g class="art" clip-path="url(#plate)">
    <rect width="${W}" height="${H}" fill="${st.ground}"/>${metal}
    <g filter="url(#ink)">${placardArt(p, st, W, H)}</g>${ends}
  </g>
  ${ageOverlay(p.id, W, H, 'url(#plate)')}
</svg>`;
}
const placardPixels = (p, long = SIZE) => (p.w >= p.h
  ? [long, Math.round((long * p.h) / p.w)]
  : [Math.round((long * p.w) / p.h), long]);

// ---------------------------------------------------------------------------------------------
// The drawings, by id: drawings[id]({ part, layer }) returns an SVG string. part is 'face' (the
// default), a needle's name, or 'ball' for the attitude indicator; layer is 'color' (the default),
// 'paint', 'lume' or 'age'.

export const drawings = {};
for (const inst of LIST.instruments) {
  drawings[inst.id] = ({ part = 'face', layer = 'color' } = {}) => {
    const d = dial(inst);
    if (part === 'face') return faceSvg(inst.id, layer, d.art, { ground: d.ground !== false, screwAngles: d.screws });
    if (part === 'ball' && inst.kind === 'attitude') return ballSvg();
    const n = d.needles.find((x) => x.name === part);
    if (!n) throw new Error(`${inst.id} has no part ${part}`);
    return needleSvg(inst.id, n, layer);
  };
}
for (const p of LIST.placards) drawings[p.id] = ({ layer = 'color' } = {}) => placardSvg(p, layer);

// The parts each drawing has.
export function parts(id) {
  const inst = LIST.instruments.find((i) => i.id === id);
  if (!inst) return ['face'];
  return ['face', ...dial(inst).needles.map((n) => n.name), ...(inst.kind === 'attitude' ? ['ball'] : [])];
}

// ---------------------------------------------------------------------------------------------
// Rendering

// The fonts, from site/fonts/: Barlow Condensed for the flight deck's print, Barlow SemiBold for
// the registration on the skin (#31), and Josefin Sans, the wordmark's face, for the mark (#34).
const face = (family, file, w) => {
  const data = readFileSync(file).toString('base64');
  return `@font-face{font-family:'${family}';font-weight:${w};src:url(data:font/woff2;base64,${data}) format('woff2')}`;
};
const fontFaces = [500, 600].map((w) => face('Barlow Condensed', join(FONT_DIR, `BarlowCondensed-${w}.woff2`), w)).join('') +
  face('Barlow', BARLOW_FILE, 600) +
  `@font-face{font-family:'Josefin Sans';font-weight:100 700;src:url(data:font/ttf;base64,${readFileSync(JOSEFIN_FILE).toString('base64')}) format('truetype')}`;
export const FONT_CSS = fontFaces;
const FONTS = ['500 40px "Barlow Condensed"', '600 40px "Barlow Condensed"', '600 40px "Barlow"', '600 40px "Josefin Sans"'];

async function shoot(page, svg, file, width, height, transparent) {
  await page.setViewportSize({ width, height });
  await page.setContent(`<!DOCTYPE html><style>${fontFaces}html,body{margin:0;background:${transparent ? 'transparent' : '#000'}}svg{display:block}</style>${svg}`);
  const loaded = await page.evaluate(async (fonts) => {
    const got = await Promise.all(fonts.map((s) => document.fonts.load(s)));
    return got.every((g) => g.length > 0);
  }, FONTS);
  if (!loaded) throw new Error('Barlow Condensed, Barlow or Josefin Sans did not load');
  await page.screenshot({ path: file, omitBackground: transparent, type: 'png' });
}

const needleFile = (id, name) => (name === 'main' ? `${id}-needle.png` : `${id}-needle-${name}.png`);

// Renders the faces and placards with these ids into outDir, and writes faces.json there.
export async function render(ids, outDir = OUT) {
  mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const manifest = { size: SIZE, angles: 'degrees clockwise from twelve o\'clock, seen from the front', instruments: {}, placards: {} };
  try {
    const page = await browser.newPage();
    for (const id of ids) {
      const inst = LIST.instruments.find((i) => i.id === id);
      const plac = LIST.placards.find((p) => p.id === id);
      if (inst) {
        const d = dial(inst);
        const entry = { face: `${id}.png`, paint: `${id}-paint.png`, lume: `${id}-lume.png`, age: `${id}-age.png` };
        for (const layer of ['color', 'paint', 'lume', 'age']) {
          const file = layer === 'color' ? entry.face : entry[layer];
          const px = layer === 'color' ? SIZE : MASK;
          await shoot(page, drawings[id]({ layer }), join(outDir, file), px, px, layer === 'color');
        }
        entry.size = SIZE; // the colour face, square
        entry.maskSize = MASK; // the masks, square
        entry.printRadius = 0.9; // the print's outer edge, as a fraction of the dial's radius
        entry.screwRadius = 0.97; // the outer edge of the screw heads printed under the bezel
        if (d.sc) entry.scale = scaleOut(d.sc);
        entry.needles = [];
        for (const n of d.needles) {
          const file = needleFile(id, n.name);
          const box = needleBox(n);
          await shoot(page, drawings[id]({ part: n.name }), join(outDir, file), box.width, box.height, true);
          // pivot: in the image's own pixels; pixelsPerDial: the dial's diameter at the needle's scale
          entry.needles.push({ name: n.name, file, value: n.value, angle: n.angle,
            width: box.width, height: box.height, pivot: box.pivot, pixelsPerDial: MASK });
        }
        if (inst.kind === 'attitude') {
          await shoot(page, drawings[id]({ part: 'ball' }), join(outDir, `${id}-ball.png`), 4096, 2048, false);
          entry.ball = { file: `${id}-ball.png`, front: [0.5, 0.5], pitch: 0, roll: 0 };
          entry.window = d.window; // the window onto the ball, as a fraction of the dial's radius
        }
        manifest.instruments[id] = entry;
      } else if (plac) {
        const [w, h] = placardPixels(plac);
        const [mw, mh] = placardPixels(plac, MASK);
        // Paint on the skin (no ground) has no plate to age: its colour and its mask only.
        const plate = PLACARD_STYLE[id]?.ground !== null;
        const entry = { file: `${id}.png`, paint: `${id}-paint.png`, ...(plate ? { age: `${id}-age.png` } : {}),
          width: w, height: h, maskWidth: mw, maskHeight: mh };
        await shoot(page, drawings[id](), join(outDir, entry.file), w, h, true);
        await shoot(page, drawings[id]({ layer: 'paint' }), join(outDir, entry.paint), mw, mh, false);
        if (plate) await shoot(page, drawings[id]({ layer: 'age' }), join(outDir, entry.age), mw, mh, false);
        manifest.placards[id] = entry;
      } else {
        throw new Error(`${id} is not in instruments.json`);
      }
    }
  } finally {
    await browser.close();
  }
  writeFileSync(join(outDir, 'faces.json'), `${JSON.stringify(manifest, null, 2)}\n`);
  return manifest;
}

// A contact sheet of every face with its needles at rest, and the placards, for review.
async function sheet(manifest, outDir, file) {
  const cell = 512;
  const url = (name) => pathToFileURL(join(outDir, name)).href;
  const faces = Object.entries(manifest.instruments).map(([id, e]) => {
    const ball = e.ball
      ? `<div style="position:absolute;inset:0;border-radius:50%;background:url(${url(e.ball.file)}) center/400% 200%"></div>` : '';
    const k = cell / 2048;
    const needles = e.needles.map((n) => `<img src="${url(n.file)}" style="width:${n.width * k}px;height:${n.height * k}px;` +
      `left:${cell / 2 - n.pivot[0] * k}px;top:${cell / 2 - n.pivot[1] * k}px;` +
      `transform-origin:${n.pivot[0] * k}px ${n.pivot[1] * k}px;transform:rotate(${n.angle}deg)">`).join('');
    return `<figure>${ball}<img src="${url(e.face)}">${needles}<figcaption>${id}</figcaption></figure>`;
  }).join('');
  const plates = Object.entries(manifest.placards).map(([id, e]) =>
    `<figure class="p"><img src="${url(e.file)}"><figcaption>${id}</figcaption></figure>`).join('');
  const html = `<!DOCTYPE html><style>body{margin:0;background:#6d6d6a;display:flex;flex-wrap:wrap;width:${6 * (cell + 16)}px;font:16px sans-serif;color:#fff}
    figure{position:relative;width:${cell}px;height:${cell + 24}px;margin:8px}
    figure img{position:absolute;left:0;top:0;width:${cell}px;height:${cell}px}
    figure.p{height:auto;display:flex;flex-direction:column;align-items:center;justify-content:center}
    figure.p img{position:static;width:auto;height:auto;max-width:${cell}px;max-height:${cell / 2}px}
    figure div{width:${cell}px;height:${cell}px}
    figcaption{position:absolute;bottom:0;width:100%;text-align:center}figure.p figcaption{position:static}</style>${faces}${plates}`;
  const page = join(outDir, 'sheet.html');
  writeFileSync(page, html);
  const browser = await chromium.launch();
  try {
    const p = await browser.newPage({ viewport: { width: 6 * (cell + 16), height: 800 } });
    await p.goto(pathToFileURL(page).href);
    await p.screenshot({ path: file, fullPage: true });
  } finally {
    await browser.close();
  }
}

if (process.argv[1] === import.meta.filename) {
  const args = process.argv.slice(2);
  const at = args.indexOf('--sheet');
  if (at >= 0 && (!args[at + 1] || args[at + 1].startsWith('--'))) {
    console.error('instrument-faces: --sheet needs the file to write, as in --sheet renders/faces-sheet.png');
    process.exit(2);
  }
  const ids = [...LIST.instruments, ...LIST.placards].map((i) => i.id);
  const manifest = await render(ids, OUT);
  console.log(`Wrote ${ids.length} faces and placards to ${OUT}`);
  if (at >= 0) {
    const file = resolve(args[at + 1]);
    mkdirSync(resolve(file, '..'), { recursive: true });
    await sheet(manifest, OUT, file);
    console.log(`Wrote the contact sheet to ${file}`);
  }
}
