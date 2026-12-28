// The frame player. It draws the scene into the scene box from rendered frames, listed
// in a manifest. With no manifest, or one it cannot read, it does nothing and the page works
// without a scene.
//
// It follows the `stopchange` events from js/stops.js, which name the stop the page is at or is
// going to. At rest the scene shows that stop's still. When the stop changes:
//
// - To a neighbouring stop, it plays the camera move between them at the move's own pace. A move
//   with no frames of its own for this direction plays the other direction's frames backwards.
// - If the stop changes again during a move, the scene goes to the newest stop: back where it
//   came from by playing the move backwards (unless the way back is a move of its own, as from the
//   takeoff); one stop further by finishing this move and playing the next; anywhere else by a
//   cross-fade from what is on screen.
// - Anywhere further, as with a jump through the revision table or a fast scroll, it cross-fades
//   from what is on screen to the new stop's still.
// - With reduced motion it shows the new stop's still at once: stills only, nothing in between.
// - When the visitor has asked to save data (Save-Data, or prefers-reduced-data), it cross-fades
//   between the stills and plays no move or loop, so it never loads their frames. When the
//   connection is slow, said by the browser (navigator.connection) or measured on the moves' first
//   frames, it does the same for the moves from then on; the loops still play. Phones play the
//   moves like any other screen (Robert, 2026-12-21: the site is a showpiece).
// - Until the visitor's first key, wheel, touch or click it also shows the still at once. Arriving
//   is not a move: the browser jumps to a link's stop, or restores the scroll position, at its
//   own moment, which can come after the first stop has been named.
//
// It never touches scrolling. The page's text does not wait for it.
//
// Loading. There is no loading screen. The first stop's still is an <img> in the
// HTML, so the browser asks for it with the page and shows it before this script or the manifest
// arrive; the player draws over it and then removes it, and removes it unused if there is no
// manifest. Then the player loads, a few at a time, the other stills, nearest the stop the page
// is going to first; then every fourth frame of the camera moves, nearest moves first; then the
// rest of the frames. The order is worked out again at each image, so it follows the visitor.
// Until the visitor's first key, wheel, touch or click it stops at what the stop on screen needs,
// its loop and the moves to and from it, so a visit that goes no further downloads no more.
// Whatever has not loaded yet, the player draws the nearest frame that has: during a move, the
// nearest loaded frame of that move, counting its two stills as its ends; at rest, the stop's
// still in another tier if its own tier has not arrived.
//
// Loops. At a stop with a loop in the manifest (the engines running at E and F), the
// scene plays the loop's frames over and over while it rests there, once they and the stop's still
// have all loaded.
// A Pause button in the scene box stops it on the still and starts it again; paused stays paused
// for the visit. With reduced motion the button is hidden and no loop frames load. Loop frames
// load last, after the moves' frames.
//
// The canvas sits at the back of the scene box, behind the overlays (js/overlays.js). While the
// player runs it sets data-player on the scene box and owns data-rest, the stop the camera rests
// at: cleared when a move or cross-fade starts, set when the scene settles. The dimension lines
// follow data-rest, so they wait for the camera to stop.

const scene = document.querySelector('.scene[data-frames]');
const stopIds = [...document.querySelectorAll('main > .stop')].map((s) => s.id);
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
const reduceData = window.matchMedia('(prefers-reduced-data: reduce)');
const connection = navigator.connection ?? null;

// Whether reduced motion is set, as last seen. Chromium fires no change event for a media query
// whose matches was read after the setting changed, as the loop does at every frame, so the
// player notices the change wherever it reads it.
let wasReduced = reduce.matches;
function reduced() {
  const now = reduce.matches;
  if (now !== wasReduced) {
    wasReduced = now;
    queueMicrotask(onMotion);
  }
  return now;
}

// Whether the visitor has asked to save data. Then no move or loop plays and none of their frames
// load.
const saving = () => Boolean(connection?.saveData) || reduceData.matches;

// A connection is slow when the browser says it is 2G, or slower than SLOW_MBPS, or when the moves'
// frames arrive at fewer than SLOW_FPS a second: measured from the first move frame asked for,
// once SLOW_FRAMES have arrived or SLOW_MS have passed. Once slow, the moves stay off for the visit.
// The thresholds lean towards playing the moves (Robert, 2026-12-21): at 2 frames a second the
// first move's every fourth frame is there in about 5 s.
const SLOW_MBPS = 1;
const SLOW_FPS = 2;
const SLOW_FRAMES = 12;
const SLOW_MS = 6000;
let measuredSlow = false;
// When the first move frame was asked for, and how many have arrived since.
let measure = null;
function said() {
  if (!connection) return false;
  if (['slow-2g', '2g'].includes(connection.effectiveType)) return true;
  return typeof connection.downlink === 'number' && connection.downlink > 0 && connection.downlink < SLOW_MBPS;
}
const slow = () => measuredSlow || said();
// Whether the camera moves are off: the scene cross-fades between stills instead.
const noMoves = () => saving() || slow();

// Times the moves' frames as they arrive; decides once, for the visit.
function startMeasure() {
  if (measure || measuredSlow) return;
  measure = { at: performance.now(), count: 0, loading: 0, timer: setTimeout(judge, SLOW_MS) };
}
// With no move frame left on its way there is nothing to time, and waiting is not slowness: drops
// an unfinished measure, and the next move frame asked for starts another.
function dropMeasure() {
  if (!measure || measure.done || measure.loading) return;
  clearTimeout(measure.timer);
  measure = null;
}
function judge() {
  if (!measure || measure.done) return;
  const elapsed = performance.now() - measure.at;
  if (measure.count < SLOW_FRAMES && elapsed < SLOW_MS) return;
  measure.done = true;
  clearTimeout(measure.timer);
  if ((measure.count * 1000) / elapsed < SLOW_FPS) {
    measuredSlow = true;
    onLean();
  }
}

const FADE_MS = 450;
// Images loading at once.
const PARALLEL = 6;

// The first stop's still, in the HTML.
let first = scene?.querySelector('.first') ?? null;
// The loop's Pause button, hidden until the player shows it.
const toggle = scene?.querySelector('.loop-toggle') ?? null;

let manifest = null;
let base = null;
let canvas = null;
let context = null;

// The stop the scene is to show: the newest from stops.js.
let target = -1;
// What the scene is doing: { rest: i, t } | { move, p, dir } | { fade: i, t, from }. At rest, t is
// the time into the stop's loop, if it has one.
let state = null;
// Whether the visitor has paused the loops.
let paused = false;
let raf = 0;
let then = 0;
// Whether the visitor has moved yet.
let moved = false;
// The tiers in use, as widths.
let tier = { still: 0, move: 0 };
// Images by URL: a promise while loading, then the image, or false if it failed. What was last
// drawn, so a resize can draw it again.
const images = new Map();
// The URLs of the moves' frames that have been asked for, to time them.
const moveUrls = new Set();
let shown = null;
let loading = 0;

// ---------- Manifest ----------

function valid(m) {
  return (
    m &&
    m.format === 1 &&
    typeof m.aspect === 'number' &&
    Array.isArray(m.tiers?.still) &&
    Array.isArray(m.tiers?.move) &&
    m.stills &&
    typeof m.stills === 'object' &&
    Array.isArray(m.moves) &&
    (m.loops === undefined || Array.isArray(m.loops))
  );
}

const url = (path, w, n) =>
  new URL(path.replace('{w}', String(w)).replace('{n}', String(n).padStart(3, '0')), base).href;

const stillUrl = (i, w = tier.still) => {
  const path = manifest.stills[stopIds[i]];
  return path ? url(path, w) : null;
};

const frameUrl = (move, n) => url(move.src, tier.move, n);

// The loop at stop i, or null.
function loopAt(i) {
  return manifest.loops?.find((l) => l.stop === stopIds[i] && l.frames > 0 && l.ms > 0 && l.src) ?? null;
}

const loopUrl = (loop, n) => url(loop.src, tier.still, n);

// The move from stop a to stop b: its own frames, or b to a's frames played backwards. It can be
// turned back midway only if the way back is the same frames, not a move of its own.
function moveFor(a, b) {
  if (noMoves()) return null;
  const find = (from, to) =>
    manifest.moves.find((m) => m.from === stopIds[from] && m.to === stopIds[to] && m.frames > 0 && m.ms > 0);
  const own = find(a, b);
  if (own) return { ...own, reversed: false, reversible: !find(b, a) };
  const other = find(b, a);
  if (other) return { ...other, reversed: true, reversible: true };
  return null;
}

// ---------- Sizes and tiers ----------

// The smallest tier at least as wide as the frame is shown, in device pixels, or the largest.
function pick(widths, shownWidth) {
  const sorted = [...widths].sort((x, y) => x - y);
  return sorted.find((w) => w >= shownWidth) ?? sorted[sorted.length - 1];
}

function resize() {
  const { width, height } = scene.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.round(width * ratio));
  canvas.height = Math.max(1, Math.round(height * ratio));
  // Frames fill the box edge to edge: the frame is shown as wide as the box, or wider when the
  // box is narrower than the frame.
  const frameWidth = Math.max(canvas.width, canvas.height * manifest.aspect);
  const next = { still: pick(manifest.tiers.still, frameWidth), move: pick(manifest.tiers.move, frameWidth) };
  if (next.still !== tier.still || next.move !== tier.move) {
    tier = next;
    pump();
  }
  if (shown) paint(shown);
}

// ---------- Loading ----------

// Loads an image once. Resolves to it, or to null if it fails; a failed image is recorded as
// false. An image already in the page (the first still) is taken as it is.
function fetchImage(src, image = new Image()) {
  if (images.has(src)) return images.get(src);
  const move = moveUrls.has(src);
  if (move) startMeasure();
  if (move && measure) measure.loading++;
  if (!image.src) image.src = src;
  loading++;
  const ready = image
    .decode()
    .then(() => (image.naturalWidth ? image : null))
    .catch(() => null)
    .then((done) => {
      images.set(src, done ?? false);
      loading--;
      if (move && measure) measure.loading--;
      if (move && done && measure && !measure.done) {
        measure.count++;
        judge();
      }
      if (done) onLoad();
      pump();
      return done;
    });
  images.set(src, ready);
  return ready;
}

const loaded = (src) => {
  const image = src && images.get(src);
  return image instanceof HTMLImageElement ? image : null;
};

// The stop's still to draw: its own tier if loaded, or else the nearest tier loaded, the wider
// first. Null if none has loaded.
function stillImage(i) {
  const own = loaded(stillUrl(i));
  if (own) return own;
  const widths = [...manifest.tiers.still].sort(
    (x, y) => Math.abs(x - tier.still) - Math.abs(y - tier.still) || y - x,
  );
  for (const w of widths) {
    const image = loaded(stillUrl(i, w));
    if (image) return image;
  }
  return null;
}

// A stop with no still to show: none in the manifest, or its tier failed to load and no other
// tier has loaded or is loading.
function missing(i) {
  if (!manifest.stills[stopIds[i]]) return true;
  if (images.get(stillUrl(i)) !== false) return false;
  return !manifest.tiers.still.some((w) => images.get(stillUrl(i, w)));
}

// Whether the stop's still needs asking for at the current tier: not if a tier at least as wide
// is loaded or loading, such as the first still from the HTML.
function wantStill(i) {
  const src = stillUrl(i);
  if (!src || images.has(src)) return false;
  return !manifest.tiers.still.some((w) => w >= tier.still && images.get(stillUrl(i, w)));
}

// The stops in order of distance from the one the page is going to, the next one down first.
function nearest() {
  const at = Math.max(0, target);
  const order = [at];
  for (let d = 1; order.length < stopIds.length; d++) {
    if (at + d < stopIds.length) order.push(at + d);
    if (at - d >= 0) order.push(at - d);
  }
  return order;
}

// The URLs still to load, best first: the stills, nearest first; then, except with reduced
// motion or when saving data, every fourth frame of each move, nearest moves first; then the rest
// of the frames (not on a slow connection); then the loops. Until the visitor has moved, only the
// moves to and from the stop the page is at, and its loop.
function* wanted() {
  const order = nearest();
  for (const i of order) if (wantStill(i)) yield stillUrl(i);
  if (reduced() || saving()) return;
  if (!slow()) yield* moveFrames(order);
  // Then the loops, the nearest stop's first.
  for (const i of moved ? order : order.slice(0, 1)) {
    const loop = loopAt(i);
    if (!loop) continue;
    for (let n = 1; n <= loop.frames; n++) {
      const src = loopUrl(loop, n);
      if (!images.has(src)) yield src;
    }
  }
}

// Every fourth frame of each move, nearest moves first, then the rest of the frames.
function* moveFrames(order) {
  const rank = (move) => {
    const a = order.indexOf(index(move.from));
    const b = order.indexOf(index(move.to));
    return [Math.min(a, b) < 0 ? Infinity : Math.min(a, b), a];
  };
  const moves = manifest.moves
    .filter((m) => index(m.from) >= 0 && index(m.to) >= 0 && m.frames > 0 && m.ms > 0)
    .filter((m) => moved || index(m.from) === order[0] || index(m.to) === order[0])
    .map((m) => ({ m, r: rank(m) }))
    .sort((x, y) => x.r[0] - y.r[0] || x.r[1] - y.r[1])
    .map(({ m }) => m);
  for (const pass of [(n) => n % 4 === 0, (n) => n % 4 !== 0]) {
    for (const move of moves) {
      for (let n = 1; n <= move.frames; n++) {
        if (!pass(n)) continue;
        const src = frameUrl(move, n);
        if (images.has(src)) continue;
        moveUrls.add(src);
        yield src;
      }
    }
  }
}

// Keeps up to PARALLEL images loading, taking the next best each time one finishes.
function pump() {
  if (!manifest) return;
  while (loading < PARALLEL) {
    const next = wanted().next();
    if (next.done) break;
    fetchImage(next.value);
  }
  dropMeasure();
}

// Takes the first still from the HTML as the image for its URL, if the manifest lists that URL.
function adoptFirst() {
  if (!first) return;
  const src = first.currentSrc || first.src;
  const tiers = manifest.tiers.still.map((w) => stillUrl(0, w));
  if (src && tiers.includes(src)) fetchImage(src, first);
}

function removeFirst() {
  first?.remove();
  first = null;
}

// A still or frame has arrived: draw it if the scene is waiting on it, or if it is better than
// what is drawn. The last of a loop's frames starts the loop.
function onLoad() {
  if (!state) {
    if (target >= 0) settle(target);
  } else if (state.rest !== undefined) {
    if (looping(state.rest)) {
      run();
      return;
    }
    const image = stillImage(state.rest);
    if (image && image !== shown?.image) settle(state.rest);
  }
}

// ---------- Loops ----------

// Whether the loop at stop i plays now: there is one, motion is allowed, the visitor has not paused
// it, the stop's still has loaded (the loop stops on it), and all its frames at the tier in use
// have loaded.
function looping(i) {
  const loop = loopAt(i);
  if (!loop || reduced() || saving() || paused || !stillImage(i)) return false;
  for (let n = 1; n <= loop.frames; n++) if (!loaded(loopUrl(loop, n))) return false;
  return true;
}

// The Pause button shows at a stop with a loop, unless motion is reduced or the visitor is saving
// data. It names what pressing it does.
function showToggle() {
  if (!toggle) return;
  const hide = !manifest || reduced() || saving() || target < 0 || !loopAt(target);
  if (hide && toggle.contains(document.activeElement)) {
    // Focus would be lost with the button: it goes to the stop on screen instead.
    document.getElementById(stopIds[target])?.focus({ preventScroll: true });
  }
  toggle.hidden = hide;
  toggle.textContent = paused ? 'Play' : 'Pause';
  toggle.setAttribute('aria-label', paused ? 'Play the engines' : 'Pause the engines');
}

// Reduced motion turned on or off: the scene shows the still at once, or starts the stop's loop.
function onMotion() {
  if (!manifest) return;
  showToggle();
  steer();
  pump();
  if (state?.rest !== undefined && looping(state.rest)) run();
}

// Saving data turned on or off, or the connection found slow: the scene shows what it may, and
// data-stills names why the moves are off ('save-data' or 'slow'), for the checks.
function markLean() {
  if (saving()) scene.dataset.stills = 'save-data';
  else if (slow()) scene.dataset.stills = 'slow';
  else delete scene.dataset.stills;
}
function onLean() {
  if (!manifest) return;
  markLean();
  onMotion();
}

function onToggle() {
  paused = !paused;
  showToggle();
  if (state?.rest === undefined) return;
  // Paused, the loop stops on the still; played, it starts from its first frame.
  state.t = 0;
  const image = stillImage(state.rest);
  if (paused && image) draw({ image });
  if (looping(state.rest)) run();
}

// ---------- Drawing ----------

// Draws an image to fill the canvas, cropped evenly on the sides that overflow.
function cover(image, alpha = 1) {
  const scale = Math.max(canvas.width / image.naturalWidth, canvas.height / image.naturalHeight);
  const w = image.naturalWidth * scale;
  const h = image.naturalHeight * scale;
  context.globalAlpha = alpha;
  context.drawImage(image, (canvas.width - w) / 2, (canvas.height - h) / 2, w, h);
  context.globalAlpha = 1;
}

// What to draw: { image } for one image, or { from, image, t } for a cross-fade from a snapshot.
function paint(what) {
  const { image } = what;
  if (what.from) {
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.drawImage(what.from, 0, 0, canvas.width, canvas.height);
    if (image) cover(image, what.t);
    return true;
  }
  if (!image) return false;
  context.clearRect(0, 0, canvas.width, canvas.height);
  cover(image);
  return true;
}

// Draws and records it. The scene's data-frame names the image drawn, relative to the manifest,
// for the checks. The first still in the HTML is no longer needed once the canvas shows a scene.
function draw(what) {
  if (!what.from && shown && !shown.from && shown.image === what.image) return;
  if (!paint(what)) return;
  shown = what;
  const src = what.image ? what.image.currentSrc || what.image.src : '';
  const name = src.startsWith(base) ? src.slice(base.length) : src;
  scene.dataset.frame = what.from && what.t < 1 ? `fade:${name}` : name;
  removeFirst();
}

// The nearest loaded frame to frame n of a move, counting its stills as frames 0 and frames + 1.
// On a tie, the one behind, in the direction of travel.
function nearestFrame(move, n, dir) {
  const at = (k) => {
    if (k === 0) return stillImage(index(move.from));
    if (k === move.frames + 1) return stillImage(index(move.to));
    return loaded(frameUrl(move, k));
  };
  for (let d = 0; d <= move.frames + 1; d++) {
    for (const k of d ? [n - d * dir, n + d * dir] : [n]) {
      if (k < 0 || k > move.frames + 1) continue;
      const image = at(k);
      if (image) return image;
    }
  }
  return null;
}

// A copy of what is on screen, to cross-fade from.
function snapshot() {
  const copy = document.createElement('canvas');
  copy.width = canvas.width;
  copy.height = canvas.height;
  copy.getContext('2d').drawImage(canvas, 0, 0);
  return copy;
}

// ---------- Moving ----------

function settle(i) {
  state = { rest: i, t: 0 };
  scene.dataset.rest = String(i);
  // With no still for the stop, the box is left empty rather than showing another stop's scene.
  if (missing(i)) {
    context.clearRect(0, 0, canvas.width, canvas.height);
    shown = null;
    delete scene.dataset.frame;
    if (i === 0) removeFirst();
    return;
  }
  // Until the still has loaded, the box is empty too.
  const image = stillImage(i);
  if (image) draw({ image });
  else {
    context.clearRect(0, 0, canvas.width, canvas.height);
    shown = null;
    delete scene.dataset.frame;
  }
  if (looping(i)) run();
}

function startMove(move) {
  delete scene.dataset.rest;
  state = { move, p: move.reversed ? 1 : 0, dir: move.reversed ? -1 : 1 };
  // The move's time counts from now, even if a loop's frame was already asked for.
  then = performance.now();
  run();
}

function startFade(i) {
  state = { fade: i, t: 0, from: shown ? snapshot() : null };
  if (state.from) delete scene.dataset.rest;
  if (!state.from) settle(i);
  else run();
}

// The stop a move is heading to and the one it came from.
const heading = (s) => (s.dir > 0 ? s.move.to : s.move.from);
const index = (id) => stopIds.indexOf(id);

// Decides what the scene does next, toward the target.
function steer() {
  if (target < 0 || !manifest) return;
  if (reduced() || !moved) {
    cancelAnimationFrame(raf);
    raf = 0;
    settle(target);
    return;
  }
  if (!state) return;

  if (state.rest !== undefined) {
    const at = state.rest;
    if (at === target) return;
    const move = Math.abs(at - target) === 1 ? moveFor(at, target) : null;
    if (move) startMove(move);
    else startFade(target);
    return;
  }

  if (state.move) {
    const to = index(heading(state));
    const from = index(state.dir > 0 ? state.move.from : state.move.to);
    if (target === to) return;
    // Back where it came from: the same frames backwards, unless the way back is its own move.
    if (target === from && state.move.reversible) {
      // The time since the last frame went forwards; from now on it goes back. If that time took
      // the move to its end, it turns there without settling at the stop: the visitor has left.
      const at = performance.now();
      const gone = Math.max(0, at - then);
      state.p = Math.min(1, Math.max(0, state.p + (state.dir * gone) / state.move.ms));
      then = at;
      state.dir = -state.dir;
      return;
    }
    // One stop further on: finish this move, then the next (step() steers again at the end).
    if (Math.abs(target - to) === 1 && Math.sign(target - to) === Math.sign(to - from)) return;
    startFade(target);
    return;
  }

  if (state.fade !== undefined && state.fade !== target) startFade(target);
}

function run() {
  if (raf) return;
  then = performance.now();
  raf = requestAnimationFrame(step);
}

// A move is paced by the clock: it ends in its ms however few frames the browser draws, skipping
// the frames it has no time for. After a long gap, as when the tab was hidden, it has ended.
// A loop or a fade goes on by at most 100 ms a frame, so it picks up where it was.
function step(now) {
  // The frame's time can be a little before the moment the clock was last read, in run(), in
  // startMove() or at a turn back.
  const gap = Math.max(0, now - then);
  const elapsed = Math.min(100, gap);
  then = now;
  raf = 0;

  if (state.rest !== undefined) {
    // At rest, only a loop runs; anything else stops on the still.
    if (!looping(state.rest)) {
      const image = stillImage(state.rest);
      if (image) draw({ image });
      return;
    }
    const loop = loopAt(state.rest);
    state.t = (state.t + elapsed) % loop.ms;
    const n = Math.min(loop.frames, Math.floor((state.t / loop.ms) * loop.frames) + 1);
    draw({ image: loaded(loopUrl(loop, n)) });
  } else if (state.move) {
    const { move } = state;
    state.p = Math.min(1, Math.max(0, state.p + (state.dir * gap) / move.ms));
    const done = state.dir > 0 ? state.p >= 1 : state.p <= 0;
    if (done) {
      settle(index(heading(state)));
      steer();
      return;
    }
    const n = Math.min(move.frames, Math.max(1, Math.round(state.p * (move.frames + 1))));
    const image = nearestFrame(move, n, state.dir);
    if (image) draw({ image });
  } else if (state.fade !== undefined) {
    state.t = Math.min(1, state.t + elapsed / FADE_MS);
    if (missing(state.fade)) {
      settle(state.fade);
      return;
    }
    // The fade starts once a still it fades to has loaded.
    const image = stillImage(state.fade);
    if (!image) state.t = 0;
    draw({ from: state.from, image, t: state.t });
    if (state.t >= 1) {
      settle(state.fade);
      return;
    }
  } else {
    return;
  }
  raf = requestAnimationFrame(step);
}

// ---------- Start ----------

function onStop(e) {
  target = e.detail.index;
  showToggle();
  pump();
  steer();
}

async function start() {
  let m;
  try {
    const response = await fetch(scene.dataset.frames);
    if (response.ok) m = await response.json();
  } catch {
    m = null;
  }
  canvas = valid(m) ? document.createElement('canvas') : null;
  canvas?.setAttribute('aria-hidden', 'true');
  context = canvas?.getContext('2d');
  // With no manifest the scene box stays empty: a still that could not move with the page would
  // show the wrong stop as soon as the visitor scrolled.
  if (!context) {
    removeFirst();
    return;
  }
  manifest = m;
  base = new URL(scene.dataset.frames, document.baseURI).href.replace(/[^/]*$/, '');
  if (first) first.after(canvas);
  else scene.prepend(canvas);
  scene.dataset.player = '';

  // If stops.js marked a stop before this script was listening, start from it.
  if (target < 0) {
    const marked = [...document.querySelectorAll('.rev a')].findIndex((a) => a.hasAttribute('aria-current'));
    target = Math.max(0, marked);
  }
  adoptFirst();
  new ResizeObserver(resize).observe(scene);
  resize();
  toggle?.addEventListener('click', onToggle);
  showToggle();
  reduce.addEventListener('change', reduced);
  reduceData.addEventListener('change', onLean);
  connection?.addEventListener?.('change', onLean);
  markLean();
}

// Captured on the window, so the visitor has moved before js/stops.js acts on the same key.
const inputs = ['keydown', 'wheel', 'touchstart', 'pointerdown'];
function onInput() {
  moved = true;
  inputs.forEach((type) => window.removeEventListener(type, onInput, true));
  // The rest of the frames load from now on.
  pump();
}

if (scene && stopIds.length) {
  inputs.forEach((type) => window.addEventListener(type, onInput, { capture: true, passive: true }));
  document.addEventListener('stopchange', onStop);
  start();
}
