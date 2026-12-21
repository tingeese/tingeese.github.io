// Makes the page's social preview image, site/social.jpg, the picture a link to tingeese.dev shows
// in a chat, a post or a search result (the og:image and twitter:image in site/index.html). It is
// a crop of a still the render pipeline already made, E's view of the aircraft in front of the
// hangar with the mark on its gable: nothing new is rendered, and nothing is drawn over it.
//
// 1200 by 630 (1.91:1), the size Open Graph and X's large card ask for, JPEG, since not every site
// that reads previews takes AVIF or WebP. The still is scaled to `SCALE` px wide and cut to 1200 by
// 630 from its middle, `TOP` px down, which keeps the lettering on the gable and the chocks under
// the main wheels.
//
// Usage: npm run social -- MASTER     MASTER is a still's master, 2560 px wide, such as
//                                     renders/sweep_v2/masters/stills/engines.png
// Run it again when the page moves to a new version of the frames.

import sharp from 'sharp';
import { join } from 'node:path';

const OUT = join(import.meta.dirname, '..', 'site', 'social.jpg');
const WIDTH = 1200;
const HEIGHT = 630;
const SCALE = 1200; // the still's width before the crop
const TOP = 16; // px of the scaled still above the crop

const master = process.argv[2];
if (!master) {
  console.error('Usage: npm run social -- MASTER (a still, such as renders/sweep_v2/masters/stills/engines.png)');
  process.exit(1);
}

const { width, height } = await sharp(master).metadata();
const scaled = Math.round((height * SCALE) / width);
if (scaled < TOP + HEIGHT) {
  console.error(`${master} is ${width} by ${height}: too short for a ${WIDTH} by ${HEIGHT} crop`);
  process.exit(1);
}

const info = await sharp(master)
  .resize(SCALE)
  .extract({ left: (SCALE - WIDTH) / 2, top: TOP, width: WIDTH, height: HEIGHT })
  .jpeg({ quality: 84, mozjpeg: true })
  .toFile(OUT);
console.log(`site/social.jpg: ${info.width} by ${info.height}, ${Math.round(info.size / 1024)} KB, from ${master}`);
