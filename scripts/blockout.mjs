// Runs the aircraft script (blender/aircraft.py) in Blender, headless, and passes on its options:
// it builds the blockout model and the camera path and renders a still at every stop into the
// git-ignored renders/blockout/. Blender is $BLENDER, or the macOS app in /Applications.
//
// Usage: npm run blockout [-- --stops drawing,structure] [-- --save]   (see blender/aircraft.py)

import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';

const blender = process.env.BLENDER || '/Applications/Blender.app/Contents/MacOS/Blender';
if (!existsSync(blender) && !process.env.BLENDER) {
  console.error(`Blender not found at ${blender}. Set BLENDER to its executable.`);
  process.exit(1);
}

const script = resolve(import.meta.dirname, '..', 'blender', 'aircraft.py');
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
