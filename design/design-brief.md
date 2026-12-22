# Tin Geese site redesign: design brief

Written 6 December 2026, from a design conversation between Robert and Claude.
Status: the concept is agreed. Implementation has not been planned.

This brief is for a new session that plans the implementation. It records what was decided, what
was left open, and what the mockup does and does not show.

## Purpose

- Replace the current tingeese.dev. The current site is Zola with the anemone theme, a home page
  and an About page (repo `~/Development/tingeese.github.io`).
- The page is about the company, Tin Geese LLC. It leads with custom web apps and tools. Operations
  analysis and strategy is no longer offered on its own (Robert, 2026-12-21).
- The site should show skill and creativity without delaying the information a visitor came for.
- A personal portfolio site for Robert comes later, as a separate site. This page does not
  link to it for now; Robert will revisit that when the link is needed (Robert, 2026-12-06).
  Robert's own history (Navy, Boeing, Horizon, IRSDA) belongs there, not here, beyond the little
  the copy says (Robert, 2026-12-21, `design/copy.md`).

## Robert's rules

- **No AI-generated art.** Creative elements are made by people. AI-built simulations of real
  objects and materials are allowed, as in `pulse` (`~/Development/pulse`, repo `calteran/pulse`).
  A script-built Blender model of the aircraft is within this rule.
- **No animation or interactive element that delays information.**
- **One aircraft, in one place.** Every change of view is the camera moving around or through the
  aircraft. The aircraft never moves on the page. The takeoff is the one exception, and there the
  aircraft moves along the runway.
- **No pin-up nose art.** It is off-period for a 1920s airliner and a risk on a company site.
- **Phone views are required in the final product.** ~~They are deferred.~~ They come before the
  first release (Robert, 2026-12-21). Phones are not the primary audience, and phone constraints
  do not limit the desktop design.

## Concept

The site is one page. It shows one early aircraft: the Ford Trimotor 5-AT-B, the aircraft
nicknamed the Tin Goose, which the company name comes from (Robert, 2026-12-06, issue #11). The
rest of this brief says "Trimotor".

The page opens on a blueprint line drawing of the aircraft. As the visitor scrolls, the aircraft is built in
six stages, each seen from a different camera. It ends as a finished aircraft on a runway. One more
scroll starts the takeoff, and the camera comes to rest on a "get in touch" message painted on the
runway.

Each stage of the build holds one part of what Tin Geese does. Analysis is the drawing stage, and
the later stages are the build.

## Page structure

- There is no About page and no Projects page. A short legal page, `/legal/`, holds the legal
  notice and privacy policy (Robert, 2026-12-22). Proof is given as facts inside the stage where it
  fits. `pulse` and the airline consulting are the two pieces of work the company can name today.
- **Layout (desktop):** a scene box on the left, and a column on the right holding the revision
  table, the current stage's text and the title block. White frame lines and lettering stay for the
  whole page.
- **Layout (phone), #39:** the sheet as a phone holds it (Robert, 2026-12-21, chosen from two
  mock-ups at https://claude.ai/artifact/MLhMRTDjh4urTb5nFwwpbt). On end: the revision table as a
  strip of letters across the top, the scene box under it at 1.2:1 (wider, up to 1.8:1, on short
  phones), the title block as a strip along the bottom with the wordmark, the contact and the line
  on what the company does, and each stop's text between them, settling on stops as on the
  desktop. On its side: the strip across the top, the scene box on the left, the text and the
  title block's strip on the right. ~~The scene cross-fades between stills and no move plays; the engine loops at E and F do.~~ The camera moves and the engine loops play as on the desktop; the scene cross-fades between stills only when the visitor has asked to save data or the connection is slow (Robert, 2026-12-21: the site is a showpiece). The
  alternative, the stops stacked as picture and text in one free scroll, was turned down: the
  aircraft would scroll up the page.
- **Right column:** solid blueprint blue behind the text at every stage.
- **Title block:** company name, one line on what the company does, the contact link, "drawn by"
  with Robert's name as plain text, not a link (Robert, 2026-12-06), sheet number and revision
  letter. It is on screen at every stage.
- **Revision table:** one row per stage plus the takeoff. It is the navigation, and the current row
  is highlighted.
- **Logo:** a wordmark for version 1, set in Josefin Sans (Robert, 2026-12-06). The current goose
  logo is AI-generated and is retired. In the renders the wordmark is painted with a goose, a
  person's drawing, as one mark (Robert, 2026-12-11, issue #34; see Production). The title block
  keeps the wordmark alone: #34 does not change the page.

## Stops

| Stop | Camera | Aircraft | Content |
|---|---|---|---|
| A. Drawing | Plan view, looking straight down the aircraft's own vertical (Robert, 2026-12-11, issue #100) | Lines only | Analysis and strategy |
| B. Structure | Side elevation. The camera drops and twists from A | Frames and truss built, in rendered material. Everything else still lines | Architecture: data model, backend |
| C. Systems | Inside the flight deck, facing the instruments. The camera pushes in | Controls and instruments built, and the flight deck finished round them, with its skin and glass (Robert, 2026-12-07, issue #30). The fuselage's skin behind it, with the cabin door and windows, the wing-root fairing and the tail, is built too, out of view at the end of the push in, so the finished cockpit does not end at the bulkhead (Robert, 2026-12-11, issue #100). The wing, the nacelles and the gear still lines | Integrations, automated decisions |
| D. Skin | The camera slides out of the side and pans back to face the forward fuselage | Corrugated skin on, with the mark (the goose and "Tin Geese") painted on the nose. Engines still lines | Interface: design, accessibility |
| E. Engines | The camera swings round to the front, facing aft | Engines slide down into place and the propellers spin up | Hosting, deployment |
| F. Complete | Plan view, from a little behind the tail | Finished aircraft on the runway | Handover, support |
| Takeoff | The camera pans to follow the roll, falls behind, and stops on the painted message as the aircraft leaves the frame | Rolling, then gone | Contact |

Each stage's text said what the client receives at that stage, until the copy dropped it
(Robert, 2026-12-21). All copy in the mockup is
placeholder written by Claude, including statements about terms such as the client owning the code.
Robert writes the real copy.

## How the scene changes

- **Drawn and real:** a part that is not yet built appears as white lines. A part that is built
  appears as rendered material. Both come from the same model. The build starts at B: the frames
  and truss are rendered material there, not lines (Robert, 2026-12-06, issue #13). The landing
  gear is built at D, with the skin. On the way into the stop where a part is built, its material
  fades in and its lines fade out. The flight deck's skin and glazing are built at C with the flight
  deck, ahead of the rest of the skin (Robert, 2026-12-07, issue #30). So is the rest of the
  fuselage's skin, with the tail, faded in where the camera cannot see it as it pushes in; the wing,
  the nacelles and the gear are built at D (Robert, 2026-12-11, issue #100). The general drawings at
  A and B show hidden edges as dashed lines, and leave out detail such as the flight deck (Robert,
  2026-12-07, issue #28).
- **Blue and grid:** these are layers over the view, not a sheet in the scene. They feather out of
  the scene box as the aircraft is built, at separate speeds. By F, a band of a few tens of pixels
  of blue remains inside the box's edge and the rest shows the scene. At A and B the frames
  themselves are blueprint blue behind the lines, so the blue layer does not cover the lines
  there (Robert, 2026-12-07, issue #28).
- **Dimension lines:** they appear when the camera rests at A and B and fade when it moves. They
  carry the published figures in metres, span and length at A, length and height at B; the
  aircraft stands on B's ground line (Robert, 2026-12-11, issue #100). The sheet has no view
  labels: the camera caption names the view (Robert, 2026-12-21; they were at the lower left,
  Robert, 2026-12-11).
- **Surroundings** (Robert, 2026-12-06):
  - A and B: no surroundings. The scene is all blueprint.
  - C: the workshop, seen through the windscreen.
  - D: the workshop.
  - E: the apron in front of the hangar, the hangar's open doors behind the aircraft. Engines are
    not run in a hangar, and they start at E (Robert, 2026-12-09, issue #78; it was the hangar,
    Robert, 2026-12-06). The workshop changes to the apron during the move from D to E.
  - F and the takeoff: the runway.

## Scroll behaviour

- Each stop is one screen, and the page settles on stops.
- The browser moves the page between stops in its own way, and the page does not take over the
  scroll wheel. Firefox snaps a wheel scroll to the next stop almost at once, with its own short
  wheel animation; Chromium glides there. The smooth motion is the scene's, not the page's
  (Robert, 2026-12-06, issue #22).
- The text is ordinary HTML in page order. It is on screen when the visitor arrives at a stop.
- The scene moves to the stop at its own pace. Scrolling is never ignored. If the visitor moves on
  during a move, the scene goes to the newest stop.
- A jump through the navigation, or a fast scroll past several stops, cross-fades between stills.
- Scrolling back from the takeoff does not reverse it. The camera travels back along the empty
  runway, past the painted message, until it finds the aircraft at the point where it started the
  roll, and settles on the F still. Scrolling on from F plays the takeoff again
  (Robert, 2026-12-06).
- Resting views are stills, except where the engines are running. At E the propellers spin up,
  and at E and F a short loop of frames plays while the visitor rests there: the aircraft
  vibrates and the propeller discs vary. A pause control stops the loop on the still, and with
  reduced motion only the still shows (Robert, 2026-12-06, issues #27 and #61). Nothing else
  moves at rest.
- With reduced motion set, the page shows stills only.
- Arrow keys, Page Up, Page Down, Space, Home and End move between stops.
- There is no loading screen. The first screen is one image and the text. The resting stills load
  first and the frames between them load after.

## Production

- **Method:** frames pre-rendered in Blender and played by scroll position, as the school binder in
  `pulse` does (`design/school-binder/`). Live WebGL was considered and set aside, because
  corrugated aluminium is hard to make look real in a browser.
- **Model:** built by a Blender script from reference drawings.
- **Aircraft and variant:** the Ford Trimotor 5-AT-B (Robert, 2026-12-06, issue #11). It has the
  most reference material that can be had today: CC0 photographs of the Smithsonian's 5-AT-B,
  Wylam's published 5-AT-C drawing for the outline, the 1929 Ford instruction book for the flight
  deck, and restored 5-ATs to photograph. No other early aircraft with corrugated skin or three
  engines is better documented. Ford's microfilmed factory drawings are at the Benson Ford Research
  Center; ask for their Tri-Motor index and order terms before buying copies. Sources and their
  terms are in `design/reference-drawings.md`.
- **If the aircraft changes:** the stops, the cameras and the scroll behaviour stay the same. The
  details that are specific to the Trimotor are the corrugated skin at D and the three engines at E.
- **Detail:** C, D and E are close-ups of the flight deck, the forward fuselage and the engines seen
  face-on. They set how detailed the model must be.
- **Camera:** A and B need an orthographic view and C onward needs normal perspective. Blender
  cannot blend between the two camera types, but it can cut between them where the cut cannot be
  seen. A, B and the move between them use a true orthographic camera. On the first frame after B
  the camera becomes a perspective camera 10 km away with its lens matched, which Cycles renders
  the same, and the lens shortens as the camera pushes in (Robert, 2026-12-06, issue #26). A custom
  blend camera and cross-fading frames were weighed and set aside; see the plan.
- **Size:** about 300 move frames, every rendered frame. Size is not a constraint for this site
  (Robert, 2026-12-06, issue #27); #35 measures it.
- **Rendering:** needs a local machine with a GPU.
- **Words in the renders:** the page's own words are HTML. In the renders, the words that
  matter are the mark (the goose and "Tin Geese") on the nose and on the hangar, and GET IN
  TOUCH! above the address on the runway (Robert, 2026-12-11, #107).
  Besides these, text goes wherever the real object would carry it, such as instrument dials,
  placards and the registration, since realism is the goal (Robert, 2026-12-07, issue #30). The
  address is also an HTML link in the title block (at the takeoff the booking link takes its
  place, Robert, 2026-12-21), and a change to either painted line means rendering the takeoff
  frames again.
- **Realism first:** the model aims to look real at the cameras. Historic accuracy is secondary:
  where a restored aircraft looks better than the original fit, the model may follow it (Robert,
  2026-12-07, issue #30).
- **Markings:** an invented registration and livery. No real airline's markings, no surviving
  aircraft's registration, no Ford logo.
- **Nose art: the mark,** painted on the nose and above the hangar's doors (Robert, 2026-12-11,
  issue #34). The mark is a goose with the name. The goose is Andy Wilson's silhouette of a Canada
  goose in flight, from PhyloPic, released CC0: a person's drawing, used as published
  (`blender/brand/`). The name is TIN GEESE in capitals in the wordmark's face, Josefin Sans
  SemiBold, openly spaced. Both are in the band's blue with a yellow block shade. On the nose the
  goose flies ahead of the name; on the hangar it flies between the two words. Robert chose these
  from options Claude set in `design/mark-options.html`. This replaces the earlier decision that
  the nose art is the wordmark alone, with no separate illustration (Robert, 2026-12-06, issue
  #17), and there is no other "Tin Geese" lettering on the fuselage.
- **Hosting:** a static site of plain files, with the frames in a Cloudflare R2 bucket and not in
  the git repository (Robert, 2026-12-06).

## Open items for planning

1. ~~Find reference drawings, then choose the aircraft and the variant.~~ Decided: the Ford
   Trimotor 5-AT-B (Robert, 2026-12-06). See `design/reference-drawings.md`.
2. Block out the camera path with a rough model and play it in the browser before detailed
   modelling. This tests the moves and the scroll, and shows which parts are seen close up.
3. ~~Decide whether the structure at B is line drawing or rendered material.~~ Decided: rendered
   material, so the build visibly starts at B. The mockup shows lines here (Robert, 2026-12-06).
4. ~~Decide at which steps the workshop changes to the hangar.~~ Decided: no surroundings at A
   and B, the workshop at C and D, the hangar at E, the runway at F (Robert, 2026-12-06). E is
   now the apron in front of the hangar (Robert, 2026-12-09, issue #78). See How the scene
   changes.
5. ~~Choose the frame aspect ratio, the safe area for each camera, and the resolution tiers. Decide
   here whether phones reuse these frames or get their own stills.~~ Decided: 1.44:1 frames with
   a 3:2 safe box, covering scene boxes from 1.2:1 to 1.8:1; stills in three tiers and move frames
   in two; phones get their own stills (Robert, 2026-12-06). See the plan.
6. ~~Define what happens when the visitor scrolls back from the takeoff, and whether the takeoff
   replays.~~ Decided: the camera travels back along the empty runway until it finds the aircraft
   at the start of the roll, and the takeoff plays again on the next arrival (Robert, 2026-12-06).
   See Scroll behaviour and the plan.
7. ~~Set the scope of the first release. Six stills with cross-fades would be a working site before
   any camera move is rendered.~~ Decided: the first release is the full site, with the stills and
   every camera move rendered from the finished model; there is no stills-only release first
   (Robert, 2026-12-06). See the plan.
8. ~~Write the copy.~~ Decided: the copy is settled as the page is built. Decisions so far, the
   drafts and the placeholders are in `design/copy.md` (Robert, 2026-12-06).
9. ~~Design the wordmark and choose the lettering typeface.~~ Decided: the wordmark is "Tin
   Geese" set in Josefin Sans SemiBold; the frame lettering is Barlow Condensed and the body text
   Barlow (Robert, 2026-12-06). Claude set typeset options for Robert to choose from, in
   `design/wordmark-options.html`; the chosen wordmark is also the nose art. The font files and
   their licences are in `site/fonts/`. Since #34 the nose art is the wordmark with a goose: see
   Production, Nose art (Robert, 2026-12-11).
10. ~~Choose the static site tooling and the bucket.~~ Decided: plain static files with no site
    generator, Node only for development checks, deployed to the `gh-pages` branch; frames in
    Cloudflare R2 behind a subdomain, versioned by folder (Robert, 2026-12-06). See the plan.
11. ~~Decide who draws the nose art.~~ Decided: the nose art is the wordmark, so it is drawn with
    the wordmark under item 9 (Robert, 2026-12-06). See Production. Since #34 it also has a goose,
    a person's drawing that Robert chose (2026-12-11).
12. ~~Set the link target for "drawn by" once the portfolio site exists.~~ Decided: "drawn by"
    is plain text with no link. Robert will revisit this when it needs to be a link
    (Robert, 2026-12-06). See Page structure.

## The mockup

- **Link:** https://claude.ai/artifact/B3VDfwBvCDqazC9WrFLPSc (private to Robert).
- **What it shows:** the layout, the seven stops, the scroll behaviour, the revision table as
  navigation, the feathering of the blue and the grid, the order and direction of the camera moves,
  and the takeoff ending on the painted message.
- **What it does not show:**
  - The scenes are placeholder shapes drawn by Claude. None of them ships.
  - The camera moves are zooms, slides and fades between flat pictures.
  - A to B is a pan across a sheet with two drawings. The one-aircraft rule replaces this: the
    camera drops and twists around a single 3D model, and the frames and truss are rendered
    material by the time it rests at B. The mockup draws B in lines.
  - C to D is a zoom out. The agreed move is the camera sliding out of the side.
  - Narrow windows get a stacked fallback that was not designed. The phone layout replaces it (#39).
- **Source:** one HTML file, `design/page-flow-mockup.html` in this repository, next to this brief.
  It opens directly in a browser.
