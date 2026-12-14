// The frame bucket (issue #36; the design is in design/implementation-plan.md, "The frame bucket"):
// Cloudflare R2's `tin-geese-public`, served at https://frames.tingeese.dev, one folder per
// version of the frames (v1/, v2/), never changed once uploaded. What the page, the local server
// and the upload script share: the bucket's names, the headers every object carries, reading the
// page's frame URLs, the local server's rewrite of them, and AWS Signature Version 4, which R2's
// S3 API takes.

import { createHash, createHmac } from 'node:crypto';

export const HOST = 'frames.tingeese.dev';
export const ORIGIN = `https://${HOST}`;
export const BUCKET = 'tin-geese-public';
// The site the bucket's CORS rule lets read it.
export const SITE = 'https://tingeese.dev';
// A version folder never changes, so every object in it, the manifest too, is cached for a year.
export const CACHE = 'public, max-age=31536000, immutable';
// A version folder's name: v and a number. Other names are scratch folders, for trying an upload.
export const VERSION = /^v\d+$/;
export const FOLDER = /^[a-z0-9][a-z0-9-]*$/;

export const TYPES = {
  '.json': 'application/json; charset=utf-8',
  '.avif': 'image/avif',
  '.webp': 'image/webp',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
};

export const typeOf = (path) => TYPES[path.slice(path.lastIndexOf('.'))] ?? 'application/octet-stream';

// The scene box's frame URLs in the page: the manifest it names in data-frames, the folder that
// is in, and the first still's src and srcset ([url, width] pairs).
export function pageFrames(html) {
  const scene = html.match(/<div class="scene"[^>]*\sdata-frames="([^"]+)"/);
  const first = html.match(/<img class="first"[^>]*>/);
  if (!scene || !first) throw new Error('the page has no scene box with data-frames and a first still');
  const attr = (name) => first[0].match(new RegExp(`\\s${name}="([^"]*)"`))?.[1];
  const manifest = scene[1];
  return {
    manifest,
    folder: manifest.replace(/[^/]*$/, ''),
    src: attr('src'),
    srcset: attr('srcset')
      .split(',')
      .map((s) => s.trim().split(/\s+/))
      .map(([url, w]) => [url, Number(w.slice(0, -1))]),
  };
}

// The page as the local server serves it (scripts/serve.mjs): the bucket's version folder is
// /frames/, the folder standing in for the bucket, and the first still is that folder's, from its
// manifest's tiers and its first stop's still. With no local manifest only the folder changes.
// The page's own text is not changed.
export function localPage(html, manifest) {
  const page = pageFrames(html);
  let out = html.replaceAll(page.folder, '/frames/');
  const still = manifest?.stills && Object.values(manifest.stills)[0];
  if (!still || !manifest.tiers?.still?.length) return out;
  const at = (w) => `/frames/${still.replace('{w}', String(w))}`;
  const widths = manifest.tiers.still;
  const srcset = widths.map((w) => `${at(w)} ${w}w`).join(', ');
  return out.replace(/<img class="first"[^>]*>/, (img) =>
    img.replace(/\ssrc="[^"]*"/, ` src="${at(widths[0])}"`).replace(/\ssrcset="[^"]*"/, ` srcset="${srcset}"`),
  );
}

// ---------- AWS Signature Version 4, for R2's S3 API ----------

const sha256 = (data) => createHash('sha256').update(data).digest('hex');
const hmac = (key, data) => createHmac('sha256', key).update(data).digest();
export const EMPTY = sha256('');
export const hashOf = sha256;

// RFC 3986 encoding, as SigV4 wants it: everything but A-Z a-z 0-9 - _ . ~ is escaped.
const encode = (s) => encodeURIComponent(s).replace(/[!'()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`);
export const encodeKey = (key) => key.split('/').map(encode).join('/');

// Signs a request: returns the headers to send, with x-amz-date, x-amz-content-sha256 and
// Authorization added. Every header given is signed. `payload` is the body's SHA-256 in hex.
export function sign({ method, url, headers = {}, payload = EMPTY, key, secret, region = 'auto', service = 's3', date = new Date() }) {
  const u = new URL(url);
  const stamp = date.toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
  const day = stamp.slice(0, 8);
  const all = { ...Object.fromEntries(Object.entries(headers).map(([k, v]) => [k.toLowerCase(), String(v).trim()])) };
  all.host = u.host;
  all['x-amz-content-sha256'] = payload;
  all['x-amz-date'] = stamp;
  const names = Object.keys(all).sort();
  const query = [...u.searchParams]
    .map(([k, v]) => [encode(k), encode(v)])
    .sort(([a, x], [b, y]) => (a < b ? -1 : a > b ? 1 : x < y ? -1 : x > y ? 1 : 0))
    .map(([k, v]) => `${k}=${v}`)
    .join('&');
  const canonical = [
    method,
    u.pathname,
    query,
    names.map((n) => `${n}:${all[n]}\n`).join(''),
    names.join(';'),
    payload,
  ].join('\n');
  const scope = `${day}/${region}/${service}/aws4_request`;
  const toSign = ['AWS4-HMAC-SHA256', stamp, scope, sha256(canonical)].join('\n');
  const signing = hmac(hmac(hmac(hmac(`AWS4${secret}`, day), region), service), 'aws4_request');
  const signature = createHmac('sha256', signing).update(toSign).digest('hex');
  delete all.host;
  return {
    ...all,
    authorization: `AWS4-HMAC-SHA256 Credential=${key}/${scope}, SignedHeaders=${names.join(';')}, Signature=${signature}`,
  };
}
