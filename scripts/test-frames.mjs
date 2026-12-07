// Makes numbered test frames and their manifest in frames/ (git-ignored), for viewing the frame
// player locally and for the checks. `npm run serve` serves the folder at /frames/, where the page
// looks for its manifest. Each frame is a small SVG naming what it is: the stop's still, or the
// move or loop and frame number, with the tier's width and the frame's 3:2 safe box outlined.
//
// Usage: node scripts/test-frames.mjs [folder]   (default frames/)

import { mkdir, rm, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';

const stops = [
  ['drawing', 'A', 'Drawing'],
  ['structure', 'B', 'Structure'],
  ['systems', 'C', 'Systems'],
  ['skin', 'D', 'Skin'],
  ['engines', 'E', 'Engines'],
  ['complete', 'F', 'Complete'],
  ['contact', '→', 'Takeoff'],
];

// The tiers and the frame shape from design/implementation-plan.md (Frame format).
const aspect = 1.44;
const tiers = { still: [1280, 1920, 2560], move: [960, 1440] };
const frames = 12;
const ms = 960;
// The engines' loops at E and F (#61), at the still tiers.
const loops = ['engines', 'complete'];
const loopFrames = 8;
const loopMs = 800;

// Forward moves between neighbouring stops, plus the return from the takeoff along the runway,
// which is its own move and not the takeoff played backwards.
const moves = [
  ...stops.slice(1).map(([to], i) => ({ from: stops[i][0], to, name: to === 'contact' ? 'takeoff' : `${stops[i][0]}-${to}` })),
  { from: 'contact', to: 'complete', name: 'return' },
];

const hue = (i) => Math.round((i * 360) / stops.length);
const pad = (n) => String(n).padStart(3, '0');

function svg(width, fill, lines) {
  const height = Math.round(width / aspect / 2) * 2;
  const safeW = (width * 1.2) / aspect;
  const safeH = height * 0.8;
  const size = Math.round(height / 9);
  const text = lines
    .map((line, i) => `<text x="50%" y="${Math.round(height / 2 + (i - (lines.length - 1) / 2) * size * 1.2)}">${line}</text>`)
    .join('');
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">
<rect width="100%" height="100%" fill="${fill}"/>
<rect x="${(width - safeW) / 2}" y="${(height - safeH) / 2}" width="${safeW}" height="${safeH}" fill="none" stroke="#fff" stroke-opacity="0.6" stroke-width="${Math.max(2, width / 640)}" stroke-dasharray="${width / 80}"/>
<g fill="#fff" font-family="sans-serif" font-size="${size}" text-anchor="middle" dominant-baseline="middle">${text}</g>
</svg>
`;
}

export async function makeTestFrames(folder = resolve(import.meta.dirname, '..', 'frames')) {
  await rm(folder, { recursive: true, force: true });
  const write = async (path, body) => {
    const file = join(folder, path);
    await mkdir(dirname(file), { recursive: true });
    await writeFile(file, body);
  };

  const manifest = { format: 1, aspect, tiers, stills: {}, moves: [] };

  for (const [i, [id, letter, name]] of stops.entries()) {
    manifest.stills[id] = `stills/{w}/${id}.svg`;
    for (const w of tiers.still) {
      await write(`stills/${w}/${id}.svg`, svg(w, `hsl(${hue(i)} 45% 32%)`, [`${letter} · ${name}`, `still · ${w}`]));
    }
  }

  for (const move of moves) {
    const a = stops.findIndex(([id]) => id === move.from);
    const b = stops.findIndex(([id]) => id === move.to);
    manifest.moves.push({ from: move.from, to: move.to, frames, ms, src: `moves/{w}/${move.name}/{n}.svg` });
    for (const w of tiers.move) {
      for (let n = 1; n <= frames; n++) {
        const h = hue(a) + ((hue(b) - hue(a)) * n) / (frames + 1);
        await write(`moves/${w}/${move.name}/${pad(n)}.svg`, svg(w, `hsl(${h} 30% 24%)`, [`${move.name}`, `${n} of ${frames} · ${w}`]));
      }
    }
  }

  manifest.loops = [];
  for (const stop of loops) {
    const i = stops.findIndex(([id]) => id === stop);
    manifest.loops.push({ stop, frames: loopFrames, ms: loopMs, src: `loops/{w}/${stop}/{n}.svg` });
    for (const w of tiers.still) {
      for (let n = 1; n <= loopFrames; n++) {
        await write(`loops/${w}/${stop}/${pad(n)}.svg`, svg(w, `hsl(${hue(i)} 55% ${28 + (n % 2) * 6}%)`, [`${stop} loop`, `${n} of ${loopFrames} · ${w}`]));
      }
    }
  }

  await write('manifest.json', JSON.stringify(manifest, null, 2) + '\n');
  return folder;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const folder = await makeTestFrames(process.argv[2] ? resolve(process.argv[2]) : undefined);
  console.log(`Test frames written to ${folder}`);
}
