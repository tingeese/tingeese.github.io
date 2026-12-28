# Tin Geese LLC site

The site at tingeese.dev: one page about the company, with a short legal page beside it, built around an early aircraft that is
drawn and then built as the visitor scrolls. It is plain static files in `site/`: the layout,
scroll behaviour, scene overlays and frame player, with Robert's copy. `main` is the live site;
the first release (#37, 2026-12-21) replaced the old Zola site. The scene box names a version of
the frames in the bucket at
frames.tingeese.dev; locally it plays test frames or another folder in its place.

- `design/design-brief.md`: what the redesign is and the rules it follows. **Read it before
  designing, building or writing anything for the page.**
- `design/implementation-plan.md`: how the work is split, with the GitHub issue for each step
  (#7 to #39, milestones M0 to M6). Read it before starting an issue.
- `design/copy.md`: the page's copy, one section per stop and the title block, with what each must
  say and the facts Robert has to confirm. Only its **Copy** blocks are Robert's words.
- `design/page-flow-mockup.html`: the agreed layout and scroll behaviour. Its scenes and copy are
  placeholders and none of them ship.

Decisions go in the brief or the plan, with who made them and the date, as "(Robert, 2026-12-06)".
Not here: this file holds standing rules only.

## Hard limits

These come from Robert and from the brief. Ask before going near any of them.

- **No AI-generated art.** Creative elements are made by people: the nose art, the wordmark, any
  illustration. Script-built models and simulations of real objects and materials are allowed,
  such as the Blender model of the aircraft. Claude may set the wordmark, which is also the nose art,
  in existing typefaces as options; Robert chooses, and Claude draws no letterforms of its own.
- **Nothing delays information.** No animation or interactive element stands between a visitor and
  the text. The text is ordinary HTML, on screen when the visitor arrives at a stop. No loading
  screen. Scrolling is never ignored.
- **One aircraft, in one place.** Every change of view is the camera moving. The aircraft never
  moves on the page, except along the runway in the takeoff.
- **Markings.** No pin-up nose art. No real airline's markings, no surviving aircraft's
  registration, no Ford logo.
- **The copy is Robert's.** Copy Claude writes is placeholder and is marked as such. This includes
  any statement about terms, prices or what the client owns.
- **No third-party requests from the page.** Fonts, scripts and styles are served from this site;
  frames from the site's own bucket.
- **Accessibility and reduced motion.** Every feature works by keyboard, passes axe, and with
  reduced motion set shows stills only. A feature lands with this done, not in a later pass.
- **Robert's own history belongs on his portfolio site,** not on this one, beyond the little the
  copy in `design/copy.md` says.

## Git and PRs

- **Branches.** Start every branch from `main`, and open its PR into `main`. `develop` is retired
  (Robert, 2026-12-21; before that, work went through `develop` and
  `main` took releases from it). Merging a PR into `main` is a release to production: CI
  publishes the site as soon as it lands, so a PR is ready only when the change can go live.
- **Every PR leaves `main` clean.** One issue per PR. After it merges, `main` builds, every
  check passes and the page works. No PR relies on a later one to fix what it broke. Replacing
  something lands in the same PR as its replacement (Robert, 2026-12-06).
- **Signed commits.** `main` requires verified signatures on every commit a PR brings in, so
  every commit on a PR branch must be signed. A squash merge is signed by GitHub.
- **Closing issues.** "Closes #n" in the PR closes the issue when it merges into `main`.
- **No PR with open questions.** Don't open a PR, or push to one, while you have an open question
  about the design, the copy, the scope or whether a check really passed. Ask first.
- **Rebase, don't merge.** Rebase on `main` before pushing (`git fetch origin main && git
  rebase origin/main`), then push with `--force-with-lease` if the branch was pushed before.
  Never merge `main` into a branch.
- **Keep this file true.** A PR that changes how the site is built, run or checked updates this
  file in the same PR.

## Building and checking

The site is plain static files in `site/`, served as they are: no site generator and no build
step. `site/CNAME` holds the custom domain. The icons, `site/favicon.svg`, `site/favicon.ico` and
`site/apple-touch-icon.png`, are the mark's goose, blue with its yellow shade, on the grey of the
hangar's corrugated cladding, drawn by `npm run favicon` (`scripts/favicon.mjs`), which scales,
places and mirrors the outline and changes nothing else in it; run it again if the goose or the
page's colours change. `site/404.html` is the page GitHub Pages serves, status 404, for any
address it has no file for, at any depth (so every URL in it starts at `/`), and so for the old
Zola site's pictures too; it is a blank sheet in CSS and SVG, with nothing rendered for it, and
`noindex`. `site/legal/index.html` is the legal notice and privacy policy, linked from the takeoff
and the 404 page and sharing the 404 page's styles; its wording is approved copy (`design/copy.md`,
The legal page), and it says the site has no cookies, analytics or ads, so adding any of them, a
form or a new kind of provider changes it in the same PR. `site/robots.txt` lets search engines, AI search indexes and assistants fetching a page
for a person crawl, and keeps out AI training crawlers by name, with a content signal saying the
same (Robert, 2026-12-21); `site/sitemap.xml` lists the page and
the legal page. The page's Open Graph and X card
tags point at `site/social.jpg`, 1200 × 630, a crop of a still's master made by `npm run social --
MASTER` (`scripts/social-image.mjs`); make it again from the new masters when the page moves to a
new version of the frames. `site/js/stops.js` is the page's script: it tracks
the current stop, marks it in the revision table and title block, moves between stops by keyboard,
and fires a `stopchange` event naming the stop the page is going to, for the frame player and the
overlays; snapping to stops is CSS.
`site/js/currency.js` shows A's prices, written in dollars, in euros at the same numbers when
the visitor's time zone uses the euro; `tests/currency.spec.mjs` checks it.
`site/js/frames.js` is the frame player: it reads the manifest the scene box names in
`data-frames`, a version folder in the bucket (below), and draws stills and camera moves on a canvas behind the overlays. Its manifest
format and rules are in the plan (Frame player and manifest, and Loading order); with no manifest
it does nothing. Phones play the moves like any other screen. When the visitor asks to save data
(Save-Data or `prefers-reduced-data`) it cross-fades between stills and loads no move or loop
frames; on a slow connection (2G or under 1 Mbps by `navigator.connection`, or the moves' first
frames arriving at under 2 a second) it does the same for the moves, and sets `data-stills` on
`.scene` to say why (the plan, Frame player and manifest). The first stop's still is an `<img class="first">` in the scene box, so it loads
with the page; its `srcset` names the manifest's first still, and its `sizes` follows the scene
box's CSS, the phone layout's included, so change them with `data-frames` or the layout.
Until the visitor's first key, wheel, touch or click it loads the stills and only the moves and
loop at the stop on screen; the rest load after it (Robert, 2026-12-28).
While it runs it sets `data-player` and `data-rest` on `.scene`, so the dimension lines wait
for a move to end. At E and F it plays the manifest's engine loops while the scene rests there,
and shows the scene's Pause button (`.loop-toggle`, the one part of the scene box not hidden from
assistive technology); with reduced motion it shows neither.
`site/js/overlays.js` drives the overlays on the scene (the blue and grid feathering by stage, the
dimension lines at A and B, the camera caption, which names the view) by setting `data-stage`,
`data-rest` and `data-fade` on `.scene`; their look and fades are CSS, and the dimension lines
are SVG in frame coordinates in `site/index.html`, grouped by what each measures, set to the
model's numbers in `blender/sheet.json` (below). `site/fonts/` holds the self-hosted fonts, one
folder per family with its `OFL.txt`; keep each licence next to its files.
`site/index.html` preloads Barlow 400, the body text's font, and no other (the plan, Fonts). Node (version in
`.nvmrc`) is used only for development checks and for making the frames; the page has no runtime
dependencies.

- **Run it:** `npm run serve`, then open http://localhost:8000. `scripts/serve.mjs` serves `site/`
  the way GitHub Pages does (a folder serves its `index.html`; a folder without its trailing slash
  redirects; an address with no file answers 404 with `site/404.html`). It also serves the git-ignored `frames/` at `/frames/`, standing in for the bucket:
  the HTML it serves names `/frames/` in place of the bucket's version folder, with the first
  still that folder's manifest names (`scripts/bucket.mjs`), so neither it nor the checks ask the
  bucket. `npm run frames:test` writes numbered test frames and their manifest there.
  `npm run serve -- --bucket` serves the page as it is, playing the bucket's frames.
  `npm run serve -- --frames DIR` serves another folder at `/frames/` instead, such as the
  blockout frames in `renders/blockout/frames`; add `--bare` to leave the blue and grid off the
  scene, to see the frames whole.
- **Check it:** once, `npm ci` and `npx playwright install chromium firefox webkit`; then
  `npm run check`. Playwright makes the test frames first (`tests/global-setup.mjs`). That runs
  three checks:
  - `npm run check:faces`: Node's test runner on `scripts/*.test.mjs`. It checks the instrument
    faces script (below): every instrument and placard in `instruments.json` has a drawing, a face
    renders at 4096 px with alpha, the plate and the registration, the fuselage's and the wing's,
    read NC2021, the runway reads GET IN TOUCH! above its address, both lines whole, the
    workshop's lettering is the approved wording, the mark (#34) is the published goose with TIN
    GEESE in Josefin Sans, and no face carries a maker's name. It also checks the frame encoder
    (below) against small sets of masters it makes: the tiers chosen, every tier of every frame at
    its size, the manifest, the stop on a master that is missing or the wrong size, and the
    measured sizes. And `scripts/sheet.test.mjs` checks the sheet at A and B (#111): the dimension
    lines, A's centreline and B's ground line in `site/index.html` against `blender/sheet.json`,
    and the figures lettered. A change to the model that moves a line fails it until the page
    follows. `scripts/bucket.test.mjs` checks the frame bucket's code without the bucket: the
    request signing against AWS's example, the page naming a version folder with its first still
    at every still tier, the local server's rewrite, and the files an upload sends.
  - `npm run check:html`: html-validate on every HTML file in `site/` (`.htmlvalidate.json`).
  - `npm run check:browser`: Playwright (`playwright.config.mjs`, tests in `tests/`) in Chromium,
    Firefox and WebKit. For each page it checks that axe passes in light and dark and with
    reduced motion, that no request goes to another host, that the text is on screen on
    arrival, that every link is reachable by keyboard with a visible focus outline, and that
    nothing animates with reduced motion. It also checks the `/about/` redirect. A new page is
    added to `pages` in `tests/site.spec.mjs`; a new feature adds its own keyboard and
    reduced-motion tests in the same PR. `tests/meta.spec.mjs` checks what crawlers and link
    previews see: the 404 page at missing addresses (the old site's among them), robots.txt
    (search, assistants and training crawlers), the sitemap, and the preview tags with their
    image's size. `tests/layout.spec.mjs` checks the layout at desktop
    sizes from 1280 × 640 to 3440 × 1000, and at phone sizes on end and on their side from 320 × 568
    to 932 × 430 (the phone view, #39): the scene box stays between 1.2:1 and 1.8:1, each stop's
    text fits beside the sheet, every stop describes its scene, the revision table's links
    are large enough to press (24 px, axe's `target-size`), no focused link is hidden under the
    sheet, and the lettering at A and B is inside the scene box and clear of the caption.
    Copy that no longer fits fails it.
    `tests/scroll.spec.mjs` checks the scroll
    behaviour with and without reduced motion: the page settles on stops, the current stop is
    marked (on arriving by a link, without waiting for a scroll event), the keys move between
    stops and take focus with them, and moves are instant with reduced motion. `tests/overlays.spec.mjs` checks the overlays at every stop: the blue and
    grid by stage, the dimension lines only at A and B, the caption, the figures at A and B, on
    the sheet and in each stop's description, that they follow the keys,
    that arriving by link or reload fades nothing, and that changes are instant with reduced
    motion. `tests/frames.spec.mjs` checks the frame player against the test frames:
    stills on arrival, moves forwards and backwards, a move ending on time, in fewer animation
    frames than a frame-paced move needs, when every frame costs 400 ms (#138), the takeoff and its
    own return, cross-fades on jumps, the newest stop during a move, the tier chosen, moves on a
    phone, stills only when saving data or on a slow connection, said or measured, stills only
    with reduced motion, an empty scene box with no manifest, the dimension lines waiting for a
    move to end, and the engine loops at E and F: the loop, waiting for the stop's still before it
    starts, the Pause button by keyboard and with axe, reduced motion, and leaving a loop.
    `tests/loading.spec.mjs` checks the loading order: the first still in the HTML matches the
    manifest, shows without script and is taken over by the player, the stills load nearest
    first, then every fourth frame, then the rest, then the loops, only the current stop's moves and
    loop load until the visitor moves, and the nearest loaded frame is drawn.
- **CI** (`.github/workflows/site.yml`) runs `npm run check` on every PR. On a push to `main` it
  runs the check and then publishes `site/` to the `gh-pages` branch, which is the release.

Run the checks locally
before opening a PR and before each later push with new work, and say in the PR that they passed.

## Frames, renders and GPU work

- **No rendered frames in git.** Frames live in the bucket, versioned by folder (`v1/`, `v2/`).
  Test frames and blockout frames are written to git-ignored folders. The one exception is the
  link preview's `site/social.jpg`, a small crop of a still that the page itself serves. Blender scripts and the
  small source files they need are in git.
- **The model script renders every stop.** It is `blender/aircraft.py` (Blender 5.3). Parts not yet
  detailed stay as blockout shapes, so the whole sequence can be rendered after any issue. It builds
  the aircraft, its surroundings and the camera path, and renders a still at every stop with Cycles
  on the GPU. Parts not yet built at a stop are drawn as white lines by Freestyle, on blueprint blue
  at A and B; a new part goes in the build group of the stop where it is built (the plan, Drawn and
  real). There are two exceptions. The flight deck's finished skin and glazing are in a collection
  of their own outside the build groups (`BUILD`) and fade in on the systems group's schedule over
  the push in, as the drawn fuselage's forward piece fades out. The body (the fuselage's skin aft of
  the flight deck, the cabin door and windows, the wing-root fairing and the tail) is the skin
  group's but is built at C, out of view at the end of the push in, on a schedule of its own
  (`BODY_AT`, `FADES['body']`); the build stops with an error if any of it is in frame while it
  fades (#108). `npm run blockout` runs it headless (Blender from `$BLENDER`, else
  `/Applications/Blender.app`) and writes to the git-ignored `renders/blockout/`:
  `stills/<stop>.png`, and `timeline.json` with each stop's frame, each move's and each loop's frame
  range and whether each stop's subject sits in the safe box. It also writes the sheet's numbers
  (#111: the extreme points the dimension lines at A and B stand at, B's ground, and what each line
  measures beside its figure) into `timeline.json` and into the tracked `blender/sheet.json`, on
  every full build, and prints them: commit the file with the change that moved it, and set the
  page's SVG to it. The lines are drawn one of two ways
  (`-- --lines`): `composite`, the default, for development renders, draws them on a view layer of
  their own without the rivets and bolts and lays them over the render (which leaves out the skin's
  stand-ins, #31), which is fast but lets the lines show through the fasteners; `single`, for the
  final render (#35, #38), draws them in the same render, as the design intends, and is slow from A
  to the push in (the plan, Lines for development and final renders). In both, the corrugated skin
  (#31) and its rivets, the engines (#32) and the flight deck's glass (#109, so the glass hides no
  lines) are in no line computation (the flight deck's corrugated sheet stays in: it lies inside its
  stand-in). From early in the push in, where the flight deck's glazing is first there (#109), until
  the engines land, `single` renders two layers, as `composite` does, drawing the lines on the lines
  layer, with the fasteners, and laying them over the render. `-- --save` also saves the `.blend`.
  `-- --frames` renders the masters for the page's frames instead (the render pipeline, below). The
  script's docstring lists the other options. Its design, including why the camera cuts from
  orthographic to perspective after B, is in the plan (Blockout model and camera path). The camera
  has depth of field at C, D and E, keyed on every frame and focused on the panel, the mark and the
  engines, with one f-number per stop (`DOF`), and none at A, B, F, the takeoff or the return; the
  drawn lines are not blurred (#118). At E the render is also softened a little under the lines,
  as a fast lens is (`SOFTNESS`, the compositor's `softness` blur, set by `go_to()`, #142). Beyond the skin's and the engines' tests (below) and the
  camera's, `blender/test_camera.py` (the move from C to D, the return, the near clip plane, the
  cameras at A, B and F, which are fitted without the propellers' blades, #109, camera A along the
  airframe's vertical with the propellers edge-on, the sheet's numbers and the tracked file, #111,
  and the depth of field: off through the cut after B and from F on, on the subject at C, D and E,
  without a step from frame to frame, held through E's loop, and the softness at E with it; run it headless like those, before a
  PR that touches the camera or the propellers' angles), there is no automated check for it: read
  its safe-box report and look at the stills. `-- --check-split` is the one test it runs on itself:
  it renders A and B at 64 samples with the drawn fuselage whole and split at the flight deck, the
  hidden lines unbroken (#76), and fails if their lines differ, line pixels in one drawing with
  none of the other's beside them (#30; it compares the lines alone, since the rendered images vary
  a little from run to run, #32).
- **The render pipeline** (#35, the plan, The render pipeline) makes the frames the page plays, in
  two commands. `npm run blockout -- --frames` renders lossless masters, 16-bit PNG, into
  `renders/blockout/masters/` (or `--out DIR`'s): the stills and the engine loops at `--width` and
  every move's frames at `--move-width`, each rendered once, with `sequence.json` saying what the
  set is and a line in `render-log.jsonl` for every frame's render time. `--stops`, `--moves` and
  `--loops` choose what is rendered, and `--resume` skips the masters already there, to carry on a
  render that stopped or to share a set between machines; without it every frame asked for is
  rendered again. No frame is rendered in Cycles' tiles (`TILE` in `aircraft.py`, larger than any
  frame): a tiled frame of two view layers comes out not denoised. `npm run frames:encode`
  (`scripts/encode-frames.mjs`, which uses `sharp`) then scales each master to every tier of the
  plan's Frame format that is no wider than it, encodes AVIF (or WebP, with `-- --format webp`), and writes the
  frames, the manifest the frame player reads and
  `sizes.json` (each tier's files and bytes, and what a visit downloads) into
  `renders/blockout/frames/`: play them in the page with `npm run serve -- --frames
  renders/blockout/frames --bare`. It stops if a master is missing or the wrong size
  (`-- --allow-missing` writes the manifest anyway, to look at part of a sweep), and encodes only
  what is missing or older than its master or the script. Its header lists the options.
- **The frame bucket** (#36, the plan, The frame bucket) is R2's `tin-geese-public` at
  `https://frames.tingeese.dev`, one folder per version (`v1/`), never changed once uploaded: a new
  render is a new version, and the page's `data-frames` and first still move to it in the same
  PR. `npm run frames:upload -- VERSION --from DIR` (`scripts/upload-frames.mjs`) uploads what
  `npm run frames:encode` wrote, with each object's content type and a year's immutable cache, the
  manifest last, and then checks what the site's address serves (`-- --check VERSION` alone).
  It needs `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY` in the environment, from
  an R2 API token Robert holds; never write them into a file. It stops if the version holds
  anything already (`--resume` finishes a stopped upload). `--delete FOLDER` deletes a scratch
  folder, never a version. The bucket's CORS rule, the cache rule and the DNS are in Cloudflare's
  dashboard, set up by Robert; the plan says what they are.
- **The flight deck** (#30, the plan, The flight deck) is built by the modules in
  `blender/flight_deck/`, which `aircraft.py` imports: one per component (`panel`, `instruments`,
  `controls`, `pedals`, `pedestal`, `seats`, `overhead`, `cables`), each with a `build(deck)`, and
  the shared `layout.py` (where every part goes, and camera C), `instruments.json` (the instruments
  and placards), `materials.py` and `check.py`. A light of the flight deck's own by camera C,
  unseen and lighting the flight deck's parts but the panel's grey sheet, lights the instruments
  from the push in to the move into D (`aircraft.panel_light()`, #110).
  `blender/flight_deck/preview.py` builds the scene with one component (or `--part all`) and
  renders it at C and in a close-up; `--check` also checks that its parts are inside the fuselage
  and clear of camera C. Its docstring lists the options. Its tests run headless: `$BLENDER -b
  --factory-startup --python-exit-code 1 --python blender/flight_deck/test_flight_deck.py` (the
  windscreen's drawn centre post, and the frames and sill longerons against the sill ledges and
  head rails, #101; the light on the instruments, #110). It prints `ok <name>` per test and exits
  1 on a failure. It is not part of `npm run check`: run it with the skin's before a PR that
  touches `blender/`. The preview does not draw the faces: run `npm run faces` first, or it leaves
  the parts whose images are missing plain, where a full build of `aircraft.py` stops with an error.
  The environment variable `PANEL_FACES` names another folder of faces. The instrument faces,
  needles, placards and the plate are drawn by `scripts/instrument-faces.mjs` as SVG and rendered by Playwright's Chromium into the git-ignored
  `renders/faces/`, with masks and `faces.json`; `npm run faces` makes them (`-- --sheet FILE` also
  writes a contact sheet), and `npm run blockout` makes them first when they are missing or older
  than the script, `instruments.json`, `layout.py` or the fonts it uses. The same script draws the
  registration painted on the skin (#31), NC2021, with its mask, on the aft fuselage
  (`registration`) and, at a size of its own, on the top of the starboard wing
  (`registration_wing`, #114), and the mark (#34, below). Their
  type is Barlow Condensed, the registration's Barlow SemiBold
  (`site/fonts/barlow/Barlow-600.woff2`) and the mark's Josefin Sans, all from `site/fonts/`; a font
  used only in renders would go in `blender/fonts/`, one folder per family with its licence, but
  none is yet. A full build of `aircraft.py` stops with an error when either registration's or
  the mark's image is missing too; the previews paint none.
- **The mark** (#34, the plan, The mark) is the goose and the name TIN GEESE, as Robert chose them
  from `design/mark-options.html`. The goose is a person's drawing, `blender/brand/goose.svg`
  (source and licence in `blender/brand/SOURCE.md`): scale, place and mirror it, and change nothing
  else in it. `scripts/instrument-faces.mjs` draws three images of the mark with their masks, sized
  by their entries in `instruments.json`: `mark_nose` and `mark_nose_starboard`, which the skin's
  material paints on the nose's two sides (`skin/materials.py`, `MARK`), and `mark_hangar`, which
  the north gable's cladding carries as signwriter's paint (`surroundings/hangar.py`,
  `sign_box()`), along a curve of the roof's own. `npm run blockout` draws them again when the
  goose or Josefin Sans changes.
- **The skin** (#31, the plan, The skin) is built by the modules in `blender/skin/`, which
  `aircraft.py` imports: one per part (`fuselage`, with the flight deck's finished skin and the
  cabin door; `wing`, with the ailerons (#106), the tail and the wing-root fairing; `glazing`, the
  cabin windows' frames and every pane), each with a `build(skin)`, and the shared `common.py` (the
  corrugation, the stand-ins and the cabin windows' places), `materials.py` (the metal and its
  weathered finish, #112, whose strength is the one constant `FINISH`; the wing's quilting along
  its ribs and spars, #113, whose depth is `QUILT`; the band, the registration, on the fuselage
  and the starboard wing's top (#114), the glass and the windows' frames) and `check.py`. The
  corrugated skin is in the skin group but in no drawing: the drawing keeps the smooth skins as
  clear stand-ins pushed out past the crests, in `skin stand-ins` under `lines`, and the lines
  layer leaves out `corrugated skin` and `skin fasteners`; the flight deck's finished skin
  (`flight deck corrugated`) lies inside its stand-in and stays in. The body's rivets are
  `skin_body_rivets`, the wing's `skin_rivets` (#108).
  `blender/skin/preview.py` builds the scene with one part (or `--part all`) and renders it at D
  and in the part's close-up (`--close NAME` picks another, such as `registration`, or
  `registration_wing` with `--stop complete`; `--stop NAME` renders at another stop instead, such
  as `complete` for the ailerons in the sun); `--check` also checks that the structure is inside
  the skin's inner face (but for the structure built outside it and the known pierces,
  `check.EXEMPT` and `check.KNOWN`) and that the stand-ins cover the skin. Its docstring lists the
  options. Its tests run headless, one file per module:
  `test_skin.py` (common.py and the plumbing in `aircraft.py`), `test_fuselage.py`,
  `test_wing.py`, `test_glazing.py` and `test_livery.py` (the band, both registrations, the
  metal's finish and the wing's quilting), each
  with `$BLENDER -b --factory-startup --python-exit-code 1 --python blender/skin/test_NAME.py`;
  each prints `ok <name>` per test and exits 1 on a failure. They are not part of
  `npm run check`: run them all before a PR that touches `blender/`.
- **The engines** (#32, the plan, The engines, propellers and landing gear) are built by the modules
  in `blender/engines/`, which `aircraft.py` imports: one per part (`nacelle`, the wing engines'
  nacelles, struts, exhaust pipes and gauges and all three engine mounts; `nose`, the nose's open
  bay; `gear`, the main gear; `radial`, the three Wasp radials; `propeller`), each with a
  `build(eng)`, and the shared `layout.py` (where everything goes), `materials.py`, `check.py`,
  `spin.py` (the propellers' turn and motion blur), `haze.py` (the heat haze behind each running
  engine, #115: clear shells seen by the camera alone, in the collection `effects` outside
  `aircraft` and the lines, shown from each engine's spin-up, their noise repeating over the 24
  frames of the engine loops), `smoke.py` (the puffs of smoke from each exhaust as its engine
  starts, #116: small volumes in `effects` beside the haze, shown from each engine's spin-up to the
  move's last frame and hidden from E on, so the still and the loops are unchanged) and
  `placeholders.py` (the blockout's shapes, built for a part that is left out). The nacelles, gear,
  bay and mounts are airframe, in the skin group, drawn by their own edges (but the main tyres,
  whose tread is cut, are drawn by plain stand-ins among the engines' stand-ins, #103); each engine
  with its propeller is the engines group: in no line computation, drawn until it lands by clear
  stand-ins (`engine stand-ins` under `lines`), it comes down onto its mount on the move into E
  (`aircraft.slide()`, with a per-engine offset in `SLIDE_OFFSETS`, as `spin.OFFSETS` has for the
  spin-up): each engine down ahead of its mount and then aft onto it (`SLIDE_AHEAD`), and its
  cowling's two halves straight down, held open like gull-wing doors, reaching their place as it
  lands and then swinging shut before E (`COWL_OPEN`, `COWL_CLOSE`; the nose's shuts `COWL_SEAT`
  ahead and then seats). Parts may pass through the airframe on the way (Robert, 2026-12-09: the
  scene does not simulate an engine install); from the landing on nothing clips, checked at every
  frame to E and through the loops (`test_engines.py`); its propeller spins up once it has landed.
  Only the blades and hubs have motion blur (`spin.flags()`, run again before each render), and the
  aircraft, the engines and their cowlings are held still through each shutter (`spin.hold()`), so
  only the turn blurs. The build stops if the camera is ever inside a haze shell that is shown, or
  within half a metre of a puff of smoke, and if a spin-up offset leaves an engine's smoke fewer
  than 10 frames (`smoke.FRAMES`). `blender/engines/preview.py` builds the scene with one part (or
  `--part all`) and renders it at E (D for the airframe's parts, or `--stop`) and in the part's
  close-up (`--close NAME`); `--check` runs the parts' own checks, `--sharp` renders without the
  blur (the propellers' motion blur, the camera's depth of field, #118, and the softness at E), `--hide` leaves objects
  out (a cowling, a fairing) and `--frame N` renders a frame of a move instead. Its docstring lists
  the options. Its tests run headless, one file per module:
  `test_engines.py` (the plumbing in `aircraft.py`, the slide and E's subject), `test_spin.py`,
  `test_haze.py`, `test_smoke.py`, `test_radial.py`, `test_propeller.py`, `test_nacelle.py`,
  `test_gear.py` and `test_nose.py`, each with `$BLENDER -b --factory-startup --python-exit-code 1
  --python blender/engines/test_NAME.py`; each prints `ok <name>` per test and exits 1 on a failure.
  They are not part of `npm run check`: run them all, with the skin's, before a PR that touches
  `blender/`.
- **The surroundings** (#33, the plan, The surroundings) are built by the modules in
  `blender/surroundings/`, which `aircraft.py` imports: one per place (`workshop`, at C and D,
  with the work going on in it from `workshop_work.py` (#82);
  `apron`, at E, which builds the hangar behind the aircraft from `hangar.py`, with the work in its front
  from `hangar_work.py`, the ground equipment from `ground_equipment.py` and the grass along
  its edges from `verge.py` (#83); `runway`, at F and
  the takeoff, with GET IN TOUCH! and the address painted on it), each with a `build(place)` and
  an `INSIDE` (the space
  the camera may be in while the place is shown), and the aircraft's stand, `stand.py` (#117):
  the chocks at the main wheels, a place with no `INSIDE` (None), shown on the main gear's build
  schedule from the move into D and held until the apron's fade out (`held()`), and
  the shared `common.py` (shapes and procedural materials) and `check.py`. `__init__.py` builds
  them, puts the multiple-scattering sky and one sun in after B, and fades each place in and out through a
  value node `shown` in its materials (`fade()`: part shown, each ray finds a surface all there or all
  clear, which renders far quicker than part-clear surfaces, #89). On every build `aircraft.py` fits the cross-fades to the
  camera path (a fade moves earlier if the camera would leave the place going before it ends) and
  stops with an error if the camera is outside a place that is shown or inside one of its objects,
  or if anything in a place meets a part of the aircraft, a propeller's disc or an engine's way down to
  its mount. The runway's two lines and the workshop's lettering are drawn by
  `scripts/instrument-faces.mjs` (`address`, which holds both lines, and the placards whose
  `where` is `workshop`, in `instruments.json`) in Barlow
  Condensed, so a full build and the surroundings' tests need `npm run faces` first, as for the
  registration. The film is rendered through AgX once
  the blueprint is gone, and through Standard before that, so the blueprint blue stays the page's
  `--paper`; the view transform can't be animated, so `aircraft.go_to()` sets it for each frame. The
  materials (#81, the plan, Finishing the surroundings) are procedural, with no image textures. The
  surfaces a resting camera is close to have real relief, cut finer by Cycles as it renders
  (`common.adaptive()`), to faces a pixel across in a frame up to 1280 px wide and to the same
  faces in a wider one (`common.dice()`, #35: cut finer, the apron was left out of a 2560 px
  render); every other surface has bump only. The
  runway's grass, weeds and rubble (#84) are instances: `growth.py` places them by reading the ground's
  own materials (`scatter.sample()`, from nodes named with `Nodes.mark()`); `treeline.py` is the hedge and trees at
  the field's edge, the same at the apron and the runway, which fades into the haze with its place:
  thousands of half-clear leaves render very slowly. `blender/surroundings/swatches.py` renders each
  material at its stop's distance and light, beside a close-up, into a contact sheet, for judging a
  change to one: `$BLENDER -b --factory-startup --python blender/surroundings/swatches.py --
  --only "runway asphalt" --out DIR`. Its docstring lists the options. The tests run headless, in
  two files, `test_surroundings.py` (the places and the sky) and
  `test_materials.py` (the materials and the relief), each with `$BLENDER -b --factory-startup
  --python-exit-code 1 --python blender/surroundings/test_NAME.py`; they are not part of `npm run
  check`: run them with the skin's before a PR that touches `blender/`.
- **The cab and nose are fitted to photographs** (#76, the plan, The cab and nose, fitted to
  photographs). `scripts/landmarks/` is a page for clicking named landmarks on reference photos:
  `node scripts/landmarks/server.mjs`, then http://localhost:8040. It reads the photos from the
  git-ignored `renders/issue-76/photos/` and saves the clicks to
  `blender/reference/canopy-points.json`. `blender/reference/solve_canopy.py`, run with Blender's
  Python (it needs numpy, not Blender), solves the cameras and the landmarks into
  `canopy-fit.json`. `blender/reference/overlay.py` renders a saved build
  (`npm run blockout -- --no-render --save --out DIR`) from those cameras, to lay over the
  photos, and from plain views (`--view`, with `--samples N` as built, in Cycles); its docstring
  lists the options. Check a change to the
  nose or cab against the overlays, not by eye. Three more scripts read a saved build:
  `poking.py` lists the flight deck's parts that poke out through its skin, which no test
  covers (`STRUCTURE=1` in the environment adds the structure); `near_camera.py MOVE` lists what the camera passes close to on a move, for a re-framed
  stop; and `frame_c.py` (no build needed) fits camera C to the interior photo's clicks, to show
  that no lens does. `blender/reference/study.py` is the plain surface through the landmarks
  that was shown before the rebuild.
- **GPU work needs a local machine.** Issues labelled `needs-gpu` need Blender with a GPU. If you
  are on a machine without one, say so at the start and do only the parts that don't render.
- **Show stills before a full render.** A full render takes long enough that Robert reviews stills
  first.
