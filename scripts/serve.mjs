// Serves site/ for local viewing and for the Playwright checks, the way GitHub Pages does:
// a folder serves its index.html, a folder asked for without its trailing slash redirects
// to it, and an address with no file answers 404 with site/404.html. Development only: the site
// itself has no server.
//
// It also serves the git-ignored frames/ folder at /frames/, standing in for the frame bucket, so
// the test frames from scripts/test-frames.mjs play in the page. The page names a version folder
// in the bucket (#36); the HTML it serves names /frames/ instead, with the first still that
// folder's manifest names (scripts/bucket.mjs, localPage), so the page and the checks never ask
// the bucket. Without the folder, /frames/ answers 404 and the page works without a scene.
// `--frames DIR` serves another folder there instead, such as the blockout frames
// (blender/aircraft.py --frames). `--bucket` serves the page as it is, playing the bucket's frames
// (its CORS rule lets in http://localhost:8000).
// `--bare` leaves the blue and the grid off the scene, to review frames the overlays would cover
// (at A and B they cover the whole box); it adds a style to the HTML it serves, not to site/.
//
// Usage: node scripts/serve.mjs [port] [--frames DIR | --bucket] [--bare]   (default 8000, frames/)

import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';

import { localPage } from './bucket.mjs';

const root = resolve(import.meta.dirname, '..', 'site');
const args = process.argv.slice(2);
const bareAt = args.indexOf('--bare');
const bare = bareAt >= 0 && Boolean(args.splice(bareAt, 1));
const bucketAt = args.indexOf('--bucket');
const bucket = bucketAt >= 0 && Boolean(args.splice(bucketAt, 1));
const bareStyle = '<style>.scene > .blue, .scene > .grid { display: none; }</style>';
const flag = args.indexOf('--frames');
if (flag >= 0 && !args[flag + 1]) {
  console.error('--frames needs a folder');
  process.exit(1);
}
const frames = flag >= 0 ? resolve(args.splice(flag, 2)[1]) : resolve(import.meta.dirname, '..', 'frames');
const port = Number(args[0] ?? process.env.PORT ?? 8000);

const types = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.woff2': 'font/woff2',
  '.txt': 'text/plain; charset=utf-8',
};

async function localManifest() {
  try {
    return JSON.parse(await readFile(join(frames, 'manifest.json'), 'utf8'));
  } catch {
    return null;
  }
}

async function isDirectory(path) {
  try {
    return (await stat(path)).isDirectory();
  } catch {
    return false;
  }
}

createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  let pathname;
  try {
    pathname = decodeURIComponent(url.pathname);
  } catch {
    res.writeHead(400).end('Bad request');
    return;
  }

  const [dir, path] = pathname.startsWith('/frames/') ? [frames, pathname.slice('/frames'.length)] : [root, pathname];
  let file = normalize(join(dir, path));
  if (file !== dir && !file.startsWith(dir + sep)) {
    res.writeHead(403).end('Forbidden');
    return;
  }

  if (await isDirectory(file)) {
    if (!pathname.endsWith('/')) {
      res.writeHead(301, { Location: pathname + '/' + url.search }).end();
      return;
    }
    file = join(file, 'index.html');
  }

  try {
    let body = await readFile(file);
    if (extname(file) === '.html') {
      let html = String(body);
      if (!bucket && html.includes('data-frames=')) html = localPage(html, await localManifest());
      if (bare) html = html.replace('</head>', `${bareStyle}</head>`);
      body = Buffer.from(html);
    }
    res.writeHead(200, {
      'Content-Type': types[extname(file)] ?? 'application/octet-stream',
      'Cache-Control': 'no-store',
    });
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    // GitHub Pages answers an address it has no file for with site/404.html, status 404.
    const notFound = dir === root ? await readFile(join(root, '404.html')).catch(() => null) : null;
    if (notFound) {
      res.writeHead(404, { 'Content-Type': types['.html'], 'Cache-Control': 'no-store' });
      res.end(req.method === 'HEAD' ? undefined : notFound);
    } else {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Not found');
    }
  }
}).listen(port, '127.0.0.1', () => {
  console.log(`Serving site/ at http://localhost:${port}, ${bucket ? 'with the bucket\'s frames' : `and ${frames} at /frames/`}`);
});
