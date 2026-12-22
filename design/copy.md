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

- The page is about the company, Tin Geese LLC. It leads with custom web apps and tools, and
  no longer offers operations analysis and strategy on its own (Robert, 2026-12-21).
- Robert's own history (Navy, Boeing, Horizon, IRSDA) belongs on his portfolio site, not here,
  beyond what the copy below says (Robert, 2026-12-21).
- Proof is given as facts inside the stage where it fits. `pulse` and the airline consulting are
  the two pieces of work the company can name today.
- Statements about terms, prices or what the client owns are Robert's decisions.
- All text is HTML except "Tin Geese" on the fuselage and the two lines painted on the runway,
  GET IN TOUCH! and the address, which are rendered. A change to either line means rendering the
  takeoff frames again.
- Length: each stage's text sits in the right column beside the scene, on one screen with the
  revision table and the title block. The placeholders ran 40 to 65 words for the body and one
  line for what the client receives, and the copy runs about 45 to 75 with no such line; staying near that keeps each stop on one screen at desktop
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
- **Lead with the offer** (Robert, 2026-12-21). Stop A says what we build, with prices and a call
  to action. The words no longer follow the build stages: the stages stay as the scenery, and
  the revision table's labels name what each stop's text is about.
- **Prices:** A gives starting prices, in US dollars. A visitor whose time zone uses the euro sees
  the same numbers in euros, 1:1, since the page's prices are a guide and not terms
  (`site/js/currency.js`). Everything else about terms is left to the first conversation
  (Robert, 2026-12-21; before that the page gave no prices, Robert, 2026-12-06).
- **Booking:** "Book a free consultation", at A and at the takeoff, opens Robert's Calendly
  booking page, in a new tab. At the takeoff it is large, where the address was. The address stays in the
  title block, as the fallback for people who would rather write, and on the runway, but is no
  longer an HTML link at the takeoff (Robert, 2026-12-21).
- **No Deliverable(s) line** on the stops (Robert, 2026-12-21; it was on every stop, Robert,
  2026-12-06).
- **No operations analysis and strategy offer.** The airline work is mentioned only where it backs
  up a claim (Robert, 2026-12-21).
- **Robert by name:** the page names Robert and says a little of his airline work and where he
  works from, as the copy below has it. The rest of his history stays for his portfolio site
  (Robert, 2026-12-21).
- **Voice:** Robert's, kept clear of the patterns readers now spot as AI writing: no "not X, it's
  Y", no colon before a payoff, no lists of three, no paragraph built to a neat closing line
  (Robert, 2026-12-21).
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

**Copy** (Robert, 2026-12-21; "small" is shown struck out, followed by "any-size" in italics):

> Tin Geese LLC
> Custom web apps & tools for ~~small~~ *any-size* businesses.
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

**Copy** (Robert, 2026-12-21; before that the placeholder labels above, Robert, 2026-12-06):

| Rev | Stage | Label |
|---|---|---|
| A | Drawing | What we build |
| B | Structure | How we work |
| C | Systems | Automation and data |
| D | Skin | Our work |
| E | Engines | Hosting |
| F | Complete | Support |
| → | Takeoff | Get in touch |

Each stop's heading is its label.

## Scene overlays

Lettering in the scene box (#25), drawn over the frames. It is hidden from screen readers: each
stop's scene text alternative describes the scene.

**Brief:** dimension lines and view labels while the camera rests at A and B; a caption naming
the camera at every stop.

**Decided:** the dimension lines carry the measurements in metres, the type's published figures:
span 23.72 m and length 15.32 m at A; length 15.32 m and height 3.86 m at B (Robert, 2026-12-11,
issue #100, #111). They are figures, not copy.

**Decided:** the captions (Robert, 2026-12-14). Each is the view's letter in yellow, then its
name in white. The takeoff has no caption.

- VIEW A: PLAN VIEW
- VIEW B: SIDE ELEVATION
- VIEW C: FLIGHT DECK, CONTROLS AND INSTRUMENTS
- VIEW D: FORWARD FUSELAGE AND WING SKIN
- VIEW E: FRONT VIEW, ENGINES INSTALLED
- VIEW F: TOP VIEW

**Decided:** no view labels on the sheet at A and B. The caption names the view (Robert,
2026-12-21).

**Placeholder:** from the mockup, written by Claude.

- View labels: PLAN VIEW at A; SIDE ELEVATION at B. Removed (Robert, 2026-12-21).
- The sentences that give the figures in the scene descriptions at A and B ("Dimension lines
  give its span, 23.72 m, and its length, 15.32 m."; "It stands on a ground line, with dimension
  lines giving its length, 15.32 m, and its height, 3.86 m."), and A's "in plan view, looking
  straight down along its own vertical" (#111).

**Copy:**

## A. Drawing: what we build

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

**Copy** (Robert, 2026-12-21):

> Tin Geese is a small studio run by Robert Chambers. If you've outgrown your spreadsheets, or
> the off-the-shelf software you pay for doesn't quite fit the way you work, we can build you
> something that does. We work quickly and keep our overhead low, so small sites start at $2,500
> and custom tools at $8,000. You'll own everything we build.
>
> [Book a free consultation](https://calendly.com/hello-tingeese/free-consultation)

## B. Structure: how we work

**Brief:** architecture: data model, backend.

**To confirm:**

- What the client receives.

**Placeholder:**

> Before anything is built, we decide what the system must hold and how its parts connect: the
> data model, the backend, and what runs where. The design is sized to the business. A studio with
> a few hundred members should not pay for the system an airline hub needs.
>
> Client receives: A system design you can read, with the reason for each choice.

**Copy** (Robert, 2026-12-21):

> We always start by getting to know your business and the problem you want solved. Robert spent
> five years as the entire software team inside a regional airline, so we're used to explaining
> design decisions to non-technical people without the jargon. As things take shape we like to
> bring in a couple of the people who'll use the tool day to day, and they usually end up
> training everyone else.

## C. Systems: automation and data

**Brief:** integrations, automated decisions.

**To confirm:**

- What the client receives.

**Placeholder:**

> Most businesses run on tools they are not going to replace: a payment provider, a mailing list,
> a spreadsheet somebody trusts. We connect the new software to those tools. Where staff apply the
> same rule by hand every day, the software applies it and records what it decided.
>
> Client receives: Software that works with the tools you already use.

**Copy** (Robert, 2026-12-21):

> We automate the repetitive parts of a job where we can, but your staff keep the final say
> wherever it matters. Your new tool will also be collecting data, and once it's up and running
> we can help you make sense of it and find places to save time or money. Analysis like this is
> how we got our start, in airline operations.

## D. Skin: our work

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

**Copy** (Robert, 2026-12-21):

> Our most recent project is the [Pulse Yoga Collective site](https://pulseyogacollective.com),
> an online community and video-hosting platform for a yoga and retreats business. A lot of our
> earlier work is proprietary, including staffing and scheduling tools for an airline and five
> years helping a Fortune 500 audit department build its own analytics team. Whatever we build
> works for people with disabilities (it meets the WCAG 2.2 AA standard), and we think it should
> be (dare we say it?) fun to use.

## E. Engines: hosting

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

**Copy** (Robert, 2026-12-21):

> Almost everything we build runs online these days. The era of locally-run software is (sadly)
> mostly over. We can host your tool for you or set it up in your own AWS, Google Cloud or Azure
> account, and either way we aim for something reliable that doesn't cost much to run each
> month. Even small projects get monitoring and automated testing and deployment.

## F. Complete: support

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

**Copy** (Robert, 2026-12-21):

> When the project's done, you own the code and the accounts it runs on, and we're happy to
> shake hands and bid you *au revoir*. Plenty of clients would rather not deal with the upkeep,
> though. For them we offer inexpensive support that covers hosting, security updates, fixes and
> small improvements, with a returning-customer discount on anything bigger.

## Takeoff: get in touch

**Brief:** contact. The camera comes to rest on two lines painted on the runway: GET IN TOUCH!
and, under it, the address. The address was also an HTML link there, until the booking link
took its place (Robert, 2026-12-21).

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

**Copy** (Robert, 2026-12-21):

> Get in touch
>
> Tell us a bit about yourself and what you're hoping to build, and we'll get back to you within
> 24 hours (holidays and the occasional vacation excepted!). We're a Seattle company, though
> Robert works from France, so we take on clients on both sides of the Atlantic.
>
> [Book a free consultation](https://calendly.com/hello-tingeese/free-consultation), large, in place of the address
>
> [Legal and privacy](https://tingeese.dev/legal/), small, under it

## The legal page

`/legal/` holds the legal notice and the privacy policy on one short page, linked from the takeoff
and the 404 page. It is written as a US company's, names providers by kind only and says nothing of
internal tools or processes (Robert, 2026-12-22). No lawyer has checked it.

**Copy** (approved by Robert, 2026-12-22, with "payments" added to the providers the same day;
drafted by Claude): the text of `site/legal/index.html`.
Its privacy section says the site has no cookies, analytics or ads, and names the kinds of
provider that handle personal data: a change to either changes the page, and its date.
