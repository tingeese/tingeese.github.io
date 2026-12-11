// Encodes rendered masters into the frames the page plays, and measures them (issue #35; the
// design is in design/implementation-plan.md, "The render pipeline").
//
// `npm run blockout -- --frames` (blender/aircraft.py) renders lossless masters into OUT/masters/:
// stills/<stop>.png, moves/<name>/<nnn>.png and loops/<stop>/<nnn>.png, with sequence.json saying
// what the set is. This script scales each master to every tier of the plan's Frame format that is
// no wider than it, encodes AVIF (or WebP), and writes them with manifest.json, in the format of the
// plan's "Frame player and manifest", into OUT/frames/: the folder `npm run serve -- --frames`
// serves and the bucket holds. It stops if a master is missing or the wrong size, so a manifest is
// never written for a set with holes. It encodes only what is missing or older than its master (or
// than this script, whose quality settings it was made with). It ends by measuring what the folder
// holds: each tier's files and bytes, and what a visit downloads, printed and written to sizes.json.
//
// Usage: npm run frames:encode [-- OUT] [-- --format webp|avif] [-- --to DIR] [-- --allow-missing]
//                              [-- --measure]
//   OUT              the folder --frames rendered into (default renders/blockout)
//   --format F       avif (the default: Robert, 2026-12-11; the plan, WebP or AVIF) or webp
//   --to DIR         where to write (default OUT/frames), to keep two formats side by side
//   --allow-missing  write the manifest though masters are missing, to look at part of a sweep
//   --measure        measure the frames already in the folder, and encode nothing

import { mkdir, readFile, rename, stat, writeFile } from 'node:fs/promises';
import { availableParallelism } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import sharp from 'sharp';

// The plan's resolution tiers, as widths (Frame format). Loop frames are seen at rest and use the
// still tiers.
export const TIERS = { still: [1280, 1920, 2560], move: [960, 1440] };

// Quality, out of 100, for frames seen at rest and frames seen in motion.
export const QUALITY = {
  webp: { still: 90, move: 82 },
  avif: { still: 68, move: 58 },
};

const pad = (n) => String(n).padStart(3, '0');
const evenHeight = (width, aspect) => Math.round(width / aspect / 2) * 2;
const tierKind = (kind) => (kind === 'move' ? 'move' : 'still');

// The tiers a set of masters gives: the plan's that are no wider than the masters, or the masters'
// own width when they are narrower than every tier.
export function tiersFor(sequence) {
  const pick = (kind) => {
    const fit = TIERS[kind].filter((w) => w <= sequence.widths[kind]);
    return fit.length ? fit : [sequence.widths[kind]];
  };
  return { still: pick('still'), move: pick('move') };
}

// Every master a sequence names, with its path under masters/ and its width.
export function masters(sequence) {
  const { still, move } = sequence.widths;
  return [
    ...sequence.stops.map((stop) => ({ kind: 'still', path: `stills/${stop}.png`, width: still })),
    ...sequence.moves.flatMap((m) =>
      Array.from({ length: m.frames }, (_, i) => ({ kind: 'move', path: `moves/${m.name}/${pad(i + 1)}.png`, width: move })),
    ),
    ...sequence.loops.flatMap((l) =>
      Array.from({ length: l.frames }, (_, i) => ({ kind: 'loop', path: `loops/${l.stop}/${pad(i + 1)}.png`, width: still })),
    ),
  ];
}

// Where a master's frame goes at a tier, under the frames folder.
function framePath(master, width, format) {
  const [folder, ...rest] = master.path.replace(/\.png$/, `.${format}`).split('/');
  return [folder, width, ...rest].join('/');
}

function manifestFor(sequence, format) {
  return {
    format: 1,
    aspect: sequence.aspect,
    tiers: tiersFor(sequence),
    stills: Object.fromEntries(sequence.stops.map((stop) => [stop, `stills/{w}/${stop}.${format}`])),
    moves: sequence.moves.map((m) => ({
      from: m.from,
      to: m.to,
      frames: m.frames,
      ms: m.ms,
      src: `moves/{w}/${m.name}/{n}.${format}`,
    })),
    loops: sequence.loops.map((l) => ({ stop: l.stop, frames: l.frames, ms: l.ms, src: `loops/{w}/${l.stop}/{n}.${format}` })),
  };
}

// Every file a manifest names, as the player asks for them: its kind, tier width and path.
export function files(manifest) {
  const at = (src, w, n) => src.replace('{w}', String(w)).replace('{n}', pad(n));
  const list = [];
  for (const w of manifest.tiers.still) {
    for (const src of Object.values(manifest.stills)) list.push({ kind: 'still', width: w, path: at(src, w) });
    for (const l of manifest.loops ?? []) {
      for (let n = 1; n <= l.frames; n++) list.push({ kind: 'loop', width: w, path: at(l.src, w, n) });
    }
  }
  for (const w of manifest.tiers.move) {
    for (const m of manifest.moves) {
      for (let n = 1; n <= m.frames; n++) list.push({ kind: 'move', width: w, path: at(m.src, w, n) });
    }
  }
  return list;
}

const modified = async (file) => {
  try {
    return (await stat(file)).mtimeMs;
  } catch {
    return null;
  }
};

// The first of a long list, for a message.
const few = (list, n = 12) => (list.length > n ? [...list.slice(0, n), `and ${list.length - n} more`] : list);

// Runs the jobs a few at a time.
async function pool(jobs, size) {
  let next = 0;
  await Promise.all(
    Array.from({ length: Math.min(size, jobs.length) }, async () => {
      while (next < jobs.length) await jobs[next++]();
    }),
  );
}

// Encodes the masters in root/masters into `to` (default root/frames) and measures the result.
// Returns { to, encoded, missing, sizes }.
export async function encode(root, { format = 'avif', to = join(root, 'frames'), allowMissing = false, log = () => {} } = {}) {
  if (!QUALITY[format]) throw new Error(`--format is webp or avif, not ${format}`);
  const from = join(root, 'masters');
  let sequence;
  try {
    sequence = JSON.parse(await readFile(join(from, 'sequence.json'), 'utf8'));
  } catch (err) {
    throw new Error(`No masters in ${from}: ${join(from, 'sequence.json')} cannot be read (${err.code ?? err.message}). Render them with npm run blockout -- --frames`);
  }
  if (sequence.format !== 1) throw new Error(`${join(from, 'sequence.json')} is format ${sequence.format}, and this script reads format 1`);

  // Check the whole set before encoding any of it.
  const tiers = tiersFor(sequence);
  const present = [];
  const missing = [];
  const wrong = [];
  for (const m of masters(sequence)) {
    const file = join(from, m.path);
    const time = await modified(file);
    if (time === null) {
      missing.push(m.path);
      continue;
    }
    const meta = await sharp(file).metadata();
    const height = evenHeight(m.width, sequence.aspect);
    if (meta.width !== m.width || meta.height !== height) {
      wrong.push(`${m.path} is ${meta.width} × ${meta.height}, not ${m.width} × ${height}`);
    }
    present.push({ ...m, file, time });
  }
  if (wrong.length) throw new Error(`Masters of the wrong size in ${from}:\n  ${few(wrong).join('\n  ')}`);
  if (missing.length && !allowMissing) {
    throw new Error(
      `${missing.length} of ${missing.length + present.length} masters are missing from ${from}:\n  ${few(missing).join('\n  ')}\n` +
        'Render them (npm run blockout -- --frames --resume), or pass --allow-missing to write the manifest anyway.',
    );
  }

  const script = await modified(fileURLToPath(import.meta.url));
  const jobs = [];
  for (const m of present) {
    for (const width of tiers[tierKind(m.kind)]) {
      const out = join(to, framePath(m, width, format));
      const made = await modified(out);
      if (made !== null && made >= m.time && made >= script) continue;
      jobs.push(async () => {
        await mkdir(dirname(out), { recursive: true });
        let image = sharp(m.file);
        if (width !== m.width) image = image.resize(width, evenHeight(width, sequence.aspect), { kernel: 'lanczos3' });
        const quality = QUALITY[format][tierKind(m.kind)];
        image = format === 'avif' ? image.avif({ quality, effort: 6 }) : image.webp({ quality, effort: 5 });
        // Under another name until it is whole, so a run that is stopped leaves no half-written frame.
        const part = `${out}.part`;
        await image.toFile(part);
        await rename(part, out);
        log(out);
      });
    }
  }
  await pool(jobs, Math.max(2, Math.floor(availableParallelism() / 2)));

  await mkdir(to, { recursive: true });
  await writeFile(join(to, 'manifest.json'), JSON.stringify(manifestFor(sequence, format), null, 2) + '\n');
  const sizes = await measure(to, { render: { samples: sequence.samples, lines: sequence.lines, commit: sequence.commit } });
  return { to, encoded: jobs.length, missing, sizes };
}

// Measures the frames a folder's manifest names: each tier's files and bytes, and what a visit
// downloads at each still tier, with the move tier the plan pairs with it. Writes sizes.json there.
export async function measure(to, extra = {}) {
  const manifest = JSON.parse(await readFile(join(to, 'manifest.json'), 'utf8'));
  const group = { still: 'stills', loop: 'loops', move: 'moves' };
  const tiers = { still: {}, move: {} };
  const total = { files: 0, bytes: 0, missing: 0 };
  for (const w of manifest.tiers.still) tiers.still[w] = { stills: { files: 0, bytes: 0 }, loops: { files: 0, bytes: 0 } };
  for (const w of manifest.tiers.move) tiers.move[w] = { moves: { files: 0, bytes: 0 } };
  for (const f of files(manifest)) {
    let size;
    try {
      size = (await stat(join(to, f.path))).size;
    } catch {
      total.missing++;
      continue;
    }
    const sum = tiers[tierKind(f.kind)][f.width][group[f.kind]];
    sum.files++;
    sum.bytes += size;
    total.files++;
    total.bytes += size;
  }
  const visits = manifest.tiers.still.map((still, i) => {
    const move = manifest.tiers.move[Math.min(i, manifest.tiers.move.length - 1)];
    const reduced = tiers.still[still].stills.bytes;
    return { still, move, bytes: reduced + tiers.still[still].loops.bytes + tiers.move[move].moves.bytes, reduced };
  });
  if (!total.missing) delete total.missing;
  const sizes = { format: files(manifest)[0]?.path.split('.').pop() ?? null, ...extra, tiers, visits, total };
  await writeFile(join(to, 'sizes.json'), JSON.stringify(sizes, null, 2) + '\n');
  return sizes;
}

const mb = (bytes) => `${(bytes / 1e6).toFixed(1)} MB`;

function report(sizes) {
  const lines = [];
  for (const [w, t] of Object.entries(sizes.tiers.still)) {
    lines.push(`stills ${w}: ${t.stills.files} files, ${mb(t.stills.bytes)}`);
    lines.push(`loops  ${w}: ${t.loops.files} files, ${mb(t.loops.bytes)}`);
  }
  for (const [w, t] of Object.entries(sizes.tiers.move)) lines.push(`moves  ${w}: ${t.moves.files} files, ${mb(t.moves.bytes)}`);
  for (const v of sizes.visits) {
    lines.push(`a visit with stills at ${v.still} and moves at ${v.move}: ${mb(v.bytes)} (${mb(v.reduced)} with reduced motion)`);
  }
  lines.push(`in all: ${sizes.total.files} ${sizes.format} files, ${mb(sizes.total.bytes)}`);
  if (sizes.total.missing) lines.push(`${sizes.total.missing} files the manifest names are missing`);
  return lines.join('\n');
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
  const format = value('--format') ?? 'avif';
  const toArg = value('--to');
  const allowMissing = flag('--allow-missing');
  const measureOnly = flag('--measure');
  if (args.length > 1 || args[0]?.startsWith('--')) {
    console.error(`Unknown arguments: ${args.join(' ')}`);
    process.exit(1);
  }
  const root = resolve(args[0] ?? join(import.meta.dirname, '..', 'renders', 'blockout'));
  const to = toArg ? resolve(toArg) : join(root, 'frames');
  try {
    if (measureOnly) {
      console.log(report(await measure(to)));
    } else {
      let count = 0;
      const result = await encode(root, { format, to, allowMissing, log: () => ++count % 50 || console.log(`${count} encoded`) });
      console.log(`${result.encoded} frames encoded into ${result.to}`);
      if (result.missing.length) console.log(`${result.missing.length} masters are missing; the manifest names their frames all the same`);
      console.log(report(result.sizes));
    }
  } catch (err) {
    console.error(err.message);
    process.exit(1);
  }
}
