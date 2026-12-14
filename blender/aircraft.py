"""The aircraft model, its surroundings and the camera path, built and rendered by script.

Blockout (issue #26): every part is a simple shape at the published size of the Ford Trimotor
5-AT-B, named so later issues can replace it, and the camera flies the whole route from A to the
takeoff and back. The design is in design/implementation-plan.md, "Blockout model and camera path".

Drawn and real (issue #28): a part not yet built at a stop renders as white lines, drawn by
Freestyle, and a built part as material; each part is in the build group (BUILD) of the stop where
it is built. The design is in the plan's "Drawn and real".

Airframe (issue #29): the fuselage, wing and tail are shaped to photographs of 5-AT-Bs, and the
structure inside them (box-section fuselage frames with light frames between, longerons, braced
side walls and the round cabin door's frame; the wing's girder spars, truss ribs and luggage
compartments; the tail's spars and ribs) is built from lists of member lines by members(), in the structure group, built
at B and in no drawing. The design is in the plan's "Airframe (#29)".

The structure's metal (issue #65): bare duralumin that varies from member to member and along
each, with its oxide, handling marks and rounded edges, lit by lights that reach only the
structure. The design is in the plan's "The structure's metal (#65)".

The tail's mounting and the frames' bends (issue #68): the rear fuselage's top is the decking the
tailplane slides into, and the tail is mounted as on the real 5-AT-B (tail post, hinges, screw
jack, struts and wires); runs of members are swept as single bent sections. The design is in the
plan's "The tail's mounting and the frames' bends (#68)".

The structure's fittings (issue #66): rows of rivets along the built-up members, plates riveted
over the joints, the wing's bolted joints and fittings on the fuselage, and the door hinges,
latches, pulleys and fairleads, the rivets and bolts as instances. The design is in the plan's
"The structure's fittings (#66)".

The flight deck (issue #30): the instrument panel and its instruments, the control columns and
wheels, the rudder pedals, the pedestal, the seats and floor, the hatch's pull ring overhead, the
stabilizer crank on the bulkhead, the compass and the control cables, built at C in the systems group by the modules in
blender/flight_deck/ (one per component, sharing its layout.py), with the instrument faces drawn by
scripts/instrument-faces.mjs. The forward fuselage is reshaped to the reference photograph of
NC8407's cockpit (a low nose deck running back along the walls to the windscreen's corner posts, a
deep V windscreen of two flat panes under a riveted header, open side windows over sill ledges, and
the roof's glazing with its arch, spine and hatch), with the glazing's frames placed where the
photograph has them, and the structure forward of the bulkhead behind the seats painted grey as
the photograph's is. The flight deck forward of that bulkhead is finished at C, fading in over the
push in with the rest of the flight deck as the drawn fuselage's forward piece fades out. Its
screws take the finish of what they are driven into, and the structure's key and sky lights light
it through its glazing; a light of its own by camera C, unseen, lights the instruments (#110,
panel_light()). Camera C stands where the photograph was taken. The design is in the plan's
"The flight deck (#30)".

The skin (issue #31): the corrugated skin of the fuselage, the wing and the tail, in the skin group,
built by the modules in blender/skin/ (one per part, sharing its common.py): the wing at D, and the
body (the fuselage, its door and windows, the wing-root fairing and the tail) at C, fading in out of
view at the end of the push in (#108, BODY_AT). It is in no
drawing and in no line computation, in either lines mode: the drawing keeps the smooth skins as
clear stand-ins pushed out past the corrugation's crests, which carry the lines. The design is in
the plan's "The skin (#31)".

The ailerons (issue #106): one in each outer panel's trailing edge, a surface of its own with a gap
round it and a stand-in in the drawing, as the elevators and the rudder are; the wing is cut back
to a cove behind its rear spar for each (wing_fixed_point(), aileron_point()), and its structure
with it (wing_structure()). The cove's lower edges are marked for Freestyle, so the hinge line is
one line in plan (wing_mesh()).

The surroundings (issue #33): the workshop at C and D, the apron in front of the hangar at E
(#80) and the runway at F and the takeoff, with the address painted on it, built by the modules in
blender/surroundings/ (one per place) and faded from one to the next on the moves between them,
with the chocks at the main wheels, the aircraft's stand (#117), coming with the gear and going
with the apron; one sun and the multiple-scattering sky light them after B, seen through AgX from the frame the
blueprint is gone (FILM_VIEW). Their materials are procedural (#81), with real relief where a
resting camera is close. The design is in the plan's "The surroundings (#33)" and "Finishing the
surroundings (#78)".

The engines, propellers and landing gear (issue #32): built by the modules in blender/engines/
(one per part, sharing its layout.py). The nacelles, the main gear, the nose's bay and the engine
mounts are airframe, built at D in the skin group and drawn by their own edges (the main tyres by
plain stand-ins, so their relief is in no drawing, #103); each engine with
its propeller is the engines group, in no line computation, drawn until it lands by plain stand-ins
with clear faces. On the move from D to E each engine comes down SLIDE_DROP to ahead of its
mount and then aft onto it (slide(), each with its offset in SLIDE_OFFSETS), and its propeller
spins up once it has landed, reaching idle at E (engines/spin.py). Each engine's cowling comes
straight down onto its place as the engine lands, its two halves held open about their top hinge
like gull-wing doors, and then they swing shut (COWL_OPEN, COWL_CLOSE; the nose's then seats,
COWL_SEAT), all before E. In the engine loops the gear takes the shake: the tyres stay on the
ground and give, the oleos slide, and the airframe moves on them (engines/gear.py's absorb()).
The propellers' painted discs are retired: the blades turn, and they alone are motion blurred,
the aircraft and the engines held still through each shutter. From each engine's spin-up on, a
heat haze bends the view behind it (#115, engines/haze.py): clear shells, seen by the
camera alone, in their own collection outside 'aircraft' and the lines. As each starts, its
exhausts puff smoke that is gone by E (#116, engines/smoke.py), in the same collection. The
design is in the plan's "The engines, propellers and landing gear (#32)".

Depth of field (issue #118): the camera focuses on the instrument panel at C, the mark on the nose
at D and the engines at E, with an aperture far wider than a real lens's (DOF), so the workshop and
the hangar behind them are soft; it comes up late in the push in, is pulled from stop to stop and
goes on the way to F, keyed on every frame. A, B, F, the takeoff and the return have none. At E
the render is also softened a little, as a fast lens is even where it is focused (SOFTNESS), so the
engines do not look cut out against the soft hangar. The drawn lines are not blurred. The design
is in the plan's "Depth of field (#118)".

Run it with `npm run blockout`, or directly:

    blender -b --factory-startup --python blender/aircraft.py -- [options]

Options (after the `--`):
    --out DIR       where to write (default renders/blockout, git-ignored)
    --width N       still width in pixels; the height follows the 1.44:1 frame (default 1280)
    --samples N     Cycles samples per pixel, denoised (default 64)
    --stops a,b     render only these stops (default: every stop)
    --no-render     build and write timeline.json without rendering
    --save          also save aircraft.blend in the output folder, for scrubbing in Blender
    --frames        render the masters instead (issue #35): the stills and the loops at --width
                    and every move's frames at --move-width, as lossless 16-bit PNG into
                    OUT/masters/, with sequence.json saying what the set is and a line in
                    render-log.jsonl for every frame's render time. `npm run frames:encode` then
                    scales and encodes them into OUT/frames/ with the manifest.json the page's
                    frame player reads: serve them with
                    `npm run serve -- --frames renders/blockout/frames`
    --resume        with --frames, skip every frame whose master is already there, to carry on a
                    render that stopped. Without it every frame asked for is rendered again
    --move-width N  move-frame width in pixels with --frames (default 960, the small move tier)
    --moves a,b     with --frames, render only these moves, by name (default: every move)
    --loops a,b     with --frames, render only these stops' engine loops (default: both, E and F);
                    loop frames are rendered at --width, the still tier (issue #61). To render
                    the loops alone: --frames --stops "" --moves ""
    --lines MODE    how the blueprint lines are drawn (issues #71, #31); in both, the corrugated
                    skin (#31) is in no line computation, its smooth stand-ins hiding the lines in
                    its place, and neither is the flight deck's glass (#109), which hides none:
                    composite (the default, for development renders): Freestyle draws them on a
                        view layer of their own without the rivets and bolts, and the compositor
                        lays them over the render. Fast, but the fasteners hide no lines.
                    single (for the final render, #35 and #38): Freestyle draws them in the same
                        render, so every surface hides the lines behind it, as the design intends.
                        Slow wherever much of the structure is in view (A to the push in). From
                        the frame the flight deck's glazing is first there, early in the push in
                        (#109), they are drawn on the lines layer, with the fasteners.
    --check-split   test the drawn fuselage's split at the flight deck (#30): render A and B at
                    640 px with the fuselage whole and split into OUT, and exit 1 unless they
                    draw the same lines (check_split())

Units are metres. The nose points +Y, the span is along X, and Z is up. Nothing here is drawn by
hand: the shapes are a model of a real aircraft (CLAUDE.md, Hard limits).
"""

import argparse
import json
import math
import os
import platform
import random
import subprocess
import sys
import time
from types import SimpleNamespace

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

# The flight deck's modules (blender/flight_deck/, #30) are a package beside this script, and import
# their helpers from it as `aircraft`.
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --- Frame format (design/implementation-plan.md) -------------------------------------------------

ASPECT = 1.44
SENSOR = 36.0  # horizontal sensor width in mm; the lens and the frame width follow from it
FRAME = (1440, 1000)  # frame coordinates used by the overlays in site/index.html
TILE = 8192  # pixels: Cycles' tile size, larger than any frame so that none is tiled (reset())
SAFE = (1.2 / ASPECT, 0.8)  # the 3:2 safe box, as fractions of the frame's width and height

# --- The aircraft: published 5-AT-B sizes and blockout guesses --------------------------------------

LENGTH = 15.32  # 50 ft 3 in
SPAN = 23.72  # 77 ft 10 in
# The main wheels (#32): 36 x 8 in tyres, as the period's photographs of 5-ATs show them (N9637,
# NC9645), and their axle's place along y, about under the wing engines' mount faces (NC9645's side
# view). The rest of the gear's layout is in blender/engines/layout.py.
WHEEL_R = 0.46
WHEEL_Y = 1.95
# The tailwheel, which stays a blockout shape (plan, #32): its centre (y, z) in the level airframe,
# under the tail post, and its radius. The z is where the blockout's formula put it (from its 10
# degree guess and 0.55 m wheels), its top just inside the fuselage's underside. PITCH is computed
# from it (ground_pitch()), so moving the tailwheel moves the whole aircraft's attitude, and with
# it every camera.
TAILWHEEL = (-9.5, 2.425, 0.2)


def ground_pitch():
    """The nose-up attitude on the tailwheel: the angle the level airframe turns through about the
    main wheels' axle (WHEEL_Y, WHEEL_R) for the tailwheel to touch the ground too. A point (y, z)
    comes to z' = WHEEL_R + (y - WHEEL_Y) sin p + (z - WHEEL_R) cos p; the tailwheel's centre must
    come to its radius, so a sin p - b cos p = WHEEL_R - r, with a and b its centre's distances
    behind and above the axle."""
    y, z, r = TAILWHEEL
    a, b = WHEEL_Y - y, z - WHEEL_R
    return math.atan2(b, a) + math.asin((WHEEL_R - r) / math.hypot(a, b))


PITCH = ground_pitch()  # about 11.0 degrees, near the ground angle in the photographs
# The wing engines' distance from the centreline; the main wheels are beneath them. Measured on the
# photographs of N9637 and NC9645 from ahead (Claude, 2026-12-09, for Robert's review of #32): 3.1 m,
# give or take 0.15, with the Wasp's 1.31 m as the scale. It was the blockout's 4.3.
ENGINE_X = 3.10
# The propellers' radius: laminated wooden propellers 3.0 m across (Robert, 2026-12-09, for the wood;
# Claude, 2026-12-09, for the size), measured on N9637's photograph from ahead against the nose
# engine's cylinder heads (1.31 m) and the wing engines' front covers, allowing for the propellers
# standing nearer the camera: 2.95 to 3.15 m. It was 1.37, the Hamilton Standard metal propeller's.
PROP_R = 1.50
# The engines' and the main wheels' other places are in blender/engines/layout.py (#32).

# --- Stops and moves -------------------------------------------------------------------------------

STOPS = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact']
# Frames from one still to the next, at 24 frames a second; the page plays every one (#27).
MOVES = [
    ('drawing', 'structure', 'drawing-structure', 32),
    ('structure', 'systems', 'structure-systems', 40),
    ('systems', 'skin', 'systems-skin', 36),
    ('skin', 'engines', 'skin-engines', 40),
    ('engines', 'complete', 'engines-complete', 40),
    ('complete', 'contact', 'takeoff', 72),
    ('contact', 'complete', 'return', 48),
]
FAR = 10000.0  # metres: where the camera becomes perspective after B (matches orthographic exactly)
ORTHO_DISTANCE = 100.0
MESSAGE_Y = 150.0  # where the address is painted on the runway: far enough to watch the lift-off
ROLL = 240.0  # metres the aircraft rolls and flies in the takeoff, accelerating evenly
PACE = 0.95  # the camera's speed in the takeoff as a share of the aircraft's, at first
LIFT_OFF = 60.0  # metres of roll before the wheels leave the runway, while it is still in view
CLIMB = 0.12  # the climb's gradient once it is established
DUCK = 0.9  # metres the push in from B drops at most, to pass under the wing root
DUCK_PEAK = 0.78  # the push in's eased progress where it is lowest: under the wing's trailing edge
# The move from C to D's control point (#104): C and two and a half times the step from it to the
# middle of the port aft side window, which stands open (#30). So the camera leaves through the
# window's middle and goes on to D on a shallow curve, only ever forward along the fuselage and
# never forward of D: through the place of the port engine, which is only drawn until D to E.
SYSTEMS_SKIN_CTRL = (-1.80, 2.83, 2.62)
# Its pace: the camera's progress along the curve is smooth(t ** SYSTEMS_SKIN_SLOW), so it is slow
# while it is in the flight deck and past the window's frames, and makes up the distance outside.
SYSTEMS_SKIN_SLOW = 1.5
# Engine-running loops (#61): frames played over and over while the page rests at E and F. They
# follow the whole route on the timeline, one block each, so the route's frames are unchanged.
LOOPS = [('engines', 24), ('complete', 24)]
# Metres each of the aircraft's shakes in a loop reaches at most, a blockout guess: up and down by
# SHAKE, across and along by less (loop_wobble()). Measured from the stop's still, the loop's first
# frame, the airframe goes down by up to about 19 mm (the plan's #32 record).
SHAKE = 0.015
SHAKE_TURN = math.radians(0.04)  # radians the camera shakes at most in a loop
# The engines' slide onto their mounts (#32): each comes down SLIDE_DROP metres along the airframe's
# up, easing in, over the first SLIDE of the move from D to E, still to still, and lands as its
# propeller's spin-up starts (engines/spin.py's SPIN_UP), so the blades turn only once it is on its
# mount, as its stand-ins' lines fade out. Each is hung as a real engine is (Claude, 2026-12-09):
# it comes down SLIDE_AHEAD[name] ahead of its mount, on its thrust line, and then moves straight
# aft onto the mount, easing, over the last SLIDE_AFT of its slide (the nose engine's first, then all
# three; Robert accepted its look). Engine parts may pass through the airframe on the way: the scene
# does not simulate an engine install (Robert, 2026-12-09), so only where they land is checked.
# Each engine's cowling round its mount and accessory section (Robert's idea, 2026-12-09; the shape
# and the timing are Claude's calls) comes down on its own, straight down over the whole slide, its
# two halves held open about their top hinge by COWL_OPEN like gull-wing doors, reaching its place
# (or COWL_SEAT ahead of it) as the engine lands; then they swing down and shut, easing, over
# COWL_CLOSE frames, and it seats, all before E.
SLIDE_DROP = 5.0
SLIDE = 0.6
SLIDE_AHEAD = {'nose': 0.6, 'left': 0.6, 'right': 0.6}
SLIDE_AFT = 0.35
COWL_OPEN = math.radians(72)
COWL_CLOSE = 10  # frames, from the landing
# How far ahead of its place each cowling hangs while its halves swing shut, and the frames it then
# takes to move aft onto it, shut. The nose's: a top-hinged half's lower edge swings in across the
# bay as it shuts, and its rim, which sleeves over the firewall's edge, would pass through the
# firewall, so it shuts 3 cm ahead, its rim clear of the firewall's face, and then seats (Claude,
# 2026-12-09). The wing engines' shut in place: theirs end at the nacelle's lip.
COWL_SEAT = {'nose': 0.03, 'left': 0.0, 'right': 0.0}
COWL_SEAT_FRAMES = 2
# Frames each engine's slide starts and lands after the others', zero for now, so a later detail
# pass can bring them down one after another by setting numbers (Robert, 2026-12-08). Each must
# still land by its spin-up's start, so its offset is at most its spin-up's (spin.OFFSETS).
SLIDE_OFFSETS = {'nose': 0, 'left': 0, 'right': 0}

# --- Drawn and real (issue #28) ---------------------------------------------------------------------
# A part not yet built is white lines; a built part is rendered material; both are the same model
# (brief, How the scene changes). Each build group is built at its stop: on the way into it the
# material fades in over its share of the move (FADES) and the lines fade out. The frames and truss
# are built at B (#13) and come with #29; until then the structure group is empty.
BUILD = {'structure': 'structure', 'systems': 'systems', 'skin': 'skin', 'engines': 'engines'}
# The shares of the move into its stop, still to still, over which each group's material fades in,
# from and to, easing (build_scene()'s schedule()). The systems', which the flight deck's finished
# skin shares, is long and early (Robert, 2026-12-11, issue #100: both were too abrupt over the
# move's second half; the numbers are Claude's, from renders of the move): the nose is seen
# skinning from outside, the bulkhead and the panel are nearly solid when the camera turns to them
# inside the cabin, and the fade is over four frames before C, so the still changes nothing. The
# engines are built as they start down. The body (#108, below) is built over the last four frames
# of the push in, route frames 69 to 72, whole at C: from 69 the camera is in the flight deck
# looking forward, and no point of the body is in frame again until the move from C to D is half
# done (the body's fade is short, so any change it makes to the flight deck's light comes on
# gradually; the frames are Claude's call, from the camera path).
FADES = {'structure': (0.5, 1.0), 'systems': (0.25, 0.90), 'skin': (0.5, 1.0), 'engines': (0.0, 0.3),
         'body': (0.8875, 0.9875)}
# The body (#108): the fuselage's skin aft of the flight deck's bulkhead, the cabin door and its
# fittings, the cabin windows' frames and panes, the wing-root fairing and the tail's skins, with
# their rivets (skin.Skin's body). They are the skin group's parts, in its collections, but built
# at C, out of view at the end of the push in, so the finished cockpit never ends at the bulkhead
# with bare frames behind it (Robert, 2026-12-11, issue #100: "Have the body skin already be
# present, instead of fading it in"). The wing, the nacelles and the gear keep the skin's fade, on
# the move into D, as he asked. build_scene() stops with an error if any part of the body is in
# frame while it is part built.
BODY_AT = 'systems'
# How far outside the frame, as a share of its half-width and half-height, the body must stay while
# it fades in (build_scene(), in_frame()): the frame's edge, with a little to spare for the faces
# between the points checked. On the frame its fade starts the nearest point is 0.11 out.
BODY_MARGIN = 0.05
# The share of the push in over which the systems' lines fade in: whole before their material starts.
SYSTEMS_LINES = (0.05, 0.25)
# A fading line's alpha is its share to this power (key_alpha(), #100). The lines are laid over
# the render in linear light, so a white line over a dark part at 6% alpha still shows at about
# 28% of white: faded evenly in alpha, the lines lingered and then went all at once. The power
# makes the fade even to the eye. A line not fading is at 1, so the drawings at A and B are as they were.
LINE_FADE = 2.2
LINE = (0xdf / 255, 0xe9 / 255, 0xfb / 255)  # the page's --line, as sRGB
PAPER = (0x1c / 255, 0x3f / 255, 0x7d / 255)  # the page's --paper, as sRGB
LINE_PX = 1.4  # visible edges, in pixels at the 1000-pixel frame height, as the dimension lines
HIDDEN_PX = 1.0  # hidden edges, dashed
DASH = (7.0, 5.0)  # a hidden edge's dash and gap, in pixels at the 1000-pixel frame height
HIDDEN_ALPHA = 0.7  # hidden edges against visible ones

# check_split(): the stray line pixels, at 640 px, at which the drawn fuselage's split fails: a
# ring of lines drawn at the split has 20 to 30.
SPLIT_STRAY = 10

# --- Small helpers ---------------------------------------------------------------------------------


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='aircraft.py')
    p.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', 'renders', 'blockout'))
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=64)
    p.add_argument('--stops', default=','.join(STOPS))
    p.add_argument('--no-render', action='store_true')
    p.add_argument('--save', action='store_true')
    p.add_argument('--frames', action='store_true')
    p.add_argument('--resume', action='store_true')
    p.add_argument('--move-width', type=int, default=960)
    p.add_argument('--moves', default=','.join(m[2] for m in MOVES))
    p.add_argument('--loops', default=','.join(stop for stop, _ in LOOPS))
    p.add_argument('--lines', choices=('composite', 'single'), default='composite')
    p.add_argument('--check-split', action='store_true')
    a = p.parse_args(argv)
    for name in ('width', 'move_width'):
        if getattr(a, name) > TILE:
            p.error(f'--{name.replace("_", "-")} goes up to {TILE}: a wider frame is rendered in tiles, which are not denoised')
    a.out = os.path.abspath(a.out)
    a.stops = [s for s in a.stops.split(',') if s]
    unknown = set(a.stops) - set(STOPS)
    if unknown:
        p.error(f'unknown stops: {", ".join(sorted(unknown))}')
    a.moves = [m for m in a.moves.split(',') if m]
    unknown = set(a.moves) - {m[2] for m in MOVES}
    if unknown:
        p.error(f'unknown moves: {", ".join(sorted(unknown))}')
    a.loops = [s for s in a.loops.split(',') if s]
    unknown = set(a.loops) - {stop for stop, _ in LOOPS}
    if unknown:
        p.error(f'unknown loops: {", ".join(sorted(unknown))}')
    return a


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def loglerp(a, b, t):
    return math.exp(lerp(math.log(a), math.log(b), t))


def wobble(f, n, seed):
    """A smooth shake of size up to about 1 at frame f of an n-frame loop. It is a few sines with
    whole numbers of cycles over the loop, so frame n is followed seamlessly by frame 1."""
    total = 0.0
    for k, (cycles, weight) in enumerate(((3, 0.5), (5, 0.3), (8, 0.2))):
        phase = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453 % (2 * math.pi)
        total += weight * math.sin(2 * math.pi * cycles * f / n + phase)
    return total


def loop_wobble(f, n, seed):
    """wobble() less its value at the loop's first frame, so a loop's first frame is its stop's
    still, unshaken, and the loop still closes."""
    return wobble(f, n, seed) - wobble(0, n, seed)


def landing(first, last, offset=0):
    """Where an engine lands on its mount, as a route frame (not always whole): SLIDE of the way
    through the move from D to E, whose first and last frames are first and last, still to still,
    offset frames later than the others."""
    return first - 1 + SLIDE * (last - first + 2) + offset


def slide(f, first, last, offset=0, ahead=0.0):
    """Where an engine is at route frame f, from its place on its mount, as (ahead, above) in the
    airframe's frame, metres along y and z. Its slide starts offset frames after the move from D
    to E's still, whose first and last frames are first and last, and ends where it lands
    (landing()); before, it is SLIDE_DROP above, and after, on its mount. With ahead nothing, it
    eases straight down over the whole slide: only the cowlings come down so, every engine coming
    in with its SLIDE_AHEAD. With ahead, it eases down to ahead of its mount over the slide's first
    1 - SLIDE_AFT, then straight aft onto the mount over the rest."""
    start, land = first - 1 + offset, landing(first, last, offset)
    if not ahead:
        return 0.0, SLIDE_DROP * (1 - smooth((f - start) / (land - start)))
    turn = land - SLIDE_AFT * (land - start)
    aft = ahead * (1 - smooth((f - turn) / (land - turn)))
    return aft, SLIDE_DROP * (1 - smooth((f - start) / (turn - start)))


def cowl_open(f, land):
    """How far the cowling's halves are swung open about their hinge at route frame f, radians, for
    an engine landing at route frame land (landing()): COWL_OPEN until it lands, then swinging shut,
    slow in and slow out, over COWL_CLOSE frames."""
    t = (f - land) / COWL_CLOSE
    t = min(1.0, max(0.0, t))
    return COWL_OPEN * (1 - t * t * t * (t * (6 * t - 15) + 10))


def look(pos, target, up=Vector((0, 0, 1))):
    """The camera's rotation looking from pos at target, with up as near to up as it can be."""
    f = (target - pos).normalized()
    r = f.cross(up)
    if r.length < 1e-6:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f)
    return Matrix((r, u, -f)).transposed().to_quaternion()


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = 0.6
    return m


def outside_only(m):
    """Render only the outside faces: from inside, the surface is clear and lets light through.

    For the skin, so a built skin seen from inside never closes off the view, and parts that meet
    render no faces inside one another.
    """
    nt = m.node_tree
    out = nt.nodes['Material Output']
    bsdf = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mix.inputs['Fac'])
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[1])
    nt.links.new(clear.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m


def blade_material():
    """The blades: black."""
    m = material('blade', (0.03, 0.03, 0.03))
    return m


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mark_freestyle(mesh, edges):
    """Marks the mesh's edges (indices) for Freestyle. Since Blender 5.0 the mark is the boolean edge
    attribute 'freestyle_edge', not MeshEdge.use_freestyle_mark."""
    edges = list(edges)
    if not edges:
        return
    attr = mesh.attributes.get('freestyle_edge') or mesh.attributes.new('freestyle_edge', 'BOOLEAN', 'EDGE')
    for i in edges:
        attr.data[i].value = True


def compositor(sc):
    """The node group of sc's compositor effect that lays the lines over the render (line_layers())."""
    return sc.compositor_effects['lines'].node_group


def fcurves(owner):
    """owner's keyed F-curves, which find() and remove() work on, or () if nothing of it is keyed.
    Since Blender 5.0 an action's curves are in the channel bag of the slot the owner uses, not in
    Action.fcurves."""
    from bpy_extras import anim_utils
    ad = owner.animation_data
    if not ad or not ad.action:
        return ()
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return bag.fcurves if bag else ()


def mesh_object(name, mesh, coll, mat, parent=None):
    o = bpy.data.objects.new(name, mesh)
    coll.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    o.parent = parent
    return o


def box(name, size, loc, coll, mat, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def cylinder(name, radius, depth, coll, mat, parent=None, axis='Y', segments=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    if axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    elif axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def srgb(c):
    """An sRGB colour in Blender's linear scene colour, so it renders back to the same value."""
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def buildable(groups):
    """Gives each build group's parts materials of their own that fade in from clear: a value
    node 'built' in each, 0 clear and 1 opaque, which main() animates per group. A material shared
    by two groups is copied for the second, so each group fades on its own."""
    owner = {}
    for g, coll in groups.items():
        for o in coll.all_objects:
            if o.type != 'MESH':
                continue
            for slot in o.material_slots:
                m = slot.material
                if m is None:
                    continue
                if owner.setdefault(m.name, g) != g:
                    copy = bpy.data.materials.get(f'{m.name} ({g})') or m.copy()
                    copy.name = f'{m.name} ({g})'
                    owner[copy.name] = g
                    slot.link = 'OBJECT'
                    slot.material = copy
    for name in owner:
        fading(bpy.data.materials[name])
    return owner


def fading(m):
    """Gives material m a value node 'built', 0 clear and 1 as it was, and returns its socket."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    shader = out.inputs['Surface'].links[0].from_socket
    built = nt.nodes.new('ShaderNodeValue')
    built.name = built.label = 'built'
    built.outputs[0].default_value = 1.0
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(built.outputs[0], mix.inputs['Fac'])
    nt.links.new(clear.outputs[0], mix.inputs[1])
    nt.links.new(shader, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return built.outputs[0]


def line_layers(sc, mode):
    """The view layers and compositing for the lines (issues #71 and #31), returning the layers
    Freestyle draws on.

    Both modes have a second view layer, 'lines', which draws the lines at one sample, since only
    its strokes are kept, as a pass of their own; the compositor lays them over the scene's layer's
    render with their alpha. It leaves out the corrugated skin and its rivets ('corrugated skin',
    'skin fasteners'): Freestyle would draw every ridge, and builds its view of every surface in
    view on each frame it draws, so they are in no line computation in either mode (Robert,
    2026-12-08). The skin's smooth stand-ins hide the same lines instead. The flight deck's
    finished skin ('flight deck corrugated') stays in: it lies inside its stand-in, so it hides
    only the lines #30's sheet hid, as it fades in over the push in (2026-12-08). It leaves out the
    engines likewise ('engine detail', #32): a bare radial would draw every fin, and their
    stand-ins ('engine stand-ins') draw them instead. And it leaves out the flight deck's glazing
    ('flight deck glass', #109): Freestyle takes a clear face for a solid one, so the panes would
    hide every line behind the windscreen, the nose propeller's at C among them.

    composite: the scene's layer renders everything without Freestyle, but the skin's and the
    engines' stand-ins, which there would only be clear layers to trace through, and the lines
    layer draws every line, without the fasteners either (the airframe's, the flight deck's and
    the engines' airframe's, 'engine fasteners'): the tens of thousands of rivets and bolts (#66)
    slow Freestyle down tenfold where much of the structure is in view. Without them they hide no lines
    in front of them: accepted for development renders only (Robert, 2026-12-07).
    single, as the final render is: the scene's layer is rendered and drawn on in one pass, as
    before #71, until the flight deck's glazing is first there, as its finished skin starts to fade
    in early in the push in (#109, sc['layered_from']): the panes must render in the scene's layer,
    where they would hide the lines. From then until nothing is drawn, the lines layer draws them,
    with the fasteners, so only the corrugated skin and its rivets, the engines and the glass are
    left out (go_to()).
    """
    sc.render.use_freestyle = True  # before the compositor's nodes, which offer its pass only then
    main = sc.view_layers[0]
    main.use_freestyle = mode == 'single'
    sc['lines_mode'] = mode
    lines = sc.view_layers.new('lines')
    lines.use_freestyle = True
    lines.freestyle_settings.as_render_pass = True
    lines.samples = 1
    lines.cycles.use_denoising = False

    def find(lc, name):
        if lc.name == name:
            return lc
        return next((hit for c in lc.children if (hit := find(c, name))), None)

    left_out = ['corrugated skin', 'skin fasteners', 'engine detail']
    if 'flight deck glass' in bpy.data.collections:  # check_split() builds no finished flight deck
        left_out.append('flight deck glass')
    if mode == 'composite':
        left_out += ['fasteners', 'flight deck fasteners', 'engine fasteners']
    for name in left_out:
        find(lines.layer_collection, name).exclude = True
    if mode == 'composite':  # the stand-ins only draw lines: in the render they are clear layers
        for name in ('skin stand-ins', 'engine stand-ins'):
            find(main.layer_collection, name).exclude = True
    # Blender 5: the compositor is a stack of effects, each a node group ending in a Group
    # Output (not a Composite node); this is the one effect, 'lines' (compositor()).
    nt = bpy.data.node_groups.new('lines', 'CompositorNodeTree')
    nt.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    sc.compositor_effects.new('lines').node_group = nt
    under = nt.nodes.new('CompositorNodeRLayers')
    under.layer = main.name
    strokes = nt.nodes.new('CompositorNodeRLayers')
    strokes.layer = lines.name
    # The lens's softness (SOFTNESS), on the render alone, under the lines: go_to() sets its size
    # on every frame and mutes it where there is none.
    soft = nt.nodes.new('CompositorNodeBlur')
    soft.name = soft.label = 'softness'
    soft.inputs['Type'].default_value = 'Gaussian'
    soft.inputs['Extend Bounds'].default_value = False
    soft.mute = True
    over = nt.nodes.new('CompositorNodeAlphaOver')
    over.name = over.label = 'lines over'  # go_to() mutes it once nothing is drawn
    nt.links.new(under.outputs['Image'], soft.inputs['Image'])
    nt.links.new(soft.outputs['Image'], over.inputs['Background'])
    nt.links.new(strokes.outputs['Freestyle'], over.inputs['Foreground'])
    nt.links.new(over.outputs['Image'], nt.nodes.new('NodeGroupOutput').inputs['Image'])
    return [main, lines] if mode == 'single' else [lines]


def line_styles(sc, layers, lines):
    """Freestyle line sets on each of layers for each build group's drawn parts: visible edges solid,
    hidden edges dashed. Unbuilt faces render clear but still hide the lines behind them, so the
    drawing reads as a solid. Returns each group's line styles, whose alpha main() animates.

    Edges marked for Freestyle are left out, whatever their type: the ring where the drawn
    fuselage is split (#30), and the instruments' needles, glass and dials. A line set combines its
    edge types all by 'or' or all by 'and', so each type has a line set of its own, 'and not
    marked', and each leaves out the types before it, so no edge is drawn twice: silhouettes;
    borders that are not silhouettes; creases that are neither."""
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    styles = {}
    for g in lines:
        styles[g] = []
        for kind in ('visible', 'hidden'):
            style = bpy.data.linestyles.new(f'{g} {kind}')
            style.color = srgb(LINE)
            style.use_dashed_line = kind == 'hidden'
            style.chaining = 'PLAIN'
            styles[g].append(style)
    for layer in layers:
        line_sets(layer, lines, styles)
    return styles


def line_sets(layer, lines, styles):
    """line_styles()'s line sets on one view layer, each drawn in its group's styles."""
    fs = layer.freestyle_settings
    fs.mode = 'EDITOR'
    fs.crease_angle = math.radians(140)  # the fuselage's chamfered corners are 135 degrees
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    for g, coll in lines.items():
        for kind, style in zip(('visible', 'hidden'), styles[g]):
            types = ('silhouette', 'border', 'crease')
            for i, edge in enumerate(types):
                ls = fs.linesets.new(f'{g} {kind} {edge}')
                ls.select_by_visibility = True
                ls.visibility = kind.upper()
                ls.select_by_edge_types = True
                for k, other in enumerate(types):  # a new line set has all three selected
                    setattr(ls, f'select_{other}', k <= i)
                    setattr(ls, f'exclude_{other}', k < i)
                ls.select_edge_mark = ls.exclude_edge_mark = True
                ls.edge_type_combination = 'AND'
                ls.select_by_collection = True
                ls.collection = coll
                ls.show_render = bool(coll.objects)  # the structure is in no drawing (#29)
                if g == 'systems':
                    # The flight deck is in none of the general drawings, so it has no hidden
                    # edges, and on the push in its lines show through the drawn skin round it: up
                    # to two surfaces deep, such as the cabin wall and a seat in front. Two more
                    # for the flight deck's finished skin, a solid sheet of two faces that fades in
                    # over them from early in the push in (#100): without them its lines went on
                    # the frame it was shown, and the flight deck was never seen drawn up close.
                    if kind == 'hidden':
                        ls.show_render = False
                    else:
                        ls.visibility = 'RANGE'
                        ls.qi_start, ls.qi_end = 0, 2 + 2
                ls.linestyle = style


def line_scale(sc):
    """Line widths and dashes for the render's height: they are set for a 1000-pixel frame."""
    k = sc.render.resolution_y / FRAME[1]
    sc.render.line_thickness = 1.0
    for style in bpy.data.linestyles:
        hidden = style.use_dashed_line
        style.thickness = (HIDDEN_PX if hidden else LINE_PX) * k
        if hidden:
            style.dash1, style.gap1 = (round(v * k) for v in DASH)


# --- The scene -------------------------------------------------------------------------------------


# The film's view transform (Robert, 2026-12-09): Standard at A and B and on to the workshop, so the
# blueprint blue is the page's --paper exactly, and FILM_VIEW from the frame the blueprint is gone
# (sc['film_from'], go_to()), so sunlit surfaces roll off where Standard rendered them flat and
# blue-white and clipped them. An enum, it cannot be keyed: go_to() sets it on every render.
FILM_VIEW = 'AgX'


def film_view(sc, after):
    """Sets the scene's view transform: FILM_VIEW after the blueprint, else Standard; no look."""
    sc.view_settings.view_transform = FILM_VIEW if after else 'Standard'
    sc.view_settings.look = 'None'


# The view transform as go_to() sets it, for scrubbing a --save'd .blend: a handler registered here
# is not saved, so the .blend carries it as a text block that registers itself when the file opens,
# if Blender is allowed to run its scripts (Preferences, Save & Load, Auto Run Python Scripts).
# Without that, the .blend shows Standard throughout, as at frame 1.
FILM_VIEW_SCRIPT = f"""import bpy


def film_view(scene, *_):
    after = scene.frame_current >= scene.get('film_from', scene.frame_current + 1)
    want = {FILM_VIEW!r} if after else 'Standard'
    if scene.view_settings.view_transform != want:
        scene.view_settings.view_transform = want
        scene.view_settings.look = 'None'


handlers = bpy.app.handlers.frame_change_pre
handlers[:] = [h for h in handlers if h.__name__ != 'film_view']
handlers.append(film_view)
"""


def film_view_script():
    """Adds FILM_VIEW_SCRIPT to the file as a text block that runs as it opens."""
    text = bpy.data.texts.new('film_view.py')
    text.write(FILM_VIEW_SCRIPT)
    text.use_module = True


def reset(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    sc = bpy.context.scene
    # Cycles, not EEVEE: EEVEE fits its sun shadows round the camera, so the camera 10 km out
    # after B loses them, and the cut from orthographic shows. Cycles renders the two the same.
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    # Rays seen through the skin from inside pass several layers, and at A and B a ray through the
    # flight deck, not yet built and so clear (#30), passes its hundreds of small parts and screws:
    # one that runs out of bounces stops dark, as specks on the blueprint.
    sc.cycles.transparent_max_bounces = 128
    # Cycles renders a frame larger than its tile size in tiles, and a tiled frame of two view layers
    # comes out with neither denoised, the lines layer's denoising being off: the still at D at 2560
    # px was all noise (#35). So no frame is tiled: the tile is larger than any (write_frames()).
    sc.cycles.tile_size = TILE
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = 'GPU'
            print(f'rendering on {gpus[0].name}')
            break
    else:
        print('no GPU found: rendering on the CPU, slowly (CLAUDE.md, GPU work needs a local machine)')
    sc.render.resolution_x = width
    sc.render.resolution_y = round(width / ASPECT / 2) * 2
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.render.use_motion_blur = False  # engines/spin.py's flags() turns it on, for the propellers alone
    sc.render.image_settings.media_type = 'IMAGE'  # Blender 5: before file_format
    sc.render.image_settings.file_format = 'PNG'
    film_view(sc, False)
    world = bpy.data.worlds.new('world')
    nt = world.node_tree
    light = nt.nodes['Background']
    light.inputs['Color'].default_value = (0.32, 0.34, 0.38, 1)
    light.inputs['Strength'].default_value = 1.0
    # What the camera sees of the world: blueprint blue at A and B, where the scene is all
    # blueprint, so the lines show on it; main() animates the value node 'blueprint' (#28). It
    # lights nothing: other rays see the grey.
    paper = nt.nodes.new('ShaderNodeBackground')
    paper.inputs['Color'].default_value = (*srgb(PAPER), 1)
    path = nt.nodes.new('ShaderNodeLightPath')
    blueprint = nt.nodes.new('ShaderNodeValue')
    blueprint.name = blueprint.label = 'blueprint'
    blueprint.outputs[0].default_value = 1.0
    seen = nt.nodes.new('ShaderNodeMath')
    seen.operation = 'MULTIPLY'
    nt.links.new(path.outputs['Is Camera Ray'], seen.inputs[0])
    nt.links.new(blueprint.outputs[0], seen.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(seen.outputs[0], mix.inputs['Fac'])
    nt.links.new(light.outputs[0], mix.inputs[1])
    nt.links.new(paper.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    sc.world = world
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(35), math.radians(15), math.radians(-30))
    sc.collection.objects.link(sun)
    return sc


# --- The airframe (issue #29) -----------------------------------------------------------------------
# Shapes and structure fitted by eye to photographs of 5-AT-Bs and to the published span and length
# (plan, "Airframe (#29)"). All in the level airframe's frame, under 'attitude'.

# Fuselage stations: (y, half width at the floor, half width at the top, floor z, top z, crown).
# Flat sides leaning in a little, a flat floor, and a top that is flat under the wing and arched
# behind it, rising by `crown` above the top of the sides.
#
# The flight deck (#30) is shaped to the reference photograph of NC8407's cockpit and to photographs
# of 5-AT-Bs: a low nose deck over the nose engine, so the pilots see over it, and the glazing and
# its frames as the photograph has them (plan, "The flight deck (#30)"), each placed by casting a
# ray from camera C (flight_deck/layout.py) through its place in the photograph to the wall, the
# roof or the windscreen it lies in. The windscreen is two wide flat panes in a deep V, from the
# centre post on the nose deck back to corner posts on the walls beside the wheels, under a riveted
# header beam; outboard of the panes the nose deck runs back along the walls to the corner posts,
# at the height of the panes' foot, and the panel sits under it. Aft of the corner posts, the side
# windows, over a sill ledge. Over the pilots, the roof's glazing, from the header to the wing's
# leading edge: an arch across it carrying the hatch's placards, two triangular panes between the
# header and the arch either side of a centre spine, and aft of the arch the hatch between two
# members running aft, and an outer pane each side curving down to the side windows. The
# fuselage's sections there are cockpit_section()'s.
WINDSCREEN_SILL = (3.58, 2.626)  # the centre post's foot, (y, z): the nose deck's top on the centreline
WINDSCREEN_HEAD = (3.576, 2.863)  # the centre post's top: the header's underside on the centreline
CORNER_Y = 2.985  # the corner posts' middle along the fuselage, on the walls
CORNER_W = 0.05  # and their width, along it and across
CORNER_Z = (2.615, 2.835)  # the windscreen's sill and head at the corner posts: the panes' corners
HEADER_DEPTH = 0.075  # the header beam's depth, up the windscreen's plane from the panes' head
SIDE_WINDOW = (1.90, 2.50, 2.83)  # the side windows: their aft end (y), sill and head (z); forward, the corner posts
RAIL = (0.64, 2.93)  # the roof's rail at the corner posts, (x, z): the outer panes' foot; aft of them it is roof_edge()'s
ROOF_AFT = 2.575  # the aft end of the roof's glazing: plain roof from there up to the wing's leading edge (#76)
# The roof aft of the arch, across: (x, z) on the skin from the centreline out to the corner posts'
# tops; and the arch's line in plan, (x, y), from the centreline out to the header at the corner
# posts, where it comes down to it.
# The roof (#76, fitted to NC8407's photographs): one curve across, a quarter ellipse each side
# from the eave up to the middle, the same from the windscreen to the wing. The eave is the
# header's top beside the windscreen and, aft of the corner posts, the top of the strip over the
# side windows' head, as deep as the header. ROOF_CROWN is the middle's height, (y, z): it climbs
# from the header to the wing's leading edge. Aft of the leading edge the roof runs just inside
# the wing's underside.
# The middle is one convex curve in profile, from the centre post's top to the crown at the wing's
# leading edge, steepest over the windscreen and level where it meets the wing (Robert, 2026-12-10).
ROOF_CROWN = [(1.90, 3.20), (2.10, 3.20), (2.45, 3.165), (2.80, 3.105), (3.15, 3.03), (3.555, 2.94)]
ROOF_TUCK = 0.008  # the roof runs this far inside the wing's underside, aft of its leading edge
RAIL_SHARE = 0.92  # the roof's rail, the outer panes' foot: this share of the way out to the eave
ARCH_LINE = [(0.0, 2.95), (0.23, 2.94), (0.43, 2.90), (0.59, 2.83), (0.70, 2.78)]
HATCH = (2.62, 0.40)  # the hatch, aft of the arch: its aft edge (y) and its sides, the members running aft (x)
DECK_BLEND = 1.60  # the cabin's sections from here aft; the flight deck's blend into them from SIDE_WINDOW[0]
# The fuselage starts at the firewall, on the foremost frame (FIRST_FRAME): ahead of it the nose is
# an open engine bay until the nose engine lands at E (Robert, 2026-12-08; #32). The first station
# is the section the nose had there when it ran on to 4.00 m.
FUSELAGE = [
    # The nose and the cab (#76): half widths, floor and top fitted to NC8407's photographs, its
    # widths made 1.12 times wider to meet this fuselage's sides (blender/reference/).
    (3.70, 0.44, 0.509, 1.345, 2.58, 0.06),
    (WINDSCREEN_SILL[0], 0.49, 0.505, 1.32, WINDSCREEN_SILL[1], 0.056),
    (3.30, 0.585, 0.59, 1.30, 2.85, 0.05),
    (CORNER_Y + CORNER_W / 2, 0.71, 0.626, 1.28, 3.05, 0.05),  # at the corner posts' forward face, a ring of the skin's
    (2.60, 0.77, 0.64, 1.265, 3.05, 0.05),
    (1.90, 0.80, 0.722, 1.25, 3.05, 0.0),
    (1.60, 0.81, 0.70, 1.25, 3.05, 0.0),
    (-1.75, 0.81, 0.70, 1.25, 3.05, 0.0),
    (-3.40, 0.77, 0.65, 1.36, 3.03, 0.12),
    (-5.60, 0.60, 0.48, 1.74, 2.99, 0.15),
    (-8.00, 0.36, 0.27, 2.24, 2.78, 0.10),  # aft of DECK_START the top is the decking (#68)
    (-9.78, 0.08, 0.06, 2.62, 2.84, 0.03),
]
CHAMFER = 0.07  # the floor's corners
SILL, HEAD = 0.45, 0.80  # the cabin windows' sill and head, as shares of the side's height
WINDSCREEN = (SIDE_WINDOW[0], WINDSCREEN_SILL[0])  # y range of the flight deck's glazing in the sides and top
POSTS = (CORNER_Y - CORNER_W / 2, CORNER_Y + CORNER_W / 2)  # y range of the corner posts: the windscreen ahead
ROOF_OPEN = (-1.72, 1.52)  # y range where the wing's flat underside is the cabin roof
DOOR = (-3.90, -2.95)  # the frame bay of the cabin door, on the starboard side
DOOR_SIZE = (0.70, 1.24)  # the door's width and height: straight sides, round top and bottom
DOOR_SILL = 0.08  # the door's bottom above the floor
DOOR_STIFFENERS = 0.40  # the door's two stiffeners apart, as a share of its straight sides (Robert, 2026-12-07)

# The wing: a rectangular centre section on the cabin roof, outer panels tapering in chord and
# depth to rounded tips, and a thick section with a flat underside.
WING_LE = 2.10  # the centre section's leading edge
ROOF_GLAZING = (ROOF_AFT, WINDSCREEN_HEAD[0])  # y range of the glazing in the flight deck's roof (#30)
WING_CHORD, WING_THICK = 3.80, 0.68
WING_LOW = 3.05  # the centre section's underside: the cabin roof
CENTRE = 4.90  # half span of the centre section
TIP_CHORD, TIP_THICK = 2.05, 0.26
DIHEDRAL = math.radians(2.5)  # of the outer panels' underside
STRAIGHT = 0.20  # the chord share kept straight across the span; the taper is either side of it
TIP_ROUND = 0.95  # metres over which the tips round off in plan

# Tail: each surface's outline in plan, as (along, y) corners, `along` being metres out from the
# root (the tailplane's centreline, the fin's root on the tailplane), with the radius each corner
# is rounded to. Fitted to the cutaways and the Wylam plan (Robert, 2026-12-07): a square
# tailplane with full-span elevators; a fin with a swept leading edge and a flat top; a large
# rudder with a straight trailing edge and a flat top, a horn balance reaching forward over the
# fin, and running down below the tailplane behind the end of the fuselage.
TAIL_OUTLINES = {
    ('tailplane', False): [((0.0, -8.15), 0), ((2.85, -8.15), 0.30), ((2.85, -9.45), 0), ((0.0, -9.45), 0)],
    ('tailplane', True): [((0.12, -9.48), 0), ((2.85, -9.48), 0), ((2.85, -10.10), 0.25), ((0.12, -10.10), 0)],
    ('fin', False): [((0.0, -8.35), 0), ((1.30, -9.20), 0.12), ((1.30, -9.75), 0), ((0.0, -9.75), 0)],
    ('fin', True): [((-0.45, -9.78), 0), ((1.33, -9.78), 0), ((1.33, -9.25), 0), ((1.56, -9.25), 0.10),
                    ((1.56, -10.45), 0.18), ((-0.30, -10.45), 0.20), ((-0.45, -10.25), 0)],
}
TAIL_THICK = 0.09  # the fixed surfaces' depth, as a share of their chord
CONTROL_DEPTH = {'tailplane': 0.07, 'fin': 0.08}  # the elevators' and rudder's depth at the hinge
TAIL_Z = 2.89  # the tailplane's underside, on the top of the rear fuselage
TAIL_ROOT = TAIL_Z + 0.5 * TAIL_THICK * 1.30  # the tailplane's mid-depth at its root: the fin's root


def pchip(xs, ys):
    """A smooth curve through the points, with no overshoot between them (Fritsch-Carlson)."""
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(k for k in range(n - 1) if xs[k] <= x)
        t = (x - xs[i]) / h[i]
        return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i]
                + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1])
    return f


_fus = [pchip(*zip(*[(s[0], s[k]) for s in reversed(FUSELAGE) if s[k] is not None])) for k in range(1, 6)]

# The decking (#68): the rear fuselage's top rises to the tailplane, which slides into it, as the
# 1929 Ford book of instruction and NASM's photographs show. From DECK_START aft the top blends
# into the tailplane's underside at its root, reaching it at a tenth of the root chord, and runs
# just inside it to the tail post; the arch flattens to DECK_CROWN under the tailplane.
DECK_START = -5.60
DECK_SEAT = 0.004  # metres the decking runs up inside the tailplane's underside, so no gap shows
DECK_CROWN = 0.015


def decking(y):
    """The top of the decking at y: the tailplane root's underside, held at a tenth of the chord
    ahead of that and at its trailing edge behind it."""
    front, back = tail_chord('tailplane', False, 0.0)
    share = min(max((front - y) / (front - back), 0.10), 1.0)
    return tail_point('tailplane', 0.0, share, 'lower').z + DECK_SEAT


def _decked(f, under):
    """f, one of the fuselage's curves, blended from DECK_START aft into under(y)."""
    front = TAIL_OUTLINES[('tailplane', False)][0][0][1]
    end = front - 0.10 * (front - TAIL_OUTLINES[('tailplane', False)][2][0][1])

    def g(y):
        w = smooth((DECK_START - y) / (DECK_START - end))
        return f(y) if w <= 0 else lerp(f(y), under(y), w)
    return g


_fus[3] = _decked(_fus[3], decking)
_fus[4] = _decked(_fus[4], lambda y: DECK_CROWN)
ARCH = 16  # segments across the top
CABIN_ARCH = 10  # the segments the cabin's and the rear fuselage's arch is shaped with (cabin_section())


def side_heights(y, zb, z_side):
    """The heights of the cabin's sill and head points on the side at y: its windows' (SILL, HEAD)."""
    low = zb + CHAMFER
    return lerp(low, z_side, SILL), lerp(low, z_side, HEAD)


def wall_x(y, z):
    """The half width of the fuselage's flat side at y and height z."""
    hb, ht, zb, zt, _ = (f(y) for f in _fus)
    return lerp(hb, ht, (z - zb) / max(zt - zb, 1e-6))


def _profile(points):
    """A smooth curve through (x, z) points from the centreline out (pchip) and their mirror, so it
    crosses the centreline level, held at its ends beyond them."""
    pts = [(-x, z) for x, z in reversed(points[1:])] + list(points)
    return pchip(*zip(*pts))


arch_y = _profile(ARCH_LINE)
roof_crown = pchip(*zip(*ROOF_CROWN))


def roof_eave(y):
    """The roof's eave at y, (x, z): where its curve starts up from the side."""
    if y <= CORNER_Y:
        z = SIDE_WINDOW[2] + HEADER_DEPTH
        return wall_x(y, z), z
    top = windscreen_at('top', y)
    return top.x, top.z


def roof_edge(y):
    """The roof's rail at y, (x, z): RAIL_SHARE of the way out to the eave, on the roof."""
    x = RAIL_SHARE * roof_eave(min(y, CORNER_Y))[0]
    return x, roof_z(x, y)


def windscreen():
    """The windscreen's lines, each from the centre post (share 0) out to the starboard corner post
    (share 1), as functions of the share: its foot ('foot') along the nose deck, its head ('head'),
    the header's underside, and the header's top ('top'), HEADER_DEPTH up the pane's plane from the
    head. The panes are flat: the foot and the head lie in one plane, which the photograph's corner
    posts and centre post fix."""
    y = POSTS[1]  # the panes' outer edge, at the corner posts' forward face
    foot0, head0 = Vector((0, *WINDSCREEN_SILL)), Vector((0, *WINDSCREEN_HEAD))
    foot1 = Vector((wall_x(y, CORNER_Z[0]), y, CORNER_Z[0]))
    head1 = Vector((wall_x(y, CORNER_Z[1]), y, CORNER_Z[1]))
    up0 = (head0 - foot0).normalized()  # up the centre post
    up1 = (head1 - foot1).normalized()  # up the corner
    top0, top1 = head0 + up0 * HEADER_DEPTH, head1 + up1 * HEADER_DEPTH
    return {k: (lambda a, b: (lambda s: a.lerp(b, s)))(a, b)
            for k, (a, b) in {'foot': (foot0, foot1), 'head': (head0, head1), 'top': (top0, top1)}.items()}


WINDSCREEN_LINES = None  # windscreen(), made when first needed


def windscreen_line(kind):
    """windscreen()'s line kind."""
    global WINDSCREEN_LINES
    if WINDSCREEN_LINES is None:
        WINDSCREEN_LINES = windscreen()
    return WINDSCREEN_LINES[kind]


def windscreen_at(kind, y):
    """The point of the windscreen's line kind on the starboard pane at y; ahead of the line's
    centre end, the centre post's point at y, and the post's foot ahead of that."""
    line = windscreen_line(kind)
    a, b = line(0.0), line(1.0)
    if y <= a.y:
        return line(min(1.0, (a.y - y) / (a.y - b.y)))
    foot, head = windscreen_line('foot')(0.0), windscreen_line('head')(0.0)
    return foot.lerp(head, min(1.0, max(0.0, (foot.y - y) / (foot.y - head.y))))


def _roof_shares(y):
    """The roof's points across a section at y, as falling shares of the eave's x from the eave
    (1) to the middle (0): evenly round the quarter ellipse, as many as the section's top has for
    the roof (cockpit_section()), so the roof's sheet, frames and glass lie on the skin's facets."""
    if y <= CORNER_Y:  # the eave, the rail and on to the middle
        n = ARCH // 2 - 2
        a0 = math.acos(RAIL_SHARE)
        return [1.0] + [math.cos(a0 + (math.pi / 2 - a0) * k / n) for k in range(n)] + [0.0]
    n = ARCH // 2 - 2  # beside the windscreen: the header's top and on to the middle
    return [1.0] + [math.cos(math.pi / 2 * k / n) for k in range(1, n)] + [0.0]


def roof_z(x, y):
    """The height of the roof's skin at (x, y) in the flight deck: a quarter ellipse from the eave
    (roof_eave()) up to the middle (roof_crown), in the straight facets the skin has
    (_roof_shares()), and under the wing no higher than just inside its underside."""
    xe, ze = roof_eave(y)
    if xe < 1e-6:
        return ze
    u = min(1.0, abs(x) / xe)
    rise = max(roof_crown(y) - ze, 0.0)
    shares = _roof_shares(y)
    z = ze
    for u0, u1 in zip(shares, shares[1:]):
        if u1 <= u <= u0:
            z0, z1 = (ze + rise * math.sqrt(max(0.0, 1 - v * v)) for v in (u0, u1))
            z = z0 + (z1 - z0) * (u0 - u) / max(u0 - u1, 1e-9)
            break
    if y < WING_LE:
        y_le, chord, low, thick = wing_at(x)
        z = min(z, low + wing_lower(min(max((y_le - y) / chord, 0.0), 1.0)) * thick - ROOF_TUCK)
    return z


# The nose deck (#32): flat from the head of each side in to a rounded crown over its middle, the
# crown NOSE_CROWN of the half width wide at the firewall and narrowing aft to NOSE_POST at the
# windscreen's foot, where the deck meets the flat strips running back beside the panes at the
# centre post.
# Since #76 the deck is 0.12 m long, from the windscreen's foot (3.58) to the firewall: with #32's
# crown, 0.6 of the half width at the firewall and 0.02 at the post, the flat run fanned out across
# it and creased 18 degrees against the crown. A crown half as wide does not (4.6 degrees).
NOSE_CROWN, NOSE_POST = 0.30, 0.04


def nose_deck(x_side, z_side, zt, crown):
    """The nose deck's top at a section, its starboard half as (x, z) from beside the side's head
    (x_side, z_side) to the centreline at zt, ARCH // 2 + 1 points: a flat run in from the head to
    the crown, crown metres either side of the centreline, and the crown a circular arc, level
    across the centreline and meeting the flat run along its line, in equal steps. #31's deck was a
    point halfway across and a flat middle, which shaded as facets; this one turns by a few degrees
    from face to face (#32)."""
    n = ARCH // 2  # the crown's steps
    h = zt - z_side

    def rise(phi):  # the deck's rise from the head to the centreline with its flat run at phi
        return (x_side - crown) * math.tan(phi) + crown * (1 - math.cos(phi)) / math.sin(phi)
    lo, hi = 1e-6, math.pi / 2 - 1e-6
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if rise(mid) < h else (lo, mid)
    phi = (lo + hi) / 2
    r = crown / math.sin(phi)
    return [(r * math.sin(t), zt - r * (1 - math.cos(t))) for t in (phi * (1 - i / n) for i in range(n + 1))]


def cockpit_section(y):
    """The flight deck's section at y forward of DECK_BLEND, as (heights of the starboard side's
    bottom, sill and head points, the top's starboard half as (x, z) from its outer point to the
    centreline): the top's eleven points (ARCH) are the starboard half and its mirror.

    - Ahead of the windscreen (the nose): the head at the top of the side, and the smooth deck
      across (nose_deck()), its crown narrowing aft to the centre post at the windscreen's foot,
      where the deck meets the flat strips beside the panes.
    - Beside the windscreen: the head at the top of the side, where the nose deck runs back along
      the wall; the panes' foot, their head, the header's top, two points of the roof's triangular
      panes and its middle.
    - Beside the side windows: their sill and head, two points up the strip over the head to the
      roof's rail, the rail, and points of the roof across.
    - Between DECK_BLEND and the side windows' aft end, blended into the cabin's section."""
    hb, ht, zb, zt, crown = (f(y) for f in _fus)
    low = zb + CHAMFER

    def deck_side(y):
        """The nose deck's side at y: the height of the top of the side."""
        _, _, _, top, crown = (f(y) for f in _fus)
        rise = max(crown, 0.0)
        return top - rise - 0.10 * smooth(rise / 0.05)
    # The nose deck, as high at its sides and middle as before. At the windscreen's foot itself
    # the section is the windscreen's, every point of its top on the centre post's foot: with the
    # deck's there, the skin and the glass ran from the deck's crown up to the post's head, a
    # sliver standing ahead of the post (#76).
    if y > WINDSCREEN_SILL[0]:
        z_side = deck_side(y)
        x_side = wall_x(y, z_side)
        sill = min(SIDE_WINDOW[1], lerp(low, z_side, 0.85))
        t = smooth((y - WINDSCREEN_SILL[0]) / (FUSELAGE[0][0] - WINDSCREEN_SILL[0]))
        return (low, sill, z_side), nose_deck(x_side, z_side, zt, lerp(NOSE_POST, NOSE_CROWN * x_side, t))
    if y >= CORNER_Y:  # beside the windscreen
        nose = deck_side(WINDSCREEN_SILL[0])
        z_wall = lerp(CORNER_Z[0], nose, smooth((y - CORNER_Y) / (WINDSCREEN_SILL[0] - CORNER_Y)))
        foot, head, top = (windscreen_at(k, y) for k in ('foot', 'head', 'top'))
        s = top.x
        roof = [(s * k, roof_z(s * k, y)) if s > 1e-6 else (0.0, top.z) for k in _roof_shares(y)[1:]]
        sill = min(SIDE_WINDOW[1], lerp(low, z_wall, 0.85))
        return (low, sill, z_wall), [(foot.x, foot.z), (head.x, head.z), (top.x, top.z)] + roof
    # Beside the side windows: the strip over their head up to the rail, as the windscreen's pane
    # and the header's skin are ahead of the corner posts, and the roof from the rail across, its
    # points as the windscreen's roof's at the posts.
    head = (wall_x(y, SIDE_WINDOW[2]), SIDE_WINDOW[2])
    eave = roof_eave(y)
    strip = [(lerp(head[0], eave[0], k / 2), lerp(head[1], eave[1], k / 2)) for k in (1, 2)]
    side = strip + [(eave[0] * k, roof_z(eave[0] * k, y)) for k in _roof_shares(y)[1:]]
    heights = (low, SIDE_WINDOW[1], SIDE_WINDOW[2])
    if y >= SIDE_WINDOW[0]:
        return heights, side
    # Blended into the cabin's section, the top's points into its arch's (cabin_section()).
    w = smooth((y - DECK_BLEND) / (SIDE_WINDOW[0] - DECK_BLEND))
    cab_heights, cab_top = cabin_section(y)
    return (tuple(lerp(c, d, w) for c, d in zip(cab_heights, heights)),
            [(lerp(c[0], d[0], w), lerp(c[1], d[1], w)) for c, d in zip(cab_top, side)])


def cabin_section(y):
    """The section's side heights and the top's starboard half, as cockpit_section() gives them,
    aft of the flight deck: flat sides, and a top that is flat under the wing and arched behind it,
    rounding over the top of the sides."""
    hb, ht, zb, zt, crown = (f(y) for f in _fus)
    rise = max(crown, 0.0)
    shoulder = 0.10 * smooth(rise / 0.05)  # the arch's corners round over the top of the sides
    z_side = zt - rise - shoulder
    x_top = wall_x(y, z_side)
    # The arch keeps the ten segments it had before the flight deck's roof took more (#76), so the
    # cabin's and the rear fuselage's shape is unchanged: the points ARCH adds are midpoints of
    # its segments, nearest the middle first, which lie on it.
    base = CABIN_ARCH // 2
    top = []
    for i in range(base + 1):
        a = math.pi * i / CABIN_ARCH
        c, s = math.cos(a), math.sin(a)
        p = 3.0  # a rounded-off box arch
        x = x_top * abs(c) ** (2 / p)
        z = z_side + (rise + shoulder) * abs(s) ** (2 / p) if rise + shoulder > 0 else z_side
        top.append((x, z))
    for k in range(ARCH // 2 - base):
        i = len(top) - 1 - 2 * k  # the segment ending at this point, counting in from the middle
        top.insert(i, ((top[i - 1][0] + top[i][0]) / 2, (top[i - 1][1] + top[i][1]) / 2))
    return (zb + CHAMFER, *side_heights(y, zb, z_side)), top


def fuselage_section(y):
    """The fuselage's outline at y, as (x, z) points round from the floor's port corner: the same
    number of points at every y, so the sections loft; where the flight deck's top narrows to its
    middle, several points fall together. Also returns the index of each named point."""
    hb, ht, zb, zt, crown = (f(y) for f in _fus)
    heights, half = cockpit_section(y) if y > DECK_BLEND else cabin_section(y)
    pts, at = [], {}
    at['floor port'] = len(pts); pts.append((-hb + CHAMFER, zb))
    at['floor starboard'] = len(pts); pts.append((hb - CHAMFER, zb))
    names = ('bottom', 'sill', 'head')
    for name, z in zip(names, heights):
        at[f'{name} starboard'] = len(pts); pts.append((wall_x(y, z), z))
    top = half + [(-x, z) for x, z in reversed(half[:-1])]
    at['top starboard'] = len(pts)
    pts.extend(top)
    at['top port'] = len(pts) - 1
    for name, z in reversed(list(zip(names, heights))):
        at[f'{name} port'] = len(pts); pts.append((-wall_x(y, z), z))
    at['arch'] = (at['top starboard'], at['top port'])
    return pts, at


def fuselage_ys(step):
    """Ring positions from nose to tail, about `step` apart, with every station among them."""
    out = []
    for (y0, *_), (y1, *_) in zip(FUSELAGE, FUSELAGE[1:]):
        n = max(1, round((y0 - y1) / step))
        out.extend(y0 + (y1 - y0) * i / n for i in range(n))
    out.append(FUSELAGE[-1][0])
    return out


def fuselage_grid():
    """The skin's rings nose to tail: their ys, their points and each one's named points. A ring
    falls on every station, on the windscreen's head and the header's top at the centre post, either side of the corner
    posts, at the side windows' aft end, the wing's leading edge and the bulkhead behind the flight
    deck, where the skin's openings and the flight deck's sections change."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from this module
    # And on the header's top at the centre post, so the header is whole there (#76).
    extra = [WINDSCREEN_HEAD[0], windscreen_line('top')(0).y, *POSTS, ROOF_AFT, SIDE_WINDOW[0], WING_LE, BULKHEAD_Y]
    stations = {s[0] for s in FUSELAGE}
    # A ring of the loft's within 2 cm of an added one goes, unless it is a station: no slivers.
    ys = [y for y in fuselage_ys(0.12) if y in stations or min(abs(y - e) for e in extra) > 0.02]
    ys = sorted(set(ys) | set(extra), reverse=True)
    rings, ats = [], []
    for y in ys:
        pts, at = fuselage_section(y)
        rings.append([Vector((x, y, z)) for x, z in pts])
        ats.append(at)
    return ys, rings, ats


def skin_open(j, ym, at):
    """Whether the skin's face j round the section is open between rings either side of ym: the
    cabin roof under the wing, and the flight deck's glazing (#30): the windscreen's panes, the side
    windows from their sills to their heads, and the roof's glazing, from the header's top over to
    the other's beside the windscreen and from rail to rail behind it, to the wing's leading edge.
    Across the corner posts only the roof is open; the faces there are behind the posts."""
    top0, top1 = at['arch']
    on_top = top0 <= j < top1
    if on_top and ROOF_OPEN[0] < ym < ROOF_OPEN[1]:
        return True
    if not WINDSCREEN[0] < ym < WINDSCREEN[1]:
        return False
    k = j - top0  # the face's place across the top, 0 at its starboard edge
    roof = 2 <= k < ARCH - 2  # the windscreen's roof: from one header's top to the other's
    if ym > POSTS[1]:
        return k in (0, ARCH - 1) or roof  # the windscreen's panes, and the roof
    if ym < POSTS[0]:
        if j in (at['sill starboard'], at['head port']):
            return True  # the side windows
        return roof and ym > ROOF_GLAZING[0]  # the roof, from rail to rail
    return roof


def roof_face(j, ym, at):
    """Whether the skin's face j round the section at ym is the flight deck's roof: among
    skin_open()'s faces, since no ring's frame crosses it, but skinned, with the canopy's windows
    cut in it (roof_panes())."""
    if not WINDSCREEN[0] < ym < WINDSCREEN[1] or not 2 <= j - at['arch'][0] < ARCH - 2:
        return False
    return ym > POSTS[0] or ym > ROOF_GLAZING[0]


ROOF_PANES = None  # roof_panes(), made when first needed


def roof_panes():
    """The flight deck's roof (roof_face()) as skin with the canopy's windows (canopy_windows())
    cut through it (Robert, 2026-12-10: NC8407's roof is sheet with panes set in it, not glass
    over a frame): (points, skin, glass), the points on the skin's own rings and facets
    (fuselage_grid()), and the skin's and the panes' triangles as indices into them, facing up.
    Each facet of the grid is cut where the windows' outlines cross it, so the roof's edge is the
    grid's own points and it joins the skin round it with no seam."""
    global ROOF_PANES
    if ROOF_PANES is not None:
        return ROOF_PANES
    from mathutils.geometry import delaunay_2d_cdt
    ys, grid, ats = fuselage_grid()
    n = len(grid[0])
    flat, solid, index = [], [], {}

    def vert(p):
        key = (round(p.x, 6), round(p.y, 6))
        if key not in index:
            index[key] = len(flat)
            flat.append(Vector((p.x, p.y)))
            solid.append(p.copy())
        return index[key]

    def ccw(face):
        area = sum(flat[a].x * flat[b].y - flat[b].x * flat[a].y for a, b in zip(face, face[1:] + face[:1]))
        return face if area > 0 else face[::-1]

    faces = []
    for i in range(len(ys) - 1):
        ym = (ys[i] + ys[i + 1]) / 2
        for j in range(n):
            if not roof_face(j, ym, ats[i]):
                continue
            q = [vert(grid[a][b % n]) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                # Where the roof narrows to the centre post its points fall together: no face.
                if len(set(tri)) == 3 and abs((flat[tri[1]] - flat[tri[0]]).cross(flat[tri[2]] - flat[tri[0]])) > 1e-9:
                    faces.append(ccw(list(tri)))
    facets, ring_points = len(faces), len(flat)
    planes = []  # each facet's height over the plan, z = a x + b y + c
    for f in faces:
        p, q, r = (solid[k] for k in f)
        normal = (q - p).cross(r - p)
        planes.append((-normal.x / normal.z, -normal.y / normal.z, p.z + (normal.x * p.x + normal.y * p.y) / normal.z))
    for loop in canopy_windows():
        faces.append(ccw([vert(Vector((p.x, p.y, 0.0))) for p in loop]))
    coords, _, tris, orig_verts, _, orig_faces = delaunay_2d_cdt(flat, [], faces, 1, 1e-6)
    points = [None] * len(coords)
    skin, glass = [], []
    for tri, orig in zip(tris, orig_faces):
        on = [k for k in orig if k < facets]
        if not on:
            c = sum((coords[k] for k in tri), Vector((0.0, 0.0))) / 3
            raise RuntimeError(f'a canopy window reaches off the roof at ({c.x:.3f}, {c.y:.3f})')
        a, b, c = planes[on[0]]
        for k in tri:
            if points[k] is None:
                ring = [v for v in orig_verts[k] if v < ring_points]  # one of the grid's own points: exactly
                points[k] = solid[ring[0]].copy() if ring else Vector((coords[k].x, coords[k].y, a * coords[k].x + b * coords[k].y + c))
        (glass if len(on) < len(orig) else skin).append(tuple(tri))
    # Only the points its faces use.
    used = sorted({k for tri in skin + glass for k in tri})
    place = {k: i for i, k in enumerate(used)}
    points = [points[k] for k in used]
    skin, glass = ([tuple(place[k] for k in tri) for tri in tris] for tris in (skin, glass))
    ROOF_PANES = (points, skin, glass)
    return ROOF_PANES


def header_skin(j, ym, at):
    """Whether the skin's face j round the section at ym is the header's, over the windscreen's
    head, where the header beam is behind it (#30)."""
    return POSTS[1] < ym < WINDSCREEN_SILL[0] and j - at['top starboard'] in (1, ARCH - 2)


def fuselage_mesh(part='all'):
    """The fuselage's skin, lofted through its sections nose to tail, open where skin_open() says,
    and open at the nose, where the firewall closes it (#32). part 'forward' is the skin ahead of
    the bulkhead behind the flight deck (BULKHEAD_Y) and 'aft' the rest; the ring where they meet
    is a Freestyle edge mark on both, so the drawing, which leaves edge marks out, draws no line at
    the split (#30).

    The windscreen's centre post is drawn (Robert, 2026-12-11, issue #100): a strip down the
    panes' crease from the nose deck to the header, as wide along each pane as the flange of the
    angle the finished post carries outside (CENTRE_ANGLE), so the drawing has the outline the
    finished windscreen has there. Without it the crease is an edge with no faces, which Freestyle
    does not draw, and the two panes' openings were one, with no post at A, at B or on the moves
    until the finished flight deck faded in. Its ends lie along the nose deck's and the header's
    own borders and are Freestyle edge marks, so those lines are drawn once."""
    from flight_deck.layout import BULKHEAD_Y
    ys, grid, ats = fuselage_grid()
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in ring] for ring in grid]
    n = len(rings[0])
    cut = ys.index(BULKHEAD_Y)
    keep = {'all': range(len(ys) - 1), 'forward': range(cut), 'aft': range(cut, len(ys) - 1)}[part]
    for i in keep:
        a, b = rings[i], rings[i + 1]
        ym = (ys[i] + ys[i + 1]) / 2
        for j in range(n):
            if not skin_open(j, ym, ats[i]):
                bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    if part != 'aft':  # the flight deck's roof, with its windows (roof_panes())
        points, roof, _ = roof_panes()
        vs = [bm.verts.new(p) for p in points]
        for tri in roof:
            bm.faces.new([vs[k] for k in tri])
    # Open at the nose: the fuselage ends at the firewall, which closes it (#32's nose bay).
    if part != 'forward':
        bm.faces.new(list(reversed(rings[-1])))
    marks = set()
    if part != 'aft':  # the windscreen's centre post: a strip of each pane beside their crease
        # The crease's ends are the rings' own points at the post's foot and head.
        crease = [rings[i][ats[i]['top starboard'] + k] for i, k in ((ys.index(WINDSCREEN_SILL[0]), 0),
                                                                     (ys.index(WINDSCREEN_HEAD[0]), 1))]
        lines = [windscreen_line(kind) for kind in ('foot', 'head')]
        for side in (1, -1):
            edge = [line(0) + (line(1) - line(0)).normalized() * CENTRE_ANGLE[0] for line in lines]
            edge = [bm.verts.new((side * p.x, p.y, p.z)) for p in edge]
            bm.faces.new((crease[0], edge[0], edge[1], crease[1]))
            marks |= {frozenset((_key(a.co), _key(b.co))) for a, b in zip(crease, edge)}
    if part != 'all':
        # The cut's edges, where the whole skin has faces both sides: where it has a face on one
        # side only, as at the front of the cabin roof's opening, the edge is a border and drawn.
        ring = grid[cut]
        both = [j for j in range(n) if not skin_open(j, (ys[cut - 1] + ys[cut]) / 2, ats[cut - 1])
                and not skin_open(j, (ys[cut] + ys[cut + 1]) / 2, ats[cut])]
        marks |= {frozenset((_key(ring[j]), _key(ring[(j + 1) % n]))) for j in both}
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    # Where the flight deck's top narrows to its middle, points of a ring fall together: one
    # vertex each, and no faces of no area.
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.edges.index_update()
    marked = [e.index for e in bm.edges if frozenset(_key(v.co) for v in e.verts) in marks]
    me = bpy.data.meshes.new('fuselage' if part == 'all' else f'fuselage {part}')
    bm.to_mesh(me)
    bm.free()
    mark_freestyle(me, marked)
    for p in me.polygons:
        p.use_smooth = True
    if part != 'all':
        # The whole skin's normals at the split, so its smooth silhouettes run on across it as
        # they do on the whole skin, and its shading too.
        whole = fuselage_mesh('all')
        normals = {_key(v.co): v.normal.copy() for v in whole.vertices}
        bpy.data.meshes.remove(whole)
        me.normals_split_custom_set_from_vertices([normals.get(_key(v.co), v.normal) for v in me.vertices])
    return me


def fuselage_side(y, z, side=-1):
    """The point on the fuselage's flat side at y and height z: port by default."""
    hb, ht, zb, zt, _ = (f(y) for f in _fus)
    return Vector((side * lerp(hb, ht, (z - zb) / (zt - zb)), y, z))


# Airfoils: shares of the chord from the leading edge, and the depth above the underside as a
# share of the thickness.
CHORD_SAMPLES = [0.5 * (1 - math.cos(math.pi * i / 16)) for i in range(17)]


def _naca(x):
    """A NACA four-digit thickness form, scaled so its greatest depth is 1."""
    return (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4) / 0.1002


def wing_lower(x):
    """The thick wing's underside: flat from 15% of the chord, curving up to the nose."""
    return 0.22 * max(0.0, 1 - x / 0.15) ** 2


def wing_upper(x):
    return wing_lower(x) + _naca(x)



def wing_at(x):
    """The wing's (leading-edge y, chord, underside z, thickness) at span position x."""
    ax = abs(x)
    half = SPAN / 2
    if ax <= CENTRE:
        chord, thick, low = WING_CHORD, WING_THICK, WING_LOW
    else:
        t = (ax - CENTRE) / (half - CENTRE)
        chord, thick = lerp(WING_CHORD, TIP_CHORD, t), lerp(WING_THICK, TIP_THICK, t)
        low = WING_LOW + (ax - CENTRE) * math.tan(DIHEDRAL)
    straight_y = WING_LE - STRAIGHT * WING_CHORD
    if ax > half - TIP_ROUND:  # the tip rounds off in plan and thins
        u = min(1.0, (ax - (half - TIP_ROUND)) / TIP_ROUND)
        k = math.sqrt(max(0.0, 1 - u * u))
        k = max(k, 0.12)
        low += thick * 0.5 * (1 - k)  # keep the tip's mid-depth on the panel's line
        chord, thick = chord * k, thick * k
    return straight_y + STRAIGHT * chord, chord, low, thick


def wing_point(x, share, surface):
    """A point on the wing at span x, chord share `share`, on the 'upper' or 'lower' surface, or
    at a given share of the depth (a number)."""
    y_le, chord, low, thick = wing_at(x)
    if surface == 'upper':
        d = wing_upper(share)
    elif surface == 'lower':
        d = wing_lower(share)
    else:
        d = lerp(wing_lower(share), wing_upper(share), surface)
    return Vector((x, y_le - share * chord, low + d * thick))


# The ailerons (#106): one in each outer panel's trailing edge, a surface of its own with a gap
# round it, as the elevators and the rudder are. No source in the repository gives their size
# (design/reference-drawings.md), so the model's own structure sets it: hinged just behind the
# rear spar (SPARS), and from just outboard of the first rib beyond the centre section's joint to
# short of the rib where the tip's rounding begins (Claude's call, for Robert to judge in the
# stills).
AILERON = (5.52, 10.84)  # |x| of the ends of the notch the wing has for each: both troughs of the skin's corrugation
AILERON_CUT = CHORD_SAMPLES[12]  # the cove's wall, as a chord share (0.854): the loft's first line behind the rear spar
AILERON_GAP = 0.03  # between an aileron and the wing, along the cove and at its ends: as the tail's
AILERON_NOSE = CHORD_SAMPLES[4]  # an aileron's nose rounds off over this share of its own chord (0.146)
NOTCH_WALL = 0.008  # the notch's end walls lie between two of the wing's sections this far apart, as the tail's steps


def aileron_notch(x):
    """How far the wing's section at span x is cut back for an aileron: 0 where it is whole, 1
    where it ends at the cove's wall, and between them across the notch's end walls."""
    ax = abs(x)
    k = min(ax - AILERON[0], AILERON[1] - ax) / NOTCH_WALL
    return 0.0 if k < 1e-6 else 1.0 if k > 1 - 1e-6 else k


def wing_fixed_point(x, share, surface):
    """A point on the wing as it is built round the ailerons: wing_point(), but where the section
    is cut back for an aileron (aileron_notch()) it ends at the cove's wall, at AILERON_CUT of the
    chord, and the shares behind that run down the wall from each surface to its middle, where the
    trailing edge's line is. So the loft and the corrugated skin close the cove as they close a
    trailing edge, and ahead of it the wing is as wing_point() has it."""
    k = aileron_notch(x)
    if k == 0.0 or share <= AILERON_CUT:
        return wing_point(x, share, surface)
    if not isinstance(surface, str):
        return wing_fixed_point(x, share, 'lower').lerp(wing_fixed_point(x, share, 'upper'), surface)
    down = 0.5 * (share - AILERON_CUT) / (1 - AILERON_CUT)  # of the wall's height, from its edge
    wall = wing_point(x, AILERON_CUT, 1 - down if surface == 'upper' else down)
    return wing_point(x, share, surface).lerp(wall, k)


def aileron_span():
    """The |x| of an aileron's own ends: AILERON_GAP inside the notch's end walls."""
    return AILERON[0] + NOTCH_WALL + AILERON_GAP, AILERON[1] - NOTCH_WALL - AILERON_GAP


def aileron_chord(x):
    """An aileron's chord at span x, from its nose to the wing's trailing edge."""
    return wing_at(x)[1] * (1 - AILERON_CUT) - AILERON_GAP


def aileron_point(x, share, surface):
    """A point on an aileron at span x, at chord share and surface as wing_point(), its shares
    running from its nose, AILERON_GAP behind the cove's wall, back to the wing's trailing edge,
    which is its own. It is the wing's own section there, so the wing's profile runs on across
    the gap; its nose rounds off to its mid-depth over AILERON_NOSE of its chord, as a control
    surface's does to turn in its cove. Neutral: the wheels stand with their marked spoke up."""
    y_le, chord, low, thick = wing_at(x)
    s = 1 - (1 - share) * aileron_chord(x) / chord  # the wing's chord share
    lo, up = wing_lower(s), wing_upper(s)
    if share < AILERON_NOSE:
        mid = (lo + up) / 2
        k = math.sqrt(max(0.0, 1 - (1 - share / AILERON_NOSE) ** 2))
        lo, up = lerp(mid, lo, k), lerp(mid, up, k)
    if surface == 'upper':
        d = up
    elif surface == 'lower':
        d = lo
    else:
        d = lerp(lo, up, surface)
    return Vector((x, y_le - s * chord, low + d * thick))


def loft(name, sections, coll, mat, parent=None, smooth=True, close_ends=True):
    """A closed surface through rings of points, each ring the same length: one piece."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in ring] for ring in sections]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if close_ends:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # The faces are built in one order round every ring, so they all face the same way; turn them
    # all outward if they face in. (Recalculating normals can flip a region of a thin surface.)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    return mesh_object(name, me, coll, mat, parent)


def airfoil_ring(point):
    """A section round an airfoil: point(share, surface) for each chord sample, upper surface from
    the trailing edge forward, then the lower surface back."""
    up = [point(s, 'upper') for s in reversed(CHORD_SAMPLES)]
    low = [point(s, 'lower') for s in CHORD_SAMPLES[1:-1]]
    return up + low


def wing_stations():
    """Span positions of the wing's sections: denser where the tips round off, and one each side
    of each end wall of the ailerons' notches, so the notches are sharp."""
    half = SPAN / 2
    xs = [0.0, CENTRE]
    xs += [CENTRE + (half - TIP_ROUND - CENTRE) * i / 4 for i in range(1, 5)]
    xs += [half - TIP_ROUND * (1 - math.sin(math.pi / 2 * i / 8)) for i in range(1, 9)]
    xs += [AILERON[0], AILERON[0] + NOTCH_WALL, AILERON[1] - NOTCH_WALL, AILERON[1]]
    xs = sorted(set(round(x, 4) for x in xs))
    return [-x for x in reversed(xs) if x > 0] + xs


def wing_mesh(coll, mat, parent):
    """The wing, with a notch in each outer panel's trailing edge for its aileron. The notches'
    lower edges, along the cove's wall and across its ends, are marked for Freestyle (#106's
    review): each lies under an upper edge, so seen from above it is a hidden edge a fraction of a
    pixel off a visible one, whose dashes made the hinge line at A look doubled and ragged. The
    tail's fixed surfaces end in a sharp edge, with no lower edge to draw; so, now, does the cove."""
    stations = wing_stations()
    o = loft('wing', [airfoil_ring(lambda s, f, x=x: wing_fixed_point(x, s, f)) for x in stations], coll, mat, parent)
    pairs = []
    for a, b in zip(stations, stations[1:]):  # along the wall
        if aileron_notch(a) == 1.0 and aileron_notch(b) == 1.0:
            pairs.append((wing_point(a, AILERON_CUT, 'lower'), wing_point(b, AILERON_CUT, 'lower')))
    for x in stations:  # across each end, at the notch's last whole section, to the trailing edge
        if abs(x) in AILERON:
            line = [wing_point(x, s, 'lower') for s in CHORD_SAMPLES if AILERON_CUT <= s < 1]
            line.append(wing_point(x, 1.0, 'upper'))
            pairs += list(zip(line, line[1:]))
    from mathutils.kdtree import KDTree
    tree = KDTree(len(o.data.vertices))
    for v in o.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    edges = {frozenset(e.vertices): e.index for e in o.data.edges}
    found = [edges.get(frozenset(tree.find(p)[1] for p in pair)) for pair in pairs]
    assert None not in found, 'every edge of the notches to mark is an edge of the wing'
    mark_freestyle(o.data, found)
    return o


def aileron_stations():
    """Span positions of the starboard aileron's sections: its ends, and the wing's own between."""
    lo, hi = aileron_span()
    return [lo] + [x for x in wing_stations() if lo + 0.1 < x < hi - 0.1] + [hi]


def aileron_meshes(coll, mat, parent):
    """The ailerons, one in each wing's notch."""
    out = []
    for name, sign in (('aileron_left', -1), ('aileron_right', 1)):
        xs = sorted(sign * x for x in aileron_stations())
        out.append(loft(name, [airfoil_ring(lambda s, f, x=x: aileron_point(x, s, f)) for x in xs], coll, mat, parent))
    return out




def rounded(corners, arc=6):
    """An outline's points, each corner rounded to its radius: corners are ((u, v), radius)."""
    pts = [Vector(c) for c, _ in corners]
    out = []
    n = len(pts)
    for i, (_, r) in enumerate(corners):
        p, prev, nxt = pts[i], pts[i - 1], pts[(i + 1) % n]
        if not r:
            out.append(p)
            continue
        u1, u2 = (prev - p).normalized(), (nxt - p).normalized()
        half = math.acos(max(-1.0, min(1.0, u1.dot(u2)))) / 2
        d = r / math.tan(half)
        centre = p + (u1 + u2).normalized() * r / math.sin(half)
        a0, a1 = p + u1 * d - centre, p + u2 * d - centre
        t0, t1 = math.atan2(a0.y, a0.x), math.atan2(a1.y, a1.x)
        sweep = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
        out += [centre + Vector((math.cos(t0 + sweep * k / arc), math.sin(t0 + sweep * k / arc))) * r for k in range(arc + 1)]
    return out


_tail_outlines = {k: rounded(v) for k, v in TAIL_OUTLINES.items()}


def tail_span(kind, control=False):
    """The range of `along` a tail surface covers."""
    us = [p.x for p in _tail_outlines[(kind, control)]]
    return min(us), max(us)


def crossings(pts, u):
    """The v of every point where a closed outline of (u, v) points crosses u."""
    vs = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        if (p.x - u) * (q.x - u) <= 0 and p.x != q.x:
            vs.append(lerp(p.y, q.y, (u - p.x) / (q.x - p.x)))
    return vs


def tail_chord(kind, control, along):
    """Where a tail surface's outline crosses `along`: its front and back y."""
    lo, hi = tail_span(kind, control)
    ys = crossings(_tail_outlines[(kind, control)], min(max(along, lo + 0.004), hi - 0.004))
    return max(ys), min(ys)


def inset_outline(pts, d):
    """A closed outline of (u, v) points moved in by d, each point along its corner's bisector."""
    area = sum(p.x * q.y - q.x * p.y for p, q in zip(pts, pts[1:] + pts[:1]))
    turn = 1 if area > 0 else -1  # which side is inside
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        normals = []
        for e in (p1 - p0, p2 - p1):
            if e.length > 1e-9:
                normals.append(Vector((-e.y, e.x)).normalized() * turn)
        m = (normals[0] + normals[-1]).normalized()
        out.append(p1 + m * d / max(0.35, m.dot(normals[-1])))
    return out


_widest_chords = {}


def _widest(kind):
    """The widest chord of the elevator or rudder."""
    if kind not in _widest_chords:
        lo, hi = tail_span(kind, True)
        _widest_chords[kind] = max(f - b for f, b in (tail_chord(kind, True, lerp(lo, hi, i / 40)) for i in range(41)))
    return _widest_chords[kind]


def tail_point(kind, along, share, surface, control=False):
    """A point on the tailplane or the fin, `along` metres out from the root, at chord share and
    surface as wing_point. With control, on the elevator or rudder behind it instead, whose shares
    run from its hinge back; a control surface is thickest at its hinge and thins to its edge."""
    front, back = tail_chord(kind, control, along)
    c = front - back
    if control:
        widest = _widest(kind)
        half_depth = 0.5 * CONTROL_DEPTH[kind] * (1 - 0.9 * share) * min(1.0, math.sqrt(c / widest))
    else:
        half_depth = 0.5 * TAIL_THICK * c * _naca(share)
    if surface == 'upper':
        off = half_depth
    elif surface == 'lower':
        off = -half_depth
    else:
        off = (2 * surface - 1) * half_depth
    y = front - share * c
    if kind == 'tailplane':
        return Vector((along, y, TAIL_ROOT + off))
    return Vector((off, y, TAIL_ROOT + along))


def tail_stations(kind, control):
    """Positions of a tail surface's sections: evenly across it, and just either side of its
    outline's corners, so a step such as the rudder's horn is sharp."""
    lo, hi = tail_span(kind, control)
    us = [lerp(lo, hi, i / 24) for i in range(25)]
    us += [p.x + e for p in _tail_outlines[(kind, control)] for e in (-0.004, 0.004)]
    return sorted(set(round(min(max(u, lo + 0.004), hi - 0.004), 4) for u in us))


def tail_meshes(coll, mat, parent):
    """The tailplane and fin, and the elevators (one each side of the rudder) and the rudder."""
    out = []
    for kind, control in (('tailplane', False), ('tailplane', True), ('fin', False), ('fin', True)):
        xs = tail_stations(kind, control)
        if kind == 'tailplane' and control:  # either side of the rudder
            sides = (('elevator_left', -1), ('elevator_right', 1))
        elif kind == 'tailplane':
            xs = [-x for x in reversed(xs)] + xs
            sides = (('tailplane', 1),)
        else:
            sides = (('rudder' if control else 'fin', 1),)
        for name, sign in sides:
            if kind == 'tailplane':  # x across the span, mirrored to port
                rings = [airfoil_ring(lambda s, f, x=x: _mirror(tail_point(kind, abs(x), s, f, control), sign * x)) for x in xs]
            else:  # the fin's height, which runs below its root for the rudder: never mirrored
                rings = [airfoil_ring(lambda s, f, x=x: tail_point(kind, x, s, f, control)) for x in xs]
            if sign < 0:
                rings.reverse()
            out.append(loft(name, rings, coll, mat, parent))
    return out


def _mirror(p, x):
    return Vector((-p.x, p.y, p.z)) if x < 0 else p


# --- Structure ---------------------------------------------------------------------------------------
# Built from lists of member lines: members() sweeps a cross-section along each one, so a part is
# one mesh with real depth (Robert, 2026-12-07). Sizes are fitted by eye to the factory photos.

# Heavy box sections, spaced widely, as in published cutaways of the 5-AT (Robert, 2026-12-07).
FIRST_FRAME = 3.70  # the foremost fuselage frame, behind the nose engine's mount: the firewall
assert FIRST_FRAME == FUSELAGE[0][0], 'the fuselage starts at the firewall'
FRAME_STEP = 0.95  # fuselage frames, metres apart: one to each window bay
FRAME_BOX = (0.045, 0.080)  # a frame's box section: width along the fuselage, depth inwards
DECK_FRAME = (0.045, 0.030)  # forward of the flight deck's bulkhead, against the skin, as the photograph's walls (#30)
LIGHT_FRAMES = 2  # light formed frames in each bay between the heavy ones, as in the cabin photo
LIGHT_FRAME = (0.028, 0.040, 0.0025)  # their channel: flange width, depth inwards, thickness
LONGERON = 0.050  # the longerons' box section, square
LOWER_LONGERON = 0.065  # the heavier longerons along the floor's corners
BRACE = 0.035  # the side walls' diagonals
SKIN_GAP = 0.012  # between the skin and the structure inside it
SPARS = (0.12, 0.35, 0.60, 0.82)  # the wing's lattice spars, as chord shares
SPAR_CHORD, SPAR_WEB = 0.060, 0.035  # the spars' chords and their posts and diagonals, square
JOINT = SPAR_CHORD + 0.010  # the outer panels' joint fittings round the chords, square: inside the skin (#31)
SPAR_BAY = 0.90  # the spars' bays along the span
RIB_CAP, RIB_WEB = (0.040, 0.030), 0.025  # a rib's caps (across, deep) and web
EDGE = 0.035  # the leading- and trailing-edge members
AILERON_FRAME = (0.06, 0.08)  # an aileron's frame inside its outline: from its nose and its ends, and from its trailing edge
AILERON_LUG = 0.005  # the hinge lugs' thickness
TAIL_BOX = 0.018


def channel(w, d, t):
    """A formed channel section, open inwards: the web against the skin, the flanges standing in."""
    return [(-w / 2, 0), (w / 2, 0), (w / 2, d), (w / 2 - t, d), (w / 2 - t, t),
            (-w / 2 + t, t), (-w / 2 + t, d), (-w / 2, d)]


def square(s):
    return rect(s, s)


def rect(w, h):
    """A box section, centred on the line: w across, h along the line's 'towards' direction."""
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def box_section(w, d):
    """A box section against the skin: w across, d deep inwards from the line."""
    return [(-w / 2, 0), (w / 2, 0), (w / 2, d), (-w / 2, d)]


EDGE_BEVEL = 0.004  # metres: the structure's edges are rounded this much, so they catch the light (#65)


def bevelled(o, thinnest):
    """Rounds o's edges a little, as rolled and formed sections are, so a member catches the
    light along its edges and reads as solid at the cameras' distances (#65): at most EDGE_BEVEL,
    and no more than a third of its thinnest wall. Its faces stay flat (harden normals)."""
    o.data.shade_smooth()
    mod = o.modifiers.new('edges', 'BEVEL')
    mod.width = min(EDGE_BEVEL, thinnest / 3)
    mod.segments = 3
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(30)
    mod.use_clamp_overlap = True
    mod.harden_normals = True
    return o


def member_random(*points):
    """A number from 0 to 1 fixed by a member's place, the same on every run: each member's own
    tone and finish (#65)."""
    return random.Random(repr([tuple(round(c, 3) for c in p) for p in points])).random()


def finish_layers(bm):
    """The layers the structure's material reads (#65): 'member', a number from 0 to 1 for each
    member, and 'grain', a UV map in metres running along it, as the metal was rolled."""
    return bm.faces.layers.float.new('member'), bm.loops.layers.uv.new('grain')


def _key(p):
    return tuple(round(c, 4) for c in p)


def chains(lines, sharpest=math.radians(120)):
    """The lines joined into runs: wherever exactly two lines meet end to end, turning by less
    than `sharpest`, they are one run. Returns (points, towards, closed) for each run, towards
    being one point for each line of it. A line given twice is taken once."""
    segs, seen = [], set()
    for line in lines:
        a, b = Vector(line[0]), Vector(line[1])
        k = frozenset((_key(a), _key(b)))
        if (b - a).length < 1e-4 or k in seen:
            continue
        seen.add(k)
        segs.append((a, b, Vector(line[2]) if len(line) > 2 else None))
    at = {}
    for i, (a, b, _) in enumerate(segs):
        at.setdefault(_key(a), []).append(i)
        at.setdefault(_key(b), []).append(i)

    def joins(k):
        """Whether the run goes on through the point k."""
        ids = at[k]
        if len(ids) != 2:
            return False
        dirs = []
        for i in ids:
            a, b, _ = segs[i]
            dirs.append((b - a) if _key(a) == k else (a - b))  # each pointing away from k
        return dirs[0].angle(-dirs[1]) < sharpest
    used = [False] * len(segs)

    def walk(i, k):
        """The run from the point k along line i, as far as it goes."""
        pts, hints = [], []
        while True:
            used[i] = True
            a, b, h = segs[i]
            p, q = (a, b) if _key(a) == k else (b, a)
            if not pts:
                pts.append(p)
            pts.append(q)
            hints.append(h)
            k = _key(q)
            if not joins(k):
                return pts, hints, False
            i = next(j for j in at[k] if j != i)
            if used[i]:
                return pts, hints, True
    out = []
    for i, (a, b, _) in enumerate(segs):  # runs with ends first, then the closed ones left over
        for k in (_key(a), _key(b)):
            if not used[i] and not joins(k):
                pts, hints, _ = walk(i, k)
                out.append((pts, hints, False))
    for i, (a, _, _) in enumerate(segs):
        if not used[i]:
            pts, hints, _ = walk(i, _key(a))
            out.append((pts[:-1], hints, True))
    return out


def rounded_run(pts, hints, closed, bend):
    """The run's corners rounded to `bend` metres (less where its lines are short), as a formed
    section bends: each corner becomes a curve of points no more than 7.5 degrees apart. Returns
    the points and a towards point (or None) for each, each line's towards shared by its ends."""
    n = len(pts)
    corners = range(n) if closed else range(1, n - 1)
    out = []

    def hint(i):
        return hints[i % len(hints)]

    def mix(h0, h1, s):
        return None if h0 is None or h1 is None else h0.lerp(h1, s)
    if not closed:
        out.append((pts[0], hint(0)))
    for i in corners:
        p0, p, p1 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d0, d1 = p - p0, p1 - p
        turn = d0.angle(d1) if d0.length > 1e-9 and d1.length > 1e-9 else 0.0
        h0, h1 = hint(i - 1), hint(i)
        if turn < math.radians(0.5):
            out.append((p, mix(h0, h1, 0.5)))
            continue
        t = min(bend * math.tan(turn / 2), 0.45 * d0.length, 0.45 * d1.length)
        a, b = p - d0.normalized() * t, p + d1.normalized() * t
        steps = max(2, math.ceil(turn / math.radians(7.5)))
        for j in range(steps + 1):
            s = j / steps
            out.append(((1 - s) ** 2 * a + 2 * s * (1 - s) * p + s * s * b, mix(h0, h1, s)))
    if not closed:
        out.append((pts[-1], hint(len(hints) - 1)))
    return [p for p, _ in out], [h for _, h in out]


def sweep(bm, layers, pts, hints, closed, profile, extend):
    """The profile swept along a run of points as one shell, mitred at every joint so its faces
    stay flat and its walls keep their thickness through a bend; an open run is capped at both
    ends and lengthened there by extend. hints are towards points as members() takes them."""
    rnd, grain = layers
    n = len(profile)
    around = [0.0]
    for j in range(n):
        q, r = profile[j], profile[(j + 1) % n]
        around.append(around[-1] + math.hypot(r[0] - q[0], r[1] - q[1]))
    pts = list(pts)
    m = len(pts)
    seg = m if closed else m - 1
    frames = []  # each line's direction, up and side
    for i in range(seg):
        a, b = pts[i], pts[(i + 1) % m]
        d = (b - a).normalized()
        h0, h1 = hints[i], hints[(i + 1) % m]
        hint = ((h0 + h1) / 2 - (a + b) / 2) if h0 is not None and h1 is not None else Vector((0, 0, 1))
        up = hint - d * hint.dot(d)
        if up.length < 1e-6:
            up = Vector((1, 0, 0)) - d * d.x
        up.normalize()
        frames.append((d, up, d.cross(up)))
    if not closed:
        pts[0] = pts[0] - frames[0][0] * extend
        pts[-1] = pts[-1] + frames[-1][0] * extend
    rings = []
    for i in range(m):
        if closed or 0 < i < m - 1:
            (_, u0, s0), (_, u1, s1) = frames[i - 1], frames[i % seg]
            up = (u0 + u1) / max(1 + u0.dot(u1), 0.2)  # the mitre: on both lines' offset faces
            side = (s0 + s1) / max(1 + s0.dot(s1), 0.2)
        else:
            _, up, side = frames[0] if i == 0 else frames[-1]
        rings.append([bm.verts.new(pts[i] + side * u + up * v) for u, v in profile])
    r = member_random(*pts[:3])
    along = [0.0]
    for i in range(1, m + (1 if closed else 0)):
        along.append(along[-1] + (pts[i % m] - pts[i - 1]).length)
    faces = []
    for i in range(seg):
        e0, e1 = rings[i], rings[(i + 1) % m]
        for j in range(n):
            k = (j + 1) % n
            f = bm.faces.new((e0[j], e0[k], e1[k], e1[j]))
            for loop, uv in zip(f.loops, ((along[i], around[j]), (along[i], around[j + 1]),
                                          (along[i + 1], around[j + 1]), (along[i + 1], around[j]))):
                loop[grain].uv = uv
            faces.append(f)
    if not closed:
        for cap in (rings[0], list(reversed(rings[-1]))):
            f = bm.faces.new(cap)
            for loop in f.loops:
                loop[grain].uv = profile[cap.index(loop.vert)]
            faces.append(f)
    for f in faces:
        f[rnd] = r
    return frames


def members(name, lines, profile, coll, mat, parent=None, extend=0.0, bend=None, rivets=None):
    """One mesh of members: profile swept along each line. A line is (a, b) or (a, b, towards):
    the profile's v axis points towards `towards` (a point), else up. Each member is its own closed
    shell, its ends capped; extend lengthens each at both ends. A member given twice is built
    once: two in the same place render dark. Each member gets its own 'member' number, and 'grain'
    runs along it, round the profile in the other direction (#65).

    With bend, lines that meet end to end are one run (chains()), swept as one shell whose
    corners are rounded to bend metres, as a formed section is bent, rather than straight members
    overlapping at the joints (#68); extend then lengthens only a run's open ends.

    With rivets (a Rows), each member or run gets its rows of rivets (#66)."""
    if bend is not None:
        bm = bmesh.new()
        layers = finish_layers(bm)
        for pts, hints, closed in chains(lines):
            pts, hints = rounded_run(pts, hints, closed, bend)
            frames = sweep(bm, layers, pts, hints, closed, profile, extend)
            if rivets:
                rivets.along(pts, frames, closed)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        thinnest = min(math.dist(p, q) for p, q in zip(profile, profile[1:] + profile[:1]))
        return bevelled(mesh_object(name, me, coll, mat, parent), thinnest)
    bm = bmesh.new()
    rnd, grain = finish_layers(bm)
    n = len(profile)
    around = [0.0]  # distance round the profile to each of its points
    for j in range(n):
        q, r = profile[j], profile[(j + 1) % n]
        around.append(around[-1] + math.hypot(r[0] - q[0], r[1] - q[1]))
    seen = set()
    for line in lines:
        a, b = Vector(line[0]), Vector(line[1])
        key = frozenset((tuple(round(c, 4) for c in a), tuple(round(c, 4) for c in b)))
        if key in seen:
            continue
        seen.add(key)
        d = b - a
        if d.length < 1e-4:
            continue
        d.normalize()
        a0, b0 = a, b
        a, b = a - d * extend, b + d * extend
        if len(line) > 2:
            hint = Vector(line[2]) - (a + b) / 2
        else:
            hint = Vector((0, 0, 1))
        up = hint - d * hint.dot(d)
        if up.length < 1e-6:
            up = Vector((1, 0, 0)) - d * d.x
        up.normalize()
        side = d.cross(up)
        if rivets:
            rivets.along([a0, b0], [(d, up, side)], False)
        ends = [[bm.verts.new(p + side * u + up * v) for u, v in profile] for p in (a, b)]
        length = (b - a).length
        r = member_random(a, b)
        faces = []
        for j in range(n):
            k = (j + 1) % n
            f = bm.faces.new((ends[0][j], ends[0][k], ends[1][k], ends[1][j]))
            for loop, uv in zip(f.loops, ((0, around[j]), (0, around[j + 1]), (length, around[j + 1]), (length, around[j]))):
                loop[grain].uv = uv
            faces.append(f)
        for cap in (ends[0], list(reversed(ends[1]))):
            f = bm.faces.new(cap)
            for loop in f.loops:
                u, v = profile[cap.index(loop.vert)]
                loop[grain].uv = (u, v)
            faces.append(f)
        for f in faces:
            f[rnd] = r
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    thinnest = min(math.dist(p, q) for p, q in zip(profile, profile[1:] + profile[:1]))
    return bevelled(mesh_object(name, me, coll, mat, parent), thinnest)


def plates(name, polys, thick, coll, mat, parent=None):
    """Flat plates: each polygon (a list of points in one plane) given thickness along its normal."""
    bm = bmesh.new()
    rnd, grain = finish_layers(bm)
    for poly in polys:
        pts = [Vector(p) for p in poly]
        n = Vector()  # Newell's normal: sound however the first points lie
        for p, q in zip(pts, pts[1:] + pts[:1]):
            n += Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
        n.normalize()
        # The sheet's grain runs along its longest edge.
        e = max((q - p for p, q in zip(pts, pts[1:] + pts[:1])), key=lambda v: v.length).normalized()
        w = n.cross(e)
        lo = [bm.verts.new(p - n * thick / 2) for p in pts]
        hi = [bm.verts.new(p + n * thick / 2) for p in pts]
        faces = [bm.faces.new(lo), bm.faces.new(list(reversed(hi)))]
        for j in range(len(pts)):
            k = (j + 1) % len(pts)
            faces.append(bm.faces.new((lo[j], lo[k], hi[k], hi[j])))
        r = member_random(*pts)
        for f in faces:
            f[rnd] = r
            for loop in f.loops:
                loop[grain].uv = (loop.vert.co.dot(e), loop.vert.co.dot(w) + loop.vert.co.dot(n))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return bevelled(mesh_object(name, me, coll, mat, parent), thick)


# --- Rivets, fittings and brackets (issue #66) -------------------------------------------------------
# The structure is riveted duralumin (plan, "The structure's fittings (#66)"): rows of rivets along
# its built-up members, plates riveted over its joints, and fittings and brackets bolted on. Sizes
# are those of the period's aircraft practice, fitted by eye: round-headed rivets of 3/16 and 5/32
# in (Robert found smaller ones too small, 2026-12-07), bolts of 1/4 in on brackets and 1/2 in at the wing's joints.

RIVET = 0.0088  # a heavy member's rivet head across: a 3/16 in rivet's round head
SMALL_RIVET = 0.0072  # on plates, clips and brackets: a 5/32 in rivet's
RIVET_PITCH = 0.045  # along a built-up member
BOLT = 0.012  # a bracket's bolt head across its corners, with its washer under it
BIG_BOLT = 0.021  # the wing's joint bolts
GUSSET = 0.003  # the plates' thickness


class Fasteners:
    """Rivets, bolt heads and nuts, gathered as places (where, facing, size) while the structure
    is built and made at the end as instances (fastener_objects()). A rivet placed within half a
    head of one already there is the same rivet."""

    def __init__(self):
        self.kinds = {'rivets': [], 'bolts': [], 'nuts': []}
        self._cells = {}

    def rivet(self, p, facing, size=SMALL_RIVET):
        p = Vector(p)
        cell = tuple(math.floor(c / 0.006) for c in p)
        near = [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (-1, 0, 1)
                for q in self._cells.get((cell[0] + dx, cell[1] + dy, cell[2] + dz), ())]
        if any((q - p).length < size * 0.5 for q in near):
            return
        self._cells.setdefault(cell, []).append(p)
        self.kinds['rivets'].append((p, Vector(facing).normalized(), size))

    def bolt(self, head, axis, grip, size=BOLT):
        """A bolt through grip metres of metal along axis: its head at head, facing back along
        the axis, and its nut and the end of its thread on the far side."""
        head, axis = Vector(head), Vector(axis).normalized()
        self.kinds['bolts'].append((head, -axis, size))
        self.kinds['nuts'].append((head + axis * grip, axis, size))


class Rows:
    """Rows of rivets along members, for members(): at each place on the profile, (u, v, nu, nv),
    a rivet facing (nu, nv), every pitch along the member and no nearer its ends than margin; or
    with ends, only that many at each end, as where a member is riveted into a joint."""

    def __init__(self, fast, places, pitch=RIVET_PITCH, size=RIVET, margin=0.03, ends=None):
        self.fast, self.places, self.pitch, self.size, self.margin, self.ends = fast, places, pitch, size, margin, ends

    def along(self, pts, frames, closed):
        """The rivets along a run of points, each line of it with its frame (direction, up, side)
        as sweep() makes them."""
        m = len(pts)
        seg = m if closed else m - 1
        lengths = [(pts[(i + 1) % m] - pts[i]).length for i in range(seg)]
        total = sum(lengths)
        if closed:
            n = max(1, round(total / self.pitch))
            at = [total * k / n for k in range(n)]
        else:
            usable = total - 2 * self.margin
            if usable < 0:
                return
            if self.ends and 2 * (self.ends - 1) * self.pitch < usable:
                at = [self.margin + k * self.pitch for k in range(self.ends)]
                at += [total - s for s in at]
            else:
                n = max(1, round(usable / self.pitch))
                at = [self.margin + usable * k / n for k in range(n + 1)]
        i, start = 0, 0.0
        for s in sorted(at):
            while i < seg - 1 and start + lengths[i] < s:
                start += lengths[i]
                i += 1
            d, up, side = frames[i]
            p = pts[i] + d * (s - start)
            for u, v, nu, nv in self.places:
                self.fast.rivet(p + side * u + up * v, side * nu + up * nv, self.size)


def hull(points):
    """The convex hull of 2D points, anticlockwise (Andrew's monotone chain)."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def gusset(node, arms, normal, offset, width, fast, size=SMALL_RIVET):
    """A plate over a joint, flat on the members' faces: a strip `width` wide along each arm,
    (direction, reach) in the plate's plane, out to its reach from the node, and the hull round
    them, set off from the node by offset along normal. Two rows of two rivets along each arm,
    into the member under it. Returns the plate's outline, for plates()."""
    n = Vector(normal).normalized()
    c = Vector(node) + n * offset
    dirs = []
    for a, reach in arms:
        a = Vector(a) - n * Vector(a).dot(n)
        if a.length < 1e-6:
            continue
        a.normalize()
        if any(a.dot(b) > 0.995 for b, _ in dirs):
            continue
        dirs.append((a, reach))
    e1 = dirs[0][0]
    e2 = n.cross(e1)
    corners, face = [], c + n * GUSSET / 2
    for a, reach in dirs:
        perp = n.cross(a)
        for q in (perp * width / 2, -perp * width / 2, a * reach + perp * width / 2, a * reach - perp * width / 2):
            corners.append((q.dot(e1), q.dot(e2)))
        for along in (0.45, 0.80):
            for lat in (-width / 4, width / 4):
                fast.rivet(face + a * (reach * along) + perp * lat, n, size)
    return [c + e1 * x + e2 * y for x, y in hull(corners)]


def _gn(nt, kind, inputs=None, **props):
    """A geometry node: inputs by socket name, each a socket or a value."""
    node = nt.nodes.new(kind)
    for k, v in props.items():
        setattr(node, k, v)
    for name, v in (inputs or {}).items():
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, node.inputs[name])
        else:
            node.inputs[name].default_value = v
    return node


def _placed(nt, geometry, z, scale=(1.0, 1.0, 1.0)):
    return _gn(nt, 'GeometryNodeTransform', {'Geometry': geometry, 'Translation': (0, 0, z), 'Scale': scale}).outputs[0]


def _cylinder(nt, vertices, radius, depth, z):
    """A cylinder standing on z = z, on its axis."""
    cyl = _gn(nt, 'GeometryNodeMeshCylinder', {'Vertices': vertices, 'Radius': radius, 'Depth': depth}).outputs['Mesh']
    return _placed(nt, cyl, z + depth / 2)


def _prototype(nt, kind):
    """A fastener a unit across, standing on the origin and facing up z: a rivet's round head; a
    bolt's hex head on its washer; or a nut on its washer with the end of the thread through it."""
    if kind == 'rivets':
        dome = _gn(nt, 'GeometryNodeMeshUVSphere', {'Segments': 10, 'Rings': 6, 'Radius': 0.5}).outputs['Mesh']
        dome = _placed(nt, dome, 0.0, (1.0, 1.0, 0.62))
        return _gn(nt, 'GeometryNodeSetShadeSmooth', {'Geometry': dome}).outputs[0]
    parts = [_cylinder(nt, 20, 0.72, 0.08, 0.0), _cylinder(nt, 6, 0.5, 0.36 if kind == 'bolts' else 0.44, 0.08)]
    if kind == 'nuts':
        parts.append(_cylinder(nt, 12, 0.24, 0.22, 0.52))
    join = _gn(nt, 'GeometryNodeJoinGeometry')
    for p in reversed(parts):
        nt.links.new(p, join.inputs[0])
    return join.outputs[0]


FASTENER_TURN = math.radians(360)  # each fastener is turned at random about its axis, up to this


def fastener_objects(fast, coll, materials, parent, prefix='structure'):
    """Each kind of fastener as one object, named prefix_kind: a mesh of points with each one's
    turn and size, whose geometry nodes put an instance of the kind's prototype at each, so the
    hundreds of thousands of them cost little to build and render."""
    out = []
    for kind, places in fast.kinds.items():
        if not places:
            continue
        rng = random.Random(kind)
        me = bpy.data.meshes.new(kind)
        me.from_pydata([tuple(p) for p, _, _ in places], [], [])
        turns, sizes = [], []
        for _, facing, size in places:
            q = Vector((0, 0, 1)).rotation_difference(facing) @ Quaternion((0, 0, 1), rng.random() * FASTENER_TURN)
            turns.extend(q.to_euler('XYZ'))
            sizes.append(size)
        me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', turns)
        me.attributes.new('size', 'FLOAT', 'POINT').data.foreach_set('value', sizes)
        mat = materials[kind]
        o = mesh_object(f'{prefix}_{kind}', me, coll, mat, parent)
        nt = bpy.data.node_groups.new(f'{kind} instances', 'GeometryNodeTree')
        nt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
        nt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        source = nt.nodes.new('NodeGroupInput').outputs[0]
        proto = _gn(nt, 'GeometryNodeSetMaterial', {'Geometry': _prototype(nt, kind), 'Material': mat}).outputs[0]
        turn = _gn(nt, 'GeometryNodeInputNamedAttribute', {'Name': 'turn'}, data_type='FLOAT_VECTOR').outputs['Attribute']
        size = _gn(nt, 'GeometryNodeInputNamedAttribute', {'Name': 'size'}, data_type='FLOAT').outputs['Attribute']
        rotation = _gn(nt, 'FunctionNodeEulerToRotation', {'Euler': turn}).outputs[0]
        inst = _gn(nt, 'GeometryNodeInstanceOnPoints', {'Points': source, 'Instance': proto, 'Rotation': rotation, 'Scale': size})
        nt.links.new(inst.outputs[0], nt.nodes.new('NodeGroupOutput').inputs[0])
        o.modifiers.new('fasteners', 'NODES').node_group = nt
        out.append(o)
        print(f'{len(places):7} {kind}')
    return out


def inset_ring(y, gap):
    """The fuselage's section at y, moved in by gap along each corner's bisector, as 3D points."""
    pts, at = fuselage_section(y)
    n = len(pts)
    out = []
    vs = [Vector(p) for p in pts]

    def distinct(i, step):
        """The nearest point to i along the outline, stepping by step, not in the same place:
        points fall together where the flight deck's top narrows."""
        k = (i + step) % n
        while (vs[k] - vs[i]).length < 1e-9 and k != i:
            k = (k + step) % n
        return vs[k]
    for i in range(n):
        p0, p1, p2 = distinct(i, -1), vs[i], distinct(i, 1)
        e0, e1 = (p1 - p0), (p2 - p1)
        # inward normals of the two edges: the outline runs anticlockwise seen from the front
        n0 = Vector((-e0.y, e0.x)).normalized() if e0.length > 1e-9 else None
        n1 = Vector((-e1.y, e1.x)).normalized() if e1.length > 1e-9 else None
        m = ((n0 or n1) + (n1 or n0)).normalized()
        cos = max(0.3, m.dot(n1 or n0))
        q = p1 + m * gap / cos
        out.append(Vector((q.x, y, q.y)))
    return out, at


def door_shape(gap):
    """The cabin door's centre y, radius, the z of the centres of its round bottom and top, and
    a point on the starboard side wall at (y, z), set in from the skin by gap and `deeper`, with
    the wall's inward direction there."""
    yc = sum(DOOR) / 2
    w, h = DOOR_SIZE
    r = w / 2
    zb = _fus[2](yc)
    z0 = zb + CHAMFER + DOOR_SILL + r
    z1 = zb + CHAMFER + DOOR_SILL + h - r

    def on_wall(y, z, deeper=0.0):
        hb, ht, zb_, zt, _ = (f(y) for f in _fus)
        slope = (ht - hb) / (zt - zb_)  # the side leans in as it rises
        inward = Vector((-1, 0, slope)).normalized()
        return fuselage_side(y, z, 1) + inward * (gap + deeper), inward
    return yc, r, z0, z1, on_wall


def door_frame(gap, segments=12):
    """The cabin door's frame on the starboard side wall, set in from the skin by gap, as member
    lines: straight sides and round top and bottom, and two stiffeners across between the
    straight sides. Also returns a test of whether a point is inside the opening."""
    yc, r, z0, z1, wall = door_shape(gap)

    def on_wall(y, z, deeper=0.0):
        return wall(y, z, deeper)[0]
    outline = [(yc + r * math.cos(math.pi * i / segments), z1 + r * math.sin(math.pi * i / segments)) for i in range(segments + 1)]
    outline += [(yc - r * math.cos(math.pi * i / segments), z0 - r * math.sin(math.pi * i / segments)) for i in range(segments + 1)]
    pts = [on_wall(y, z) for y, z in outline]
    n = len(pts)
    lines = [(pts[i], pts[(i + 1) % n], Vector((0, pts[i].y, pts[i].z))) for i in range(n)]
    for share in (0.5 - DOOR_STIFFENERS / 2, 0.5 + DOOR_STIFFENERS / 2):  # behind the frame's face
        z = lerp(z0, z1, share)
        a, b = on_wall(yc - r, z, 0.03), on_wall(yc + r, z, 0.03)
        lines.append((a, b, Vector((0, yc, z))))
    stiffeners = lines[-2:]

    def inside(p):
        if p.x < 0.2 or abs(p.y - yc) >= r:
            return False
        dz = max(0.0, p.z - z1, z0 - p.z)
        return (p.y - yc) ** 2 + dz ** 2 < r * r
    return lines[:-2], stiffeners, inside


def clip_lines(lines, inside, steps=64):
    """The member lines with the parts inside the door's opening cut away: a member that crosses
    it ends at the door's frame."""
    out = []
    for line in lines:
        a, b = Vector(line[0]), Vector(line[1])
        rest = line[2:]
        flags = [inside(a.lerp(b, i / steps)) for i in range(steps + 1)]
        if not any(flags):
            out.append(line)
            continue
        start = None
        for i, f in enumerate(flags + [True]):
            if not f and start is None:
                start = i
            elif f and start is not None:
                t0, t1 = start / steps, min(i, steps) / steps
                if i <= steps:  # run up to the frame's line
                    t1 = (i - 0.5) / steps
                if start > 0:
                    t0 = (start - 0.5) / steps
                if t1 - t0 > 0.02:
                    out.append((a.lerp(b, t0), a.lerp(b, t1), *rest))
                start = None
    return out


def frame_gap(y):
    """The skin gap at a frame, widened where the section narrows fast (the nose), so the frame's
    box stays inside the skin across its width."""
    e = FRAME_BOX[0] / 2
    steep = max(abs(f(y + e) - f(y - e)) / 2 for f in _fus[:4])
    if y > DECK_BLEND - e:
        # The flight deck's sections change in more than their widths and heights (the roof climbs
        # to the wing, #76): as far as any point of the section moves across the frame's width.
        ahead, behind = (fuselage_section(min(y + k * e, FUSELAGE[0][0]))[0] for k in (1, -1))
        steep = max(steep, max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(ahead, behind)) / 2)
    return SKIN_GAP + steep


def frame_ys():
    """The heavy frames' positions, nose to tail."""
    ys, y = [], FIRST_FRAME
    while y > FUSELAGE[-1][0] + 0.15:
        ys.append(y)
        y -= FRAME_STEP
    return ys


FRAME_EXTEND = 0.006  # the frames run this far past their lines' open ends (members()' extend)
WINDOW_CLEAR = 0.001  # a frame that ends at a side window stops this far short of its sill ledge or head rail


def window_end(p, other, towards, deep, level, side):
    """Where a frame's line from `other` ends, in place of p at a side window's sill or head: on
    the line, where the frame's end face (FRAME_EXTEND past the line's end, square to the line and
    `deep` towards `towards`, as members() sweeps it) is WINDOW_CLEAR clear of the height `level`,
    below it with side -1 and above it with side 1."""
    d = (p - other).normalized()
    inwards = towards - (p + other) / 2
    inwards = (inwards - d * inwards.dot(d)).normalized()
    rise = inwards.z * deep  # the end face's inner edge over its outer: the walls lean
    z = level + side * WINDOW_CLEAR - (max(rise, 0.0) if side < 0 else min(rise, 0.0)) - d.z * FRAME_EXTEND
    return other.lerp(p, (z - other.z) / (p.z - other.z))


def fuselage_structure(coll, mat, parent, fast):
    """Heavy box frames about a metre apart with light formed frames between them, longerons,
    the side walls' diagonal bracing, floor beams, and the plates and clips riveted over their
    joints, inside the skin; their rivets go to fast (#66)."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from this module
    ys = frame_ys()
    gap = frame_gap
    rings = [inset_ring(y, gap(y)) for y in ys]  # the frames, against the skin

    def line(ring, j, at, y, c, deep):
        """A frame's line for members(), round its ring at y from point j to the next, `deep`
        towards c. Beside the open side windows (#30) an end at the opening's sill or head is
        taken back along the line (window_end()), so the frame stops under the sill ledge and at
        the head rail's foot: left at the opening's edge and lengthened by FRAME_EXTEND, the
        frames stood up through the ledges, whose top is the sill, and hung below the head rails
        (Robert, 2026-12-11, issue #100)."""
        k = (j + 1) % len(ring)
        ends = [ring[j], ring[k]]
        if SIDE_WINDOW[0] < y < POSTS[0]:
            for e, (i, other) in enumerate(((j, ring[k]), (k, ring[j]))):
                if i in (at['sill starboard'], at['sill port']):
                    ends[e] = window_end(ring[i], other, c, deep, SIDE_WINDOW[1] - LEDGE[0], -1)
                elif i in (at['head starboard'], at['head port']):
                    ends[e] = window_end(ring[i], other, c, deep, SIDE_WINDOW[2], 1)
        return (*ends, c)

    # The light frames: whole rings round the section, between the heavy ones, aft of the
    # windscreen's corner posts, with gaps where the cabin windows are (their frames are #31's).
    # Forward of the bulkhead behind the flight deck there are no cabin windows, so they are whole
    # but for the flight deck's glazing (#30).
    light, light_rings = [], []
    for f0, (y0, y1) in enumerate(zip(ys, ys[1:])):
        for k in range(1, LIGHT_FRAMES + 1):
            y = y0 + (y1 - y0) * k / (LIGHT_FRAMES + 1)
            if y > POSTS[0] - 0.02:
                continue
            ring, at = inset_ring(y, gap(y))
            c = sum(ring, Vector()) / len(ring)
            windows = DOOR[1] < y < BULKHEAD_Y - 0.01  # the cabin has windows; the bulkhead's own frame is whole
            present = set()
            for j in range(len(ring)):
                if windows and (at['sill starboard'] <= j < at['head starboard']
                                or at['head port'] <= j < at['sill port']):
                    continue
                if y > BULKHEAD_Y and skin_open(j, y, at):
                    continue
                light.append(line(ring, j, at, y, c, LIGHT_FRAME[1]))
                present.add(j)
            light_rings.append((y, f0, k / (LIGHT_FRAMES + 1), ring, at, present))
    # The longerons pass through the frames, and the bracing lies inside the longerons.
    rails = [inset_ring(y, gap(y) + 0.004 + LONGERON / 2)[0] for y in ys]
    # Beside the flight deck (#30, ruling R24) the sill longerons are the sill ledges' backing:
    # under them, level back to the side windows' aft end, their top in the middle of the ledges'
    # thickness. Flush with the ledges' top, the section's upper corner, which leans towards the
    # fuselage's middle, stood up to 5 mm proud of it (Robert, 2026-12-11, issue #100).
    ledge_z = SIDE_WINDOW[1] - LEDGE[0] / 2 - LONGERON / 2
    for y, ring, (_, at) in zip(ys, rails, rings):
        if SIDE_WINDOW[0] < y < WINDSCREEN_SILL[0]:
            for side in ('port', 'starboard'):
                ring[at[f'sill {side}']].z = ledge_z
    ledge_end = {}  # each sill longeron's point at the side windows' aft end
    ring, at = inset_ring(SIDE_WINDOW[0], gap(SIDE_WINDOW[0]) + 0.004 + LONGERON / 2)
    for side in ('port', 'starboard'):
        q = ring[at[f'sill {side}']]
        ledge_end[f'sill {side}'] = Vector((q.x, q.y, ledge_z))
    lower = [inset_ring(y, gap(y) + 0.004 + LOWER_LONGERON / 2)[0] for y in ys]
    webs = [inset_ring(y, gap(y) + 0.004 + LONGERON + BRACE / 2)[0] for y in ys]
    centre = lambda ring: sum(ring, Vector()) / len(ring)  # noqa: E731
    frames, longerons, lowers, braces, beams, gussets = [], [], [], [], [], []
    deck_frames = []  # forward of the bulkhead behind the flight deck (#30): shallower, against the skin
    present = set()  # (frame, segment) where a heavy frame is built
    for f0, (y, (ring, at)) in enumerate(zip(ys, rings)):
        c = centre(ring)
        n = len(ring)
        deck = y > BULKHEAD_Y  # the flight deck's frames are shallower (DECK_FRAME)
        top0, top1 = at['arch']
        for j in range(n):
            if deck and (skin_open(j, y, at) or header_skin(j, y, at)):
                continue  # the flight deck's glazing and the header beam behind its skin (#30)
            if deck and POSTS[1] < y < WINDSCREEN_SILL[0] and (
                    at['sill starboard'] <= j < top0 or top1 <= j < at['sill port']):
                continue  # beside the windscreen, the panel's cheeks: the frame stops at the sill ledge (R24)
            (deck_frames if deck else frames).append(line(ring, j, at, y, c, (DECK_FRAME if deck else FRAME_BOX)[1]))
            present.add((f0, j))
        if -4.0 < y < 2.9:  # floor beams across the cabin and flight deck
            lp, rp = ring[at['bottom port']], ring[at['bottom starboard']]
            z = ring[at['floor port']].z + 0.13
            beams.append((Vector((lp.x + 0.06, y, z)), Vector((rp.x - 0.06, y, z)), Vector((0, y, z + 1))))
    # Heavy longerons along the floor's corners; lighter ones at the window sills and heads and
    # along the top of the sides.
    names = ['floor port', 'floor starboard', 'sill port', 'sill starboard', 'head port',
             'head starboard', 'top port', 'top starboard']
    cs = [centre(ring) for ring, _ in rings]
    # Behind the last frame every longeron runs on to the tail post (#68), converging on it.
    end_ring, end_at = inset_ring(TAIL_POST, frame_gap(TAIL_POST) + 0.004 + LONGERON / 2)
    end_c = centre(end_ring)
    # In the flight deck (#30) the head longerons stop at the frame behind the side windows; the
    # top longerons run from the side windows' head forward to the corner posts, and on from their
    # foot along the top of the side, where the nose deck meets it, to the nose, leaving out the
    # corner posts, which are the glazing's.

    def index(name, at, y):
        """A longeron's point on the ring at y: forward of the corner posts a top longeron's is the
        head point, the top of the side."""
        return at[name.replace('top', 'head')] if name.startswith('top') and y > CORNER_Y else at[name]
    corners = {}  # each top longeron's points at the corner posts: its head, and its foot
    for name in ('top port', 'top starboard'):
        for y in POSTS:
            # Its foot is taken a centimetre ahead of the post, where the nose deck beside the
            # pane has some width and the ring moves in under it: at the post itself the deck is
            # a point, the ring moved in level, and the longeron stood up through the deck (#76).
            at_y = y + 0.01 if y > CORNER_Y else y
            ring, at = inset_ring(at_y, gap(y) + 0.004 + LONGERON / 2)
            q = ring[index(name, at, y)]
            corners.setdefault(name, []).append(Vector((q.x, y, q.z)))

    def along_top(name, a, b):
        """A top longeron's lines from a to b ahead of the corner posts, through points between
        them on the top of the side: its height there is eased (cockpit_section()), and a
        straight member from frame to frame cut up through the nose deck's edge (#76)."""
        chain = [a]
        for k in (1, 2, 3):
            y = lerp(a.y, b.y, k / 4)
            ring, at = inset_ring(y, lerp(gap(a.y), gap(b.y), k / 4) + 0.004 + LONGERON / 2)
            chain.append(ring[index(name, at, y)])
        return list(zip(chain, chain[1:] + [b]))
    built = set()  # (name, f0): the longeron is built from frame f0 to the next
    for name in names:
        heavy = name.startswith('floor')
        pts = [r[index(name, at, y)] for r, (_, at), y in zip(lower if heavy else rails, rings, ys)]
        p = end_ring[end_at[name]]
        z = min(max(p.z, _fus[2](TAIL_POST) + 0.075), TAIL_ROOT - 0.06)  # where the end is wide enough
        pts.append(Vector((math.copysign(0.012, p.x), TAIL_POST + 0.035, z)))
        hints = cs + [end_c]
        for i in range(len(pts) - 1):
            mid = (hints[i] + hints[i + 1]) / 2
            if name.startswith('head') and pts[i].y > WINDSCREEN[0]:
                continue
            built.add((name, i))
            if name.startswith('top') and pts[i].y > CORNER_Y > pts[i + 1].y:
                head, sill = corners[name]
                longerons.extend([(p, q, mid) for p, q in along_top(name, pts[i], sill)] + [(head, pts[i + 1], mid)])
                continue
            if name.startswith('top') and pts[i + 1].y > CORNER_Y:
                longerons.extend([(p, q, mid) for p, q in along_top(name, pts[i], pts[i + 1])])
                continue
            if name in ledge_end and pts[i].y > SIDE_WINDOW[0] > pts[i + 1].y:
                longerons.extend([(pts[i], ledge_end[name], mid), (ledge_end[name], pts[i + 1], mid)])
                continue
            (lowers if heavy else longerons).append((pts[i], pts[i + 1], mid))
    # The side walls are trusses: diagonals between the frames, below the window sills and above
    # their heads in the cabin, and the full depth of the side behind it.
    for i in range(len(rings) - 1):
        (_, a0), (_, a1) = rings[i], rings[i + 1]
        r0, r1 = webs[i], webs[i + 1]
        ym = (ys[i] + ys[i + 1]) / 2
        flip = i % 2
        for side in ('port', 'starboard'):
            if side == 'starboard' and DOOR[0] < ym < DOOR[1]:
                continue
            if ys[i + 1] > BULKHEAD_Y:
                continue  # the flight deck's walls, plain as the photograph's: no diagonals (#30, R24)
            if ym > -3.9:
                pairs = [('floor', 'sill'), ('head', 'top')]
                if ys[i] > WINDSCREEN[0]:  # beside the flight deck's glazing
                    pairs = [('floor', 'sill')]
            else:
                pairs = [('floor', 'top')]
            for lo, hi in pairs:
                p, q = (r0[a0[f'{lo} {side}']], r1[a1[f'{hi} {side}']]) if flip else (r1[a1[f'{lo} {side}']], r0[a0[f'{hi} {side}']])
                c = (centre(r0) + centre(r1)) / 2
                braces.append((p, q, c))
        # The floor is braced across too, under the cabin.
        if ym < -3.9:
            p, q = (r0[a0['floor port']], r1[a1['floor starboard']]) if flip else (r1[a1['floor port']], r0[a0['floor starboard']])
            braces.append((p, q, (centre(r0) + centre(r1)) / 2))
    # The round cabin door, starboard behind the wing: a box-section frame in the side wall with
    # two stiffeners across it, and whatever crosses the opening ends at the frame.
    door, stiffeners, inside_door = door_frame(gap(sum(DOOR) / 2))
    frames, light, longerons, lowers = (clip_lines(lines, inside_door) for lines in (frames, light, longerons, lowers))
    # The joints (#66). Where a longeron passes through a heavy frame, a plate on each face of the
    # frame round it, riveted to the frame along its arms (at a corner of the frame it fills the
    # bend, as a gusset), and a clip from the frame along the longeron's inner face; where it
    # passes through a light frame, a clip on the longeron. The light frames are single formed
    # channels and the skin's rivets come with the skin, so they have no rows of their own.
    clips = []

    def clip(centre_line, along, inward, y0, y1, w):
        """A clip on a longeron's inner face from y0 to y1, w wide, with two rivets."""
        face = centre_line + inward * (w + GUSSET) / 2
        across = along.cross(inward).normalized() * 0.0175
        at_y = lambda y: face + along * ((y - face.y) / along.y)  # noqa: E731
        clips.append([at_y(y0) + across, at_y(y1) + across, at_y(y1) - across, at_y(y0) - across])
        for t in (0.3, 0.75):
            fast.rivet(at_y(lerp(y0, y1, t)) + inward * GUSSET / 2, inward)

    def longeron_at(name, f0, t):
        """The centre of a longeron, its direction and its inward direction, t of the way from frame
        f0 to the next, and its section's width."""
        heavy = name.startswith('floor')
        rows = lower if heavy else rails
        f1 = min(f0 + 1, len(ys) - 1)
        a, b = rows[f0][index(name, rings[f0][1], ys[f0])], rows[f1][index(name, rings[f1][1], ys[f1])]
        if name in corners and a.y > CORNER_Y > b.y:
            # The top longeron runs back to the corner post's foot, and on from its head.
            y = lerp(ys[f0], ys[f1], t)
            if y > CORNER_Y:
                b = corners[name][1]
            else:
                a = corners[name][0]
            t = (a.y - y) / (a.y - b.y)
        elif name in ledge_end and a.y > SIDE_WINDOW[0] > b.y:
            # The sill longeron runs level under the ledge to the side windows' aft end.
            y = lerp(ys[f0], ys[f1], t)
            if y > SIDE_WINDOW[0]:
                b = ledge_end[name]
            else:
                a = ledge_end[name]
            t = (a.y - y) / (a.y - b.y)
        along = (b - a).normalized() if f1 != f0 else Vector((0, 1, 0))
        p = a.lerp(b, t)
        inward = cs[f0].lerp(cs[f1], t) - p
        inward = (inward - along * inward.dot(along)).normalized()
        return p, along, inward, LOWER_LONGERON if heavy else LONGERON
    for f0, (y, (ring, at)) in enumerate(zip(ys, rings)):
        n = len(ring)
        for name in names:
            if (name, f0) not in built and (name, f0 - 1) not in built:
                continue  # no longeron here
            i = index(name, at, y)
            p = ring[i]
            if inside_door(p):
                continue
            arms = []
            for j, k in ((i, (i + 1) % n), ((i - 1) % n, (i - 1) % n)):
                if (f0, j) in present:
                    arms.append((ring[k] - p, min(0.11, 0.4 * (ring[k] - p).length)))
            if not arms:
                continue
            centre_line, along, inward, w = longeron_at(name, f0, 0.0)
            node = p + (centre_line - p).normalized() * (DECK_FRAME if y > BULKHEAD_Y else FRAME_BOX)[1] / 2
            # Forward of the bulkhead the frames are shallow, against the skin (DECK_FRAME): a plate
            # as wide as the cabin's would reach out through the skin, as it did before #76, where
            # it now shows under the side windows.
            deck = y > BULKHEAD_Y
            wide = 2 * (DECK_FRAME[1] / 2 + SKIN_GAP / 2) if deck else 0.07
            for sign in (-1, 1):
                gussets.append(gusset(node, arms, Vector((0, sign, 0)), (FRAME_BOX[0] + GUSSET) / 2, wide, fast))
                y0 = y + sign * FRAME_BOX[0] / 2
                if (sign > 0 or f0 < len(ys) - 1) and (name, f0 - 1 if sign > 0 else f0) in built:
                    clip(centre_line, along, inward, y0, y0 + sign * 0.07, w)
    for y, f0, t, ring, at, lit in light_rings:
        n = len(ring)
        for name in names:
            i = index(name, at, y)
            if (i in lit or (i - 1) % n in lit) and (name, f0) in built:
                if not inside_door(ring[i]):
                    centre_line, along, inward, w = longeron_at(name, f0, t)
                    clip(centre_line, along, inward, y - 0.03, y + 0.03, w)

    def inner(w, d, rows=(-1, 1)):
        """Rows along a member's inner face, d in from its line, a third of its width apart."""
        return [(k * w / 3.5, d, 0, 1) for k in rows]
    out = [members('fuselage_frames', frames, box_section(*FRAME_BOX), coll, mat, parent, extend=FRAME_EXTEND, bend=0.15,
                   rivets=Rows(fast, inner(FRAME_BOX[0], FRAME_BOX[1]))),
           members('fuselage_deck_frames', deck_frames, box_section(*DECK_FRAME), coll, mat, parent, extend=FRAME_EXTEND,
                   bend=0.15, rivets=Rows(fast, inner(DECK_FRAME[0], DECK_FRAME[1]))),
           members('fuselage_door_frame', door, box_section(0.055, 0.075), coll, mat, parent, extend=0.008, bend=0.10,
                   rivets=Rows(fast, inner(0.055, 0.075))),
           members('fuselage_door_stiffeners', stiffeners, rect(0.040, 0.030), coll, mat, parent,
                   rivets=Rows(fast, [(0, 0.015, 0, 1)], pitch=0.02, size=SMALL_RIVET, margin=0.012, ends=2)),
           members('fuselage_light_frames', light, channel(*LIGHT_FRAME), coll, mat, parent, extend=FRAME_EXTEND, bend=0.10),
           members('fuselage_longerons', longerons, square(LONGERON), coll, mat, parent, extend=LONGERON / 2, bend=1.0,
                   rivets=Rows(fast, inner(LONGERON, LONGERON / 2))),
           members('fuselage_lower_longerons', lowers, square(LOWER_LONGERON), coll, mat, parent, extend=LOWER_LONGERON / 2, bend=1.0,
                   rivets=Rows(fast, inner(LOWER_LONGERON, LOWER_LONGERON / 2))),
           members('fuselage_bracing', braces, square(BRACE), coll, mat, parent,
                   rivets=Rows(fast, [(0, BRACE / 2, 0, 1)], pitch=0.028, size=SMALL_RIVET, margin=0.05, ends=3)),
           members('floor_beams', beams, rect(*BEAM), coll, mat, parent,
                   rivets=Rows(fast, [(s * 0.0225, h, s, 0) for s in (-1, 1) for h in (-0.022, 0.022)],
                               pitch=0.028, size=SMALL_RIVET, margin=0.03, ends=2)),
           plates('fuselage_gussets', gussets, GUSSET, coll, mat, parent),
           plates('fuselage_clips', clips, GUSSET, coll, mat, parent)]
    return out


def lattice(upper, lower):
    """Member lines of a girder between two rows of points: the chords, a post at every point,
    and one diagonal in every bay, leaning the other way in the next."""
    chords, web = [], []
    for row in (upper, lower):
        chords.extend((row[i], row[i + 1]) for i in range(len(row) - 1))
    for i in range(len(upper)):
        web.append((upper[i], lower[i]))
        if i + 1 < len(upper):
            web.append((upper[i], lower[i + 1]) if i % 2 else (lower[i], upper[i + 1]))
    return chords, web


def wing_rib_xs():
    """The span positions of the wing's ribs, the one source for every part that is placed by
    them (#113): the structure's ribs (wing_structure()), the cables' fairleads in them
    (cable_route_points()), the nacelles' frames (engines.nacelle) and the skin's rows of rivets
    along them and its quilting (skin.wing, skin.materials). One at each end of the panels'
    straight part, where the tips start to round off and their bows take over, and evenly between,
    about SPAR_BAY apart, one on the centreline."""
    end = SPAN / 2 - TIP_ROUND
    n = max(2, round(2 * end / SPAR_BAY))
    return [-end + 2 * end * i / n for i in range(n + 1)]


def wing_structure(coll, mat, parent, fast):
    """Four girder spars across the span, truss ribs across them at every bay, a leading-edge
    member and formed nose ribs, and a trailing-edge member: box sections throughout. With them
    (#66) the plates over the spars' joints, the bolted joints between the outer panels and the
    centre section, the centre section's fittings on the fuselage's frames and the luggage
    doors' hinges and latches; their rivets and bolts go to fast.

    Where the wing is cut back for an aileron (#106) the ribs end at the rear spar and there is
    no trailing-edge member, so nothing crosses the cove; each aileron has a frame of flat strips
    of its own, as the tail's control surfaces have, and hangs on three hinge lugs."""
    assert SPARS[-1] < AILERON_CUT, 'the cove is behind the rear spar'
    half = SPAN / 2
    end = half - TIP_ROUND  # the tips' bows take over where they round off
    xs = wing_rib_xs()
    inset = SKIN_GAP + SPAR_CHORD / 2
    chords, web = [], []

    def at(x, share, surface):
        """A point inside the skin by `inset`, along the section's normal."""
        p = wing_point(x, share, surface)
        e = 0.004
        a, b = wing_point(x, max(0.0, share - e), surface), wing_point(x, min(1.0, share + e), surface)
        t = (b - a)
        normal = Vector((0, t.z, -t.y)).normalized()  # in the section's plane
        inside = wing_point(x, min(max(share, 0.08), 0.92), 0.5)
        if normal.dot(inside - p) < 0:
            normal.negate()
        depth = (wing_point(x, share, 'upper') - wing_point(x, share, 'lower')).length
        return p + normal * min(inset, 0.45 * depth)  # where the wing is thin, nearly on its mid-depth
    spar_rows = {}
    gussets = []
    for s in SPARS:
        rows = [at(x, s, 'upper') for x in xs], [at(x, s, 'lower') for x in xs]
        spar_rows[s] = rows
        c, w = lattice(*rows)
        chords += c
        web += w
        # A plate on each face of the spar over every joint of its chords, posts and diagonals,
        # which also takes the rib crossing there (#66).
        touching = {}
        for p, q in w:
            touching.setdefault(_key(p), []).append(q - p)
            touching.setdefault(_key(q), []).append(p - q)
        for row in rows:
            for i, p in enumerate(row):
                # Along a post or diagonal no further than the far chord's face, where the spar
                # is shallow (near the tips) and its posts short (#31).
                arms = [(d, min(0.10, max(d.length - SPAR_CHORD / 2, 0.02))) for d in touching.get(_key(p), [])]
                arms += [(row[j] - p, 0.10) for j in (i - 1, i + 1) if 0 <= j < len(row)]
                normal = (row[min(i + 1, len(row) - 1)] - row[max(i - 1, 0)]).cross(Vector((0, 0, 1)))
                for sign in (-1, 1):
                    gussets.append(gusset(p, arms, normal * sign, (SPAR_CHORD + GUSSET) / 2, 0.05, fast))
    # Ribs: a truss across the spars at every bay, its caps following the section. Ahead of an
    # aileron a rib ends at the rear spar (#106).
    rib_caps, rib_web, noses = [], [], []
    for x in xs:
        shares = [0.04] + list(SPARS) + ([] if aileron_notch(x) else [0.92])
        up = [at(x, s, 'upper') for s in shares]
        low = [at(x, s, 'lower') for s in shares]
        for row in (up, low):
            rib_caps += [(row[j], row[j + 1]) for j in range(len(row) - 1)]
        for j in range(len(shares) - 1):
            rib_web.append((up[j], low[j]))
            rib_web.append((up[j], low[j + 1]) if j % 2 else (low[j], up[j + 1]))
        rib_web.append((up[-1], low[-1]))
        # A formed nose rib, a plate following the leading edge, at every rib.
        nose = [at(x, s, 'upper') for s in reversed([0.0, 0.01, 0.03, 0.06, 0.09, 0.12])]
        nose += [at(x, s, 'lower') for s in (0.01, 0.03, 0.06, 0.09, 0.12)]
        noses.append(nose)
    # Leading- and trailing-edge members along the span, and the tips' bows. The trailing-edge
    # member stops at the last rib before each aileron's notch and starts again at the tip's bow.

    def notched(a, b):
        """Whether the bay between the ribs at a and b meets an aileron's notch."""
        return max(abs(a), abs(b)) > AILERON[0] and min(abs(a), abs(b)) < AILERON[1]
    edge = []
    for share, depth in ((0.03, 0.5), (0.90, 0.5)):
        row = [wing_point(x, share, depth) for x in xs]
        edge += [(row[i], row[i + 1]) for i in range(len(row) - 1)
                 if share < AILERON_CUT or not notched(xs[i], xs[i + 1])]
    for sign in (-1, 1):
        # From the trailing-edge member round the tip to the leading-edge member.
        bow = [wing_point(sign * x, 0.465 + 0.435 * math.cos(math.pi * a / 8), 0.5)
               for x, a in ((end + (half - 0.18 - end) * math.sin(math.pi * a / 8), a) for a in range(9))]
        edge += [(bow[i], bow[i + 1]) for i in range(len(bow) - 1)]
    # The luggage compartments, one in each wing in the bay just outboard of the nacelle (Robert,
    # 2026-12-07), between the second and third spars, as in the photographs: the spars and ribs
    # round the bay are its walls, lined with sheet, and a framed door in the underside, shown
    # closed, is hinged at its forward edge. Its inboard rib is the first outboard of the nacelle's
    # widest (0.47 m off the thrust line).
    s0, s1 = SPARS[1], SPARS[2]
    liners, door, door_web = [], [], []
    leaves, knuckles, catches = [], [], []
    for sign in (-1, 1):
        x0 = min(x for x in xs if x > ENGINE_X + 0.5)
        x1 = min(x for x in xs if x > x0)
        x0, x1 = sorted((sign * x0, sign * x1))
        d = SPAR_CHORD / 2 + 0.006  # the lining sits just inside the spars and ribs
        corners = {(x, s, f): at(x, s, f) for x in (x0, x1) for s in (s0, s1) for f in ('upper', 'lower')}
        for s, dy in ((s0, -d), (s1, d)):  # front and back
            liners.append([corners[(x0, s, 'upper')] + Vector((d, dy, 0)), corners[(x1, s, 'upper')] + Vector((-d, dy, 0)),
                           corners[(x1, s, 'lower')] + Vector((-d, dy, 0)), corners[(x0, s, 'lower')] + Vector((d, dy, 0))])
        for x, dx in ((x0, d), (x1, -d)):  # the sides
            liners.append([corners[(x, s0, 'upper')] + Vector((dx, -d, 0)), corners[(x, s1, 'upper')] + Vector((dx, d, 0)),
                           corners[(x, s1, 'lower')] + Vector((dx, d, 0)), corners[(x, s0, 'lower')] + Vector((dx, -d, 0))])
        liners.append([corners[(x0, s0, 'upper')] + Vector((d, -d, -d)), corners[(x1, s0, 'upper')] + Vector((-d, -d, -d)),
                       corners[(x1, s1, 'upper')] + Vector((-d, d, -d)), corners[(x0, s1, 'upper')] + Vector((d, d, -d))])
        # The door: a frame against the underside within the bay, braced across corner to corner.
        m = SPAR_CHORD

        def low(x, s, edge):
            """A corner of the door, on the underside (which tapers and rises here) and inside the
            spars and ribs round the bay."""
            chord = wing_at(x)[1]
            return wing_point(x, s + edge * m / chord, 'lower') + Vector((0, 0, SKIN_GAP + 0.015))
        q = [low(x0 + m, s0, 1), low(x1 - m, s0, 1), low(x1 - m, s1, -1), low(x0 + m, s1, -1)]
        up = Vector((0, 0, 1))
        door += [(q[i], q[(i + 1) % 4], q[i] + up) for i in range(4)]
        door_web += [(q[0], q[2], q[0] + up), (q[1], q[3], q[1] + up)]
        # Its hinges (#66), two on the forward edge: a leaf bolted on the door's frame, the pin,
        # and a leaf bolted to the face of the spar ahead. And a latch at the middle of the aft
        # edge: a plate on the frame with a catch reaching back to the spar behind.
        e = (q[1] - q[0]).normalized()
        f = up.cross(e)
        f = f if f.y > 0 else -f  # forward
        top = 0.015 + GUSSET / 2  # the door frame's upper face, above its line
        for t in (0.25, 0.75):
            h = q[0].lerp(q[1], t)
            leaves.append([h + up * top + e * a + f * b for a, b in ((-0.03, -0.02), (0.03, -0.02), (0.03, 0.022), (-0.03, 0.022))])
            leaves.append([h + f * (m / 2 - GUSSET / 2) + e * a + up * z for a, z in ((-0.03, -0.012), (0.03, -0.012), (0.03, 0.045), (-0.03, 0.045))])
            knuckles.append((h + f * 0.026 - e * 0.034, h + f * 0.026 + e * 0.034))
            for a in (-0.018, 0.018):
                fast.bolt(h + up * (top + GUSSET / 2) + e * a, -up, 0.033)
                fast.bolt(h + f * (m / 2 - GUSSET) + e * a + up * 0.025, f, SPAR_CHORD + GUSSET)
        h = q[2].lerp(q[3], 0.5)
        leaves.append([h + up * top + e * a + f * b for a, b in ((-0.035, -0.02), (0.035, -0.02), (0.035, 0.02), (-0.035, 0.02))])
        catches.append((h + up * (top + 0.008), h + up * (top + 0.008) - f * (m - SPAR_CHORD / 2)))
        for a in (-0.022, 0.022):
            fast.bolt(h + up * (top + GUSSET / 2) + e * a, -up, 0.033)
    # The joints between the outer panels and the centre section (#66), at its ends: on every
    # spar chord and on the leading- and trailing-edge members, a fitting each side of the joint,
    # with a gap between, bolted across through the member.
    joints, edge_joints, ties = [], [], []

    def on_run(row, x):
        """The point of a run of member points (one at each of xs) at span x."""
        i = max(k for k in range(len(xs) - 1) if xs[k] <= x)
        return row[i].lerp(row[i + 1], (x - xs[i]) / (xs[i + 1] - xs[i])), (row[i + 1] - row[i]).normalized()
    edge_rows = [[wing_point(x, share, 0.5) for x in xs] for share in (0.03, 0.90)]
    for sign in (-1, 1):
        for row, size, out in ([(r, JOINT, joints) for rows in spar_rows.values() for r in rows]
                               + [(r, EDGE + 0.016, edge_joints) for r in edge_rows]):
            p, d = on_run(row, sign * CENTRE)
            across = d.cross(Vector((0, 0, 1))).normalized()
            for k in (-1, 1):
                out.append((p + d * k * 0.004, p + d * k * 0.125))
                for a in ((0.035, 0.09) if out is joints else (0.06,)):
                    fast.bolt(p + d * k * a - across * size / 2, across, size, BIG_BOLT if out is joints else BOLT)
    # The centre section's fittings on the fuselage (#66): at each spar, each side of the cabin
    # roof's middle, a Z-shaped fitting from the top of the heavy frame nearest the spar to the
    # spar's lower chord, bolted down through each.
    frames_y = frame_ys()
    for s, (_, low) in spar_rows.items():
        y_s = low[len(xs) // 2].y
        yf = min(frames_y, key=lambda v: abs(v - y_s))
        k = math.copysign(1, y_s - yf)
        ring, rat = inset_ring(yf, frame_gap(yf))
        zf = ring[(rat['arch'][0] + rat['arch'][1]) // 2].z  # the frame's top face, under the roof
        for x in (-0.50, 0.50):
            c, _ = on_run(low, x)
            zc = c.z - SPAR_CHORD / 2 - GUSSET / 2  # under the chord
            yw = y_s - k * (SPAR_CHORD / 2 + 0.012)  # the fitting's web
            lo = zf + GUSSET / 2
            box = lambda y0, y1, z: [Vector((x - 0.05, y0, z)), Vector((x + 0.05, y0, z)),  # noqa: E731
                                     Vector((x + 0.05, y1, z)), Vector((x - 0.05, y1, z))]
            ties.append(box(yf - k * 0.03, yw, lo))
            ties.append(box(yw, y_s + k * 0.035, zc))
            ties.append([Vector((x - 0.05, yw, lo)), Vector((x + 0.05, yw, lo)), Vector((x + 0.05, yw, zc)), Vector((x - 0.05, yw, zc))])
            down = Vector((0, 0, -1))
            for dx in (-0.025, 0.025):
                fast.bolt(Vector((x + dx, y_s, c.z + SPAR_CHORD / 2)), down, SPAR_CHORD + GUSSET)
                fast.bolt(Vector((x + dx, yf, zf + GUSSET)), down, FRAME_BOX[1] + GUSSET)
    # The ailerons (#106). Each has a frame of flat strips at its mid-depth, set in from its
    # outline, with a rib at each of the wing's rib stations, as the tail's control surfaces have:
    # further in from its trailing edge, where it is thin. And it hangs on three hinge lugs, at
    # every other rib: a plate from the rear spar's post out through the cove's wall, across the
    # gap and into its nose as far as its frame, with the hinge's bolt through it in the gap.
    strips, lugs = [], []
    a0, a1 = aileron_span()
    front, back = AILERON_FRAME
    across = Vector((1, 0, 0))
    for sign in (-1, 1):
        def mid(x, behind):
            """A point at the aileron's mid-depth, `behind` metres behind its nose, or ahead of
            its trailing edge if negative."""
            c = aileron_chord(x)
            return aileron_point(sign * x, (behind if behind >= 0 else c + behind) / c, 0.5)
        x0, x1 = a0 + front, a1 - front
        ring = [mid(x0, front), mid(x1, front), mid(x1, -back), mid(x0, -back)]
        centre = sum(ring, Vector()) / 4
        strips += [(ring[i], ring[(i + 1) % 4], centre) for i in range(4)]
        ribs = [x for x in xs if x0 + 0.1 < x < x1 - 0.1]
        for x in ribs:
            a, b = mid(x, front), mid(x, -back)
            strips.append((a, b, (a + b) / 2 + across))
        for x in ribs[::2]:
            post = wing_point(sign * x, SPARS[-1], 0.5) - Vector((0, SPAR_WEB / 2, 0))  # the post's aft face
            foot = mid(x, front - 0.01)  # on the frame's forward strip
            pin = wing_point(sign * x, AILERON_CUT, 0.5).y - AILERON_GAP / 2  # the hinge line: the gap's middle
            t = (post.y - pin) / (post.y - foot.y)
            eye = post.lerp(foot, t)
            up = Vector((0, 0, 1))
            deep = (0.030, lerp(0.030, 0.012, t) + 0.004, 0.012)  # the lug's half depth at each: a boss round the bolt
            lugs.append([post + up * deep[0], eye + up * deep[1], foot + up * deep[2],
                         foot - up * deep[2], eye - up * deep[1], post - up * deep[0]])
            fast.bolt(eye - across * AILERON_LUG / 2, across, AILERON_LUG)
    return [members('wing_spar_chords', chords, square(SPAR_CHORD), coll, mat, parent, extend=SPAR_CHORD / 2, bend=1.0,
                    rivets=Rows(fast, [(SPAR_CHORD / 2, 0, 1, 0), (-SPAR_CHORD / 2, 0, -1, 0),
                                       (0, SPAR_CHORD / 2, 0, 1), (0, -SPAR_CHORD / 2, 0, -1)], pitch=0.05)),
            members('wing_spar_web', web, square(SPAR_WEB), coll, mat, parent),
            plates('wing_gussets', gussets, GUSSET, coll, mat, parent),
            members('wing_joints', joints, square(JOINT), coll, mat, parent),
            members('wing_edge_joints', edge_joints, square(EDGE + 0.016), coll, mat, parent),
            plates('wing_fuselage_fittings', ties, 0.005, coll, mat, parent),
            plates('wing_compartment_hinges', leaves, GUSSET, coll, mat, parent),
            members('wing_compartment_hinge_pins', knuckles, oval(0.014, 0.014), coll, mat, parent),
            members('wing_compartment_catches', catches, square(0.014), coll, mat, parent),
            plates('wing_compartment_lining', liners, 0.003, coll, mat, parent),
            members('wing_compartment_doors', door, rect(0.045, 0.030), coll, mat, parent),
            members('wing_compartment_door_braces', door_web, rect(0.035, 0.020), coll, mat, parent),
            members('wing_rib_caps', rib_caps, rect(*RIB_CAP), coll, mat, parent, bend=0.3),
            members('wing_rib_web', rib_web, square(RIB_WEB), coll, mat, parent),
            members('wing_edges', edge, square(EDGE), coll, mat, parent, extend=EDGE / 2, bend=0.4),
            plates('wing_nose_ribs', noses, 0.004, coll, mat, parent),
            members('wing_aileron_frames', strips, rect(0.010, 0.030), coll, mat, parent, extend=0.004, bend=0.08),
            plates('wing_aileron_hinges', lugs, AILERON_LUG, coll, mat, parent)]


TAIL_INSET = TAIL_BOX * 0.71 + 0.004  # the tail's members inside its skin: half the box's diagonal
TAIL_SPARS = (0.25, 0.70)  # the tailplane's and fin's spars, as chord shares


def tail_inner(kind, along, share, surface, sign=1, control=False):
    """A point inside a tail surface by TAIL_INSET, or on its mid-plane where it is thin: where its
    members' lines run. sign -1 is the tailplane's port half."""
    p = _mirror(tail_point(kind, along, share, surface, control), sign)
    if surface in ('upper', 'lower'):
        mid = _mirror(tail_point(kind, along, share, 0.5, control), sign)
        d = p - mid
        p = mid + d.normalized() * max(0.0, d.length - TAIL_INSET) if d.length > 1e-6 else mid
    return p


def tail_structure(coll, mat, parent):
    """The tailplane and fin: two spars each, ribs, and a frame round each elevator and the
    rudder with its own ribs."""
    lines, chords, strips = [], [], []
    inset = TAIL_INSET
    for kind in ('tailplane', 'fin'):
        signs = (-1, 1) if kind == 'tailplane' else (1,)
        for sign in signs:
            def at(along, share, surface, control=False):
                return tail_inner(kind, along, share, surface, sign, control)
            m = 5
            lo, hi = tail_span(kind)
            if kind == 'fin':  # the fin's structure starts above the tailplane, which it sits in
                lo += 0.5 * TAIL_THICK * 1.30 + inset
            alongs = [lerp(lo, hi - 0.25, i / m) for i in range(m + 1)]
            for s in TAIL_SPARS:  # the rear spar where the surface is still deep enough
                c, w = lattice([at(a, s, 'upper') for a in alongs], [at(a, s, 'lower') for a in alongs])
                chords += c
                lines += w
            shares = (0.08, 0.25, 0.48, 0.70)
            for a in alongs[::2]:
                row_u = [at(a, s, 'upper') for s in shares]
                row_l = [at(a, s, 'lower') for s in shares]
                lines += [(row_u[j], row_u[j + 1]) for j in range(3)] + [(row_l[j], row_l[j + 1]) for j in range(3)]
                lines += [(row_u[j], row_l[j]) for j in range(4)]
            # The control surface: a frame following its outline, set in from it, so its hinge edge
            # stays straight and it steps round the rudder's horn; and ribs across. Flat strips in
            # the surface's mid-plane, which fit its thin trailing edge.
            outline = inset_outline(_tail_outlines[(kind, True)], 0.06)

            def mid(u, v):
                return _mirror(Vector((u, v, TAIL_ROOT)) if kind == 'tailplane' else Vector((0, v, TAIL_ROOT + u)), sign)
            across = _mirror(Vector((1, 0, 0)) if kind == 'tailplane' else Vector((0, 0, 1)), sign)
            ring = [mid(p.x, p.y) for p in outline]
            centre = sum(ring, Vector()) / len(ring)
            strips += [(ring[i], ring[(i + 1) % len(ring)], centre) for i in range(len(ring))]
            lo, hi = min(p.x for p in outline), max(p.x for p in outline)
            for i in range(1, 2 * m):
                u = lerp(lo, hi, i / (2 * m))
                vs = crossings(outline, u)
                if len(vs) >= 2:
                    a, b = mid(u, max(vs)), mid(u, min(vs))
                    strips.append((a, b, (a + b) / 2 + across))
    return [members('tail_structure', lines, square(TAIL_BOX), coll, mat, parent),
            members('tail_spar_chords', chords, square(TAIL_BOX), coll, mat, parent, extend=TAIL_BOX / 2, bend=0.5),
            members('tail_control_frames', strips, rect(0.010, 0.030), coll, mat, parent, extend=0.004, bend=0.08)]


def oval(w, h, n=12):
    """A round or streamlined tube's section, centred on the line: w across, h along 'towards'."""
    return [(w / 2 * math.cos(2 * math.pi * i / n), h / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)]


# How the tail is mounted (#68), from the 1929 Ford book of instruction and NASM's photographs of
# its 5-AT-B: the tailplane slides into the decking, hinged at its front spar to the fuselage's top
# longerons, and its rear is moved up and down in flight by a screw jack on the tail post, through
# a link. A streamlined strut each side braces its front spar from the fuselage's lower side, with
# a drag wire forward to the strut's head. The fin is bolted to the tail post and to a fitting on
# the decking, braced by a wire each side from its top into the tailplane, and the rudder hangs
# on the fin post, which is the tail post carried up.
TAIL_POST = -9.765  # y of the tail post and fin post: in the gap between the fin and the rudder
STRUT_ALONG = 1.00  # metres out along the tailplane where each strut meets its front spar
WIRE = 0.006  # the bracing wires' diameter


def tail_mounting(coll, mat, parent):
    """The tail post, the tailplane's hinges, screw jack and link, the fin's fitting on the
    decking, and the struts and bracing wires outside the skin."""
    front_spar, rear_spar = TAIL_SPARS
    ys = frame_ys()
    posts, pins, struts, wires = [], [], [], []
    ahead = Vector((0, 1, 0))
    # The tail post: from the fuselage's floor at its end up through the decking to the fin's
    # top, a box carrying the rudder's hinges above and the tailwheel's swivel below.
    floor = _fus[2](TAIL_POST) + 0.035  # where the chamfered floor is wide enough for it
    top = TAIL_ROOT + tail_span('fin')[1] - 0.03
    post = (Vector((0, TAIL_POST, floor)), Vector((0, TAIL_POST, top)), Vector((0, TAIL_POST + 1, floor)))
    # The tailplane's hinges, one on each top longeron under its front spar: a lug from the
    # longeron up to the spar's lower chord, and the hinge pin across.
    y = tail_point('tailplane', 0.0, front_spar, 0.5).y
    ring, at = inset_ring(y, frame_gap(y) + 0.004 + LONGERON / 2)
    for name in ('top port', 'top starboard'):
        p = ring[at[name]]
        q = tail_inner('tailplane', abs(p.x), front_spar, 'lower', -1 if p.x < 0 else 1)
        q = Vector((p.x, q.y, q.z - 0.002))  # the pin just under the chord, inside the tailplane
        posts.append((p, q, p + ahead))
        pins.append((q - Vector((0.02, 0, 0)), q + Vector((0.02, 0, 0))))
    # The fin's front fitting: from the frame under the fin's front spar up through the tailplane
    # to the spar's foot.
    root = 0.5 * TAIL_THICK * 1.30 + TAIL_INSET
    foot = tail_point('fin', root, front_spar, 0.5)
    yf = min(ys, key=lambda v: abs(v - foot.y))
    ring, at = inset_ring(yf, frame_gap(yf))
    crown = ring[(at['arch'][0] + at['arch'][1]) // 2]
    base = Vector((0, yf, crown.z - FRAME_BOX[1] / 2))
    posts.append((base, foot, base + ahead))
    # The screw jack on the tail post's forward face, and the link from its head to a horn under
    # the tailplane's rear spar at the centreline.
    spar = tail_inner('tailplane', 0.0, rear_spar, 'lower')
    horn = spar - Vector((0, 0, 0.05))
    jack_y = TAIL_POST + 0.012 + 0.024  # against the tail post's forward face
    jack_top = Vector((0, jack_y, TAIL_ROOT - 0.11))
    jack = (jack_top - Vector((0, 0, 0.16)), jack_top, jack_top + ahead)
    link = (horn, jack_top + Vector((0, 0, 0.02)))
    posts.append((spar, horn, spar + ahead))
    # Outside: the struts, each from the fuselage's lower side at a frame up to the tailplane's
    # front spar, and the wires.
    for sign in (-1, 1):
        head = _mirror(tail_point('tailplane', STRUT_ALONG, front_spar, 'lower'), sign)
        yb = min(ys, key=lambda v: abs(v - head.y))
        ring, at = fuselage_section(yb)
        bx, bz = ring[at[f'bottom {"port" if sign < 0 else "starboard"}']]
        foot = Vector((bx + sign * 0.02, yb, bz))
        struts.append((foot, head, (foot + head) / 2 + ahead))
        # The drag wire, from the fuselage's side at the frame ahead to the strut's head.
        yd = min(v for v in ys if v > yb + 0.5)
        ring, at = fuselage_section(yd)
        sx, sz = ring[at[f'head {"port" if sign < 0 else "starboard"}']]
        wires.append((Vector((sx + sign * 0.004, yd, sz)), head))
        # The fin's wire, from near its top into the tailplane's upper side over the strut.
        fin = tail_point('fin', tail_span('fin')[1] - 0.15, front_spar + 0.05, 'upper' if sign > 0 else 'lower')
        wires.append((fin, _mirror(tail_point('tailplane', STRUT_ALONG, front_spar, 'upper'), sign)))
    return [members('tail_post', [post], rect(0.050, 0.024), coll, mat, parent),
            members('tail_fittings', posts, rect(0.022, 0.050), coll, mat, parent),
            members('tail_hinge_pins', pins, oval(0.016, 0.016), coll, mat, parent),
            members('tail_jack', [jack], oval(0.050, 0.050), coll, mat, parent),
            members('tail_jack_link', [link], oval(0.020, 0.020), coll, mat, parent, extend=0.01),
            members('tail_struts', struts, oval(0.026, 0.060), coll, mat, parent, extend=0.004),
            members('tail_wires', wires, oval(WIRE, WIRE, 8), coll, mat, parent)]


PULLEY_R = 0.045  # a control-cable pulley's radius
DECK_PULLEY_R = 0.032  # the deck pulleys' radius, under the flight deck's floor beams, where there is less room (#30)
PULLEY_DROP = 0.038  # a deck pulley's centre below the beam's underside: its rim clears the beam and the skin (#30)
BEAM = (0.045, 0.090)  # the floor beams' width and depth (fuselage_structure())


class Pulley(tuple):
    """A pulley in cable_route_points(): unpacks as (centre, axis), as the cables read it, and
    carries its radius as .radius."""

    def __new__(cls, centre, axis, radius=PULLEY_R):
        t = super().__new__(cls, (centre, axis))
        t.radius = radius
        return t
AILERON_DROP = 0.07  # an aileron pulley's centre below the spar's lower chord
CORNER_REACH = 0.075  # a corner pulley's centre ahead of the frame's forward face
FLOOR_FAIRLEAD = 0.22  # a cabin floor fairlead's width


def cable_route_points():
    """Where the control cables run (#66), for the brackets that carry them and for the cables
    themselves (#30). They run aft from the flight deck under the floor, through a fairlead in each
    of the cabin's floor beams, and turn up and out to the fuselage's sides behind the cabin; the
    ailerons' cables rise to the front spar and turn outboard along the wing, through a fairlead in
    every rib.

    Returns {'deck_pulleys', 'corner_pulleys', 'aileron_pulleys'}: lists of Pulley, (centre, axis),
    each pulley's centre and the axis it turns on, with its .radius; and {'floor_fairleads', 'rib_fairleads'}: lists of
    the points where the cables pass through the fairleads' blocks. In the level airframe's frame."""
    up, ahead, across = Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((1, 0, 0))
    out = {'deck_pulleys': [], 'floor_fairleads': [], 'corner_pulleys': [], 'aileron_pulleys': [], 'rib_fairleads': []}
    ys = frame_ys()
    for y in (y for y in ys if -4.0 < y < 2.9):
        ring, at = inset_ring(y, frame_gap(y))
        zb = ring[at['floor port']].z + 0.13  # the beam's line (fuselage_structure)
        if y < 2.0:  # in the cabin: a fairlead each side of the middle, on the beam's aft face
            for x in (-0.16, 0.16):
                out['floor_fairleads'].append(Vector((x, y - 0.0225 - 0.006, zb)))
        else:  # under the flight deck: the pulleys where the cables turn aft from the controls
            for x in (-0.22, -0.08, 0.08, 0.22):
                c = Vector((x, y, zb - BEAM[1] / 2 - PULLEY_DROP))
                out['deck_pulleys'].append(Pulley(c, across.copy(), DECK_PULLEY_R))
                # The sheave clears the beam above it and the skin below it.
                skin = fuselage_section(y)[0][at['floor port']][1]
                assert c.z + DECK_PULLEY_R < zb - BEAM[1] / 2 - 0.004, 'a deck pulley cuts into its floor beam'
                assert c.z - DECK_PULLEY_R > skin + SKIN_GAP, 'a deck pulley cuts through the skin under the floor'

    # Behind the cabin, the turning pulleys at the floor's corners, on the frame's forward face.
    y = max(v for v in ys if v < -4.2)
    ring, at = inset_ring(y, frame_gap(y))
    for name in ('floor port', 'floor starboard'):
        corner = ring[at[name]]
        x = corner.x - math.copysign(0.14, corner.x)
        for dz in (0.08, 0.20):
            out['corner_pulleys'].append(Pulley(Vector((x, y + 0.0225 + CORNER_REACH, corner.z + dz)), up.copy()))
    # The ailerons': a fairlead on the lower cap of every rib out to the ailerons, and a pulley
    # each side under the front spar's lower chord, over the cabin, turned so its sheave's plane
    # holds both the cable rising to it from behind the bulkhead and the cable leaving outboard to
    # the first rib's fairlead (#30).
    for x in wing_rib_xs():
        if not 1.5 < abs(x) < 10.5:
            continue
        cap = wing_point(x, 0.71, 'lower') + up * (SKIN_GAP + SPAR_CHORD / 2)  # the rib's lower cap (wing_structure)
        out['rib_fairleads'].append(cap + up * (RIB_CAP[1] / 2 + 0.02))
    y_s = WING_LE - SPARS[0] * WING_CHORD
    for x in (-0.30, 0.30):
        under = wing_point(x, SPARS[0], 'lower') + up * SKIN_GAP  # the chord's lower face
        c = Vector((x, y_s, under.z - AILERON_DROP))
        rib = min((f for f in out['rib_fairleads'] if f.x * x > 0), key=lambda f: abs(f.x))
        axis = (c - aileron_riser(c)).normalized().cross((rib - c).normalized()).normalized()
        if axis.dot(ahead) < 0:
            axis.negate()
        out['aileron_pulleys'].append(Pulley(c, axis))
    return out


RISER = (0.04, 0.03, 0.20)  # the ailerons' cables rise behind the bulkhead: out from the doorway's edge, behind its aft face, below their pulley


def aileron_riser(pulley):
    """The top of the ailerons' riser behind the bulkhead under the pulley at pulley, where the
    cable leaves the bulkhead for the pulley (#30): beside the doorway, behind the bulkhead's aft
    face, RISER below the pulley. flight_deck/cables.py runs the cables through it."""
    from flight_deck.layout import BULKHEAD_Y
    out, behind, below = RISER
    return Vector((math.copysign(DOORWAY[0] / 2 + out, pulley.x), BULKHEAD_Y - LIGHT_FRAME[0] / 2 - behind,
                   pulley.z - below))


def brackets(coll, mat, fibre, fast, parent):
    """The bolted brackets (#66): the cabin door's hinges and latch, and the control cables'
    pulleys and fairleads. The cables themselves are the controls', built at C with them (#30):
    at B the airframe stands as it left the jig, brackets on and nothing run through them."""
    cheeks, leaves, pins, blocks, bars = [], [], [], [], []
    wheels = {}  # the pulleys' sheaves, by radius
    up, ahead = Vector((0, 0, 1)), Vector((0, 1, 0))

    def pulley(c, axis, base_at, into, grip, radius=PULLEY_R):
        """A pulley turning on axis at c, between two cheeks reaching to a base plate on a
        member's face at base_at, bolted through grip metres of it; into points into the member."""
        axis, into = axis.normalized(), into.normalized()
        wheels.setdefault(radius, []).append((c - axis * 0.009, c + axis * 0.009))
        # The bracket swivels to the cable: its base lies on the member's face, along the axis's
        # line on it, and its cheeks either side of the sheave.
        flat = (axis - into * axis.dot(into)).normalized()
        side = flat.cross(into).normalized()
        across = axis.cross(into).normalized()  # in the sheave's plane: across, and down from the face
        down = axis.cross(across).normalized()
        if down.dot(into) > 0:
            down.negate()
        for k in (-1, 1):
            o = c + axis * k * 0.0155
            top = o + into * ((base_at - o).dot(into) - GUSSET)
            k_r = radius / PULLEY_R  # the cheeks' outline follows the sheave's size
            cheeks.append([top + side * 0.022, o + across * 0.05 * k_r, o + (across * 0.03 + down * 0.055) * k_r,
                           o + (-across * 0.03 + down * 0.055) * k_r, o - across * 0.05 * k_r, top - side * 0.022])
        base = base_at - into * GUSSET / 2
        cheeks.append([base + flat * a * 0.032 + side * b * 0.022 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        fast.bolt(c - axis * 0.017, axis, 0.034)  # the axle
        for a in (-0.022, 0.022):
            fast.bolt(base - into * GUSSET / 2 + flat * a, into, grip + GUSSET)

    # The cabin door's hinges, two on its forward side, as a door opening into the airflow would
    # not be, and its latch at the middle of its aft side: on the inner face of its frame.
    gap = frame_gap(sum(DOOR) / 2)
    yc, r, z0, z1, wall = door_shape(gap)
    deep = 0.075  # the door frame's depth
    for t in (0.12, 0.88):
        z = lerp(z0, z1, t)
        p, inward = wall(yc + r, z, deep + GUSSET / 2)
        for dy in (1, -1):
            leaves.append([p + ahead * dy * a + up * b for a, b in ((0.009, -0.032), (0.05, -0.032), (0.05, 0.032), (0.009, 0.032))])
            for b in (-0.016, 0.016):
                fast.bolt(p + inward * GUSSET / 2 + ahead * dy * 0.032 + up * b, -inward, deep + GUSSET)
        pins.append((p + inward * 0.008 - up * 0.034, p + inward * 0.008 + up * 0.034))
    p, inward = wall(yc - r, (z0 + z1) / 2, deep + GUSSET / 2)
    leaves.append([p + ahead * a + up * b for a, b in ((-0.022, -0.05), (0.022, -0.05), (0.022, 0.05), (-0.022, 0.05))])
    for b in (-0.035, 0.035):
        fast.bolt(p + inward * GUSSET / 2 + up * b, -inward, deep + GUSSET)
    knob = p + inward * 0.03
    bars.append((p, knob))  # the latch's spindle, and its handle reaching across the door
    bars.append((knob, knob + ahead * 0.13))

    # The control cables' pulleys and fairleads (cable_route_points()). Fairleads are blocks of
    # fibre, bolted on.
    route = cable_route_points()
    for p in route['deck_pulleys']:  # hung from the beam's underside
        pulley(*p, p[0] + up * PULLEY_DROP, up, BEAM[1], p.radius)
    for p in route['floor_fairleads']:  # on the beam's aft face
        x0, x1 = p.x - FLOOR_FAIRLEAD / 2, p.x + FLOOR_FAIRLEAD / 2
        blocks.append([Vector((x0, p.y, p.z - 0.018)), Vector((x1, p.y, p.z - 0.018)),
                       Vector((x1, p.y, p.z + 0.018)), Vector((x0, p.y, p.z + 0.018))])
        for x in (x0 + 0.02, x1 - 0.02):
            fast.bolt(Vector((x, p.y - 0.006, p.z)), ahead, 0.057)
    for c, axis in route['corner_pulleys']:  # on the frame's forward face
        pulley(c, axis, c - ahead * CORNER_REACH, -ahead, FRAME_BOX[0])
    for c, axis in route['aileron_pulleys']:  # under the spar's lower chord
        pulley(c, axis, c + up * AILERON_DROP, up, SPAR_CHORD)
    for p in route['rib_fairleads']:  # standing on the rib's lower cap
        foot = p - up * 0.02
        blocks.append([foot + ahead * a + up * b for a, b in ((-0.035, 0), (0.035, 0), (0.035, 0.04), (-0.035, 0.04))])
        for a in (-0.02, 0.02):
            fast.bolt(foot + ahead * a + up * 0.04, -up, 0.04 + RIB_CAP[1])
    return [plates('pulley_brackets', cheeks, GUSSET, coll, mat, parent),
            *[members('pulleys' if r == PULLEY_R else 'deck_pulleys', w, oval(2 * r, 2 * r, 24), coll, mat, parent)
              for r, w in wheels.items()],
            plates('fairleads', blocks, 0.012, coll, fibre, parent),
            plates('door_hinges', leaves, GUSSET, coll, mat, parent),
            members('door_hinge_pins', pins, oval(0.016, 0.016), coll, mat, parent),
            members('door_latch', bars, oval(0.014, 0.014), coll, mat, parent)]


# The structure's metal (#65): bare duralumin, rolled and formed, handled in the factory. Colours are
# linear; aluminium reflects about 0.91 of the light, dulled here by its oxide film and its use.
METAL = (0.58, 0.59, 0.60)  # bare duralumin, a little darker than the skin
OXIDE = (0.50, 0.50, 0.49)  # its dull grey-white oxide, where it has weathered
PAINT_ROUGH = 0.44  # the flight deck's paint (#30) on the structure: satin; its colour is deck_paint()'s
HANDS = (1.75, 2.55)  # metres up the airframe where hands touch the cabin walls: waist to head
FEET = (1.20, 1.45)  # and where feet and tools touch, along the floor


class Nodes:
    """A shader node tree built in a few words: n.math('MULTIPLY', a, b), n.mix(a, b, t) and so on.
    An argument is a socket or a number."""

    def __init__(self, nt):
        self.nt = nt

    def new(self, kind, inputs=(), **props):
        node = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for i, v in inputs:
            self.put(node.inputs[i], v)
        return node

    def put(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, socket)
        else:
            socket.default_value = v

    def math(self, op, a, b=0.0, clamp=False):
        return self.new('ShaderNodeMath', ((0, a), (1, b)), operation=op, use_clamp=clamp).outputs[0]

    def band(self, x, lo, hi, soft):
        """1 between lo and hi, falling to 0 over soft either side."""
        up = self.new('ShaderNodeMapRange', ((0, x), (1, lo - soft), (2, lo)), interpolation_type='SMOOTHSTEP')
        down = self.new('ShaderNodeMapRange', ((0, x), (1, hi), (2, hi + soft), (3, 1.0), (4, 0.0)),
                        interpolation_type='SMOOTHSTEP')
        return self.math('MULTIPLY', up.outputs[0], down.outputs[0])

    def ramp(self, x, lo, hi):
        """0 below lo, 1 above hi, smoothly between."""
        return self.new('ShaderNodeMapRange', ((0, x), (1, lo), (2, hi)), interpolation_type='SMOOTHSTEP').outputs[0]

    def mix(self, a, b, t):
        """a to b by t, as floats, or as colours if a is a 3-tuple or a colour socket."""
        colour = isinstance(a, tuple) or (isinstance(a, bpy.types.NodeSocket) and a.type == 'RGBA')
        node = self.new('ShaderNodeMix', data_type='RGBA' if colour else 'FLOAT')
        k = 6 if colour else 2  # the A and B sockets of the type
        self.put(node.inputs[0], t)
        self.put(node.inputs[k], (*a, 1) if isinstance(a, tuple) else a)
        self.put(node.inputs[k + 1], (*b, 1) if isinstance(b, tuple) else b)
        return node.outputs[2 if colour else 0]

    def scale(self, colour, f):
        """A colour times a number."""
        node = self.new('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        grey = self.new('ShaderNodeCombineColor', ((0, f), (1, f), (2, f)))
        self.put(node.inputs[0], 1.0)
        self.put(node.inputs[6], colour)
        self.put(node.inputs[7], grey.outputs[0])
        return node.outputs[2]

    def noise(self, vector, scale, detail=2.0, roughness=0.5, dims='3D'):
        return self.new('ShaderNodeTexNoise', ((0, vector), (2, scale), (3, detail), (4, roughness)),
                        noise_dimensions=dims).outputs[0]

    def xyz(self, x, y, z):
        return self.new('ShaderNodeCombineXYZ', ((0, x), (1, y), (2, z))).outputs[0]


def structure_material():
    """Bare duralumin, rolled and formed, as the factory photos show the structure before the
    skin went on (#65). Every part and every member differs a little in tone and finish, and the
    finish varies along each, with a fine grain along the member as it was rolled. Its oxide shows
    in dull patches, heavier in the joints, and it is dulled and marked where hands touch the
    cabin's walls and where feet and tools touch along the floor. The members' rounded edges are
    their bevel modifiers (bevelled()).

    Forward of the bulkhead behind the flight deck's seats (#30) the structure is painted, as the
    reference photograph's is: the light blue-grey satin of the flight deck's grey paint
    (deck_paint()), worn through to the metal here and there along the edges. The paint is chosen
    by position, so a member through the bulkhead is painted only forward of it."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from this module
    paint_rgb = deck_paint()
    m = bpy.data.materials.new('structure')
    m.diffuse_color = (*METAL, 1)
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']

    member = n.new('ShaderNodeAttribute', attribute_name='member', attribute_type='GEOMETRY').outputs['Fac']
    uv = n.new('ShaderNodeUVMap', uv_map='grain').outputs[0]
    along = n.new('ShaderNodeSeparateXYZ', ((0, uv),))
    pos = n.new('ShaderNodeTexCoord').outputs['Object']  # the airframe's frame, in metres
    z = n.new('ShaderNodeSeparateXYZ', ((0, pos),)).outputs[2]
    seed = n.math('MULTIPLY', member, 97.0)  # moves each member's patterns somewhere of its own

    # The grain: fine streaks along the member, varying round it.
    grain = n.noise(n.xyz(n.math('ADD', n.math('MULTIPLY', along.outputs[0], 2.0), seed),
                          n.math('MULTIPLY', along.outputs[1], 700.0), seed), 1.0, detail=3.0)
    # Tone: slow changes along each part, from one batch and one forming to the next.
    moved = n.new('ShaderNodeVectorMath', ((0, pos), (1, n.xyz(seed, seed, seed))), operation='ADD').outputs[0]
    tone = n.noise(moved, 1.2, detail=3.0)
    # The oxide: blotches that gather in the joints, where the members meet.
    blotch = n.noise(pos, 5.0, detail=6.0, roughness=0.62)
    ao = n.new('ShaderNodeAmbientOcclusion', (('Distance', 0.08),), samples=8, only_local=True).outputs['AO']
    joint = n.math('SUBTRACT', 1.0, ao, clamp=True)
    oxide = n.math('MAXIMUM', n.math('MULTIPLY', n.ramp(blotch, 0.60, 0.76), 0.35),
                   n.math('MULTIPLY', n.ramp(joint, 0.15, 0.6), 0.6))
    # Handling: smudged and dulled where hands and tools touch, with scratches along the grain.
    reach = n.math('MAXIMUM', n.band(z, *HANDS, 0.25), n.math('MULTIPLY', n.band(z, *FEET, 0.10), 0.8))
    smudge = n.math('MULTIPLY', n.ramp(n.noise(pos, 9.0, detail=4.0, roughness=0.6), 0.48, 0.66), reach)
    smudge = n.math('ADD', smudge, n.math('MULTIPLY', n.ramp(n.noise(pos, 3.0, detail=3.0), 0.62, 0.75), 0.25), clamp=True)
    scratch = n.ramp(n.noise(n.xyz(n.math('ADD', n.math('MULTIPLY', along.outputs[0], 0.7), seed),
                                   n.math('MULTIPLY', along.outputs[1], 2400.0), seed), 1.0, detail=1.0), 0.70, 0.78)
    scratch = n.math('MULTIPLY', scratch, n.math('ADD', 0.25, n.math('MULTIPLY', reach, 0.75)))

    # Colour: each member's own tone, then the oxide, the smudges and the dirt in the joints.
    shade = n.math('ADD', 0.90, n.math('ADD', n.math('MULTIPLY', member, 0.14), n.math('MULTIPLY', tone, 0.08)))
    colour = n.scale(n.mix(METAL, (0.64, 0.625, 0.60), n.ramp(member, 0.8, 1.0)), shade)
    colour = n.mix(colour, OXIDE, oxide)
    colour = n.scale(colour, n.math('SUBTRACT', 1.0, n.math('ADD', n.math('MULTIPLY', smudge, 0.22),
                                                                n.math('MULTIPLY', joint, 0.35)), clamp=True))
    # Roughness: rolled metal, a little rougher across the grain, dulled by oxide and handling,
    # and burnished in the scratches.
    rough = n.math('ADD', 0.32, n.math('ADD', n.math('MULTIPLY', member, 0.14),
                                       n.math('MULTIPLY', n.math('SUBTRACT', tone, 0.5), 0.12)))
    rough = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', grain, 0.5), 0.12))
    rough = n.mix(rough, 0.58, oxide)
    rough = n.mix(rough, 0.48, n.math('MULTIPLY', smudge, 0.8))
    rough = n.mix(rough, 0.2, scratch)
    metallic = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', oxide, 0.3))
    anisotropic = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, oxide), 0.5)

    # The flight deck's paint (#30), forward of the bulkhead sheet on its light frame's forward
    # face: each member's tone a little different, darker in the joints, and worn to the metal
    # where its edges stand out and the wear's blotches fall.
    y = n.new('ShaderNodeSeparateXYZ', ((0, pos),)).outputs[1]
    sheet = BULKHEAD_Y + LIGHT_FRAME[0] / 2
    painted = n.ramp(y, sheet - 0.002, sheet + 0.002)
    edge = n.ramp(n.new('ShaderNodeNewGeometry').outputs['Pointiness'], 0.53, 0.60)
    worn = n.math('MULTIPLY', edge, n.ramp(n.noise(pos, 11.0, detail=4.0, roughness=0.6), 0.52, 0.64))
    paint = n.math('MULTIPLY', painted, n.math('SUBTRACT', 1.0, worn))
    paint_shade = n.math('SUBTRACT', n.math('ADD', 0.94, n.math('ADD', n.math('MULTIPLY', member, 0.08),
                                                                 n.math('MULTIPLY', tone, 0.05))),
                         n.math('MULTIPLY', joint, 0.30))
    colour = n.mix(colour, n.scale((*paint_rgb, 1), paint_shade), paint)
    rough = n.mix(rough, n.math('ADD', PAINT_ROUGH - 0.03, n.math('MULTIPLY', member, 0.06)), paint)
    metallic = n.mix(metallic, 0.0, paint)
    anisotropic = n.mix(anisotropic, 0.0, paint)

    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Metallic'], metallic)
    n.put(bsdf.inputs['Anisotropic'], anisotropic)
    tangent = n.new('ShaderNodeTangent', direction_type='UV_MAP', uv_map='grain').outputs[0]
    n.put(bsdf.inputs['Tangent'], tangent)
    height = n.math('ADD', n.math('MULTIPLY', grain, 0.6), n.math('MULTIPLY', scratch, -0.8))
    bump = n.new('ShaderNodeBump', (('Strength', 0.15), ('Distance', 0.0003), ('Height', height)))
    n.put(bsdf.inputs['Normal'], bump.outputs[0])
    return m


def fastener_material(name, rgb, rough, metallic=1.0):
    """A plain finish for the fasteners and fittings that are not the structure's duralumin (#66):
    each instance a little different in tone and roughness."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    rnd = n.new('ShaderNodeObjectInfo').outputs['Random']
    n.put(bsdf.inputs['Base Color'], n.scale((*rgb, 1), n.math('ADD', 0.9, n.math('MULTIPLY', rnd, 0.2))))
    n.put(bsdf.inputs['Roughness'], n.math('ADD', rough - 0.06, n.math('MULTIPLY', rnd, 0.12)))
    n.put(bsdf.inputs['Metallic'], metallic)
    return m


# The flight deck's screws and bolts (#30) take the finish of the surface they are driven into:
# painted over with the part where it is painted, as the reference photograph's are, black on the
# panel and the switch box, grey on the hood and the pedestal, and bare metal elsewhere. Their
# materials are the flight deck's own, so they fade in with it over the push in; the structure's
# fastener materials are opaque from B. (finish: (base colour, roughness, metallic); a colour of
# None is the flight deck's grey paint, deck_paint())
DECK_FASTENER_FINISHES = {
    'black': ((0.026, 0.026, 0.027), 0.40, 0.0),
    'grey': (None, 0.42, 0.0),
    'bare': None,  # the structure's: duralumin rivets, cadmium-plated bolts and nuts
}
DECK_FASTENER_PAINT = {'black paint': 'black', 'black paint worn': 'black', 'rubber': 'black', 'grey paint': 'grey'}
DECK_FASTENER_REACH = 0.01  # metres: a fastener further than this from every surface is bare


def deck_paint():
    """The flight deck's grey paint's colour (linear), from its materials (flight_deck.materials,
    grey_paint): the one source for the hood, the pedestal, the floor, the painted structure and
    the screws in them."""
    from flight_deck.materials import FINISHES  # here, not at the top: it imports from this module
    return FINISHES['grey_paint'][0]


def deck_fasteners(fast, coll, objs, parent):
    """The flight deck's fasteners, as fastener_objects() makes the structure's, one set for each
    finish in DECK_FASTENER_FINISHES, each fastener sorted by the material of the nearest face of
    objs (the flight deck's parts and its finished skin)."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    to_level = parent.matrix_world.inverted()
    pts, faces, finish = [], [], []
    for o in objs:
        if o.type != 'MESH' or o.name.startswith('control cables'):
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        m = to_level @ ev.matrix_world
        base = len(pts)
        pts.extend(m @ v.co for v in me.vertices)
        slots = [s.material.name.split(' (')[0] if s.material else '' for s in ev.material_slots]
        for p in me.polygons:
            faces.append(tuple(base + i for i in p.vertices))
            name = slots[p.material_index] if p.material_index < len(slots) else ''
            finish.append(DECK_FASTENER_PAINT.get(name, 'bare'))
        ev.to_mesh_clear()
    tree = BVHTree.FromPolygons(pts, faces) if faces else None
    sets = {f: Fasteners() for f in DECK_FASTENER_FINISHES}
    for kind, places in fast.kinds.items():
        for place in places:
            hit = tree.find_nearest(place[0], DECK_FASTENER_REACH) if tree else (None,)
            sets['bare' if hit[0] is None else finish[hit[2]]].kinds[kind].append(place)
    out = []
    for f, spec in DECK_FASTENER_FINISHES.items():
        if spec is None:
            plated = fastener_material('flight deck cadmium plate', (0.66, 0.64, 0.58), 0.34)
            mats = {'rivets': fastener_material('flight deck rivet', (0.62, 0.62, 0.62), 0.36), 'bolts': plated, 'nuts': plated}
        else:
            painted = fastener_material(f'flight deck {f} screw', spec[0] or deck_paint(), spec[1], metallic=spec[2])
            mats = dict.fromkeys(('rivets', 'bolts', 'nuts'), painted)
        out += fastener_objects(sets[f], coll, mats, parent, f'flight_deck_{f}')
    return out


def painted_fasteners(fast):
    """fast's fasteners in two sets, (bare, painted): those forward of the bulkhead behind the
    flight deck's seats are painted over with the structure there (#30)."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from this module
    sets = (Fasteners(), Fasteners())
    for kind, places in fast.kinds.items():
        for place in places:
            sets[place[0].y > BULKHEAD_Y + LIGHT_FRAME[0] / 2].kinds[kind].append(place)
    return sets


def fastener_materials():
    """The rivets are duralumin, their heads a little brighter than the members for being driven;
    the bolts and nuts are cadmium-plated steel; the fairleads are fibre (#66)."""
    plated = fastener_material('cadmium plate', (0.66, 0.64, 0.58), 0.34)
    return {'rivets': fastener_material('rivet', (0.62, 0.62, 0.62), 0.36), 'bolts': plated, 'nuts': plated,
            'fibre': fastener_material('fibre', (0.07, 0.035, 0.025), 0.5, metallic=0.0)}


# Lights for the structure (#65): soft boxes that light only the structure, through light linking,
# so it can be judged as metal at B while the blueprint at A and B, and the lighting of everything
# else, stay as they are. A metal shows what it reflects, and the world's even grey gives it
# nothing to show. Placed round the aircraft where it stands at B and C; #33 owns the scene's
# lighting and may replace them. (name, size, position, aimed at, watts)
STRUCTURE_LIGHTS = [
    ('key', (14.0, 5.0), (-5.0, 5.0, 16.0), (0.0, -1.0, 2.4), 2200.0),  # high above B's side and ahead
    ('sky', (24.0, 8.0), (0.0, -1.0, 14.0), (0.0, -1.0, 2.4), 1000.0),  # overhead, for the tops
    ('rim', (10.0, 4.0), (9.0, -12.0, 8.0), (0.0, -1.0, 2.4), 1800.0),  # behind, from starboard
]


# The structure's lights that also light the flight deck (#30): the key and the sky, which reach it
# through its glazing. The rim, from behind, would reach it only through the cabin, whose skin is
# whole from C (#108), so it lights the structure alone.
DECK_LIT = ('key', 'sky')


def structure_lights(structure):
    """The structure's lights, each linked to light only the structure collection, except those
    in DECK_LIT, which light what is in the collection 'lit by the structure lights': the structure,
    and the flight deck once build_aircraft() adds it (#30). Returns that collection."""
    lit = bpy.data.collections.new('lit by the structure lights')  # not in the scene: a list for the links
    lit.children.link(structure)
    for name, (w, h), pos, at, watts in STRUCTURE_LIGHTS:
        light = bpy.data.lights.new(f'structure {name}', 'AREA')
        light.shape = 'RECTANGLE'
        light.size, light.size_y = w, h
        light.energy = watts
        o = bpy.data.objects.new(f'structure {name}', light)
        bpy.context.scene.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = look(Vector(pos), Vector(at)).to_euler()
        o.visible_camera = False
        o.light_linking.receiver_collection = lit if name in DECK_LIT else structure
    return lit


# The light on the instruments at C (#110): Robert asked for "an invisible light behind the seats
# to increase the visibility of the instruments" (issue #100, 2026-12-11). The panel faces aft and
# is lit only through the glazing ahead of it, so it is dark at C, darker still since the cabin
# closes behind the camera there (#108). The light is a small soft box just above and behind camera
# C, aimed at the board's middle, in the level airframe's frame under the attitude: at the eye every
# shadow falls behind the thing that casts it, so the wheels and columns throw none on the panel.
# Literally behind the seats, at the bulkhead, it would burn out the bulkhead and the door's posts
# beside it and throw the wheels' shadows on the panel (Claude's reading of the note's purpose). It
# lights the flight deck's parts alone (the systems group: the board and its hood and cheeks, the
# instruments, wheels, pedestal, pedals, seats and floor), not its skin, glazing or structure, so
# the roof and walls stay as the daylight leaves them but for what the lit parts throw back; and its
# beam (spread) takes in the panel and the wheels and little more. Nor does it light the panel's
# pale grey sheet round the board ('panel sheet', PANEL_LIGHT_SKIPS): lit, it stood out as a pale
# box brighter than the daylit frames beside it, between walls the light leaves dark, as a lamp
# lights a thing; left to the daylight it frames the lit board. It is unseen by the camera and by
# glossy rays, so it lights by diffuse light alone and no lamp is mirrored in the glass, bezels and
# hubs that face it.
# (position, aimed at, size, spread)
PANEL_LIGHT = (Vector((0.0, 1.76, 2.84)), Vector((0.0, 3.05, 2.426)), (0.40, 0.25), math.radians(70.0))
PANEL_LIGHT_SKIPS = ('panel sheet',)
# Its strength (Claude's call, #110): 0.15 W. Under the workshop's exposure the dials read from a
# tenth of a watt. At 0.25 W the pedestal's grey box was as bright as the daylit frames, and so
# was the panel's grey sheet before it was left out; at 0.15 W the dials, needles and placards
# read, the black board stays black and the pedestal stays below the frames.
PANEL_LIGHT_WATTS = 0.15


def panel_light(systems, att):
    """The light on the instruments at C (#110), hung from the attitude, lighting the objects in
    systems but for PANEL_LIGHT_SKIPS, which must all be built by then. Its energy is keyed by
    build_scene(). Returns the light object."""
    pos, at, (w, h), spread = PANEL_LIGHT
    light = bpy.data.lights.new('panel light', 'AREA')
    light.shape = 'RECTANGLE'
    light.size, light.size_y = w, h
    light.spread = spread
    light.energy = 0.0
    o = bpy.data.objects.new('panel light', light)
    bpy.context.scene.collection.objects.link(o)
    o.parent = att
    o.location = pos
    o.rotation_euler = look(pos, at).to_euler()
    o.visible_camera = False
    o.visible_glossy = False
    # The receivers are a collection of their own, outside the scene, holding the flight deck's
    # parts but the skipped ones.
    receivers = bpy.data.collections.new('panel light receivers')
    for part in systems.all_objects:
        if part.name not in PANEL_LIGHT_SKIPS:
            receivers.objects.link(part)
    o.light_linking.receiver_collection = receivers
    return o


# --- The flight deck's skin and glazing (#30) ------------------------------------------------------
# The flight deck is finished at C: its skin forward of the bulkhead behind the seats, the bulkhead
# and the forward bulkhead under the panel, and its glazing and frames, the skin and the glass in
# the skin's materials since #31 (plan, "The flight deck (#30)", "The skin (#31)"). They are in
# no build group, but fade in on the systems group's schedule, over the push in (FADES,
# build_scene(); Robert, 2026-12-07).

SKIN_THICK = 0.0015  # the flight deck's sheet
DOORWAY = (0.56, 2.72, 0.14)  # the bulkhead's doorway: width, its top's z (1.22 m above FLOOR_Z), corner radius
FIREWALL_Y = 3.22  # the forward bulkhead's aft face, where the rudder pedals' cross tubes bear (#30)
CABLE_HOLE = 0.035  # the holes in the bulkhead where the ailerons' cables pass forward to their pulleys
INSIDE_DRAWN = 0.001  # metres the finished skin lies inside the drawn fuselage
# The frames' sections, (width against the glazing or skin, depth inwards), fitted to the
# photograph.
HEADER_BEAM = 0.035  # the header's depth inwards from the panes; its depth up them is HEADER_DEPTH
POST = (CORNER_W, 0.050)  # the windscreen's centre and corner posts
WINDOW_FRAME = (0.040, 0.025)  # the windscreen's sill and the side windows' frames
LEDGE = (0.020, 0.065)  # the sill ledges: thickness, and width inboard from the wall
ROOF_MEMBER = (0.050, 0.012)  # the arch, the rails, the hatch's sides and the roof's back member: flat strips on the sheet
SPINE = (0.090, 0.012)  # the spine: a wide riveted strap on the sheet
POST_FOOT = 2.38  # the corner posts' foot, below the sill ledge, where the photograph's are bolted
LEDGE_FRONT = 3.02  # the sill ledges' forward end, beside the panel, where the hood's cheeks meet them
ARCH_TOWARDS = Vector((0.0, 2.40, 2.55))  # the arch's depth is towards the seats: its face carries the placards
PLACARDS = {'hatch_left': -0.15, 'hatch_right': 0.21}  # their middles across the arch (x), as the photograph's
# The canopy (#30, #76): the roof is the skin's own sheet, grey inside, with a window cut through
# it for each pane (roof_panes()), as the photograph has them: each outline, (x, y) in plan on the
# starboard side with the radius its corner is rounded to, cast from camera C onto the roof. The
# two forward panes between the header and the arch are rounded triangles, wide at the spine; aft
# of the arch, the hatch's two panes between the spine and the hatch's sides, and the outer panes
# between those and the rails, are rounded rectangles. The strips of sheet between the windows
# carry the header, the arch, the spine and the hatch's sides.
CANOPY_WINDOWS = {
    'forward': [((0.06, 2.995), 0.03), ((0.06, 3.47), 0.04), ((0.53, 3.08), 0.04), ((0.56, 2.86), 0.04)],
    'hatch': [((0.06, 2.895), 0.03), ((0.365, 2.865), 0.045), ((0.365, 2.66), 0.045), ((0.06, 2.66), 0.045)],
    'outer': [((0.435, 2.845), 0.045), ((0.555, 2.79), 0.04), ((0.555, 2.615), 0.04), ((0.435, 2.615), 0.04)],
}
CANOPY_RIVETS = (0.018, 0.045)  # the rows round the windows: in from each edge, and their pitch
# The windscreen's panes carry on outboard past the cab's sides, in their own planes, like wing
# mirrors (Robert, 2026-12-10, from NC8407's photographs, where they stand about 7 cm clear of the
# side once its widths are made this fuselage's): how far, along the pane.
OVERHANG = 0.075
# Down the centre post outside, an angle, a flange lying along each pane (Robert, 2026-12-10, from
# NC8407's photographs: not a flat strip across the panes): each flange's width along its pane, and
# its thickness.
CENTRE_ANGLE = (0.034, 0.006)
# The windscreen's frame outside, one plate each side round the whole pane, its overhang included
# (windscreen_frame()): the width of its upright at the overhang's outer edge, and its thickness.
# Its head is the header's depth and its sill the sill frame's width inside.
SURROUND = (0.030, 0.003)
# The post between the two side windows, the sliding one forward and the fixed one aft: its y, from
# NC8407's photographs (#76).
SIDE_POST_Y = 2.617


def clip_below(poly, z):
    """The polygon of (x, z) points cut off above z."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        if p[1] <= z:
            out.append(p)
        if (p[1] <= z) != (q[1] <= z):
            t = (z - p[1]) / (q[1] - p[1])
            out.append((lerp(p[0], q[0], t), z))
    return out


def sheet_with_holes(bm, outline, holes, y):
    """A flat sheet across the fuselage at y: the outline of (x, z) points, less the holes'."""
    edges = []
    for loop in (outline, *holes):
        vs = [bm.verts.new((x, y, z)) for x, z in loop]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges, normal=(0, 1, 0))


def doorway_outline(segments=6):
    """The bulkhead's doorway, (x, z) round from its foot on the floor at port: straight sides and
    a top with rounded corners."""
    from flight_deck.layout import FLOOR_Z
    w, top, r = DOORWAY
    pts = [(-w / 2, FLOOR_Z), (w / 2, FLOOR_Z)]
    for sign in (1, -1):
        cx = sign * (w / 2 - r)
        for i in range(segments + 1):
            a = math.pi / 2 * i / segments
            a = a if sign > 0 else math.pi / 2 + a
            pts.append((cx + r * math.cos(a), top - r + r * math.sin(a)))
    return pts


def flight_deck_skin(coll, parent, fast, faces, skin):
    """The flight deck's finished skin and glazing in coll: 'flight deck skin', the skin forward of
    the bulkhead (the skin package's skin.fuselage.forward_mesh(), #31) with the bulkhead and its
    doorway and the forward bulkhead (FIREWALL_Y) under the panel, both faces seen, inside the drawn
    fuselage so its lines are not hidden as it fades in, in a collection of its own, 'flight deck
    corrugated', which, unlike the rest of the corrugated skin, the lines layer keeps
    (line_layers()); 'flight deck glazing', the panes, in a collection of their own, 'flight deck
    glass', which the lines layer leaves out, so the glass hides no lines (#109); the frames
    (cockpit_frames()): 'flight deck header', 'flight deck posts' (the windscreen's corner posts and the side windows'), 'flight deck window frames' (the windscreen's sill and the side windows' heads and aft
    posts), 'flight deck sill ledges', 'flight deck roof frames' (the arch, the rails and the back
    member), 'flight deck spine' (the pull ring's), 'flight deck hatch frame', 'flight deck centre
    post', and outside the windscreen's surround; and the hatch's placards on the arch, their
    images read from the folder faces (the Deck's). The roof is the skin's, with its windows
    (roof_panes()), riveted round them inside (canopy_rivets()).
    The frames' rivets go to fast. The materials are copies of the flight deck's
    (materials.make()) and, for the skin and the glass, of the skin's (skin.mats, #31), faded on
    their own (build_scene()). Returns the objects."""
    from flight_deck import materials
    from flight_deck.layout import BULKHEAD_Y, PANEL_Z
    from skin import fuselage
    sources = materials.make()
    sources['deck_skin'], sources['glass'] = skin.mats['deck_skin'], skin.mats['glass']
    sources['frame_metal'] = skin.mats['frame_metal']
    mats = {}
    for key, m in sources.items():
        name = f'{m.name} (flight deck skin)'
        mats[key] = bpy.data.materials.get(name) or m.copy()
        mats[key].name = name
    out = []

    # The skin forward of the bulkhead, with the two bulkheads.
    me = fuselage.forward_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    y = BULKHEAD_Y + LIGHT_FRAME[0] / 2  # on the light frame's forward face
    ring, _ = inset_ring(y, SKIN_GAP / 2)
    holes = [doorway_outline()]
    for c, _axis in cable_route_points()['aileron_pulleys']:  # the ailerons' cables pass through
        r = aileron_riser(c)
        p = r.lerp(c, (y - r.y) / (c.y - r.y))
        holes.append([(p.x + CABLE_HOLE * math.cos(a), p.z + CABLE_HOLE * math.sin(a))
                      for a in (2 * math.pi * i / 12 for i in range(12))])
    sheet_with_holes(bm, [(p.x, p.z) for p in ring], holes, y)
    ring, _ = inset_ring(FIREWALL_Y, SKIN_GAP / 2)
    sheet_with_holes(bm, clip_below([(p.x, p.z) for p in ring], PANEL_Z), [], FIREWALL_Y)
    me = bpy.data.meshes.new('flight deck skin')
    fuselage.shade(bm)  # smooth, but for its sharp bends (#31)
    bm.to_mesh(me)
    bm.free()
    corrugated = collection('flight deck corrugated', coll)
    sheet = mesh_object('flight deck skin', me, corrugated, mats['deck_skin'], parent)
    thick = sheet.modifiers.new('sheet', 'SOLIDIFY')
    thick.thickness = SKIN_THICK
    thick.offset = -1.0  # inwards: the skin's normals face out
    out.append(sheet)

    # The panes fill the skin's glazed openings, but for the side windows, which stand open (the
    # camera leaves through one, #30), and the roof, whose panes are its windows'.
    ys, grid, ats = fuselage_grid()
    n = len(grid[0])
    bm = bmesh.new()

    def inside(i, j):
        p = grid[i][j % n]
        return p + (sum(grid[i], Vector()) / n - p).normalized() * INSIDE_DRAWN
    for i in range(len(ys) - 1):
        if ys[i + 1] < BULKHEAD_Y or ys[i] > WINDSCREEN_SILL[0]:
            continue
        ym = (ys[i] + ys[i + 1]) / 2
        side = (ats[i]['sill starboard'], ats[i]['head port']) if ym < POSTS[0] else ()
        for j in range(n):
            if skin_open(j, ym, ats[i]) and j not in side and not roof_face(j, ym, ats[i]):
                bm.faces.new([bm.verts.new(inside(a, b)) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))])
    # The roof's panes, in its windows, in the middle of the sheet's thickness.
    points, _, panes = roof_panes()
    sunk = Vector((0.0, 0.0, INSIDE_DRAWN + SKIN_THICK / 2))
    for tri in panes:
        bm.faces.new([bm.verts.new(points[k] - sunk) for k in tri])
    # The panes' overhang past the cab's sides.
    ear = windscreen_overhang()
    bm.faces.new([bm.verts.new(p) for p in ear])
    bm.faces.new([bm.verts.new(Vector((-p.x, p.y, p.z))) for p in reversed(ear)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    me = bpy.data.meshes.new('flight deck glazing')
    bm.to_mesh(me)
    bm.free()
    out.append(mesh_object('flight deck glazing', me, collection('flight deck glass', coll), mats['glass'], parent))

    # The frames, as the photograph has them (cockpit_frames()), inside the glazing and the skin,
    # painted grey, and riveted.
    grey = mats['grey_paint']
    lines = cockpit_frames()
    spec = [  # (object, lines, profile, bend, rivets: (offsets across on the inner face, or places as Rows takes them; pitch))
        ('flight deck header', 'header', box_section(HEADER_DEPTH, HEADER_BEAM), 0.01, ((-0.024, 0.024), RIVET_PITCH)),
        ('flight deck posts', 'posts', box_section(*POST), 0.01, ((0.0,), RIVET_PITCH)),
        ('flight deck window frames', 'windows', box_section(*WINDOW_FRAME), 0.01, None),
        # Riveted down through its top (and its underside: the two sides' are mirrored), not on a
        # row a centimetre clear of its inboard edge, which floated in the side windows (#76).
        ('flight deck sill ledges', 'ledges', box_section(*LEDGE), 0.01,
         (((LEDGE[0] / 2, 0.045, 1, 0), (-LEDGE[0] / 2, 0.045, -1, 0)), 0.08)),
        ('flight deck roof frames', 'roof', box_section(*ROOF_MEMBER), 0.02, ((0.0,), RIVET_PITCH)),
        ('flight deck spine', 'spine', box_section(*SPINE), 0.01, ((-0.03, 0.03), RIVET_PITCH)),
        ('flight deck hatch frame', 'hatch', box_section(*ROOF_MEMBER), 0.05, ((0.0,), RIVET_PITCH)),
    ]
    metal = mats['frame_metal']
    bm = bmesh.new()
    pane_out = -windscreen_inwards()[0]
    for sign in (1, -1):
        for quad in windscreen_frame():
            f = bm.faces.new([bm.verts.new(Vector((sign * p.x, p.y, p.z))) for p in quad])
            f.normal_update()
            if f.normal.dot(Vector((sign * pane_out.x, pane_out.y, pane_out.z))) < 0:
                f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    fuselage.shade(bm)  # smooth across its mitres: the panes are a few millimetres off flat
    me = bpy.data.meshes.new('flight deck windscreen surround')
    bm.to_mesh(me)
    bm.free()
    frame = mesh_object('flight deck windscreen surround', me, coll, metal, parent)
    plate = frame.modifiers.new('plate', 'SOLIDIFY')
    plate.thickness, plate.offset = SURROUND[1], -1.0  # inwards, onto the glass: its normals face out
    out.append(frame)
    out.append(members('flight deck windscreen surround centre', lines['surround centre'],
                       centre_angle(), coll, metal, parent, extend=0.003))
    out.append(members('flight deck centre post', lines['centre post'], centre_post(), coll, grey, parent, bend=0.01,
                       rivets=Rows(fast, [(0.0, POST[1], 0, 1)], pitch=RIVET_PITCH, size=SMALL_RIVET)))
    for name, key, profile, bend, rivets in spec:
        depth = profile[2][1]
        places = [u if isinstance(u, tuple) else (u, depth, 0, 1) for u in rivets[0]] if rivets else None
        rows = Rows(fast, places, pitch=rivets[1], size=SMALL_RIVET) if rivets else None
        out.append(members(name, lines[key], profile, coll, grey, parent, bend=bend, rivets=rows))

    # The canopy's windows are riveted round, inside.
    canopy_rivets(fast)

    # The hatch's placards, on the arch's face towards the seats, either side of the spine, where
    # the photograph's lettering is: each a flat plate along the arch's chord there.
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flight_deck', 'instruments.json')) as fh:
        placards = {p['id']: p for p in json.load(fh)['placards']}
    for pid, x in PLACARDS.items():
        pl = placards[pid]
        w, h = pl['w'], pl['h']
        a, b = (arch_point(x + d) for d in (-w / 2, w / 2))
        along = (b - a).normalized()
        c = (a + b) / 2
        face = (ARCH_TOWARDS - c)
        face = (face - along * face.dot(along)).normalized()  # the member's depth, towards the seats
        c += face * (ROOF_MEMBER[1] + 0.0015)
        up = along.cross(face).normalized()  # across the face: the text's top
        if up.y > 0:
            up.negate()  # read from the seats, looking forward and up: the text's foot forward
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('UVMap')
        corners = [(c + along * (u - 0.5) * w + up * (v - 0.5) * h, (u, v))
                   for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
        f = bm.faces.new([bm.verts.new(co) for co, _ in corners])
        for loop, (_, t) in zip(f.loops, corners):
            loop[uv].uv = t
        me = bpy.data.meshes.new(pid)
        bm.to_mesh(me)
        bm.free()
        out.append(mesh_object(pid, me, coll, placard_material(pid, os.path.join(faces, f'{pid}.png'), mats), parent))
    return out


def canopy_windows():
    """The canopy's windows (CANOPY_WINDOWS) as rounded outlines in plan, (x, y), both sides."""
    out = []
    for corners in CANOPY_WINDOWS.values():
        pts = rounded(corners, arc=8)
        out.append(pts)
        out.append([Vector((-p.x, p.y)) for p in reversed(pts)])
    return out


ROOF_TREE = None  # roof_height()'s, made when first needed


def roof_height(x, y):
    """The height of the roof's sheet at (x, y) as built, on the skin's facets (roof_panes())."""
    global ROOF_TREE
    if ROOF_TREE is None:
        from mathutils.bvhtree import BVHTree
        points, sheet, panes = roof_panes()
        ROOF_TREE = BVHTree.FromPolygons(points, sheet + panes)
    hit = ROOF_TREE.ray_cast(Vector((x, y, 10.0)), Vector((0.0, 0.0, -1.0)))[0]
    return hit.z if hit else roof_z(x, y)


def under_roof(x, y, towards, along, width, clear=None):
    """The point under the roof at (x, y) for the middle of the outer face of a member width wide
    that runs along `along` with its depth towards the point `towards`: low enough that the face,
    edge to edge, is clear (FRAME_INSET, else `clear`) under the sheet as built, however it tilts
    to the roof and however the roof curves across it (#76)."""
    clear = FRAME_INSET if clear is None else clear
    p = Vector((x, y, roof_height(x, y)))
    across = along.cross(towards - p).normalized() * width / 2
    proud = max((p + across * k).z - roof_height(p.x + across.x * k, p.y + across.y * k) for k in (-1, -0.5, 0, 0.5, 1))
    return p - Vector((0.0, 0.0, proud + clear))


def canopy_rivets(fast):
    """The rows of rivets round the canopy's windows (canopy_windows()), on the roof's inner face,
    CANOPY_RIVETS[0] out from each window's edge."""
    inset, pitch = CANOPY_RIVETS
    under = INSIDE_DRAWN + SKIN_THICK
    for loop in canopy_windows():
        centre = sum(loop, Vector((0.0, 0.0))) / len(loop)
        pts = [p + (p - centre).normalized() * inset for p in loop]  # out from the window, onto the sheet
        n = len(pts)
        seg = [(pts[(j + 1) % n] - pts[j]).length for j in range(n)]
        length = sum(seg)
        count = max(3, round(length / pitch))
        acc, i = 0.0, 0
        for c in range(count):
            want = length * c / count
            while acc + seg[i] < want:
                acc += seg[i]
                i = (i + 1) % n
            p = pts[i].lerp(pts[(i + 1) % n], (want - acc) / max(seg[i], 1e-9))
            e = 0.01
            dzdx = (roof_height(p.x + e, p.y) - roof_height(p.x - e, p.y)) / (2 * e)
            dzdy = (roof_height(p.x, p.y + e) - roof_height(p.x, p.y - e)) / (2 * e)
            fast.rivet(Vector((p.x, p.y, roof_height(p.x, p.y) - under)), Vector((dzdx, dzdy, -1.0)), SMALL_RIVET)


def centre_angle():
    """The section of the angle down the windscreen's centre post, outside (CENTRE_ANGLE), for
    members(): u to starboard and v aft from the panes' crease, a flange along each pane, half its
    thickness proud of the glass."""
    normal, centre_in = windscreen_inwards()
    w, t = CENTRE_ANGLE
    nx, c = normal.x, normal.dot(centre_in)  # the starboard pane's normal, inwards, in the section
    tip_out = (w * c - t / 2 * nx, -w * nx - t / 2 * c)
    tip_in = (w * c + t / 2 * nx, -w * nx + t / 2 * c)
    return [(0.0, -t / 2 / c), tip_out, tip_in, (0.0, t / 2 / c), (-tip_in[0], tip_in[1]), (-tip_out[0], tip_out[1])]


def centre_post():
    """The centre post's section, for members(): POST's box, its forward face folded back along
    each pane, so the post stands in the panes' crease and not through them (#76)."""
    normal, centre_in = windscreen_inwards()
    half, deep = POST[0] / 2, POST[1]
    back = half * -normal.x / normal.dot(centre_in)  # how far aft a pane is, half out along the post's face
    return [(0.0, 0.0), (half, back), (half, deep), (-half, deep), (-half, back)]


def arch_point(x):
    """The point on the arch's line at x: the middle of the member's outer face, which faces the
    seats (ARCH_TOWARDS) and so tilts to the roof, under it (under_roof())."""
    e = 0.01
    along = Vector((2 * e, arch_y(abs(x + e)) - arch_y(abs(x - e)), 0.0))
    return under_roof(x, arch_y(abs(x)), ARCH_TOWARDS, along, ROOF_MEMBER[0])


FRAME_INSET = SKIN_THICK + INSIDE_DRAWN + 0.001  # the frames' outer faces, inside the glazing and the skin


def windscreen_inwards():
    """The starboard pane's normal, inwards (aft and inboard), and the centre post's, between the
    panes, aft."""
    foot, head = windscreen_line('foot'), windscreen_line('head')
    normal = (foot(1) - foot(0)).cross(head(0) - foot(0)).normalized()
    if normal.y > 0:
        normal.negate()
    return normal, Vector((0, normal.y, normal.z)).normalized()


def windscreen_overhang():
    """The starboard pane's overhang past the cab's side (OVERHANG), in the pane's plane: its
    corners from the pane's foot at the corner post out along the foot, up the outer edge and back
    along the head to the pane's head at the post."""
    foot, head = windscreen_line('foot'), windscreen_line('head')
    out = (foot(1) - foot(0)).normalized() * OVERHANG
    out_head = (head(1) - head(0)).normalized() * OVERHANG
    return [foot(1), foot(1) + out, head(1) + out_head, head(1)]


def windscreen_frame():
    """The windscreen's frame outside, on the starboard pane, as three quads that share their
    mitred corners, so it is one piece (Robert, 2026-12-10: the panes' overhangs are part of the
    windscreen, not windows of their own; the top of its frame is one piece of metal, not broken
    at the fuselage's edge; and nor is the rest of it): its sill along the pane's foot and its
    head over the header, each from the centre post's angle out past the corner post to the
    overhang's end, and the upright down the overhang's outer edge between them. The quads'
    points are on its outer face, its thickness (SURROUND[1]) and a hair clear of the glass."""
    foot, head, top = (windscreen_line(k) for k in ('foot', 'head', 'top'))
    normal, _ = windscreen_inwards()

    def ends(line):
        along = (line(1) - line(0)).normalized()
        return line(0) + along * CENTRE_ANGLE[0], line(1) + along * OVERHANG, along
    f_in, f_out, f_along = ends(foot)
    h_in, h_out, h_along = ends(head)
    t_in, t_out, _ = ends(top)
    up0, up1 = (head(0) - foot(0)).normalized(), (head(1) - foot(1)).normalized()
    sill, upright = WINDOW_FRAME[0], SURROUND[0]
    a, b = f_in + up0 * sill, f_out - f_along * upright + up1 * sill
    c = h_out - h_along * upright
    lift = -normal * (SURROUND[1] + 0.0005)
    return [[p + lift for p in quad] for quad in ((f_in, f_out, b, a), (f_out, t_out, c, b), (t_out, t_in, h_in, c))]


def spine_line():
    """The spine's underside along the roof's middle, from behind the header to the arch and on
    aft, as the hatch's middle bar, to its aft edge: points on it."""
    # It starts where the roof, a point at the centre post, is as wide as it is (#76): further
    # forward its edges would stand out through the header's skin.
    top = windscreen_line('top')
    y0 = top(SPINE[0] / top(1).x).y
    ys = (y0, (y0 + arch_y(0)) / 2, arch_y(0), HATCH[0])
    return [Vector((0, y, roof_z(0, y) - FRAME_INSET - SPINE[1])) for y in ys]


def cockpit_frames():
    """The flight deck's frames (#30) as member lines for members(), (a, b, towards) with a on the
    member's outer face, against the glazing or the skin, and its depth towards `towards`: by
    group, 'header', 'posts', 'windows' (the windscreen's sill, the side windows' heads and aft
    posts), 'ledges' (the sill ledges), 'roof' (the arch, the rails and the back member), 'spine',
    'hatch' (its sides and aft member), 'centre post' (the windscreen's, with its own section,
    centre_post()), and outside 'surround centre'. The starboard
    side's are built and mirrored."""
    inset = FRAME_INSET
    foot, head = windscreen_line('foot'), windscreen_line('head')
    normal, centre_in = windscreen_inwards()
    up0, up1 = (head(0) - foot(0)).normalized(), (head(1) - foot(1)).normalized()
    out = {k: [] for k in ('header', 'posts', 'centre post', 'windows', 'ledges', 'roof', 'spine', 'hatch',
                           'surround centre')}

    def mirror(p):
        return Vector((-p.x, p.y, p.z))

    def wall(y, z, deeper=0.0):
        """A point on the starboard wall's inner face at (y, z), deeper further in."""
        return Vector((wall_x(y, z) - inset - deeper, y, z))

    def inboard(p):
        return Vector((0, p.y, p.z))

    def span(y0, y1, step=0.06):
        """The ys from y0 to y1, at most step apart: a member along the wall or the roof bends
        with it, where a straight one would cut through the skin."""
        n = max(1, round(abs(y1 - y0) / step))
        return [y0 + (y1 - y0) * k / n for k in range(n + 1)]

    def run(key, pts, towards):
        """Lines along the points, each with its depth towards towards(point)."""
        for p, q in zip(pts, pts[1:]):
            out[key].append((p, q, towards((p + q) / 2)))

    # The header: a deep beam along the panes' head, its depth up the panes' plane, from the centre
    # post out to the corner posts.
    a = head(0) + up0 * HEADER_DEPTH / 2 + normal * inset
    b = head(1) + up1 * HEADER_DEPTH / 2 + normal * inset
    run('header', [a, b], lambda p: p + normal)
    # The centre post, at the panes' crease, carrying the compass, and the corner posts on the
    # walls, from their foot below the sill ledge up into the header.
    run('centre post', [foot(0) + centre_in * inset, head(0) + up0 * HEADER_DEPTH + centre_in * inset], lambda p: p + centre_in)
    zs = (POST_FOOT, (SIDE_WINDOW[1] + CORNER_Z[1]) / 2, CORNER_Z[1] + HEADER_DEPTH / 2)

    def narrowest(y, z, w):
        """wall(y, z), inside the wall's narrowest place across a member w wide along the fuselage."""
        return Vector((min(wall(y + k * w / 2, z).x for k in (-1, 0, 1)), y, z))
    run('posts', [narrowest(CORNER_Y, z, POST[0]) for z in zs], inboard)
    # The windscreen's sill along the nose deck and its head under the header, the side windows'
    # heads and aft posts.
    run('windows', [foot(0) + up0 * WINDOW_FRAME[0] / 2 + normal * inset,
                    foot(1) + up1 * WINDOW_FRAME[0] / 2 + normal * inset], lambda p: p + normal)
    run('windows', [head(0) - up0 * WINDOW_FRAME[0] / 4 + normal * (inset + HEADER_BEAM / 2),
                    head(1) - up1 * WINDOW_FRAME[0] / 4 + normal * (inset + HEADER_BEAM / 2)], lambda p: p + normal)
    # The side windows' head stands above their opening, its foot level with the opening's head:
    # across it, it showed from outside as a bare strip under the band (Robert, 2026-12-10).
    aft = SIDE_WINDOW[0]
    over = SIDE_WINDOW[2] + WINDOW_FRAME[0] / 2
    run('windows', [wall(y, over) for y in span(POSTS[0], aft)], inboard)
    run('windows', [wall(aft, z) for z in (SIDE_WINDOW[1], over)], inboard)
    # The sill ledge: flat, along the wall at the side windows' sill, its top level with it, from
    # the windows' aft end forward past the corner post to the panel's side.
    z = SIDE_WINDOW[1] - LEDGE[0] / 2
    run('ledges', [wall(y, z) for y in span(aft, POSTS[0]) + [POSTS[1]] + span(POSTS[1], LEDGE_FRONT)[1:]], inboard)
    # The roof: the arch, from the header at one corner post over to the other, its depth towards
    # the seats; the rails along the side windows' head from the corner posts aft; and the member
    # across at the wing's leading edge, where the glazing ends.
    # The arch ends at the rails (#76): nearer the eave the roof turns down too steeply for it.
    reach = RAIL_SHARE * roof_eave(arch_y(RAIL[0]))[0] - ROOF_MEMBER[0] / 2
    xs = [-reach + 2 * reach * k / 14 for k in range(15)]
    run('roof', [arch_point(x) for x in xs], lambda p: ARCH_TOWARDS)
    roof_in = lambda p: Vector((0, p.y, 2.45))  # noqa: E731  down and in, from the roof
    fore, across_ = Vector((0.0, 1.0, 0.0)), Vector((1.0, 0.0, 0.0))

    def under(x, y, along, width=ROOF_MEMBER[0]):
        return under_roof(x, y, roof_in(Vector((x, y, 0.0))), along, width)
    for sign in (1, -1):
        rail = []
        for y in span(min(arch_y(RAIL[0]), CORNER_Y), ROOF_AFT):
            x = roof_edge(y)[0] - ROOF_MEMBER[0] / 2  # the member's outer edge on the rail's line
            rail.append(under(sign * x, y, fore))
        run('roof', rail, roof_in)
    run('roof', [under(x, ROOF_AFT, across_) for x in xs[1:-1]], roof_in)
    # The spine along the roof's middle, from the header's aft face to the arch, and on aft as the
    # hatch's middle bar to its aft edge.
    run('spine', [p + Vector((0, 0, SPINE[1])) for p in spine_line()], roof_in)
    # The hatch: its sides, running aft from the arch, and its aft member across, the corners
    # rounded as the photograph's panes are.
    hx = HATCH[1]
    hatch = [under(hx, y, fore) for y in span(arch_y(hx), HATCH[0])]
    hatch += [under(x, HATCH[0], across_) for x in (hx * 0.5, 0.0, -hx * 0.5)]
    hatch += [under(-hx, y, fore) for y in span(HATCH[0], arch_y(hx))]
    run('hatch', hatch, roof_in)
    # The post between the two side windows, from sill to head.
    run('posts', [wall(SIDE_POST_Y, z) for z in (SIDE_WINDOW[1], (SIDE_WINDOW[1] + SIDE_WINDOW[2]) / 2, SIDE_WINDOW[2])], inboard)
    # The angle down the centre post, outside, from the nose deck to the header's top, a flange
    # along each pane (centre_angle()); the rest of the windscreen's frame outside is
    # windscreen_frame().
    run('surround centre', [foot(0), head(0) + up0 * HEADER_DEPTH], lambda p: p + centre_in)

    for key in ('header', 'posts', 'windows', 'ledges'):
        out[key] += [tuple(mirror(Vector(q)) for q in line) for line in out[key]]
    return out


def placard_material(pid, path, mats):
    """A placard's paint: its printed face (renders/faces) if it has been drawn, else plain black."""
    if not os.path.exists(path):
        return mats['black_paint']
    m = bpy.data.materials.new(f'placard {pid}')
    nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path, check_existing=True)
    bsdf = nt.nodes['Principled BSDF']
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.5
    return m


def build_aircraft(deck_parts=None, split=True, need_faces=True, skin_parts=None, engine_parts=None):
    """The aircraft, its parts sorted into build groups (BUILD): each group's collection holds the
    parts built at its stop, and LINES[group] the parts drawn in lines until then. deck_parts limits
    the flight deck to those of its components, for its preview; None builds them all. need_faces
    makes a missing set of instrument faces an error (flight_deck.Deck); the preview builds without.
    skin_parts likewise limits the skin's parts (skin.PARTS), and engine_parts the engines' parts
    (engines.PARTS), for their previews.

    The skin (#31) is corrugated, built by the skin package in 'corrugated skin' and its rivets in
    'skin fasteners', both in the skin group and in no drawing. The drawing keeps today's smooth
    skins as stand-ins, pushed out past the corrugation's crests (skin.common.standin()), with
    clear faces, in 'skin stand-ins' under 'lines' and in their lines only, named as the skins
    were ('fuselage', 'wing', the ailerons', the tail's, and the wing-root fairing's, 'wing
    fairing'), so the safe box and check_split() find them. The body (#108: the fuselage, its door
    and windows, the fairing and the tail) is built at C, not D: its objects and its rivets
    ('skin_body_rivets') have materials of their own, owned by 'body', and its stand-ins are drawn
    by LINES['body']. The last element returned holds its objects.

    The flight deck's finished skin and glazing (#30) are in a collection of their own, 'flight
    deck skin', outside the build groups, and fade in with the systems (build_scene()). The drawn
    fuselage is split where they begin: its forward piece is drawn by line sets of its own,
    LINES['flight deck skin'], which fade out as they fade in. split=False leaves the fuselage
    whole and builds no finished skin, for check_split(). Also returns (the finished objects, the
    forward piece, the body's objects).

    The engines, propellers and main gear (#32) are built by the engines package: the nacelles,
    gear, nose bay and engine mounts in 'engine airframe', in the skin group and drawn by their own
    edges, and each engine with its propeller in 'engine detail', in the engines group and in no
    drawing, drawn by its stand-ins in 'engine stand-ins' under 'lines'. Returns the engines
    (engines.Unit) by name in place of the blockout's parts."""
    coll = collection('aircraft')
    groups = {g: collection(g, coll) for g in BUILD}
    drawn = collection('lines')
    lines = {g: collection(f'{g} lines', drawn) for g in BUILD}
    tyre = material('tyre', (0.05, 0.05, 0.05))
    mark = outside_only(material('marking area', (0.30, 0.34, 0.42)))
    # The faces of the engines' and the skin's stand-ins (#31, #32): never seen, only their lines.
    clear = bpy.data.materials.new('drawn')
    clear.node_tree.nodes.remove(clear.node_tree.nodes['Principled BSDF'])
    clear.node_tree.links.new(clear.node_tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],
                              clear.node_tree.nodes['Material Output'].inputs['Surface'])

    def part(o, group, drawn_too=True):
        """Puts o in its build group, and in that group's lines unless drawn_too is False."""
        if drawn_too:
            lines[group].objects.link(o)
        return o

    root = bpy.data.objects.new('aircraft', None)  # moves only in the takeoff
    coll.objects.link(root)
    att = bpy.data.objects.new('attitude', None)  # sits the level airframe nose-up on its wheels
    coll.objects.link(att)
    att.parent = root
    att.matrix_basis = (Matrix.Translation((0, WHEEL_Y, WHEEL_R)) @ Matrix.Rotation(PITCH, 4, 'X')
                        @ Matrix.Translation((0, -WHEEL_Y, -WHEEL_R)))

    skin = groups['skin']
    # The drawing's stand-ins for the skin (#31): the smooth skins, made in a collection of their
    # own and replaced by their stand-ins, which take their names. The wing sits on the cabin roof,
    # its leading edge above and behind the flight deck's roof.
    import skin as skin_package  # here, not at the top: its modules import from this one
    from skin import common, wing as skin_wing
    smooth = collection('smooth skin')
    # The body's stand-ins are drawn by line sets of their own, which fade out as it is built, at C
    # (#108); the wing's by the skin's.
    lines['body'] = collection('body lines', drawn)
    pieces = [(mesh_object('fuselage', fuselage_mesh('aft' if split else 'all'), smooth, None, att), 'body')]
    if split:
        lines['flight deck skin'] = collection('flight deck skin lines', drawn)
        ahead = mesh_object('fuselage forward', fuselage_mesh('forward'), smooth, None, att)
        pieces.append((ahead, 'flight deck skin'))
    pieces += [(o, 'skin') for o in (wing_mesh(smooth, None, att), *aileron_meshes(smooth, None, att))]
    pieces += [(o, 'body') for o in tail_meshes(smooth, None, att)]
    pieces.append((mesh_object('wing fairing', skin_wing.fairing_mesh(), smooth, None, att), 'body'))
    standins = collection('skin stand-ins', drawn)
    forward = None
    for o, drawing in pieces:
        name, me = o.name, o.data
        o.name = f'{name} (smooth)'
        s = common.standin(o, name)
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
        s.data.materials.clear()
        s.data.materials.append(clear)
        standins.objects.link(s)
        lines[drawing].objects.link(s)
        if name == 'fuselage forward':
            forward = s
    bpy.data.collections.remove(smooth)
    # The corrugated skin, built at D but for the body, at C (#108), and its rivets, which the lines
    # layer leaves out.
    corrugated = skin_package.Skin(collection('corrugated skin', skin), att,
                                   collection('flight deck skin', coll) if split else None, need_faces)
    skin_package.build(corrugated, skin_parts)

    # The structure inside the skin, built at B (#13): rendered material from B on, and in no
    # drawing, so it is not drawn at A (plan, "Airframe (#29)").
    frame = structure_material()
    fast = Fasteners()  # the rivets and bolts, gathered as the structure is built (#66)
    for build in (fuselage_structure, wing_structure):
        build(groups['structure'], frame, att, fast)
    tail_structure(groups['structure'], frame, att)
    # The tail's mounting (#68). Its struts and wires are outside the skin but are structure,
    # in no drawing like the rest of it.
    tail_mounting(groups['structure'], frame, att)
    finishes = fastener_materials()
    brackets(groups['structure'], frame, finishes['fibre'], fast, att)
    # The fasteners in a collection of their own, which the lines layer leaves out (#71); those
    # forward of the flight deck's bulkhead painted over with the structure there (#30).
    fasteners = collection('fasteners', groups['structure'])
    bare, painted = painted_fasteners(fast)
    fastener_objects(bare, fasteners, finishes, att)
    paint = fastener_material('painted rivet', deck_paint(), PAINT_ROUGH, metallic=0.0)
    fastener_objects(painted, fasteners, dict.fromkeys(('rivets', 'bolts', 'nuts'), paint), att, 'structure_painted')
    skin_fasteners = collection('skin fasteners', skin)
    fastener_objects(corrugated.fast, skin_fasteners, finishes, att, 'skin')
    # The body's rivets, built with it at C (#108), and the wing's at D.
    body = corrugated.body + fastener_objects(corrugated.body_fast, skin_fasteners, finishes, att, 'skin_body')
    lit = structure_lights(groups['structure'])

    # The engines, propellers and main gear (#32), from blender/engines/: the airframe (the
    # nacelles, gear, nose bay and mounts) built at D with the skin, each engine with its propeller
    # hidden until the move from D to E, when it slides down onto its mount.
    import engines as engines_package  # here, not at the top: its modules import from this one
    eng = engines_package.Engines(collection('engine airframe', skin), lines['skin'],
                                  collection('engine detail', groups['engines']),
                                  collection('engine stand-ins', drawn), lines['engines'], att)
    engines_package.build(eng, engine_parts)
    engine_fasteners = collection('engine fasteners', skin)
    fastener_objects(eng.fast, engine_fasteners, finishes, att, 'engines')
    # The knuckles' bolts, which stay on the ground with the gear's anchor in the loops.
    fastener_objects(eng.anchored, engine_fasteners, finishes, eng.anchor or att, 'gear')

    # The tailwheel, a blockout shape, built with the skin at D (Robert, 2026-12-07). It touches the
    # ground once the airframe is pitched up (PITCH).
    tail_y, tail_z, tail_r = TAILWHEEL
    part(cylinder('tailwheel', tail_r, 0.12, skin, tyre, att, axis='X'), 'skin').location = (0, tail_y, tail_z)

    # The flight deck (#30): its components, from blender/flight_deck/, built at C. Its screws and
    # bolts are fasteners of its own, built at C with it, not with the structure at B.
    import flight_deck  # here, not at the top: its modules import from this one
    deck = flight_deck.Deck(groups['systems'], lines['systems'], att, Fasteners(), need_faces)
    flight_deck.build(deck, deck_parts)
    finished = flight_deck_skin(corrugated.deck_coll, att, deck.fast, deck.faces, corrugated) if split else []
    if split:  # the flight deck's corrugated sheet's rivets (#31), on its schedule, not the skin's
        for p, facing, size in corrugated.deck_fast.kinds['rivets']:
            deck.fast.rivet(p, facing, size)  # one rivet where the deck's own already has one
    deck_fasteners(deck.fast, collection('flight deck fasteners', groups['systems']),
                   list(groups['systems'].all_objects) + finished, att)
    # The flight deck is lit through its glazing by the scene's light, which alone leaves it dim
    # at C, so the structure's lights (#65) light it too (plan, "The flight deck (#30)"); they go
    # over the move from C to D, as the skin is built. #33 owns the lighting and may replace them.
    lit.children.link(groups['systems'])
    if split:
        lit.children.link(bpy.data.collections['flight deck skin'])
    # The light on the instruments at C (#110) lights the flight deck's parts alone, but the
    # panel's grey sheet: not its skin and glazing, the structure, the body, the engines or the
    # workshop.
    panel_light(groups['systems'], att)

    # Where the mark is painted on the nose, on the port side (#34): a sheet just off the side over
    # its box (skin.materials.mark_box()), facing out to port, so it is clear from inside like the
    # skin. The mark itself is paint in the skin's material; this does not render, and is here so
    # D's safe-box report frames the mark (plan, "The mark (#34)").
    from skin import materials as skin_materials
    yc, zc, mw, mh = skin_materials.mark_box()
    bm = bmesh.new()
    nu, nv = 8, 2
    grid = [[bm.verts.new(fuselage_side(lerp(yc - mw / 2, yc + mw / 2, i / nu), lerp(zc - mh / 2, zc + mh / 2, j / nv))
                          - Vector((0.004, 0, 0)))
             for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('nose mark')
    bm.to_mesh(me)
    bm.free()
    if me.polygons[0].normal.x > 0:  # face out to port
        me.flip_normals()
    mesh_object('nose mark', me, skin, mark, att).hide_render = True

    # The body's materials are copies of its own, '<name> (body)', so it fades on its own schedule
    # (#108): buildable() gives them their 'built' with the rest of the skin group's, and they are
    # then the body's.
    copies = {}
    for o in body:
        for slot in o.material_slots:
            if slot.material is not None:
                m = slot.material
                if m.name not in copies:
                    copies[m.name] = m.copy()
                    copies[m.name].name = f'{m.name} (body)'
                slot.link = 'OBJECT'
                slot.material = copies[m.name]
    owners = buildable(groups)
    owners.update({m.name: 'body' for m in copies.values()})
    # A fastener object's instances take the material its geometry nodes set, not its slot's
    # (fastener_objects()), so the copy in the slot would leave its rivets on the material they
    # were made with, built from B. The skin's rivets, the body's and the wing's, are set to their
    # slots' copies, so they fade in with their skins (#108).
    for o in skin_fasteners.objects:
        for mod in o.modifiers:
            if mod.type == 'NODES':
                for node in mod.node_group.nodes:
                    if node.bl_idname == 'GeometryNodeSetMaterial':
                        node.inputs['Material'].default_value = o.material_slots[0].material
    return coll, root, att, eng.units, groups, lines, owners, (finished, forward, body)


def build_surroundings(sc):
    """The surroundings (#33): the workshop, the apron with the hangar (#80) and the runway with its
    painted address, built by the surroundings package (blender/surroundings/), and the multiple-scattering sky
    in the world beside A and B's grey. They are in no drawing, so the lines layer leaves them out. Returns
    {name: surroundings.Place}."""
    import surroundings  # here, not at the top: its modules import from this one
    places = surroundings.build()
    surroundings.sky(sc.world)
    sc.view_layers['lines'].layer_collection.children['surroundings'].exclude = True
    return places


# --- Cameras ---------------------------------------------------------------------------------------

# Depth of field (#118): the camera's focus and aperture, keyed on every frame (build_scene()). At
# C, D and E it focuses on the stop's subject (the instrument panel, the mark on the nose, the three
# engines with their propellers: the safe box's subjects), at the depth where the subject's nearest
# and farthest points blur alike (focus_point()), with these f-numbers. They are far faster than any
# real lens of these focal lengths, since at these distances a photographic f/2.8 blurs the workshop
# and the hangar by under 2 px of a 1280 px frame, which does not read. Claude picked them from
# stills and Robert approved them (the plan, "Depth of field (#118)"): one number each to nudge. One
# f-number at every stop (#142; Robert, 2026-12-14: E's was f/0.8, and its hangar so soft that the
# aircraft looked separate from it). A point at infinity blurs by 4.9 px of a 1280 px frame at C,
# 5.1 at D and 3.7 at E, which stands farther from its subject. D's is held to f/1.2, not opened to
# f/1.0, since the near wing, nacelle and wheel stand nearer the lens than the mark, and blur more
# than the room behind it: wider, the aircraft begins to look like a model. None at A and B, which
# are orthographic drawings, nor at F, the takeoff or the return, where nothing is far enough from
# the aircraft to separate from it.
DOF = {'systems': 1.2, 'skin': 1.2, 'engines': 1.2}
# Where a move goes from a stop without depth of field to one with it, or back: the share of the
# move over which it comes up or goes, easing. On the push in it comes up over the last 30%, as the
# workshop fades in round the flight deck, so the cut after B and the drawn approach are as they
# were; on the move from E to F it goes over the first half, as the camera rises clear of the
# apron. Between two stops that have it, the aperture and the focus move with the camera over the
# whole move (build_scene()).
DOF_RAMPS = {'structure-systems': (0.7, 1.0), 'engines-complete': (0.0, 0.5)}
# The lens's own softness (#142; Robert, 2026-12-14): a lens as fast as DOF's is not pixel-sharp
# even where it is focused. At E the engines and their propellers lie within 0.6 px of the focus at
# f/0.8 (0.4 px at f/1.2), so they rendered razor-sharp against the soft hangar and read as cut out
# of the scene. A Gaussian of this spread, as a share of the frame's width, softens the whole render
# a little, before the drawn lines are laid over it, so they stay sharp (line_layers(), go_to()).
# E's is 1.5 px of a 2560 px frame, chosen by Robert from stills of the sweep's master softened by
# 0.7, 1.0 and 1.5 px and by 1.0 px with a glow. Blurring the shake in E's loop, and a fast buzz of
# the engines on their mounts, blurred, were tried as well and softened nothing that showed. None at
# C and D, as approved. It comes and goes with the depth of field: over the move from D to E at the
# move's eased progress, and on the way to F over DOF_RAMPS' share.
SOFTNESS = {'engines': 1.5 / 2560}
# The compositor's Gaussian blur, its Size against the spread it gives, in pixels, measured in
# Blender 5.3 on one bright pixel: a third of the Size from 2 up, less below, and none under 0.5.
# soft_size() reads it backwards.
BLUR_SPREAD = [(0.5, 0.0), (0.75, 0.026), (1.0, 0.147), (1.25, 0.318), (1.5, 0.464), (1.75, 0.574),
               (2.0, 0.665)]


def soft_size(spread):
    """The Blur node's Size for a Gaussian of spread pixels (BLUR_SPREAD): 0 for none."""
    if spread <= 0:
        return 0.0
    if spread >= BLUR_SPREAD[-1][1]:
        return max(3 * spread, BLUR_SPREAD[-1][0])
    for (s0, g0), (s1, g1) in zip(BLUR_SPREAD, BLUR_SPREAD[1:]):
        if spread <= g1:
            return s0 + (s1 - s0) * (spread - g0) / (g1 - g0)


class Shot:
    """A camera state: position, rotation, and either an orthographic width or a lens in mm."""

    def __init__(self, pos, rot, ortho=None, lens=None, target=None):
        self.pos, self.rot, self.ortho, self.lens, self.target = Vector(pos), rot, ortho, lens, target

    @classmethod
    def looking(cls, pos, target, up=Vector((0, 0, 1)), **kw):
        return cls(pos, look(Vector(pos), Vector(target), up), target=Vector(target), **kw)

    @property
    def forward(self):
        return self.rot @ Vector((0, 0, -1))

    def width_at_target(self):
        if self.ortho:
            return self.ortho
        return SENSOR * (self.target - self.pos).length / self.lens


def points(objs):
    """Every vertex of the mesh objects, in world coordinates."""
    return [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]


def in_frame(sc, cam, objs, frames, margin=0.0):
    """The frames among frames at which some point of objs is in cam's frame, or within margin of
    it (a share of the frame's half-width and half-height), in front of the camera: {frame: how
    many points}. The points are each mesh's vertices and the middles of its faces, as built, before
    any modifier: a sheet's thickness or a rivet's head is far less than the margin. For the body's
    fade (#108), which is out of view."""
    import numpy as np
    width, height = sc.render.resolution_x, sc.render.resolution_y
    local = []
    for o in objs:
        if o.type != 'MESH':
            continue
        me = o.data
        co = np.empty(3 * len(me.vertices))
        me.vertices.foreach_get('co', co)
        mid = np.empty(3 * len(me.polygons))
        me.polygons.foreach_get('center', mid)
        local.append((o, np.concatenate([co, mid]).reshape(-1, 3)))
    was = sc.frame_current
    seen = {}
    try:
        for f in frames:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            view = np.array(cam.matrix_world.inverted())
            proj = np.array(cam.calc_matrix_camera(dg, x=width, y=height))
            n = 0
            for o, pts in local:
                m = view @ np.array(o.matrix_world)
                c = pts @ m[:3, :3].T + m[:3, 3]
                front = c[:, 2] < 0  # the camera looks down its -z
                q = np.c_[c, np.ones(len(c))] @ proj.T
                with np.errstate(divide='ignore', invalid='ignore'):  # at the eye, or behind it
                    ndc = np.abs(q[:, :2] / q[:, 3:4])
                n += int((front & (ndc.max(axis=1) <= 1.0 + margin)).sum())
            if n:
                seen[f] = n
    finally:
        sc.frame_set(was)
    return seen


def prop_disc(prop, n=32):
    """n points round the circle a propeller's blades sweep, PROP_R about its hub, across its axis
    (the propeller's empty, prop, turns about its y), in world coordinates: whichever way the
    blades point at the frame."""
    m = prop.matrix_world
    turns = [2 * math.pi * i / n for i in range(n)]
    return [m @ Vector((PROP_R * math.cos(a), 0, PROP_R * math.sin(a))) for a in turns]


def focus_point(shot, pts):
    """Where shot focuses on a subject, pts (#118): the subject's middle, moved along the view to the
    depth at which its nearest and farthest points blur alike, the harmonic mean of their depths. At
    C and D the panel and the mark are a few centimetres deep, so this is their middle; at E it is
    nearer the nose propeller than the wing engines' backs. Without points (a preview that builds no
    panel), the shot's target."""
    if not pts:
        return shot.target.copy()
    ahead = shot.forward
    depths = [(p - shot.pos).dot(ahead) for p in pts]
    near, far = min(depths), max(depths)
    mid = sum(pts, Vector()) / len(pts)
    return mid + ahead * (2 * near * far / (near + far) - (mid - shot.pos).dot(ahead))


def lens_to_fit(pos, target, width, share):
    """The lens that shows width across share of the frame's width at the target's distance."""
    return SENSOR * (Vector(target) - Vector(pos)).length * share / width


def stops_shots(att_m, aircraft_pts):
    """Each stop's camera, the stop's Shot by name, and the centre of aircraft_pts's box: the
    aircraft's extent less its propellers' blades (build_scene(), #109), to which the cameras at A,
    B and F are fitted. B and F are fitted to its box in the world; A, which looks along the
    airframe's own vertical (#111), to its box in the level airframe's frame (att_m's)."""
    xs = [p.x for p in aircraft_pts]
    ys = [p.y for p in aircraft_pts]
    zs = [p.z for p in aircraft_pts]
    centre = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    span = max(xs) - min(xs)
    length = max(ys) - min(ys)
    L = lambda v: att_m @ Vector(v)  # noqa: E731  the level airframe's frame to the world

    shots = {}
    # A: a plan view along the airframe's own vertical, not gravity's (Robert, 2026-12-11, #111):
    # the aircraft sits nose-up on its tailwheel, and every propeller's axis is the airframe's +Y,
    # so from here the propellers are edge-on and the length drawn is the aircraft's own. Nose up,
    # span 62.5% of the frame width (site/index.html's dimension lines), centred on the aircraft's
    # extent in its own frame.
    turn = att_m.to_3x3().normalized()
    to_level = att_m.inverted()
    level = [to_level @ p for p in aircraft_pts]
    middle = Vector([(min(p[i] for p in level) + max(p[i] for p in level)) / 2 for i in range(3)])
    plan = att_m @ middle
    shots['drawing'] = Shot.looking(plan + turn @ Vector((0, 0, ORTHO_DISTANCE)), plan, turn @ Vector((0, 1, 0)),
                                    ortho=span / 0.625)
    # B: from the port side, nose left, length two-thirds of the frame width.
    shots['structure'] = Shot.looking(centre + Vector((-ORTHO_DISTANCE, 0, 0)), centre, ortho=length / (2 / 3))
    # C: in the flight deck, where the reference photograph was taken from (#30).
    from flight_deck.layout import EYE_C, LENS_C, LOOK_C  # here, not at the top: it imports from this module
    shots['systems'] = Shot.looking(L(EYE_C), L(LOOK_C), lens=LENS_C)
    # D: off the port side, a little forward, facing the forward fuselage.
    target = L((-0.86, 1.5, 2.2))
    pos = L((-9.0, 3.4, 2.6))
    shots['skin'] = Shot.looking(pos, target, lens=lens_to_fit(pos, target, 5.6, 0.70))
    # E: in front, facing aft at the three engines and their propellers.
    eng_c = L((0, 3.9, 2.25))
    pos = eng_c + Vector((0, 15.0, 0.3))
    shots['engines'] = Shot.looking(pos, eng_c, lens=lens_to_fit(pos, eng_c, 2 * (ENGINE_X + PROP_R), 0.74))
    # F: above and a little behind the tail, looking down the runway.
    pos = Vector((0, -26.0, 36.0))
    shots['complete'] = Shot.looking(pos, centre, lens=lens_to_fit(pos, centre, span, 0.68))
    # Takeoff: looking down on the painted address.
    msg = Vector((0, MESSAGE_Y, 0))
    pos = Vector((0, MESSAGE_Y - 22.0, 30.0))
    shots['contact'] = Shot.looking(pos, msg, lens=lens_to_fit(pos, msg, 22.0, 0.62))
    return shots, centre


HEIGHT = 3.86  # 12 ft 8 in: lettered at B (#111); LENGTH and SPAN are lettered too
# The sheet's numbers (#111): where the dimension lines and the ground line at A and B go, in frame
# coordinates, written by every full build (main()) and checked against site/index.html by
# scripts/sheet.test.mjs, which runs in `npm run check`. Tracked, so a change to the model that
# moves a line shows in the diff, and the check fails until the page follows it.
SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheet.json')


def sheet(shots, fit, drawn):
    """The sheet's numbers at A and B (#111), in frame coordinates (FRAME, as the page's SVG), to
    a tenth of a unit: the extreme points of fit (the aircraft without its propellers' blades, as
    the cameras are fitted, build_scene()) that the dimension lines measure, the ground at B
    (z = 0, where the wheels stand), the lowest point of drawn (fit with the drawing's stand-ins
    for the engines, the propellers and the main tyres) at B, which is a wheel's, and what each
    line measures on the model beside the published figure it is lettered with (Robert,
    2026-12-11): span and length at A, along the airframe; length and height at B, over the
    ground, the height from the ground to the highest point of fit. Each extreme says which
    object it is on."""
    import numpy as np

    def world(objs):
        chunks, owners = [], []
        for o in objs:
            if o.type != 'MESH' or not o.data.vertices:
                continue
            co = np.empty(3 * len(o.data.vertices))
            o.data.vertices.foreach_get('co', co)
            m = np.array(o.matrix_world)
            chunks.append(co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
            owners.append((o.name, len(co) // 3))
        names = [n for n, k in owners for _ in range(k)]
        return np.concatenate(chunks), names

    def frame(shot, w):
        """The points w in frame coordinates for an orthographic shot, and its units per metre."""
        r = shot.rot.to_matrix()
        k = FRAME[0] / shot.ortho
        d = w - np.array(shot.target)
        return np.c_[FRAME[0] / 2 + d @ np.array(r.col[0]) * k, FRAME[1] / 2 - d @ np.array(r.col[1]) * k], k

    def at(xy, names, i):
        return {'at': [round(float(xy[i, 0]), 1), round(float(xy[i, 1]), 1)], 'on': names[i]}

    def measure(xy, names, axis, k):
        lo, hi = int(np.argmin(xy[:, axis])), int(np.argmax(xy[:, axis]))
        return {'from': at(xy, names, lo), 'to': at(xy, names, hi),
                'drawn': round(float(xy[hi, axis] - xy[lo, axis]) / k, 3)}

    w, names = world(fit)
    numbers = {'lettered': {'span': f'{SPAN:.2f} m', 'length': f'{LENGTH:.2f} m', 'height': f'{HEIGHT:.2f} m'}}
    a = shots['drawing']
    xy, k = frame(a, w)
    numbers['drawing'] = {'scale': round(k, 4), 'span': measure(xy, names, 0, k),
                          'length': measure(xy, names, 1, k)}
    b = shots['structure']
    xy, k = frame(b, w)
    ground = frame(b, np.array([[b.target.x, b.target.y, 0.0]]))[0][0, 1]
    top = int(np.argmin(xy[:, 1]))
    dw, dnames = world(drawn)
    dxy = frame(b, dw)[0]
    low = int(np.argmax(dxy[:, 1]))
    numbers['structure'] = {
        'scale': round(k, 4),
        'ground': round(float(ground), 1),
        'lowest': at(dxy, dnames, low),
        'length': measure(xy, names, 0, k),
        'height': {'top': at(xy, names, top), 'drawn': round(float(ground - xy[top, 1]) / k, 3)},
    }
    return numbers


def bearing(v):
    """A direction's heading, clockwise from +y seen from above, and its pitch above level, in
    radians."""
    return math.atan2(v.x, v.y), math.asin(v.z / v.length)


def move_shot(kind, a, b, t, ctx):
    """The camera at progress t (0 to 1) of a move from shot a to shot b."""
    e = smooth(t)
    if kind == 'ortho':  # A to B: the camera drops and twists round the aircraft, orthographic
        rot = a.rot.slerp(b.rot, e)
        target = a.target.lerp(b.target, e)
        return Shot(target - (rot @ Vector((0, 0, -1))) * ORTHO_DISTANCE, rot,
                    ortho=loglerp(a.ortho, b.ortho, e), target=target)
    if kind == 'push':  # B to C: perspective from 10 km, paced by the field of view
        rot = a.rot.slerp(b.rot, e)
        target = a.target.lerp(b.target, e)
        w0, w1 = a.width_at_target(), b.width_at_target()
        q0, q1 = w0 / FAR, w1 / (b.target - b.pos).length  # width over distance: the field of view
        width, q = loglerp(w0, w1, e), lerp(q0, q1, e)
        dist = width / q
        pos = target - (rot @ Vector((0, 0, -1))) * dist
        pos.z -= ctx['duck'](e)  # under the wing root and in through the side, then up to C
        return Shot(pos, rot, lens=SENSOR / q, target=target)
    if kind == 'path':  # through a control point, looking at a moving target or turning on its own
        # A move may give its own pace along the curve, and a turn: then the view's heading and
        # pitch go from a's to b's, the horizon level, instead of following a target (C to D).
        ctrl = ctx['ctrl']
        e = ctx['pace'](t) if 'pace' in ctx else e
        pos = a.pos * (1 - e) ** 2 + ctrl * 2 * (1 - e) * e + b.pos * e * e
        lens = loglerp(a.lens, b.lens, e)
        if 'turn' not in ctx:
            return Shot.looking(pos, a.target.lerp(b.target, e), lens=lens)
        g = ctx['turn'](t)
        (h0, p0), (h1, p1) = bearing(a.forward), bearing(b.forward)
        h = h0 + ((h1 - h0 + math.pi) % (2 * math.pi) - math.pi) * g  # the short way round
        p = lerp(p0, p1, g)
        gaze = Vector((math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)))
        # What it looks at is as far off as a's target at first and b's at last (the near clip
        # plane follows it), so the move starts and ends on the stops' own shots.
        dist = loglerp((a.target - a.pos).length, (b.target - b.pos).length, e)
        return Shot.looking(pos, pos + gaze * dist, lens=lens)
    if kind == 'orbit':  # round a vertical axis, rising or falling
        c = ctx['centre']
        da, db = a.pos - c, b.pos - c
        a0 = math.atan2(da.y, da.x)
        a1 = math.atan2(db.y, db.x)
        turn = (a1 - a0) % (2 * math.pi)
        if ctx['sweep'] < 0:
            turn -= 2 * math.pi
        ang = a0 + turn * e
        r = lerp(da.xy.length, db.xy.length, e)
        pos = Vector((c.x + r * math.cos(ang), c.y + r * math.sin(ang), lerp(a.pos.z, b.pos.z, e)))
        return Shot.looking(pos, a.target.lerp(b.target, e), lens=loglerp(a.lens, b.lens, e))
    if kind == 'takeoff':  # follow the roll, losing ground, and come to rest over the address
        # The camera keeps its direction (F's and the address's are nearly the same), so it
        # never pans. It sets off with the aircraft, falls behind as the aircraft speeds away,
        # and eases to rest over the address.
        g = ctx['follow'](t)
        return Shot(a.pos.lerp(b.pos, g), a.rot.slerp(b.rot, g), lens=loglerp(a.lens, b.lens, g),
                    target=a.target.lerp(b.target, g))
    raise ValueError(kind)


# --- Animation -------------------------------------------------------------------------------------


def go_to(sc, frame):
    """Sets the scene to frame for a render: Freestyle, and the lines layer, only while some part
    is drawn. In single mode the scene's layer draws the lines itself until the flight deck's
    glazing is first there (sc['layered_from'], early in the push in, #109), and the lines layer
    from then on (line_layers()). The view
    transform: Standard until the blueprint is gone (sc['film_from']), FILM_VIEW from then on. The
    lens's softness (SOFTNESS, sc['softness']): the compositor's blur under the lines, at the
    frame's share of the frame's width, muted where there is none."""
    sc.frame_set(frame)
    film_view(sc, frame >= sc.get('film_from', frame + 1))
    drawn = frame < sc.get('lines_until', frame + 1)
    layered = drawn
    if sc.get('lines_mode') == 'single':
        layered = drawn and frame >= sc['layered_from']
        sc.view_layers[0].use_freestyle = drawn and not layered
    sc.render.use_freestyle = drawn
    sc.view_layers['lines'].use = layered
    compositor(sc).nodes['lines over'].mute = not layered
    # The lens's softness (SOFTNESS): a share of the frame's width, so the same at every width.
    soft = compositor(sc).nodes['softness']
    shares = sc.get('softness', [])
    size = soft_size(shares[frame] * sc.render.resolution_x) if frame < len(shares) else 0.0
    soft.mute = size <= 0
    soft.inputs['Size'].default_value = (size, size)


def key_visible(objs, frame, visible):
    for o in objs:
        o.hide_render = o.hide_viewport = not visible
        o.keyframe_insert('hide_render', frame=frame)
        o.keyframe_insert('hide_viewport', frame=frame)


def build_scene(width, samples, lines_mode='composite', deck_parts=None, split=True, need_faces=True,
                skin_parts=None, engine_parts=None):
    """The whole scene: the aircraft, its surroundings, the lines, every stop's camera and the
    timeline of stills, moves and loops, animated. Returns what main() and the previews
    (flight_deck/preview.py, skin/preview.py, engines/preview.py) need. deck_parts limits the
    flight deck to those of its components (flight_deck.PARTS), skin_parts the skin to those of
    its parts (skin.PARTS) and engine_parts the engines to those of theirs (engines.PARTS), for
    the previews; None builds them all. split=False builds the drawn fuselage whole, with no
    finished flight deck, for check_split(). need_faces=False, for the preview, leaves parts plain
    whose face images are missing, instead of failing."""
    sc = reset(width, samples)
    coll, root, att, engines, build_groups, lines, owners, (finished, forward, body) = build_aircraft(
        deck_parts, split, need_faces, skin_parts, engine_parts)
    styles = line_styles(sc, line_layers(sc, lines_mode), lines)
    line_scale(sc)
    groups = build_surroundings(sc)
    bpy.context.view_layer.update()
    att_m = att.matrix_world.copy()

    # The aircraft's extent, for the cameras and the safe box: the skin's stand-ins, not the
    # corrugated skin inside them, whose million points would only slow this down (#31).
    corrugated = set(bpy.data.collections['corrugated skin'].all_objects)
    corrugated |= set(bpy.data.collections['skin fasteners'].all_objects)
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    aircraft_objs = [o for o in coll.all_objects if o.type == 'MESH' and o not in corrugated] + standins
    # The cameras at A, B and F are fitted to it without the propellers' blades, so a blade's rest
    # angle (spin.STARTS) never moves a framing or a dimension line (#109); the safe box holds them.
    blades = {u.blades for u in engines.values()}
    fit = [o for o in aircraft_objs if o not in blades]
    shots, centre = stops_shots(att_m, points(fit))
    # The sheet's numbers at A and B (#111), from the same points, everything at rest.
    drawn_engines = bpy.data.collections.get('engine stand-ins')
    numbers = sheet(shots, fit, fit + (list(drawn_engines.all_objects) if drawn_engines else []))

    # Subjects that must sit inside the safe box at each stop (Frame format's table).
    obj = bpy.data.objects
    # E's: the three engines, not the nacelles or the gear, which are the skin's (#32).
    eng_objs = [o for u in engines.values() for o in u.parts
                if o.type == 'MESH' and o not in (u.blades, u.hub)]
    subjects = {
        'drawing': ('the whole aircraft', aircraft_objs),
        'structure': ('the whole aircraft', aircraft_objs),
        # The preview may build the flight deck without its panel.
        'systems': ('the instrument panel', [obj['panel']] if 'panel' in obj else []),
        'skin': ('the mark on the nose', [obj['nose mark']]),
        'engines': ('the three engines and propellers', eng_objs),
        'complete': ('the whole aircraft', aircraft_objs),
        'contact': ('the painted address', [obj['message']]),
    }
    subject_pts = {k: (label, points(objs)) for k, (label, objs) in subjects.items()}
    # And the circles the propellers sweep.
    for unit in engines.values():
        if unit.prop is not None:
            subject_pts['engines'][1].extend(prop_disc(unit.prop))

    # Timeline: a still at each stop, the moves between.
    frame = 1
    stop_frame, move_ranges = {}, []
    stop_frame['drawing'] = frame
    for src, dst, name, n in MOVES:
        move_ranges.append({'from': src, 'to': dst, 'name': name, 'first': frame + 1, 'last': frame + n - 1})
        frame += n
        if name == 'return':
            stop_frame['complete (after return)'] = frame
        else:
            stop_frame[dst] = frame
    route_end = frame
    # The loops follow the route: frames route_end + 1 on, one block per loop.
    loop_ranges = []
    for stop, n in LOOPS:
        loop_ranges.append({'stop': stop, 'first': frame + 1, 'last': frame + n})
        frame += n
    sc.frame_start, sc.frame_end = 1, frame
    for stop in STOPS:
        sc.timeline_markers.new(stop, frame=stop_frame[stop])
    for lp in loop_ranges:
        sc.timeline_markers.new(f'{lp["stop"]} loop', frame=lp['first'])

    fr = {m['name']: m for m in move_ranges}

    def progress(name, f):
        m = fr[name]
        return (f - (m['first'] - 1)) / (m['last'] - m['first'] + 2)

    # The aircraft: still everywhere but the takeoff; back at the start of the roll for the return.
    def aircraft_at(t):
        """The aircraft's offset at progress t of the takeoff: a quick start, then lift-off."""
        y = ROLL * t * t
        d = max(0.0, y - LIFT_OFF)
        return Vector((0, y, CLIMB * d * d / (d + 10.0)))  # the climb starts gently

    def follow(t):
        """How far the camera is from F to the address at progress t of the takeoff, 0 to 1.

        The camera's speed is a share of the aircraft's that starts at PACE and falls to nothing
        at the end, PACE (1 - t^n), with n set so it comes to rest over the address. So it keeps
        nearly level with the aircraft at first, loses ground slowly, and the aircraft leaves the
        top of the frame about four-fifths of the way through.
        """
        dist = (shots['contact'].pos - shots['complete'].pos).length
        n = 2 * dist / (PACE * ROLL - dist)  # from the camera's travel: PACE ROLL n / (2 + n)
        return PACE * ROLL * (t * t - 2 * t ** (2 + n) / (2 + n)) / dist

    root.location = (0, 0, 0)
    root.keyframe_insert('location', frame=1)
    # and at F, so the route up to F sits exactly at the origin, not creeping towards the takeoff's
    # first key.
    root.keyframe_insert('location', frame=fr['takeoff']['first'] - 1)
    for f in range(fr['takeoff']['first'], fr['takeoff']['last'] + 2):
        root.location = aircraft_at(progress('takeoff', f))
        root.keyframe_insert('location', frame=f)
    root.location = (0, 0, 0)
    root.keyframe_insert('location', frame=fr['return']['first'])
    # In the loops the aircraft shakes on its wheels, from where the stop's still has it (so the
    # loop's first frame is the still). The key at the route's end holds it still until then.
    root.keyframe_insert('location', frame=route_end)
    shakes = {route_end: Vector()}
    for lp in loop_ranges:
        n = lp['last'] - lp['first'] + 1
        for i in range(n):
            root.location = Vector((SHAKE * 0.5 * loop_wobble(i, n, 1), SHAKE * 0.3 * loop_wobble(i, n, 2),
                                    SHAKE * loop_wobble(i, n, 3)))
            root.keyframe_insert('location', frame=lp['first'] + i)
            shakes[lp['first'] + i] = root.location.copy()
    root.location = (0, 0, 0)
    # The gear takes the shake (Robert, 2026-12-09): the tyres stay on the ground, the oleos slide
    # and the tyres give (engines/gear.py's absorb()).
    from engines import gear
    absorbed = gear.absorb(att, shakes)

    # Engines: hidden until D to E, then they come down onto their mounts (slide()) and the
    # propellers spin up once they land (engines/spin.py). The blades keep turning at idle from then
    # on, through E, the move to F, F, the takeoff and the return, motion blurred. Each engine is
    # shown from half a frame before the move, so its blades are there for the whole shutter.
    from engines import spin
    de = fr['skin-engines']

    for name, unit in engines.items():
        eng, prop = unit.eng, unit.prop
        offset = SLIDE_OFFSETS[name]
        land = landing(de['first'], de['last'], offset)
        assert land <= spin.spin_up_start(de['first'], de['last'], spin.OFFSETS[name]), \
            f'the {name} engine would land after its propeller starts to turn: its slide\'s offset, {offset}, ' \
            f'is more than its spin-up\'s, {spin.OFFSETS[name]}'
        rest = eng.location.copy()
        spin.show(unit.parts, 1, False)
        spin.show(unit.parts, de['first'], True)
        for f in range(de['first'], math.ceil(land) + 1):
            eng.location = rest + Vector((0, *slide(f, de['first'], de['last'], offset, SLIDE_AHEAD[name])))
            eng.keyframe_insert('location', frame=f)
        if prop:
            turned = spin.angles(range(de['first'], route_end + 1), spin.STARTS[name], de['first'], de['last'],
                                 spin.OFFSETS[name])
            # In a loop the blades go on from where the stop's still has them, at idle, so its last
            # frame leads into its first.
            for lp in loop_ranges:
                loop = spin.loop_angles(turned[stop_frame[lp['stop']]], lp['last'] - lp['first'] + 1)
                turned.update({lp['first'] + i: a for i, a in loop.items()})
            spin.key(unit, turned)
        eng.location = rest + Vector((0, SLIDE_AHEAD[name], SLIDE_DROP))
        eng.keyframe_insert('location', frame=1)
        eng.location = rest
        if unit.cowl:  # its cowling: straight down, open, then shutting from the landing, and seating
            landed = math.ceil(land)
            shut = landed + COWL_CLOSE
            # It must be shut, and seated where it seats, by the move's last frame: this caps the
            # engine's offset (the plan's #32 record gives the caps).
            seated = shut + (COWL_SEAT_FRAMES if COWL_SEAT[name] > 0 else 0)
            assert seated <= de['last'], \
                f'the {name} engine\'s cowling would not be shut by E: its slide\'s offset, {offset}, is too late'
            home = unit.cowl.location.copy()
            seat = Vector((0, COWL_SEAT[name], 0))
            unit.cowl.location = home + seat + Vector((0, 0, SLIDE_DROP))
            unit.cowl.keyframe_insert('location', frame=1)
            for f in range(de['first'], landed + 1):
                unit.cowl.location = home + seat + Vector((0, *slide(f, de['first'], de['last'], offset)))
                unit.cowl.keyframe_insert('location', frame=f)
            for k in range(COWL_SEAT_FRAMES + 1):
                unit.cowl.location = home + seat * (1 - smooth(k / COWL_SEAT_FRAMES))
                unit.cowl.keyframe_insert('location', frame=shut + k)
            unit.cowl.location = home
            for hinge, side in unit.hinges:
                for f in [1] + list(range(math.ceil(land), math.ceil(land) + COWL_CLOSE + 1)):
                    hinge.rotation_axis_angle[0] = -side * cowl_open(f, land)
                    hinge.keyframe_insert('rotation_axis_angle', index=0, frame=f)
                hinge.rotation_axis_angle[0] = 0.0
    # Only the turn blurs: the aircraft's motion (the takeoff, its jump back for the return, the
    # loops' shake) and each engine's slide are held still through every shutter while the
    # blades are shown, so they move between frames and smear nothing.
    shown = range(de['first'], sc.frame_end + 1)
    spin.hold(root, 'location', shown)
    for unit in engines.values():
        spin.hold(unit.eng, 'location', shown)
        if unit.cowl:
            spin.hold(unit.cowl, 'location', shown)
            for hinge, _ in unit.hinges:
                spin.hold(hinge, 'rotation_axis_angle', shown)
    for data, path in absorbed:
        spin.hold(data, path, shown)
    # The heat haze behind the running engines (#115; engines/haze.py): a shell behind each engine,
    # hung from the attitude, outside 'aircraft' and the lines, shown from each engine's spin-up,
    # after the lines are gone, and repeating over each loop.
    from engines import haze
    hazes = haze.build(att, sc)
    haze.key(hazes, sc, de, fr['engines-complete'], route_end, loop_ranges, stop_frame)
    # The smoke as the engines start (#116; engines/smoke.py): puffs from each exhaust's end,
    # beside the haze, shown from each engine's spin-up to the move's last frame, gone by E.
    from engines import smoke
    puffs = smoke.build(att, sc)
    smoke.key(puffs, sc, de)

    # Drawn and real (#28): each group's material fades in over its share (FADES) of the move into
    # the stop where it is built, and its lines fade out. The flight deck is left out of the
    # general drawings at A and B (Robert, 2026-12-07): its lines fade in over the first part of
    # the push in (SYSTEMS_LINES), and are whole before it starts to be built. The engines are
    # built as they slide down, and their stand-ins' lines fade as they land in them. Hidden edges
    # belong to the general drawings at A and B: they fade out over the first half of the push in,
    # so from C on no dashed line is drawn over the built parts and the scene.
    bc = fr['structure-systems']

    def hidden_share(f):
        if f < bc['first']:
            return 1.0
        if f > bc['last']:
            return 0.0
        return 1 - smooth(progress('structure-systems', f) / 0.5)

    def schedule(group):
        """The group's (built, lines, hidden lines) at each frame of the route, 0 to 1. The body
        (#108) is a group here, built at C (BODY_AT), though its parts are the skin group's."""
        stop = BODY_AT if group == 'body' else BUILD[group]
        into = next(m for m in move_ranges if m['to'] == stop and m['name'] != 'return')
        out = {}
        for f in range(1, route_end + 1):
            if f < into['first']:
                t = 0.0
            elif f > into['last']:
                t = 1.0
            else:
                t = progress(into['name'], f)
            start, end = FADES[group]
            built = smooth((t - start) / (end - start))
            drawn = 1 - built
            if group == 'engines':
                drawn = 1 - smooth((t - 0.4) / 0.2)
            if group == 'systems':
                start, end = SYSTEMS_LINES
                drawn *= smooth((t - start) / (end - start))
            out[f] = (built, drawn, drawn * hidden_share(f))
        return out

    def changes(plan):
        """The plan's frames to key, with their values: those where it changes, and either side
        of them. Each plan is keyed by its own values: a plan that follows another's (the flight
        deck's skin) can change where the other does not."""
        for f, now in plan.items():
            if f == 1 or plan[f - 1] != now or plan.get(f + 1) != now:
                yield f, now

    def key_value(socket, f, v):
        socket.default_value = v
        socket.keyframe_insert('default_value', frame=f)

    def key_alpha(group, f, drawn, hidden):
        """Keys the group's lines at frame f: drawn and hidden are the shares, 0 to 1, of the
        visible and the hidden edges' full strength. Each is raised to LINE_FADE, so the lines
        fade evenly to the eye; a share of 1, as at A and B, stays 1."""
        for style in styles[group]:
            if style.use_dashed_line:
                style.alpha = HIDDEN_ALPHA * hidden ** LINE_FADE
            else:
                style.alpha = drawn ** LINE_FADE
            style.keyframe_insert('alpha', frame=f)

    built_sockets = {g: [bpy.data.materials[name].node_tree.nodes['built'].outputs[0]
                         for name, owner in owners.items() if owner == g] for g in (*BUILD, 'body')}
    for g in (*BUILD, 'body'):
        for f, (built, drawn, hidden) in changes(schedule(g)):
            for socket in built_sockets[g]:
                key_value(socket, f, built)
            key_alpha(g, f, drawn, hidden)
    # The structure's lights (#65) go as the wing is built over it, on the skin group's schedule,
    # over the move into D: the structure seen through the windscreen at D would shine. Not on the
    # body's (#108): the key and the sky light the flight deck at C through its glazing, and the
    # wing's structure, still bare until D, is in view from the flight deck's side windows on the
    # way out.
    plan = schedule('skin')
    for name, *_rest, watts in STRUCTURE_LIGHTS:
        light = bpy.data.lights[f'structure {name}']
        for f, (built, _, _) in changes(plan):
            light.energy = watts * (1 - built)
            light.keyframe_insert('energy', frame=f)
    # The light on the instruments at C (#110) comes up with the flight deck as it is built over the
    # push in, so it is off at A and B, and goes with the structure's lights over the move into D.
    systems = schedule('systems')
    on = {f: min(systems[f][0], 1 - built) for f, (built, _, _) in plan.items()}
    for f, share in changes(on):
        light = bpy.data.lights['panel light']
        light.energy = PANEL_LIGHT_WATTS * share
        light.keyframe_insert('energy', frame=f)
    # The engines' stand-ins go once the engines are built: they would only add clear layers. So do
    # the main tyres' (gear.tyre_standin()), which are among them.
    landed = next(f for f, (_, drawn, _) in schedule('engines').items() if f > de['first'] and drawn <= 0.0)
    key_visible(bpy.data.collections['engine stand-ins'].objects, 1, True)
    key_visible(bpy.data.collections['engine stand-ins'].objects, landed, False)
    # Nothing is drawn from then on, so go_to() turns Freestyle and the lines layer off, saving
    # their time on every later frame (they cannot be animated).
    sc['lines_until'] = landed
    # The structure is in no drawing: it is not there at all until its material starts to fade in,
    # on the move from A to B, and skipping it saves Freestyle its edges at A.
    structure = list(build_groups['structure'].all_objects)
    key_visible(structure, 1, False)
    key_visible(structure, fr['drawing-structure']['first'], True)
    # The corrugated skin and its rivets are in no drawing (#31): they are there only from the
    # frame their material starts to fade in, the body's late in the push in (#108) and the
    # wing's from the move into D. Their stand-ins, clear, hide the lines behind them until
    # nothing is drawn: the skin's own lines fade out by D, but the engines' are drawn round the
    # fuselage until they land.
    body_from = next(f for f, (built, _, _) in schedule('body').items() if built > 0)
    at_d = [o for o in corrugated if o not in body]
    key_visible(at_d, 1, False)
    key_visible(at_d, fr['systems-skin']['first'], True)
    key_visible(body, 1, False)
    key_visible(body, body_from, True)
    # Where single mode's lines move to the lines layer, which leaves the corrugated skin out
    # (go_to()): from the body's first frame, or the flight deck's glazing's, which is earlier
    # (below, #109).
    sc['layered_from'] = body_from
    key_visible(standins, 1, True)
    key_visible(standins, landed, False)

    # The surroundings (#33): none at A and B; the workshop fades in late in the push in to C, the
    # apron (#80) in halfway from D to E and the runway halfway from E to F, as the blueprint blue
    # gives way to the workshop and the grey world to the sky (plan, "The surroundings (#33)").
    import surroundings  # here, not at the top: its modules import from this one
    from surroundings import check as surroundings_check
    ef = fr['engines-complete']

    def fade(m, share, n):
        """n frames centred at share of move m."""
        mid = m['first'] + round(share * (m['last'] - m['first'] + 2))
        return mid - n // 2, mid - n // 2 + n - 1

    ws, hs, rs = fade(bc, 0.8, 8), fade(de, 0.5, 12), fade(ef, 0.5, 12)
    windows = {'workshop': (*ws, *hs), 'apron': (*hs, *rs), 'runway': (*rs, None, None)}
    # Keyed once the camera is baked, below, so each cross-fade can be fitted to its path.

    def gear_plan():
        """The main gear's built share at each frame of the route, 0 to 1: the schedule of the build
        group its tyres' material is in, so whatever retimes or splits the groups, this follows."""
        from engines import gear
        group, = {owners[slot.material.name] for o in gear.tyres() for slot in o.material_slots
                  if slot.material and slot.material.name in owners}
        return {f: built for f, (built, _, _) in schedule(group).items()}

    # The camera: every frame baked from the stops' shots and the moves between them.
    cam_data = bpy.data.cameras.new('camera')
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.sensor_width = SENSOR
    cam = bpy.data.objects.new('camera', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = 'QUATERNION'

    kinds = {
        'drawing-structure': ('ortho', {}),
        # The drop rises from nothing far out, is deepest as the camera passes under the wing's
        # trailing edge and through the cabin wall, and is gone again at C's eye.
        # Its near clip plane is a hundredth of the distance, not the usual three hundredths: as it
        # enters the cabin the camera passes 5 cm from a brace and 7 cm from the sill longeron, and
        # a plane farther out than they are cut them open, black inside (#104).
        'structure-systems': ('push', {'duck': lambda e: DUCK * math.sin(
            math.pi * e ** (math.log(0.5) / math.log(DUCK_PEAK))) ** 2, 'near': 0.01}),
        # Out of the flight deck through its port side window (#30) and on to D, slowly at
        # first, the view turning from C's heading to D's over the whole move (#104): looking at
        # a target that slid from the panel to the nose, it swung 70 degrees in six frames.
        'systems-skin': ('path', {'ctrl': att_m @ Vector(SYSTEMS_SKIN_CTRL),
                                  'pace': lambda t: smooth(t ** SYSTEMS_SKIN_SLOW), 'turn': smooth}),
        'skin-engines': ('orbit', {'centre': att_m @ Vector((0, 3.0, 2.2)), 'sweep': -1}),
        'engines-complete': ('orbit', {'centre': Vector((0, -2.0, 0)), 'sweep': 1}),
        'takeoff': ('takeoff', {'follow': follow}),
        'return': ('path', {'ctrl': Vector((0, MESSAGE_Y * 0.4, 34.0))}),
    }
    by_frame = {}
    near = {}  # the frames of a move whose near clip plane is nearer than the usual, and how near
    for stop in STOPS:
        by_frame[stop_frame[stop]] = shots[stop]
    by_frame[stop_frame['complete (after return)']] = shots['complete']
    for src, dst, name, n in MOVES:
        kind, ctx = kinds[name]
        m = fr[name]
        for f in range(m['first'], m['last'] + 1):
            by_frame[f] = move_shot(kind, shots[src], shots[dst], progress(name, f), ctx)
            if 'near' in ctx:
                near[f] = ctx['near']
    # In the loops the camera holds the stop's view and shakes a little about it, from the view itself
    # at the loop's first frame.
    for lp in loop_ranges:
        s0 = shots[lp['stop']]
        n = lp['last'] - lp['first'] + 1
        for i in range(n):
            turn = (Matrix.Rotation(SHAKE_TURN * loop_wobble(i, n, 4), 3, 'X')
                    @ Matrix.Rotation(SHAKE_TURN * loop_wobble(i, n, 5), 3, 'Y'))
            by_frame[lp['first'] + i] = Shot(s0.pos, (s0.rot.to_matrix() @ turn).to_quaternion(), ortho=s0.ortho,
                                             lens=s0.lens, target=s0.target)

    # Depth of field (#118): each frame's blur at infinity, the width in metres on the sensor of
    # the circle a point at infinity blurs to, and the distance the camera focuses at, or none. At
    # C, D and E the stop's own (DOF, focus_point()). Between two stops that have it the focus is
    # pulled from one's subject to the other's, as far from the moving camera as each is, and the
    # blur at infinity goes from one's to the other's, at the move's eased progress: carried over
    # as an aperture it would swell while the camera is still focused close, leaving the flight
    # deck (14 px at 1280 px, tried with D at f/1.0, against the stops' 5 or 6). Into a stop
    # without it, or out of one, the blur comes up or goes over its share of the move (DOF_RAMPS),
    # focused on the stop's subject.
    # Each loop holds its stop's exactly, so E's starts on its still. The f-number on each frame
    # follows from the two and the lens (below).
    focus = {stop: focus_point(shots[stop], subject_pts[stop][1]) for stop in DOF}

    def depth(shot, stop):
        return max((focus[stop] - shot.pos).dot(shot.forward), 0.1)

    def spread(shot, n, dist):
        """The blur at infinity of shot at f-number n, focused at dist."""
        f = shot.lens / 1000
        return (f / n) * f / (dist - f)

    blurs = {stop: spread(shots[stop], n, depth(shots[stop], stop)) for stop, n in DOF.items()}
    dof = {stop_frame[stop]: (blurs[stop], depth(shots[stop], stop)) for stop in DOF}
    # The lens's softness (SOFTNESS) on each frame, as a share of the frame's width, beside the
    # depth of field and eased as its blur at infinity is: 0 where there is none.
    softness = [0.0] * (sc.frame_end + 1)
    for stop, share in SOFTNESS.items():
        softness[stop_frame[stop]] = share
    for src, dst, name, n in MOVES:
        m = fr[name]
        for f in range(m['first'], m['last'] + 1):
            t, s = progress(name, f), by_frame[f]
            if src in DOF and dst in DOF:
                e = smooth(t)
                dof[f] = (lerp(blurs[src], blurs[dst], e), loglerp(depth(s, src), depth(s, dst), e))
                softness[f] = lerp(SOFTNESS.get(src, 0.0), SOFTNESS.get(dst, 0.0), e)
            elif name in DOF_RAMPS:
                start, end = DOF_RAMPS[name]
                stop = dst if dst in DOF else src
                share = smooth((t - start) / (end - start))
                share = share if stop == dst else 1 - share
                if share > 0:
                    dof[f] = (blurs[stop] * share, depth(s, stop))
                    softness[f] = SOFTNESS.get(stop, 0.0) * share
    for lp in loop_ranges:
        for f in range(lp['first'], lp['last'] + 1):
            if stop_frame[lp['stop']] in dof:
                dof[f] = dof[stop_frame[lp['stop']]]
            softness[f] = softness[stop_frame[lp['stop']]]
    sc['softness'] = softness  # go_to() sets the compositor's blur from it

    prev = None
    for f in range(1, sc.frame_end + 1):
        s = by_frame[f]
        rot = s.rot.copy()
        if prev is not None and rot.dot(prev) < 0:
            rot.negate()
        prev = rot
        cam.location, cam.rotation_quaternion = s.pos, rot
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
        if s.ortho:
            cam_data.type, cam_data.ortho_scale = 'ORTHO', s.ortho
            cam_data.clip_start, cam_data.clip_end = 1.0, ORTHO_DISTANCE * 3
            cam_data.keyframe_insert('ortho_scale', frame=f)
        else:
            dist = (s.target - s.pos).length if s.target is not None else 10.0
            cam_data.type, cam_data.lens = 'PERSP', s.lens
            # Near, three hundredths of the distance to what it looks at, but where a move asks for
            # nearer (the push in, #104).
            cam_data.clip_start = max(0.03, dist - 80.0) if dist > 200 else min(near.get(f, 0.03) * dist, 0.5)
            cam_data.clip_end = dist + 1200.0
            cam_data.keyframe_insert('lens', frame=f)
        cam_data.keyframe_insert('type', frame=f)
        cam_data.keyframe_insert('clip_start', frame=f)
        cam_data.keyframe_insert('clip_end', frame=f)
        # Off, not a small aperture, where there is none, so those frames render as they did.
        cam_data.dof.use_dof = f in dof
        if f in dof:
            blur, cam_data.dof.focus_distance = dof[f]
            lens = s.lens / 1000
            cam_data.dof.aperture_fstop = lens * lens / (blur * (cam_data.dof.focus_distance - lens))
        for path in ('use_dof', 'focus_distance', 'aperture_fstop'):
            cam_data.keyframe_insert(f'dof.{path}', frame=f)

    # The body is built out of view (#108): no point of it, or of its stand-ins, which carry its
    # lines, is in frame, or within BODY_MARGIN of it, on any frame where it is part built. A change
    # to the push in that would show its fade stops the build here. Not for check_split()'s whole
    # fuselage (split=False), whose one stand-in runs on to the nose, in view at C: it renders A and
    # B only.
    part = [f for f, (built, _, _) in schedule('body').items() if 0.0 < built < 1.0]
    seen = in_frame(sc, cam, body + list(lines['body'].objects), part, BODY_MARGIN) if split else {}
    if seen:
        raise RuntimeError(f'the body (#108) would be seen fading in, at route frames {sorted(seen)}: '
                           f'its fade, FADES["body"], must be where none of it is in frame')

    # The surroundings' fades (#33), each cross-fade moved earlier where the camera would leave the
    # place going before it ends (check.fit_windows(); since the apron (#80), the move from E to F
    # climbs through open air and none moves). Then no move passes through the surroundings while
    # they are shown, and nothing in them stands in the aircraft.
    path = surroundings_check.camera_path(cam, range(1, sc.frame_end + 1))
    windows, notes = surroundings_check.fit_windows(windows, groups, path)
    for note in notes:
        print(f'surroundings: {note}')
    # The aircraft's stand (#117), the chocks at the main wheels, comes with the gear on the move
    # into D (Robert, 2026-12-11, #100) and is whole while the workshop gives way to the apron
    # under it; it goes with the apron, before the aircraft rolls.
    windows[surroundings.STAND] = surroundings.held(gear_plan(), windows['apron'])
    # Each loop shows the places shown at its stop.
    loop_places = [(lp['first'], lp['last'], tuple(n for n, w in windows.items()
                                                   if surroundings.shown_at(w, stop_frame[lp['stop']]) > 0))
                   for lp in loop_ranges]
    surroundings.animate(sc, groups, windows, route_end, [(first, here) for first, _, here in loop_places],
                         sc.world.node_tree.nodes['blueprint'].outputs[0])
    # AgX after B (Robert, 2026-12-09) from the first frame the blueprint is gone, the workshop's
    # fade in done (go_to()). Not at the cut to perspective after B: the push in shows the blueprint
    # blue for most of its length, and through AgX it would no longer be the page's --paper; nor
    # in the fade, which would shift the blue still seen. Here the frame is all workshop and
    # aircraft; the exposure steps from surroundings.WORKSHOP_STANDARD to the workshop's EXPOSURE
    # with it, so the frame's mean holds (71.4 and 69.7 of 255 at 69 and 70), and the switch shows
    # as the sky in the windows turning from blown cyan-white to a soft blue-grey, in a fast move
    # (Claude, 2026-12-09, from frames 68 to 71), and in the drawn lines, which AgX also takes:
    # white (255) until the switch, then light grey, about 226 at the workshop's exposure, falling
    # towards 195 at the apron's, until the engines have landed (sc['lines_until'], about frame 133).
    sc['film_from'] = windows['workshop'][1] + 1
    problems = surroundings_check.camera_clear(cam, groups, windows, route_end, loop_places, sc.frame_end)
    # The camera may not pass through the haze while it is shown: inside a shell, every ray it sends
    # would be bent.
    in_haze = haze.camera_inside(cam, root, hazes, range(1, sc.frame_end + 1))
    if in_haze:
        raise RuntimeError('the haze (#115):\n  ' + '\n  '.join(in_haze[:40]))
    in_smoke = smoke.camera_inside(cam, puffs, range(de['first'], de['last'] + 1))
    if in_smoke:
        raise RuntimeError('the smoke (#116):\n  ' + '\n  '.join(in_smoke[:40]))
    # The aircraft at rest, its propellers' discs, and the engines and cowlings on their way down.
    sc.frame_set(stop_frame['engines'])
    solids = [surroundings_check.solid(o) for o in aircraft_objs if o.data.polygons]
    solids += [surroundings_check.disc(f'{name} propeller', prop_disc(u.prop)) for name, u in engines.items()]
    coming = []
    for f in range(de['first'], de['last'] + 1):
        sc.frame_set(f)
        coming += [surroundings_check.solid(o) for o in eng_objs]
        coming += [surroundings_check.disc(f'{name} propeller, frame {f}', prop_disc(u.prop)) for name, u in engines.items()]
    sc.frame_set(1)
    problems += surroundings_check.clear_of_aircraft(groups, solids, coming)
    if problems:
        raise RuntimeError('the surroundings (#33):\n  ' + '\n  '.join(problems[:40]))

    # The flight deck's finished skin and glazing (#30) fade in with the systems, on their share
    # of the push in (FADES), as the drawn fuselage's forward piece's lines fade out (Robert,
    # 2026-12-07). They are there only from the frame their fade starts, so they hide no lines at
    # A and B, and the forward piece goes once they are built. The forward piece is in the
    # drawings at A and B, as the systems are not, so its lines have a plan of their own: its
    # hidden edges start to fade on the push in's first frame, before the systems' plan changes.
    if split:
        plan = {f: (built, 1 - built, (1 - built) * hidden_share(f))
                for f, (built, _, _) in schedule('systems').items()}
        sockets = {fading(m) for m in {s.material for o in finished for s in o.material_slots if s.material}}
        for f, (built, drawn, hidden) in changes(plan):
            for socket in sockets:
                key_value(socket, f, built)
            key_alpha('flight deck skin', f, drawn, hidden)
        start = next(f for f, (built, _, _) in plan.items() if built > 0)
        done = next(f for f, (built, _, _) in plan.items() if built >= 1)
        key_visible(finished, 1, False)
        key_visible(finished, start, True)
        key_visible([forward], done, False)
        # The glazing is in the scene's layer, where it would hide the lines behind it, such as the
        # nose propeller's at C: from its first frame single mode draws them on the lines layer,
        # which leaves it out (go_to(), #109).
        sc['layered_from'] = min(sc['layered_from'], start)

    # Motion blur on the propellers alone, set last, once every object is made (the camera too).
    spin.flags(sc)

    return SimpleNamespace(sc=sc, cam=cam, att=att, shots=shots, groups=build_groups, stop_frame=stop_frame,
                           moves=move_ranges, loops=loop_ranges, subjects=subject_pts,
                           finished=finished, engines=engines, sheet=numbers)


def main():
    a = args()
    if a.check_split:
        os.makedirs(a.out, exist_ok=True)
        sys.exit(0 if check_split(a.out) else 1)
    scene = build_scene(a.width, a.samples, a.lines)
    sc, cam, stop_frame, subject_pts = scene.sc, scene.cam, scene.stop_frame, scene.subjects
    move_ranges, loop_ranges = scene.moves, scene.loops
    fr = {m['name']: m for m in move_ranges}

    # Check each stop's subject against the safe box, in frame coordinates.
    sx0, sx1 = (1 - SAFE[0]) / 2, (1 + SAFE[0]) / 2
    sy0, sy1 = (1 - SAFE[1]) / 2, (1 + SAFE[1]) / 2
    report = {}
    for stop in STOPS:
        sc.frame_set(stop_frame[stop])
        label, pts = subject_pts[stop]
        uv = [world_to_camera_view(sc, cam, p) for p in pts]
        x0, x1 = min(p.x for p in uv), max(p.x for p in uv)
        y0, y1 = min(p.y for p in uv), max(p.y for p in uv)
        inside = x0 >= sx0 and x1 <= sx1 and y0 >= sy0 and y1 <= sy1 and min(p.z for p in uv) > 0
        report[stop] = {
            'subject': label,
            'box': [round(x0 * FRAME[0]), round((1 - y1) * FRAME[1]), round(x1 * FRAME[0]), round((1 - y0) * FRAME[1])],
            'inside': inside,
        }
        print(f'{stop:10} {label:40} {report[stop]["box"]}  {"inside" if inside else "OUTSIDE"} the safe box')

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'timeline.json'), 'w') as fh:
        json.dump({
            'fps': sc.render.fps,
            'frames': sc.frame_end,
            'frame': FRAME,
            'safe_box': [round(sx0 * FRAME[0]), round(sy0 * FRAME[1]), round(sx1 * FRAME[0]), round(sy1 * FRAME[1])],
            'stops': stop_frame,
            'moves': move_ranges,
            'loops': loop_ranges,
            'subjects': report,
            'sheet': scene.sheet,
        }, fh, indent=2)
    # The sheet's numbers (#111), for the page's check, and what each line measures on the model
    # beside the figure it is lettered with.
    with open(SHEET, 'w') as fh:
        json.dump({'about': 'Written by blender/aircraft.py (sheet()) on every full build; '
                            'scripts/sheet.test.mjs checks site/index.html against it. Do not edit.',
                   **scene.sheet}, fh, indent=2)
        fh.write('\n')
    lettered = scene.sheet['lettered']
    for stop, lines in (('drawing', ('span', 'length')), ('structure', ('length', 'height'))):
        for line in lines:
            print(f'{stop:10} {line:7} drawn {scene.sheet[stop][line]["drawn"]:.2f} m, lettered {lettered[line]}')
    print(f'wrote {SHEET}')

    if not a.no_render and not a.frames:
        stills = os.path.join(a.out, 'stills')
        os.makedirs(stills, exist_ok=True)
        for stop in a.stops:
            go_to(sc, stop_frame[stop])
            sc.render.filepath = os.path.join(stills, f'{stop}.png')
            bpy.ops.render.render(write_still=True)
            print(f'wrote {sc.render.filepath}')

    if a.frames and not a.no_render:
        write_frames(sc, a, stop_frame, fr, loop_ranges)

    if a.save:
        go_to(sc, 1)
        film_view_script()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, 'aircraft.blend'))


def check_split(out, width=640, samples=64):
    """The test of the drawn fuselage's split (#30): A and B rendered with the fuselage whole and
    with it split at the flight deck's bulkhead must draw the same lines, so the split draws none.
    Writes the renders, and each one's lines alone (the lines layer's Freestyle pass,
    lines-<stop>-<whole|split>.png), to out, and returns whether both stops pass.

    It compares the lines, not the rendered images. The split belongs to the drawing and changes
    nothing else, and the lines are drawn by Freestyle, alike from run to run, but the images are
    not: the same build renders alike within a run (#32: B twice, 0 pixels apart by more than 8/255,
    and the two builds 3), yet one run in several has had 0.7% of B's pixels differ over the
    structure's shading, enough to fail the old test of the whole image at 0.1%, as the render noise
    alone can at 16 samples. A line pixel (alpha over a quarter) of either drawing with no line
    pixel of the other within a pixel of it is stray: fewer than SPLIT_STRAY may be, at either stop.
    Splitting the mesh moves where the hidden lines' dashes start, so a plain count of differing
    pixels would count the dashes (some 330 at A), and so the hidden lines are drawn unbroken for
    this test (#76); a ring at the split is new line, away from the others (left drawn, 29 stray
    pixels at A and 23 at B, where the drawings otherwise have 1 and 0). It tests the lines only: a seam in the shading at the split would show in the whole images'
    count of differing pixels, which is printed as a guide, but does not fail the check. The
    one-pixel tolerance absorbs the lines' anti-aliasing at this width (640); changing it may need
    the tolerance, or SPLIT_STRAY, revisited. It renders at 64 samples (Claude, 2026-12-08: at 16 the
    noise alone failed the old test)."""
    from engines import spin
    renders = {}
    for split in (False, True):
        scene = build_scene(width, samples, split=split)
        nt = compositor(scene.sc)
        strokes = next(n for n in nt.nodes if n.type == 'R_LAYERS' and n.layer == 'lines')
        save = nt.nodes.new('CompositorNodeOutputFile')
        save.directory = out
        save.format.media_type = 'IMAGE'
        save.format.file_format = 'PNG'
        save.format.color_mode = 'RGBA'
        save.file_output_items.new('RGBA', 'lines')
        nt.links.new(strokes.outputs['Freestyle'], save.inputs['lines'])
        # The hidden lines are drawn unbroken here (#76): splitting the mesh moves where a line's
        # dashes start, by up to half a dash, which the one-pixel tolerance below does not absorb
        # on every line (the fuselage's side under the wing, since the cab was reshaped).
        for style in bpy.data.linestyles:
            if style.use_dashed_line:
                style.dash1, style.gap1 = 10000, 0
        for stop in ('drawing', 'structure'):
            go_to(scene.sc, scene.stop_frame[stop])
            spin.flags(scene.sc)  # the propellers' blur, on them alone
            name = f'{stop}-{"split" if split else "whole"}'
            save.file_name = f'lines-{name}-'
            path = os.path.join(out, f'{name}.png')
            scene.sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            lines = os.path.join(out, f'lines-{name}.png')
            os.replace(os.path.join(out, f'lines-{name}-lines.png'), lines)
            renders[stop, split] = path, lines

    def drawn(path):
        """The drawing's line pixels, (x, y)."""
        im = bpy.data.images.load(path)
        w, px = im.size[0], im.pixels[:]
        return {(i % w, i // w) for i in range(len(px) // 4) if px[4 * i + 3] > 0.25}

    def stray(a, b):
        """a's pixels with none of b's within a pixel."""
        return [(x, y) for x, y in a if not any((x + dx, y + dy) in b for dx in (-1, 0, 1) for dy in (-1, 0, 1))]

    ok = True
    for stop in ('drawing', 'structure'):
        (whole, lw), (split, ls) = renders[stop, False], renders[stop, True]
        a, b = drawn(lw), drawn(ls)
        bad = max(len(stray(a, b)), len(stray(b, a)))
        passed = bad < SPLIT_STRAY
        ok &= passed
        pa, pb = (bpy.data.images.load(p).pixels[:] for p in (whole, split))
        n = len(pa) // 4
        rendered = sum(1 for i in range(n) if max(abs(pa[4 * i + c] - pb[4 * i + c]) for c in range(3)) > 8 / 255)
        print(f'split {stop}: {bad} stray line pixels of {len(a)}: {"pass" if passed else "FAIL"} '
              f'(the rendered images: {rendered} of {n} pixels differ by more than 8/255, {100 * rendered / n:.3f}%)')
    return ok


def commit():
    """The git commit the script is run from, with whether the work tree differs from it, or None."""
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        rev = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=here, capture_output=True, text=True, check=True)
        dirty = subprocess.run(['git', 'status', '--porcelain'], cwd=here, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return rev.stdout.strip() + ('+changes' if dirty.stdout.strip() else '')


def write_frames(sc, a, stop_frame, fr, loop_ranges):
    """The masters of the stills, every move's frames and the loops, for scripts/encode-frames.mjs
    to scale and encode into the frames the page plays (issue #35; the plan, The render pipeline).

    Lossless 16-bit PNG in OUT/masters/: stills/<stop>.png and loops/<stop>/<nnn>.png at --width,
    moves/<name>/<nnn>.png at --move-width. A move's frames are the ones between its two stills,
    numbered from 001, and play at 24 frames a second, as rendered. sequence.json says what the
    whole set is, whatever part of it this run renders, and render-log.jsonl gets a line for every
    frame rendered. A frame is written under another name and renamed when it is whole, so a
    render that is stopped leaves no half-written master, and --resume skips the masters already
    there.
    """
    from engines import spin
    from surroundings import common as surroundings_common
    out = os.path.join(a.out, 'masters')
    os.makedirs(out, exist_ok=True)
    settings = sc.render.image_settings
    settings.media_type = 'IMAGE'  # Blender 5: before file_format
    settings.file_format = 'PNG'
    settings.color_mode = 'RGB'
    settings.color_depth = '16'
    settings.compression = 15  # of 100: quick to write, and the masters are not kept for long

    sequence = {
        'format': 1,
        'aspect': ASPECT,
        'fps': sc.render.fps,
        'widths': {'still': a.width, 'move': a.move_width},
        'stops': STOPS,
        'moves': [{
            'from': src, 'to': dst, 'name': name,
            'frames': n - 1,
            'ms': round(n * 1000 / sc.render.fps),
        } for src, dst, name, n in MOVES],
        'loops': [{
            'stop': lp['stop'],
            'frames': lp['last'] - lp['first'] + 1,
            'ms': round((lp['last'] - lp['first'] + 1) * 1000 / sc.render.fps),
        } for lp in loop_ranges],
        'samples': a.samples,
        'lines': a.lines,
        'commit': commit(),
    }
    described = os.path.join(out, 'sequence.json')
    if a.resume and os.path.exists(described):
        with open(described) as fh:
            before = json.load(fh)
        differs = [k for k in sequence if k != 'commit' and before.get(k) != sequence[k]]
        if differs:
            sys.exit(f'--resume: the masters in {out} were rendered with another {", ".join(differs)} '
                     f'({", ".join(f"{k} {before.get(k)}" for k in differs)}). Give the same options, '
                     'another --out, or drop --resume to render them again.')
        if before.get('commit') != sequence['commit']:
            print(f'--resume: the masters in {out} were started at commit {before.get("commit")}, and this is '
                  f'{sequence["commit"]}: the frames already there are kept as they are')
    with open(described, 'w') as fh:
        json.dump(sequence, fh, indent=2)

    def size(width):
        sc.render.resolution_x = width
        sc.render.resolution_y = round(width / ASPECT / 2) * 2
        line_scale(sc)
        surroundings_common.dice(sc)  # the relief's faces, by the frame's width

    def render(frame, *path):
        master = os.path.join(out, *path)
        if a.resume and os.path.exists(master):
            print(f'kept {master}')
            return
        os.makedirs(os.path.dirname(master), exist_ok=True)
        started = time.monotonic()
        go_to(sc, frame)
        spin.flags(sc)  # the propellers' blur, on them alone, whatever was added since
        part = master[:-len('.png')] + '.part.png'
        sc.render.filepath = part
        bpy.ops.render.render(write_still=True)
        os.replace(part, master)
        seconds = round(time.monotonic() - started, 1)
        with open(os.path.join(out, 'render-log.jsonl'), 'a') as fh:
            fh.write(json.dumps({
                'master': '/'.join(path), 'frame': frame, 'width': sc.render.resolution_x,
                'samples': a.samples, 'lines': a.lines, 'seconds': seconds,
                'machine': platform.node(), 'commit': sequence['commit'],
            }) + '\n')
        print(f'wrote {master} in {seconds} s', flush=True)

    size(a.width)
    for stop in a.stops:
        render(stop_frame[stop], 'stills', f'{stop}.png')
    size(a.move_width)
    for name in a.moves:
        m = fr[name]
        for i, f in enumerate(range(m['first'], m['last'] + 1), start=1):
            render(f, 'moves', name, f'{i:03}.png')
    size(a.width)
    for lp in loop_ranges:
        if lp['stop'] not in a.loops:
            continue
        for i, f in enumerate(range(lp['first'], lp['last'] + 1), start=1):
            render(f, 'loops', lp['stop'], f'{i:03}.png')
    print(f'the masters are in {out}: encode them with npm run frames:encode')


if __name__ == '__main__':
    sys.modules['aircraft'] = sys.modules['__main__']  # flight_deck's modules import from it
    main()
