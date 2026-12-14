// Uploads a folder of frames to the frame bucket as one version, and checks what the bucket
// serves (issue #36; the design is in design/implementation-plan.md, "The frame bucket").
//
// The folder is what `npm run frames:encode` writes: manifest.json, the frames it names and
// sizes.json. It goes to VERSION/ in the bucket, through R2's S3 API, every object with the
// content type of its extension and a year's immutable Cache-Control (scripts/bucket.mjs). The
// manifest goes last, so a version without one is an upload that stopped, which the page cannot
// play. A version is never changed: the script stops if VERSION/ already holds anything, unless
// --resume, which uploads what is missing and stops if anything there differs from the folder.
// It ends with --check.
//
// --check VERSION asks the site's address for the version's manifest, as the page does, and checks
// the status, the CORS and cache headers, and that it is the folder's (with --from) and every
// tier of the first still; and, if the page names VERSION, that the page's first still is the
// manifest's.
//
// --delete FOLDER deletes a scratch folder (a name not v and a number), such as one used to try an
// upload. A version the page may be using is never deleted.
//
// Credentials come from the environment, from an R2 API token with Object Read & Write on the
// bucket: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY. They are never written down.
//
// Usage: npm run frames:upload -- VERSION [--from DIR] [--resume] [--dry-run]
//        npm run frames:upload -- --check VERSION [--from DIR]
//        npm run frames:upload -- --delete FOLDER
//   VERSION      v1, v2 and so on; or a scratch folder's name
//   --from DIR   the frames to upload (default renders/blockout/frames)
//   --resume     finish an upload that stopped
//   --dry-run    say what would be uploaded, and upload nothing

import { readFile, stat } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { join, resolve } from 'node:path';
import { isDeepStrictEqual } from 'node:util';

import { BUCKET, CACHE, FOLDER, ORIGIN, SITE, VERSION, encodeKey, hashOf, pageFrames, sign, typeOf } from './bucket.mjs';
import { files } from './encode-frames.mjs';

const root = resolve(import.meta.dirname, '..');
const PARALLEL = 16;
const TRIES = 4;

// ---------- The S3 API ----------

function account() {
  const env = (name) => {
    const value = process.env[name];
    if (!value) throw new Error(`${name} is not set: see the header of scripts/upload-frames.mjs`);
    return value;
  };
  return {
    endpoint: `https://${env('R2_ACCOUNT_ID')}.r2.cloudflarestorage.com/${process.env.R2_BUCKET || BUCKET}`,
    key: env('R2_ACCESS_KEY_ID'),
    secret: env('R2_SECRET_ACCESS_KEY'),
  };
}

async function s3(r2, method, path, { query = {}, headers = {}, body } = {}) {
  const url = new URL(`${r2.endpoint}/${encodeKey(path)}`.replace(/\/$/, ''));
  for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v);
  for (let attempt = 1; ; attempt++) {
    const signed = sign({ method, url: url.href, headers, payload: body ? hashOf(body) : undefined, key: r2.key, secret: r2.secret });
    let response;
    try {
      response = await fetch(url, { method, headers: signed, body });
    } catch (error) {
      if (attempt < TRIES) continue;
      throw error;
    }
    if (response.ok || response.status === 404 || (response.status < 500 && response.status !== 429) || attempt >= TRIES) {
      return response;
    }
    await new Promise((done) => setTimeout(done, 500 * 2 ** attempt));
  }
}

const tag = (xml, name) => [...xml.matchAll(new RegExp(`<${name}>([^<]*)</${name}>`, 'g'))].map((m) => m[1]);
const unescape = (s) => s.replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');

// Every object under a prefix: a map from key to ETag (the MD5 of a file uploaded whole).
async function list(r2, prefix) {
  const found = new Map();
  let token;
  do {
    const query = { 'list-type': '2', prefix, ...(token ? { 'continuation-token': token } : {}) };
    const response = await s3(r2, 'GET', '', { query });
    const xml = await response.text();
    if (!response.ok) throw new Error(`listing ${prefix}: ${response.status} ${xml.slice(0, 300)}`);
    for (const block of xml.match(/<Contents>.*?<\/Contents>/gs) ?? []) {
      found.set(unescape(tag(block, 'Key')[0]), unescape(tag(block, 'ETag')[0]).replace(/"/g, ''));
    }
    token = tag(xml, 'IsTruncated')[0] === 'true' ? unescape(tag(xml, 'NextContinuationToken')[0]) : undefined;
  } while (token);
  return found;
}

async function put(r2, key, body) {
  const response = await s3(r2, 'PUT', key, { headers: { 'content-type': typeOf(key), 'cache-control': CACHE }, body });
  if (!response.ok) throw new Error(`uploading ${key}: ${response.status} ${(await response.text()).slice(0, 300)}`);
}

async function pool(jobs, size) {
  let next = 0;
  await Promise.all(
    Array.from({ length: Math.min(size, jobs.length) }, async () => {
      while (next < jobs.length) await jobs[next++]();
    }),
  );
}

const md5 = (body) => createHash('md5').update(body).digest('hex');
const mb = (bytes) => `${(bytes / 1e6).toFixed(1)} MB`;

// ---------- Upload ----------

// The files a folder of frames holds for the bucket: every frame its manifest names, sizes.json
// if there is one, and the manifest last. Stops if any frame is missing.
export async function folderFiles(from) {
  const manifest = JSON.parse(await readFile(join(from, 'manifest.json'), 'utf8'));
  const paths = files(manifest).map((f) => f.path);
  const missing = [];
  let bytes = 0;
  for (const path of paths) {
    try {
      bytes += (await stat(join(from, path))).size;
    } catch {
      missing.push(path);
    }
  }
  if (missing.length) {
    throw new Error(`${missing.length} frames the manifest names are missing from ${from}, such as ${missing.slice(0, 5).join(', ')}`);
  }
  const extra = [];
  try {
    await stat(join(from, 'sizes.json'));
    extra.push('sizes.json');
  } catch {}
  return { manifest, paths: [...paths, ...extra, 'manifest.json'], bytes };
}

export async function upload(version, { from, resume = false, dryRun = false, log = console.log } = {}) {
  if (!FOLDER.test(version)) throw new Error(`a version is v and a number, or a scratch folder's name: not ${version}`);
  const { paths, bytes } = await folderFiles(from);
  log(`${from}: ${paths.length} files, ${mb(bytes)}, to ${version}/`);
  const r2 = account();
  const there = await list(r2, `${version}/`);
  if (there.size && !resume) {
    throw new Error(`${version}/ already holds ${there.size} objects. A version is never changed: upload to a new one, or --resume an upload that stopped.`);
  }
  const differ = [];
  const jobs = [];
  let skipped = 0;
  let sent = 0;
  const manifestKey = `${version}/manifest.json`;
  for (const path of paths) {
    const key = `${version}/${path}`;
    if (key === manifestKey) continue;
    jobs.push(async () => {
      const body = await readFile(join(from, path));
      if (there.has(key)) {
        if (there.get(key) === md5(body)) skipped++;
        else differ.push(key);
        return;
      }
      if (!dryRun) await put(r2, key, body);
      if (++sent % 200 === 0) log(`  ${sent} uploaded`);
    });
  }
  await pool(jobs, PARALLEL);
  if (differ.length) {
    throw new Error(`${differ.length} objects in ${version}/ differ from ${from}, such as ${differ.slice(0, 5).join(', ')}: a version is never changed`);
  }
  const manifest = await readFile(join(from, 'manifest.json'));
  if (there.has(manifestKey)) {
    if (there.get(manifestKey) !== md5(manifest)) throw new Error(`${manifestKey} differs from ${from}'s: a version is never changed`);
    skipped++;
  } else {
    if (!dryRun) await put(r2, manifestKey, manifest);
    sent++;
  }
  log(`${dryRun ? 'would upload' : 'uploaded'} ${sent} files${skipped ? `, ${skipped} already there` : ''}`);
  return { sent, skipped };
}

// ---------- Check ----------

export async function check(version, { from, log = console.log } = {}) {
  const problems = [];
  const url = `${ORIGIN}/${version}/manifest.json`;
  const ask = (u, method = 'GET') => fetch(u, { method, headers: { Origin: SITE } });
  const response = await ask(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const allowed = response.headers.get('access-control-allow-origin');
  if (allowed !== SITE && allowed !== '*') problems.push(`${url} allows the origin ${allowed ?? '(none)'}, not ${SITE}`);
  const cache = response.headers.get('cache-control');
  if (cache !== CACHE) problems.push(`${url} is cached as "${cache}", not "${CACHE}"`);
  const manifest = await response.json();
  if (from) {
    const local = JSON.parse(await readFile(join(from, 'manifest.json'), 'utf8'));
    if (!isDeepStrictEqual(manifest, local)) problems.push(`${url} is not ${from}'s manifest`);
  }
  // Asked again, the manifest should come from Cloudflare's cache, with its CORS header still on.
  const again = await ask(url);
  await again.arrayBuffer();
  if (again.headers.get('access-control-allow-origin') !== allowed) problems.push(`${url} asked again lost its CORS header`);
  // DYNAMIC or BYPASS: Cloudflare will never cache it, which is the cache rule missing (it does not
  // cache .json by default). A MISS can happen on any ask, at an edge that has not seen it.
  const status = again.headers.get('cf-cache-status');
  if (status === 'DYNAMIC' || status === 'BYPASS') {
    problems.push(`${url} is not cached by Cloudflare (${status}): check the cache rule on ${new URL(ORIGIN).host}`);
  }
  log(`${url}: ${response.status}, CORS ${allowed}, ${cache}, cache ${again.headers.get('cf-cache-status') ?? '?'} on the second ask`);

  const first = Object.values(manifest.stills)[0];
  for (const w of manifest.tiers.still) {
    const still = `${ORIGIN}/${version}/${first.replace('{w}', String(w))}`;
    const head = await fetch(still, { method: 'HEAD' });
    if (!head.ok) problems.push(`${still}: ${head.status}`);
    else if (head.headers.get('content-type') !== typeOf(still)) problems.push(`${still} is served as ${head.headers.get('content-type')}`);
    else if (head.headers.get('cache-control') !== CACHE) problems.push(`${still} is cached as "${head.headers.get('cache-control')}"`);
  }

  const page = pageFrames(await readFile(join(root, 'site', 'index.html'), 'utf8'));
  if (page.manifest === url) {
    const want = manifest.tiers.still.map((w) => [`${ORIGIN}/${version}/${first.replace('{w}', String(w))}`, w]);
    if (!isDeepStrictEqual(page.srcset, want)) problems.push(`the page's first still is not the manifest's: ${JSON.stringify(page.srcset)}`);
    if (page.src !== want[0][0]) problems.push(`the page's first still's src is ${page.src}, not ${want[0][0]}`);
    log(`the page names ${version}, and its first still is the manifest's`);
  } else {
    log(`the page names ${page.manifest}, not this version`);
  }
  if (problems.length) throw new Error(problems.join('\n'));
  log('ok');
}

// ---------- Delete ----------

export async function remove(folder, { log = console.log } = {}) {
  if (!FOLDER.test(folder)) throw new Error(`not a folder name: ${folder}`);
  if (VERSION.test(folder)) throw new Error(`${folder}/ is a version, which the page may be using: delete it in Cloudflare's dashboard if you mean to`);
  const r2 = account();
  const keys = [...(await list(r2, `${folder}/`)).keys()];
  await pool(
    keys.map((key) => async () => {
      const response = await s3(r2, 'DELETE', key);
      if (!response.ok && response.status !== 404) throw new Error(`deleting ${key}: ${response.status}`);
    }),
    PARALLEL,
  );
  log(`deleted ${keys.length} objects from ${folder}/`);
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const flag = (name) => {
    const at = args.indexOf(name);
    return at >= 0 && Boolean(args.splice(at, 1));
  };
  const value = (name) => {
    const at = args.indexOf(name);
    if (at < 0) return undefined;
    if (!args[at + 1]) {
      console.error(`${name} needs a value`);
      process.exit(1);
    }
    return args.splice(at, 2)[1];
  };
  const fromArg = value('--from');
  const from = resolve(fromArg ?? join(root, 'renders', 'blockout', 'frames'));
  const checking = value('--check');
  const deleting = value('--delete');
  const resume = flag('--resume');
  const dryRun = flag('--dry-run');
  try {
    if (deleting) await remove(deleting);
    else if (checking) await check(checking, { from: fromArg ? from : undefined });
    else {
      const [version] = args;
      if (!version) throw new Error('name the version to upload to, such as v1: see the header of scripts/upload-frames.mjs');
      await upload(version, { from, resume, dryRun });
      if (!dryRun) await check(version, { from });
    }
  } catch (error) {
    // fetch's own message is only "fetch failed": its cause says why, such as ENOTFOUND.
    console.error(error.cause ? `${error.message}: ${error.cause.message ?? error.cause}` : error.message);
    process.exit(1);
  }
}
