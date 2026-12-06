// Serves site/ for local viewing and for the Playwright checks, the way GitHub Pages does:
// a folder serves its index.html, and a folder asked for without its trailing slash redirects
// to it. Development only: the site itself has no server.
//
// It also serves the git-ignored frames/ folder at /frames/, standing in for the frame bucket, so
// the test frames from scripts/test-frames.mjs play in the page. Without the folder, /frames/
// answers 404 and the page works without a scene, as on GitHub Pages. `--frames DIR` serves
// another folder there instead, such as the blockout frames (blender/aircraft.py --frames).
// `--bare` leaves the blue and the grid off the scene, to review frames the overlays would cover
// (at A and B they cover the whole box); it adds a style to the HTML it serves, not to site/.
//
// Usage: node scripts/serve.mjs [port] [--frames DIR] [--bare]   (default 8000, frames/)

import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';

const root = resolve(import.meta.dirname, '..', 'site');
const args = process.argv.slice(2);
const bareAt = args.indexOf('--bare');
const bare = bareAt >= 0 && Boolean(args.splice(bareAt, 1));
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
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.woff2': 'font/woff2',
  '.txt': 'text/plain; charset=utf-8',
};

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
    if (bare && extname(file) === '.html') body = Buffer.from(String(body).replace('</head>', `${bareStyle}</head>`));
    res.writeHead(200, {
      'Content-Type': types[extname(file)] ?? 'application/octet-stream',
      'Cache-Control': 'no-store',
    });
    res.end(req.method === 'HEAD' ? undefined : body);
  } catch {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' }).end('Not found');
  }
}).listen(port, '127.0.0.1', () => {
  console.log(`Serving site/ at http://localhost:${port}, and ${frames} at /frames/`);
});
