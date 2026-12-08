// Runs the aircraft script (blender/aircraft.py) in Blender, headless, and passes on its options:
// it builds the blockout model and the camera path and renders a still at every stop into the
// git-ignored renders/blockout/. Blender is $BLENDER, or the macOS app in /Applications. It first
// draws the instrument faces (scripts/instrument-faces.mjs) when renders/faces/faces.json is
// missing or older than that script, blender/flight_deck/instruments.json, layout.py or the fonts.
//
// Usage: npm run blockout [-- --stops drawing,structure] [-- --save]   (see blender/aircraft.py)

import { spawnSync } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { resolve } from 'node:path';

const blender = process.env.BLENDER || '/Applications/Blender.app/Contents/MacOS/Blender';
if (!existsSync(blender) && !process.env.BLENDER) {
  console.error(`Blender not found at ${blender}. Set BLENDER to its executable.`);
  process.exit(1);
}

const root = resolve(import.meta.dirname, '..');
const faces = resolve(root, 'renders', 'faces', 'faces.json');
const sources = [
  resolve(root, 'scripts', 'instrument-faces.mjs'),
  resolve(root, 'blender', 'flight_deck', 'instruments.json'),
  resolve(root, 'blender', 'flight_deck', 'layout.py'), // the panel's width places the engine headers
  ...[500, 600].map((w) => resolve(root, 'site', 'fonts', 'barlow-condensed', `BarlowCondensed-${w}.woff2`)),
  resolve(root, 'site', 'fonts', 'barlow', 'Barlow-600.woff2'), // the registration on the skin (#31)
];
if (!existsSync(faces) || sources.some((s) => statSync(s).mtimeMs > statSync(faces).mtimeMs)) {
  const drawn = spawnSync(process.execPath, [sources[0]], { stdio: 'inherit' });
  if (drawn.status !== 0) process.exit(drawn.status ?? 1);
}

const script = resolve(root, 'blender', 'aircraft.py');
const { status, error } = spawnSync(
  blender,
  ['--background', '--factory-startup', '--python-exit-code', '1', '--python', script, '--', ...process.argv.slice(2)],
  { stdio: 'inherit' },
);
if (error) {
  console.error(error.message);
  process.exit(1);
}
process.exit(status ?? 1);
