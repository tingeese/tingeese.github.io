// The frame player (issue #23). It draws the scene into the scene box from rendered frames, listed
// in a manifest. The manifest's format and the rules below are in design/implementation-plan.md
// (Frame player). With no manifest, or one it cannot read, it does nothing and the page works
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
// - Until the visitor's first key, wheel, touch or click it also shows the still at once. Arriving
//   is not a move: the browser jumps to a link's stop, or restores the scroll position, at its
//   own moment, which can come after the first stop has been named.
//
// It never touches scrolling. The page's text does not wait for it.
//
// The canvas sits at the back of the scene box, behind the overlays (js/overlays.js). While the
// player runs it sets data-player on the scene box and owns data-rest, the stop the camera rests
// at: cleared when a move or cross-fade starts, set when the scene settles. The dimension lines
// and view labels follow data-rest, so they wait for the camera to stop.

const scene = document.querySelector('.scene[data-frames]');
const stopIds = [...document.querySelectorAll('main > .stop')].map((s) => s.id);
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

const FADE_MS = 450;

let manifest = null;
let base = null;
let canvas = null;
let context = null;

// The stop the scene is to show: the newest from stops.js.
let target = -1;
// What the scene is doing: { rest: i } | { move, p, dir } | { fade: i, t, from }.
let state = null;
let raf = 0;
let then = 0;
// Whether the visitor has moved yet.
let moved = false;
// The tiers in use, as widths.
let tier = { still: 0, move: 0 };
// Loaded images by URL, and what was last drawn, so a resize can draw it again.
const images = new Map();
let shown = null;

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
    Array.isArray(m.moves)
  );
}

const url = (path, w, n) =>
  new URL(path.replace('{w}', String(w)).replace('{n}', String(n).padStart(3, '0')), base).href;

const stillUrl = (i) => {
  const path = manifest.stills[stopIds[i]];
  return path ? url(path, tier.still) : null;
};

const frameUrl = (move, n) => url(move.src, tier.move, n);

// The move from stop a to stop b: its own frames, or b to a's frames played backwards. It can be
// turned back midway only if the way back is the same frames, not a move of its own.
function moveFor(a, b) {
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
    load();
  }
  if (shown) paint(shown);
}

// ---------- Loading ----------

// Loads an image once. Resolves to it, or to null if it fails; a failed image is recorded as false.
function fetchImage(src) {
  if (images.has(src)) return images.get(src);
  const image = new Image();
  image.src = src;
  const ready = image
    .decode()
    .then(() => (image.naturalWidth ? image : null))
    .catch(() => null)
    .then((loaded) => {
      images.set(src, loaded ?? false);
      if (loaded) onLoad();
      return loaded;
    });
  images.set(src, ready);
  return ready;
}

const loaded = (src) => {
  const image = src && images.get(src);
  return image instanceof HTMLImageElement ? image : null;
};

// A still the manifest does not list, or that failed to load.
const missing = (src) => !src || images.get(src) === false;

// The stills first, then the camera moves' frames, which reduced motion never shows. The order
// within each is refined in #24.
async function load() {
  const wanted = tier;
  const stills = stopIds.map((_, i) => stillUrl(i)).filter(Boolean);
  await Promise.all(stills.map(fetchImage));
  if (reduce.matches || tier !== wanted) return;
  for (const move of manifest.moves) {
    if (tier !== wanted || reduce.matches) return;
    const all = [];
    for (let n = 1; n <= move.frames; n++) all.push(fetchImage(frameUrl(move, n)));
    await Promise.all(all);
  }
}

// A still or frame the scene is waiting on has arrived.
function onLoad() {
  if (!state) {
    if (target >= 0) settle(target);
  } else if (state.rest !== undefined && shown?.src !== stillUrl(state.rest)) {
    draw({ src: stillUrl(state.rest) });
  }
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

// What to draw: { src } for one image, or { from, src, t } for a cross-fade from a snapshot.
function paint(what) {
  const image = loaded(what.src);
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
// for the checks.
function draw(what) {
  if (!what.from && shown && !shown.from && shown.src === what.src) return;
  if (!paint(what)) return;
  shown = what;
  const name = what.src ? what.src.slice(base.length) : '';
  scene.dataset.frame = what.from && what.t < 1 ? `fade:${name}` : name;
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
  state = { rest: i };
  scene.dataset.rest = String(i);
  const src = stillUrl(i);
  // With no still for the stop, the box is left empty rather than showing another stop's scene.
  if (missing(src)) {
    context.clearRect(0, 0, canvas.width, canvas.height);
    shown = null;
    delete scene.dataset.frame;
    return;
  }
  draw({ src });
}

function startMove(move) {
  delete scene.dataset.rest;
  state = { move, p: move.reversed ? 1 : 0, dir: move.reversed ? -1 : 1 };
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
  if (reduce.matches || !moved) {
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

function step(now) {
  const elapsed = Math.min(100, Math.max(0, now - then));
  then = now;
  raf = 0;

  if (state.move) {
    const { move } = state;
    state.p = Math.min(1, Math.max(0, state.p + (state.dir * elapsed) / move.ms));
    const done = state.dir > 0 ? state.p >= 1 : state.p <= 0;
    if (done) {
      settle(index(heading(state)));
      steer();
      return;
    }
    const n = Math.min(move.frames, Math.max(1, Math.round(state.p * (move.frames + 1))));
    draw({ src: frameUrl(move, n) });
  } else if (state.fade !== undefined) {
    state.t = Math.min(1, state.t + elapsed / FADE_MS);
    const src = stillUrl(state.fade);
    if (missing(src)) {
      settle(state.fade);
      return;
    }
    // The fade starts once the still it fades to has loaded.
    if (!loaded(src)) state.t = 0;
    draw({ from: state.from, src, t: state.t });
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
  steer();
}

async function start() {
  let m;
  try {
    const response = await fetch(scene.dataset.frames);
    if (!response.ok) return;
    m = await response.json();
  } catch {
    return;
  }
  if (!valid(m)) return;

  canvas = document.createElement('canvas');
  context = canvas.getContext('2d');
  if (!context) return;
  manifest = m;
  base = new URL(scene.dataset.frames, document.baseURI).href.replace(/[^/]*$/, '');
  scene.prepend(canvas);
  scene.dataset.player = '';

  // If stops.js marked a stop before this script was listening, start from it.
  if (target < 0) {
    const marked = [...document.querySelectorAll('.rev a')].findIndex((a) => a.hasAttribute('aria-current'));
    target = Math.max(0, marked);
  }
  new ResizeObserver(resize).observe(scene);
  resize();
  reduce.addEventListener('change', () => {
    if (!reduce.matches) load();
    steer();
  });
}

// Captured on the window, so the visitor has moved before js/stops.js acts on the same key.
const inputs = ['keydown', 'wheel', 'touchstart', 'pointerdown'];
function onInput() {
  moved = true;
  inputs.forEach((type) => window.removeEventListener(type, onInput, true));
}

if (scene && stopIds.length) {
  inputs.forEach((type) => window.addEventListener(type, onInput, { capture: true, passive: true }));
  document.addEventListener('stopchange', onStop);
  start();
}
