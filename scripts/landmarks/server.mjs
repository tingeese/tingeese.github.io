// Serves the page for clicking landmarks on reference photos (issue #76).
//
//   node scripts/landmarks/server.mjs [port]
//
// The photos are read from the git-ignored renders/issue-76/photos/ and the clicks are saved to
// blender/reference/canopy-points.json, which is in git. A development tool: no part of the site.

import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises';
import { dirname, join, basename, extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const photos = join(root, 'renders', 'issue-76', 'photos');
const points = join(root, 'blender', 'reference', 'canopy-points.json');
const port = Number(process.argv[2]) || 8040;

const types = { '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.jpg': 'image/jpeg' };

async function send(res, file) {
  try {
    const body = await readFile(file);
    res.writeHead(200, { 'Content-Type': types[extname(file)] ?? 'application/octet-stream', 'Cache-Control': 'no-store' });
    res.end(body);
  } catch {
    res.writeHead(404).end('Not found');
  }
}

createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  if (path === '/') return send(res, join(here, 'index.html'));
  if (path === '/landmarks.json') return send(res, join(here, 'landmarks.json'));
  if (path === '/available') {
    const files = await readdir(photos).catch(() => []);
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify(files.filter((f) => f.endsWith('.jpg'))));
  }
  if (path === '/sources.json') return send(res, join(photos, 'sources.json'));
  if (path.startsWith('/photos/')) return send(res, join(photos, basename(path)));
  if (path === '/points' && req.method === 'GET') {
    const body = await readFile(points, 'utf8').catch(() => '{"photos":{}}');
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
    return res.end(body);
  }
  if (path === '/points' && req.method === 'PUT') {
    let body = '';
    for await (const chunk of req) body += chunk;
    try {
      const data = JSON.parse(body);
      await mkdir(dirname(points), { recursive: true });
      await writeFile(points, JSON.stringify(data, null, 1) + '\n');
      return res.writeHead(204).end();
    } catch (error) {
      return res.writeHead(400).end(String(error));
    }
  }
  res.writeHead(404).end('Not found');
}).listen(port, '127.0.0.1', () => console.log(`Landmarks: http://localhost:${port}`));
