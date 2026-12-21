"""The main landing gear (#32): airframe, built at D in the skin group and drawn by its own edges
until then (engines.Engines.add(..., drawn=True)). The tailwheel stays the blockout's, in
aircraft.py.

Fitted by eye to photographs of 5-ATs (plan, "The engines, propellers and landing gear (#32)"):
N9637's front view and NC9645's side and three-quarter views. In the level airframe's frame
(metres; nose +y, span x, up z), each side, under its wing engine:

- the knuckle ('gear_<side>_axle', with the axle): a forged block KNUCKLE_IN inboard of the engine's
  centreline, at the axle's height (WHEEL_R) and place along y (WHEEL_Y), which every member meets;
  the axle runs outboard from it through the wheel, held by its nut on a washer; the axle ends
  inside the nut, so no two flat faces along it lie in one plane (#103). The 5-AT's axle is
  split: the knuckle swings on the radius rods, and the shock strut carries it.
- the shock strut: an oleo, nearly upright from ahead, and from the side running down and forward
  from the nacelle's 'shock' joint (nacelle.joints()) under its firewall frame to the knuckle, its
  foot 0.25 m ahead of its top. The cylinder ('gear_<side>_shock'): an eye on the joint's fitting,
  the painted barrel and its gland nut, in a streamlined fairing that narrows in a cone at its
  foot; and the polished piston ('gear_<side>_piston') below it, which slides in the barrel, to a
  fork on the knuckle.
- the leg ('gear_<side>_leg'): a streamlined tube from the knuckle up and aft to the nacelle's
  'leg' joint, under its rear frame, taking the drag.
- the radius rods ('gear_<side>_radius_rod_fore' and '_aft'): a V of tubes from the knuckle inboard and up to the
  fuselage's lower longeron at the frames nearest RODS_SPREAD ahead of and behind the axle
  (longeron_ends()), clear of the nacelle's brace, which takes the frame between them. As N9637's
  and NC9645's front views show them (Claude, 2026-12-09, for Robert's review): round tubes about
  6 cm across, a third as wide again as the blockout's, each with three collars along it, tapering
  at both ends into rod ends, the fuselage's in a forked fitting bolted across. The gear's struts
  to the fuselage are faired, as on some Trimotors (Robert, 2026-12-09): each in a streamlined
  sheath short of its rod ends.
- the wheel ('gear_<side>_wheel'): a pressed disc wheel on the axle, its rim under the tyre, its
  brake drum inboard; round its hub's boss a flat flange, with a circle of bolts through it into
  the drum (HUB_BOLTS; Robert, 2026-12-11, #103; eight of them, Robert, 2026-12-12). They are
  fasteners hung from the gear's anchor, so, like every bolt, they are in no drawing. The brake's
  backing plate ('gear_<side>_brake') is fixed on the axle inside the drum's open side.
- the tyre ('gear_<side>_tyre', marked 'tyre', which tyres() finds): a 36 x 8 in tyre of the
  period, WHEEL_R by TYRE_W (layout.py). Its relief is cut into that outline and turned with it
  (Robert, 2026-12-11, #103: 'more texture'; the pattern is Claude's call): a ribbed tread,
  its grooves cut square; on each sidewall a rib at the shoulder, two rings and a band at the
  bead. It carries no lettering and no maker's name. Its rubber is its own material ('main_tyre',
  materials.py). The drawing does not draw the relief: the tyre is in no lines, and a clear
  stand-in ('drawn gear_<side>_tyre', tyre_standin()), the plain outline, is drawn in its place,
  as the skin's and the engines' are (plan, "Drawn and real").

In the engine loops the gear takes the airframe's shake (absorb()): the knuckles, axles, wheels,
tyres and pistons hang from 'gear anchor', which keeps them on the ground; the cylinders, the legs
and the radius rods hang from pivots (pivot()) that turn them to follow.

Steel tubes painted with aluminium, as the nacelles' struts are, the piston polished, the brake
enamelled grey.
"""

import math

import bpy
from mathutils import Matrix, Quaternion, Vector

import aircraft
from . import check
from .layout import ENGINE_X, TYRE_W, WHEEL_R, WHEEL_Y, WHEELS
from .nacelle import block, joints, streamline, strut
from .radial import Part

SIDES = (('left', -1), ('right', 1))

KNUCKLE_IN = 0.08  # the knuckle's centre inboard of the engine's centreline
KNUCKLE = (0.05, 0.06, 0.06)  # its half sizes: across, along, up
AXLE_R = 0.03
LEG = (0.085, 0.036)  # the leg's streamlined section: chord, thickness
ROD_R = 0.031  # the radius rods' tubes: about 6 cm across in the photographs
ROD_END = (0.015, 0.06, 0.13)  # their rod ends' radius and length, and where the taper reaches ROD_R
COLLARS = ((0.3, 0.5, 0.7), 0.005, 0.03)  # the collars: where along each rod, how proud, how long
ROD_FORK = (0.075, 0.042, 0.036)  # the fuselage's forked fitting: half sizes along the rod, across, up
# The radius rods' fairings: the gear's struts to the fuselage are faired, as on some Trimotors
# (Robert, 2026-12-09): a streamlined sheath round each tube, its nose forward, its chord and
# thickness, and how far short of each rod end's taper it stops, so the rod ends and the forked
# fittings show.
ROD_FAIRING = (0.17, 0.082)
ROD_FAIRING_SHORT = 0.04
RODS_SPREAD = 0.95  # how far ahead of and behind the axle the radius rods meet the longeron, about

# The shock strut, along its axis from the joint (metres): the eye's boss across the fitting, the
# barrel's radius and where it ends, the gland nut's, and the piston's radius.
EYE = (0.032, 0.07)  # radius, length across
BARREL_R, BARREL_END = 0.065, 0.62
GLAND = (0.073, 0.045)  # radius, length
PISTON_R = 0.034
PISTON_TOP = BARREL_END - 0.10  # where the piston starts inside the barrel: deep enough never to come out
# The fairing round the barrel (Claude, 2026-12-09, from N9637's and NC9645's photographs, for
# Robert's review): its streamlined section's chord and thickness, and its stations along the axis
# from the joint, (where, the section's scale, how far it has become the cone's round end, 0 to 1):
# rounded in at the top, the full section down past the gland nut, then a cone to the piston.
FAIRING = (0.30, 0.16)
FAIRING_STATIONS = ((0.075, 0.45, 0.0), (0.10, 0.8, 0.0), (0.15, 1.0, 0.0), (0.675, 1.0, 0.0), (0.715, 1.0, 0.4),
                    (0.755, 1.0, 0.75), (0.79, 1.0, 1.0))

# In the loops (absorb()): how far the tyres give at most as the airframe comes down on them.
SQUASH = 0.003

# The wheel's hub, outboard of the wheel's middle (metres): where its end face is, which the axle's
# washer sits on; the flat flange round its boss, (from, to) by radius and where its face is; and
# the bolts through the flange into the brake drum: how many, their circle's radius, their heads
# across the corners, and their grip, which puts their nuts inside the drum.
HUB_END = 0.115
FLANGE = (0.082, 0.138, 0.058)
HUB_BOLTS = (8, 0.110, 0.018)
HUB_GRIP = 0.118
# The axle's nut and the washer under it: (radius, thickness), the nut's radius to its corners.
# Each is let LET_IN into what it sits on, and the axle ends AXLE_SHORT inside the nut's outer
# face, so no two flat faces along the axle lie in one plane: two that do are drawn differently by
# each machine's ray tracer (plan, "The gear's axle differs between the machines").
WASHER = (0.048, 0.006)
NUT = (0.045, 0.020)
LET_IN = 0.002
AXLE_SHORT = 0.005

# The tyre's section. Its outline is a rounded oblong from its bead seat on the rim (BEAD_R) to
# WHEEL_R, TYRE_W across, SQUARE between an ellipse (1) and a box (0). The relief is cut into the
# outline and never stands outside it, so the crown stays at WHEEL_R, where the tyre stands on the
# ground and the chocks meet it, and the widest point at TYRE_W.
BEAD_R = 0.254
SQUARE = 2 / 2.6
# The tread's grooves each side of its middle rib, cut square: (centre across, width, depth).
GROOVES = ((0.019, 0.006, 0.005), (0.054, 0.006, 0.004))
# Each sidewall's channels, by radius from the shoulder down, (from, to, depth): what stands between
# them is the rib at the shoulder, two rings above the bead, and the band at the bead, against the
# rim's flange.
CHANNELS = ((0.4365, 0.4310, 0.002), (0.4180, 0.4130, 0.002),
            (0.3270, 0.3220, 0.002), (0.3160, 0.3110, 0.002), (0.3050, 0.3000, 0.002), (0.2950, 0.2900, 0.002))
TYRE_STEPS = 144  # round the wheel
# The tyre's stand-in in the drawing: the plain outline, this far outside it, so the tyre's own
# surface never hides its lines.
STANDIN_OUT = 0.002


def knuckle_centre(s):
    """The knuckle's centre on the side s (-1 left, 1 right)."""
    return Vector((s * (ENGINE_X - KNUCKLE_IN), WHEEL_Y, WHEEL_R))


def wheel_centre(s):
    return Vector((s * WHEELS[0], WHEEL_Y, WHEEL_R))


def longeron_ends(name):
    """Where name's radius rods meet the fuselage's lower longeron, ahead first: the longeron's
    centre at the frames nearest RODS_SPREAD ahead of and behind the axle (as the nacelle's brace
    meets it)."""
    ys = aircraft.frame_ys()
    out = []
    for want in (WHEEL_Y + RODS_SPREAD, WHEEL_Y - RODS_SPREAD):
        y = min(ys, key=lambda v: abs(v - want))
        ring, at = aircraft.inset_ring(y, aircraft.frame_gap(y) + 0.004 + aircraft.LOWER_LONGERON / 2)
        out.append(Vector(ring[at['floor port' if name == 'left' else 'floor starboard']]))
    return out


def along(verts, start, axis):
    """Moves verts, made along z from the origin, to run from start along axis."""
    m = Matrix.Translation(start) @ axis.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for v in verts:
        v.co = m @ v.co


def pivot(o, at, aim, parent, stretch=False):
    """Hangs o from an empty, 'o pivot', at the point at (in the level airframe's frame), its z
    towards the point aim, which o's other end meets; the empty hangs from parent, the attitude
    empty or the gear's anchor. o keeps its place and its mesh (whose noise is in its own
    coordinates), so the stills are as before; in the loops absorb() turns the empty so o follows
    its other end, and with stretch scales it along its length to reach it. Returns the empty."""
    turn = Vector((0, 0, 1)).rotation_difference(aim - at)
    e = bpy.data.objects.new(f'{o.name} pivot', None)
    o.users_collection[0].objects.link(e)
    e.parent = parent
    e.rotation_mode = 'QUATERNION'
    e.location, e.rotation_quaternion = at, turn
    e['gear_pivot'], e['aim'], e['rest'], e['stretch'] = True, aim, turn, stretch
    o.parent = e
    o.matrix_parent_inverse = (Matrix.Translation(at) @ turn.to_matrix().to_4x4()).inverted()
    return e


def fairing_section(size=FAIRING, n=24):
    """A fairing's section, (across, along) points round its outline, the member's axis at the
    origin and its rounded nose ahead (+along): a streamlined section size (chord, thickness),
    its thickest part on the axis."""
    chord, thick = size
    return [(u, v - (0.5 - 0.3) * chord) for u, v in streamline(chord, thick, n // 2)]


def shock(eng, name, s):
    """The shock strut from the 'shock' joint down to the knuckle, in two: the cylinder
    ('gear_<side>_shock'), fixed to the nacelle's joint, with its fairing; and the piston
    ('gear_<side>_piston'), fixed to the knuckle, which slides in it as the airframe shakes in the
    loops (absorb()). Each hangs from a pivot (pivot()), at the joint and at the knuckle."""
    top = joints()[name]['shock']
    foot = knuckle_centre(s) + Vector((0, 0, KNUCKLE[2] - 0.01))
    axis = (foot - top).normalized()
    length = (foot - top).length
    p = Part(['strut'])
    # The eye: a boss across the fitting, on the joint's bolt.
    p.lathe('strut', [(EYE[0], -EYE[1] / 2), (EYE[0], EYE[1] / 2)], 24, 'X', centre=top, caps=True)
    # The neck, the barrel and its gland nut, turned round the axis.
    barrel = [(0.026, 0.0), (0.026, 0.07), (0.05, 0.09), (BARREL_R, 0.13), (BARREL_R, BARREL_END),
              (GLAND[0], BARREL_END), (GLAND[0], BARREL_END + GLAND[1]), (PISTON_R + 0.004, BARREL_END + GLAND[1] + 0.006)]
    along(p.lathe('strut', barrel, 32, 'Z', caps=True), top, axis)
    # The fairing round the barrel, as the photographs show it: streamlined, its nose forward,
    # rounded in at its top, and narrowing below the gland nut in a cone to the piston.
    ahead = Vector((0, 1, 0))
    chord = (ahead - axis * ahead.dot(axis)).normalized()
    m = Matrix((chord.cross(axis), chord, axis)).transposed().to_4x4()
    m.translation = top
    section = fairing_section()
    tip = PISTON_R + 0.006
    outlines = []
    for h, k, cone in FAIRING_STATIONS:
        pts = []
        for u, v in section:
            r = math.hypot(u, v)
            pts.append(((1 - cone) * k * u + cone * tip * u / r, (1 - cone) * k * v + cone * tip * v / r))
        outlines.append((pts, h))
    for v in p.rings('strut', outlines):
        v.co = m @ v.co
    cylinder = eng.add(p.object(f'gear_{name}_shock', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)
    pivot(cylinder, top, foot, eng.parent)
    # The piston, polished, from well inside the barrel, so it never comes out of it, down to the
    # fork on the knuckle.
    p = Part(['strut', 'polished'])
    along(p.lathe('polished', [(PISTON_R, PISTON_TOP), (PISTON_R, length - 0.07)], 32, 'Z', caps=True), top, axis)
    along(p.lathe('strut', [(0.042, length - 0.09), (0.046, length - 0.07), (0.046, length + 0.02)], 24, 'Z',
                     caps=True), top, axis)
    piston = eng.add(p.object(f'gear_{name}_piston', eng.mats, eng.airframe, eng.anchor), 'airframe', drawn=True)
    pivot(piston, foot, top, eng.anchor)
    return [cylinder, piston]


def axle(eng, name, s):
    """The knuckle and the axle through the wheel, with its washer and nut on the hub's end. The
    washer is let into the hub's end and the nut into the washer, and the axle ends inside the nut,
    short of its outer face: no two of their flat faces share a plane (HUB_END's comment)."""
    k = knuckle_centre(s)
    c = wheel_centre(s)
    p = Part(['strut'])
    block(p, 'strut', k, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), KNUCKLE)
    hub = abs(c.x - k.x) + HUB_END  # the hub's end face, from the knuckle
    washer = (hub - LET_IN, hub + WASHER[1])
    nut = (washer[1] - LET_IN, washer[1] - LET_IN + NUT[1])
    p.lathe('strut', [(AXLE_R, 0.0), (AXLE_R, s * (nut[1] - AXLE_SHORT))], 24, 'X', centre=k, caps=True)
    p.lathe('strut', [(WASHER[0], s * washer[0]), (WASHER[0], s * washer[1])], 32, 'X', centre=k, caps=True)
    p.lathe('strut', [(NUT[0], s * nut[0]), (NUT[0], s * nut[1])], 6, 'X', centre=k, caps=True)
    # The bolts through the knuckle: the shock strut's fork and the leg's foot.
    for dy in (0.02, -0.03):
        eng.anchored.bolt(Vector((k.x - s * KNUCKLE[0], k.y + dy, k.z + 0.03)), Vector((s, 0, 0)), 2 * KNUCKLE[0])
    return eng.add(p.object(f'gear_{name}_axle', eng.mats, eng.airframe, eng.anchor), 'airframe', drawn=True)


def leg(eng, name, s):
    """The leg: a streamlined tube from the knuckle up and aft to the 'leg' joint."""
    foot = knuckle_centre(s) + Vector((0, -0.03, 0.03))
    top = joints()[name]['leg']
    o = strut(eng, f'gear_{name}_leg', foot, top, LEG)
    pivot(o, top, foot, eng.parent, stretch=True)
    return o


def radius_rods(eng, name, s):
    """The V of radius rods from the knuckle's inboard face to the lower longeron, one object each
    ('gear_<side>_radius_rod_fore' and '_aft'), each hung from a pivot at the longeron: a tube
    turned along its axis, tapering at both ends into a rod end, with its collars, its streamlined
    fairing (ROD_FAIRING), and the fuselage's forked fitting round its end, bolted across."""
    start = knuckle_centre(s) + Vector((-s * (KNUCKLE[0] - 0.01), 0, 0))
    r_end, l_end, l_taper = ROD_END
    at, proud, wide = COLLARS
    out = []
    for end, which in zip(longeron_ends(name), ('fore', 'aft')):
        p = Part(['strut'])
        axis = (end - start).normalized()
        n = (end - start).length
        rod = [(r_end, 0.0), (r_end, l_end), (ROD_R, l_taper), (ROD_R, n - l_taper - 0.03), (r_end, n - l_end - 0.03),
               (r_end, n)]
        along(p.lathe('strut', rod, 16, 'Z', caps=True), start, axis)
        for t in at:
            h = t * n
            band = [(ROD_R + proud - 0.002, h - wide / 2), (ROD_R + proud, h - wide / 2 + 0.003),
                    (ROD_R + proud, h + wide / 2 - 0.003), (ROD_R + proud - 0.002, h + wide / 2)]
            along(p.lathe('strut', band, 16, 'Z', caps=True), start, axis)
        # The fairing, from short of the knuckle's rod end to short of the fork, its ends rounded in.
        h0, h1 = l_taper + ROD_FAIRING_SHORT, n - l_taper - 0.03 - ROD_FAIRING_SHORT
        section = fairing_section(ROD_FAIRING)
        stations = ((h0, 0.6), (h0 + 0.025, 1.0), (h1 - 0.025, 1.0), (h1, 0.6))
        sheath = p.rings('strut', [([(k * u, k * v) for u, v in section], h) for h, k in stations])
        ahead = Vector((0, 1, 0))
        chord = (ahead - axis * ahead.dot(axis)).normalized()
        m = Matrix((chord.cross(axis), chord, axis)).transposed().to_4x4()
        m.translation = start
        for v in sheath:
            v.co = m @ v.co
        across = axis.cross(Vector((0, 0, 1))).normalized()
        up = across.cross(axis).normalized()
        centre = end - axis * (ROD_FORK[0] - 0.01)
        block(p, 'strut', centre, (axis, across, up), ROD_FORK)
        eng.fast.bolt(centre - axis * 0.02 - across * ROD_FORK[1], across, 2 * ROD_FORK[1])
        o = eng.add(p.object(f'gear_{name}_radius_rod_{which}', eng.mats, eng.airframe, eng.parent), 'airframe',
                    drawn=True)
        pivot(o, end, start, eng.parent, stretch=True)
        out.append(o)
    return out


def wheel(eng, name, s):
    """The wheel: hub, dished disc and rim, turned round the axle, and the brake drum inboard; the
    bolts through the hub's flange (hub_bolts()); and the brake's backing plate, fixed on the
    axle."""
    c = wheel_centre(s)
    lo, hi, face = FLANGE
    # (radius, across from the wheel's middle, outboard positive), round from the hub's bore. The
    # dish runs in from the rim to the flange, a flat ring standing a little proud of it round the
    # boss.
    disc = [(AXLE_R + 0.005, -0.10), (0.065, -0.10), (0.065, -0.035), (0.225, -0.07), (0.245, -0.088),
            (0.275, -0.088), (0.275, -0.078), (BEAD_R - 0.004, -0.07), (BEAD_R - 0.004, 0.07), (0.275, 0.078),
            (0.275, 0.088), (0.245, 0.088), (0.225, 0.07), (hi + 0.003, 0.0532), (hi, face), (lo, face),
            (0.075, face + 0.008), (0.075, 0.105), (0.05, HUB_END), (AXLE_R + 0.005, HUB_END)]
    drum = [(0.06, -0.125), (0.16, -0.125), (0.165, -0.12), (0.165, -0.05), (0.06, -0.05)]
    p = Part(['strut', 'case'])
    p.lathe('strut', [(r, s * u) for r, u in disc], 96, 'X', centre=c, closed=True)
    p.lathe('case', [(r, s * u) for r, u in drum], 96, 'X', centre=c, closed=True)
    out = [eng.add(p.object(f'gear_{name}_wheel', eng.mats, eng.airframe, eng.anchor), 'airframe', drawn=True)]
    hub_bolts(eng, s)
    p = Part(['case'])
    plate = [(AXLE_R, -0.14), (0.17, -0.14), (0.17, -0.13), (0.10, -0.128), (AXLE_R, -0.128)]
    p.lathe('case', [(r, s * u) for r, u in plate], 48, 'X', centre=c, closed=True)
    out.append(eng.add(p.object(f'gear_{name}_brake', eng.mats, eng.airframe, eng.anchor), 'airframe', drawn=True))
    return out


def hub_bolts(eng, s):
    """The bolts through the hub's flange into the brake drum, HUB_BOLTS of them evenly round
    their circle, none at the top: heads and washers outboard on the flange's face, nuts inside
    the drum (a solid here, so they are not seen). Fasteners hung from the gear's anchor
    (eng.anchored), as the knuckle's bolts are, so they stay with the wheel in the loops: built
    as instances in 'engine fasteners', which no drawing draws and the composite lines leave out
    altogether."""
    c = wheel_centre(s)
    count, circle, size = HUB_BOLTS
    for i in range(count):
        a = 2 * math.pi * (i + 0.5) / count
        head = c + Vector((s * FLANGE[2], circle * math.cos(a), circle * math.sin(a)))
        eng.anchored.bolt(head, Vector((-s, 0, 0)), HUB_GRIP, size)


def tyre_outline(a):
    """The tyre's plain outline a radians round its section from the middle of its tread, outboard
    first: the point, (radius, across), and the unit normal there, pointing into the rubber."""
    rc, hh, hw = (BEAD_R + WHEEL_R) / 2, (WHEEL_R - BEAD_R) / 2, TYRE_W / 2
    c, sn = math.cos(a), math.sin(a)
    p = (rc + hh * math.copysign(abs(c) ** SQUARE, c), hw * math.copysign(abs(sn) ** SQUARE, sn))
    # Along the outline, scaled so it is finite at the crown and at the widest point.
    t = (-hh * sn * abs(sn) ** (1 - SQUARE), hw * c * abs(c) ** (1 - SQUARE))
    k = math.hypot(*t)
    return p, (-t[1] / k, t[0] / k)


def tyre_cuts():
    """The relief cut into the tyre's outboard half, from the middle of its tread to the middle of
    its bead: each groove (GROOVES) and channel (CHANNELS) as (from, to, depth), from and to in
    radians round the outline (tyre_outline())."""
    rc, hh, hw = (BEAD_R + WHEEL_R) / 2, (WHEEL_R - BEAD_R) / 2, TYRE_W / 2

    def across(u):
        return math.asin((u / hw) ** (1 / SQUARE))

    def radius(r):
        a = math.acos((abs(r - rc) / hh) ** (1 / SQUARE))
        return a if r >= rc else math.pi - a

    return ([(across(u - w / 2), across(u + w / 2), d) for u, w, d in GROOVES]
            + [(radius(r0), radius(r1), d) for r0, r1, d in CHANNELS])


def tyre_section(relief=True, out=0.0, step=math.radians(2)):
    """The tyre's section, (radius, across) round from the middle of its tread, outboard first: its
    outline (tyre_outline()) with the relief (tyre_cuts()) cut square into it, each wall straight
    in along the outline's normal, and the same on the inboard half. relief=False gives the plain
    outline, and out pushes every point that far outside it, for the drawing's stand-in. Points
    are no more than step radians apart round the outline."""
    knots = [(0.0, 0.0)]  # (radians round, depth below the outline), with two at each wall
    for a0, a1, d in sorted(tyre_cuts()) if relief else ():
        assert knots[-1][0] < a0 < a1 < math.pi, 'the cuts overlap, or leave the half section'
        knots += [(a0, 0.0), (a0, d), (a1, d), (a1, 0.0)]
    knots.append((math.pi, 0.0))
    half = []
    for (a0, d0), (a1, d1) in zip(knots, knots[1:]):
        half.append((a0, d0))
        n = math.ceil((a1 - a0) / step)
        half += [(a0 + (a1 - a0) * i / n, d0) for i in range(1, n)]  # none along a wall, where n is 0
    half.append(knots[-1])
    pts = []
    for a, d in half:
        (r, u), (nr, nu) = tyre_outline(a)
        pts.append((r + nr * (d - out), u + nu * (d - out)))
    return pts + [(r, -u) for r, u in reversed(pts[1:-1])]


def tyre(eng, name, s):
    """The tyre on the wheel's rim, marked 'tyre', in its own rubber (materials.py, 'main_tyre'),
    and its stand-in in the drawing (tyre_standin()): the tyre itself is in no lines."""
    p = Part(['main_tyre'])
    p.lathe('main_tyre', [(r, s * u) for r, u in tyre_section()], TYRE_STEPS, 'X', centre=wheel_centre(s), closed=True)
    o = p.object(f'gear_{name}_tyre', eng.mats, eng.airframe, eng.anchor)
    o['tyre'] = True
    tyre_standin(eng, o, s)
    return eng.add(o, 'airframe')


def tyre_standin(eng, o, s):
    """The drawing's stand-in for the tyre o, 'drawn <its name>': the tyre's plain outline,
    STANDIN_OUT outside it, with clear faces, hung from the gear's anchor as the tyre is, among the
    engines' stand-ins ('engine stand-ins' under 'lines') and in the skin group's lines, so it is
    drawn until D as the tyre was before it had relief, and goes with the engines' stand-ins once
    nothing is drawn (aircraft.build_scene()). Freestyle would draw every groove's edges, as it
    would every ridge of the skin (plan, "Drawn and real"). It is not marked 'tyre'."""
    p = Part(['drawn'])
    p.lathe('drawn', [(r, s * u) for r, u in tyre_section(relief=False, out=STANDIN_OUT, step=math.radians(4))],
            96, 'X', centre=wheel_centre(s), closed=True)
    standin = p.object(f'drawn {o.name}', eng.mats, eng.standins, eng.anchor)
    eng.lines.objects.link(standin)
    return standin


def build(eng):
    """Each side's gear: the shock strut, the leg, the radius rods, the knuckle and axle, the wheel
    and its brake, and the tyre; and the gear's anchor (eng.anchor), an empty under the attitude
    empty from which the knuckles, axles, wheels, brakes, tyres and pistons hang, and the knuckles'
    and the hubs' bolts (eng.anchored), which absorb() keeps on the ground in the loops. Returns
    every mesh but the tyres' stand-ins, which only the drawing has."""
    eng.anchor = bpy.data.objects.new('gear anchor', None)
    eng.airframe.objects.link(eng.anchor)
    eng.anchor.parent = eng.parent
    out = []
    for name, s in SIDES:
        out += shock(eng, name, s) + [leg(eng, name, s)] + radius_rods(eng, name, s) + [axle(eng, name, s)]
        out += wheel(eng, name, s)
        out.append(tyre(eng, name, s))
    return out


def tyres():
    """The main wheels' tyres in the current scene, marked 'tyre' (the placeholder's wheels too):
    not those of an earlier build left in Blender's data."""
    return [o for o in bpy.context.scene.objects if o.get('tyre')]


def checks():
    """The gear's own checks, at the current frame: the tyres stand on the ground; each shock strut
    and leg meets its nacelle's fitting and the knuckle, and each V of radius rods the knuckle and
    the fuselage's lower longeron; and each tyre clears the struts, the brake and the nacelle."""
    bad = [f'{n} is off the ground' for n in check.grounded(tyres())]
    obj = bpy.context.scene.objects  # this build's, as tyres()
    if 'gear_left_axle' not in obj:
        return bad  # built as its placeholder
    longerons = obj['fuselage_lower_longerons']
    for name, _ in SIDES:
        axle_o = obj[f'gear_{name}_axle']
        # none with the nacelle as its placeholder
        fittings = obj.get(f'nacelle_{name}_gear_fittings')
        pairs = [(f'gear_{name}_{a}', b) for a, b in (('shock', 'fittings'), ('piston', 'axle'), ('piston', 'shock'),
                                                       ('leg', 'fittings'), ('leg', 'axle'))]
        pairs += [(f'gear_{name}_radius_rod_{w}', t) for w in ('fore', 'aft') for t in ('axle', 'longerons')]
        targets = {'fittings': fittings, 'axle': axle_o, 'shock': obj[f'gear_{name}_shock'], 'longerons': longerons}
        for a, b in pairs:
            o, target = obj[a], targets[b]
            if target and not check.joined(o, target):
                bad.append(f'{o.name} does not meet {target.name}')
        others = [obj[f'gear_{name}_{n}'] for n in ('shock', 'piston', 'leg', 'radius_rod_fore', 'radius_rod_aft',
                                                     'brake')] + [obj[f'nacelle_{name}']]
        bad += [f'{a} touches {b}' for a, b in check.clear([obj[f'gear_{name}_tyre']], others, 0.01)]
    return bad


def squash(z, lowest):
    """How far the tyres give when the airframe has come down z metres below its rest in a loop
    (z negative): SQUASH where it is lowest, lowest metres down, in proportion above that; nothing
    when it is up."""
    return SQUASH * min(1.0, max(0.0, -z) / lowest) if lowest > 0 else 0.0


def squash_key(o, level):
    """Gives tyre o a shape key, 'squash', in which it has given SQUASH at the ground: its tread
    flattened up to SQUASH above its lowest point, and its sidewalls bulging out a little over the
    ground. level is the attitude empty's matrix at rest (the level airframe's frame, which o's
    mesh is in, to the world's), for where the ground is."""
    o.shape_key_add(name='Basis', from_mix=False)
    key = o.shape_key_add(name='squash', from_mix=False)
    up = level.to_3x3().inverted() @ Vector((0, 0, 1))
    heights = [(level @ v.co).z for v in o.data.vertices]
    low = min(heights)
    mid = sum((v.co.x for v in o.data.vertices), 0.0) / len(o.data.vertices)
    for v, h, k in zip(o.data.vertices, heights, key.data):
        h -= low
        bulge = 0.6 * SQUASH * max(0.0, 1 - h / 0.06) ** 2 * (v.co.x - mid) / (TYRE_W / 2)
        k.co = v.co + up * max(0.0, SQUASH - h) + Vector((bulge, 0, 0))
    o.data.shape_keys.use_relative = True
    return key


def absorb(att, shakes):
    """In the loops the gear takes the airframe's shake (Robert, 2026-12-09): the tyres stay on the
    ground and the airframe moves on them. shakes is the aircraft root's offset at each frame to key
    ({frame: world vector}, zero where it rests). At each, the anchor moves the knuckles, axles,
    wheels, tyres and pistons back by the shake, so they stay where they rest, and down by the
    tyres' give (squash()), which the tyres' shape keys take at the ground, so they stay on it;
    each cylinder turns about its joint and each piston about the knuckle, so the piston slides in
    the cylinder; and the leg and the radius rods turn about their joints on the airframe and
    stretch to stay on the knuckle: the V of rods and the leg make the knuckle a rigid tripod on the
    airframe, as modelled, so no true linkage lets the oleo travel (the most they stretch is in the
    plan). att is the attitude empty; the root moves only by location. Returns what it keys, as
    (datablock, data path) pairs, for spin.hold(). Does nothing with the gear's placeholder."""
    objs = bpy.context.scene.objects
    anchor = objs.get('gear anchor')
    if anchor is None:
        return []
    level = att.matrix_basis.copy()
    to_level = level.to_3x3().inverted()
    tyres_ = [objs[f'gear_{n}_tyre'] for n, _ in SIDES]
    blocks = [squash_key(t, level) for t in tyres_]
    pivots = [o for o in objs if o.get('gear_pivot')]
    lowest = max(0.0, -min(v.z for v in shakes.values()))
    for f, shake in sorted(shakes.items()):
        give = squash(shake.z, lowest)
        a = to_level @ (-Vector(shake) - Vector((0, 0, give)))
        anchor.location = a
        anchor.keyframe_insert('location', frame=f)
        for b in blocks:
            b.value = give / SQUASH
            b.keyframe_insert('value', frame=f)
        for e in pivots:
            at, aim = e.location, Vector(e['aim'])
            other = aim - a if e.parent is anchor else aim + a
            e.rotation_quaternion = (aim - at).rotation_difference(other - at) @ Quaternion(e['rest'])
            e.keyframe_insert('rotation_quaternion', frame=f)
            if e['stretch']:
                e.scale = (1, 1, (other - at).length / (aim - at).length)
                e.keyframe_insert('scale', frame=f)
    anchor.location = (0, 0, 0)
    out = [(anchor, 'location')] + [(t.data.shape_keys, 'key_blocks["squash"].value') for t in tyres_]
    for e in pivots:
        e.rotation_quaternion, e.scale = Quaternion(e['rest']), (1, 1, 1)
        out.append((e, 'rotation_quaternion'))
        if e['stretch']:
            out.append((e, 'scale'))
    return out
