// Scroll behaviour. The page settles on stops by CSS scroll snapping; this script
// tracks the current stop and moves between stops by keyboard. It never holds scrolling back:
// it listens to scroll without cancelling it, and handles only the keys it moves stops with.
//
// When the current stop changes it marks the revision table's row and updates the title block's
// sheet number and revision letter. For the frame player (js/frames.js) it fires a
// `stopchange` event on the document with { index, id } of the stop the page is going to: the
// stop a key or a link to a stop sent it to, while that scroll is under way, or else the current
// stop. So a jump names its destination once, not each stop the page passes on the way.

const stops = [...document.querySelectorAll('main > .stop')];
const links = [...document.querySelectorAll('.rev a')];
const sheetNumber = document.querySelector('[data-sheet]');
const revLetter = document.querySelector('[data-rev]');

// The takeoff shares sheet 6 and revision F with the complete aircraft.
const sheets = stops.length - 1;
const letters = 'ABCDEF';

let current = -1;
// The stop last announced to the frame player.
let announced = -1;
// The stop a key last sent the page to, while the scroll there is still under way. A second key
// press during that scroll moves on from here, not from the stop the page is passing.
let aim = null;
let ticking = false;
// Where a key sent the page back to, while a scroll already under way may still move it.
let hold = null;

function nearest() {
  const y = window.scrollY;
  let best = 0;
  stops.forEach((stop, i) => {
    if (Math.abs(stop.offsetTop - y) < Math.abs(stops[best].offsetTop - y)) best = i;
  });
  return best;
}

function mark(i) {
  if (i === current) return;
  current = i;
  links.forEach((a, j) => {
    if (j === i) a.setAttribute('aria-current', 'step');
    else a.removeAttribute('aria-current');
  });
  const sheet = Math.min(i + 1, sheets);
  if (sheetNumber) sheetNumber.textContent = `${sheet} of ${sheets}`;
  if (revLetter) revLetter.textContent = letters.charAt(sheet - 1);
}

function announce() {
  const i = aim ?? current;
  if (i === announced || i < 0) return;
  announced = i;
  document.dispatchEvent(new CustomEvent('stopchange', { detail: { index: i, id: stops[i].id } }));
}

function read() {
  ticking = false;
  const i = nearest();
  if (aim !== null && Math.abs(window.scrollY - stops[aim].offsetTop) < 2) aim = null;
  mark(i);
  announce();
}

// Reads the page at each frame until it is at the stop its address names, or the time is up: the
// browser may have restored another place, or the visitor may have moved on.
const JUMP_MS = 2000;
function awaitJump(until) {
  const stop = stops.find((s) => `#${s.id}` === window.location.hash);
  if (!stop || Math.abs(window.scrollY - stop.offsetTop) < 2 || performance.now() > until) return;
  requestAnimationFrame(() => {
    read();
    awaitJump(until);
  });
}

function onScroll() {
  if (hold && performance.now() < hold.until && Math.abs(window.scrollY - hold.top) >= 1) {
    window.scrollTo({ top: hold.top, behavior: 'instant' });
  }
  scheduleSettle();
  if (!ticking) {
    ticking = true;
    requestAnimationFrame(read);
  }
}

// Move to stop i. The scroll is smooth or instant as the CSS's scroll-behavior says, which is
// instant with reduced motion. Focus follows when it was left in another stop, so the next Tab
// starts from the stop on screen rather than scrolling back to the old one, and when it was on
// the scene's Pause button, which shows only at some stops.
function go(i) {
  i = Math.max(0, Math.min(stops.length - 1, i));
  const stop = stops[i];
  // Sent back to where it is while a scroll elsewhere is under way, the page stops that scroll
  // and stays. Browsers treat a scroll to where the page already is as nothing to do: WebKit
  // carries on with the scroll under way, and Chromium lets it take one more step, so a scroll
  // that comes in just after this is put back.
  const here = Math.abs(window.scrollY - stop.offsetTop) < 2;
  hold = here && aim !== null && aim !== i ? { top: stop.offsetTop, until: performance.now() + 500 } : null;
  aim = i;
  window.scrollTo({ top: stop.offsetTop, behavior: hold ? 'instant' : undefined });
  const focused = document.activeElement;
  if (focused && focused !== document.body && !stop.contains(focused) && focused.closest('main, .scene')) {
    stop.focus({ preventScroll: true });
  }
  // An instant scroll has already arrived: mark the stop now, before the next key press can
  // come in ahead of the scroll event.
  if (Math.abs(window.scrollY - stop.offsetTop) < 2) {
    aim = null;
    mark(i);
  }
  announce();
}

// A link that takes focus in a stop brings that whole stop on screen. Browsers scroll a focused
// element into view their own way, sometimes smoothly, and some leave the page between stops.
// Once the scroll they start has stopped, this settles the page on the focused link's stop.
let focusStop = null;
let focusUntil = 0;
let settleTimer = 0;

function settle() {
  settleTimer = 0;
  if (!focusStop || performance.now() > focusUntil || !focusStop.contains(document.activeElement)) {
    focusStop = null;
    return;
  }
  if (Math.abs(window.scrollY - focusStop.offsetTop) >= 1) {
    aim = stops.indexOf(focusStop);
    window.scrollTo({ top: focusStop.offsetTop });
    announce();
  }
  focusStop = null;
}

function scheduleSettle() {
  if (!focusStop) return;
  clearTimeout(settleTimer);
  settleTimer = setTimeout(settle, 150);
}

function onFocus(e) {
  const stop = e.target instanceof Element ? e.target.closest('main > .stop') : null;
  if (!stop || stop === e.target) return;
  focusStop = stop;
  focusUntil = performance.now() + 1500;
  scheduleSettle();
}

function onKey(e) {
  if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
  const target = e.target;
  if (target instanceof Element && target.closest('input, textarea, select, [contenteditable]')) return;
  // A button keeps Space and Enter to press it; the other keys still move between stops.
  if (target instanceof Element && target.closest('button') && (e.key === ' ' || e.key === 'Enter')) return;
  const from = aim ?? current;
  switch (e.key) {
    case 'ArrowDown':
    case 'PageDown':
      go(from + 1);
      break;
    case 'ArrowUp':
    case 'PageUp':
      go(from - 1);
      break;
    case ' ':
      go(e.shiftKey ? from - 1 : from + 1);
      break;
    case 'Home':
      go(0);
      break;
    case 'End':
      go(stops.length - 1);
      break;
    default:
      return;
  }
  e.preventDefault();
}

// A link to a stop, such as a row of the revision table, sends the page there by the browser's own
// scroll. It is not cancelled; this only records where the page is going.
function onClick(e) {
  if (e.defaultPrevented || e.button !== 0 || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
  const link = e.target instanceof Element ? e.target.closest('a[href^="#"]') : null;
  const i = link ? stops.findIndex((stop) => `#${stop.id}` === link.getAttribute('href')) : -1;
  if (i < 0 || Math.abs(window.scrollY - stops[i].offsetTop) < 2) return;
  aim = i;
  announce();
}

// The visitor scrolling by wheel or touch takes over from any scroll a key or link started.
function release() {
  focusStop = null;
  hold = null;
  if (aim === null) return;
  aim = null;
  announce();
}

if (stops.length) {
  // Stops take focus from script only, so the keyboard's next Tab starts in the stop on screen.
  stops.forEach((stop) => stop.setAttribute('tabindex', '-1'));
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  window.addEventListener('wheel', release, { passive: true });
  window.addEventListener('touchstart', release, { passive: true });
  document.addEventListener('keydown', onKey);
  document.addEventListener('focusin', onFocus);
  document.addEventListener('click', onClick);
  read();
  // A link to a stop opens the page at the top and the browser then jumps to the stop, often after
  // this script has run. Its scroll event comes with the next frame the browser renders, which a
  // busy machine can put off for seconds, so the page is read again as soon as it has loaded. The
  // jump itself can come a few frames after that, so it is read at each frame until it is there.
  window.addEventListener('load', () => {
    read();
    awaitJump(performance.now() + JUMP_MS);
  });
  requestAnimationFrame(() => document.documentElement.setAttribute('data-smooth', ''));
}
