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
render track sets the release date. Phone views (#39) still follow the first release, as the brief
defers them. The recommendation was stills first, with the moves in a second release; the page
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
  custom domain on R2 may need `tingeese.dev` added to Cloudflare, in full or as a partial CNAME
  setup: confirm in issue #36. Frames are versioned by folder (`v1/`, `v2/`) so a new render never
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
  `@font-face` rules; the wordmark's rule names weight 600 from the variable font.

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
  | D. Skin | The "Tin Geese" lettering and the nose art, whole |
  | E. Engines | All three engines and propeller discs |
  | F. Complete | The whole aircraft, clear of the band of blue at the box's edge |
  | Takeoff | The painted address, whole, with a margin |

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
  are seen in motion; this keeps about 200 of them near the brief's 15 to 40 MB, which #35
  measures. A retina 13" laptop shows a still about 2300 device pixels wide, so it gets the large
  tier.
- **Phones get their own stills.** They do not reuse the 1.44:1 frames, which a portrait box would
  crop to about half their width, cutting off the wingtips at A and F. Phones get one still per
  stop, rendered from the same cameras at an aspect ratio chosen in #39, with cross-fades only and
  no move frames.

## Frame player and manifest (#23)

Written by Claude for issue #23 (2026-12-06), from the brief's Scroll behaviour and the frame format
above; the format and the rules below are confirmed (Robert, 2026-12-06). The page code is
`site/js/frames.js`.

- **Manifest.** One JSON file, `manifest.json`, at the top of a frame folder (a bucket version
  such as `v1/`). The scene box names its URL in `data-frames`; until #36 that is
  `/frames/manifest.json`, which only the local server answers. Paths in it are relative to the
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
    ]
  }
  ```

  `format` is 1; the player ignores a manifest of any other format. Stills are keyed by the
  stop's id in the page. `{w}` is a tier's width; `{n}` is the frame number, from 1 to `frames`,
  padded to three digits. A move's frames are the ones between its two stills, not the stills
  themselves, and play in `ms` milliseconds; the camera's easing is in the render, and playback
  is even in time.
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
- **Which stop.** `site/js/stops.js` names the stop the page is going to: where a key or a link
  sent it, while that scroll is under way, so a jump is one change and not one for each stop the
  page passes. A wheel or touch scroll names each stop as the page reaches it.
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
  Its URLs are the manifest's still for the first stop: they change with `data-frames`, in #36.
  The player draws that same image, without asking for it again, and removes the `<img>` once it
  has drawn on the canvas. With no manifest it removes the `<img>` unused, so the box stays empty
  as before. It is hidden while the page is at any other stop, such as on arriving by a link.
- **Then the other stills, nearest first:** the stop the page is going to, then the next one
  down, the one up, two down, and so on. A still is not asked for again if a wider tier of it is
  loaded or loading.
- **Then every fourth frame of the moves, then the rest,** each pass taking the moves nearest
  the stop first, those leaving the stop before those arriving at it. Reduced motion stops after
  the stills.
- **A few at a time.** Six images load at once. Each time one finishes, the next is chosen from
  where the page is going now, so the order follows the visitor.
- **The nearest loaded frame is drawn.** During a move, a frame not yet loaded is replaced by
  the nearest loaded frame of the same move, counting its two stills as its ends; on a tie, the
  one behind. At rest, the stop's still in another tier is drawn until its own tier arrives, the
  nearest tier first. Until any tier of a stop's still has loaded, the box is empty at that stop
  rather than showing another stop's scene.
- **Test frames.** `npm run frames:test` (`scripts/test-frames.mjs`) writes a manifest and
  numbered SVG frames, labelled with the stop or move, the frame number and the tier, with the 3:2
  safe box outlined, into the git-ignored `frames/`. The local server serves that folder at
  `/frames/`, and the checks make it first.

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
| #32 | Engines and propellers: slide into place, spin up, blurred-propeller still | Claude | #29 |
| #33 | Surroundings: workshop, hangar, runway with the painted address | Claude | #14, #27 |
| #34 | Place the nose art: the wordmark, on the nose | Claude | #17, #18, #31 |

### M5. Render and release

| # | Issue | Owner | Needs |
|---|---|---|---|
| #35 | Render pipeline: stills and frames per resolution tier, encode to WebP or AVIF, write the manifest, measure the size | Claude | #12, #28, #29, #30, #31, #32, #33, #34 |
| #38 | Camera-move frames between stops, including the takeoff and its scroll-back, rendered and in the manifest; part of the first release (#16) | Claude | #35 |
| #36 | R2 bucket: set up, custom domain (check the Cloudflare DNS requirement), cache headers, CORS, upload script; upload the first release's frames and point the page at them in the same PR | Claude, Robert creates the account | #8, #35, #38 |
| #37 | First release: Robert's copy from `design/copy.md` in place, merge `develop` into `main`, check tingeese.dev | Claude, Robert approves | #16, #19, #36, #38 |

### M6. After the first release

| # | Issue | Owner | Needs |
|---|---|---|---|
| #39 | Phone views (required, deferred by the brief) | Claude | #12 |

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
