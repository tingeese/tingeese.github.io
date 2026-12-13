# Tin Geese site copy

The words on the page: the title block, the six stages and the takeoff (issue #19, brief open item
8). The copy is Robert's. Issue #37 moves the final copy into `site/index.html`.

The copy is settled as the page is built, not before: it is cheap to change, so Robert revisits it
as the redesign takes shape. Issue #19 closed with the decisions below recorded (Robert,
2026-12-06). Until a stop's **Copy** block is filled in, the page uses the draft or the
placeholder, marked as placeholder.

## How to use this file

Each section has:

- **Brief:** what the brief says the stop must cover. Not copy.
- **To confirm:** facts and claims Robert has to decide before the copy can say them.
- **Placeholder:** the mockup's text, written by Claude, for reference only. None of it ships.
- **Copy:** Robert's words. Empty until Robert writes or approves them.

A stop is done when its **Copy** block is filled in and every **To confirm** item is answered.

### Rules for all copy

From the brief and `CLAUDE.md`:

- The page is about the company, Tin Geese LLC. It leads with custom web sites, platforms and
  apps, and keeps operations analysis and strategy consulting.
- Robert's own history (Navy, Boeing, Horizon, IRSDA) belongs on his portfolio site, not here.
- Proof is given as facts inside the stage where it fits. `pulse` and the airline consulting are
  the two pieces of work the company can name today.
- Each stage says what the client receives at that stage.
- Statements about terms, prices or what the client owns are Robert's decisions.
- All text is HTML except "Tin Geese" on the fuselage and the two lines painted on the runway,
  GET IN TOUCH! and the address, which are rendered. A change to either line means rendering the
  takeoff frames again.
- Length: each stage's text sits in the right column beside the scene, on one screen with the
  revision table and the title block. The placeholders run 40 to 65 words for the body and one
  line for what the client receives; staying near that keeps each stop on one screen at desktop
  sizes. With the layout in place (#21), every placeholder fits at desktop sizes down to
  1280 × 640, the smallest the checks test; `tests/layout.spec.mjs` fails if a stop's text no
  longer fits. The longest, E's draft, runs 56 words for the body.
- Each stop also carries a text alternative for its scene, read by screen readers and not shown
  ("Scene: ..."). Claude wrote them from the brief's stops table, and they are placeholder like
  the rest; they describe what is in the frames, so they change when the renders do.

### Decisions for the whole page

- **Voice:** "we", the company speaking (Robert, 2026-12-06).
- **Who the page is for:** small businesses (studios, shops, member organisations), operations-heavy
  firms such as airlines, and startups and product teams (Robert, 2026-12-06).
- **Prices and terms:** the page gives no prices, rates or engagement structure. The first
  conversation covers them (Robert, 2026-12-06).
- **What the client receives** is labelled "Deliverable(s)" on every stop, shown in capitals as
  DELIVERABLE(S), in place of "Client receives" (Robert, 2026-12-06).
- **Named work:** `pulse` by name, as the Pulse Yoga Collective site. The airline consulting by
  the kind of client, without naming the airline (Robert, 2026-12-06).

## Title block

On screen at every stage.

**Brief:** company name, one line on what the company does, the contact link, "drawn by" with
Robert's name as plain text, not a link (#20), sheet number and revision letter.

**Decided** (Robert, 2026-12-06):

- The one-line description, below.
- The contact address is hello@tingeese.dev. The runway paints the same address, under the words
  GET IN TOUCH! (Robert, 2026-12-11, #107).
- The name after "Drawn by" reads "R. Chambers".
- "R. Chambers" is plain text, not a link, until Robert revisits it (#20).

**Placeholder:**

> Tin Geese LLC
> Custom web sites, platforms and apps. Operations analysis and strategy.
> Contact: hello@tingeese.dev
> Drawn by: R. Chambers
> Sheet 1 of 6 · Rev A

**Copy:**

> Tin Geese LLC
> Bespoke web apps & platforms. Also Ops Analysis & Strategy.
> Contact: hello@tingeese.dev
> Drawn by: R. Chambers
> Sheet 1 of 6 · Rev A

## Revision table

One row per stage plus the takeoff. It is the navigation. Each row has a letter, the stage name
(Drawing, Structure, and so on, which are fixed by the build) and a short label for the work.

**Decided:** the mockup's labels, as below (Robert, 2026-12-06).

**Placeholder:**

| Rev | Stage | Label |
|---|---|---|
| A | Drawing | Analysis and strategy |
| B | Structure | Architecture |
| C | Systems | Integrations |
| D | Skin | Interface |
| E | Engines | Hosting and deployment |
| F | Complete | Handover and support |
| → | Takeoff | Get in touch |

**Copy:** the same labels as the placeholder table above (Robert, 2026-12-06).

## Scene overlays

Lettering in the scene box (#25), drawn over the frames. It is hidden from screen readers: each
stop's scene text alternative describes the scene.

**Brief:** dimension lines and view labels while the camera rests at A and B; a caption naming
the camera at every stop.

**Decided:** the dimension lines carry the measurements in metres, the type's published figures:
span 23.72 m and length 15.32 m at A; length 15.32 m and height 3.86 m at B (Robert, 2026-12-11,
issue #100, #111). They are figures, not copy.

**Placeholder:** from the mockup, written by Claude.

- View labels: PLAN VIEW at A; SIDE ELEVATION at B.
- Captions:
  - Camera A: Plan view. Lines only
  - Camera B: Side elevation. Frames and truss
  - Camera C: Flight deck. Controls and instruments
  - Camera D: Forward fuselage. Skin on, engines still lines
  - Camera E: Front view. Engines in place and turning
  - Camera F: On the runway. Finished aircraft
  - Takeoff, Camera F: Takeoff roll. The camera stops on the painted address
- The sentences that give the figures in the scene descriptions at A and B ("Dimension lines
  give its span, 23.72 m, and its length, 15.32 m."; "It stands on a ground line, with dimension
  lines giving its length, 15.32 m, and its height, 3.86 m."), and A's "in plan view, looking
  straight down along its own vertical" (#111).

**Copy:**

## A. Drawing: analysis and strategy

**Brief:** analysis and strategy. The drawing stage, before anything is built.

**To confirm:**

- ~~How the airline consulting is named.~~ Decided: as "airline operations", without naming the
  airline (Robert, 2026-12-06).
- ~~Whether analysis is offered on its own.~~ Decided: yes, and the page says so, as in "Some
  clients stop here" (Robert, 2026-12-06).
- What the client receives.

**Placeholder:**

> Every job starts with the problem written down. We study how the operation runs today and the
> data it already produces, then say what should change and what the change is worth. This work
> began in airline operations and applies to any business with a process that costs more than it
> should.
>
> Client receives: A written finding and a recommendation. Some clients stop here.

**Copy:**

> _Not written yet._

## B. Structure: architecture

**Brief:** architecture: data model, backend.

**To confirm:**

- What the client receives.

**Placeholder:**

> Before anything is built, we decide what the system must hold and how its parts connect: the
> data model, the backend, and what runs where. The design is sized to the business. A studio with
> a few hundred members should not pay for the system an airline hub needs.
>
> Client receives: A system design you can read, with the reason for each choice.

**Copy:**

> _Not written yet._

## C. Systems: integrations

**Brief:** integrations, automated decisions.

**To confirm:**

- What the client receives.

**Placeholder:**

> Most businesses run on tools they are not going to replace: a payment provider, a mailing list,
> a spreadsheet somebody trusts. We connect the new software to those tools. Where staff apply the
> same rule by hand every day, the software applies it and records what it decided.
>
> Client receives: Software that works with the tools you already use.

**Copy:**

> _Not written yet._

## D. Skin: interface

**Brief:** interface: design, accessibility.

**To confirm:**

- ~~How `pulse` is named.~~ Decided: "the Pulse Yoga Collective site", linked to
  https://pulseyogacollective.com. The client has agreed to be named (Robert, 2026-12-06).
- ~~The accessibility claim.~~ Decided: the page names WCAG 2.2 AA (Robert, 2026-12-06).
- What the client receives.

**Placeholder:**

> This is the part your staff and customers see. We design each page for the people who use it,
> and build it to work with a keyboard, a screen reader and a phone. The Pulse Yoga Collective
> site is our most recent example.
>
> Client receives: A site or app people can use without training.

**Draft with Robert's decisions** (Claude, for Robert to approve or edit):

> This is the part your staff and customers see. We design each page for the people who use it,
> and build it to WCAG 2.2 AA, so it works with a keyboard and a screen reader, and on a phone.
> The [Pulse Yoga Collective site](https://pulseyogacollective.com) is our most recent example.
>
> Client receives: A site or app people can use without training.

**Copy:**

> _Not written yet._

## E. Engines: hosting and deployment

**Brief:** hosting, deployment.

**To confirm:**

- ~~Whether Tin Geese runs the hosting or sets it up in the client's own accounts.~~ Decided:
  either is offered (Robert, 2026-12-06).
- ~~Whether monitoring is part of the offer.~~ Decided: yes (Robert, 2026-12-06).
- What the client receives.

**Placeholder:**

> Software has to run every day after it launches. We set up the hosting, the release process and
> the monitoring, and keep them simple so the monthly bill and the number of things that can fail
> both stay small. Every release is tested before customers see it.
>
> Client receives: A running, monitored service and a description of how it is hosted.

**Draft with Robert's decisions** (Claude, for Robert to approve or edit):

> Software has to run every day after it launches. We host it for you or set it up in your own
> accounts, with the release process and the monitoring, and keep it simple so the monthly bill
> and the number of things that can fail both stay small. Every release is tested before customers
> see it.
>
> Client receives: A running, monitored service and a description of how it is hosted.

**Copy:**

> _Not written yet._

## F. Complete: handover and support

**Brief:** handover, support.

**To confirm:**

- ~~What the client owns at handover.~~ Decided: the code, the documentation and the accounts it
  runs on (Robert, 2026-12-06).
- How support works after handover, and whether the page says so or leaves it to the contract.
- What the client receives.

**Placeholder:**

> The finished system is yours: the code, the documentation and the accounts it runs on. We stay
> available for changes and support on terms agreed before handover.
>
> Client receives: Documentation and support terms.

**Copy:**

> _Not written yet._

## Takeoff: get in touch

**Brief:** contact. The camera comes to rest on two lines painted on the runway: GET IN TOUCH!
and, under it, the address. The address is also an HTML link.

**Decided** (Robert, 2026-12-11, #107; before that the address alone, Robert, 2026-12-09):

- The runway paints GET IN TOUCH! above the address, HELLO@TINGEESE.DEV, in Barlow Condensed
  (#33). Both are rendered into the takeoff frames, so a change to either means rendering them
  again.

**To confirm:**

- The heading here and the paint now say the same words; whether the heading changes.
- What the visitor is asked to send.

**Placeholder:**

> Get in touch
> Write a few lines about the problem you have.
> hello@tingeese.dev

**Copy:**

> _Not written yet._
