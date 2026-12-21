// Draws the site's icons from the mark's goose (blender/brand/goose.svg), in the mark's colours: the
// goose in the band's blue with its block shade in --pencil, stepped down and to the right, mirrored
// so it flies right as it does on the nose. It is painted on the grey of the hangar's corrugated
// cladding (blender/surroundings/hangar.py, linear 0.52, 0.54, 0.53), with the corrugation's ridges
// shaded in where the icon is big enough to show them. The outline is scaled, placed and mirrored only.
//
// Usage: npm run favicon      writes into site/:
//   favicon.svg               the icon browsers use
//   favicon.ico               16, 32 and 48 px, for browsers and tools that ask for /favicon.ico
//   apple-touch-icon.png      180 px, square (iOS rounds the corners itself)

import sharp from 'sharp';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { GOOSE } from './instrument-faces.mjs';

const ROOT = join(import.meta.dirname, '..');
const SITE = join(ROOT, 'site');
const BLUE = '#1c3f7d'; // the mark's blue, the page's --paper
const PENCIL = '#f5d76e'; // the mark's block shade, the page's --pencil
const METAL = '#858a87'; // the hangar's cladding (0.52, 0.54, 0.53), as dark as it looks in the renders

// The icon is a 64-unit square. The goose spans `width` of it; the shade is stepped by `shade`;
// `ridges` corrugations run up the sheet (none for a plain sheet).
function icon({ width, shade, radius, ridges = 0 }) {
  const s = width / GOOSE.w;
  const gh = GOOSE.h * s;
  const x = (64 - width - shade) / 2;
  const y = (64 - gh - shade) / 2;
  const goose = (dx, dy, fill) => {
    const place = `translate(${x + dx + width + GOOSE.x * s} ${y + dy - GOOSE.y * s}) scale(${-s} ${s})`;
    return `<path transform="${place} translate(0 880) scale(.1 -.1)" d="${GOOSE.d}" fill="${fill}"/>`;
  };
  const pitch = 64 / Math.max(ridges, 1);
  const sheet = ridges
    ? `<defs><linearGradient id="r" x2="1"><stop offset="0" stop-color="#000" stop-opacity=".16"/>`
      + `<stop offset=".35" stop-color="#fff" stop-opacity=".22"/><stop offset=".6" stop-color="#fff" stop-opacity="0"/>`
      + `<stop offset="1" stop-color="#000" stop-opacity=".16"/></linearGradient>`
      + `<pattern id="c" width="${pitch}" height="64" patternUnits="userSpaceOnUse">`
      + `<rect width="${pitch}" height="64" fill="url(#r)"/></pattern></defs>`
      + `<rect width="64" height="64" rx="${radius}" fill="${METAL}"/><rect width="64" height="64" rx="${radius}" fill="url(#c)"/>`
    : `<rect width="64" height="64" rx="${radius}" fill="${METAL}"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">`
    + sheet
    + goose(shade, shade, PENCIL)
    + goose(0, 0, BLUE)
    + `</svg>\n`;
}

// Small sizes get a bigger goose, a heavier shade and a plain sheet, so they still read at 16 px.
const big = icon({ width: 54, shade: 2, radius: 12, ridges: 8 });
const small = icon({ width: 60, shade: 3, radius: 10 });
const touch = icon({ width: 48, shade: 2, radius: 0, ridges: 10 });

const png = (svg, size) => sharp(Buffer.from(svg), { density: (72 * size) / 64 }).resize(size, size).png().toBuffer();

// An ICO holding PNG images, which every current browser reads.
function ico(images) {
  const head = Buffer.alloc(6 + 16 * images.length);
  head.writeUInt16LE(0, 0);
  head.writeUInt16LE(1, 2);
  head.writeUInt16LE(images.length, 4);
  let offset = head.length;
  images.forEach(({ size, data }, i) => {
    const e = 6 + 16 * i;
    head.writeUInt8(size % 256, e);
    head.writeUInt8(size % 256, e + 1);
    head.writeUInt16LE(1, e + 4); // colour planes
    head.writeUInt16LE(32, e + 6); // bits per pixel
    head.writeUInt32LE(data.length, e + 8);
    head.writeUInt32LE(offset, e + 12);
    offset += data.length;
  });
  return Buffer.concat([head, ...images.map((im) => im.data)]);
}

writeFileSync(join(SITE, 'favicon.svg'), big);
writeFileSync(join(SITE, 'favicon.ico'), ico([
  { size: 16, data: await png(small, 16) },
  { size: 32, data: await png(small, 32) },
  { size: 48, data: await png(big, 48) },
]));
writeFileSync(join(SITE, 'apple-touch-icon.png'), await png(touch, 180));
console.log('favicon: wrote site/favicon.svg, site/favicon.ico and site/apple-touch-icon.png');
