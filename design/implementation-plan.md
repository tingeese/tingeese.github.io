# Tin Geese site redesign: implementation plan (proposal)

Drafted 6 December 2026 by Claude from `design/design-brief.md` and `design/page-flow-mockup.html`.
Status: **approved** (Robert, 2026-12-06). Issues #7 to #39 are open on GitHub, with milestones M0 to M6.

## Approach

The work splits into two tracks that meet late:

- **The page:** HTML, CSS and a small script that play frames by scroll position. It can be built
  and tested in full against numbered test frames, before any aircraft exists.
- **The aircraft:** reference drawings, then a rough blockout to test the camera path, then the
  detailed model, then the renders. This track needs a GPU machine and holds most of the risk.

The blockout joins the two tracks early. Its frames play in the real page, so the camera moves and
the scroll are tested together before detailed modelling starts (brief, open item 2).

**First release (open item 7): the full site, stills and every camera move.** Decided
(Robert, 2026-12-06, issue #16). The site goes live only when the resting stills, the takeoff and
all the camera-move frames are rendered from the finished model, including the takeoff scroll-back
move. There is no stills-only release first. This waits on about 200 rendered frames, so the
render track sets the release date. Phone views (#39) were to follow the first release, as the brief
deferred them; they now come before it (Robert, 2026-12-21). The recommendation was stills first, with the moves in a second release; the page
code would have been the same either way, since moves are frames added to the manifest.

## Every issue leaves develop clean

Each issue lands as one PR into `develop`. After it merges, `develop` builds, every check passes,
and the page works: no issue relies on a later one to fix what it broke (Robert, 2026-12-06). In
practice:

- **Replacing something lands with its replacement.** The Zola site, its theme and its CI job go
  out in the same PR that brings in the static page and the new CI job.
- **A feature lands with its accessibility and reduced-motion behaviour.** There is no later
  accessibility pass or reduced-motion pass to catch up on. The checks run on every PR from issue #10.
- **The page works with no frames.** Until real frames exist, the scene box is empty and the text,
  navigation and title block all work. Test frames are made by a script into a git-ignored folder,
  for local viewing and for the checks.
- **The model script always renders every stop.** Parts not yet detailed stay as blockout shapes,
  so the aircraft track can be rendered from start to finish after each issue.
- **CLAUDE.md stays true.** An issue that changes how the site is built, run or checked updates it
  in the same PR.

## Recommendations on open items Claude can weigh in on

These are recommendations. Each one is an issue for your decision.

- **Tooling (item 10): plain static files, no site generator.** Decided (Robert, 2026-12-06,
  issue #8). The site is one page. Zola and the
  anemone theme add a template language, a theme submodule and markdown processing that the page
  does not use. Hand-written `index.html`, one CSS file, one script, no runtime dependencies.
  Node is used only for development checks (Playwright and axe). Deploy to the `gh-pages` branch,
  as the current workflow does, so the Pages settings need no change at the release and the live
  site is never without a source.
- **Bucket (item 10): Cloudflare R2 behind a subdomain such as `frames.tingeese.dev`.** Decided
  (Robert, 2026-12-06, issue #8). No egress
  fees, which matters at 15 to 40 MB a visit. Scaleway Object Storage (existing account, 75 GB free
  egress a month) was weighed and set aside for R2's worldwide network (Robert, 2026-12-06). A
  custom domain on R2 needs `tingeese.dev` added to Cloudflare: a partial (CNAME) setup is for
  the Business plan only, so the domain's DNS moved to Cloudflare in full (Robert, 2026-12-14;
  The frame bucket, below). Frames are versioned by folder (`v1/`, `v2/`) so a new render never
  breaks a page still cached in a browser.
- **Frame player:** port the school binder's approach from pulse (stills first, then every fourth
  frame, then the rest; draw the nearest loaded frame), rewritten as plain script, since pulse is
  Angular.
- **Takeoff scroll-back (item 6): the camera goes back along the empty runway.** Decided
  (Robert, 2026-12-06, issue #15). Scrolling up from the takeoff does not play it in reverse, which
  would show the aircraft landing backwards. The camera travels back along the runway, past the
  painted message, with no aircraft in view, until it finds the aircraft at the point where it
  started the roll, and settles on the F still. Scrolling on from F plays the takeoff again. This
  is a separate move with its own frames, rendered with the aircraft hidden for the runway part,
  so the player needs a different move for each direction between F and the takeoff. It adds to
  the frame count and the size estimate.
- **Fonts:** self-hosted, with no request to Google Fonts. The mockup loads Barlow from Google.
  Decided (Robert, 2026-12-06, issue #18): Josefin Sans SemiBold for the wordmark, Barlow
  Condensed 500 and 600 for the frame lettering, Barlow 400, 400 italic and 600 for the body text.
  Josefin Sans is the full, unmodified variable font from google/fonts (`JosefinSans[wght].ttf`,
  renamed `JosefinSans-wght.ttf`, 116 KB), because its licence bars modified versions from the name
  "Josefin Sans" and a subset could count as modified (Robert, 2026-12-06). Barlow and Barlow
  Condensed have no reserved name and are Google Fonts' latin-subset WOFF2 files, about 79 KB in
  all. Each family's folder in `site/fonts/` holds its `OFL.txt`. The layout (#21) adds the
  `@font-face` rules; the wordmark's rule names weight 600 from the variable font. The page preloads
  Barlow 400 alone, so the text hardly shifts when its font arrives (Robert asked for the fix,
  2026-12-28). Measured at 1.6 Mbps and 150 ms with the test frames (Claude, 2026-12-28): the layout
  shift on a phone went from 0.0069 to 0.0006, and the first paint from about 0.69 s to 0.77 s.
  Preloading Barlow's italic and Barlow Condensed as well took the shift to 0.0001 but the first
  paint to 0.88 s, so they are not.

## Frame format (item 5)

Decided (Robert, 2026-12-06, issue #12). The 5-AT-B chosen in issue #11 spans about 1.55 times its
length (77 ft 10 in by 50 ft 3 in, as commonly published; not yet checked against the drawings), so
the plan views at A and F suit the 3:2 safe box. The blockout (#26, #27) confirms each
camera's framing against it.

- **Worst case first.** In the mockup's layout the desktop scene box runs from about 1.2:1 (a 13"
  laptop) to 1.65:1 (a 2560 px monitor). Frames fill the box edge to edge, so the page always
  crops some of the frame. Frames are rendered for the worst case: content that must be seen stays
  in a 3:2 safe box, and the frame is the smallest rectangle that holds every crop the page shows.
- **Supported box shapes: 1.2:1 to 1.8:1.** Outside that range the page caps the scene box and
  blueprint blue fills the rest, so the safe box is never cropped. This covers ultrawide monitors
  and windows narrower than 1.2:1 above the phone layout. The cap belongs to the layout and the
  frame player (#21, #23).
- **Frame aspect ratio: 1.44:1** (1.2 × 1.8 ÷ 1.5). A 1.2:1 box shows the full height and the
  central 83% of the width; a 1.8:1 box shows the full width and the central 80% of the height.
- **Safe box: the central 83.3% of the width and 80% of the height, exactly 3:2.** It is the same
  box for every camera, centred. Overlays (dimension lines, view labels) are drawn in frame
  coordinates and cropped the same way as the frame, so they stay aligned with it.
- **What stays inside the safe box, per camera.** Scenery, and the aircraft's own edges at the
  close-ups, may run into the cropped margin.

  | Camera | Inside the safe box |
  |---|---|
  | A. Drawing | The whole aircraft, with room for the dimension lines and view label |
  | B. Structure | The whole aircraft, with room for the dimension lines and view label |
  | C. Systems | The instrument panel |
  | D. Skin | The mark on the nose (the goose and the name), whole (#34) |
  | E. Engines | All three engines and propeller discs |
  | F. Complete | The whole aircraft, clear of the band of blue at the box's edge |
  | Takeoff | The painted message, GET IN TOUCH! above the address, whole, with a margin |

  During a camera move the subject passes through the safe box at its start and end; in between
  it may cross the margin.
- **Resolution tiers.** Heights are rounded to even numbers.

  | Tier | Resting stills | Camera-move frames |
  |---|---|---|
  | Large | 2560 × 1778 | |
  | Medium | 1920 × 1334 | 1440 × 1000 |
  | Small | 1280 × 888 | 960 × 666 |

  The player picks the smallest tier at least as wide as the frame's displayed width in device
  pixels, using the largest tier when none is wide enough. Move frames are smaller because they
  are seen in motion. The page plays every rendered frame, about 300, and their size is not a
  constraint (Robert, 2026-12-06, issue #27); #35 measures it. A retina 13" laptop shows a still about 2300 device pixels wide, so it gets the large
  tier.
- **Phones reuse the stills.** ~~Phones get their own stills, rendered from the same cameras at an
  aspect ratio chosen in #39, since a portrait box would crop the 1.44:1 frames to about half their
  width.~~ Decided in #39: the phone layout keeps the scene box landscape, at 1.2:1 or wider
  (shorter on short phones), so it shows the 1.44:1 frames' safe box whole and needs no renders of
  its own. ~~Phones get the stills and the engine loops, with cross-fades only and no move frames
  (Robert, 2026-12-21: the sheet on a phone, see the brief's Phone view).~~ Phones play the camera
  moves like any other screen, at the same tiers, since the site is a showpiece; they fall back to
  stills only when the visitor asks to save data or the connection is slow (Robert, 2026-12-21; the
  rules are under Frame player and manifest, Saving data and slow connections).

## Frame player and manifest (#23)

Written by Claude for issue #23 (2026-12-06), from the brief's Scroll behaviour and the frame format
above; the format and the rules below are confirmed (Robert, 2026-12-06). The page code is
`site/js/frames.js`.

- **Manifest.** One JSON file, `manifest.json`, at the top of a frame folder (a bucket version
  such as `v1/`). The scene box names its URL in `data-frames`: since #36 a version folder in the
  bucket, such as `https://frames.tingeese.dev/v1/manifest.json`, which the local server serves
  from its own `frames/` (The frame bucket). Paths in it are relative to the
  manifest, so a folder is complete in itself.

  ```json
  {
    "format": 1,
    "aspect": 1.44,
    "tiers": { "still": [1280, 1920, 2560], "move": [960, 1440] },
    "stills": { "drawing": "stills/{w}/drawing.webp", "structure": "…" },
    "moves": [
      { "from": "drawing", "to": "structure", "frames": 24, "ms": 1600,
        "src": "moves/{w}/drawing-structure/{n}.webp" },
      { "from": "complete", "to": "contact", "frames": 40, "ms": 2600, "src": "moves/{w}/takeoff/{n}.webp" },
      { "from": "contact", "to": "complete", "frames": 30, "ms": 2000, "src": "moves/{w}/return/{n}.webp" }
    ],
    "loops": [
      { "stop": "engines", "frames": 24, "ms": 1000, "src": "loops/{w}/engines/{n}.webp" }
    ]
  }
  ```

  `format` is 1; the player ignores a manifest of any other format. Stills are keyed by the
  stop's id in the page. `{w}` is a tier's width; `{n}` is the frame number, from 1 to `frames`,
  padded to three digits. A move's frames are the ones between its two stills, not the stills
  themselves, and play in `ms` milliseconds; the camera's easing is in the render, and playback
  is even in time. A move is paced by the clock: a browser that draws few frames a second skips
  the frames it has no time for, and the move ends at the first frame after its `ms`. Until #138
  the player moved on by at most 100 ms a frame, so a move on a slow browser played as a slow
  slideshow and CI's WebKit timed out on it; Claude changed the player to keep to this rule
  (Claude, 2026-12-13).
- **Loops** (#61). `loops` is optional. A loop belongs to one stop and plays while the scene rests
  there, over and over: its frames 1 to `frames`, evenly in `ms`, then 1 again. The engine-running
  loops at E and F are the only ones. Loop frames are seen at rest, so they use the still tiers,
  and `{w}` is a still tier's width (Robert, 2026-12-07). A loop starts once
  all its frames at the tier in use have loaded; until then, and while paused, the stop's still
  shows.
  - **Pause control.** At a stop with a loop, the scene box shows a Pause button, in its lower
    right corner. It stops the loop on the still and becomes Play, which starts it again (WCAG
    2.2.2). Paused stays paused for the rest of the visit, at E and at F (Robert, 2026-12-07). It
    comes next after the revision table in the tab order (Robert, 2026-12-07). The button is hidden at
    other stops, with no manifest, and with reduced motion. The arrow keys, Page Up, Page Down,
    Home and End still move between stops while it has focus, and focus moves to the stop with
    them; Space and Enter press it.
  - **Leaving a loop.** A move or cross-fade away starts from what is on screen: a move from the
    stop's still, a cross-fade from the loop frame showing.
  - **Reduced motion** shows the still, loads no loop frames and hides the button.
  - **Starting.** A loop starts once all its frames and the stop's still have loaded, since it
    stops on that still. Found by CI on #68's PR, where the loop's frames could arrive before a
    still that was held back (Claude, 2026-12-07).
- **Moves and directions.** Moves join neighbouring stops. A move listed in one direction only
  plays backwards for the other. A move listed in both directions has separate frames each way:
  this is how the takeoff and the return along the empty runway are given (decided in #15).
- **Tiers.** The player picks the smallest tier at least as wide as the frame is shown, in device
  pixels, or the largest, as Frame format says. The frame fills the scene box and is cropped evenly.
- **What the scene does when the stop changes** (from the brief's Scroll behaviour):
  - To a neighbouring stop, it plays the move between them at the move's pace.
  - During a move: back to the stop it came from, it plays the same frames backwards, unless the
    way back is a move of its own (from the takeoff), when it cross-fades; one stop further on, it
    finishes the move and plays the next; anywhere else, it cross-fades from what is on screen.
  - Two or more stops away (a jump through the revision table, Home or End, or a fast scroll), it
    cross-fades from what is on screen to the new stop's still, in 450 ms.
  - With reduced motion it shows the new stop's still at once, and never loads a move's frames.
  - Until the visitor's first key, wheel, touch or click, it shows the still at once too, so
    arriving by a link or a reload plays no move (as the overlays do, #25).
- **Saving data and slow connections** (Robert, 2026-12-21: respect what the visitor has asked
  for and a connection measured slow, but lean towards showing the moves). On every screen, phones
  included:
  - *Saving data.* With Save-Data (`navigator.connection.saveData`) or
    `prefers-reduced-data: reduce`, the scene cross-fades between stills, as on a jump, and loads
    no move or loop frames; the Pause button is hidden. A visit then downloads the seven stills.
  - *Slow, as the browser says.* With `navigator.connection` (Chromium browsers; Safari has none)
    giving an `effectiveType` of `slow-2g` or `2g`, or a `downlink` under 1 Mbps, the scene
    cross-fades between stills and loads no move frames. The loops still load, last, and play.
  - *Slow, as measured.* Otherwise the player times the moves' frames from the first one it asks
    for. Once 12 have arrived, or 6 s have passed, it judges once for the visit: under 2 frames a
    second is slow, and the moves stop as above, the frames already loaded unused. At 2 a second
    the nearest move's every fourth frame is there in about 5 s; at the 960 px tier that is about
    0.5 Mbps, at 1440 px about 0.8 Mbps.
  - The scene's `data-stills` says which (`save-data` or `slow`), for the checks and for looking
    at a phone. Reduced motion is unchanged: stills only, shown at once.
  - *What a phone downloads.* On end, a phone's scene box is about 390 × 324 CSS px, so the frame
    is shown about 470 CSS px wide. At 3x that picks the 1920 px stills and the 1440 px moves: in
    `v1/`, about 0.8 MB of stills, 15.5 MB of moves and 8 MB of loops, 24 MB in all, the same as a
    medium desktop. At 2x it picks 1280 and 960: about 13 MB. All of it loads after the text and
    the first still, and only once the visitor has moved: until then the page loads the stills, and
    the moves and loop at the stop on screen (Loading order, below).
- **Which stop.** `site/js/stops.js` names the stop the page is going to: where a key or a link
  sent it, while that scroll is under way, so a jump is one change and not one for each stop the
  page passes. A wheel or touch scroll names each stop as the page reaches it.
  - **On arriving by a link** the page opens at the top and the browser then jumps to the stop,
    usually after `stops.js` has first read where the page is. The scroll event for that jump
    comes with the browser's next rendered frame, which a busy machine can put off for seconds, and
    until then the scene and the title block showed the first stop. So `stops.js` also reads where
    the page is when the page has loaded. Found by CI on #34's PR, where WebKit on Linux held the
    event back for more than 5 s; `tests/scroll.spec.mjs` checks it by withholding scroll events
    (Claude, 2026-12-11). Chromium can also make the jump itself up to four frames after the page
    has loaded, so until the page is at the link's stop `stops.js` goes on reading it at each
    frame, for 2 s at most (Claude, 2026-12-28).
- **No manifest.** If the manifest is missing or cannot be read, the scene box stays empty and the
  page works as it did before #23.
- **Loading.** #23 loads the stills, then the moves' frames, and draws a frame only once it has
  loaded. #24 sets the loading order, puts the first still in the HTML and draws the nearest
  loaded frame, as below.

## Loading order (#24)

Written by Claude for issue #24 (2026-12-06), from the brief's "no loading screen" and the
pulse approach under Site tooling. The page code is `site/js/frames.js`.

- **The first still is in the HTML.** The scene box holds an `<img class="first">` of the first
  stop's still, with a `srcset` of its tiers and a `sizes` that follows the scene box's CSS, so
  the browser asks for it with the page and shows it before the player or the manifest arrive.
  Its URLs are the manifest's still for the first stop: they change with `data-frames` (#36).
  The player draws that same image, without asking for it again, and removes the `<img>` once it
  has drawn on the canvas. With no manifest it removes the `<img>` unused, so the box stays empty
  as before. It is hidden while the page is at any other stop, such as on arriving by a link.
- **Then the other stills, nearest first:** the stop the page is going to, then the next one
  down, the one up, two down, and so on. A still is not asked for again if a wider tier of it is
  loaded or loading.
- **Then every fourth frame of the moves, then the rest,** each pass taking the moves nearest
  the stop first, those leaving the stop before those arriving at it. Then the loops' frames, the
  nearest stop's first (#61). Reduced motion stops after the stills.
- **The rest waits for the visitor** (Robert, 2026-12-28). Until the first key, wheel, touch or
  click, the player loads the stills, then only the moves to and from the stop on screen and that
  stop's loop: at A, the move to B. A visit that goes no further downloads no more. The first
  input starts the rest, in the order above, so someone who scrolls on fast straight away can see
  a later move with fewer of its frames. The measure of a slow connection is dropped when no move
  frame is on its way, so the wait does not count as slowness.
- **A few at a time.** Six images load at once. Each time one finishes, the next is chosen from
  where the page is going now, so the order follows the visitor.
- **The nearest loaded frame is drawn.** During a move, a frame not yet loaded is replaced by
  the nearest loaded frame of the same move, counting its two stills as its ends; on a tie, the
  one behind. At rest, the stop's still in another tier is drawn until its own tier arrives, the
  nearest tier first. Until any tier of a stop's still has loaded, the box is empty at that stop
  rather than showing another stop's scene.
- **Test frames.** `npm run frames:test` (`scripts/test-frames.mjs`) writes a manifest and
  numbered SVG frames, labelled with the stop, move or loop, the frame number and the tier, with the 3:2
  safe box outlined, into the git-ignored `frames/`. The local server serves that folder at
  `/frames/`, and the checks make it first.

## Blockout model and camera path (#26)

Written by Claude for issue #26 (2026-12-06); the camera approach is Robert's choice of the
options below (Robert, 2026-12-06). The script is `blender/aircraft.py`. It is the one model
script: later issues replace its blockout parts and keep its cameras.

- **Blender 5.3.** The scripts target Blender 5.3 (Robert, 2026-12-09); they were written for
  4.5, and the tests below were made in 4.5.2. What the port changed: Freestyle edge marks are the
  mesh's boolean edge attribute `freestyle_edge` (`aircraft.mark_freestyle()`); an action's
  F-curves are in its slot's channel bag (`aircraft.fcurves()`); the compositor is an effect in
  the scene's `compositor_effects`, a node group ending in a Group Output (`aircraft.compositor()`),
  and its Alpha Over node's inputs are linked by name, since they are now Background, Foreground
  and Factor (by index the render went in as the foreground and the lines as the factor, and A
  to D rendered white);
  the File Output node of `--check-split` takes `directory`, `file_name` and an item per input;
  the Nishita sky is `SINGLE_SCATTERING`, its dust density `aerosol_density`; and materials and
  worlds always use nodes, so `use_nodes` is gone.

- **Orthographic to perspective.** Tested in Blender 4.5.2 on the M1 Max:
  - The camera type can be keyframed, but only as a step from one frame to the next.
  - Rendered at 2560 px, a side view with the wing pointing at the camera was compared in true
    orthographic and in perspective from far away, with the lens matched so the aircraft is the
    same size. At 1.4 km (1680 mm lens) 338 pixels differ, by up to 2 px. At 5 km, 62 pixels,
    1 px. At 10 km (12 000 mm) none differ. At 20 km floating-point error makes 61 differ.
  - **Chosen: orthographic at rest, long lens in motion.** A, B and the move between them use an
    orthographic camera, so the dimension lines line up exactly. On the first frame after B the
    camera becomes a perspective camera 10 km away with its lens matched, and pushes in towards C
    as the lens shortens.
  - Set aside: a long lens for A and B as well (A and B 2 px off at 1.4 km, and the A to B move
    swings round a camera kilometres away); Blender 4.5's custom (OSL) camera, which can blend the
    two types but renders only on the CPU on this Mac (on Metal it renders wrongly; Cycles runs
    OSL on the GPU only with NVIDIA OptiX) and not in EEVEE; and cross-fading frames to hide the
    change, which shows two aircraft overlapping and is kept for jumps.
- **Pacing the push in.** From B to C the subject shrinks from the whole aircraft to the
  instrument panel, so the move is paced by the subject's width over the camera distance, which
  is the field of view: it rises evenly, with easing, from about zero at B to C's lens. The width
  shrinks evenly on a log scale, and the distance follows from the two.
- **The push in ducks under the wing root.** The path above is kept, and only the camera's
  height changes: it drops by up to 0.9 m, deepest as it passes under the wing's trailing edge and
  through the cabin wall, so it enters through the side of the mid-fuselage instead of through the
  wing, and rises again to C's eye (Robert, 2026-12-06, issue #27). A path that kept facing the
  port side until inside the cabin and turned there was tried and set aside as awkward.
- **Model.** Simple shapes at the published sizes (length 15.32 m, span 23.72 m), each a named
  object that later issues replace: fuselage (open at the windscreen, hollow at the flight deck),
  wing, tailplane, fin (the airframe's shapes and structure are now #29's), three engines with propellers, landing gear, and a flight-deck blockout of
  the panel, seats and control wheels. The nose points +Y, the span is along X, metres throughout.
  The aircraft sits nose-up on its tailwheel at a blockout guess of 10°. The skin (fuselage,
  wing, tail and the lettering and nose-art areas) renders only its outside faces: seen from
  inside it is clear and lets the light in. Until D it is drawn in lines, clear from either side
  (#28). Parts that meet are built without faces inside them (the wing is one piece, tip to tip),
  because two faces in the same place render as noise from inside.
- **Timeline.** One camera on one timeline, with a marker at each stop. Each move is a function of
  its eased progress, baked to a keyframe on every frame, so paths can arc round the aircraft
  instead of cutting through it. Blockout lengths at 24 frames a second: A–B 32, B–C 40, C–D 36,
  D–E 40, E–F 40, takeoff 72, return 48. The page plays every frame, at 24 a second
  (Robert, 2026-12-06, issue #27).
- **Cameras.** A: orthographic, looking down the aircraft's own vertical (PITCH aft of
  gravity, #111), nose up, span 62.5% of the frame width, as the dimension lines in
  `site/index.html` assume. B: orthographic from the port side, nose left,
  length two-thirds of the frame width. C: inside the flight deck on the centreline, facing the
  panel. D: off the port side, facing the forward fuselage. E: in front, facing aft at the three
  engines. F: above and a little behind the tail, looking down the runway. Takeoff: the camera
  keeps F's direction and never pans. It follows the aircraft at 95% of its speed, a share that
  falls to nothing at the end, so it loses ground slowly and comes to rest looking down on the
  painted address, while the aircraft leaves the top of the frame about three-quarters of the way
  through (Robert, 2026-12-06, issue #27). Return: the aircraft is back at the start of the roll, out of view
  behind the camera, which travels back along the runway past it and settles on the F view, so the
  aircraft comes into view from the bottom of the frame. From #118 the camera also has depth of
  field at C, D and E, focused on the panel, the mark and the engines, coming up late in the push
  in and going on the way to F; none at A, B, F, the takeoff or the return (Depth of field
  (#118)).
- **The aircraft moves only in the takeoff.** It accelerates evenly over 240 m, lifts off after
  60 m while in view, so its shadow separates from it, and climbs gently, to about 10 m as it
  leaves the frame (Robert, 2026-12-06, issue #27). The engines are hidden until the move from D to E,
  where they appear above their mounts and slide down; the propellers spin up after. As they
  speed up the blades fade into translucent discs with curved streaks, and from then on only the
  discs show. All three discs turn slowly at the same rate, so the streaks suggest the spin
  without the blades strobing (Robert, 2026-12-06, in the review of #61). The blockout renders without motion blur, which would smear the stills at the cut
  after B; the blurred propellers at E are #32's. Until then the engines are drawn in lines
  in their places (#28).
- **Engine-running loops** (#61). After the return the timeline holds one block of 24 frames
  for each loop, E's then F's, so the route's frames are unchanged. In each the camera holds the
  stop's view and turns by up to 0.04°, the aircraft shakes on its wheels by up to 15 mm, and
  the propeller discs turn on. The shakes are sums of sines with whole cycles over the loop, and
  the discs turn by whole streaks, so the loop repeats without a jump. The sizes are blockout
  guesses, accepted for the blockout (Robert, 2026-12-07). The loop frames render at the still width. #32 replaces them with
  the real engines and blurred propellers.
- **Surroundings.** Placeholder boxes, only to judge the moves; #33 makes the real ones. No
  surroundings at A and B. The workshop appears late in the push in from B to C, once the flight
  deck fills the view; it changes to the hangar halfway from D to E, and the hangar to the runway
  halfway from E to F. The runway has a slab where the painted address goes, 150 m down the
  runway, far enough for the lift-off to be seen before the camera comes to rest over it. The
  changes of surroundings are hard cuts in the blockout; the final render fades them (#33).
- **Renderer: Cycles on the GPU, not EEVEE.** EEVEE fits its sun shadows round the camera, so with
  the camera 10 km out after B the shadows lighten and the cut shows: rendering B's camera both
  ways, 27 884 pixels differed, brighter where B has shadows. In Cycles (64 samples, denoised) 507
  of 1 136 640 pixels differ by more than 2/255, at most 15/255: noise. Cycles takes 6 to 11 s a
  blockout still on the M1 Max.
- **Output.** `npm run blockout` runs Blender (from `$BLENDER`, or `/Applications/Blender.app`)
  headless. It writes each stop's still at 1280 × 888 to the git-ignored
  `renders/blockout/stills/`, a `timeline.json` with each stop's frame and each move's frame range,
  and with `--save` the `.blend` for scrubbing in Blender. For each stop the script checks that
  the subject in Frame format's table lies inside the 3:2 safe box and writes its extent in frame
  coordinates (1440 × 1000) to `timeline.json`, for #27 to place the dimension lines. Since
  #111 it also writes the sheet's numbers (the dimension lines' extreme points and B's ground)
  to `timeline.json` and the tracked `blender/sheet.json`, which `scripts/sheet.test.mjs` checks
  the page against.
  With `--frames` it also rendered every move's frames and the stills as WebP into
  `renders/blockout/frames/` with a manifest, for the page (#27); since #35 it renders masters,
  which `npm run frames:encode` encodes into that folder (The render pipeline).

## Blockout review (#27)

The blockout frames were played in the page locally (`npm run serve -- --frames
renders/blockout/frames --bare`, which leaves the overlays off) and reviewed by Robert on
2026-12-06. Every move plays all its frames in its time, the return from the takeoff plays its own
frames, and every stop's subject is inside the safe box. The dimension lines are set to the blockout aircraft's extent at A and B; at A the
length runs from the nose to the fin, which the 10° attitude tips aft in plan view (until
#111, which turned camera A to the aircraft's own vertical).

- **Changed in review** (Robert, 2026-12-06): the push in from B ducks under the wing root and
  enters through the mid-fuselage; the takeoff accelerates faster, lifts off in view and the camera
  follows without panning. Both are in Blockout model and camera path above.
- **Accepted as they are** (Robert, 2026-12-06): the camera passes structure in the flight deck
  on the way from C to D; the hard cuts between surroundings, which #33 fades; the frame counts.
- **Engine-running loops** at E and F, with a pause control: #61 (Robert, 2026-12-06).
- **Parts seen close up,** which set how detailed the model must be:
  - C and the push in to it: the instrument panel face, both control wheels and columns, the
    seat backs, the windscreen frame and glazing from inside, the cabin and flight-deck side
    walls from inside, and the underside of the wing root seen from the cabin.
  - The push in from B, and D: the port side of the mid and forward fuselage (skin, cabin and
    flight-deck windows, the lettering and nose-art areas), the port main gear leg and wheel, and
    the wing root and its underside.
  - D to E, and E: the three engines, their cowlings, propellers and hubs, the nacelles, struts
    and mounts, the main gear from the front, the wing's leading edge and the nose.
  - Only at a distance: the tail surfaces, the tailwheel, the rear fuselage and the wingtips.

## Drawn and real (#28)

Written by Claude for issue #28 (2026-12-07); the choices marked are Robert's (Robert,
2026-12-07). The code is in `blender/aircraft.py`.

- **Build groups.** Each part belongs to one group, built at one stop: structure at B (the frames
  and truss, #13, built by #29), systems at C (the panel, floor, seats and control wheels), skin at
  D (the wing, the lettering and nose-art areas, and the landing gear, which is built with the skin:
  Robert's choice), engines at E (engines, nacelles, propellers). The fuselage's skin behind the
  flight deck, its door and windows, the wing-root fairing and the tail are the skin group's parts
  but are built at C, out of view at the end of the push in (Robert, 2026-12-11, issue #100; #108).
  A group's parts are in a collection of its name; the parts it draws are also in `<group> lines`.
- **Lines.** Blender's Freestyle draws the lines, after Cycles renders the frame, in the page's
  line colour `#dfe9fb`: visible edges solid, 1.4 px at the 1000-pixel frame height, as the
  dimension lines; hidden edges dashed, 1 px, at 70%. Widths and dashes scale with the render's
  height. Freestyle draws the same with the orthographic camera and the perspective camera 10 km
  out: B and the frame after it differ in 0.09% of their pixels, along the lines. Unbuilt faces
  render clear and cast no shadow, but still hide the lines behind them, so the drawing reads as a
  solid. The flight deck's glass is the one clear surface that hides none: it is in no line
  computation (#109), so the nose propeller's lines are seen through the windscreen at C. The
  lettering and nose-art areas are paint, not drawn.
- **Hidden edges belong to the general drawings** at A and B (Robert's choice). They fade out over
  the first half of the push in, so from C on no dashed line crosses a built part or the scene.
- **The flight deck is left out of the general drawings** (Robert's choice). Its lines fade in
  over the first quarter of the push in from B, and show through the drawn skin round it and
  through its own finished skin as that fades in (Freestyle's visibility up to four surfaces
  deep: the drawn skin and a part in front, and the finished skin's two faces; Claude's call,
  #105). So it is seen as lines through the cabin wall, and then through the greying nose,
  before they fade out as it is built on the way to C.
- **The change from lines to material** (Robert's choice: a cross-fade). On the move into the stop
  where a group is built, its material fades in from clear over the group's share of the move
  (`FADES`: the second half for the structure and the skin, 0.25 to 0.90 of the push in for the
  flight deck; longer at Robert's request, 2026-12-11, issue #100, and the numbers Claude's call),
  and its lines fade out, their alpha falling as the share's power 2.2 so that the fade is even to
  the eye (Claude's call). Each group's materials are its own copies, with a value node `built`
  animated from 0 to 1. The engines are built as they slide down, over the move's first 30%, into
  their drawn outlines, which stay in place from A (the same meshes, with clear faces) and fade as
  the engines land.
- **Blueprint blue in the frames at A and B** (Robert's choice). What the camera sees of the world
  is the page's blue, `#1c3f7d`, until the workshop appears late in the push in (a hard cut with
  the surroundings, which #33 fades); it lights nothing. The page's blue layer at A and B is the
  band at the box's edge that F has, so it no longer covers the frames; from C it spreads in from
  the edge as the frames' blue gives way to the workshop.
- **Render time.** Freestyle is turned off on frames after the engines land, where nothing is
  drawn. Blockout stills take 4 to 9 s each on the M1 Max, and move frames about 2.5 s at 960 px.

## Airframe (#29)

Written by Claude for issue #29 (2026-12-07); approved (Robert, 2026-12-07). The code
is in `blender/aircraft.py`.

- **The aim is realism at our cameras, not engineering accuracy** (Robert, 2026-12-07). The model
  is fitted by eye to photographs, chiefly The Henry Ford's factory photos of 1929 to 1931 (the
  fuselage on the assembly line, the cabin interior before trim, the wing's interior structure),
  published cutaway drawings of the 5-AT that Robert supplied, and the published span and length. The photos are used for reference only and are not kept in
  the repository. The render shapes how visitors see the business, so quality comes before code
  size, object count and render time (Robert, 2026-12-07).
- **Method** (Robert, 2026-12-07). The primary structure is built from lists of member lines: one
  helper sweeps a cross-section (a box section for most members, a formed channel for the light
  frames) along each line, so each part is one mesh with real depth. Details are modelled where
  the camera comes close: the gusset plates where frames meet longerons, and the cabin door's
  frame. The flight deck's controls and instruments
  are #30's, the engines and their mounts #32's.
- **The outer shapes are corrected to the photos here** (Claude's call): the fuselage's flat sides,
  flat floor and arched roof, its taper in plan and elevation to the tail, the windscreen and nose;
  the thick wing, a rectangular centre section on the cabin roof with outer panels that taper in
  chord and depth; the tail as the cutaways and the Wylam plan draw it (Robert, 2026-12-07): a
  square tailplane with full-span elevators, a fin with a swept leading edge and a flat top, and a
  large rudder with a straight trailing edge and a flat top, a horn balance reaching forward over
  the fin, and running down below the tailplane behind the end of the fuselage. The rear
  fuselage's top rises into the tailplane as its decking (#68). The structure
  has to fit inside the skin, and the drawings at A and B are mostly these outlines. #31 corrugates
  the skin over the same shapes.
- **What the structure is.** Heavy box sections, spaced widely, as the cutaways show them
  (Robert, 2026-12-07; a first pass of light channel frames every half metre and a tube lattice
  wing was set aside as too dense and too fine):
  - Fuselage: heavy box frames 0.95 m apart, one to each window bay, following the section, with
    two light formed-channel frames in each bay between them, as in the cabin photo, stopping at
    the window band in the cabin and flight deck. Heavy longerons along the floor's corners,
    lighter ones at the window sills and heads and along the top of the sides. One diagonal in
    each bay of the side walls, leaning alternately, so each wall reads as a truss. Floor beams,
    and gussets at the joints round the flight deck and cabin.
  - Cabin door: the round door, starboard in the bay behind the wing (it is on the right in every
    reference), with straight sides and a round top and bottom, framed in box section in the side
    wall. Whatever crosses the opening ends at the frame. The door is shown installed, as in the
    cutaways: two stiffeners across it between the straight sides, 40% of their length apart
    (Robert, 2026-12-07).
  - Wing: four girder spars across the span, box chords with posts and one diagonal in each
    0.9 m bay; a truss rib at every bay; formed nose ribs; leading- and trailing-edge members, and
    bows round the tips joining them. Ahead of each aileron (#106) the ribs end at the rear spar
    and there is no trailing-edge member; each aileron is framed by a flat strip set in from its
    outline, with ribs across at the wing's rib stations, and hangs on three hinge lugs (Claude's
    call, 2026-12-12). The centre section's spars pass through the cabin roof, where
    the camera sees them from inside on the way to C.
  - Luggage compartments: one in each wing, in the bay just outboard of the nacelle (Robert,
    2026-12-07), between the second and third spars. The spars and ribs round the bay are its
    walls, lined with sheet, and its door in the underside, framed and braced corner to corner, is
    shown closed, as the cabin door is.
  - Tail: the tailplane and fin with two spars each and ribs, in box section. The elevators and
    rudder are framed by a flat strip set in from their outlines, with ribs across, so the
    rudder's hinge edge stays straight and its frame steps round the horn (Robert, 2026-12-07).
  - Material: bare aluminium alloy, a little darker and less glossy than the skin.
- **The structure is left out of the drawing at A** (Claude's call), as the flight deck is: the
  whole lattice as dashed hidden lines through the skin would bury the general drawing. It is
  drawn in no lines at all; its material fades in over the second half of the move from A to B,
  as every group's does, and it is rendered material at B (#13).
- **Effects elsewhere.** The cameras frame the aircraft's extent, so A's and B's framing follows
  the new shapes and the dimension lines in `site/index.html` still fit. The flight-deck blockout
  is moved down onto the new floor, and the lettering and nose-art areas onto the fuselage's side,
  below the cabin windows (their placing stays #31's and #34's); the gear is unchanged. The
  safe-box report passes at every stop.
- **Members stay inside the skin.** Each kind of member is set in from the skin by its own
  depth: the frames 12 mm in, more where the section narrows fast (the nose), the longerons
  through the frames, the bracing inside the longerons; the wing's members along the section's normal, and on its mid-depth where it is
  thin. A part's skin over the wing's flat underside is left open, so no two faces coincide. There
  is no automated check; while building, every structure vertex was tested against the nearest
  skin and none lies outside it.
- **Review.** Robert reviewed stills of every stop and frames of the push in from B: a good first
  pass (Robert, 2026-12-07). From the cutaways he then had the frames made heavier and sparser, and
  the round door and the wings' luggage compartments added, as above. Runs of members that bend
  through their joints (frames round the section, longerons, spar chords, the wing's edges) were
  straight members overlapping there a little; #68 sweeps each run as one bent section. The structure's material needs much more work to read
  as real metal, with fasteners, brackets and fittings; that is follow-up work, not part of #29
  (Robert, 2026-12-07): the metal's finish is #65, the rivets, fittings and brackets #66. The
  structure is riveted duralumin, so its detail is rivet rows, gusset and fitting plates, bolted
  brackets and the finish of the metal; welds belong only to steel-tube parts such as the engine
  mounts and the gear.

## The structure's metal (#65)

Written by Claude for issue #65 (2026-12-07). Robert reviewed stills of every stop and the
frames of the push in from B to C, and approved the finish, wear, edges and lighting as they are
(Robert, 2026-12-07). The code is in
`blender/aircraft.py` (`structure_material()`, `bevelled()`, `STRUCTURE_LIGHTS`).

- **The finish** (Claude's call). Bare duralumin, as rolled and formed: a metal a little darker
  than the skin, satin rather than polished. Every member has its own number (`member`, from its
  place, so it is the same on every run), which sets its tone, a slight warm cast on some, and
  how rough it is. Along each part the tone and roughness drift slowly, and a fine grain runs
  along the member (a UV map, `grain`, in metres along it), which also makes its highlights
  anisotropic, as rolled sheet's are. Gussets and sheet run their grain along their longest edge.
- **Wear and handling** (Claude's call). The oxide shows as dull, lighter, rougher patches, and
  gathers in the joints where members meet (ambient occlusion over 8 cm), which also darken.
  Where hands touch the cabin's walls (from waist to head height) and feet and tools touch along
  the floor, the metal is smudged, darker and duller, with burnished scratches along the grain;
  elsewhere smudges are sparse. No welds or heat colour: the structure is riveted.
- **Edges** (Claude's call). Every member and plate has its edges rounded by a bevel modifier, at
  most 4 mm and no more than a third of its thinnest wall (0.8 mm on the light channel frames),
  with its faces kept flat. The rounded edges catch the light from most directions, so at B,
  where a member is a pixel or two wide, it shows as a lit edge on a grey face.
- **Lighting** (Claude's call). A metal shows what it reflects, and the world's even grey gave the
  structure nothing to show. Three soft area lights (high above B's side, overhead, and behind from
  starboard) light only the structure, through Cycles' light linking, so A is unchanged to the pixel
  and nothing else is lit differently. The key is high, so faces turned to B's orthographic camera
  stay mid-grey and the structure reads as metal against the white lines rather than as more lines.
  The lights fade out as the wing's skin is built over its structure, on the move from C to D: the
  wing's structure is still bare there, seen from the side windows on the way out. The cabin's skin
  is whole from C (#108), and they stay on the wing's schedule (Claude's call). #33 owns the scene's
  lighting and may replace them.
- **What changed elsewhere.** At D only the structure seen through the open windscreen differs,
  by its finish. E and A are unchanged. At 1280 px on the M1 Max, B's still takes 15.5 s (12.7 s
  before) and C's 16.5 s (9.9 s), for the bevels, the joints' ambient occlusion and the lights.
- **Left for other issues.** Rivets, gussets' fasteners, fittings and brackets are #66. The
  faceted corners where a heavy frame bends round the section (each run is straight members
  overlapping at the joints), which show at C on the windscreen frame, and the tail, which floats
  about 10 cm above the fuselage with nothing joining them, are #29's geometry, not the finish:
  both are #68 (Robert, 2026-12-07).

## The tail's mounting and the frames' bends (#68)

Written by Claude for issue #68 (2026-12-07). The code is in `blender/aircraft.py`
(`decking()`, `tail_mounting()`, `chains()`, `rounded_run()`, `sweep()`). Robert reviewed stills
of B and C, before and after, with close-ups of the tail, and approved them (Robert, 2026-12-07).

- **How the 5-AT-B's tail is built** (Robert asked for the real aircraft's arrangement, not a
  design, 2026-12-07). From the 1929 Ford *Book of Instruction* (public domain; the transcription
  at pdfcoffee.com) and NASM's CC0 photograph 2020-02454 of its 5-AT-B:
  - The tailplane, built on two spars with diagonal trussing, "slides into the fuselage decking"
    and is hinged to its front by two hinges.
  - It is adjustable in flight: its rear end is joined through a link to a screw jack (a worm and
    a double-threaded screw) bolted to the fuselage's tail post, driven by a crank above the
    pilots' entrance through a chain, sprocket and a shaft along the fuselage's side.
  - Its front beam is braced by a diagonal tube each side to the lower side of the fuselage,
    bolted to a bulkhead fitting there and with a ball socket at the tailplane, and a drag wire
    runs from the fuselage to that ball joint. The photograph shows one streamlined strut each side.
  - The fin is bolted to the tail post and to a vertical fitting on the decking, rigged square to
    the tailplane, with wires from its top into the tailplane. The rudder hangs on the fin post.
  - The book gives no dimensions for any of this; positions are fitted by eye as in #29.
- **What changed** (Claude's call, following the above). The tailplane stays where it was and the
  fuselage was wrong: from 5.6 m aft its top rises smoothly into the tailplane's underside, which
  it meets at a tenth of the root chord and follows to the tail post, its arch flattening. The
  structure follows the skin, so the top longerons and frames come up under the tailplane. Added:
  the tail post, from the fuselage's floor up through the decking to the fin's top, in the gap
  between the fin and the rudder, with every longeron run on to it from the last frame; the
  tailplane's hinge lugs and pins on the top longerons under its front spar; the screw jack on the
  tail post and the link from a horn under the rear spar; the fin's front fitting from the frame
  beneath it; and outside, a streamlined strut each side from the fuselage's lower side at a frame
  to the front spar 1 m out, its drag wire forward to the next frame, and a wire each side from
  near the fin's top into the tailplane over the strut. The tailplane's two halves' spars meet at
  the centreline as one spar.
- **Left out:** the jack's drive shaft along the fuselage and its crank (the crank is in the flight
  deck, #30), bolts and fittings' detail (#66), the external control cables along the fuselage
  and the tailwheel's shock cords. The struts and wires are structure: built at B, in no drawing,
  and seen outside the skin from D on.
- **Formed bends.** A run of members that meets end to end (two lines at a point, turning by less
  than 120°) is now swept as one shell, mitred at every joint and with its corners rounded as a
  formed section bends: the heavy and light frames round the section and the door's frame, the
  longerons, the wing's and tail's spar chords, the rib caps, the wing's edges and tip bows, and the
  elevators' and rudder's frames. The radius depends on the run: 0.15 m for the heavy frames,
  0.10 m for the light frames and the door, 1 m for the longerons and spar chords, smaller where
  the run's lines are short.
- **Checked.** Every structure vertex inside the skin except the struts and wires, tested against
  the nearest skin of each surface; every stop's subject inside the safe box.

## The structure's fittings (#66)

Written by Claude for issue #66 (2026-12-07); the choices are Claude's calls unless marked.
Robert reviewed stills of B, the push in and C, before and after, with close-ups of the fittings,
and approved them (Robert, 2026-12-07). The code is in `blender/aircraft.py` (`Fasteners`, `Rows`, `gusset()`,
`fastener_objects()`, `brackets()`, and the joints in `fuselage_structure()` and
`wing_structure()`).

- **Rivets and bolts are geometry,** not shading: at C a rivet head is several pixels across. They
  are gathered as places while the structure is built and made as geometry-node instances of one
  head each (a round rivet head; a hex bolt head on its washer; a nut with the thread's end), about
  31 000 rivets and 230 bolts. Each is turned at random about its axis and varies a little in tone.
  Cycles renders them quickly, but Freestyle, which builds its view of every surface on each frame
  that draws lines (A to E), is slowed by them where much of the structure is in view: at 1280 px on
  the M1 Max, B's still takes about 10 minutes (40 s before), push-in frames 40 to 80 s, and C is
  unchanged. Render time is not a constraint on a showpiece site, so the rivets stay as they are
  (Robert, 2026-12-07); a lower-poly head was tried and was no faster. Development renders will
  draw the lines on a layer of their own without the fasteners, and the final render goes back to
  drawing them in one pass: #71 (Robert, 2026-12-07), in "Lines for development and final renders
  (#71)". Rivet heads are 8.8 mm across on
  the members and 7.2 mm on plates and clips, the heads of 3/16 and 5/32 in rivets; a first pass at
  5.8 and 4.6 mm was too small (Robert, 2026-12-07).
- **Rows along the built-up members.** Two rows along the inner face of the heavy frames, the
  longerons and the door's frame, about 45 mm apart along them; a row along each face of the wing's
  spar chords. The bracing, floor beams and door stiffeners are riveted only at their ends. The
  light frames are single formed channels, and the skin's rivets come with their skins (#31; the
  body's at C and the wing's at D, #108), so they have none of their own; nor do the outer faces of
  the frames and longerons, which the skin covers.
- **Plates over the joints.** Where a longeron passes through a heavy frame, a plate on each face
  of the frame, riveted along the frame, which fills the bend at a corner as a gusset, and a clip
  from it along the longeron; where it passes through a light frame, a clip. These replace #29's
  small square gussets. On the wing, a plate on each face of every spar joint, over the chords,
  posts and diagonals, which also takes the rib crossing there.
- **The wing's joints.** At the ends of the centre section, a fitting each side of the joint on
  every spar chord and on the leading- and trailing-edge members, with a gap between them, bolted
  across with 1/2 in bolts. The centre section is held to the fuselage at each spar, either side
  of the roof's middle, by a Z-shaped fitting from the top of the nearest heavy frame to the spar's
  lower chord, bolted down through both.
- **Brackets.** The cabin door's two hinges on its forward side and its latch on its aft side;
  the luggage doors' two hinges on their forward edges and a latch with a catch on their aft
  edges. The control cables' pulleys (under the flight deck where the cables turn aft, at the
  floor's corners behind the cabin where they turn out, under the front spar over the cabin for
  the ailerons) and fairleads of fibre (one each side on every cabin floor beam, and on every rib
  out to the ailerons). **The cables are not run:** they are the controls', built at C with #30;
  at B the airframe stands as it left the jig.
- **Left out:** the tail has no rows or plates, as it is only seen from a distance. No welds or heat
  colour: the structure is riveted. Bolts and nuts are cadmium-plated steel, the rest the
  structure's duralumin.
- **Checked.** Every stop's subject is inside the safe box, with the same extents as before. Stills
  of B, the push in and C, and close-ups of the door, the wing's joints, the ceiling, the pulleys
  and a luggage door, were looked at.

## Lines for development and final renders (#71)

Written by Claude for issue #71 (2026-12-07). The choice of two ways is Robert's (Robert,
2026-12-07). The code is in `blender/aircraft.py` (`line_layers()` and `go_to()`), chosen by its
`--lines` option.

- **Why.** Freestyle builds its view of every surface in view on each frame that draws lines, from A
  until the engines land at E, and the fasteners of #66 slow that down tenfold wherever much of the
  structure is in view. C, and every frame from E on, are not affected.
- **`composite`, the default, for development renders.** The scene's view layer renders everything
  with Freestyle off. A second view layer, `lines`, has Freestyle on with the line sets, its strokes
  saved as a pass of their own, one Cycles sample and no denoising, since only the strokes are kept.
  It holds everything but the fasteners (the `fasteners` collection inside `structure`, and the
  flight deck's and the engines'), the corrugated skin and its rivets (#31), the engines' detail
  (#32) and the flight deck's glass (#109). So the members, plates, stand-ins and unbuilt faces
  still hide the lines behind them, and the glass hides none. The compositor lays the strokes over
  the render with their alpha, so the line styles' animated fades work as in one pass, and stills,
  move frames and loops come from the same render call. `go_to()` turns the lines layer off, and
  mutes the compositor's node that lays them over, once nothing is drawn.
- **`single`, for the final render** (#35, #38): the scene's layer is drawn on in the same render,
  as before #71, until the flight deck's glazing is first there, at route 44 early in the push in.
  From then until the engines land it renders the two layers as `composite` does, with the
  fasteners in the lines layer, so only the corrugated skin and its rivets, the engines' detail and
  the flight deck's glass are left out of the lines (`sc['layered_from']`; #31, #108, #109).
- **The known difference.** With `composite` the rivets and bolts hide no lines in front of them,
  and the strokes' edges may blend a shade differently. Accepted for review renders only, and why
  the final render switches back (Robert, 2026-12-07).

## The flight deck (#30)

Written by Claude for issue #30 (2026-12-07), from a design conversation with Robert, and
approved (Robert, 2026-12-07); the choices are Robert's where marked and Claude's calls otherwise. The code is in `blender/aircraft.py` and
the modules it imports from `blender/flight_deck/`, and the instrument faces are drawn by
`scripts/instrument-faces.mjs`.

- **The aim.** C is the one close-up of the interior, and the camera never comes back inside after
  it. The flight deck has to read as a real, used aircraft at a wide camera. **Realism is the goal,
  and historic accuracy is secondary** (Robert, 2026-12-07): where a restored Trimotor's cockpit
  looks better than the 1929 fit, we follow the restoration. This is a showpiece, so the work is
  done right, not quickly (Robert, 2026-12-07).
- **Text in the renders** (Robert, 2026-12-07). The brief's rule that only "Tin Geese", the nose
  art and the address appear in the renders is relaxed: text goes wherever the real object carries
  it, such as dial scales and legends, placards and the registration plate. The rules on markings
  stand: no Ford logo or name, no real airline's markings, no surviving aircraft's registration.
- **The reference.** A photograph Robert supplied of EAA's restored 4-AT-E NC8407, taken from the
  centreline just behind the seats with a very wide lens. It is used for reference only and is not
  kept in the repository. What it shows, and what we keep:
  - A black instrument panel with a raised centre section and rounded shoulders, in a grey-painted
    hood that meets the windscreen sill. Flight instruments on the left, the engine instruments in
    three columns headed ENGINE 1, 2 and 3 on the right, and a lower row of small engine gauges
    behind the wheels. Most of the panel sits between and above the two wheels.
  - **The instruments**, from the photo with the modern sets replaced (Claude's call):
    - Left group, top row: two small fuel-quantity gauges (left and right tanks), the airspeed
      under its placard of limiting speeds, the attitude indicator, the altimeter. Second row:
      the turn and bank, the rate of climb, a suction gauge, the clock, under a placard on fuel
      quantity. Where the photo has radios and a GPS: an ammeter, an outside-air thermometer and
      a carburettor-air thermometer.
    - Right group: three columns headed ENGINE 1, 2 and 3, each a tachometer over an oil-pressure
      gauge over an oil-temperature gauge, with a placard on inlet temperature below.
    - Lower row behind the wheels: three fuel-pressure gauges, labelled for the engines.
    - Below the panel's centre, the three primers' black knobs.
    - Placards: the speeds over the airspeed, fuel quantity, inlet temperature, the engine
      headers, the switch box's labels, RICH and LEAN on the mixture, OPEN and CLOSED on the
      throttles.
  - Two control columns rising from the floor, each with a black three-spoke wheel and a polished
    domed hub. **The hubs are plain:** the restoration's Ford badges go (brief, Markings).
  - A control pedestal on the centreline, up to the foot of the panel: three ball-topped throttles,
    a switch box with three ignition switches labelled for the left, centre and right engines, a
    red mixture lever with its RICH and LEAN placard, and below them the brake lever.
  - Rudder pedals as perforated plates on a frame of tubes, and the tube framework under the panel.
  - **A red pull ring** hangs from the roof's centre spine just behind the windscreen's header,
    its cable running aft along the spine to the hatch's latch: pulled aft, it pops the emergency
    hatch, as the placards say. Claude first read it as the stabilizer's crank, and Robert's OK
    to an overhead crank rested on that reading; corrected in Robert's review of the stills
    (Robert, 2026-12-07). **The stabilizer crank** goes where the 1929 book puts it, on the
    bulkhead over the entrance behind the seats, with its indicator above it, out of C's view.
  - The compass on the windscreen's centre post.
  - Low seats with fabric cushions, at the bottom of the frame.
  - **Kept, though the 1929 aircraft lacked them:** the attitude indicator, for its colour (Robert,
    2026-12-07). **Left out:** the headsets (Robert, 2026-12-07), the GPS and the radios, whose
    places on the panel take period instruments instead (Claude's call).
  - **The registration plate** at the top of the panel reads **NC2021**, the tail number Robert
    chose (Robert, 2026-12-07, in #30). #31 uses the same registration outside.
  - **The pen** tucked on the left between a frame and the skin is replicated: a pen on the sill
    ledge, tucked behind the left corner post of the windscreen where the post comes down to the
    sill (Robert, 2026-12-07). It is seen only at C. Removed (Robert, 2026-12-11, issue #100):
    once #76 had moved the sills and posts it lay nowhere that made sense.
  - **The cockpit's glazing and frames, as the photo has them** (read by Claude in Robert's review
    of the stills and confirmed by him, 2026-12-07):
    - A heavy riveted header beam across the top of the windscreen, the cockpit's full width, and
      a centre spine running aft from it along the roof's centreline.
    - Behind the header, a curved arch across the roof, carrying the hatch's placards. Between the
      header and the arch, two triangular panes, one each side of the spine, wide at the spine and
      pointed at their outer ends where the arch comes down to the header.
    - Aft of the arch, two side members running aft, nearly parallel (they look diagonal in the
      photo only through its wide lens: cast back through camera C they run from x ±0.43 at the
      arch to ±0.39; Claude, 2026-12-07, from the final review); between them the hatch's two
      panes with rounded corners, and outside them an outer pane each side curving down to the
      side windows.
    - The windscreen: two wide flat panes meeting at the centre post, which carries the compass,
      out to corner posts near the edges of C's frame.
    - The side windows, outboard of the corner posts, running aft out of C's frame on both sides,
      shown open, with grey sashes (Robert, 2026-12-07), over a flat sill ledge along the wall.
    - The grey skin under the windscreen sweeps down and aft round the panel on both sides, as
      riveted cheeks that meet the side walls; the black panel sits within it.
    - The cockpit's interior, its structure included, is painted grey as in the photo (Robert,
      2026-12-07); the structure aft of the bulkhead stays bare metal.
- **What the 1929 Ford book adds** (*Book of Instruction*, as in #68), where the photo is silent:
  the columns stand in bearings on the floor, joined by a cross tube carrying the elevator horns,
  and swing fore and aft; the wheel's marked spoke stands at the top with the ailerons neutral; the
  aileron cables run inside the columns, and the rudder and elevator cables run through fairleads
  outside the fuselage; the pedals are linked by cross tubes on the engine bulkhead; the brake
  lever is pulled back for both brakes, or back and to one side for one; the centre engine's fuel
  valve is on the left wall beside the pilot's seat, and the light switches on the left seat's side.
- **Camera C moves** to the reference's position (Robert, 2026-12-07): on the centreline, just
  behind and above the seat backs, about where a seated pilot's head is, roughly 1 m behind the
  wheels, with a lens of about 14 mm (about 100° across). It sees the ceiling and the windscreen,
  the panel, both wheels, the pedestal, the pedals and the tops of the seats. The exact position
  and lens are set against the photo once the seats and panel exist. The subject in the safe box
  stays the instrument panel. The push in from B ends on the new C, and the move from C to D starts
  there; both are checked for passing through the seats, the columns or the crank.
- **What is built at C** (the systems group; everything here is drawn in lines until C, fading in
  over the push in, as the flight deck already is):
  - The instrument panel, its hood and the plate, the instruments, the primers' knobs and the panel
    lights.
  - The instruments: bezels with their screws, glass, needles and knobs modelled; the faces are
    images (below). The attitude indicator has a sky-and-ground ball behind its face.
  - The columns, the cross tube, and the wheels.
  - The rudder pedals and their tubes.
  - The pedestal with its throttles, mixture lever, switch box and placards, and the brake lever.
  - The seats, the floor and its step.
  - The hatch's red pull ring and its cable; the compass; the stabilizer crank and its indicator
    on the bulkhead over the entrance.
  - The centre engine's fuel valve on the left wall, and the light switches on the left seat.
  - The control cables, from the columns and pedals under the floor, round #66's pulleys, through
    its fairleads along the cabin floor and out to the tail, and the ailerons' up to the front spar
    and along the wing. **The cables are in no drawing** (Claude's call): drawn, they would sweep
    long lines past the camera through the cabin on the push in. Like the structure, they only
    fade in as material, on the systems' share of the push in.
  - The wing engines' gauges on their nacelle struts, read through the windscreen, are the
    engines' (#32).
- **The flight deck is finished at C** (Robert, 2026-12-07). In C's view the cockpit is complete:
  its skin, the windscreen, the side windows, the roof's glazing and the hatch with its placards,
  and their frames, so nothing built hangs on a line drawing. This replaces the brief's "skin and
  glass still lines" at C, for the flight deck only.
  - **What it covers:** the fuselage's skin from the bulkhead behind the seats, with its door, to
    the nose, and the glazing and frames in it. The cabin's skin, its door and windows, the
    wing-root fairing and the tail are built out of view at the end of the push in and are whole at
    C (#108); the wing, the nacelles and the gear are built over the move from C to D.
  - **How it appears:** it fades in over most of the push in (0.25 to 0.90 of it; longer at Robert's
    request, 2026-12-11, issue #100, and the numbers Claude's call), as the flight deck's parts do,
    with their lines showing through it until they fade, and its lines fade out (Robert,
    2026-12-07). The first plan was to show it at once on a frame where the camera cannot see it,
    but the camera sees the nose on every frame of the push in, through the drawn skin from outside
    and then the bulkhead from inside, so it would pop in. Until it fades in, the flight deck's skin
    is drawn in lines as part of the fuselage, as now. The drawn fuselage is split where the
    finished part begins without drawing a line at the split. It draws the windscreen's centre
    post as a narrow strip down the panes' crease (#101).
  - **Placeholder materials** (Robert, 2026-12-07): plain painted metal for the skin, inside and
    out, and clear glass. #31 replaces them with the corrugated skin and real glazing, with the
    rest of the skin. Glass is thin and lets the light in, so the flight deck is lit through it.
  - **From inside,** the flight deck's skin renders both faces, so its walls and roof are seen at C;
    the cabin's skin is whole from C (#108), so the cabin is closed behind the camera there; the
    wing's skin stays clear until D.
  - **The move from C to D** leaves the flight deck through its port side window, not through the
    wall, so no frame shows the wall from inside at close range.
- **Instrument faces** (Robert's choice of approach, 2026-12-07). The faces carry no makers'
  names, only their scales and legends (Robert, 2026-12-07). A Node script,
  `scripts/instrument-faces.mjs`, draws each face as SVG, with its scales, numbers, legends,
  colours and the attitude indicator's sky and ground, and renders it with Chromium (through
  Playwright, already a development dependency): the faces and placards at 4096 px, their masks
  and needles at 2048 px (below, What the build settled). For each face it also writes masks,
  so the printed paint, the luminous marks and the aged areas each catch the light differently.
  The faces are written to the git-ignored `renders/faces/`; `npm run faces` makes them, and
  `npm run blockout` makes them first if they are missing or older than the script. The type is
  Barlow Condensed to start with; another open-licence face may be added if a gauge needs one
  (Robert, 2026-12-07). Fonts used only in renders live in `blender/fonts/`, one folder per family
  with its licence. Faces as images also keep their print out of the lines, since Freestyle draws
  only geometry. Set aside: faces and text as Blender geometry, which makes fine scales and worn
  print awkward; faces made by hand in an image editor, which cannot be re-run.
- **Materials.** Black-painted metal for the panel, worn at the edges where hands reach; the
  grey paint of the photo on the hood, pedestal and the flight deck's parts; black rubber or
  leather on the wheels' rims; polished metal hubs; red paint on the pull ring, the crank and the mixture lever;
  fabric on the seats; steel cables. Every part varies a little, as the structure does (#65).
- **Light.** The flight deck is lit through its glazing, by the scene's light. If stills show it
  too dark, the structure's lights (#65) are extended to it, as they were (below). #33 owns the
  scene's lighting and may replace them.
- **How it is built** (Robert's suggestion, 2026-12-07). Each component is a module of its own in
  `blender/flight_deck/`, which `aircraft.py` imports, so separate agents can build them in
  parallel and test-render each on its own before they are combined in the scene. One shared
  module holds the flight deck's layout (the panel's plane, the floor, the seats' and columns'
  places), written first, so the parts fit together.
- **What the build settled** (Claude, 2026-12-07, for Robert's review of the stills):
  - **Camera C** stands at (0, 1.74, 2.50), looking at (0, 2.984, 2.378), 5.6° below level, with
    a 14 mm lens (104° across): laid over the photograph at C, the wheels, the panel, the pedals,
    the switch box, the crank and the hatch's placards fall where the photograph has them, so it
    was left there (`layout.py`). The panel's box in the safe-box report is [445, 450, 995, 618].
  - **The nose reshape** (Task 11, rebuilt from Robert's review of the stills): every frame and
    pane is placed by casting rays from camera C through the photograph. Laid on the walls, the
    photograph's corner posts stand at y 2.465, beside the wheels, so the windscreen is two flat
    panes in a deep V, from the centre post (foot y 3.42, z 2.50; head y 3.38, z 2.93, nearly
    upright) back to the corner posts (sill z 2.485, head z 2.72), under a header beam 0.075 m
    deep. Outboard of the panes the nose deck runs back along the walls at the panes' foot, over
    the panel's ends, seen edge-on from C. The side windows run from the corner posts back to
    y 1.90, sill z 2.31 on a flat ledge running forward to the panel's side, head z 2.71, open,
    with narrow grey sashes in the plane of the wall in their forward top corners, where the
    photograph's stand. The roof's middle is at the cabin's height, 3.05, and its glazing, from
    the header back to the wing's leading edge, is riveted grey sheet with rounded windows cut in
    it: two rounded triangles between the header and the arch, and the hatch's two panes and the
    outer panes aft of it, between flat riveted strips for the arch, the spine and the hatch's
    sides. The nose's top is lowered to 2.40 at y 4.00 and 2.47 at y 3.55 (from 2.56 and 2.80).
    The nose art moves down under the side windows, to z 1.66 to 2.20. The move from C to D
    leaves through the port side window aft of its sash.
  - **The cockpit's paint** (Robert, 2026-12-07): forward of the bulkhead the structure's members,
    plates, rivets and bolts take the photograph's light blue-grey satin paint, worn at the edges,
    chosen by position in the structure's material; aft of it the structure stays bare metal.
  - **The cockpit's walls** (Claude, 2026-12-07, from the photograph): forward of the bulkhead the
    side walls' structure is kept plain, as the photograph's is, rather than carrying #29's cabin
    pattern forward. The two bays forward of the bulkhead have no diagonal braces; frames 3.70,
    2.75 and 1.80 are a shallower section (`DECK_FRAME`, 0.045 m by 0.030 m); frame 2.75 stops at
    the sill ledge, so its top is cut back out of the cheeks' way; and the sill longerons sit
    under the sill ledges, their top in the middle of the ledges' thickness, so their leaning upper
    corner is under the ledges' top (Claude's call, #101: at the top's level the corner stood up
    to 5 mm proud of it); and the frames that end at the side windows stop under the ledges and at
    the head rails (Robert, 2026-12-11, issue #100). This changes the cockpit's structure at B a
    little; nothing aft of the bulkhead changes.
  - **The faces' sizes** (Claude, 2026-12-07): the faces and placards are drawn at 4096 px, and
    their masks and needles at 2048 px, since Blender holds every image as 8-bit RGBA: with all
    of them at 4096 the images took Blender about 10 GB, and with the masks and needles at 2048
    about 3.3 GB, with no difference visible at C.
  - **The blockout nose engine** (Claude, 2026-12-07): once the nose deck was lowered, the
    blockout nose engine's top (2.81) stood above it at D, E and F. Until #32 replaces it, it is
    lowered and trimmed, its centre at z 1.95 and its radius 0.55 m (`NOSE_ENGINE_Z`,
    `NOSE_ENGINE_R`), so its top is level with the windscreen's sill, behind it, in the side and
    front views; its propeller's disc keeps its radius, and its drawn outline at A and B moves
    with it.
  - **The bulkheads.** The bulkhead behind the seats is a sheet on the light frame at y 1.483, a
    third of the way from frame 1.80 to frame 0.85, with a doorway 0.56 m wide up to z 2.72, 1.22 m
    above the floor's top and two holes for the ailerons' cables. The forward bulkhead, which the rudder
    pedals' cross tubes bear on, is at y 3.15 (`FIREWALL_Y`), up to the panel's foot.
  - **The deck pulleys** under the flight deck's floor beams are 0.032 m in radius, not #66's
    0.045, and hang 0.038 m below the beams, so their rims clear both the beams and the reshaped
    bottom skin; the cables' route reads each pulley's own radius.
  - **The flight deck's screws** are painted with what they are driven into, black on the panel
    and switch box and grey on the hood and pedestal, as in the photograph, and bare elsewhere.
  - **The light.** The scene's light through the glazing alone left C dim, so the structure's key
    and sky lights (#65) light the flight deck too; the rim light does not, and since #108 it could
    not: the cabin's skin is whole from C, so the cabin is closed behind the flight deck. They go
    over the move from C to D, as before. Since #110 a light of the flight deck's own, just above
    and behind camera C and unseen, lights the instruments (the plan, A light on the instruments at
    C (#110)); it comes up with the flight deck over the push in and goes with the structure's
    lights.
  - **Render times** on Robert's machine (Apple GPU, Metal), with the lines composited: the
    stills at 1280 px and 64 samples take 15 s at A, 93 s at B, 38 s at C, 61 s at D and 7 to 9 s
    at E, F and the contact; C at 2560 px and 128 samples takes 2 min 40 s; frames of the push in
    at 1280 px 43 to 53 s, of the move from C to D 68 to 71 s. Building the scene takes 5 s, and
    drawing the faces, when they are stale, 1.5 min.
- **Review.** Robert reviews stills of C, of the push in from B, and of the move to D, with
  close-ups of the panel and a sheet of the faces, before the PR. The safe-box report passes at
  every stop.
- **Accepted for this pass** (Robert, 2026-12-08). After two rounds of stills (the second after
  his corrections to the canopy, windows, cheeks, pull ring and pen), Robert called the flight
  deck good enough for this pass. A later detail pass will refine it further against the
  photograph; it is not yet an issue.

## The cab and nose, fitted to photographs (#76)

The nose and cab are reshaped from points measured on photographs of a real aircraft, not by eye.

- **The method** (Robert, 2026-12-10): find photographs of one aircraft from many angles; click the
  same landmarks on each (window corners, the windscreen's posts, the nose skin's edge, the hubs,
  the wheels, the wing tips, the tail); solve every photo's camera and every landmark's place
  together; and lay the model over the photographs from the solved cameras to check it.
- **The aircraft** is EAA's 4-AT-E NC8407, in 23 photographs from Wikimedia Commons. They are kept
  out of git, in `renders/issue-76/photos/`, with their sources and licences in `sources.json`.
  Robert clicked the points (2026-12-10) with the page in `scripts/landmarks/`; they are in
  `blender/reference/canopy-points.json`.
- **The solve** is `blender/reference/solve_canopy.py`, and its result `canopy-fit.json`. The
  aircraft is taken to be symmetrical. Size and level come from the 4-AT-E's published span and
  length (74 ft, 49 ft 10 in) and from taking the cabin windows' line as level, not from the
  model. Each photo's clicks are within about 0.1 to 0.65 % of its width of the solution.
- **What the model takes from it** (Claude, 2026-12-10): the cab's and nose's lengths and heights
  as measured, and their half widths made 1.12 times wider, so they meet this fuselage's sides:
  NC8407 is a 4-AT-E, narrower than this 5-AT-sized model (Robert, 2026-12-10: "I think I'll want
  to widen"). The engines, the gear and everything aft of the bulkhead behind the seats stay.
  - The windscreen: its foot on the centreline at y 3.58, z 2.63, its head at z 2.86, its corners
    at y 2.985; it was y 3.42, z 2.50 to 2.93, with corners at y 2.465.
  - The side windows: z 2.50 to 2.83 from y 1.90 to the corner posts; they were z 2.31 to 2.71.
  - The roof is one curve across, a quarter ellipse each side from the eave to the middle, and its
    middle is one convex curve in profile from the centre post's top to the wing's leading edge
    (Robert, 2026-12-10, on the first render: "a single curve from the windscreen and side-window
    edges up to the crown"). Aft of the leading edge it runs just inside the wing's underside.
    Its glazing ends at y 2.575. It was flat at the wing's underside.
  - The fuselage's top has 16 segments across, for the roof's curve; the cabin's and the rear
    fuselage's arch keeps the shape its 10 gave it.
  - The windscreen's panes carry on 7.5 cm past the cab's sides, in their own planes (Robert,
    2026-12-10, from the photographs: "like wing mirrors"). A post stands between the two side
    windows at y 2.617.
  - The sections from the corner posts to the firewall narrow and lower to the nose; the nose
    deck's crown is half as wide as #32's, since the deck is now 0.12 m long.
  - The flight deck's parts move up 0.126 m and forward 0.07 m to suit; the floor stays. The
    panel now stands inside the windscreen's V, in the cab, not under the nose deck ahead of the
    panes: its hood starts just under the panes' foot and runs forward between them to the sill,
    and its cheeks stay forward of the corner posts.
  - The split check (`--check-split`) draws the hidden lines unbroken: the split moved one line's
    dashes by half a dash, which is no line at the split but failed the one-pixel test.
  - After Robert's review of the first stills (2026-12-10): the roof's forward panes start just
    behind the header; the panes' overhangs are part of the windscreen, with one strip round
    their outer edge and foot; the centre post stands upright (its head at y 3.576); and the band
    keeps to the side ahead of the corner posts, off the nose deck.
  - After his review of the second stills (2026-12-10):
    - **The roof is the skin's sheet with a window cut through it for each pane**, as NC8407's
      is, not glass over a grey sheet: that left gaps of bare glass round the sheet and its rough
      edges showing as another material. The six windows are cut in the skin's own facets
      (`roof_panes()`), in the drawn fuselage as in the finished one, each with its own pane; the
      sheet is grey inside, as the rest of the flight deck's skin is, and riveted round the
      windows there.
    - **The side windows' sashes are gone.** #30 read a narrow framed pane in each side window's
      forward top corner, in the interior photograph, as a sash standing open. The exterior
      photographs show it is the windscreen's overhang, seen through the side window: it is the
      windscreen's height and blue outside. With both built, the overhang looked as if it stood
      inside the cab. The side windows stay open, with no glass, as since #30: the camera leaves
      through one. This sets aside the grey sashes chosen for #30 (Robert, 2026-12-07), which
      followed the same reading of the photograph (Claude's call, approved by Robert,
      2026-12-10).
    - **The centre post outside is an angle**, a flange 34 mm wide along each pane, not a flat
      strip across them. The post inside has its forward face folded back along the panes, so it
      stands in their crease and not through them.
    - **The windscreen's frame outside is one piece each side**, with no break at the fuselage's
      edge or at its corners: a plate round the whole pane, its overhang included, with its sill
      along the pane's foot and its head over the header, each from the centre post's angle out
      past the corner post to the overhang's end, and an upright down the overhang's outer edge.
      It is bare metal, as the centre angle is, so the band's blue ends at the corner posts
      (Claude's call, approved by Robert, 2026-12-10).
    - The sill ledges are riveted down through their top. Their rivets were on a row a
      centimetre clear of the ledge's edge and floated in the side windows.
    - **The band reaches the roof's eave over the side windows**, so the strip over them is
      painted whole. The side windows' head frame stands above the opening, not across it.
    - The corner posts' skin is smooth from the side windows' sill up; the ridges ran on across
      them to the windscreen's edge.
  - **Causes found in that review**, each of which an earlier fix had only covered:
    - At the windscreen's foot the ring was the nose deck's, so the skin and the glass ran from
      the deck's crown up to the post's head, a sliver standing ahead of the post; and no ring
      fell on the header's top at the centre, so the header was cut off slanting there. The ring
      at the foot is now the windscreen's, and one falls on the header's top.
    - The roof's frames were placed on the roof's ideal curve, and the arch faces the seats, not
      the roof, so they stood through the skin as built. They are placed under the sheet as
      built, by the width of their own faces (`under_roof()`); the spine starts where the roof is
      as wide as it is.
    - Members along the wall and the nose deck's edge ran straight from point to point and cut
      through the skin between them: the side windows' head, the sill ledges and the top
      longerons ahead of the corner posts now follow them.
  - The flight deck's parts that poked through the reshaped skin are set inside it: the deck
    frames' gusset plates are narrower than the cabin's (they reached through the skin before
    #76 too, unseen), the roof's arch ends at the rails, and the sill ledge ends beside the
    panel, with the pen on it aft of the corner post. `blender/reference/poking.py` lists what
    pokes through, along the members' lengths as well as at their ends.
  - **Camera C** (Claude's call, approved by Robert, 2026-12-10): the eye at (0, 1.88, 2.70), 1.2 m
    above the floor at a seated pilot's eye height and above the windscreen's foot, looking 9
    degrees down, 14 mm. It was 1.0 m above the floor, level with the windscreen's foot once the
    cab was reshaped, looking 5.6 degrees down. The interior photograph cannot place it: no one
    lens puts the model's windscreen and side-window corners where the photograph has them
    (`blender/reference/frame_c.py`: 3 to 6 % of its width off at best, against 0.3 % for the
    exterior photographs), so it is not a plain perspective picture, and #30's fit of the
    glazing to it through camera C is why the cab was the wrong shape. The push in passes
    through the doorway 12 cm from its edge and 8 cm under the stabilizer crank; the move out
    leaves through the port aft side window (`blender/reference/near_camera.py`).
- **Not yet done.** The aft side window's rising sill; the nose skin running on to y 4.0 (it still
  ends at the firewall, y 3.70, where the engine's cowling takes over) and smooth sheet ahead of
  the corrugated panel's curved edge; the roof's frames and panes, which are #30's layout moved,
  not fitted (the one interior photo's camera did not solve); the seats' height, which may
  want raising with the eye (a pilot's head shows mid-window in the photographs); the sheet
  pattern on the cab's roof, which the skin's material takes for wing above z 3.04; and glass in
  the side windows, which would need the move out of C to leave another way.

## The skin (#31)

Written by Claude for issue #31 (2026-12-08), from a design conversation with Robert; the choices
are Robert's where marked and Claude's calls otherwise. Status: **approved** (Robert, 2026-12-08).

- **The aim.** At D the aircraft gets its skin: the corrugated aluminium that makes a Trimotor look
  like a Trimotor. Realism at the cameras comes first, as in #29 and #30. D is the close-up of the
  forward fuselage's port side; E sees the nose, the wing's leading edge and the gear from the
  front; F and the takeoff see the whole aircraft from above and behind.
- **What is in this issue:**
  - The corrugated skin of the fuselage, the wing and the tail, the control surfaces included,
    replacing the smooth placeholder skin and the flight deck's placeholder skin (#30).
  - The cabin windows: cut in the skin, one to each window bay the structure already leaves for
    them (fuselage_structure()'s gaps, "their frames are #31's"), with their frames and glass.
  - Real glazing everywhere: the cabin windows, and the flight deck's windscreen, side-window
    sashes and roof panes, replacing #30's clear placeholder glass.
  - The livery: **bare aluminium with one blue band** (Robert, 2026-12-08).
  - The registration, **NC2021, painted large on the aft fuselage** (Robert, 2026-12-08), on both
    sides, since F and the takeoff see the starboard side too (Claude's call). It is the only
    lettering on the outside in this issue (Robert, 2026-12-08). No aircraft carrying NC2021 was
    found (Claude, 2026-12-08). Issue #100 adds it on the top of the starboard wing (Robert,
    2026-12-11, issue #100; The registration on the right wing (#114), below).
  - The cabin door's outside: its skin, hinges and handle, on the starboard side.
- **Left for later:**
  - **The brand:** the "Tin Geese" lettering and the nose art wait for a future pass (Robert,
    2026-12-08); placing the nose art stays #34. The two grey placeholder panels come off the skin
    so the metal shows; their areas stay as objects that do not render, so D's safe-box report still
    frames where the brand goes (Claude's call).
  - The engines, their cowlings and nacelles (#32); the landing gear stays a blockout shape (no issue
    yet details it); the surroundings and the scene's light (#33).
  - The cabin's interior (seats, trim, floor covering): seen through the cabin windows at D, the
    cabin is left bare structure (Robert, 2026-12-08); the glass's reflections and dust keep it
    from standing out. It may get a pass of its own later.
- **The corrugation is real geometry** (Robert, 2026-12-08). Set aside: a bump map on the smooth
  skin, which leaves the silhouettes and grazing highlights smooth, and reads as fake at D and E;
  render-time displacement (Cycles' adaptive subdivision), which is experimental, heavy on memory and
  slow on Metal.
  - **Where and which way** (Claude's call, fitted by eye to photographs of 5-ATs, as #29 was): the
    ridges run with the airflow. On the fuselage they run nose to tail, over the sides, the belly and
    the top behind the wing; on the wing, chordwise, over both faces; on the tail surfaces, fore and
    aft. Where photographs show smooth sheet (expected: the nose deck and the area round the
    windscreen, the wing's leading edge and the fillets) the skin is smooth, with the corrugation
    ending in the flattened, riveted ends the real sheet has.
  - **Its size:** no published source gives it. A starting pitch of about 40 mm and depth of about
    10 mm, with rounded crests, set against photographs and confirmed in the stills (Claude's call).
  - **How it is built:** the existing outer shapes are kept. Each skin is resampled densely across
    the ridges and coarsely along them (they run straight, so the fuselage needs few rings along its
    length and the wing few stations along its chord), and each vertex is pushed outwards along the
    surface's normal by the corrugation's profile, which runs from 0 to the full depth. So the skin
    only grows outwards, and the structure, 12 mm inside the old surface, stays clear. A rough
    estimate is under a million vertices for the whole aircraft.
  - **Panels and seams:** the skin is laid as sheets, the way it was built, with lap seams over the
    heavy frames and spars and rows of rivets along them, and on the wing a row along each rib
    (#113), as instances in the way of #66's fasteners, in a collection the lines layer leaves out
    (#71).
- **Drawn and real.** Freestyle would draw every ridge, so the corrugated skin is in no drawing. The
  drawing keeps a smooth stand-in for each skin, today's surface pushed outwards to just past the
  corrugation's crests, so the corrugated skin lies inside it and hides none of its lines as it
  fades in. This is the same as #30's finished flight deck, a millimetre inside the drawn fuselage.
  The stand-in also clears the skin's rivet heads.
  The stand-ins have clear faces, as the drawn parts do now. They fade out and the corrugated skin
  fades in over the move from C to D's second half, on the skin group's schedule (#28). A and B move
  out by about a centimetre, which can't be seen. The flight deck's finished skin (#30) is corrugated
  too, where the photographs show corrugation, and keeps its own schedule over the push in, so C
  changes from the stills accepted for #30; C is reviewed again. Every skin is a solid sheet (its
  inner face follows the ridges), so the corrugation shows from inside at C as the real sheet's does
  (Claude's call).
- **The corrugated skin is in no line computation, in either lines mode** (Robert, 2026-12-08). Like
  #71's fasteners, it and its rivets render with the scene but are left out of the view layer that
  draws the lines, in `single` as in `composite`, so the frames from the move from C to D until the
  engines land are not slowed down by it. The stand-ins hide the same lines it would, so the drawing
  is unchanged; `single` stays one pass for everything else.
- **The metal** (Claude's call): bare aluminium alloy, Alclad, a little brighter and smoother than
  the structure's duralumin (#65), with the same variety from sheet to sheet: each panel's tone and
  roughness differ a little, and a faint rolling grain runs along it. Light wear: dull patches,
  fingerprints round the door and the step, and exhaust and oil staining behind the engines on the
  wing's underside and the nose. No dents to start with; a few small ones if the stills look too new.
- **The blue band**: a cheat line with the cabin windows cut through it, on both sides (Robert,
  2026-12-08), leaving the space below the windows clear for the brand's lettering and nose art.
  The page's blueprint blue, `#1c3f7d`, in satin paint (Claude's call). At the flight deck it steps
  up to run through the side windows, above the nose-art area (z 1.66 to 2.20), and aft it runs
  back along the fuselage to the tail. It is part of the skin's material, a mask in height along the
  fuselage, so it follows the ridges and has no geometry of its own. Its depth, the step and how it
  ends at the nose and the tail are settled in the stills (Claude's call).
- **The registration** (Claude's call on its look): NC2021 in black satin paint, in plain block
  capitals in Barlow SemiBold from `site/fonts/` (the type is set, no letterforms are drawn by hand),
  about 0.4 m high, on both sides of the aft fuselage, aft of the wing and clear of the band. It is
  drawn by `scripts/instrument-faces.mjs`'s pipeline as an image with a mask, and projected onto the
  corrugated skin from the side, so the paint follows the ridges. Its size and place are settled in
  the stills.
- **The cabin windows** (Claude's call): one rectangular window with rounded corners in each window
  bay, between the sill and head longerons (SILL, HEAD), with a pressed frame riveted round it.
  The starboard door's bay has the door instead.
- **The glass** (Claude's call): thin panes with real thickness, very slightly green at the edges,
  with faint dust and streaks so they read as glass and show the reflections Cycles gives them.
  From outside at D they reflect more than they show, which also keeps the bare cabin inside from
  standing out.
- **How it is built.** A package, `blender/skin/`, as `blender/flight_deck/` is: a shared module
  holding the corrugation's profile and the helper that corrugates a lofted surface, the stand-ins
  and the skin's materials, written and reviewed first; then one module per part, which can be built
  in parallel by separate agents and previewed on their own: `fuselage` (with the flight deck's
  skin), `wing` (with the tail), `glazing` (the cabin windows, their frames and every pane), and
  the registration's image in `scripts/instrument-faces.mjs`. `aircraft.py` imports the package and
  combines them, as it does the flight deck.
- **Review.** Robert reviews stills of D, E and F, a close-up of the corrugation and a window at D,
  and frames of the move from C to D, before the PR. The safe-box report passes at every stop, and
  `--check-split` still passes.
- **Render time.** Corrugation adds geometry, and the skin's rivets add instances; render times are
  measured and given in the PR.
- **What the build settled** (Claude, 2026-12-08, for and after Robert's review of the stills):
  - **The corrugation's size.** The pitch, 40 mm, and the depth, 10 mm, with rounded crests,
    stand as they were guessed; Robert approved the stills with them (2026-12-08).
  - **How the ridges are built.** Each part places its ridges its own way, from the shared
    profile, so the shared helper that would corrugate any lofted surface (`common.corrugate()`)
    did not survive. The fuselage's sides are built flat and put on the skin: their ridges are
    level, 40.0 mm apart (45 of them between the floor's corner and the top of the side, both in a
    trough), and at the nose and the tail the sheet's edge cuts across them. The belly (37 ridges)
    and the top behind the wing (40) are resampled round each ring, so their ridges close up
    where the fuselage narrows. The wing's and the tail's ridges run fore and aft, placed by
    position across the span, so they run straight on the taper: mirrored about the centreline
    with a trough on it, the tailplane's lined up with the elevators' and the fin's with the
    rudder's.
  - **Where the sheet is smooth**, as built: the nose deck, the roof and the strip over the side
    windows; the walls within 60 mm of the windscreen (ramping in over 50 mm); the leading edge of
    the wing and the tail's fixed surfaces, smooth ahead of 10% of the chord and fully corrugated
    from 12%; a strip behind each control surface's hinge (to 4%); round each aileron's nose
    (#106), and along the edge of the cove ahead of it, ramping out from 2% to 0.6% of the chord
    ahead of the cove's wall; the trailing edges, from 97% to
    99%; within 50 mm of a tip's outline, ramping in over 50 mm more; and the fuselage's top under
    the tailplane.
  - **The cabin windows**: five a side, one in each window bay from the door's bay forward to the
    bulkhead behind the flight deck, 30 mm inside the frames, the sill and the head, with
    corners of 60 mm radius and a pressed frame riveted round each; the starboard door's bay has
    the door.
  - **The stand-ins** lie 14 mm outside today's smooth skins (the depth, a rivet head's 3 mm and
    1 mm more), so the corrugated skin and its rivets are inside them (`check.covered()`). They
    stay in the drawing until the engines land, not only until the skin is built: the engines'
    outlines are drawn until E, and the corrugated skin is in no line computation, so without the
    stand-ins the starboard engine's lines would show through the fuselage at D. Pushed out, they
    move A's and B's lines by about half a pixel: about 1.5% of A's pixels and 2.7% of B's differ
    from develop's by more than 4/255, all along lines. The wing-root fairing (below) adds one
    hidden line across the fuselage behind the leading edge at A and a short outline at the wing
    root at B. In composite renders the scene's layer leaves the stand-ins out; only the lines
    layer needs them.
  - **The wing-root fairing.** Ahead of the cabin roof the wing's underside curves up to its
    leading edge while the flight deck's roof curves down to its rails, so the wing's fittings on
    the fuselage showed at D in an open wedge between them. The real aircraft closes it with
    smooth sheet, so the skin has a fairing (realism first, the ruling for #31): from the cabin
    roof's end (y 1.62) to the roof glazing's aft edge, the fuselage's sides run up to the wing's
    underside, rounding (0.10 m radius) into a panel that leans back from the roof (y 2.09) to
    just under the leading edge (y 2.03), with a row of rivets along each edge, and a stand-in in
    the drawing. Its shape is Claude's call; it was shown to Robert in the stills, with no
    objection (2026-12-08).
  - **#29's structure** changes in two small ways, so that nothing pierces the skin: the outer
    panels' joint fittings are 5 mm thinner each side (`JOINT`, the spar chord plus 0.010 m, was
    plus 0.022), and a joint plate's arm along a post or diagonal now reaches no further than the
    far chord's face, where the spars are shallow near the tips. The one structure still known to
    pierce a skin is the rudder's frame, by 1 mm near its foot, unseen (`check.KNOWN`).
  - **The band** as built: from 60 mm below the cabin windows' foot to 60 mm above their head
    (z 2.06 to 2.73); at the flight deck it steps up over 0.25 m at the bulkhead to run through the
    side windows (z 2.25 to 2.75) and ends ahead of them in a 45-degree cut, its top 20 mm ahead
    of the corner posts; aft of the cabin its foot sweeps up from y −3.0 to z 2.60 at y −4.4 and
    runs on as a narrow line to a point at y −9.0, z 2.72, so NC2021 fits on the side below it. On
    the starboard side the sweep crosses the cabin door. Shown to Robert in the stills
    (2026-12-08).
  - **The registration** as built: NC2021 in black satin paint, set in Barlow SemiBold (600)
    from `site/fonts/barlow/`, 2.4 m by 0.4 m (its placard in `flight_deck/instruments.json`, the
    one place its size is kept), centred at y −6.2, 0.28 m below the band's foot (z about 2.37), on
    both sides, projected from the side so the paint follows the ridges. The same number, at a
    size of its own (`registration_wing`, 7.0 m by 1.4 m), is painted on the top of the starboard
    wing (#114).
  - **The lines in single mode.** The corrugated skin and its rivets are left out of the lines
    layer in both modes; in single mode the scene's layer draws the lines itself until the flight
    deck's glazing is first there, at route frame 44 early in the push in (#109; from #108 it was
    the body's corrugated skin, at route 69). From then until the engines land the lines layer draws
    them, with the fasteners, laid over the render (`sc['layered_from']`). The lines layer also
    leaves out the flight deck's glass, which hides no lines. The flight deck's corrugated sheet
    stays in the lines layer: it lies inside its stand-in, so it hides only the lines #30's sheet
    hid.
  - **The seam at the bulkhead.** The cabin's sheets lap over the flight deck's at the bulkhead
    behind it: the flight deck's sheet lies 1 mm inside the smooth skin, as #30 had it, so the
    cabin's stands proud of it as a lap's edge does, with a ring of rivets on its troughs 15 mm aft
    of the edge. A sheet's own edges shade sharp, and so do bends of more than 45° (the
    corrugation's are under 40°), as at the nose deck's fold into the windscreen's surround.
  - **Robert's review** (2026-12-08):
    - The metal is calmer, so at F the aircraft reads as one bare aluminium (Robert): each
      sheet's tone varies by 1.5% (it was 6%), its roughness from 0.235 to 0.265 (it was 0.22 to
      0.32), and the dull patches darken by 1.2% and roughen by 0.035 at most (they were 5% and
      0.14). On the wing the sheets are strips across the span, half the chord long.
      (Superseded in part by #112, 2026-12-12: the metal is now weathered by the finish; the
      per-sheet tone and roughness spread above is unchanged under it.)
    - The glass reflects more, as glass does at grazing angles (Specular IOR Level 1.0, a coat
      on the cabin's panes as on the flight deck's, a little grey through), and its dust is a fine,
      faint film with fainter streaks, not drops (Robert). C's windscreen still reads clearly.
    - The seam at the bulkhead is lapped and riveted, not a step in the shading (Robert).
    - The cabin stays visible through the windows (Robert).
    - The nose deck's faceting is deferred to #32, since the nose is reworked with the engines
      (Robert).
  - **Left for #34:** the nose's exhaust staining (from y 0.8 forward, z 1.3 to 1.8, fading out to
    about z 2.05) reaches over the lower part of the nose art's area (z 1.66 to 2.20) and the
    lettering's forward end; #34 decides how the brand's paint meets it.
  - **Render times** on Robert's machine (Apple M1 Max, Metal), with the lines composited, at
    1280 px and 64 samples: 14 s at A, 92 s at B, 39 to 56 s at C, 68 to 70 s at D, 11 to 12 s at
    E, 9 s at F and 7 s at the contact; D at 2560 px and 128 samples, 3 min; close-ups at D 54 to
    109 s; frames of the move from C to D 39 to 90 s, the later ones slower as the skin fades in.
    In single mode, D takes 2 min 7 s (1 min 10 s composited) and a frame halfway through the move
    from C to D 121 s (74 s): their lines match the composited ones but for 0.4% of the line pixels,
    where single's rivets hide lines behind them.
  - **The checks:** the skin's tests (`blender/skin/test_*.py`, five files), `preview.py --part
    all --check` (the structure inside the skin but for the tail's struts, wires and post, built
    outside it, and the known 1 mm; the skin and its rivets inside the stand-ins),
    `--check-split`, `npm run check`, and the safe-box report, inside at every stop.

## The surroundings (#33)

Written by Claude for issue #33 (2026-12-09); the choices are Robert's where marked and Claude's
calls otherwise. Status: **approved** from the stills (Robert, 2026-12-09). The code is in
`blender/surroundings/`, which `aircraft.py` imports.

- **The aim.** The blockout's placeholder boxes become the places the aircraft is built and flown
  from: the workshop at C and D, the hangar at E, the runway at F and the takeoff, with the
  address painted on the runway (brief, How the scene changes). Since #80 the aircraft stands on
  the apron in front of the hangar at E, not inside it (below, and "Finishing the surroundings
  (#78)"). Realism at the cameras comes
  first, as for the aircraft. They are script-built models of real kinds of buildings and
  materials, within the rule on AI art.
- **Decided** (Robert, 2026-12-09):
  - **The era: the late 1920s.** A brick workshop with a sawtooth roof, steel-sash windows,
    benches and tools; a steel-arched hangar with sliding doors; a runway (concrete with expansion
    joints in #33; asphalt since #81, below). The places are of the period in flavour, not any one historic airfield (Robert,
    2026-12-09).
  - **The painted message is two lines,** GET IN TOUCH! above the address, HELLO@TINGEESE.DEV
    (Robert, 2026-12-11, #107, from his review in #100; until then the address alone, Robert,
    2026-12-09). The stop's heading and the address's link are still HTML beside it.
  - **Its type is Barlow Condensed,** the frame lettering's face, from `site/fonts/`, in white
    runway paint.
- **What each camera sees, which sets the detail** (Claude, from the cameras):
  - C, through the windscreen and the roof's glazing: the workshop's forward wall (its closed
    timber doors and windows) and the sawtooth roof's trusses and north lights.
  - D, looking to starboard past the forward fuselage: the starboard wall (brick, steel-sash
    windows), the benches, racks and tools along it, the floor, and the trusses overhead.
  - E, from in front looking aft: the hangar's end wall, its arched roof and floor, and what
    stands against the wall. Since #80: the apron, and behind the aircraft the hangar's north
    façade, its clad door girder over the open doors, the gable and arched roof, and through the
    doors its dark inside, out to the south end wall.
  - F and the takeoff look down at about 54°: the runway, the grass either side, and the address.
    No horizon is in view at rest; it is seen only on the move from E to F, so the distance is a
    low tree line and no more.
- **One sun for every place** (Claude's call), from the south-west at 38°, so the aircraft's
  shadow falls ahead and to the right of it on the runway and separates from it at the lift-off.
  The workshop's north lights face away from it, as a sawtooth roof's do; the sun comes in
  through the port wall's windows at D. The hangar's open doors are at its north end; since #80
  the hangar stands 25 m behind the tail, the doors facing it across the apron, so at E the sun
  is behind the aircraft and its front is in shade, lit by the sky. The hangar's shadow ends about
  5 m short of the tail. A and B keep their grey world and the
  blockout's sun unchanged: the sun moves and the world becomes the sky (Blender's Nishita sky;
  since #81 its multiple-scattering one) only as the workshop fades in.
- **The fades** (Claude's call): each place's materials get a value node `shown`, 0 clear and 1 as
  it is, as the build groups' `built`; its lamps fade with it. The blueprint blue fades to the
  workshop over 8 frames centred where the blockout cut; the workshop to the hangar and the
  hangar to the runway each over 12 frames, centred halfway through their moves, unless the
  camera would leave the place going before the fade ends: then the fade moves earlier until it
  ends inside (`check.fit_windows()`). The move from E to F climbed out through the hangar's roof
  before its halfway, so the hangar gave way to the runway 11 frames earlier. Since #80 the place
  at E is the apron (`apron.py`: the apron, the field, the runway's tree line and the hangar,
  inside and out), the workshop gives way to it and it to the runway, and the move from E to F
  climbs through open air, so that fade is back at the middle of the move. The E loop shows the
  apron. Since #117 the chocks are a place of their own, the stand, shown on the gear's build
  schedule and held until the apron's fade out; each loop shows the places shown at its stop (at E
  the apron and the stand). A place is rendered only while it is shown. The film's exposure
  follows the places, since the inside of a building is darker than the open runway; it stays at 0
  at A and B.
  Since #89 a part-shown surface is not part clear to every ray: each ray that meets it finds it all
  there or all clear, in the share `shown` (`surroundings.fade()`), which is the same picture over a
  pixel's samples and far quicker to render (Finishing the surroundings, The cross-fades' render
  time).
- **The camera stays inside a place while it is shown.** `surroundings.check` reads the baked
  camera path and fails the build if the camera is outside the inside of any place shown at that
  frame, so no move passes through a wall or a roof as it fades. The apron's inside is the open
  air above the field, but for the hangar's shell, where the camera must be inside the hangar.
- **The address and the words above it** are drawn by `scripts/instrument-faces.mjs` with the
  registration, as paint on a clear ground with a mask: one image of two lines (its entry
  `address` in `instruments.json`, the lines parted by a newline; #107), laid on the runway as a
  decal with its middle 150 m down it (MESSAGE_Y) and its upper line the further down the
  runway, which is above from the camera. It is stretched along the runway by 1/sin of the resting
  camera's angle down onto it, so the letters read in their own proportions from there, as real
  runway markings are stretched for the pilot's eye. The paint is worn along the wheel tracks.
  The object keeps the name `message`, which the safe-box report frames.
- **The lines.** The surroundings are in no drawing and are left out of the lines layer.

## Finishing the surroundings (#78)

Written by Claude for issue #78 (2026-12-09); the choices are Robert's where marked and Claude's
calls otherwise. Status: **approved** (Robert, 2026-12-09).

- **The aim.** #33's workshop, hangar and runway are a first pass: every surface is even and
  clean, with little wear, variation or clutter, and they read as computer graphics. The goal is
  to come as close to photo-real as the cameras allow (Robert, 2026-12-09). The aircraft is out of
  scope; only the surroundings change.
- **Why procedural first** (Robert, 2026-12-09). The site is an example of what Robert can make,
  and a photo-real procedural material shows more skill than a scanned one applied. So every
  surface is a procedural node tree first. A scanned texture (a CC0 photograph of a real material,
  from a library such as Poly Haven or ambientCG) comes in only for a surface where procedural
  falls short, and only by Robert's call from a close-up still that shows what is missing. Where
  one is used it is a base only: the procedural wear and variation still go on top, and it breaks
  up the texture's repeat. Robert finds and supplies the scanned textures. Generated means built
  by script from noise, shapes and simulation, never by an image model (brief, rule on AI art).
- **The aircraft stands outside at E** (Robert, 2026-12-09). Engines are not run in a hangar, and
  they start at E. At E the aircraft stands on a concrete apron in front of the hangar, and the
  hangar's open doors are behind it, in the view. This replaces "E: the hangar" (Robert,
  2026-12-06). The aircraft does not move: the hangar moves south, so its open north end faces the
  aircraft's tail across the apron, and camera E, in front of the aircraft looking aft, sees the
  aircraft against the open doors and the hangar's dark inside.
- **Split into five issues** (Robert, 2026-12-09), in this order, each its own PR that leaves the
  script rendering every stop and its checks passing. #78 is the umbrella and closes when the last
  merges.
  1. **E on the apron** (#80). The hangar moves behind the aircraft and gains its outside: the north
     façade with the door girder, the door leaves run back, the side walls' and roof's outsides as
     far as the views show. The scene's text alternative for E in `site/index.html` (placeholder
     copy) changes from the hangar to the apron. A concrete apron joins the doors to the open field. A new place,
     `apron` (the apron, the open field round it and the hangar's outside), is shown at E; the
     hangar's inside stays part of it, seen through the doors. The workshop gives way to the apron
     on the move from D to E, and the apron to the runway on the move from E to F, which now climbs
     through open air, so its fade returns to the middle of the move. The brief's Surroundings and
     this plan's #33 section change to say so. Stills of D, E and F, and the moves either side of
     E, for Robert before the PR.
  2. **Photo-real procedural materials** (#81). `common.py`'s concrete, brick, mortar, timber, paint,
     painted and rusted steel, corrugated sheet, glass and grass made close to photo-real: layered
     variation at several scales, wear driven by the shape (edges, corners, where hands and feet
     go, where water runs and stands), dirt and stains, and real relief (bump where the camera is
     far, displacement where it is close). A material test scene renders each at the distance and
     light the cameras see it in, beside a close-up, for Robert to judge; any he finds short is
     where a scanned texture is considered. The places keep their geometry in this issue.
  3. **Workshop detail (C, D)** (#82). What makes the shop look used: tools and work on the benches,
     shavings and offcuts, cables and hoses, lamps and their wires, notices and chalk marks, jigs,
     parts racks, the floor's wear and stains, and variation from brick to brick and pane to pane.
  4. **Hangar and apron detail (E)** (#83). The apron's slabs, joints, stains and patches; the hangar's
     outside weathered, rust running from fixings, a grass verge, chocks, a fuel bowser or drums
     and other ground equipment of the era; inside, through the doors, enough to read as a working
     hangar.
  5. **Runway detail (F, the takeoff)** (#84). Grass as geometry along the runway's edges and in the
     camera's near view, fading to the procedural grass further out; slab edges chipped, joints
     sealed and weeded, tyre rubber and oil, patched slabs, field markers of the era, and a better
     tree line and horizon for the move from E to F.
- **Lettering on the background items is invented** (Robert, 2026-12-09). Drums, tools, notices,
  ground equipment and field markings get period-looking brands and wording of Claude's
  invention, no real brand on any of them (Ford was already ruled out), each approved by Robert
  before it is rendered, as all legible words are his. They are set in existing typefaces from
  `site/fonts/` (or `blender/fonts/`, with their licences) by `scripts/instrument-faces.mjs`, as the
  address is, and Claude draws no logos or letterforms of its own: a brand is its name set in type.
  The legible ones matter at D and E, where the camera rests; elsewhere they are seen moving or
  far off.
- **The five are GitHub sub-issues of #78** (Robert, 2026-12-09), each with its own branch from
  `develop` and its own PR, which closes it.
- **Scanned textures, if any, stay out of git** (Claude's call). Each one Robert picks gets an
  entry in a small manifest in git (`blender/textures.json`: its name, source URL, licence and
  checksum), and a script fetches them into the git-ignored `blender/textures/`, as the faces are
  made into `renders/faces/`. A full build of `aircraft.py` stops with an error when one is missing,
  as it does for the registration, so no render quietly falls back to a different material. This
  is set up only if issue 2 ends with a scan chosen.
- **Each issue's details** are written into this section when its work starts, as for the earlier
  issues, and Robert reviews stills of every stop it changes before its PR (CLAUDE.md, Show stills
  before a full render).
- **Left to the builder** (Claude's calls unless Robert says otherwise): how far the hangar moves
  south and the apron's size, which follow from the views at E and on the moves either side;
  the props and their placing; the node trees; render-time budgets, kept to a few minutes a still
  at the final settings on the M1 Max; and whether a place's detail is instanced or joined.
- **The sun stays in the south-west** (Robert, 2026-12-09, from E's still in #80). At E it puts
  the aircraft's front and the hangar's north façade in shade, lit by the sky, against the
  hangar's dark inside; the sun's shadow on the runway at the takeoff is unchanged.
- **Issue 1's details (#80)** (Claude's calls, 2026-12-09). The hangar keeps its size and moves
  76 m south: its open north end is at y = −36, 25 m behind the tail (−10.96), so at E the door
  girder and the gable are in view above the aircraft and the hangar's shadow ends about 5 m short
  of the tail. Its outside gains the door girder's cladding and capping, the leaves' floor tracks,
  the gable's verge, corner posts, and gutters and downpipes along the eaves. The apron
  (`blender/surroundings/apron.py`) is 90 m wide, in 7.5 m slabs, from the doors to 64 m north of
  the aircraft, in the mown field, with the runway's tree line (the same trees, so the horizon
  holds through the fade on the move from E to F). The apron's exposure is 0, as the runway's: 0.6
  and 0.3 overexposed the open concrete in stills. The camera's inside at E is the open air but
  for the hangar's shell.
- **Issue 2's details (#81)** (approved, Robert, 2026-12-09; Claude's calls but where marked).
  - **The sky becomes `MULTIPLE_SCATTERING`** (Robert, 2026-12-09), Blender 5's more accurate
    model, in place of the single-scattering (Nishita) sky the 5.3 port kept. It lights every stop
    after B, the aircraft included, so its strength and the places' exposures are set again from
    stills, and the materials are judged under it.
  - **AgX from the workshop on** (Robert, 2026-12-09). The film's view transform becomes AgX
    after B, where the blueprint gives way to the workshop: Standard rendered sunlit concrete flat
    and blue-white, clipping where a camera rolls off. A and B keep Standard, so the blueprint blue
    stays the page's `--paper` exactly. The exposures are set again under AgX from stills.
  - **More wear, not less** (Robert, 2026-12-09): wear is detail, and detail makes a surface
    interesting, so the runway and the apron are worn as much as the floors.
  - **The apron and the runway are asphalt** (Robert, 2026-12-09), cracked and patched, not
    concrete: a new material, `asphalt`, in `common.py`. They keep their geometry. The address
    is white paint on the dark asphalt. Concrete stays in the workshop's and the hangar's floors
    and the plinths.
  - **The materials.** `common.py`'s concrete, brick and mortar, timber, paint, steel, corrugated
    sheet, glass and grass are reworked with their call signatures kept, so the forty-odd
    materials the places build from them change without edits to the places' modules. Each gets
    variation at several scales; wear driven by the shape, from the Bevel and Ambient Occlusion
    nodes (edges and corners worn, crevices dirty), and from where hands and feet go and water
    runs and stands (streaks down walls from their tops and openings, darker and smoother where
    it stands on floors); and dirt and stains. Textures are box-mapped, each projection built by
    the script, so beams and thin parts show no stretched grain, and large surfaces break up
    their repeat with noise at several scales. Blender 5's shader closures would do the same in
    the node tree; built by script the trees stay simpler.
  - **Relief.** Bump everywhere; true displacement only where a resting camera is close (the
    workshop's floor and starboard wall at D, the apron near E, the runway under F), by adaptive
    subdivision, no longer experimental since Blender 5.0. The places keep their geometry.
    As built: each of these surfaces is first cut into 1 m faces, since Blender's cap on
    subdivision counts from the mesh's own faces; the grass is open under the asphalt, or it would
    show through the ruts; and the faces buried between the starboard wall's pieces are taken out,
    or the pieces would draw apart. The gain is clearest on the apron at E, small on the floor at D
    and slight on the runway; the wall at D, about 30 m off, shows none. The ground at E is slightly
    darker for it (3 to 4 levels of 255).
  - **Glass keeps its transparent and glossy mix.** The Principled BSDF's Thin Wall (5.2) is the
    truer pane, but Cycles passes the sun through a transmissive surface only with shadow
    caustics, which are slow, so the sun through the port windows at D would be lost. Its dirt
    and streaking are improved within the mix.
  - **A test scene,** `blender/surroundings/swatches.py`, renders each material at the distance
    and in the light its camera sees it, beside a close-up, into one contact sheet, for Robert to
    judge material by material. Then stills of C to F, with the render time of each against the
    budget of a few minutes a still.
  - **The materials are approved** from the contact sheet (Robert, 2026-12-09), all of them
    procedural: no scanned texture is used.
  - **As built.** The sky's strength is 0.18 (0.22 under the old sky); the exposures under AgX are
    1.8 stops in the workshop and 0.2 at the apron and the runway. The view changes to AgX at frame
    70, when the blueprint has faded, not at the cut after B: the blueprint blue is still on screen
    until then, and AgX would shift it. A still at 1280 px and 64 samples takes 78 s at D, 56 s at E,
    45 s at F and 51 s at the takeoff (71, 46, 41 and 44 s without the relief), with up to 12.3 GiB of
    memory; E at 2560 px takes 84 s and 14.7 GiB.
  - **The stills of every stop are approved** (Robert, 2026-12-10), and the drawn lines under AgX:
    white until frame 70, light grey (about 225 of 255) from there until the engines land.
  - **Left for later:** the cross-fade from the workshop to the apron renders slowly since this
    issue (frame 131 at 960 px: 389 s, against 58 s before), cause not found; to be dealt with before
    the full render (#89; Robert, 2026-12-10). Dealt with in #89: The cross-fades' render time, below.
- **Issue 3's details (#82)** (the design approved, Robert, 2026-12-10, and the stills of C and D with
  their lettering, Robert, 2026-12-10; Claude's calls but where marked).
  - **The detail goes where the cameras see it.** Measured from the cameras: C sees the roof, the
    trusses, the north lights and slivers of the side walls, and no bench or floor. At D the
    fuselage hides the benches (0.02% of the frame), and the floor is 30% of it, a band beyond the
    nose and a strip under the near wing. So the benches stay as they are, and the work is on the
    floor, on the strip of far wall left of the nose, and overhead.
  - **The floor:** worn along the ways people walk, oiled where the work is (`walks` and `oiled` of
    `common.concrete()`), with chalk setting-out marks, swarf, rivets and offcuts, an air hose and a
    lead lamp's cable. The wear and the oil are dull, not polished: D looks along the floor at the
    windows, and their glare in a polished stain hides it.
  - **Near D, low, so the fuselage stays in view:** an open toolbox, a crate of rivets, a drip tray and
    an oil can. Beyond the nose: trestles with a fairing on them, and a wheeled work stand.
  - **The far wall:** a parts rack under its sign in place of one bench, rib templates and a notice board.
  - **Overhead:** the lamps' conduits, and line shafts with their pulleys, two of them belted
    down to grinders. The forward shaft is placed for C, against the north lights between two of their bars.
    The lamp over the port engine (the truss at x -3.75, the third tooth from the south) is unseen
    by the camera, its rod, shade and bulb only: the move from D to E came up 7 m under it, and it
    came into the frame as the workshop began to fade and was gone with it twelve frames later.
    Its light, its shade's shadow and its shine in the metal stay (Robert, 2026-12-11, issue #100;
    which parts are hidden is Claude's call). `workshop.UNSEEN`.
  - **Brick to brick and pane to pane** the walls and windows already vary, since #81.
  - **The lettering** (approved, Robert, 2026-12-10), in Barlow Condensed: PELLOW & STRAKE / DURALUMIN
    RIVETS on the crate, TOOL STORES on the wall, SHOP NOTICES on the board and STA. 4 in chalk. The
    centreline sign approved with them is left out: Barlow Condensed has no such character, so the
    centreline is a plain chalk line.
  - **The clearance check** tests the aircraft's parts, its propellers' discs and the engines' way
    down to their mounts, not one box round the whole aircraft, so things may stand under the wing.
    The roof is not held clear of the engines' way down: the wing engines' cowlings start among the
    trusses (frames 110 to 115), above the frame and still faint.
  - **The code** is in `blender/surroundings/workshop_work.py`.
- **Issue 4's details (#83)** (the design approved, Robert, 2026-12-10, and the stills but for the
  lettering; the placing and the numbers are Claude's calls).
  - **What E sees.** The camera is 2.89 m up and 18.5 m ahead of the aircraft's origin. Just behind
    the aircraft the wing hides everything from about 2 m to 4 m up, and at the doors from about
    1.6 m to 4.8 m; at the doors the frame is 23 m wide either side of the middle. So what is to be seen stands low and
    close, or tall, and the door leaves, the side walls and the verge show only on the moves.
  - **The apron stays asphalt** (Robert, 2026-12-09, #81), so it has no slabs: its bays have
    tar-sealed joints, with oil under the three engines, spilt fuel by the bowser, and a drain
    across the front of the doors. The ground ahead of the propellers is left clear.
  - **The ground equipment** (`blender/surroundings/ground_equipment.py`) stands where it was last
    used, not in a row (Robert, 2026-12-11, issue #100). On each side of the frame it stands
    outboard of the propellers' discs, so that nothing is seen through the blades' blur: one piece
    close behind the wing, one further back and one out towards the doors, each turned its own
    way. The near and middle pieces stand in the margin's inner half, inside the safe box, and the
    far ones in its outer half (Claude's call: from E's height a turn of less than about 30
    degrees from side on does not show, and the margin outboard of the discs is only about a
    seventh of the frame's width each side). A hand-drawn fuel bowser and drums to one side, steps,
    a fire extinguisher cart and an oil cart to the other. The oil lies under the oil cart and the
    spilt fuel at the bowser's pump, wherever they stand. Timber chocks at the main wheels, close
    to the tyres but not touching them, were the apron's; since #117 they are the aircraft's
    stand, shown from D (Render nits and changes, Chocks from D).
  - **Inside,** a working hangar in its front 35 m: benches, trestles, an engine on a stand, a chain
    hoist on a gantry and tall staging, with some of the lamps lit. No second aircraft. The pieces
    stand at their own depths, from about 3 m to 20 m inside the doors, and at their own angles,
    none square to the doors or to each other (Robert, 2026-12-11, issue #100). From E their feet
    fall on about one line however deep they stand, so they differ in height instead: the two
    stagings stand in the frame's margins outboard of the discs, their uprights rising from the
    floor past the wing, and the stores' crates are stacked up to the wing's edge (Claude's call;
    the table is `hangar_work.PLACES`).
  - **Outside,** rust run down from the door girder's joints and bolts, more replaced sheets, and
    lamps over the doors. The end walls' cladding runs 3 cm up through the roof sheet, which is
    5 cm above the arch. It used to stop at the arch, and from E the sky showed in a thin arc along
    the south wall's top (Robert, 2026-12-11, issue #100; the fix is Claude's call).
  - **The verge** (`blender/surroundings/verge.py`): grass and weeds as geometry along the apron's edges
    and the hangar's foot, kept light.
  - **No lettering at E** (Robert, 2026-12-10). CORVANE on the bowser and the drums and NO SMOKING on the
    door girder were approved as wording, rendered, and dropped from the stills: too distracting, and
    they added nothing. The bowser, the drums and the girder are plain.
  - **Why this way.** Props in a module of their own and wear as layers on the existing materials.
    Wear alone would leave the hangar empty; props alone would look too clean.
- **Issue 5's details (#84)** (approved, Robert, 2026-12-10; Claude's calls but where marked).
  - **The slabs are asphalt now** (#81), so the issue's slab edges, joints and patched slabs become
    the asphalt's crumbled edges, its cracks and seals, and its patches. `common.asphalt()` gains
    `aged`, which only the runway uses: cracks that wander and fork instead of running in drawn
    lines, more alligator cracking, more patches and filled trenches, more rubber and oil. The
    apron's asphalt is unchanged (#83).
  - **Growth as geometry** (`blender/surroundings/growth.py`): mown grass near the edges thinning to
    the painted grass by 15 m out, the margin's long grass, weeds in the cracks, and rubble along
    the crumbled edges. At 35 to 60 m a blade is narrower than a pixel, so it is built as clumps,
    instanced, and only over the ground seen from F, along the takeoff and on the return. Grass over
    the whole field was ruled out: memory for ground nobody sees.
  - **The plants stand where the materials paint them.** `scatter.sample()` copies the nodes behind a
    value in the ground's material into geometry nodes and reads it at points, so a weed is in the
    crack the asphalt draws and a clump has the colour of the grass under it.
  - **Field markers with no words:** solid concrete kerbs laid in the grass, 2.4 m long, 0.44 m
    wide and 0.24 m high, arched across the top and rounded at both ends, every 30 m along both
    edges, none level with the address. They are whitewashed and weathered: the coat is worn
    through in patches, with grey runs, lichen, and soil and algae at the foot. They replace the
    pairs of whitewashed boards leant together that Robert chose on 2026-12-10, whose open ends
    showed from F and the takeoff (Robert, 2026-12-11, issue #100: "Shape these like they're
    rounded"; the solid kerb, its section and its finish are Claude's call). The boards' places
    are kept, and the long grass grows round the kerbs, not through them.
  - **The horizon is the apron's.** On the move from E to F it is in frame only for frames 149 to 158,
    before the runway is shown. #33's trees were never seen: each was scaled about the world's origin,
    not its own centre, which put them kilometres off, past the camera's far clip. A hedge, trees and
    woods, hazed by distance (`treeline.py`), replace them at the apron and the runway alike.
    They fade into the haze with their place, not by turning clear: half clear, they took frame 166 of
    the cross-fade from 68 s to about 350 s at 960 px and 24 samples; opaque, it is 80 s.
  - **The stills of F and the takeoff's rest over the address are approved** (Robert, 2026-12-10), with the
    horizon on the move from E to F. The takeoff's rest has since gained GET IN TOUCH! above the
    address (#107) and is his to review again.
- **The cross-fades' render time (#89)** (Claude, 2026-12-10; the frames are for Robert to review).
  - **The cause** is the part-clear surfaces themselves, not two places seen through each other.
    Cycles runs a part-clear surface's whole material for every ray that crosses it, and again at
    every such surface a shadow ray crosses, only to let most of them through; a ray then goes on to
    the next surface and does the same. Solid, a path pays for one material at each bounce; part
    clear, for several, and the materials of #81 are heavy. Measured on frame 131 (workshop
    33% shown, apron 67%; 960 px, 64 samples, Blender 5.3.1 on an Apple M5, of which 43 s is
    preparing the scene and the lines): 303 s as it was; 66 s with both places held solid; 283 s
    with the workshop alone, 106 s with the apron alone; 181 s with every material a plain grey.
    Ruled out: the chipped edges and crevices, which trace rays inside the material (Bevel and
    Ambient Occlusion nodes; 281 s without them), and, in the issue, the relief, the motion blur
    and the drawn lines.
  - **The fix: a part-shown surface is all there or all clear to each ray** (`surroundings.fade()`).
    Each ray that meets the surface takes a random number of its own (white noise of where it hits)
    and finds the surface there if the number is under `shown`. A ray let through skips the
    material: Cycles jumps over the unused side of a Mix Shader whose factor is 0 or 1, as the
    times bear out. Over a
    pixel's samples it is the same picture, since a share `shown` of the rays stop at the surface
    either way; the cost is a little more noise before denoising. At 0 and at 1 the factor folds to
    a constant, so a place at rest renders as it did: frame 121, 59 s against 61 s, the same image
    (mean difference 0.01 of 255, the same as two renders of one build).
  - **Measured** (as above; old fade, new fade): frame 64, the blueprint to the workshop, 208 and
    89 s; 127, 251 and 113 s; 131, 303 and 126 s; 134, 351 and 102 s; 170, the apron to the runway,
    174 and 90 s. The frames' means agree within 0.2 of 255; 0.2 to 7% of pixels differ by more
    than 8 of 255, on fine detail (the roof trusses, the engines), where the two renders' noise was
    denoised differently. A frame at rest takes about 60 s, so a fade's frames still take up to
    twice that.
  - **Not done:** on shadow rays, a plain shader standing in for each opaque material would take
    frame 131 from 126 to 106 s with no change at all to the image (measured), but every material
    with clear parts of its own (the glass, the lettering, the chalk, the runway's paint) must be
    left out of it, and one missed would lose its clear shadow at rest too. Not worth that for 20 s
    a frame on some 32 frames. The build groups' fades (`aircraft.fading()`) are as they were: the
    issue is the places' materials.

## The engines, propellers and landing gear (#32)

Written by Claude for issue #32 (2026-12-08), from a design conversation with Robert; the choices
are Robert's where marked and Claude's calls otherwise. Status: **approved** (Robert, 2026-12-08).

- **The aim.** At E the camera faces the three engines from in front; D to E, E, and the loops at
  E and F show them running. E is the engines' close-up, as C is the flight deck's and D the skin's,
  so it sets how detailed they must be. Realism at the cameras comes first, as in #29 to #31.
- **What is in this issue:**
  - The three engines, nine-cylinder Pratt & Whitney Wasp radials, as on the 5-AT-B, with their
    mounts, exhaust collectors and pipes.
  - **A bare nose engine and ring-cowled wing engines** (Robert, 2026-12-08), as on San Diego's
    5-AT, N9637: the nose engine's cylinders, fins, rocker boxes and pushrods in the open; each wing
    engine inside a narrow ring cowl (a Townend ring) round its cylinder heads.
  - The two-blade propellers and their hubs: wooden, laminated (Robert's review, 2026-12-09, below;
    they were the metal Hamilton Standard type).
  - The wing engines' nacelles and the struts that hang them from the wing and brace them to the
    fuselage, with the engine gauges the Trimotor carries on its nacelle struts, read through the
    windscreen (#30 left them here).
  - **The main landing gear** (Robert, 2026-12-08): on the Trimotor the gear and the wing engines'
    mounting are one structure (the gear's legs and shock struts run up into the nacelles and their
    struts), and E sees it face-on, so it is built here with them, replacing the blockout legs and
    wheels. The tailwheel stays a blockout shape; it is seen only at a distance.
  - **The nose as an open engine bay** (Robert, 2026-12-08). #31 left the nose deck's faceting
    here; its builder had no good reference for the nose, and much of that sheet would not exist,
    since that is where the engine sits. Forward of the firewall the nose is an open bay until the
    engine drops into it: the firewall, the engine mount on it and what the real bay carries, seen
    at D. The nose deck is cut back to where the real one ends, and its sheet is rebuilt smooth
    over what is left. The sheet that closes round the back of the engine (its accessory cowling)
    comes with the engine at E.
- **Left for later:** the surroundings and the scene's light (#33); the brand on the nose (#34),
  which still meets the nose's exhaust staining as #31 left it, moved if the exhaust moves.
  For the detail passes after the first full rendered animation: the engines sliding into place
  not quite together, and starting one after another (Robert, 2026-12-08). This issue keeps them
  together, but the slide and the spin-up each take a per-engine offset, zero for now, so the
  pass only sets numbers; each engine still reaches idle before E, so the loops are unchanged.
- **How it is built.** A package, `blender/engines/`, as `blender/flight_deck/` and `blender/skin/`
  are: a shared module holding where everything goes (the thrust lines, the nacelles, the gear's
  joints) and the materials, written and reviewed first; then one module per part, which can be
  built in parallel and previewed on their own: `radial` (the Wasp, bare or in its ring cowl),
  `propeller` (the blades and hub), `nacelle` (the nacelles, their struts and gauges), `gear` (the
  legs, shock struts, axles, wheels, tyres and brakes) and `nose` (the open bay: the firewall, the nose
  engine's mount, and the nose deck cut back); with `preview.py` and tests, one file per module, as `blender/skin/` has. The
  gauges' faces are drawn by `scripts/instrument-faces.mjs`, as the panel's are. Shapes are fitted
  by eye to photographs of 5-ATs (Claude's call): N9637 for the engines' fit and the gear, NC9645
  and the Smithsonian's 5-AT-B for the bare Wasp, used for reference only and not kept in the
  repository.
- **Build groups** (Claude's call). The nacelles, their struts and gauges, the gear, the nose's bay
  and the three engine mounts are airframe: they are built at D, with the skin and the gear, as the
  gear is today (Robert, 2026-12-07), so each mount waits in place, as on the real aircraft before
  its engine is hung. Each engine, with its ring cowl or accessory cowling, exhausts and propeller,
  is the engines group: it slides down at E onto its mount, as now.
  This moves the nacelles from the engines group (#28) to the skin group, since the gear hangs
  from them.
- **Drawn and real.** A bare radial drawn by Freestyle would draw every fin. So, as the skin does
  (#31), the engines are in no line computation, and each is drawn by a stand-in in its place from
  A: its cylinders as plain cylinders, its crankcase, ring cowl and exhaust ring as plain shapes, its
  propeller's blades at rest, with clear faces (Claude's call). The stand-ins fade out as the
  engines land, as the drawn outlines do now. The nacelles, struts and gear are simple enough to be
  drawn by their own edges, and fade on the skin's schedule, but for the main tyres, whose cut
  relief is drawn by a plain stand-in since #103; their fasteners are left out of the lines layer,
  as #71's are.
- **The spinning propellers: real motion blur** (Robert, 2026-12-08, after a test loop at E). The
  painted discs (#26, #61) are retired. The real blades turn, and Cycles blurs them over a shutter,
  as a film camera does; nothing else blurs, so the moves, the cut after B and the stills stay sharp.
  - **The regression illusion.** At rest the blades turn 172.5° a frame, 690 rpm at 24 frames a
    second, a ground idle. A two-blade propeller looks the same every half turn, so each frame
    reads as the blades having moved back 7.5°: they seem to creep backwards half a turn a second.
    A 24-frame loop turns them 23 half-turns, so it repeats without a jump. All three engines turn
    alike, as the discs did (Robert, 2026-12-06, in the review of #61), each from its own angle:
    65° (nose), 165° (port) and 115° (starboard) from level, at least 50° apart by the half turn.
    The nose's is set so its blade is seen through the windscreen at C (`spin.STARTS`, #109;
    Claude's call).
  - **The shutter: 0.20 of a frame** (Robert, 2026-12-08), about 34° of smear at idle: a third
    longer than the test's short shutter (0.15), which Robert preferred, towards its long one (0.5),
    which a viewer with less aviation experience preferred. At 0.15 the blades read as blurred
    blades and the creep is plain; at 0.5 they spread so thin that a fixed glint is most of what
    shows.
  - **The spin-up.** Where the discs faded in today, the blades start from rest after the engines
    land and speed up to idle; as they pass through the speeds where the frame rate catches them
    they strobe, as on film. From then on they turn at idle speed through E, the move to F, F, the
    takeoff and the return (Claude's call: the same apparent speed everywhere, so no move jumps).
  - **How** (from the test): motion blur is on in the scene and off on every object but the
    blades and hubs; each frame's turn is keyed at the frame and at half the shutter either side,
    with linear interpolation, so the blur follows the turn exactly; and a part that appears on a
    frame is shown from half a frame before it, since Cycles drops the blur of an object hidden
    when the shutter opens.
- **The nose engine is full size** (Robert, 2026-12-08). The Wasp is about 1.31 m across; at the
  blockout's centre height its top cylinders stand about 0.2 m above the lowered nose deck, in
  front of the windscreen, as on N9637. This replaces the blockout's trimmed nose engine
  (`NOSE_ENGINE_Z`, `NOSE_ENGINE_R`, #30). The cylinder heads show through the windscreen at C, so
  C changes from the view accepted for #30 and is reviewed again.
- **Where things sit** (Claude's call). The gear's wheels, their size and the wing engines'
  thrust lines are fitted to the photographs; today's are blockout guesses (`WHEEL_R`, `ENGINE_X`,
  the wheels at y 0). If the fit moves the wheels, the attitude on the tailwheel (`PITCH`, also a
  guess) follows, and so does everything that hangs on it, in this PR: every camera's framing and
  the safe-box report, A's and B's extents and the dimension lines in `site/index.html`, the
  takeoff, and the wing's luggage bays and #31's exhaust staining where a nacelle moves.
- **The nose deck** (Claude's call), cut back, stays part of the flight deck's finished skin (#30)
  and keeps its schedule, built at C; the bay forward of it is airframe, at D.
- **Moves played backwards** (Claude's call). Going back from F to E plays the move from E to F in
  reverse, so for its second the blades creep forwards; going back from E to D runs the spin-up
  as a spin-down and gathers the starting smoke back into the exhausts (#116). Both are accepted,
  as the discs' were, rather than rendering each move again in reverse.
- **The loops** (#61) keep their shake, now of the real engines, and the still at E is the loop's
  first frame, which the Pause button and reduced motion show. The manifest is unchanged. From
  each engine's spin-up a heat haze bends the view behind it (#115). Its exhausts puff smoke as it
  starts, gone before E's still (#116).
- **Review.** Robert reviews stills of D, E and F; close-ups of the nose engine, a wing engine in
  its ring cowl, the gear and a nacelle strut's gauges; frames of the move from D to E; and the
  loops at E and F played in the page, before the PR. The safe-box report passes at every stop, and
  `--check-split` still passes.
- **Render time.** The test loop's frames took about 13 s each at 960 px with the blockout engines;
  the real engines and the blur are measured and given in the PR.
- **What the build settled** (Claude, 2026-12-09, for Robert's review of the stills):
  - **The wing engines' places** (Claude, 2026-12-08, fitted to the photographs): 1.05 m aft of the
    blockout's and 0.20 m lower, so the front struts stand nearly upright as in NC9645's side view
    and the City of Reno's three-quarter view: the mount faces at y 2.15, 5 cm ahead of the wing's
    leading edge, so each engine slides down past it with that margin (3.75 cm from the drawing's
    stand-in, 14 mm outside the skin); the thrust lines at z 2.10 and x ±4.3 (now ±3.10, see below), the cylinder heads
    about 0.3 m under the wing.
  - **The main gear**: 36 × 8 in tyres (`WHEEL_R` 0.46), as N9637's and NC9645's are; the axle at y
    1.95, about under the mount faces; the wheels at x ±4.42 (now ±3.22, see below), a little outboard of the shock struts.
    The axle is split, as the 5-AT's is: on each side a knuckle carries the axle, swung from the
    fuselage's lower longeron on a V of radius rods, with the oleo shock strut up to the nacelle's
    firewall frame and a leg up and aft to its rear frame. The attitude on the tailwheel (`PITCH`)
    is now computed, not guessed: the angle about the axle at which the blockout's tailwheel, kept
    where it was, touches the ground too, 11.02° (it was 10°, with the tailwheel 0.55 m off the
    ground). Every camera and the takeoff follow it. A's extent is unchanged; B's is 12 px shallower
    at the top and the bottom ([240, 392, 1200, 608], was [240, 380, 1200, 620]; now [240, 389,
    1200, 611], since the wooden propellers, below), and the dimension
    lines at B in `site/index.html` rise 12 px with its bottom. Since #103 the tyres' tread and
    sidewalls are cut into this outline, and each hub carries eight bolts.
  - **The nacelle gauges** (Claude, 2026-12-09): oil pressure and oil temperature, using the panel's
    existing kinds and faces rather than kinds of their own, so the faces script and its check cover
    them; side by side on a bracket on each nacelle's front inboard strut, 0.40 m up, each engine's
    aimed at the nearer seated pilot's eye, taken as 0.10 m ahead of the seat's back and 0.72 m
    above its cushion (`nacelle.pilot_eye()`); the check proves the line of sight for that eye.
  - **The nose's open bay**: the firewall, a steel sheet over the foremost frame; the nose
    engine's mount bolted through it; the oil tank across the top of the bay on two cradles, its
    lines and the fuel line from a strainer, the throttle and mixture rods and the ignition leads,
    each ending at a fitting just short of the mount face; all of it inside the accessory cowling
    once the engine lands. The frame and the firewall stand about 2.4 cm proud of the skin's open
    end; at E the cowling covers them.
  - **The nose deck** is rebuilt as a flat run from the head of each side into a rounded crown
    over its middle, narrowing aft to the windscreen's centre post (`NOSE_CROWN`, `NOSE_POST`),
    in `aircraft.nose_deck()` and `cockpit_section()`, so the drawn fuselage, the structure and
    the finished skin all follow it. It ends at the firewall.
  - **The engines**: each Wasp carries a slotted front cover over its nose case, as N9637's three
    do (Claude's call, for Robert to judge in the close-ups). Each wing engine's ring cowl is an
    airfoil 36% of its chord thick, clear of the rocker boxes by 3 cm. The exhaust collector's
    outlet on each wing engine is a stub that ends in the mount face, and the pipe aft along the
    nacelle is airframe, built at D: nothing of an engine may reach aft of its mount face, since it
    slides straight down onto it (so it was; the engines now come in from ahead, below). The nose engine's two side outlets reach aft past the firewall
    to y 3.60, outside the fuselage's sides.
  - **The slide and the spin-up.** Each engine comes down 5 m along the airframe's up, easing, over
    the first 60% of the move from D to E (`aircraft.SLIDE`), with an offset in frames of its own
    (`SLIDE_OFFSETS`, zero for now; the per-engine offsets for the slide and the spin-up are
    Robert's, 2026-12-08). The wing engines drop straight onto their mounts (so they did; they now
    come in as the nose engine does, below). The nose engine is hung
    as a real engine is (Claude, 2026-12-09), so its accessory cowling, a closed ring round the bay,
    passes through nothing: it comes down on its thrust line 0.6 m ahead of its mount
    (`SLIDE_AHEAD`), where its accessory cowling's back clears the nose deck, the firewall and the
    mount, and then moves straight aft onto the mount, easing, over the last 35% of its slide
    (`SLIDE_AFT`), landing on the same frame. The spin-up now starts where the engines land, 60% of
    the way (`spin.SPIN_UP`; the blockout's 55% started the blades turning two frames before they
    landed), and reaches idle at the move's last frame, so E's still and the loops are at idle. The
    build fails if an engine's slide offset would land it after its propeller starts to turn. Only
    the turn blurs: the aircraft and the engines are held still through each shutter, so the
    takeoff, the slide and the loops' shake happen between shutters.
  - **The slide's clearances** (`test_engines.py`; superseded on 2026-12-09 by Robert's ruling below
    that parts may pass through the airframe on the way in), at every frame before an engine lands: every
    engine clears the wing and its fairing, the nacelles' struts and braces and the nose deck by
    2 cm, and the nose engine everything in its bay (the firewall, the mount, the oil tank, the
    lines, leads and controls). Moving aft, the nose's accessory cowling sleeves over the
    firewall's edge and the oil tank, which it clears by 1.4 to 1.5 cm once landed, so there it is
    held to 1 cm, its real clearance. Nothing passes through anything.
  - **E's subject** for the safe box is the three engines and the discs their blades sweep, no
    longer the nacelles, which are the skin's.
  - **#31's exhaust staining** moves to where the exhausts now end: on the wing's underside behind
    the wing engines' pipes (from y 0.80, centred at x ±4.61, now ±3.41, see below), and on the nose's lower sides behind
    the nose engine's outlets (from y 3.60). `test_engines.py` checks the numbers against the
    built pipes.
  - **What the port nacelle hides at D** (a measurement, Claude, 2026-12-09): from camera D it hides
    75% of the lettering's area and none of the nose art's.
  - **`--check-split`** renders at 64 samples (Claude, 2026-12-08: at 16 the render noise alone
    failed its test of the whole image) and now compares the lines alone (Claude, 2026-12-09). Its
    test of the whole rendered images was flaky: the same build renders alike within a run (B twice,
    no pixel apart by more than 8/255; the whole and split builds 3), but one run in several had
    0.7% of B's pixels differ over the structure's shading, over its 0.1%, and passed when run
    again. The split belongs to the drawing, and Freestyle draws the lines alike from run to run, so
    the check now saves each render's lines (the lines layer's pass) and fails where a line pixel of
    one drawing has none of the other's within a pixel: 10 or more such stray pixels at either stop.
    A plain count of differing line pixels would not do, since splitting the mesh moves where the
    hidden lines' dashes start (about 330 pixels at A, all along the fuselage's sides); the ring at
    the split, left drawn on purpose, gives 29 stray pixels at A and 23 at B, against 1 and 0 for
    the real split. It tests the lines only: the rendered images' count is still printed, as a
    guide, so a seam in the shading would show there but not fail the check.
  - **Render times on Robert's machine (Apple M1 Max, Metal), with the lines composited:** stills at
    1280 px and 64 samples: 15 s at A, 88 s at B, 37 s at C, 67 s at D, 15 s at E, 12 s at F and
    11 s at the contact (4 min 27 s for all seven, with the build); close-ups at E (the nose
    engine 21 s, the ring-cowled engine 17 s, the propeller and hub sharp 10 s) and at D (the
    nacelle's gauges 27 s, from the pilot's seat 50 s, the gear 60 to 63 s, the nose's bay 55 to
    83 s; the stop's own still 63 to 65 s each time); frames at 960 px: the move from D to E 13 to
    67 s a frame (43 s on average, the slowest where the skin is most in view), the move from E to
    F 11 to 15 s, the engine loops 13.5 to 14.2 s a frame at E and 11.2 to 11.4 s at F; the page's
    set (the seven stills at 960, both moves and both loops, 133 WebP files) took 54 min.
    (Claude, 2026-12-09)
  - **Render times after Robert's review** (Claude, 2026-12-09), on the same machine, with the
    lines composited: stills at 1280 px and 64 samples: 18 s at A, 100 s at B, 53 s at C, 83 s at
    D, 21 s at E, 15 s at F and 13 s at the contact (326 s for all seven); close-ups 47 to 76 s
    each at E and 162 to 201 s at D; frames at 960 px and 64 samples: the move from D to E 14.7 to
    79 s a frame (49 s on average), the move from E to F 13.7 s on average, the engine loops
    12.9 s a frame on average at E and 9.6 s at F; the page's set took 58.7 min.
  - **The wing engines' place across, measured** (Claude, 2026-12-09, answering Robert's review
    below: the nacelles were too far outboard). On NC9645's photograph from ahead, with the Wasp's
    cylinder heads (1.31 m) as the scale at their own depth, the wing engines' centres are 6.17 m
    apart (x ±3.09) and the wheels' 6.36 m (±3.18, allowing for their being further from the
    camera); on N9637's, x ±2.80 with its propellers as 2.74 m across and about ±3.08 with its ring
    cowls as the scale (its propellers measure about 3.0 m against its engines, so `PROP_R` may be
    small: not changed here). `ENGINE_X` is now 3.10, give or take 0.15 (it was the blockout's
    4.3); the thrust lines' y and z are unchanged, and the wheels follow at x ±3.22. Everything
    fitted to the engines follows, by code: the nacelles, their struts to the spars' rib stations
    either side (now 2.73 and 3.64), the brace to the fuselage, the gauges (the pilots still see
    them), the exhaust pipes and the wing's staining behind them (now centred at x ±3.41), and the
    gear, whose radius rods to the fuselage are now 2.6 to 2.7 m long, not about 3.8. The luggage
    bays stay just outboard of the nacelles, now in the bay from 3.64 to 4.55, inside the centre
    section; the rear outboard strut ends under the bay's inboard rib, clear of its door. The
    propellers' tips clear the fuselage by 0.97 m and the nose propeller's disc by 0.36 m across
    (they are 1.9 m apart along y; now 0.87 m and 0.10 m, with the wooden propellers, below).
    The radius rods are as N9637's and NC9645's photographs show them: round tubes about 6 cm
    across (were 4.4 cm), three collars along each, tapering into rod ends, the fuselage's in a
    forked fitting bolted across. At D the port nacelle now hides 66% of
    the lettering's area (it hid 75%), still none of the nose art's. A's and B's extents are
    unchanged; E's subject sits in the safe box at [216, 346, 1224, 691] (now [216, 335, 1224,
    702], with the wooden propellers, below).
  - **How the gear takes the shake in the loops** (Claude, 2026-12-09, answering Robert's review
    below). The aircraft's root still shakes as before (`SHAKE`, `wobble()`), and `gear.absorb()`
    keys the gear against it at every loop frame: the knuckles, axles, wheels, brakes, tyres, the
    knuckles' bolts and the shock struts' pistons hang from an empty, `gear anchor`, under the
    attitude empty, keyed to move back by the shake, so they stay where they rest; the tyres give
    up to `SQUASH`, 3 mm, where the airframe is lowest in the loop and in proportion while it is
    below its rest (a shape key flattens the tread at the ground and bulges the sidewalls a
    little; nothing when it is up), and the anchor comes
    down by as much, so each tyre's lowest point stays on the ground and its centre moves only
    that much, straight down. The shock strut is now two objects: the cylinder, which turns about
    the nacelle's joint, and the piston, which turns about the knuckle, on the line between them,
    so the piston slides in and out by up to 20 mm. The leg and the two radius rods (now one object
    each) turn about their joints on the airframe and stretch along their length to stay on the
    knuckle, by at most 12.9 mm: as modelled, the V of rods and the leg make the knuckle a rigid
    tripod on the airframe, so no true linkage lets the oleo travel (on the real 5-AT something
    here must swing, perhaps the leg on the oleo's cylinder, which the photographs do not show).
    Each moving part hangs from a pivot empty, so its mesh and its noise are unchanged, and is held
    through each shutter (`spin.hold()`), so only the propellers blur. Outside the loops every gear
    part is exactly where it was. The tailwheel, a blockout shape, still moves with the airframe.
  - **Each loop starts from its still** (Claude, 2026-12-09, found while building the above; the
    ruling to fix it here is the coordinator's). The design has E's still as the loop's first
    frame, but it was not: the root crept forwards from frame 1 towards the takeoff's first key,
    22 mm by E, and the loops' shakes (the aircraft's and the camera's) were not zero on their
    first frames. The root now has a key at the origin at F, so the route up to F sits exactly
    there, and each shake is `loop_wobble()`, `wobble()` less its value at the loop's first frame,
    so each loop's first frame is its stop's still: the aircraft, the camera, the gear and the
    propellers (`test_gear.py`). The shakes' sizes are unchanged, but now measured from the still,
    so the airframe goes down further from it (19 mm at most) and the leg and radius rods stretch
    up to 12.9 mm; the stills at A to F move by up to the 22 mm they had crept.
  - **The shock struts' fairings** (Claude, 2026-12-09, from N9637's and NC9645's photographs): a
    streamlined fairing round each oleo's cylinder, 30 cm by 16 cm, nose forward, rounded in under
    the joint's eye and narrowing below the gland nut in a cone onto the piston, so about 23 cm of
    the polished piston shows below it, sliding.
  - **The gear's struts to the fuselage are faired, as on some Trimotors** (Robert, 2026-12-09).
    The fairings' shape is Claude's (Claude, 2026-12-09): a streamlined sheath round each radius
    rod, 17 cm by 8.2 cm (2.7 times the tube's diameter), nose forward, stopping 4 cm short of each
    rod end's taper so the rod ends and the forked fittings show; it is part of its rod, and turns
    and stretches with it in the loops.
  - **The wing nacelles' fronts and the exhaust pipes' ends, as they wait at D** (Claude,
    2026-12-09, answering Robert's review below). The fairing's front edge is now rolled inwards
    round a 5 mm wire, flush with the sheet's outside and the mount face, and riveted through the
    sheet to a front frame, an aluminium angle inside it (`nacelle_<side>_lip`). The firewall 0.45 m
    behind the mount face, where the mount's tubes stand, closes the fairing's front until the
    engine is hung (it was already there; it is now riveted round its edge), and through it pass,
    as in the nose's bay: the oil lines through bulkhead fittings over the tank, the fuel line from
    a strainer on the firewall, the throttle and mixture rods through bushes and the ignition leads
    through a grommet (`nacelle_<side>_lines`, `_controls`, `_leads`), each ending at a fitting
    4 cm behind the mount face inside the mount's ring, clear of its tubes, where the engine's back
    and the ring cowl's hide them at E. Each exhaust pipe is now a steel tube with a 2 mm wall,
    sooted inside (a material of its own, `exhaust soot`), its open end rolled over a bead, and a
    flange 14.4 cm across round its mouth, its face in the mount face, which the outlet stub lands
    on. Nothing of it stands ahead of the mount face, so the engine's way down stays clear.
  - **Engine parts may pass through the airframe during the drop-in; the scene does not simulate an
    engine install** (Robert, 2026-12-09). Only where the engines and their cowlings land is
    checked: from the landing frame on nothing clips (`test_engines.py`'s `test_landed_clear`,
    5 mm, but for what is meant to meet), and the clearances below are the landed ones.
  - **The accessory section behind each engine** (Claude, 2026-12-09, answering Robert's review
    below: the space between the nose engine and the firewall was only the mount's tubes). On the
    Wasp the mount ring bolts to the rear of the supercharger section, and aft of it, inside the
    mount's cage, are the rear accessory case and what it drives. Each of the three engines now
    carries it at its true size (`radial.accessories()`, `engine_<name>_accessories`, in the
    engines group, drawn until it lands by a plain drum): the case, necking in through the
    mount's lugs and ring and swelling to 0.44 m across, nearly the blower section's size, 12 cm
    deep, studded round its back; on its back, round the starter's drum in the middle (0.17 m
    across, its crank's jaw 0.305 m behind the mount face), the two magnetos high either side
    (45 degrees off the top, 0.12 m across), black, each with its distributor cap, three leads
    forward along it into the case and a ground terminal; the generator low on the port side
    (0.12 m), the fuel pump on the starboard and the oil pump at the top; and the carburettor under
    the case, 0.14 m wide and 0.22 m long, its air intake's screen facing down, with the throttle
    and mixture levers' bosses on its port side. The old magnetos on the forward crankcase are
    gone. The supercharger section's rear housing has a flat mounting flange in the mount face out
    to 0.228 m (`radial.MOUNT_FLANGE`, inside the ring's tube), which lies on the whole bare face
    of each of the mount's eight lugs (`nacelle.LUG_IN`, 0.17 m, to the tube), bolted through each,
    a nut ahead of it (`test_radial.py`'s `test_seats_on_lugs`; before, the case began at 0.20 m
    and chamfered away, so it touched the lugs only on a sliver). What passes through each
    firewall now ends beside or behind the accessory it serves (`radial.PORTS`, `radial.port()`):
    the oil lines behind the oil pump, the fuel line behind the fuel pump, the rods' ends by the
    carburettor's levers (in the nose straight from their bushes) and the ground leads by the
    magnetos (in the nose over them from a grommet 4 cm higher, 2.16); in the wing nacelles each
    turns out to its line 6 cm behind the accessories' back (`nacelle.TURN_BEHIND`, 8 cm ahead
    of the firewall) and runs forward to its fitting. Measured landed, surface to surface
    (`test_radial.py`): 1.4 to 1.5 cm to the mount's tubes, 1.8 cm to the lines' and leads'
    fittings, 2.2 to the rods' ends, 2.1 cm to the nose's firewall and 9.6 to its oil tank, 14
    cm to the nose's cowling; in the wing nacelles 14.3 cm to the firewall, 20 to the lip. The
    nose's cage is filled to within 2.1 cm of its firewall; the wing nacelles' are deeper (0.45 m),
    and the same engine leaves 14 cm before their firewalls, crossed by the oil and fuel lines,
    the rods and the leads.
  - **The engines' way in** (Claude, 2026-12-09; the controller's ruling; its look accepted by
    Robert). All three engines come in as the nose engine did, straight down to `SLIDE_AHEAD`
    (0.6 m for each) ahead of the mount, then aft along the thrust line onto it over the slide's
    last 35%, landing on the same frame (133, 23 frames into the move from D to E, where the
    spin-up starts; `test_engines.py`'s `test_landing_frame`).
  - **The cowlings round the mounts and accessory sections** (Robert's idea, 2026-12-09: the real
    aircraft had them, so they come down into place as the engines settle onto their mounts, two
    halves held open like gull-wing doors that swing shut; their shapes and timing are Claude's
    calls, 2026-12-09). Each engine's cowling is two halves, port and starboard, hinged along its
    top on the thrust line's vertical plane (`radial.cowl()`): the nose's is its accessory cowling,
    as before, from round the back of the cylinders to the fuselage's outline at the firewall;
    each wing engine's, new, from just behind its ring cowl's trailing edge, round its outside,
    closing smoothly onto the nacelle's rolled front lip at the mount face (2 mm off each), its
    bottom cut away round the exhaust outlet's stub, where it passes through; smooth Alclad, as
    the ring cowls, with seven hinge knuckles along the top, alternately on each half, and three
    latches each side along the bottom seam. The bays are open at D, as before. Each cowling comes
    down on its own, straight down 5 m over the whole of its engine's slide (`aircraft.slide()`
    with no `SLIDE_AHEAD`, the same offset), its halves held open 72 degrees about the hinge
    (`COWL_OPEN`), reaching its place on the frame its engine lands; then the halves swing shut
    over 10 frames (`COWL_CLOSE`, smootherstep, slow in and slow out), shut by frame 143 of the
    move's 148, so E's still and the loops show them shut. The nose's cowling arrives and shuts
    3 cm ahead of its place (`COWL_SEAT`) and then moves aft onto it over 2 frames, seated by 145:
    a top-hinged half's lower edge swings in across the bay as it shuts, and the nose's rim,
    which sleeves over the firewall's edge, passed through the firewall when it shut in place
    (found in review, 2026-12-09); shutting ahead, it clears the firewall by 8.8 mm at the least
    (6.4 mm seated, its sleeve). The wing engines' shut in place, clear. The build fails if an
    engine's offset would leave its cowling open at E, or the nose's not yet seated.
    **For Robert: this caps the per-engine offsets** (Claude, 2026-12-09). With today's timing
    (landing at 133 of the move's 110 to 148, 10 frames to shut, 2 to seat), the nose engine's
    offset can be at most 3 frames (seated by 133 + 3 + 10 + 2 = 148) and each wing engine's at
    most 5 (shut by 133 + 5 + 10 = 148); a later stagger pass that wants more shortens
    `COWL_CLOSE` or `COWL_SEAT_FRAMES`, or lands the engines earlier. (`test_engines.py`'s
    `test_cowl_offset_cap` checks that one frame past each cap fails the build.) The smoke (#116)
    adds a third limit: each spin-up offset can be at most 5 frames, so that engine's smoke still
    has 10 frames before E (`smoke.FRAMES`; `smoke.most_offset()`; `test_smoke.py`'s
    `test_too_late_an_offset_fails` checks that one frame past it fails the build) (Claude's call,
    2026-12-12, issue #116). Their place, and each hinge's angle, are held still through each
    shutter. `test_engines.py` checks they arrive open by 60 degrees or more, take 8 frames or
    more to shut, are shut by E with the halves meeting along the bottom seam within 3 mm, and
    meet the nacelle's lip or the fuselage's skin at the firewall within 5 mm; and
    `test_landed_clear` checks every engine part, the halves included, clears the airframe by 5
    mm at every frame from the landing to E and at every third frame of both loops, and that the
    halves never cross what they close onto, the nacelle and its lip or the skin at the firewall
    (Claude, 2026-12-09, after a review: only the bolted contacts, the crankcase's flange on the
    mount's lugs and a wing engine's exhaust stub in its pipe's flange, may touch).
  - **The wooden propellers** (the wood is Robert's, 2026-12-09, below; the details are Claude's,
    2026-12-09). Two-blade laminated fixed-pitch propellers, 3.0 m across (`PROP_R` 1.50, was
    1.37): measured on N9637's photograph from ahead against the nose engine's cylinder heads and
    the wing engines' front covers, allowing for the propellers being nearer the camera, 2.95 to
    3.15 m. Each blade is an airfoil, flat face behind and cambered back ahead, 0.19 m wide where
    the airfoil begins (0.42 m out), widest a little past halfway (0.255 m at 0.55 of the radius,
    against the metal blade's 0.225 at a third), rounding to the tip; 30% of its chord thick
    where the airfoil begins, thinning to 7.5% at the tip; with the metal blade's twist. The blades
    grow out of a round wooden boss 0.30 m across and 0.15 m thick, carved with them as one
    piece: each blade leaves the boss's edge in a concave fillet of 5 cm radius into a block as
    thick as the boss, which blends into the airfoil (`propeller.root_width()`). The grain is procedural (`materials.propeller()`, no image): planks
    19 mm thick stacked along the thrust line, so each glue line is the contour where a plane
    across the thrust line cuts the carved blade; mahogany with every other plank a darker
    walnut, each plank's tone its own, a long grain along the blade and fine pores, under a clear
    varnish coat a little uneven. A brass sheath runs along each leading edge from 0.45 of the
    radius, 2 to 3.2 cm back over each face, and over the whole tip from 0.88, with rows of small
    screw heads inside its edge (from the mesh's `span` and `edge` attributes, in the same
    material, so there is still one blades object). The tips are not painted: the period's wooden
    propellers were varnished, the bright brass marking the tips. The hub is steel: a flange plate
    behind the boss and a face plate in front, six bolts through both with their heads behind and
    nuts and washers in front, and the retaining nut on the shaft. Clearances at E: the tips pass
    the ground by 1.01 m at their lowest (nose) and 0.80 m (wing engines); the wing propellers'
    discs pass the nose's flight deck skin by 0.87 m and the wing by 0.86 m, the nearest thing to
    them being the tyres, 0.56 m; the nose propeller's nearest is the nose's skin, 1.16 m; and the
    wing propellers' discs clear the nose propeller's by 0.10 m across (it was 0.36 m; they are
    1.90 m apart along y). The camera at E, which fits the propellers' discs, widens a little.
- **Robert's review of the stills and loops** (Robert, 2026-12-09):
  - **The propellers are wood,** with the grain showing, not bare metal: a laminated wooden
    propeller in place of the metal Hamilton Standard type, so its shape and hub change with it.
    The grain is a procedural material, a simulation of wood, not a drawing.
  - **Accepted as they are:** the nacelle hiding most of the lettering's area at D; C with the
    nose engine's heads in the windscreen; the slotted front covers; the ring cowls' section; the
    nose engine's way in, down ahead of the nose and aft onto its mount, with its 1 cm sleeve.
  - **To check and fix:**
    - Whether the wing engines are too far outboard: the gear's struts to the fuselage look
      weirdly long. If the photographs put them further in, they move in, and everything fitted to
      them with them; if they are right, the struts to the fuselage get more detail and heft.
    - The space between the nose engine and the firewall is only the mount's tubes once the
      engine lands. Real engines fill it: the Wasp's rear sections and what is fitted there.
    - The wing nacelles end at the front in a thin edge, close to camera D, which needs a reason
      to be so: the nacelle's front, as it is before its engine is hung.
    - The wing engines' exhaust pipes under the nacelles have no inside surface, which shows at D.
    - **In the loops the gear absorbs the shake** (Robert, 2026-12-09): the tyres stay on the
      ground and the airframe moves on them, the oleo struts sliding in and out and the tyres
      giving a little, instead of the whole aircraft, gear and all, moving up and down.
  - **Rolling wheels in the takeoff are not needed** (Robert, 2026-12-09): they can't be seen
    from the takeoff's angle.

## The mark (#34)

Written by Claude for issue #34 (2026-12-11); the choices are Robert's where marked and Claude's
calls otherwise. Status: **approved** from the stills at D and E (Robert, 2026-12-11). The drawings
are in
`scripts/instrument-faces.mjs`, the paint in `blender/skin/materials.py` and
`blender/surroundings/`.

- **What it is** (Robert, 2026-12-11). The issue was "place the nose art: the wordmark, on the
  nose". Robert widened it: the mark is a goose with the name, and it goes on the aircraft's nose
  and on the hangar's front, above the doors. He gave the goose: Andy Wilson's silhouette of a
  Canada goose in flight, from PhyloPic, released CC0. It is a person's drawing, so it is within
  the rule on AI art, and CC0 asks for no credit. The published vector file is
  `blender/brand/goose.svg`, unchanged, with its source in `blender/brand/SOURCE.md`.
- **How it was chosen.** The typeface was settled (#18: Josefin Sans SemiBold). Robert said the
  name's lettering (its case and whether it is one word), its colours, any text effect and its
  shape were open. Claude set options in `design/mark-options.html`: the same goose and typeface
  with each of those switched, shown to scale on the nose and on the gable. Claude drew nothing:
  the goose is scaled, placed and mirrored, the letters are the typeface's, and the effects are
  made from their outlines.
- **The mark** (Robert, 2026-12-11, from the sheet):
  - TIN GEESE, in capitals, two words, openly spaced (0.06 em between letters).
  - The name and the goose in the band's blue, `#1c3f7d`.
  - A block shade in yellow, the page's `--pencil`, `#f5d76e`: the same shapes again, stepped down
    and to the right by 12% of a capital's height.
  - On the nose, the goose ahead of the name on one line, 2.25 capitals high, its foot on the
    baseline.
  - On the hangar, the goose between the two words, along the roof's curve.
- **On the nose** (Claude's calls, which Robert approved from the stills at D, 2026-12-11):
  - It is paint in the skin's material, projected along x like the registration, so it follows the
    corrugation. It is 1.8 m long and 0.356 m high in its image, with capitals 13 cm high, centred
    at y 2.76 and z 1.94: from just behind the firewall aft, under the windscreen and the side
    window, below the band.
  - It is on both sides. The starboard side has its own image with the goose mirrored at the
    name's other end, so the goose flies forward ahead of the name on both.
  - **The long lettering below the cabin windows is dropped.** #31 kept an area there for "Tin
    Geese" and a smaller one on the nose for the nose art. Robert put the name on the nose with the
    goose, and at D the port nacelle hides two-thirds of the long area. Both placeholder areas are
    gone; one object, `nose mark`, frames the mark for D's safe box and does not render.
  - **At D the goose is clear and the name is not.** The port engine is still drawn in lines at D,
    and from the camera its lines cross the name. The name's last letter stops short of the
    nacelle's front. A mark clear of the lines would be about 0.8 m long, with capitals of 6 cm.
  - The nose's exhaust staining (#31, #32) lies over the paint, at 70% of its strength on the
    metal.
- **On the hangar** (Robert, 2026-12-11: on the gable, arched along the roof, as on the sheet):
  - It is signwriter's paint in the north gable's cladding (`common.corrugated()`'s `sign`), under
    the sheets' own weathering, so it chalks, dirties, rusts and fails with the wall.
  - The name's baseline is an arc of 60.12 m radius about the roof's own centre, so it runs
    parallel to the roof, 2.68 m under it. Capitals are 0.99 m high; the mark is 12.9 m long and
    2.6 m high, its top 0.45 m under the roof's edge at the crown.
  - **At E the frame cuts it.** E's frame ends about 3 m above the door girder, so it cuts the
    goose's wing, and the widest screens, which crop to the safe box, show none of the gable at
    rest. The mark is whole on the moves into and out of E. Two of the lamps over the doors stand
    in front of the N and the G. Robert saw this in the still, beside a lower placing and one
    straight on the door girder, and chose the gable as it is.
- **One source for the sizes.** Each image's width and height, and the hangar's capital height,
  radius and baseline, are in `blender/flight_deck/instruments.json` (`mark_nose`,
  `mark_nose_starboard`, `mark_hangar`), which the faces script draws from and Blender places by.
- **Checks.** `npm run check:faces` checks that every goose in the drawings is the published
  outline, that the only words are TIN GEESE in Josefin Sans SemiBold, the two colours, that the
  script's measures of the typeface and the goose are the browser's, and that each image renders
  whole with the goose at the right end. `blender/skin/test_livery.py` checks the mark's place on
  the nose and that each side reads left to right; `blender/surroundings/test_surroundings.py`
  checks that the mark's paint, read from its mask, lies on the gable under the roof's edge.
- **Not in this issue.** The page: the title block keeps the wordmark alone.

## The render pipeline (#35)

Written by Claude for issue #35 (2026-12-11); the choices are Robert's where marked and Claude's
calls otherwise. Status: **design approved** (Robert, 2026-12-11); the review's sweep is rendered,
encoded both ways and measured (2026-12-11), and the frames are AVIF (Robert, 2026-12-11).

- **What #35 does, and what it leaves to #38** (Robert, 2026-12-11). #35 builds the pipeline and
  runs the whole of it once, on the full sweep at a smaller resolution: every still, every move and
  both engine loops, rendered, encoded, listed in a manifest, measured and played in the page.
  Robert reviews that sweep, his first since much of the geometry was finished, and opens a
  follow-up issue for what he finds. The production render at full resolution is #38's, run with
  the same commands.
- **Approaches.**
  - *Render each tier on its own*, as `--frames` does now for its one tier of each kind. Every
    frame would be rendered two or three times. Set aside.
  - *Render once and scale down* (chosen). A still or a loop frame is rendered once at the widest
    still tier and a move frame once at the widest move tier, and the narrower tiers are scaled
    from those. It roughly halves the render, and a scaled-down frame is cleaner than one rendered
    small. The line widths already follow the frame's height (`line_scale()`), so they keep their
    proportion.
  - *Blender writes the WebP files itself*, as now. It cannot write AVIF or scale a frame to
    another tier, and a change of quality would mean rendering again. Set aside for lossless
    masters and a separate encoder.
- **Step 1: render the masters.** `npm run blockout -- --frames` no longer writes WebP and a
  manifest. It writes lossless masters, 16-bit PNG, into `OUT/masters/`:
  `stills/<stop>.png`, `moves/<name>/<nnn>.png` and `loops/<stop>/<nnn>.png`, the stills and loops
  at `--width` and the moves at `--move-width`.
  - `sequence.json` beside them says what the set is: the frame's shape, the two widths, the
    stops, each move (from, to, name, frames, milliseconds) and each loop, and the samples, lines
    mode and git commit it was rendered with.
  - `render-log.jsonl` gets a line for every frame rendered: what it is, its width, how many
    seconds it took and on which machine. #38 plans its render from it.
  - A frame is written under a temporary name and renamed when it is whole, so a render that is
    stopped leaves no half-written master.
  - `--resume` skips every frame whose master is already there, to carry on a render that
    stopped. Without it every frame asked for is rendered again, as now, so a change to the model
    never leaves old frames in a set unnoticed.
  - `--stops`, `--moves` and `--loops` still choose what is rendered.
  - With `--frames` the stops' stills are masters, so the plain `OUT/stills/` are not rendered as
    well: at B in `single` that would be nine minutes twice.
- **Step 2: encode.** `npm run frames:encode` (`scripts/encode-frames.mjs`) reads `OUT/masters/`
  and writes `OUT/frames/`, the folder the page's frame player reads and #36 uploads: every tier
  of every frame, and `manifest.json` in the format of "Frame player and manifest".
  - The tiers are the ones in Frame format that are no wider than the masters, so full-size
    masters give all five and the review's smaller masters give one of each kind.
  - It uses `sharp`, a new development dependency, to scale (Lanczos) and to encode WebP or AVIF
    (`--format`). Nothing else on this machine or in the project can write AVIF. The page still
    has no dependencies.
  - The quality settings are constants at the top of the script, one for stills and loops and one
    for move frames in each format, since move frames are seen in motion.
  - `--to DIR` writes somewhere other than `OUT/frames/`, to keep two formats side by side.
  - It stops with a list if any master the sequence names is missing or the wrong size, so a
    manifest is never written for a set with holes. `--allow-missing` writes it anyway, to look at
    part of a sweep in the page.
  - It encodes only what is missing or older than its master, so it can be run again cheaply.
- **Step 3: measure.** The encoder ends by measuring what it wrote: the files and bytes of each
  tier's stills, moves and loops, and what a visit downloads on a small, a medium and a large
  screen and with reduced motion (stills only). It prints the table and writes it to
  `sizes.json` in the frames folder, so each version in the bucket carries its own.
  `npm run frames:encode -- --measure` measures a folder again without encoding.
- **WebP or AVIF: AVIF** (Robert, 2026-12-11, on Claude's recommendation). It is what
  `npm run frames:encode` writes unless told `--format webp`, at the quality settings measured
  here. The review's masters were encoded both ways, and the stills were also rendered once at
  2560 px so the choice was judged at full size. The manifest's paths carry the extension, so
  the page code is the same either way. What Claude measured (2026-12-11), at the script's
  quality settings (WebP 90 for stills and loops and 82
  for moves; AVIF 68 and 58):

  | | WebP | AVIF |
  |---|---|---|
  | The review's sweep, 356 frames at 1280 and 960 px | 18.3 MB | 12.3 MB |
  | Its stills alone, a visit with reduced motion | 0.6 MB | 0.4 MB |
  | The seven stills at 2560 px | 2.4 MB | 1.5 MB |
  | Closeness to the master (PSNR), stills at 2560 px | 41 to 48 dB | 41 to 51 dB |
  | Closeness to the master, the review's move frames | 36 to 42 dB | 36 to 43 dB |
  | Encoding the review's sweep on the laptop | 17 s | 3 min 43 s |

  - *Size.* AVIF is a third smaller at the same closeness to the masters, at both sizes (the
    stills at D and E are the ones rendered again after the two fixes below).
  - *Look.* In crops of master, WebP and AVIF side by side at twice their size (the lines at B,
    the corrugation and the lettering at D, the runway at F), Claude could not tell the two
    apart. Both soften the finest texture a little.
  - *Playing.* With every frame loaded first, each format drew every frame of every move and
    both loops in Chromium, Firefox and WebKit, each move within 16 ms of its length. One frame
    in all was late, by 20 ms (WebKit, AVIF, the first move). Fetching and decoding the whole
    sweep took 0.4 to 1.1 s in either format. All of this is headless on the laptop: it says
    nothing of a phone or an old computer.
  - *Browsers.* WebP is in every browser since 2020. AVIF is in Chrome since 2020, Firefox since
    2021 and Safari since 16 (2022); an older browser would show the text with an empty scene
    box. The player has no second format to fall back on; one would need a second set of frames
    and a change to the page.
  - *The production sizes will be larger than the review's*, in either format. A tier scaled
    down from a 2560 px master holds more detail than the same tier rendered small: the stills
    at C, F and the contact stop are 10 to 45% larger at 1280 px that way. And a 2560 px still
    is about three and a half times its 1280 px one. From those, a rough guess for #38, to be
    measured there: a visit on the largest screens (stills and loops at 2560, moves at 1440) is
    50 to 60 MB in WebP and about 40 MB in AVIF; on the smallest, about 24 MB and 16 MB. The
    choice of bucket (item 10, above) expected 15 to 40 MB a visit.
  - *Claude's recommendation was AVIF*, for the third it saves on every visit at no cost Claude
    could measure in look or in playing; its costs are the slower encode, which is minutes, and
    the browsers before 2022.
- **What the stills at 2560 px showed** (2026-12-11). Two were wrong, which Robert noticed; both
  are right at the review's size, so the review's sweep is not affected. Each was rendered again
  from a saved build with one setting changed, to find the cause, and both are fixed in this PR
  (Robert, 2026-12-11), each with a test; rendered again through the pipeline at 2560 px, the
  still at D is denoised and the still at E has its apron.
  - *The still at D was not denoised.* Cycles renders a frame larger than its tile size, 2048 px,
    in tiles. From the body's first frame, late in the push in (#108; since #109 from the flight
    deck's glazing's, route 44), until the engines land, `single` renders two view layers, and the
    lines layer has denoising off; a tiled frame with both layers comes out with the scene's layer
    not denoised either. With the tile size set above the frame the same frame is denoised, and so
    is one 2048 px wide; turning `use_auto_tile` off did not help. The stills at C and F, one layer
    each, were denoised at 2560 px as they were. (Since #108 C is two layers in `single` too, and
    since #109 everything from route 44; `TILE` covers it.) It would have spoilt every full-size
    frame from the move into D to the engines' landing in #38's render. The fix: the tile size is
    8192 px (`TILE`, set in `reset()`), and the script refuses a wider frame.
  - *The still at E had no ground.* The apron's relief was cut to faces one pixel across
    (`common.adaptive()`), so a frame twice as wide asked for four times the faces, and at 2560
    px the apron was left out of the render with no error. The same build used 27 GB at its
    peak on the laptop's 24 GB. The fix (Claude's proposal): the relief is cut a pixel across in
    a frame up to 1280 px wide, as before, and to the same faces in a wider one, so two pixels
    across at 2560 px (`common.dice()`, called whenever the frame's width is set). At 2560 px
    the relief is then no finer than the review's, which Robert has seen; finer relief at full
    size would need a machine with more memory, and is #38's to weigh.
- **Two machines** (Robert, 2026-12-11: an M1 Mac Studio on the same network can share the
  render). A masters folder is made of independent files, so two machines can each render part
  of one set.
  - Claude does not reach the Studio from here. Robert runs the commands on it, or a second
    Claude session there does (Robert, 2026-12-11).
  - The work is split by whole moves and loops, with `--moves` and `--loops` on each machine, so
    no move's frames alternate between two GPUs, which may denoise a little differently. A loop
    is rendered on the machine that renders its stop's still, since it stops on that still.
  - Each machine renders into its own folder at the same commit and with the same options, and
    the Studio's `masters/` are copied into this machine's before encoding; the encoder then
    checks that the set is whole. One still is rendered on both and compared, to know how far
    the two machines differ.
  - Sharing one folder over the network, each machine claiming frames as they come free, was
    weighed and left: it needs a shared folder set up between the machines, and splitting by
    moves needs nothing.
  - **How it went** (2026-12-11). The laptop (Apple M5) rendered every still, `drawing-structure`,
    `skin-engines`, `engines-complete`, `takeoff`, `return` and the loop at F, 258 masters; the
    Studio (M1 Max) rendered the stills at E and F again, `structure-systems`, `systems-skin` and
    the loop at E, 100 masters. The split was changed twice while they ran, by stopping a machine
    and starting it again with `--resume` and other `--moves`; the two sessions agreed each
    change in comments on issue #35. `skin-engines` went back to the laptop so that it, not the
    Studio, would finish last (Robert, 2026-12-11).
  - **The two machines' stills at E and F match**: 88% of the 16-bit values are identical and no
    value differs by more than 0.1% of the range, so frames from the two can be mixed, even
    within a move. They do not match everywhere, though: see the gear's axle, below.
  - **The gear's axle differs between the machines** (Robert noticed, 2026-12-11; Claude's
    diagnosis, not proven). The Studio's last frames of `systems-skin` show a black dot at the
    centre of the main wheel's hub; the laptop's still at D and its `skin-engines`, from nearly
    the same view, do not. Nothing in the timeline changes there that could do it: at the move's
    last frame the skin group is 99% built and its lines 1% drawn. The cause is most likely in
    `engines/gear.py`'s `axle()`: the axle's end face lies in the same plane as the nut's outer
    face (both `0.135` out from the knuckle), and the dot is the size of the axle's end. Two faces
    in one plane shadow each other differently in each ray tracer, and the M5 traces rays in
    hardware where the M1 Max does not. No frame that shows the hub was rendered on both
    machines, so it is not proven; one frame rendered on both would prove it. Fixed in #103
    (Claude's call, 2026-12-11): the nut now sits on a washer, each let 2 mm into what it sits on,
    and the axle ends 5 mm inside the nut's outer face, so no two flat faces along the axle share
    a plane (`test_gear.py`, `test_no_caps_share_a_plane`). It is proved only when a frame of the
    hub rendered on the Studio, the still at D or `systems-skin` file 035, shows no dot.
- **The review's render** (Claude's calls unless marked). The whole sweep, smaller (Robert,
  2026-12-11): stills and loops at 1280 px and moves at 960 px, the small tiers, at 64 samples.
  - **Its lines mode: `single`** (Robert, 2026-12-11, on Claude's proposal). It is the mode #38 will
    use, and its switch to two layers from late in the push in (#108) has never been run across a
    whole sweep, so the review is the place to find out whether it holds. It costs time: Freestyle's
    share does not shrink with the frame.
  - **Timed on this machine before it** (Apple M5, 10 GPU cores; Claude, 2026-12-11), stills at
    960 px and 64 samples: composited, B takes 58 s, C 25 s and D 62 s; in `single`, B takes
    9 min, C 31 s and D 89 s. Claude guessed from those that the sweep would take about 9 hours
    in `single` on this machine alone, nearly all of it in the first two moves. The total was
    near; where the time went was not.
  - **What it took** (2026-12-11, from each machine's `render-log.jsonl`): 7.6 hours of rendering
    in all, done in a little over four hours with the two machines sharing it.

    | Part | Frames | Machine | Seconds a frame | Minutes |
    |---|---|---|---|---|
    | Stills | 7 | laptop | 17 (A) to 677 (B) | 19 |
    | `drawing-structure` | 31 | laptop | 56 | 29 |
    | `structure-systems` | 39 | Studio | 132 | 86 |
    | `systems-skin` | 35 | Studio | 143 | 83 |
    | `skin-engines` | 39 | laptop | 87 | 57 |
    | `engines-complete` | 39 | laptop | 56 | 36 |
    | `takeoff` | 71 | laptop | 40 | 47 |
    | `return` | 47 | laptop | 42 | 33 |
    | Loop at E | 24 | Studio | 95 | 38 |
    | Loop at F | 24 | laptop | 63 | 25 |

    The still at B is the one slow frame, eleven minutes: the hidden lines of the whole
    structure. The move from A to B is not slow, since the structure fades in over its second
    half. The two moves through the workshop, C and D's, are the slowest a frame. The laptop's
    times include other work it was doing (the Blender tests during the stills, the encoder
    during the end of `skin-engines`), and the one frame both machines rendered alike, the still
    at E, took 84 s on the laptop and 97 s on the Studio, so the two are about as fast.
  - **Stopped and resumed**, as the Checks below ask: each machine's render was stopped and
    carried on with `--resume` at least twice, and neither left a half-written master or
    rendered a finished frame again.
- **Checks.** `scripts/encode-frames.test.mjs`, run by `npm run check`, makes a small set of
  masters and checks the tiers chosen, each frame's size, the manifest against the format the
  player reads, the stop on a missing master and the measured sizes. The change to
  `aircraft.py` has no automated check, as before: it is checked by the review's render, stopped
  and resumed once on purpose.
- **What replaces what.** `--frames` keeps its name and now takes two commands to reach the
  page: `npm run blockout -- --frames`, then `npm run frames:encode`. `CLAUDE.md` says so in the
  same PR.

## Render nits and changes (#100)

Written by Claude for issue #100 (2026-12-11); the choices are Robert's where marked and Claude's
proposals otherwise. Status: **proposal**, but for the split, which is decided. Each part below
is a design to be built and shown to Robert; its PR replaces "Proposed" with what was built and
what he chose.

Robert reviewed #35's sweep and wrote 34 notes in #100, stop by stop. Unless a note says
otherwise it is a defect to fix. Claude read every note against the code and the review's frames
before any work (2026-12-11); the findings below are from that reading. Where one is computed and
not yet seen in a render, it says so.

- **The split** (Robert, 2026-12-11). The notes are grouped into eighteen sub-issues of #100,
  #101 to #118, with one PR each. #100 stays open as their umbrella and closes when the last one
  merges. #38, the production render, waits for all of them.
- **Order.** The parts meet in `blender/aircraft.py`, so they merge in three waves.
  - *First, needing no choice from Robert:* #101 to #107.
  - *Then:* #108, #109 and #110 in that order, since each builds on the one before; #111 after
    #109; #115.
  - *Last:* #112, whose strength Claude picks (Robert, 2026-12-12, issue #100); then, after
    Robert has chosen from stills, #113, then #114; #116; #117; and #118 last of all, since depth
    of field is judged on the final paths, skin and haze; it was built stacked on #109 before
    #110, #111, #113, #114 and #116 had merged (Robert, 2026-12-12: no waiting for merges).
- **Stills before renders.** A part whose look is Robert's to choose is shown as bracketed stills,
  two or three strengths side by side, and its PR opens once he has chosen. The skin's finish
  (#112), the haze (#115), the light at C (#110) and the depth of field (#118) are the exceptions:
  Claude picks one strength, the finish's and the light's shown beside the review's stills, the
  haze's in test loops and the depth of field's beside the base's stills with the apertures tried,
  the PR opens with it, and Robert adjusts it in a later issue if it lacks the effect he wants
  (Robert, 2026-12-12, issues #100 and #115; for #118, Robert, 2026-12-13). A part that changes a
  move is shown as that move played in the page at a small size. When all eighteen are merged,
  the sweep is rendered again for a second review, at the review's size; that render is #100's
  own, and #38's follows it.
- **What is Robert's to choose,** each from stills: the ailerons' span and chord (#106);
  the wing number's size, and whether it is also under the port wing (#114); whether the smoke
  stays (#116); the depth of field at C, D and E, which Claude picked and he approved (#118,
  Robert, 2026-12-13). If a retimed move still reads as rushed, lengthening it is his too: he
  accepted the frame counts on 2026-12-06, and no part of #100 changes one.
- **Decisions of his that #100 reopens,** each by his own note: the pen on the sill (2026-12-07,
  #101); the field markers as leant boards (2026-12-10, #102); the runway carrying the address
  alone (2026-12-09, #107); the rest of the skin still lines at C (the brief's stops table,
  #108); F reading as one calm bare aluminium (2026-12-08, #112); the registration as the only
  lettering outside (2026-12-08, #114).
- **Seen in the frames, not in his list.** A black wedge on two frames of the push in, where the
  near clip cuts the sill longeron as the camera enters the cabin: fixed with #104, as its own
  commits. On the push in the near clip plane is a hundredth of the distance to what the camera
  looks at, not three hundredths; every other frame keeps three hundredths (Claude's call). The
  stores' crate battens do not turn with their crates: fixed with #102. Left alone unless he
  asks: each gear knuckle reads as a plain block from the front at E; three far workshop lamps
  also enter the frame late on the move from D to E.
- **One stale statement found.** The plan and the code say the skin is clear from inside. It has
  not been since #31: every skin is a sheet with thickness, so a built skin is opaque metal from
  inside and blocks light. #108 corrects the text where it changes the behaviour.

### Flight deck fixes (#101)

Built. The windscreen's centre post is drawn at A, B and the push in; the frames at the side
windows stop under the sill ledges and at the head rails; the pen is gone. Robert's three notes
(issue #100, 2026-12-11) asked for these; the stills and frames are rendered for his review.

- **The centre post is drawn** (Robert, 2026-12-11, issue #100: "either as structure or line";
  drawn rather than structure is Claude's call). The drawn fuselage had the windscreen's centre
  crease as an edge with no faces, which Freestyle does not draw, so the two panes read as one
  opening at A, B and the push in. `fuselage_mesh()` adds a strip of each pane beside the
  crease, in the whole mesh and the split one alike. As structure it would stand alone at B
  between the nose deck and the header, neither of which is structure.
- **The strip's width** (Claude's call). Each side is as wide along its pane as the outside
  angle's flange (`CENTRE_ANGLE`, 34 mm), so the drawing has the outline the finished windscreen
  has there; the first proposal was 25 mm, half the post's inside width. Its ends lie along the
  nose deck's and the header's borders and are edge marks, so those lines are drawn once. It
  fades out with the drawn forward fuselage as the real post fades in.
- **The frames stop under the sill ledges and at the head rails** (Robert, 2026-12-11, issue
  #100). Every frame is lengthened 6 mm at each open end (`FRAME_EXTEND`). Since #76 raised the
  sills, that put the ends of the frames at the side windows 3 to 5 mm above the ledges' top, and
  their upper pieces 7 to 9 mm below the head rails.
- **How they stop** (Claude's call). Each such end is taken back along its frame's line, so the
  end face clears the ledge's underside and the rail's foot by 1 mm (`window_end()`), rather
  than every frame being shortened by a fixed length. Only those ends change; the rings, gussets
  and clips do not.
- **The sill longerons drop** by half the ledge's thickness (Claude's call), so their leaning
  upper corner, up to 5 mm proud before, is under the ledge's top.
- **The pen is deleted** (Robert, 2026-12-11, issue #100), with the ledge helper, the lacquer and
  the corner post's line in `layout.py` (`CORNER_POST`), which only it used (Claude's call). It
  was Robert's choice of 2026-12-07 (The flight deck, #30), withdrawn by his note.
- **A test file for the flight deck** (Claude's call): `blender/flight_deck/test_flight_deck.py`
  checks the drawn post, and the frames and sill longerons against the ledges and head rails.

### Surroundings: the lamp, the hangar's wall, the kerbs, the equipment (#102)

Built. Robert saw stills of E and F, a kerb close up and the lamp's frame of D to E, and
accepted the equipment's layout and the kerbs' finish as built (Robert, 2026-12-12). The details
are in Finishing the surroundings (#78), under issues 3, 4 and 5.

- **The lamp above the port engine** (Robert, 2026-12-11: not rendered, its light kept). It is the
  workshop's nearest pendant to the camera on the move from D to E. Its rod, shade and bulb are
  hidden from the camera only (`workshop.UNSEEN`); every other ray still meets them, so its light,
  its shade's shadow and its shine in the metal stay (Claude's call). The three far workshop lamps
  that also enter late on that move are still seen (Claude's call).
- **The hangar's back wall** (Robert, 2026-12-11). The roof sheet is built 5 cm above the arch and
  the end cladding stopped at the arch, so sky showed through the slit. Both end walls' cladding
  now runs 3 cm up through the sheet (Claude's call: the fix and the 3 cm).
- **Kerbs** (Robert, 2026-12-11: rounded ends). The field markers were pairs of whitewashed boards
  leant together, open at the ends (Robert, 2026-12-10). They are now solid concrete kerbs,
  arched across the top with a quarter dome at each end, in the boards' places, and the grass is
  kept from growing through them (Claude's call: the solid kerb and its section). Their finish is
  a weathered whitewash, worn through to grey concrete in patches, with runs, lichen and a dirty
  foot (Claude's call, after a review found the first clean white read as plastic; Robert kept
  it, 2026-12-12).
- **The equipment** (Robert, 2026-12-11: not in rows, not square to each other). The apron's
  pieces and the hangar's work are placed from tables (`ground_equipment.py`'s constants,
  `hangar_work.PLACES`) at their own depths and angles, none within 10 degrees of square to the
  camera or the doors, and no two within 4 degrees of parallel or square. The oil and fuel stains
  move with their pieces, and the stores' crate battens now turn with their crates (Claude's
  calls).
  - The apron's pieces all stand outboard of the propellers' discs in E's frame, so none is seen
    through the blades' blur (Claude's call, after a review found a drum and the oil cart behind
    the discs).
  - From E's height every piece's feet fall on about one line however deep it stands, so the
    hangar's work is varied in height: the two stagings stand in the frame's margins and rise past
    the wing, and the stores' crates are stacked up to the wing's edge (Claude's call). The low
    work still sits in one strip under the wing; Robert accepted it as built (2026-12-12).
- **Tests** (`blender/surroundings/test_surroundings.py`): the lamp unseen by the camera and seen
  by every other ray, the end walls meeting the roof with no ray escaping, every kerb closed and
  round with no grass rooted under it, nothing in a row, the stains with their pieces, the battens
  on their crates, the apron's pieces clear of the discs and the hangar's work rising out of its
  band. The kerbs' whitewash has no test of its own: it is judged from the stills.
- **To render again in the next sweep:** the move from D to E, the still and loop at E, the moves
  into and out of E (the apron and hangar), the still and loop at F, the takeoff and the contact
  stop (the kerbs).

### Tyres, hub bolts and the axle (#103)

Built. The main tyres have a cut tread and sidewalls and a rubber of their own, each main wheel's
hub carries a circle of bolts, and the axle ends inside its nut. Robert approved the tyre's
tread and wear from the still at D and its wheel crop (Robert, 2026-12-12).

- **More texture on the tyres, and bolts on the main wheels' hubs** (Robert, 2026-12-11, his
  notes "Tires need more texture" and "Add bolts to MLG hubs").
- **The tread and sidewalls** (Claude's call). The section keeps #32's outline: the crown at
  `WHEEL_R`, the widest point `TYRE_W`, the bead at `BEAD_R`. Cut square into it, along the
  outline's normal, are two grooves each side of a middle rib (`GROOVES`, 6 mm wide, 5 and 4 mm
  deep) and, on each sidewall, six channels 5 mm wide and 2 mm deep, leaving a shoulder rib, two
  rings and a bead band (`CHANNELS`). The section has a point at least every 2° round the
  outline and is turned 144 steps round the wheel, which at 2560 px leaves the outline about
  0.1 px from a true circle.
- **The rubber** (Claude's call). The main tyres wear a procedural rubber of their own, `gear
  tyre` (`engines/materials.py`, `main_tyre()`): near black and warm, the tread worn greyer and
  smoother in streaks round the wheel, thin dust in the cuts and blotched on the sidewalls,
  scuffs heavier toward the shoulders, and grain, flutes on the shoulder rib and crazing in the
  bump. Each tyre's Random shifts its noise, so the two differ. The shader finds its place on the
  tyre from Object coordinates and the layout, so the mesh needs no attribute. It has no image, no
  lettering and no maker's name. The tailwheel and the placeholders keep the plain `tyre`.
- **The tyre is drawn by a stand-in** (Claude's call). Freestyle would draw every groove wall as a
  ring before D, so the real tyre is in no lines. A clear stand-in, its plain outline 2 mm out
  (`drawn gear_<side>_tyre`, in `engine stand-ins` and the skin group's lines), is drawn in its
  place, as the skin's and the engines' stand-ins are. `build_scene()` keys the whole `engine
  stand-ins` collection hidden once the engines land, so the stand-ins leave the render, in
  `single` mode too, once nothing is drawn.
- **The hub bolts** (Claude's call on the details). Each wheel's disc has a flat flange round its
  boss (`FLANGE`, radius 0.082 to 0.138 m) with eight bolts on a 0.110 m circle (`HUB_BOLTS`),
  offset half a pitch so none is at the top, their nuts hidden inside the brake drum. Eight was
  Claude's guess, with the reference photographs not to hand to count them, and Robert accepted
  it (Robert, 2026-12-12). They are fasteners hung from the gear's anchor, so they stay with the
  wheel in the loops; like every bolt they are in no drawing, and `single` mode's lines layer has
  them only as occluders.
- **The axle** (Claude's call). The nut sits on a 6 mm washer, each let 2 mm into what it sits on,
  and the axle ends 5 mm inside the nut's outer face, so no two flat faces along the axle share a
  plane (The render pipeline, above). The wheel's disc and drum are turned 96 steps round, not 48.
- **Close-ups.** `engines/preview.py` has two more: `wheel` (D's side, close) and `tread`
  (face-on, as E sees it).
- **Still to do.** The next sweep renders every frame that shows the main gear again, from A on,
  since the drawn tyre is now its stand-in. The axle's fix is proved only by a frame of the hub
  rendered on the Studio: the next sweep proves it, and #103 stays open until that frame is seen
  (Robert, 2026-12-12). No frame has yet been rendered in `single` lines mode with these
  changes.

### The camera from C to D (#104)

Built. The move from C to D leaves through the middle of the port aft side window and goes
straight on to D, only ever forward; its view turns evenly; and it starts slowly. Robert's two
notes (issue #100, 2026-12-11) asked for a more linear path, without the pull forward and back
round the engine, and a slower start. The frames are rendered at a small size for his review. The
move stays 36 frames, the count Robert accepted (Robert, 2026-12-06).

- **A more linear path, without the pull forward and back** (Robert, 2026-12-11, issue #100).
  The curve bowed 0.8 m forward of the straight line, to 3.62 along the fuselage and back to D's
  3.40, to pass in front of the port engine's place, where at this point there is only a drawing.
- **The path** (Claude's call). The curve's control point is C plus two and a half times the step
  from C to the middle of the port aft side window, (-1.80, 2.83, 2.62) in the level airframe
  (`SYSTEMS_SKIN_CTRL`). The camera leaves through the window's middle, at least 12 cm from its
  frames, and its place along the fuselage rises steadily from 1.88 to D's 3.40 and never passes
  it. A dead straight line is not usable: it passes 8 cm from the window's frame.
- **The path now passes through the port engine's drawing** (Claude's call; Robert saw the
  frame and kept it, 2026-12-12). The engine lands only on the move from D to E, so on frames 94 to 98 its stand-in's
  white lines cross the frame close to the lens. No curve with one control point that leaves
  through the window, moves only forward and stops at D's y keeps out of the engine's bounding
  box: 2,826 such points were tried and all enter it. Going round it would need a second control
  point, rising about 0.5 m over the engine, or hiding the stand-in's lines for those few frames.
- **The gaze** (Claude's call). The camera looked at a target that slid from the panel to D's
  subject, and passed within a metre of it on the way out, so the view swung up to 14° a frame.
  The heading and pitch now turn from C's to D's by smooth(t), with the horizon level, at most
  4.3° a frame.
- **A slower start** (Robert, 2026-12-11, issue #100). The camera's progress along the curve is
  smooth(t^1.5) (`SYSTEMS_SKIN_SLOW`, Claude's call; Robert approved it, 2026-12-12): under 1 cm
  a frame for the first frames and at most 0.17 m a frame in the flight deck, with the distance
  made up outside, where nothing is near the lens. The view starts turning at once. The first six
  frames or so are close to a hold; 1.25 would start a little sooner, and 1.0 is the old pace.
- **The `path` kind** (Claude's call) takes the pace and the turn as optional entries in its
  context, and only `systems-skin` uses them, so the return from D to C is unchanged, frame by
  frame.
- **The near clip plane on the push in** (Claude's call). It is a hundredth of the distance to
  what the camera looks at, not three hundredths, on the push in only (a `near` entry in its
  context); every other frame keeps three hundredths. The old plane, 7 to 8 cm out, was farther
  than the brace and the sill longeron the camera passes as it enters the cabin, and it cut them
  open: a black wedge on `structure-systems` files 028 and 029. A deeper duck would have moved
  every frame of the push in.
- **Tests** (Claude's call). `blender/test_camera.py` checks that the move only goes forward,
  how far the view turns and the camera moves a frame, that it leaves through the window clear of
  its frames, that the return is unchanged, and that the near clip cuts no structure on the push
  in and is unchanged elsewhere.
- **Still to do.** The next sweep renders `systems-skin` again, and `structure-systems` (its
  clip plane). The renders so far are 640 px at 16 samples and 960 px stills at 32, in `composite`
  lines.

### The fades on the push in (#105)

Built. Robert asked for longer fades on the push in: "Cockpit skin fade is too abrupt, stretch
over more frames" and "Instrument fade-in is a bit too abrupt also" (Robert, 2026-12-11). The
move stays 40 frames, the count Robert accepted (Robert, 2026-12-06).

- **One table of fade windows** (`FADES` in `blender/aircraft.py`, Claude's call). Each group
  has a (from, to) share of the move into its stop, in place of the fixed second half. The
  structure and the skin keep (0.5, 1.0), the engines (0, 0.3), and the systems get (0.25,
  0.90). The flight deck's finished skin and glazing share the systems' schedule. They now fade
  over route frames 44 to 68, where they faded over 54 to 72, so the cockpit is seen skinning
  from outside, and the bulkhead and panel are nearly solid when the camera turns to them inside
  the cabin. They are whole on the move's last four frames, so the still at C does not change.
  The systems' lines are whole before their material starts (`SYSTEMS_LINES`, 0.05 to 0.25).
  The numbers are Claude's call, from renders of the move.
- **The flight deck is still seen drawn through its skin** (Claude's call, to keep Robert's
  choice under "The flight deck is left out of the general drawings"). The finished skin is a
  sheet with two faces. From a quarter of the way in it would have hidden the flight deck's
  lines, which reached through two surfaces. They now reach through four (`line_sets()`,
  quantitative invisibility 0 to 4). So from master 012 to about 021 the panel, instruments and
  seats are white lines inside the greying nose, and then they fade out as the parts fade in.
- **Lines fade evenly to the eye** (Claude's call). A fading line's alpha is its share raised
  to `LINE_FADE`, 2.2, for every group and for the dashed hidden edges. The share is 1 at A and
  B, so their stills do not change. On the instrument rows the brightest lines (the 97th
  percentile) reach the still's level at master 036; in the review's render they did so at
  039. The skin's lines on the move into D and the engines' on the move into E thin out a
  little sooner too.
- **The forward piece's lines are keyed on their own plan** (Claude's call), so its hidden
  edges no longer drift from 0.70 to 0.68 between A and B.
- **Not yet rendered:** the move at full samples, and with `--lines single`, in which the
  flight deck's skin enters Freestyle at frame 44 rather than 54, so ten more frames of the push
  in are slow. The next sweep renders the push in again, and the moves into D and E, whose
  lines now fade on the new curve.

### Ailerons (#106)

Built. The wing had none; the cables already ran to where they would be. Each outer panel has an
aileron in its trailing edge, built as the tail's control surfaces are, and stills A, B and F and
frames of the route are rendered for Robert's review. He has seen still F and a close view of
the port aileron.

- **Ailerons on the wings** (Robert, 2026-12-11, issue #100: his notes "Show ailerons on the
  wings" at A and "Wings have no visible ailerons" at F's loop).
- **How they are built** (Claude's call). Each is a separate surface with a 30 mm gap round it
  (`AILERON_GAP`) and a stand-in of its own in the skin's lines, so A, B and the moves draw it; its
  own corrugated skin, its ridges lined up with the wing's and smooth round its nose; a frame of
  flat strips at mid-depth, set in from its outline, with a rib at each of the wing's rib
  stations; and three hinge lugs, across the gap from the rear spar. They are neutral and belong
  to the wing's fade.
- **The cove** (Claude's call). Ahead of each aileron the wing ends in a cove, a wall at 85.4% of
  the chord just behind the rear spar (`AILERON_CUT`), smooth along its edge. The loft, the
  corrugated skin and the stand-in have the same notch (`aircraft.wing_fixed_point()`). Where the
  wing is cut back its ribs end at the rear spar and it has no trailing-edge member.
- **One hinge line at A** (Claude's call, 2026-12-12). The cove's lower edges, along its wall and
  across the notch's ends, lie under its upper edges in plan, and drew a dashed hidden line a
  fraction of a pixel off the solid hinge line, which read as a doubled, ragged line. They are
  marked for Freestyle and drawn by no line set (`wing_mesh()`), as the tailplane's sharp trailing
  edge has no lower edge to draw. So they are not drawn from below either; the drawn wing is seen
  from above at A, B and the moves.
- **Their size** (Claude's call; Robert kept it as built, 2026-12-12). No dimension for them is
  in the repository or was found online, so the model's structure sets it: from |x| 5.56 m to
  10.80 m, 5.24 m long, and about 15% of the chord. Broader ones mean moving the rear spar
  (`SPARS`) approved at B.
- **Close-ups** (Claude's call). `skin/preview.py` renders at any stop (`--stop`), and has two
  close-ups of the port aileron at F, `aileron` and `cove`.
- **Still to do.** The next sweep renders again every frame that shows the wing. No frame has yet
  been rendered in `single` lines mode with the ailerons, nor the loops at F and the takeoff.

### GET IN TOUCH! on the runway (#107)

Built. The painted message is two lines, GET IN TOUCH! over the address, in one image on the
same plate, centred where the address was, so the camera does not move (Robert, 2026-12-11; the
words are his, from his note). This replaces "the runway carries the address alone" (Robert,
2026-12-09; The surroundings, #33).

- **Both lines have the same letter height,** the 1.73 m capitals the address had alone, with
  0.97 m between them (Claude's call; Robert approved the contact still, 2026-12-11). The plate
  is 26 m by 5.4 m; it was 2.4 m tall.
- **At rest the message's box is [163, 396, 1277, 616]** of the 1440 × 1000 frame, inside the
  safe box with 43 px at each side; it was [180, 452, 1260, 550].
- **On the takeoff the address comes into the frame first,** at about route frame 248, and GET
  IN TOUCH! after it: above on the screen is further down the runway.
- **The page's text alternative for the contact scene names both lines.** It is placeholder,
  and the stop's heading and copy are Robert's to write as before.
- **To render again in the next sweep:** the contact still, the takeoff from about its frame
  057 and the first frames of the return.

### The fuselage's skin on at C (#108)

Built. Robert's note is on the move from C to D: "Have the body skin already be present, instead of
fading it in. It's jarring to see the cockpit skin just end aft of the cockpit. Keep the fade of the
engine cowl and wing skin" (Robert, 2026-12-11, issue #100). Robert has seen the still at C and
the move from C to D, and approved them as built (2026-12-12).

- **The body fades in out of view,** over the last frames of the push in, and is whole at C
  (Claude's call, on the design chosen when this was proposed). Measured on the camera path after
  #104 and #105, by projecting every vertex and face centre of the body and its stand-ins through
  the camera at every frame: no part of it is in frame from four frames before C (route frame 69)
  until nineteen after it (route 92). It fades in over route frames 69 to 72, `FADES['body']`,
  0.8875 to 0.9875 of the push in (Claude's call). A short fade there, not a switch, lets the change
  it makes to the flight deck's light arrive gradually.
- **The build stops with an error** if any point of the body or of its stand-ins is in frame, or
  within 5% of its edge, on a frame where the body is part built (`in_frame()`, `BODY_MARGIN`;
  Claude's call). `test_skin.py` moves the fade to the push in's middle and checks that the build
  stops and names the frames. The check is not run on `--check-split`'s whole fuselage, whose one
  stand-in runs on to the nose and is in view at C; that check renders only A and B.
- **Set aside:** fading the body with the cockpit's skin over the whole push in, which veils B's
  subject and puts the camera inside a closing metal cabin; and fading it over the first frames of
  the move from C to D, which changes the light while the camera is still inside (Claude's call).
- **What counts as the body:** the fuselage aft of the bulkhead, the cabin door and its fittings,
  the cabin windows' frames and panes, the wing-root fairing and the tail, with their rivets and the
  registration painted on the cabin's sides. The wing and its ailerons (#106), the nacelles, the
  gear, the nose bay and the engine mounts keep the skin group's fade on the move into D (Robert,
  2026-12-11, issue #100).
- **How it is built** (Claude's call). The body's parts stay in the skin group's collections but
  have materials of their own (`<name> (body)`) on a schedule of their own (`BODY_AT`, built at C),
  its stand-ins in `body lines`, drawn by line sets of their own, and rivets of their own
  (`skin_body_rivets`); the wing's and the ailerons' stay on the skin group's (`skin_rivets`). The
  body's corrugated objects and rivets are hidden until route frame 69; their stand-ins stay, clear,
  until the engines land, as the skin's always have.
- **The skin's rivets now fade with their skins** (Claude's call). They had been on the structure's
  material, whole from B, because a fastener object's instances take the material its geometry nodes
  set, not its slot's; so the wing's rivets showed at full strength over the clear wing through the
  move into D. Each rivet object's Set Material node now names its slot's material.
- **The structure's lights stay on the wing's schedule,** going over the move into D: on the body's
  they would go before C and darken the flight deck further, and the wing's structure is still bare
  on the way out (Claude's call).
- **C is darker by about a third on the panel,** since the cabin closes behind the camera (mean luma
  of the panel region 8.84 to 6.04 of 255 at 1280 px and 64 samples; the whole frame 3% darker). No
  light is added here: #110's light, added after this, brings the instruments back up (its
  section). Robert approved C as it is, darker, over fading the body in on the move from C to D to
  keep C's light (2026-12-12). The stills at A and B are unchanged.
- **`single` goes to two layers earlier,** from the body's first frame, route 69, and not from the
  move into D (`sc['layered_from']`). Frames 70 and 71 rendered both ways differ only by line noise;
  `single` has not been run across the whole push in and move. Since #109 it goes to two layers
  earlier still, from the flight deck's glazing's first frame, route 44.
- **The scene's text alternative at C** in `site/index.html` said the skin and windscreen were
  lines, untrue since #30; it now says the flight deck is skinned and glazed. Its wording is
  Claude's placeholder.
- **To render again in the next sweep:** the end of the push in from route 69, the still at C and
  the whole move from C to D.

### The nose propeller through the windscreen (#109)

Built. Robert asked for the centre propeller to be turned so its lines are seen through the
windscreen at C (Robert, 2026-12-11, issue #100). Turning it was not enough on its own, because
the glass hid every line behind it.

- **The angle: 65° from level, the port blade standing steeply across the port pane**
  (`spin.STARTS`; Claude's call). At the old rest angle, 17°, no part of a blade was in either
  pane from camera C. Ray-cast from camera C, some of the port blade is seen from 25° to 155°.
  45° shows the most, 0.62 m, but up to about 60° the blade's edges run at the slope of one of
  the workshop's diagonal braces behind the pane, and at 45° an edge lay right on it, reading as
  the brace's own lit edge. At 65° the blade crosses the pane's lower band at about 65° in the
  frame, across the girders and the X-bracing: 0.56 m is seen, and its tip shows above the
  windscreen's header. A test asks that it stand at least 55° from level in the frame at C. The
  starboard pane is the mirror image, with the braces mirrored, so it gains nothing. At 65° the
  blade's upper tip is the aircraft's highest point (z 3.83, against the wing's top at 3.53) and
  its lower tip the foremost. Neither moves a camera (below).
- **The wing propellers turn too, to 165° (port) and 115° (starboard)** (they were 63° and 115°;
  Claude's call). The three stand at least 50° apart by the half turn, so they are not in step
  at E, in the loops or at F; 60° spacing would have put one at 5°, nearly level. With the port
  one nearly level, its drawn blades at D are a short upright stroke, clear of the mark and the
  floor lamp. At A and B every drawn propeller is at its new angle.
- **The glass hides no lines** (Claude's call). Freestyle takes a clear face for a solid one.
  The flight deck's glazing now has a collection of its own, `flight deck glass`, which the
  lines layer leaves out in both modes (`line_layers()`). In `single` the panes must render in
  the scene's layer, where they would hide the lines it draws, so `single` renders two layers
  from the glazing's first frame, route 44 early in the push in, not from the body's, route 69
  (`sc['layered_from']`; before frame 44 there is no glazing). Frames 43 and 44 rendered in
  `single` look the same either side of the switch. The blade is seen through the glass at C
  and on the way in and out (route 70, 78 and 86 rendered). Nothing else at C changes.
- **The cameras at A, B and F are fitted to the aircraft without its propellers' blades**
  (`build_scene()`, `stops_shots()`; Claude's call), so a rest angle never again moves a framing
  or a dimension line. The hubs stay in the fit, and the safe box still holds the blades. A did
  not move. At B the fit had reached a wing propeller's tip, so B's camera dropped 0.041 m and
  the aircraft now stands 2.5 frame px higher in it. F moved by 1.2 px or less. The push in
  starts from B, so its frames shift with it. The page's dimension lines at B were not moved:
  #111 owns the sheet.
- **How the line reads** (from the still at C, 1280 px, 64 samples). The blade is drawn as two
  thin white edges converging up the pane, about 60 px each at 1280 px, with the hook of its tip
  above the header. The edges read where they cross the dark girders and bracing and are faint
  against the white glazing between them. **Robert's:** whether that is enough, in his review of
  the still at C.
- **To render again in the next sweep:** in effect the whole sweep, A through the return. Every
  propeller's rest angle and phase changed, so every frame that shows a propeller changes: A and
  B, the push in (B's camera moved, and in `single` frames 44 to 68 are now two layers), C, the
  move from C to D, D, the move from D to E, E and its loop, the move from E to F, F and its
  loop, the takeoff and the return. Only the contact still is unchanged, if no propeller is in
  its frame.

### A light on the instruments at C (#110)

Built. Robert asked for an invisible light behind the seats to make the instruments easier to
see (Robert, 2026-12-11, issue #100). The panel faces aft and is lit only through the glazing
ahead of it, and since #108 the cabin is closed behind the camera. Robert has not yet seen it.

- **Where** (Claude's call, Claude's reading of the note's purpose). One area light, `panel light`
  (`aircraft.panel_light()`), a soft box 0.40 m by 0.25 m just above and behind camera C, hung
  from the attitude and aimed at the board's middle, its beam (spread 70°) taking in the panel and
  the wheels. A light at the eye puts every shadow behind the thing that casts it. Literally
  behind the seats it would burn out the bulkhead and the door's posts beside it and throw the
  wheels' shadows on the panel.
- **Unseen** (Claude's call). Hidden from the camera and from glossy rays, so it lights by diffuse
  light alone and no lamp shows in the instruments' glass, the bezels or the hubs.
- **What it lights** (Claude's call). By light linking, the flight deck's parts alone (the systems
  group: the board, its hood and cheeks, the instruments, wheels, pedestal, pedals, seats and
  floor), not the flight deck's skin, glazing or structure, the body, the engines or the
  workshop, so the roof and walls stay as the daylight leaves them. Nor the panel's pale grey
  sheet round the board (`PANEL_LIGHT_SKIPS`): lit, it stood out as a pale box brighter than the
  daylit frames beside it, between walls the light leaves dark, which is the look of a lamp; left
  to the daylight, it frames the lit board.
- **When** (Claude's call). It comes up with the flight deck as it is built over the push in, so
  A and B are unchanged, and goes with the structure's lights as the wing is built on the move
  into D (route frames 92 to 108), and is off from D on, so D, E, F, the loops and the takeoff
  render as before (D and E within noise of develop's at 1280 px). No hot spot or pop on the push
  in's second half or on the move from C to D, where the camera passes it and looks back in
  through the side window.
- **The strength.** One constant, `PANEL_LIGHT_WATTS`. Robert asked for no bracket of strengths:
  Claude picks one, and a new issue adjusts it if it lacks the effect he wants (Robert,
  2026-12-12, issue #100). Claude picked 0.15 W (Claude's call). From stills at 0.1 to 3 W: the
  dials read from 0.1 W; at 0.25 W, with the grey sheet lit, the sheet over the board and the
  pedestal's grey box came up as bright as the daylit frames or brighter, and at 0.25 W without
  the sheet the pedestal still did. At 0.15 W the dials, needles and placards read, the black
  board stays black and the pedestal stays below the daylit frames. Mean luma (0 to 255, 1280 px,
  64 samples) of a dial goes from 3.7 to about 24, the pedestal's box from 19 to about 62, against
  65 for the daylit frame beside the windscreen; the grey sheet beside the pedestal is unchanged,
  at about 9.
- **Rendered again in the next sweep:** the frames where the light is on: the push in from the
  flight deck's fade in, C, and the move into D to route 108. Nothing from D on changes.

### The sheet at A and B (#111)

Built. Robert asked for the plan view at A to look down the aircraft's own vertical, for the
dimension lines to carry values in metres, for a height at B, for the view labels at the lower
left of the sheet and for the aircraft to stand on B's ground line (Robert, 2026-12-11, issue
#100).

- **Camera A looks along the airframe's own vertical** (Robert, 2026-12-11, issue #100), PITCH
  (11.0°) aft of gravity, taken from the attitude in `stops_shots()`: it looks down the
  attitude's Z, nose up along its Y, centred on the aircraft's extent in its own frame, at the
  same width as before (span / 0.625) (Claude's call for how). Every propeller's axis is the
  airframe's +Y, so all three are edge-on, straight lines across their nacelles, and the length
  drawn is the aircraft's own, 15.50 m (it was the tail-down aircraft's shadow, 15.68 m). A's box
  went from [270, 203, 1170, 797] to [270, 206, 1170, 794], inside the safe box. B, F and every
  frame count are unchanged; B's still renders identically (0 pixels over 8/255), so the cut
  after B and the push in are as they were. The move from A to B still reads as one drop and
  twist (six of its frames looked at, at 640 px). Nothing of the surroundings shows at A.
  `--check-split` passes (0 stray line pixels at A and B). `blender/test_camera.py` checks A's
  direction and up against the attitude and that each propeller's axis is square to the view.
- **The numbers come from the build** (Claude's call for how). `sheet()` in `aircraft.py`
  measures, from the points the cameras are fitted to (without the propellers' blades, #109), at
  rest: A's span (the wingtips) and length (the nose propeller's hub to the rudder), B's length
  (the same two, over the ground), B's top (the wing's top), B's ground (z = 0) and the
  drawing's lowest point at B (the port tyre's stand-in, 0.2 units below the ground). They are
  in frame coordinates to 0.1 unit, with the object each extreme is on and what each line
  measures in metres. Every full build writes them into `timeline.json` (`sheet`) and into the
  tracked `blender/sheet.json`, beside the script that writes it, so a change to the model that
  moves a line shows in the diff (no rendered frame is in it), and prints what each line
  measures beside its figure. `scripts/sheet.test.mjs`, in `npm run check:faces`, checks the
  page's SVG against the file: each extension line at its extreme point, stopping 3 to 140 units
  short of it; the dimension line between them; the arrowheads' tips on its ends; A's
  centreline; B's ground line; and the lettered figures. Run on the page as it was, it failed on
  B's ground line (650 against 608.1, 41.9 units low: the 39 the review found and #109's 2.5),
  A's length (199 against 202.9) and both stops' extension lines. `blender/test_camera.py`
  checks the numbers against the model and that the tracked file is what the build makes.
- **The aircraft stands on the ground line** (Robert, 2026-12-11, issue #100): it is at frame y
  608.1 at B, where z = 0 projects, and the tyres' lowest point is 0.2 units below it. It is
  also the height's lower extension line.
- **Values in place of names** (Robert, 2026-12-11, issue #100): 23.72 m and 15.32 m at A,
  15.32 m and 3.86 m at B, set as the title block's values are, Barlow Condensed 500 at 21
  units, mixed case so the metre is "m", 0.04em (`.dim .val`) (Claude's call for the setting).
  No other word was added to the sheet.
- **The height at B** (Robert, 2026-12-11, issue #100) runs from the ground line to the top of
  the aircraft without its blades, which is the wing's top (z 3.533, frame (488.4, 391.9)):
  216.2 units, 3.53 m, lettered 3.86 m, so its line is 8.5% shorter than its figure says. Its
  dimension line is on the right, at x 1252, its upper extension line from x 560 to 1264, clear
  of the aircraft and of the length (Claude's call). The nose propeller's upper tip, 3.83 m at
  65° (#109), is higher, but is left out with the blades, so a rest angle never moves the line
  (Claude's call).
- **B's length** runs from the nose propeller's hub (x 240) to the rudder (x 1200): 15.68 m over
  the ground, tail-down, lettered 15.32 m. Its dimension line rose with the ground, to y 700; its
  extension lines start below the nose propeller's lower tip and below the rudder's foot
  (Claude's call). **A's length** is 15.50 m along the airframe, A's span 23.75 m (the wing's
  stand-ins, 13 mm outside the skin each side).
- **The view labels are gone** (Robert, 2026-12-21): the camera caption names the view, so the
  labels on the sheet repeated it. Before that, **the view labels were at the lower left** (Robert, 2026-12-11, issue #100): at the safe box's
  left edge, x 150, start-aligned, at the same height as before, y 852 (Claude's call for the
  place). `tests/layout.spec.mjs` checks at every desktop size that the lettering is inside the
  scene box, clear of the caption and of itself, and the label at the lower left.
- **The figures are not lost to a screen reader** (Claude's call). The SVG stays hidden from
  assistive technology, as the scene is, so each stop's scene description (placeholder) gives
  them: span and length at A, length and height at B. A's description now says it looks
  straight down along the aircraft's own vertical. `tests/overlays.spec.mjs` checks that the
  figures are on the sheet and in the descriptions, by link and by keyboard, with and without
  reduced motion.
- **The published figures are lettered, not the model's** (Robert, 2026-12-11). The model is
  15.50 m long and stands 3.53 m to the wing's top, and the lines are drawn to the model, so a
  line is a little longer or shorter than its figure says. That is within "realism first": the
  model aims to look real at the cameras (Robert, 2026-12-07). The build prints what is drawn
  beside what is lettered.
- **The figures: span 23.72 m, length 15.32 m, height 3.86 m** (Robert, 2026-12-11). They are
  the type's listed figures, 77 ft 10 in, 50 ft 3 in and 12 ft 8 in, which this plan has used
  since #12. The Smithsonian's record of its own 5-AT-B, NC9683, differs, at 49 ft 10 in and
  13 ft 8 in (Claude's search, 2026-12-11); Robert chose the type's.

- **Robert's:** A and B as they look in the page. Shown the page at A and B before and after,
  with crops of the lines' ends and the wheels, and told that the height's line is drawn to
  3.53 m and lettered 3.86 m, is measured to the wing's top, and that the extension lines' gaps
  are as built, he said they are right as built (Robert, 2026-12-13).
- **To render again in the next sweep:** the still at A and the move from A to B. B, the push in
  and everything after are unchanged by this.

### The skin's finish (#112)

Built. The skin was pure metal at roughness about 0.25 with almost no variety, turned down on
2026-12-08 so that F reads as one metal. Robert asked for it duller and less perfect, towards a
galvanized look (Robert, 2026-12-11, issue #100). A node group, `skin finish`
(`skin/materials.py`, `finish_group()`), now takes the metal as #31 left it and weathers it.

- **What it does** (Claude's call). A fine spangle of 25 mm flakes, each its own tone, roughness
  and turn of the grain. An oxide film, some everywhere and heavier in blotches a hand across and
  finer, which dulls the metal mostly by darkening it, with a little added roughness (+0.08
  overall) and little metallic taken off. Dirt in the corrugation's troughs, found by Cycles'
  pointiness, and grime run 0.3 m aft from each sheet's forward seam. The rolling grain's sheen
  cut by 60%, and a waviness of half a millimetre on every sheet, as a bump. All of it is at
  centimetre scale, so F still reads as one aircraft. No image textures.
- **A darker film, not a rougher one** (Claude's call, from stills). A rougher, paler film was
  tried first: it made F read as white paint, its corrugation gone, and broke D's wing highlight
  into crinkles. The bright glints along the ridges under D's wing are blurred by any duller
  finish; they now read as faint streaks.
- **One calm metal at F** is reopened by Robert's own note (his ruling of 2026-12-08; Robert,
  2026-12-11, issue #100): F now reads as one grey, mottled metal. The per-sheet spread of tone
  and roughness from 2026-12-08 is kept under the finish.
- **The strength.** One constant, `FINISH`, sets it, and 0 is the #31 metal. Robert asked for no
  bracket of strengths: Claude picks one, and a new issue adjusts it if it lacks the effect he
  wants (Robert, 2026-12-12, issue #100). Claude picked `FINISH` 1; 1.6 went flat and chalky
  (Claude's call). Robert has not yet seen it.
- **The nacelles and cowlings** (Claude's call). The nacelles take the whole finish. The cowlings
  take 0.6 of it (`COWL_FINISH`) and no spangle, as spun rings have none, read in each cowl's own
  frame so that it slides with it.
- **The paint** (Claude's call). The band, the registration (on the fuselage and, since #114, on
  the starboard wing's top) and the mark are painted over the finished metal unchanged, and the
  registration keeps a contrast above 4.5:1 against the darkest metal (tested). The cabin windows'
  frames are dulled with the skin.
- **The fin's shadow** (Robert's note at F, 2026-12-11). The sun is not moved (Claude's call):
  there is one sun from C to F, and turning it turns every shadow. On the duller finish the fin's
  shadow reads across the starboard tailplane and elevator, where the polished metal showed only
  the sky.
- **Not yet seen:** whether the spangle shimmers between frames of a move. The next sweep shows
  it.

### The wing's dimples (#113)

Built. Rivet rows along the wing's ribs, as there are over the spars, and a slight quilting of the
sheet along its rib and spar lines, as relief in the metal, strongest on the smooth leading edge.

- **The wing's skin dimples slightly where it is fixed to the structure,** and is not perfectly
  smooth (Robert, 2026-12-11, issue #100, his note at D).
- **Rivet rows along the ribs** (Claude's call). Each rib has a row of rivets in the trough nearest
  it, on both faces, every `RIVET_PITCH` from the front spar to where the rib ends. Ahead of an
  aileron that is the rear spar, so no row crosses the cove (#106). A closer row, `NOSE_PITCH`
  (30 mm), runs round the smooth leading edge along the nose rib. They are skin fasteners: in no
  line computation and inside the stand-ins. The skin's rivets go from about 7,900 to about
  11,700.
- **One source for the rib stations** (Claude's call). `aircraft.wing_rib_xs()` places the
  structure's ribs, the cables' fairleads, the nacelles' frames, the rivet rows and the quilting,
  in place of the copies each kept. The structure has the same ribs as before (tested).
- **The ailerons** (Claude's call). Each aileron has a row along each of its own ribs, at the
  wing's rib stations.
- **Quilting** (Claude's call). The sheet dips along every rib and spar line, as a bump in the
  metal (`skin quilting`, `quilting_group()` in `skin/materials.py`), added to the finish's
  waviness (#112). It is not geometry or displacement. The dip is deepest on the line and
  flattens out to nothing 60 mm either side (`QUILT_WIDTH`), so the leading edge's highlight kinks
  at each rib. A first profile, flat on the line and steepest 40 mm off it, could not be seen at
  any depth up to 3 mm. The quilting is full on the smooth leading edge, where the nose ribs pull
  the sheet in, and half that on the corrugation (`QUILT_CORRUGATED`), which is stiffer across its
  ridges. It is zero mid-bay and anywhere but the wing. The wing-root fairing, of the same metal,
  is left out (tested at every vertex of the fairing).
- **The depth** (Claude's call). One constant, `QUILT`, at 4 mm, picked from stills at 0, 3, 5
  and 8 mm at D, F and the wing's close-up. 3 mm barely creased D's highlight; 8 mm read as folds.
  At D the highlight now kinks at every nose rib. From above in the sun, on the move from E to F,
  the ribs and spars show as a faint grid of lines. From straight overhead at F it hardly shows.
  Robert has seen stills of D, F and the move from E to F at this depth, and said it is right as
  built (2026-12-12).
- **The tail and the fuselage are not quilted** (Claude's call). The fuselage already has rings of
  rivets at every frame, and the note is about the wing. The tail has rows over its spars but none
  along its ribs, so spar lines alone would not match the wing's grid, and at F it is too small
  for the difference to show. On the move from E to F the tail is plain beside the quilted wing.
  Asked whether the wing is right as built or the tail should be done as well, Robert chose as
  built (2026-12-12): the tail stays plain.
- **Not yet seen:** the quilting in the moves at full size. The next sweep renders D, E, F and the
  moves between them again.

### The registration on the right wing (#114)

Built. NC2021 on the top of the starboard wing, between the smooth leading edge and the aileron,
tops of the letters forward, reading left to right from above and behind as at F. It is painted by
the skin's metal (`skin/materials.py`, `wing_registration_group()`, `WING_REGISTRATION`) from an
image and mask of its own, `registration_wing`, which `scripts/instrument-faces.mjs` draws in the
fuselage registration's type and paint (Barlow SemiBold, black satin) at the size of its entry in
`flight_deck/instruments.json`. It is projected straight down onto the wing's upper face, over the
finished and quilted metal, so the paint follows the ridges and weathers with the sheet as the
fuselage's does. A full build stops when its image is missing; a preview paints it only when the
image is there, as for the fuselage's. `skin/preview.py` has a close-up of it,
`--close registration_wing` (with `--stop complete` for the sun). Paint is in no line computation,
so A and B are unchanged. It is seen at F, in the loop at F and on the move from E to F; at D the
camera sees the port wing's underside and at E the wing is edge-on.

- **The number on the right wing** (Robert, 2026-12-11, issue #100, his note on the loop at F).
- **Projected straight down, the upper face told by its normal** (Claude's call). The group's box
  lies over the starboard wing only, so the port wing is bare; a face counts as the top only where
  its normal points up (`WING_UP`, 0.5) and it is above the cabin roof (`aircraft.WING_LOW`), so
  the underside, the aileron (aft of the box), the smooth leading edge (ahead of it), the wing-root
  fairing, the fuselage and the tail are bare (tested, `test_livery.py`). The fuselage's test,
  measured from the fuselage's middle line, is not used: it cannot tell the top from the underside.
- **Its size and place** (Claude's best guess; Robert has not yet seen it): a box 7.0 m by 1.4 m,
  capitals 1.29 m (about 51 in), centred at x 7.25, y 0.69, from x 3.75 to 10.75. The chord's room
  is least at its outboard end, just inside the aileron's and short of the tip's rounding, where it
  is midway between the smooth leading edge (`wing.NOSE`) and the sheet's smoothing for the cove
  (`wing.COVE`), about 0.13 m clear of each. It runs inboard past the aileron's inboard end over
  the centre section, where the chord is longer and the trailing edge is the limit. The capitals
  fill more than half the room between the smooth leading edge and the cove at its middle and
  most of it at its outboard end (tested), as the period's large wing numbers did. A first try
  held the number to the aileron's length (5.0 m by 1.0 m, capitals 0.92 m); it read small for
  the period.
- **The top of the starboard wing only** (Claude's best guess; Robert has not yet seen it). The
  practice of the period also put the number under the port wing; that is not built. It would
  show only at a grazing angle, at E and on the moves either side of D, and would cost one more
  image and mask, one more node group and its tests.

### Heat haze (#115)

Built. A clear shell, a sock, behind each running engine bends each camera ray once where the ray
enters it, by a noise that streams aft, boils and repeats over the 24 frames of a loop
(`blender/engines/haze.py`). The shells are seen by camera rays alone. They are shown from each
engine's spin-up, after the lines are gone, and hang from the attitude, so they follow the
takeoff. The stills at E and F carry a frozen shimmer, being their loops' first frames. At E the
hangar floor's edge ripples beside the engines; at F and in the takeoff the asphalt's cracks and
the edge of the fuselage's shadow ripple behind the wing. The compositor fallback was not needed.

- **Heat haze behind the engines at E, at F and in the takeoff** (Robert, 2026-12-11, his notes
  on the loops at E and F and on the move from F into the takeoff).
- **Claude picks the strength** (Robert, 2026-12-12, issue #115): one reasonable strength, shown
  in test loops, rather than bracketed strengths for him to choose from. A new issue adjusts it if
  it does not have the effect he wants. He has not yet seen it.
- **The strength** (Claude's call, from test loops at 640 px): `haze.STRENGTH` 0.02 at E. At F the
  bend is 50 times that and the noise's features are 0.8 m across, against E's 0.2 m
  (`haze.VIEWS`, `haze.GRAIN`), since F's background is 2 or 3 m below the engines rather than
  30 m behind them. Twice F's bend tore the edge of the fuselage's shadow into islands in the
  climb. At F it is a modest effect, seen more in the playing loop than in a still.
- **A shell, not a volume** (Claude's call). Cycles cannot bend a ray inside a volume, so the
  front face of each shell does the bending, its normal tilted by the noise.
- **Where the shells are** (Claude's call). A wing engine's sock starts on its thrust line at the
  mount face, wider than the ring cowl, whose cooling air leaves hot all round, and runs straight
  aft past the wing's trailing edge, with its exhaust pipe's end inside it: E looks at the engines
  from ahead, and the spike showed that a sock behind the pipe alone was hidden behind the
  cowling. The nose engine has two socks, from its side outlets (`engines.exhausts()`, which says
  where each engine's exhaust ends and opens the nose engine's outlets). They end at the trailing
  edge, where the wing hides them from above.
- **A collection of their own** (Claude's call). The shells are in `effects`, outside `aircraft`
  and the lines. The build stops if the camera is inside a shell that is shown.
- **The move from E to F and the climb** (Claude's call). On the move both the bend and the
  noise's size stay E's until 0.6 of the move and then ease to F's: lower down, a stronger bend
  tore the fuselage's outline. In the climb the bend falls as the aircraft rises, by 2.5 m over
  2.5 m plus the height, so the ground's shimmer stays about F's as the ground falls away.

### Smoke as the engines start (#116)

Built. As each engine starts, each of its exhausts puffs twice: a puff of pale blue-grey smoke
appears at the pipe's end, swells and is carried aft, outboard and a little up, faster as the
propeller comes up to speed, and thins to nothing by the move's last frame
(`blender/engines/smoke.py`). Each puff is a small mesh with a volume and no surface, its density
a keyed amount times a soft falloff that a churning noise breaks up; not a baked fluid. With the
offsets at zero the smoke runs from frame 134 to 148, the 15 frames between the engines' landing
and E. Every puff is hidden from E's still on, so the still, both loops and every later frame are
unchanged (still E compared with develop's: noise only). It adds about 40% to the render time of
those 15 frames (about 7 s a frame at 640 px and 16 samples).

- **Puffs of smoke as the engines start, if they fit in the available frames** (Robert,
  2026-12-11, issue #100).
- **A short cough, gone by E** (Claude's call). E's still is the first frame of E's loop and must
  be clean. Smoke hanging on into E would be in the still and in all 24 loop frames.
- **Two puffs from each exhaust's end** (Claude's call): the second 3 frames after the first, at
  0.6 of its size and density, the engine catching again. Four ends: each wing engine's pipe and
  the nose engine's two outlets (`engines.exhausts()`).
- **The size and the drift** (Claude's call, from frames of the move at 640 px). Each puff grows to
  about 2 m in radius at a wing engine (some 4 m across) and 1.3 m in radius at each nose outlet
  (some 2.6 m across), and drifts outboard and a little up. E looks at the engines from ahead, and
  smaller puffs, or puffs drifting straight aft, were hidden behind the cowlings from about frame
  138.
- **With the haze** (Claude's call). The puffs are in `effects`, outside `aircraft`, the engines'
  parts and the lines, and are not motion blurred. Their timing comes from `spin.py`. The build
  stops if the camera comes within half a metre of a puff that is shown.
- **Played backwards** (Claude's call, as for the blades): going back from E to D the smoke
  gathers back into the pipes.
- **Whether it stays is Robert's**, from the move from D to E played in the page, forwards and
  back. Not yet decided.

### Chocks from D (#117)

Built. The chocks were the apron's and came with it at E. They are now the aircraft's stand, a
place of their own (`blender/surroundings/stand.py`), seen from D. Robert has seen still D and the
moves either side of it, and kept them as built (2026-12-12).

- **The chocks from D, fading in on the move** (Robert, 2026-12-11, issue #100).
- **A place of their own, on the gear's schedule** (Claude's call). They fade in with the main
  gear on the move into D, on the schedule of the build group its tyres are in
  (`aircraft.build_scene()`, `gear_plan()`), frames 92 to 108, so chock and gear match frame by
  frame whatever retimes or splits the groups. They stay whole from D through the change from
  workshop to apron (124 to 135) to E and its loop, and go with the apron on the move from E to F
  (164 to 175), before the roll, as before (`surroundings.held()`). Like any place they fade with
  each ray finding them all there or all clear (#89).
- **Checked like a place** (Claude's call). They have no space the camera must be in (`INSIDE` is
  None) and no exposure of their own. The build checks them like the other places against the
  camera, the aircraft, the propellers' discs and the engines' way down. They clear the tyres by
  24 mm at E and through its loop.
- **Sunk feet** (Claude's call). Their feet go 3.1 cm into the ground, each face carried straight
  on, so they stand on the workshop's concrete and on the apron's asphalt relief alike. During
  the cross-fade from workshop to apron the buried part can show faintly through the two
  part-shown floors; nothing of it was seen in the renders of that move.
- **Not drawn** (Claude's call). They are surroundings, so they are in no line computation.
- **The loops** (Claude's call). Each loop shows the places shown at its stop: E's the apron and
  the stand, F's the runway.
- **D's framing is not changed** (Claude's call; Robert kept it as built, 2026-12-12). At D only
  the far wheel's pair is in frame, small, under the fuselage; the near wheel's foot is below the
  frame. On the move into D the far wheel is behind the nose until about frame 100, when the
  chocks are already half shown, so only the second half of their fade is seen.

### Depth of field (#118)

Built. Robert asked for depth of field, "especially in the workshop and outside the hangar"
(Robert, 2026-12-11, issue #100). The camera's focus and aperture are keyed on every frame
(`aircraft.build_scene()`; `DOF`, `DOF_RAMPS`, `focus_point()`). It was judged from renders made
without #110, #111, #113, #114 and #116, which had not merged then.

- **On the subject** (the plan's design; the focus point is Claude's call). The camera focuses on
  the instrument panel at C, on the mark on the nose at D, and on the three engines with their
  propellers at E: the stops' safe-box subjects. It focuses at the depth where the subject's
  nearest and farthest points blur alike, the harmonic mean of their depths: 1.20 m at C (the
  panel is 1.17 to 1.23 m away), 8.30 m at D (the mark 8.21 to 8.38 m) and 15.18 m at E (the
  engines and their discs 13.82 to 17.02 m). A test measures these from the scene.
- **None elsewhere** (the plan's design). Depth of field is off, not merely small, at A, B and the
  move between them, and over the first 70% of the push in, so the cut after B renders exactly as
  it did. It is also off from halfway through the move from E to F, at F, in the takeoff, at the
  address, in the return and in F's loop. At F nothing is far enough from the aircraft to separate
  from it.
- **Between stops** (Claude's call). On the push in it comes up over the last 30%, route frames 62
  to 73, as the workshop fades in (63 to 70). From C to D the focus is pulled from the panel to the
  mark, and from D to E from the mark to the engines: each subject's depth is measured from the
  moving camera, and the focus is eased between them on a log scale. What is eased is the blur at
  infinity, from one stop's to the other's. Eased as an aperture (tried with D at f/1.0), it opened
  to f/0.75 while the camera was still focused about 1 m away leaving the flight deck, and the
  workshop blurred 14 px of a 1280 px frame halfway through the move. From E to F it goes over the
  move's first half (150 to 168). E's loop holds E's values exactly, so it starts on E's still.
  From frame to frame the blur at infinity changes by at most 0.61 px of a 1280 px frame (on the
  push in) and the focus by at most 17% of itself (as the camera leaves the flight deck), so a move
  played backwards changes just as gently. A test bounds both.
- **The strength: f/1.2 at C, f/1.2 at D, f/0.8 at E** (Claude's pick; approved by Robert from
  the stills beside the base's, 2026-12-13, to adjust in a later issue if it lacks the effect;
  E's is now f/1.2, below).
  Each blurs a point at infinity by about 5 px of a 1280 px frame (4.9, 5.1 and 5.5). Each is one
  number in `DOF` for a later issue to nudge. Robert ruled on 2026-12-12 that Claude picks a look's
  strength and a later issue adjusts it (he said so of the finish, the haze and the light), and
  on 2026-12-13 that this covers the depth of field too. Tried, from stills at 960 px
  (blur at infinity at 1280 px): C at f/2.0, 1.2 and 0.8 (2.9, 4.9, 7.4 px); D at f/1.4, 1.0 and
  0.7 (4.4, 6.1, 8.7 px); E at f/1.2, 0.8 and 0.55 (3.7, 5.5, 8.1 px). At C, f/2.0 hardly showed
  and f/0.8 smeared the near frames, 0.3 to 0.5 m from the lens. At D the near wing, nacelle and
  wheel stand nearer the lens than the mark and blur more than the workshop wall behind it: at
  f/1.0 the wheel's tread was lost and the aircraft began to look like a model, so D is held to
  f/1.2. At E, f/0.55 blurred the hangar's painted mark heavily. These f-numbers are far faster
  than any real lens of these focal lengths. The plan's estimate holds on the code as built: f/2.8
  blurs infinity by 2.1 px at C, 2.2 at D and 1.6 at E.
- **The lines stay sharp** (Claude's call). Cycles does not defocus Freestyle's strokes, and
  wherever the camera has depth of field both lines modes draw the lines on the lines layer and lay
  them over the render (from route 44 on, `sc['layered_from']`; a test asks for this). The lines
  pass is the same with depth of field on and off, and the same in both modes at C. A line over a
  blurred edge is a sharp white edge beside a soft one. At C the nose propeller's line through the
  windscreen (#109) reads better than before, against soft girders. At D the engines' drawings sit
  sharp beside the slightly soft lip of the near nacelle.
- **The haze at E still reads** (Claude's call). It bends mostly what lies near the engines, which
  is in focus: it changes 23 700 pixels of E's still with depth of field and 26 800 without (by
  more than 2/255).
- **Cost.** None in render time: C 53 s against 57 s, D 120 s against 131 s, E 78 s against 82 s,
  at 1280 px and 64 samples. No blotches from the denoiser were seen in the blurred workshop or
  hangar at 64 samples, and the sweep's sample counts are unchanged.
- **Previews.** The previews' stop views (flight_deck, skin and engines `preview.py`) show the
  depth of field; their close-ups use cameras of their own and do not. The engines preview's
  `--sharp` turns it off along with the propellers' motion blur (Claude's call).
- **To render again in the next sweep:** C, D and E; the push in from route 62; the moves from C
  to D and from D to E; the first half of the move from E to F; and E's loop. Nothing else
  changes.
- **E at f/1.2, and the lens's softness at E** (#142; Robert, 2026-12-14, after the sweep). With depth of
  field the aircraft at E looked separate from the hangar behind it, the engines "impossibly
  sharp": they and their propellers lie 13.8 to 17.0 m from the camera, focused at 15.2 m, so at
  f/0.8 even their nearest and farthest points blurred by under 0.6 px of a 1280 px frame, while
  the hangar blurred by 5.5. Two changes, both Robert's:
  - **E's f-number is the other stops'**, f/1.2 ("normalize E to the other stops"), so a point at
    infinity blurs by 3.7 px of a 1280 px frame at E, not 5.5, against 4.9 at C and 5.1 at D.
  - **The render at E is softened a little**, as a lens this fast is even where it is focused: a
    Gaussian of 1.5 px of a 2560 px frame (0.75 px of 1280; `SOFTNESS`, a share of the frame's
    width, so the stills and the move frames match). Robert chose it from the sweep's master of E
    softened after the render by 0.7, 1.0 and 1.5 px, and by 1.0 px with a 15% glow, beside it
    unsoftened. It is the compositor's Blur node on the scene's layer, under the lines laid over
    it (`line_layers()`), so the drawn lines stay sharp; `go_to()` sets its size on every frame
    from `sc['softness']` and mutes it where there is none. The node's Size is not its spread:
    measured on one bright pixel, the spread is a third of the Size from 2 up and less below, none
    under 0.5 (`BLUR_SPREAD`, `soft_size()`). C and D have none, as approved. It comes and goes
    with the depth of field, eased as its blur at infinity is: up over the move from D to E, held
    through E's loop and gone over the first half of the move to F; from frame to frame it changes
    by at most 0.15 px of a 2560 px frame. The engines preview's `--sharp` turns it off too. It
    costs no render time. A still of E rendered through the build matched the chosen version (a
    mean difference of 2.0 of 255 over the engines, against 3.4 from the unsoftened master).
  - **Tried and set aside** (Robert, 2026-12-14). Robert saw the cut-out look in E's loop and
    asked whether the shake, held still through each shutter, wanted the motion blur it would
    have on film. Rendered (E's loop at 2560 px around the engines, 64 samples, beside the sweep's):
    the shake blurred, the airframe on its gear and the camera's, measured as sharp as the sweep
    (edge strength 0.996 of it over the starboard engine): the shake is slow, and over the 0.2
    frame shutter the engines move about 0.3 px of 2560. Adding a buzz of each engine on its
    mount at its firing frequency (52 Hz, ±0.45° about the thrust line, about 5 mm at the cylinder
    heads), blurred, made it 0.980, and shows as a shiver at 4 a second; the softness makes it
    0.715. Neither reaches the still. Robert: "the softness is the only effect that helps". The
    code is kept outside git, in `renders/lens-soft/loop-motion-blur-and-buzz.patch`, should a
    later pass want it.
  - **To render again:** E and its loop, the move from D to E and the first half of the move from
    E to F.

## The frame bucket (#36)

Written by Claude for issue #36 (2026-12-14). The code is `scripts/bucket.mjs` and
`scripts/upload-frames.mjs`.

- **The bucket and its address.** The frames are in Cloudflare R2's `tin-geese-public`, served at
  `https://frames.tingeese.dev` through R2's custom domain. Its `r2.dev` address stays off: it is
  rate limited and not for a live site. An R2 custom domain must be on a zone in the same
  Cloudflare account, and a partial (CNAME) zone needs the Business plan, so `tingeese.dev`'s DNS
  moved from Namecheap to Cloudflare's free plan, with Namecheap still the registrar (Robert,
  2026-12-14). The GitHub Pages records and `www` are DNS only, not proxied, so GitHub issues the
  site's certificate as before; the mail records came across unchanged.
- **Versions.** One folder per version, `v1/`, `v2/`, holding what `npm run frames:encode` writes:
  the frames, `manifest.json` and `sizes.json`. A version is never changed once uploaded, so a
  page still cached in a browser keeps the frames it names. A new render is a new version, and the
  page's `data-frames` and first still move to it in the same PR. Folders not named `v` and a
  number are scratch folders, for trying an upload, and are deleted after. `v1/` is the render in
  `renders/sweep/` (64 samples, lines `single`, AVIF: 767 frames, 51.3 MB), uploaded by Robert
  (2026-12-14).
- **Headers.** Every object is uploaded with the content type of its extension and
  `Cache-Control: public, max-age=31536000, immutable`, the manifest too, since its folder never
  changes. A cache rule on `frames.tingeese.dev` makes everything there eligible for Cloudflare's
  cache, using those headers (Cloudflare does not cache `.json` by default). R2 sends
  `Vary: Origin`, and Cloudflare keeps a copy per `Origin`, so a copy cached for a request without
  one (and with no CORS header) is never served to the page: tried on a scratch upload
  (Claude, 2026-12-14).
- **CORS.** The player fetches the manifest, so the bucket's CORS rule lets `https://tingeese.dev`
  and `https://www.tingeese.dev` GET and HEAD it, and `http://localhost:8000`, for `npm run serve
  -- --bucket`. The images load without CORS (`<img>` and `new Image()` with no `crossorigin`):
  the player only draws them, and never reads their pixels, so they need no CORS header, and a
  cached response without one can never break them.
- **Upload.** `npm run frames:upload -- v1 --from DIR` uploads a folder through R2's S3 API, with
  an R2 API token with Object Read & Write on the bucket alone, from the environment
  (`R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`), never written down. It stops if
  the version already holds anything; `--resume` finishes an upload that stopped, and stops if
  anything there differs. The manifest goes last, so a version is playable only once it is
  whole. It signs its own requests (AWS Signature Version 4, checked against AWS's published
  example) rather than taking the AWS SDK as a dependency for four calls.
- **Checking what is served.** The upload ends with `--check`, which asks the site's address for
  the manifest as the page does and checks the status, the CORS header, on the first ask and from
  the cache, that Cloudflare caches it (it fails on DYNAMIC or BYPASS), the cache header, that it
  is the folder's, every tier of the first still, and, when
  the page names that version, that the page's first still is the manifest's.
- **Locally.** `npm run serve` and the checks never ask the bucket: the server serves the page with
  the bucket's version folder replaced by `/frames/` and the first still taken from the local
  manifest (`localPage()`), so the test frames, the blockout frames and the checks' "no request to
  another host" work as before. `--bucket` serves the page as it is, to play the bucket's frames.

## Milestones and issues

Owner says who does the work. "Robert" items are decisions or creative work under the brief's
rules (copy, nose art, the wordmark). Decision issues close with the decision recorded in the
brief or this plan; they change no code.

### M0. Groundwork

| # | Issue | Owner | Needs |
|---|---|---|---|
| #7 | Add CLAUDE.md with project standards, written for the repository as it stands | Claude | |
| #8 | Decide site tooling and the frame bucket (open item 10) | Robert | |
| #9 | Replace the Zola site with a static holding page, in one PR: remove Zola, the anemone submodule, the About page, the retired goose logo images, the email-obfuscation shortcodes and tracked `.idea/` files; add `index.html` with the current home page's text and contact link, no logo; a redirect from `/about/` to `/`; a CI job that validates the HTML on PRs into `develop` and publishes to `gh-pages` only from `main`; CLAUDE.md updated | Claude | #7, #8 |
| #10 | Add Playwright and axe checks, run locally and in CI on PRs into `develop`, passing on the holding page | Claude | #9 |

The About page's text stays in git history for the portfolio site.

### M1. Decisions

| # | Issue | Owner | Needs |
|---|---|---|---|
| #11 | Find reference drawings; choose the aircraft and variant (item 1). Decided: Ford Trimotor 5-AT-B (Robert, 2026-12-06); sources in `design/reference-drawings.md` | Robert, Claude researches | |
| #12 | Frame aspect ratio, safe area per camera, resolution tiers, and whether phones reuse frames (item 5). Decided: 1.44:1 frames, 3:2 safe box, phones get their own stills (Robert, 2026-12-06); see Frame format | Robert | #11 |
| #13 | Structure at B: line drawing or rendered material (item 3). Decided: rendered material (Robert, 2026-12-06) | Robert | |
| #14 | Where the workshop changes to the hangar (item 4) | Robert | |
| #15 | Behaviour on scrolling back from the takeoff, and replay (item 6). Decided: the camera goes back along the empty runway to the aircraft at the start of the roll; the takeoff replays (Robert, 2026-12-06); see Decisions | Robert | |
| #16 | Scope of the first release (item 7). Decided: the full site, stills and every camera move; no stills-only release first (Robert, 2026-12-06); see the top of this plan | Robert | |
| #17 | Who draws the nose art (item 11). Decided: the nose art is the wordmark, drawn under #18 (Robert, 2026-12-06) | Robert | |
| #18 | Wordmark and lettering typeface (item 9). Decided: wordmark in Josefin Sans SemiBold, frame lettering in Barlow Condensed, body text in Barlow (Robert, 2026-12-06), chosen from typeset options in `design/wordmark-options.html`; the wordmark is also the nose art; font files in `site/fonts/` | Robert, Claude sets options | |
| #19 | Copy for the six stages, the takeoff and the title block (item 8). Decided: settled as the page is built, decisions in `design/copy.md` (Robert, 2026-12-06) | Robert | |
| #20 | Link target for "drawn by" (item 12). Decided: no link; Robert's name is plain text, to be revisited when a link is needed (Robert, 2026-12-06) | Robert | |

### M2. Page shell (test frames, no aircraft)

Each of these leaves a page that works without frames, passes axe and respects reduced motion.

| # | Issue | Owner | Needs |
|---|---|---|---|
| #21 | Static layout replaces the holding page: frame lines, scene box with a text alternative for each stop, right column, revision table, title block, stops as HTML with the mockup's placeholder copy, self-hosted fonts | Claude | #10 |
| #22 | Scroll behaviour: settle on stops, current-stop tracking, revision table as navigation, arrow keys, Page Up/Down, Space, Home, End | Claude | #21 |
| #23 | Frame player and manifest format: play frames by stop, move at its own pace to the newest stop, cross-fade on jumps and fast scrolls, a separate move for each direction between F and the takeoff, stills only with reduced motion; script that makes numbered test frames | Claude | #22 |
| #24 | Loading order: first still in the HTML, stills next, frames between after, nearest loaded frame drawn; no loading screen | Claude | #23 |
| #25 | Overlays: blue and grid feathering by stage, dimension lines and view labels at A and B, camera caption; no transitions with reduced motion | Claude | #22 |

### M3. Blockout (GPU machine)

| # | Issue | Owner | Needs |
|---|---|---|---|
| #26 | Blockout model script and camera path, A through takeoff and the return along the empty runway, including the long-lens approach for A and B; renders every stop | Claude | #11, #12 |
| #27 | Render the blockout frames, play them in the page locally, review the moves; list the parts seen close up. Frames stay out of git | Claude, Robert reviews | #23, #26 |

### M4. Model and scene (GPU machine)

Each of these replaces blockout shapes with finished ones. The script renders every stop after each.

| # | Issue | Owner | Needs |
|---|---|---|---|
| #28 | Drawn and real from one model: parts not yet built render as white lines | Claude | #13, #27 |
| #29 | Airframe from the drawings: fuselage frames, truss, wing and tail structure | Claude | #28 |
| #30 | Flight deck: controls and instruments for C | Claude | #29 |
| #31 | Corrugated skin, glazing, invented registration and livery, "Tin Geese" lettering | Claude | #18, #29 |
| #32 | Engines and propellers: slide into place, spin up, motion-blurred propellers in the loops at E and F; with them, the nose as an open engine bay in place of the nose deck's faceted sheet, and the main landing gear (Robert, 2026-12-08) | Claude | #29 |
| #61 | Engine-running loops at E and F, with a pause control; reduced motion shows stills | Claude, Robert reviews | #23, #24, #27 |
| #33 | Surroundings: workshop, hangar, runway with the painted address | Claude | #14, #27 |
| #34 | Place the nose art: the mark (a goose and the wordmark), on the nose and on the hangar's gable (Robert, 2026-12-11) | Claude | #17, #18, #31 |
| #65 | The structure's metal: finish, wear and edges, so it reads as real duralumin at B, the push in and C | Claude, Robert reviews | #29 |
| #66 | The structure's rivets, gusset and fitting plates, wing fittings and bolted brackets | Claude, Robert reviews | #29 |
| #78 | Finish the surroundings, close to photo-real, with the aircraft on the apron at E; the umbrella for #80 to #84 | Claude, Robert reviews | #33 |
| #80 | The aircraft on the apron outside the hangar at E | Claude, Robert reviews | #33 |
| #81 | Photo-real procedural materials for the surroundings | Claude, Robert reviews | #80 |
| #82 | Detail in the workshop at C and D | Claude, Robert reviews | #81 |
| #83 | Detail on the apron and in the hangar at E | Claude, Robert reviews | #81 |
| #84 | Detail on the runway at F and the takeoff | Claude, Robert reviews | #81 |
| #89 | Speed up the cross-fade from the workshop to the apron | Claude, Robert reviews any visible change | #81 |

### M5. Render and release

| # | Issue | Owner | Needs |
|---|---|---|---|
| #35 | Render pipeline: stills and frames per resolution tier, encode to WebP or AVIF, write the manifest, measure the size; run once on the whole sweep at a smaller size, for Robert's review (Robert, 2026-12-11) | Claude | #12, #28, #29, #30, #31, #32, #33, #34 |
| #100 | The review's changes: Robert's 34 notes on #35's sweep, the umbrella for #101 to #118; then the sweep rendered again for a second review (Robert, 2026-12-11) | Claude, Robert reviews | #35 |
| #101 | Flight deck: the centre post drawn, the frames trimmed at the sills, the pen removed | Claude, Robert reviews | #35 |
| #102 | Surroundings: the near lamp unseen, the hangar's wall closed to its roof, rounded kerbs, the equipment laid out again | Claude, Robert reviews | #35 |
| #103 | Main gear: tyre tread and rubber, hub bolts, the axle's end | Claude, Robert reviews | #35 |
| #104 | The camera from C to D: a straighter path and a gentler start | Claude, Robert reviews | #35 |
| #105 | The push in from B to C: longer fades for the cockpit's skin and the instruments | Claude, Robert reviews | #35 |
| #106 | Ailerons on the wing | Claude, Robert reviews | #35 |
| #107 | GET IN TOUCH! painted above the address on the runway | Claude, Robert reviews | #35 |
| #108 | The fuselage's skin on at C, before the camera leaves the flight deck | Claude, Robert reviews | #105 |
| #109 | The nose propeller's lines seen through the windscreen at C | Claude, Robert reviews | #108 |
| #110 | A light on the instruments at C | Claude, Robert reviews | #108 |
| #111 | The sheet at A and B: camera A along the aircraft's own vertical, measurements in metres, a height at B, the view labels at the lower left, the ground line on the wheels | Claude, Robert confirms the figures | #109 |
| #112 | The skin's finish, duller and less perfect; the fin's shadow at F | Claude, Robert reviews | #35 |
| #113 | The wing's skin: dimples and rivet rows at the ribs and spars | Claude, Robert reviews | #106, #112 |
| #114 | The registration on the right wing | Claude, Robert reviews | #106 |
| #115 | Heat haze behind the running engines | Claude, Robert reviews | #35 |
| #116 | Smoke as the engines start, if it fits | Claude, Robert decides | #115 |
| #117 | Chocks at the wheels from D | Claude, Robert reviews | #102, #105 |
| #118 | Depth of field at C, D and E | Claude picked, Robert approved (2026-12-13) | #101 to #117 |
| #142 | E at the other stops' f-number, and a lens softness at E, so the aircraft does not look cut out of the apron (Robert, 2026-12-14) | Claude, Robert decided | #118 |
| #38 | The production render with #35's pipeline, at full size: the stills, the camera-move frames between stops, including the takeoff and its scroll-back, and the loops; part of the first release (#16) (Robert, 2026-12-11) | Claude | #35, #100 |
| #36 | R2 bucket: set up, custom domain (check the Cloudflare DNS requirement), cache headers, CORS, upload script; upload the first release's frames and point the page at them in the same PR | Claude, Robert creates the account | #8, #35, #38 |
| #37 | First release: Robert's copy from `design/copy.md` in place, merge `develop` into `main`, check tingeese.dev | Claude, Robert approves | #16, #19, #36, #38 |

### M6. After the first release

| # | Issue | Owner | Needs |
|---|---|---|---|
| #39 | Phone views (required; before the first release, Robert, 2026-12-21) | Claude | #12 |

## Branches

Feature branches start from `develop` and their PRs merge into `develop`. Merging `develop` into
`main` is a release to production, done only at the first release (issue #37) and later releases
(Robert, 2026-12-06). The live site stays on the current Zola build until then.

## Labels

Proposed, in addition to GitHub's defaults: `decision` (needs Robert), `page` (HTML, CSS, script),
`aircraft` (Blender and renders), `needs-gpu`, `content` (copy and art).

## What this plan does not settle

- Timing. No estimates are given until the reference drawings are found (issue #11), because the
  aircraft track's size depends on them.
