// Checks the frame bucket's shared code and the upload script (scripts/bucket.mjs,
// scripts/upload-frames.mjs) without the bucket: the request signing against AWS's published
// example, the page naming a version folder of the bucket with its first still at every still
// tier, the local server's rewrite of those URLs, the files a folder of frames uploads (the
// manifest last, a missing frame stopping it), and the names it refuses. Run with
// `npm run check:faces` (`node --test "scripts/*.test.mjs"`).

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';

import { CACHE, EMPTY, ORIGIN, VERSION, localPage, pageFrames, sign, typeOf } from './bucket.mjs';
import { TIERS } from './encode-frames.mjs';
import { folderFiles, remove, upload } from './upload-frames.mjs';

const html = readFileSync(join(import.meta.dirname, '..', 'site', 'index.html'), 'utf8');

test('signs a request as AWS\'s example does', () => {
  // "Example: GET Object" in the Amazon S3 API reference, Signature Version 4 (header auth).
  const headers = sign({
    method: 'GET',
    url: 'https://examplebucket.s3.amazonaws.com/test.txt',
    headers: { Range: 'bytes=0-9' },
    payload: EMPTY,
    key: 'AKIAIOSFODNN7EXAMPLE',
    secret: 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY',
    region: 'us-east-1',
    date: new Date('2013-05-24T00:00:00Z'),
  });
  assert.equal(
    headers.authorization,
    'AWS4-HMAC-SHA256 Credential=AKIAIOSFODNN7EXAMPLE/20130524/us-east-1/s3/aws4_request, ' +
      'SignedHeaders=host;range;x-amz-content-sha256;x-amz-date, ' +
      'Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41',
  );
  assert.equal(headers['x-amz-date'], '20130524T000000Z');
});

test('the page names a version of the bucket, and its first still at every still tier', () => {
  const page = pageFrames(html);
  const version = page.manifest.match(new RegExp(`^${ORIGIN}/([^/]+)/manifest\\.json$`))?.[1];
  assert.ok(version && VERSION.test(version), `data-frames is ${page.manifest}`);
  const want = TIERS.still.map((w) => [`${page.folder}stills/${w}/drawing.avif`, w]);
  assert.deepEqual(page.srcset, want);
  assert.equal(page.src, want[0][0]);
});

test('the local server serves the bucket\'s folder from /frames/, with the local first still', () => {
  const manifest = { tiers: { still: [960] }, stills: { drawing: 'stills/{w}/drawing.webp', structure: 'stills/{w}/structure.webp' } };
  const local = pageFrames(localPage(html, manifest));
  assert.equal(local.manifest, '/frames/manifest.json');
  assert.deepEqual(local.srcset, [['/frames/stills/960/drawing.webp', 960]]);
  assert.equal(local.src, '/frames/stills/960/drawing.webp');
  assert.ok(!localPage(html, manifest).includes(ORIGIN));

  const bare = pageFrames(localPage(html, null));
  assert.equal(bare.manifest, '/frames/manifest.json');
  const page = pageFrames(html);
  assert.deepEqual(bare.srcset, page.srcset.map(([u, w]) => [u.replace(page.folder, '/frames/'), w]));
});

test('every object carries the content type of its extension', () => {
  assert.equal(typeOf('v1/stills/1280/drawing.avif'), 'image/avif');
  assert.equal(typeOf('v1/moves/960/a-b/001.webp'), 'image/webp');
  assert.equal(typeOf('v1/manifest.json'), 'application/json; charset=utf-8');
  assert.match(CACHE, /immutable/);
});

test('a folder uploads every frame its manifest names, sizes.json, and the manifest last', async (t) => {
  const from = mkdtempSync(join(tmpdir(), 'bucket-'));
  t.after(() => rmSync(from, { recursive: true, force: true }));
  const manifest = {
    format: 1,
    aspect: 1.44,
    tiers: { still: [1280], move: [960] },
    stills: { drawing: 'stills/{w}/drawing.avif', structure: 'stills/{w}/structure.avif' },
    moves: [{ from: 'drawing', to: 'structure', frames: 2, ms: 100, src: 'moves/{w}/drawing-structure/{n}.avif' }],
  };
  const write = (path, body = 'x') => {
    mkdirSync(dirname(join(from, path)), { recursive: true });
    writeFileSync(join(from, path), body);
  };
  write('manifest.json', JSON.stringify(manifest));
  write('stills/1280/drawing.avif');
  write('moves/960/drawing-structure/001.avif');
  write('moves/960/drawing-structure/002.avif');
  await assert.rejects(folderFiles(from), /1 frames the manifest names are missing.*stills\/1280\/structure\.avif/);

  write('stills/1280/structure.avif');
  write('sizes.json', '{}');
  const { paths, bytes } = await folderFiles(from);
  assert.deepEqual(paths, [
    'stills/1280/drawing.avif',
    'stills/1280/structure.avif',
    'moves/960/drawing-structure/001.avif',
    'moves/960/drawing-structure/002.avif',
    'sizes.json',
    'manifest.json',
  ]);
  assert.equal(bytes, 4);
});

test('refuses a bad version name, and to delete a version', async () => {
  await assert.rejects(upload('V1/../x', { from: '.' }), /a version is v and a number/);
  await assert.rejects(remove('v1'), /is a version/);
  await assert.rejects(remove('../x'), /not a folder name/);
});
