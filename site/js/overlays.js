// Overlays on the scene: the blue and the grid feather out of the scene box stage by
// stage, the dimension lines and view labels show while the camera rests at A and B, and the
// caption names the view. The look and the fades are CSS (css/site.css); this script only
// sets two attributes on the scene box and the caption's text.
//
//   data-stage  the stop the page is going to, from js/stops.js's `stopchange` event. The blue
//               and the grid follow it.
//   data-rest   the stop the camera rests at. The dimension lines and view labels show for it.
//               Without the frame player, the camera is at rest as soon as the stop changes,
//               and the CSS delays the new stop's lines until the old ones have faded. Once the
//               frame player runs (js/frames.js, data-player on the scene box), it sets
//               data-rest itself when a move ends, and this script leaves it alone.
//
//   data-fade   set at the visitor's first key, wheel, touch or click. Until then every change
//               is instant, so the page opens on its stop's overlays with nothing fading: on
//               arrival, the browser jumps to a link's stop or restores the scroll position at
//               its own moment, which can come after the page has loaded.
//
// With reduced motion every change is instant: the CSS runs no transitions, and this script
// stops any fade still running when reduced motion is turned on, which WebKit would finish.

// One caption per stop. The takeoff has none: the caption is hidden there.
const captions = [
  ['VIEW A', 'PLAN VIEW'],
  ['VIEW B', 'SIDE ELEVATION'],
  ['VIEW C', 'FLIGHT DECK, CONTROLS AND INSTRUMENTS'],
  ['VIEW D', 'FORWARD FUSELAGE AND WING SKIN'],
  ['VIEW E', 'FRONT VIEW, ENGINES INSTALLED'],
  ['VIEW F', 'TOP VIEW'],
  null,
];
const stopCount = captions.length;

const scene = document.querySelector('.scene');
const cap = document.querySelector('.cap');
const camera = document.querySelector('[data-cap-k]');
const view = document.querySelector('[data-cap-t]');

const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');

// Run again at the next frame too: WebKit can start a fade from the style it had before reduced
// motion was turned on, at its next style update.
function still() {
  if (!scene || !reduce.matches) return;
  const stop = () => scene.getAnimations({ subtree: true }).forEach((a) => a.cancel());
  stop();
  requestAnimationFrame(stop);
}

function show(i) {
  if (!scene || !(i >= 0 && i < stopCount)) return;
  scene.dataset.stage = String(i);
  if (!scene.hasAttribute('data-player')) scene.dataset.rest = String(i);
  if (cap) cap.hidden = !captions[i];
  if (captions[i]) {
    if (camera) camera.textContent = captions[i][0];
    if (view) view.textContent = captions[i][1];
  }
  still();
}

reduce.addEventListener('change', still);
// The frame player sets data-rest after this script has handled the same stop change, so its
// change is stopped here too, whoever made it.
if (scene) new MutationObserver(still).observe(scene, { attributes: true, attributeFilter: ['data-rest'] });

document.addEventListener('stopchange', (e) => show(e.detail.index));

// Captured on the window, so the fades are on before js/stops.js acts on the same key.
const inputs = ['keydown', 'wheel', 'touchstart', 'pointerdown'];
function fade() {
  if (scene) scene.dataset.fade = '';
  inputs.forEach((type) => window.removeEventListener(type, fade, true));
}
inputs.forEach((type) => window.addEventListener(type, fade, { capture: true, passive: true }));

// In case js/stops.js marked the current stop before this script ran.
const marked = [...document.querySelectorAll('.rev a')].findIndex((a) => a.hasAttribute('aria-current'));
if (marked >= 0) show(marked);
