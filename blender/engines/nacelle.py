"""The wing engines' nacelles, their struts and the engine gauges on them, and all three engine
mounts (#32): airframe, built at D in the skin group and drawn by their own edges until then
(engines.Engines.add(..., drawn=True)), but for the oil tanks, which are never seen.

Fitted by eye to photographs of 5-ATs (plan, "The engines, propellers and landing gear (#32)"):
N9637's front view and the City of Reno's and NC9645's three-quarter views. In the level airframe's
frame (metres; nose +y, span x, up z), for each wing engine, from its mount face aft:

- the mount ('mount_<name>', which eng.mounts holds): a welded ring of steel tube round the thrust
  line, its front face in the mount face (layout.MOUNT_Y), with eight bolting lugs inside it, which
  the engine's supercharger section's flange seats on, its accessory section behind them in the
  tubes' cage, and eight tubes (four Vs) back to the nacelle's firewall.
  The nose engine's is the same, its tubes back to the fuselage's foremost frame
  (layout.FIREWALL_Y), where the nose's firewall (#32's nose bay) will be.
- the fairing ('nacelle_<name>'): smooth beaten sheet, as the photographs show it, round behind the
  engine, open at the front round the mount, and tapering aft to a point behind the wing's second
  spar; its front edge rolled inwards round a wire and riveted to a front frame, an aluminium
  angle inside the sheet ('nacelle_<name>_lip'); the firewall across it FIREWALL_BACK behind the
  mount face, riveted round its edge, which closes the fairing's front until the engine is hung
  and which the mount's tubes stand on; two ring frames inside it, at the firewall and at
  REAR_FRAME, which the struts and the gear's fittings meet; and the oil tank behind the firewall.
- what passes through the firewall, as in the nose's bay (nose.py): the oil lines, the fuel line
  from a strainer on the firewall, the throttle and mixture rods and the ignition leads
  ('nacelle_<name>_lines', '_controls', '_leads'), each ending at a fitting beside the accessory
  of the engine's it serves (radial.port()), clear of the engine's accessory section, so the ring
  cowl hides them once it lands.
- the exhaust pipe ('exhaust_pipe_<name>', outside the 'nacelle_' names, which radial.checks()
  keeps the engines' exhausts clear of): from where the engine's outlet stub ends in the mount
  face (radial.outlet_end()), of the stub's radius, aft along the nacelle's lower outboard side,
  hung from it on two straps; a steel tube EXHAUST_WALL thick, sooted inside, its open end rolled
  over a bead, with a flange round its mouth in the mount face, which the stub lands on.
- the struts: streamlined steel tubes, two from each frame up to fittings under the wing's spars,
  the firewall's to the front spar and the rear frame's to the second, on the rib stations either
  side of the nacelle (an A from ahead, nearly upright from the side, as on N9637), and a brace
  from the firewall's frame inboard and down to the fuselage's lower longeron at the fuselage's
  frame nearest it. The main gear (#32's gear module) hangs from the fittings under the frames
  (joints()).
- the gauges: each wing engine's oil pressure and oil temperature, side by side on a bracket on
  its front inboard strut, each engine's facing the nearer seated pilot's eye (pilot_eye()), who
  reads them through the side window (flight_deck/instruments.json, "where": "nacelle", drawn as
  the panel's oil gauges are, with the panel's kinds (Claude, 2026-12-09); which gauges is Claude's
  call from the period's descriptions: the panel carries the tachometers). Built as the panel's
  instruments are (flight_deck.instruments) in a case of their own, with their faces from the faces script's folder (renders/faces, or
  PANEL_FACES) where they are drawn, and plain where they are not.

The wing engines' places (layout.ENGINES) are fitted to the photographs (Claude, 2026-12-08): each
mount face about under the wing's leading edge, so the firewall and the rear frame stand nearly
under the front and second spars.
"""

import itertools
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

import aircraft
from aircraft import SPAR_CHORD, SKIN_GAP, SPARS, members, plates
from . import check
from .layout import ENGINES, FIREWALL_Y, MOUNT_Y, WASP_R
from . import radial
from .radial import OUTLET_R, Part, outlet_end

WINGS = (('left', -1), ('right', 1))

# The fairing: its radius at the mount face and at its widest (the firewall); and its tail's
# distance aft of the mount face, where it closes to a point behind the wing's second spar (about
# 1.7 m in NC9645's side view).
FRONT_R, WIDE_R = 0.46, 0.47
FIREWALL_BACK = 0.45  # the firewall, and the frame on it, behind the mount face: the mount's depth
TAIL_BACK = 1.75  # the fairing's tail behind the mount face
REAR_FRAME = 1.25  # the rear frame behind the mount face
SHEET = 0.0015  # the fairing's sheet
FRAME_R = 0.015  # the frames' tube radius, inside the sheet by SKIN_GAP / 2
# The fairing's front: its edge rolled inwards round a wire of BEAD_R, flush with the sheet's
# outside and the mount face; behind it a front frame, an aluminium angle LIP_FRAME = (from, to)
# behind the mount face along the sheet's inside, its web LIP_WEB deep inwards, LIP_T thick; the
# lip's rivets through the sheet into it at LIP_RIVETS behind the face.
BEAD_R = 0.005
LIP_FRAME = (0.010, 0.055)
LIP_WEB, LIP_T = 0.035, 0.002
LIP_RIVETS = 0.032
# What passes through the firewall, as in the nose's bay (nose.py): the oil lines, the fuel line,
# the throttle and mixture rods and the ignition leads, each turned out to its end's line
# TURN_BEHIND behind the back of the engine's accessory section (radial.STARTER_JAW), and ending at
# a fitting beside the accessory it serves (radial.port()), where the engine's own connect once it
# is hung. Each needs TURN_ROOM ahead of the firewall to turn in (through_firewall() checks both).
LINE_R, ROD_R, LEAD_R = 0.008, 0.005, 0.006
TURN_BEHIND, TURN_ROOM = 0.06, 0.04
# The exhaust pipe: a steel tube EXHAUST_WALL thick, sooted inside, its open end rolled over a bead
# of RIM_R, and a flange FLANGE = (radius, thickness) round its mouth in the mount face, which the
# engine's outlet stub lands on.
EXHAUST_WALL = 0.002
RIM_R = 0.0035
FLANGE = (0.072, 0.006)

# The mount: the ring's radius on its tube's centre, the tube's radius, the lugs' inner radius and
# thickness, and where its tubes meet the firewall, at radius MOUNT_FOOT on the diagonals. The
# engine's supercharger section bolts to the lugs by its flange (radial.MOUNT_FLANGE).
RING_R, TUBE_R = 0.245, 0.016
LUG_IN, LUG_T, LUG_W = 0.17, 0.008, 0.04
MOUNT_FOOT = 0.36
MOUNT_TUBE = 0.014  # the tubes back to the firewall

# The struts: the streamlined tubes' chord and thickness, the brace's, the angle from the top of the
# frames where they meet them, the wing's rib stations they go up to (the ribs either side of the
# engine, by wing_structure()'s spacing), and the fittings under the spar.
STRUT = (0.075, 0.032)
BRACE = (0.090, 0.038)
STRUT_AT = math.radians(35)
BRACE_AT = math.radians(130)
FITTING = (0.12, 0.10, 0.006)  # across, along, thick

# The gauges: on the front inboard strut, GAUGE_T of the way up from its foot, standing GAUGE_OFF
# off it towards the nearer pilot's eye, side by side GAUGE_GAP apart; each case CASE_DEPTH deep.
GAUGE_T = 0.40
# A seated pilot's eye: EYE_AFT ahead of the seat's back and EYE_UP above its cushion (EYE_C, camera
# C's eye just behind the seats, is "about where a seated pilot's head is", 0.67 m over the
# cushion).
EYE_AFT, EYE_UP = 0.10, 0.72
GAUGE_OFF = 0.11
GAUGE_GAP = 0.012
CASE_DEPTH = 0.055
FLANGE_OUT = 0.003


# --- Where things go ------------------------------------------------------------------------------


def radius(back):
    """The fairing's radius back metres behind the mount face: FRONT_R at the face, WIDE_R at the
    firewall, and closing to a point at its tail."""
    if back <= FIREWALL_BACK:
        return aircraft.lerp(FRONT_R, WIDE_R, math.sin(0.5 * math.pi * back / FIREWALL_BACK))
    t = min(1.0, (back - FIREWALL_BACK) / (TAIL_BACK - FIREWALL_BACK))
    return WIDE_R * max(0.0, 1 - t ** 1.8) ** 0.6


def frame_r(back):
    """A frame's tube's centre: inside the sheet."""
    return radius(back) - SKIN_GAP / 2 - FRAME_R


def on_frame(name, back, a):
    """The point on the frame back metres behind name's mount face at angle a from its top,
    inboard positive."""
    x, _, z = ENGINES[name]
    s = -1 if x < 0 else 1
    r = frame_r(back)
    return Vector((x - s * r * math.sin(a), MOUNT_Y[name] - back, z + r * math.cos(a)))


def wing_xs():
    """The wing's rib stations, as wing_structure() spaces them."""
    end = aircraft.SPAN / 2 - aircraft.TIP_ROUND
    n = max(2, round(2 * end / aircraft.SPAR_BAY))
    return [-end + 2 * end * i / n for i in range(n + 1)]


def spar_chord(x, share):
    """The centre of the wing's spar at share's lower chord at span x and its upward normal, as
    wing_structure() places it (its at()): inside the underside by SKIN_GAP and half the chord."""
    p = aircraft.wing_point(x, share, 'lower')
    e = 0.004
    t = aircraft.wing_point(x, share + e, 'lower') - aircraft.wing_point(x, max(0.0, share - e), 'lower')
    normal = Vector((0, t.z, -t.y)).normalized()
    if normal.dot(aircraft.wing_point(x, share, 0.5) - p) < 0:
        normal.negate()
    depth = (aircraft.wing_point(x, share, 'upper') - p).length
    return p + normal * min(SKIN_GAP + SPAR_CHORD / 2, 0.45 * depth), normal


def stations(name):
    """The rib stations either side of name's engine, inboard first."""
    x = ENGINES[name][0]
    xs = [v for v in wing_xs() if v * x > 0]
    return (min((v for v in xs if abs(v) < abs(x)), key=lambda v: abs(v - x)),
            min((v for v in xs if abs(v) > abs(x)), key=lambda v: abs(v - x)))


def joints():
    """Where the main gear meets each wing nacelle, by wing name: 'shock', the shock strut's top,
    under the firewall's frame, and 'leg', the leg's, under the rear frame; each on the fitting
    below the fairing's underside, on the engine's centreline, in the level airframe's frame."""
    out = {}
    for name, _ in WINGS:
        x, _, z = ENGINES[name]
        out[name] = {key: Vector((x, MOUNT_Y[name] - back, z - radius(back) - 0.04))
                     for key, back in (('shock', FIREWALL_BACK), ('leg', REAR_FRAME))}
    return out


# --- Building -------------------------------------------------------------------------------------


def block(p, key, centre, axes, half):
    """A box on the Part p: its centre, its three axes (unit Vectors) and its half sizes along
    them."""
    start = p._start()
    bm = p.bm
    vs = [bm.verts.new(centre + axes[0] * (i * half[0]) + axes[1] * (j * half[1]) + axes[2] * (k * half[2]))
          for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f])
    p._done(start, key)


def mount(eng, name, foot_y, foot_centre):
    """name's mount: the ring with its lugs at the mount face, and eight tubes back to four feet at
    foot_y round foot_centre (x, z), each on a pad there."""
    x, _, z = ENGINES[name]
    y0 = MOUNT_Y[name]
    p = Part(['mount'])
    ring = [Vector((x + RING_R * math.sin(a), y0 - TUBE_R, z + RING_R * math.cos(a)))
            for a in (2 * math.pi * k / 48 for k in range(48))]
    p.tube('mount', ring, TUBE_R, 12, closed=True)
    along = Vector((0, 1, 0))
    for k in range(8):
        a = math.pi * k / 4 + math.pi / 8
        out = Vector((math.sin(a), 0, math.cos(a)))
        mid = (LUG_IN + RING_R) / 2
        block(p, 'mount', Vector((x, y0 - LUG_T / 2, z)) + out * mid, (out, along, along.cross(out)),
              ((RING_R - LUG_IN) / 2, LUG_T / 2, LUG_W / 2))
    fx, fz = foot_centre
    for k in range(4):
        a = math.pi / 4 + math.pi * k / 2
        foot = Vector((fx + MOUNT_FOOT * math.sin(a), foot_y + 0.004, fz + MOUNT_FOOT * math.cos(a)))
        block(p, 'mount', foot - Vector((0, 0.002, 0)), (Vector((1, 0, 0)), along, Vector((0, 0, 1))),
              (0.035, 0.003, 0.035))
        for b in (a - math.pi / 4, a + math.pi / 4):
            node = Vector((x + RING_R * math.sin(b), y0 - TUBE_R, z + RING_R * math.cos(b)))
            p.tube('mount', [node, foot], MOUNT_TUBE, 10)
        for d in (-0.022, 0.022):  # the pad's bolts through the firewall, either side of the tubes
            eng.fast.bolt(foot + Vector((d * math.cos(a), 0.001, -d * math.sin(a))), -along, 0.012)
    o = eng.add(p.object(f'mount_{name}', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)
    eng.mounts[name] = o
    return o


def fairing(eng, name):
    """The fairing: smooth sheet turned round the thrust line from the mount face to its tail."""
    x, _, z = ENGINES[name]
    y0 = MOUNT_Y[name]
    steps = 40
    backs = [TAIL_BACK * (1 - math.cos(0.5 * math.pi * i / steps)) ** 0.85 for i in range(steps + 1)]
    profile = [(radius(b), y0 - b) for b in backs]
    p = Part(['nacelle'])
    made = p.lathe('nacelle', profile, 64, 'Y', centre=(x, 0, z))
    tip = [v for v in made if (Vector((v.co.x, v.co.z)) - Vector((x, z))).length < 1e-6]
    bmesh.ops.remove_doubles(p.bm, verts=tip, dist=1e-5)
    o = p.object(f'nacelle_{name}', eng.mats, eng.airframe, eng.parent)
    mod = o.modifiers.new('sheet', 'SOLIDIFY')
    mod.thickness = SHEET
    mod.offset = -1.0  # inwards
    # Rivets round its seams: through the lip into the front frame, and over each frame.
    for back in (LIP_RIVETS, FIREWALL_BACK, REAR_FRAME):
        r = radius(back)
        n = max(12, round(2 * math.pi * r / 0.05))
        for k in range(n):
            a = 2 * math.pi * k / n
            out = Vector((math.sin(a), 0, math.cos(a)))
            eng.fast.rivet(Vector((x, y0 - back, z)) + out * r, out, aircraft.SMALL_RIVET)
    return eng.add(o, 'airframe', drawn=True)


def lip(eng, name):
    """The fairing's front: its edge rolled inwards round a wire, and the front frame behind it,
    an angle riveted through the sheet (fairing()'s rivets at LIP_RIVETS)."""
    x, _, z = ENGINES[name]
    y0 = MOUNT_Y[name]
    p = Part(['nacelle', 'metal'])
    r = FRONT_R - BEAD_R
    ring = [Vector((x + r * math.sin(a), y0 - BEAD_R, z + r * math.cos(a)))
            for a in (2 * math.pi * k / 96 for k in range(96))]
    p.tube('nacelle', ring, BEAD_R, 12, closed=True)

    def inside(back):  # the sheet's inside, a hair clear of it
        return radius(back) - SHEET - 0.0003
    b0, b1 = LIP_FRAME
    angle = [(inside(b0), y0 - b0), (inside(b1), y0 - b1), (inside(b1) - LIP_WEB, y0 - b1),
             (inside(b1) - LIP_WEB, y0 - b1 + LIP_T), (inside(b1 - LIP_T) - LIP_T, y0 - b1 + LIP_T),
             (inside(b0) - LIP_T, y0 - b0)]
    p.lathe('metal', angle, 96, 'Y', centre=(x, 0, z), closed=True)
    return eng.add(p.object(f'nacelle_{name}_lip', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def _local(name):
    """A function placing points in name's nacelle: (u, y, v) to the level airframe's frame, u
    metres inboard of the thrust line, v above it, at y."""
    x, _, z = ENGINES[name]
    inboard = 1 if x < 0 else -1
    return lambda u, y, v: Vector((x + inboard * u, y, z + v))


def _sleeve(p, key, at, r, length=0.024, sides=6):
    """A fitting at a line's end or through the firewall, along y: a short hexagonal sleeve
    centred at at."""
    p.lathe(key, [(r, -length / 2), (r, length / 2)], sides, 'Y', at, caps=True)


def through_firewall(eng, name):
    """What passes through the firewall, forward to the engine: the oil tank's supply and return
    lines, through bulkhead fittings over the tank, to the engine's oil pump; the fuel line, from a
    strainer on the firewall low on the inboard side, to its fuel pump; the throttle and mixture
    rods, through bushes on the inboard side, to the carburettor's levers; and the magnetos'
    ground leads, through a grommet high in it. Each leaves the firewall where it did, turns out to
    where it ends, TURN_BEHIND behind the engine's accessory section (radial.STARTER_JAW), and
    runs forward beside the accessory it serves to a fitting at radial.port(), so nothing stands
    where the engine lands, and once it lands the ring cowl's hide them. Modest and plain, as the
    nose's (nose.py; Claude's call). Returns the objects."""
    at = _local(name)
    y0 = MOUNT_Y[name]
    back = y0 - FIREWALL_BACK - 0.0015  # the firewall's back face
    front = y0 - FIREWALL_BACK + 0.0015  # and its front, which the mount's pads stand on
    # where each has turned out to its end's line, behind the accessories
    turn = y0 + radial.STARTER_JAW - TURN_BEHIND
    assert turn >= front + TURN_ROOM, f'{name}: no room ahead of the firewall to turn the lines out in'
    assert turn <= y0 + radial.STARTER_JAW - radial.ACC_CLEAR, 'the lines turn out behind the accessories'
    out = []

    def port(key, i=0):
        return radial.port(name, key, i)

    def beside(key, i, y):
        """On the line to port(key, i), at y."""
        q = port(key, i)
        return Vector((q.x, y, q.z))

    p = Part(['polished', 'case'])
    for i, u in enumerate((-0.07, 0.07)):  # the oil lines, through the firewall over the tank
        q = port('oil', i)
        p.tube('polished', [at(u, back, 0.10), at(u, front + 0.04, 0.10), beside('oil', i, turn), q], LINE_R, 10,
               bend=0.04)
        _sleeve(p, 'case', at(u, front + 0.006, 0.10), LINE_R + 0.007, 0.012)
        _sleeve(p, 'case', q, LINE_R + 0.005)
    # The fuel strainer: a bowl on a bracket on the firewall; its line in through the firewall
    # above it, and out of its head forward to the fuel pump.
    s = at(0.12, front + 0.03, -0.17)
    block(p, 'case', at(0.12, front + 0.0075, -0.14), (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
          (0.03, 0.0075, 0.012))
    p.lathe('case', [(0.001, -0.05), (0.022, -0.045), (0.025, -0.01), (0.025, 0.012)], 16, 'Z', s, caps=True)
    p.tube('polished', [at(0.15, back, -0.09), at(0.15, front + 0.03, -0.09), at(0.13, front + 0.03, -0.148)],
           LINE_R * 0.8, 10, bend=0.02)
    q = port('fuel')
    p.tube('polished', [at(0.11, front + 0.03, -0.148), at(0.11, front + 0.06, -0.15), beside('fuel', 0, turn), q],
           LINE_R, 10, bend=0.04)
    _sleeve(p, 'case', q, LINE_R + 0.005)
    out.append(eng.add(p.object(f'nacelle_{name}_lines', eng.mats, eng.airframe, eng.parent), 'airframe',
                       drawn=True))

    p = Part(['polished', 'case'])
    for i, (u, v) in enumerate(((0.17, -0.02), (0.20, 0.03))):
        q = port('controls', i)
        _sleeve(p, 'case', at(u, front + 0.006, v), 0.014, 0.012, 12)  # the bush
        p.tube('polished', [at(u, back, v), at(u, front + 0.04, v), beside('controls', i, turn), q], ROD_R, 8,
               bend=0.05)
        block(p, 'case', q, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))),
              (0.006, 0.012, 0.012))  # the rod end
    out.append(eng.add(p.object(f'nacelle_{name}_controls', eng.mats, eng.airframe, eng.parent), 'airframe',
                       drawn=True))

    p = Part(['lead', 'case'])
    _sleeve(p, 'case', at(0.0, front + 0.005, 0.20), 0.026, 0.010, 16)  # the grommet
    for i, u in enumerate((-0.012, 0.012)):
        q = port('leads', i)
        p.tube('lead', [at(u, back, 0.20), at(u, front + 0.04, 0.20), beside('leads', i, turn), q], LEAD_R, 8,
               bend=0.05)
        _sleeve(p, 'case', q, LEAD_R + 0.004)
    out.append(eng.add(p.object(f'nacelle_{name}_leads', eng.mats, eng.airframe, eng.parent), 'airframe',
                       drawn=True))
    return out


def insides(eng, name):
    """The firewall, the two frames and the oil tank."""
    x, _, z = ENGINES[name]
    y0 = MOUNT_Y[name]
    out = []
    p = Part(['metal'])
    r = radius(FIREWALL_BACK) - SKIN_GAP / 2
    yf = y0 - FIREWALL_BACK
    p.lathe('metal', [(0.001, yf + 0.0015), (r, yf + 0.0015), (r, yf - 0.0015), (0.001, yf - 0.0015)], 48, 'Y',
            centre=(x, 0, z), caps=True)
    out.append(eng.add(p.object(f'nacelle_{name}_firewall', eng.mats, eng.airframe, eng.parent), 'airframe',
                       drawn=True))
    # Its rivets round its edge, just inside the frame's tube, clear of the mount's pads.
    rr = frame_r(FIREWALL_BACK) - FRAME_R - 0.012
    pads = [Vector((MOUNT_FOOT * math.sin(a), MOUNT_FOOT * math.cos(a))) for a in (math.pi / 4 + math.pi * k / 2
                                                                                    for k in range(4))]
    n = round(2 * math.pi * rr / aircraft.RIVET_PITCH)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        q = Vector((rr * math.sin(a), rr * math.cos(a)))
        if min((q - f).length for f in pads) > 0.06:
            eng.fast.rivet(Vector((x + q.x, yf + 0.0015, z + q.y)), (0, 1, 0))
    p = Part(['mount'])
    for back in (FIREWALL_BACK, REAR_FRAME):
        rf = frame_r(back)
        ring = [Vector((x + rf * math.sin(a), y0 - back, z + rf * math.cos(a)))
                for a in (2 * math.pi * k / 40 for k in range(40))]
        p.tube('mount', ring, FRAME_R, 10, closed=True)
    out.append(eng.add(p.object(f'nacelle_{name}_frames', eng.mats, eng.airframe, eng.parent), 'airframe',
                       drawn=True))
    # The oil tank, behind the firewall: a drum with domed ends, never seen.
    p = Part(['metal'])
    y1 = yf - 0.03
    tank = [(0.001, y1), (0.12, y1 - 0.005), (0.19, y1 - 0.03), (0.20, y1 - 0.06), (0.20, y1 - 0.46),
            (0.19, y1 - 0.49), (0.12, y1 - 0.515), (0.001, y1 - 0.52)]
    p.lathe('metal', tank, 32, 'Y', centre=(x, 0, z + 0.04), caps=True)
    out.append(eng.add(p.object(f'nacelle_{name}_oil_tank', eng.mats, eng.airframe, eng.parent), 'airframe'))
    return out


def streamline(chord, thick, n=10):
    """A streamlined tube's section: (across, along) points, its rounded nose towards +along."""
    pts = []
    xs = [0.5 * (1 - math.cos(math.pi * i / n)) * 0.97 for i in range(n + 1)]
    for x in xs:
        pts.append((thick / 2 * aircraft._naca(x), chord / 2 - x * chord))
    for x in reversed(xs[1:]):
        pts.append((-thick / 2 * aircraft._naca(x), chord / 2 - x * chord))
    return pts


def strut(eng, oname, foot, head, section):
    """A streamlined strut from foot to head, its nose forward. Returns it."""
    ahead = (foot + head) / 2 + Vector((0, 1, 0))
    o = members(oname, [(foot, head, ahead)], streamline(*section), eng.airframe, eng.mats['strut'], eng.parent,
                extend=0.004)
    return eng.add(o, 'airframe', drawn=True)


def struts(eng, name):
    """The four struts, the front pair up to the front spar and the rear pair to the second, and
    the brace to the fuselage, with their fittings. Returns them, and the front inboard strut's
    foot and head, where the gauges go."""
    x, _, z = ENGINES[name]
    s = -1 if x < 0 else 1
    out, polys = [], []
    inboard_x, outboard_x = stations(name)
    heads = {}
    for (frame, share), (side, xw) in itertools.product((('front', SPARS[0]), ('rear', SPARS[1])),
                                                        (('inboard', inboard_x), ('outboard', outboard_x))):
        c, n = spar_chord(xw, share)
        face = c - n * (SPAR_CHORD / 2)
        heads[frame, side] = face - n * FITTING[2]
        u = Vector((1, 0, 0))
        v = n.cross(u).normalized()
        centre = face - n * (FITTING[2] / 2)
        polys.append([centre + u * a * FITTING[0] / 2 + v * b * FITTING[1] / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for d in (-0.03, 0.03):
            eng.fast.bolt(face - n * FITTING[2] + u * d, n, FITTING[2] + SPAR_CHORD)
    gauge_strut = None
    for frame, back in (('front', FIREWALL_BACK), ('rear', REAR_FRAME)):
        for side, sign in (('inboard', 1), ('outboard', -1)):
            foot = on_frame(name, back, sign * STRUT_AT)
            o = strut(eng, f'nacelle_{name}_strut_{frame}_{side}', foot, heads[frame, side], STRUT)
            out.append(o)
            if frame == 'front' and side == 'inboard':
                gauge_strut = (foot, heads[frame, side])
    out.append(eng.add(plates(f'nacelle_{name}_wing_fittings', polys, FITTING[2], eng.airframe, eng.mats['strut'],
                              eng.parent), 'airframe', drawn=True))
    # The brace: from the firewall's frame, low on its inboard side, to the fuselage's lower
    # longeron's centre at the fuselage's frame nearest the firewall (a little aft or ahead of it).
    yf = MOUNT_Y[name] - FIREWALL_BACK
    frame_y = min(aircraft.frame_ys(), key=lambda v: abs(v - yf))
    ring, at = aircraft.inset_ring(frame_y, aircraft.frame_gap(frame_y) + 0.004 + aircraft.LOWER_LONGERON / 2)
    longeron = ring[at['floor port' if s < 0 else 'floor starboard']]
    foot = on_frame(name, FIREWALL_BACK, BRACE_AT)
    out.append(strut(eng, f'nacelle_{name}_brace', foot, longeron, BRACE))
    # The gear's fittings: a lug under each frame, through the sheet.
    lugs = []
    for key, j in joints()[name].items():
        back = MOUNT_Y[name] - j.y
        top = z - frame_r(back)
        lugs.append([Vector((x, j.y + a * 0.045, zz)) for a, zz in ((-1, top), (1, top), (1, j.z - 0.025), (-1, j.z - 0.025))])
        for d in (-0.02, 0.02):
            eng.fast.bolt(Vector((x - 0.006, j.y + d, j.z)), Vector((1, 0, 0)), 0.012)
    out.append(eng.add(plates(f'nacelle_{name}_gear_fittings', lugs, 0.012, eng.airframe, eng.mats['mount'],
                              eng.parent), 'airframe', drawn=True))
    return out, gauge_strut


def exhaust_path(name):
    """The exhaust pipe's centreline, from the engine's outlet stub's end in the mount face
    (radial.outlet_end()) aft to its open end, before its corners are rounded."""
    s = -1 if ENGINES[name][0] < 0 else 1
    e = outlet_end(name)
    rel = [(0, 0, 0), (0, -0.10, 0), (s * 0.20, -0.45, 0.035), (s * 0.30, -0.95, 0.13), (s * 0.31, -1.35, 0.20)]
    return [e + Vector(d) for d in rel]


def pipe_wall(p, pts, r, wall, sides, bend):
    """A pipe on the Part p ('exhaust' outside, 'soot' inside) along the points, its corners
    rounded to bend metres: a wall wall thick, open at both ends, its first end (in the mount face)
    set back 1 mm into a flange (FLANGE) whose face is there, and its last rolled over a bead."""
    pts = [Vector(q) for q in pts]
    d0 = (pts[1] - pts[0]).normalized()
    flange_face = pts[0]
    pts[0] = pts[0] + d0 * 0.001
    run, hints = aircraft.rounded_run(pts, [None] * (len(pts) - 1), False, bend)
    walls = []
    for key, rr in (('exhaust', r), ('soot', r - wall)):
        start = p._start()
        aircraft.sweep(p.bm, p.layers, run, hints, False, aircraft.oval(2 * rr, 2 * rr, sides), 0.0)
        walls.append(p._done(start, key))
    bm = p.bm
    made = set(walls[0]) | set(walls[1])
    caps = [f for f in bm.faces if len(f.verts) == sides and all(v in made for v in f.verts)]
    bmesh.ops.delete(bm, geom=caps, context='FACES_ONLY')
    outside = p.keys.index('exhaust')
    for o, i in ((walls[0][:sides], walls[1][:sides]), (walls[0][-sides:], walls[1][-sides:])):
        for j in range(sides):
            k = (j + 1) % sides
            bm.faces.new((o[j], o[k], i[k], i[j])).material_index = outside
    # The bead at the open end, round the wall's middle, its back flush with the end.
    d = (run[-1] - run[-2]).normalized()
    u = d.cross(Vector((0, 0, 1))).normalized()
    v = u.cross(d)
    rm = r - wall / 2
    c = run[-1] - d * RIM_R
    p.tube('exhaust', [c + (u * math.cos(a) + v * math.sin(a)) * rm for a in (2 * math.pi * k / 48 for k in range(48))],
           RIM_R, 10, closed=True)
    # The flange round the mouth, its face in the mount face, a little inside the bore.
    fr, ft = FLANGE
    ri = r - wall - 0.0005
    p.lathe('exhaust', [(ri, 0.0), (fr - 0.002, 0.0), (fr, -0.002), (fr, -ft), (ri, -ft)], 48, 'Y',
            (flange_face.x, flange_face.y, flange_face.z), closed=True)


def exhaust(eng, name):
    """The exhaust pipe from the engine's outlet stub aft along the nacelle's lower outboard side,
    and its two straps up to the fairing."""
    x, _, z = ENGINES[name]
    pts = exhaust_path(name)
    p = Part(['exhaust', 'soot'])
    pipe_wall(p, pts, OUTLET_R, EXHAUST_WALL, 16, 0.25)
    pipe = eng.add(p.object(f'exhaust_pipe_{name}', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)
    straps = []
    for back in (0.62, 1.15):
        # The pipe's centre there, along its run, and the fairing's surface towards it.
        y = MOUNT_Y[name] - back
        i = max(k for k in range(len(pts) - 1) if pts[k].y >= y)
        a, b = pts[i], pts[i + 1]
        c = a.lerp(b, (a.y - y) / (a.y - b.y))
        towards = Vector((c.x - x, 0, c.z - z)).normalized()
        skin = Vector((x, y, z)) + towards * (radius(back) - 0.002)
        straps.append((c - towards * (OUTLET_R - 0.004), skin, c + Vector((0, 1, 0))))
    hangers = members(f'exhaust_pipe_{name}_straps', straps, aircraft.rect(0.025, 0.004), eng.airframe,
                      eng.mats['mount'], eng.parent)
    return [pipe, eng.add(hangers, 'airframe', drawn=True)]


# --- The gauges -----------------------------------------------------------------------------------


class Facing:
    """A gauge's frame, as flight_deck.instruments.Frame but facing any way: c the centre of its
    flange's foot, x to the right and z up as the pilot sees it, t out along its face's normal."""

    def __init__(self, c, right, up, normal):
        self.c, self.right, self.up, self.normal = c, right, up, normal

    def at(self, x, z, t):
        return self.c + self.right * x + self.up * z + self.normal * t

    def polar(self, r, a, t):
        return self.at(r * math.sin(a), r * math.cos(a), t)


def gauge_list():
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flight_deck',
                           'instruments.json')) as fh:
        return [i for i in json.load(fh)['instruments'] if i['where'] == 'nacelle']


def faces_folder():
    import flight_deck
    return os.path.normpath(os.environ.get('PANEL_FACES') or flight_deck.FACES)


def gauge(eng, inst, frame, folder, faces):
    """One gauge: the panel's bezel, dial, needles and glass (flight_deck.instruments) on a case
    of its own, with four screws through the bezel. Its face from folder where faces (the
    manifest) has it, else plain. Returns the object and what was missing."""
    from flight_deck import instruments as ins
    s = inst['d'] / 2
    rd = ins.DIAL * s
    black = eng.mats['gauge_black']
    b = ins.Builder()
    h, under, rl, screw_r, flat = ins.bezel(b, frame, s, FLANGE_OUT, black)
    entry = faces.get(inst['id'], {})
    face_path = os.path.join(folder, entry.get('face', ''))
    has_face = bool(entry.get('face')) and os.path.exists(face_path)
    ins.dial(b, frame, rd, ins.face_material(inst['id'], entry, folder) if has_face else ins.plain_face())
    missing = [] if has_face else ['face']
    for k, nd in enumerate(entry.get('needles', [])):
        path = os.path.join(folder, nd['file'])
        if not os.path.exists(path):
            missing.append(nd['file'])
            continue
        mat, img = ins.needle_material(inst['id'], nd, path)
        ins.needle(b, frame, rd, nd, img, ins.DIAL_T + ins.NEEDLE_UP + k * ins.NEEDLE_STEP, mat)
    ins.glass(b, frame, rl, under, eng.mats['gauge_glass'])
    rc = s + FLANGE_OUT
    b.lathe(frame, [(rc, 0.0), (rc, -CASE_DEPTH + 0.005), (rc - 0.005, -CASE_DEPTH), (0.002, -CASE_DEPTH)], black,
            n=48)
    # The panel's builders turn their faces to face aft (instruments.AFT); turn them to this face.
    for f in b.marked:
        if f.normal.dot(frame.normal) < 0:
            f.normal_flip()
    for k in range(4):
        a = math.radians(45 + 90 * k)
        eng.fast.rivet(frame.polar(screw_r, a, h), frame.normal, min(0.003, 0.55 * (s - rl), 0.9 * flat))
    o = b.object(inst['id'], eng.airframe)
    o.parent = eng.parent
    return eng.add(o, 'airframe', drawn=True), missing


def pilot_eye(name):
    """The eye of the pilot nearer wing engine name, seated: over the port seat for the left engine,
    the starboard for the right (flight_deck.layout.SEAT), EYE_AFT ahead of its back, EYE_UP over
    its cushion."""
    from flight_deck.layout import SEAT
    x, _, back, cushion, _ = SEAT[0 if name == 'left' else 1]
    return Vector((x, back + EYE_AFT, cushion + EYE_UP))


def sight(eye, target, skip=()):
    """The name of the first thing the scene shows between eye and target (level airframe
    coordinates), or None: glass, the drawing's clear stand-ins, what does not render and the
    objects named in skip see through."""
    sc = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.objects['attitude'].matrix_world
    a, b = m @ eye, m @ target
    d = (b - a).normalized()
    left, start = (b - a).length, a
    while left > 1e-4:
        hit, loc, _, idx, ob, _ = sc.ray_cast(deps, start, d, distance=left)
        if not hit:
            return None
        o = ob.original
        mat = None
        if 0 <= idx < len(ob.data.polygons) and ob.material_slots:
            slot = ob.material_slots[min(ob.data.polygons[idx].material_index, len(ob.material_slots) - 1)]
            # Each build group fades its own copy of a material, named '<name> (<group>)'.
            mat = slot.material.name.split(' (')[0] if slot.material else None
        if not (o.name in skip or o.hide_render or mat in ('glass', 'skin glass', 'drawn')):
            return o.name
        step = (loc - start).length + 1e-4
        left -= step
        start = start + d * step
    return None


def gauges(eng, name, foot, head):
    """name's gauges, side by side on a bracket clamped to its front inboard strut (foot to head),
    facing the nearer seated pilot's eye (pilot_eye())."""
    listed = [i for i in gauge_list() if i['id'].startswith(f'nacelle_{name}_')]
    if not listed:
        return []
    from flight_deck.instruments import manifest
    folder = faces_folder()
    faces = manifest(folder)
    eye = pilot_eye(name)
    on = foot.lerp(head, GAUGE_T)
    centre = on + (eye - on).normalized() * GAUGE_OFF
    normal = (eye - centre).normalized()
    look = -normal
    right = look.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(look).normalized()
    d = max(i['d'] for i in listed)
    pitch = d + 2 * FLANGE_OUT + GAUGE_GAP
    out = []
    for k, inst in enumerate(listed):
        c = centre + right * (k - (len(listed) - 1) / 2) * pitch
        o, missing = gauge(eng, inst, Facing(c, right, up, normal), folder, faces)
        o['dial'] = tuple(c + normal * 0.0012)  # just over the dial's centre, under the glass
        out.append(o)
        if missing:
            print(f'nacelle gauge {inst["id"]}: no {", ".join(missing)} in {folder}')
    # The bracket: a plate behind the cases, and two arms from it back to a clamp on the strut.
    back = centre - normal * (CASE_DEPTH + 0.002)
    w, hgt = len(listed) * pitch / 2 + 0.01, d / 2 + 0.015
    plate = [back + right * a * w + up * b * hgt for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    along = (head - foot).normalized()
    arms = []
    for k in (-1, 1):
        at = on + along * k * 0.05
        arms.append((back - normal * 0.002 + right * k * 0.04, at, at + Vector((0, 0, 1))))
    out.append(eng.add(plates(f'nacelle_{name}_gauge_bracket', [plate], 0.004, eng.airframe, eng.mats['gauge_black'],
                              eng.parent), 'airframe', drawn=True))
    out.append(eng.add(members(f'nacelle_{name}_gauge_arms', arms, aircraft.rect(0.022, 0.006), eng.airframe,
                               eng.mats['gauge_black'], eng.parent), 'airframe', drawn=True))
    clamp = [(on + along * k * 0.05 - along * 0.012, on + along * k * 0.05 + along * 0.012) for k in (-1, 1)]
    out.append(eng.add(members(f'nacelle_{name}_gauge_clamps', clamp, aircraft.oval(STRUT[1] + 0.008, STRUT[0] * 0.6),
                               eng.airframe, eng.mats['gauge_black'], eng.parent), 'airframe', drawn=True))
    return out


# --- The part -------------------------------------------------------------------------------------


def build(eng):
    """All three mounts (eng.mounts), then each wing nacelle: its fairing, firewall, frames, oil
    tank, struts, exhaust pipe and gauges. Returns every object."""
    out = []
    zc = ENGINES['nose'][2]
    out.append(mount(eng, 'nose', FIREWALL_Y + aircraft.FRAME_BOX[0] / 2, (0.0, zc)))
    for name, _ in WINGS:
        x, _, z = ENGINES[name]
        out.append(mount(eng, name, MOUNT_Y[name] - FIREWALL_BACK + 0.0015, (x, z)))
        out.append(fairing(eng, name))
        out.append(lip(eng, name))
        out += insides(eng, name)
        out += through_firewall(eng, name)
        made, (foot, head) = struts(eng, name)
        out += made
        out += exhaust(eng, name)
        out += gauges(eng, name, foot, head)
    return out


# --- Checks ---------------------------------------------------------------------------------------


def _airframe(o):
    m = bpy.data.objects['attitude'].matrix_world.inverted()
    return [m @ p for p in check._evaluated(o)[0]]


def checks():
    """The nacelles' own checks, at the current frame: each strut meets its nacelle's frames and the
    wing's spar or the fuselage's longeron; what passes through each firewall is fixed to it and
    clear of the mount's tubes, and the rolled lip is on its fairing; each mount's face is in its
    mount face; nothing of the
    airframe stands ahead of a mount face in its engine's way in (down ahead of the mount, then aft
    onto it); each exhaust pipe and the gauges
    and their bracket clear their fairing; the nearer seated pilot sees each gauge's dial; and the
    nose's mount clears its engine's cowling and exhaust, if built."""
    obj = bpy.data.objects
    if 'nacelle_left_frames' not in obj:
        return []  # built as its placeholder
    bad = []
    wing, fuselage = obj['wing_spar_chords'], obj['fuselage_lower_longerons']
    for name, _ in WINGS:
        frames = obj[f'nacelle_{name}_frames']
        for o in obj:
            if o.name.startswith(f'nacelle_{name}_strut_') or o.name == f'nacelle_{name}_brace':
                target = fuselage if o.name.endswith('_brace') else wing
                if not check.joined(o, frames):
                    bad.append(f'{o.name} does not meet its frames')
                if not check.joined(o, target):
                    bad.append(f'{o.name} does not meet {target.name}')
        # What passes through the firewall is fixed to it and clear of the mount's tubes, and the
        # fairing's lip meets the fairing.
        wall, mount_o = obj[f'nacelle_{name}_firewall'], obj[f'mount_{name}']
        through = [obj[f'nacelle_{name}_{k}'] for k in ('lines', 'controls', 'leads')]
        bad += [f'{o.name} is off the firewall' for o in through if not check.joined(o, wall)]
        bad += [f'{a} touches {b}' for a, b in check.clear(through, [mount_o], 0.003)]
        if not check.joined(obj[f'nacelle_{name}_lip'], obj[f'nacelle_{name}']):
            bad.append(f'nacelle_{name}_lip is off its fairing')
        ids = [i['id'] for i in gauge_list() if i['id'].startswith(f'nacelle_{name}_')]
        clear = [obj[f'exhaust_pipe_{name}'], obj[f'nacelle_{name}_gauge_bracket']] + [obj[i] for i in ids]
        bad += [f'{a} touches {b}' for a, b in check.clear(clear, [obj[f'nacelle_{name}']], 0.02)]
        for i in ids:
            # its own needle and glass aside
            hit = sight(pilot_eye(name), Vector(obj[i]['dial']), skip=(i,))
            if hit:
                bad.append(f'{hit} hides {i} from its pilot')
    airframe = [o for o in bpy.data.collections['engine airframe'].all_objects if o.type == 'MESH']
    for name, (x, _, z) in ENGINES.items():
        front = max(p.y for p in _airframe(obj[f'mount_{name}']))
        if abs(front - MOUNT_Y[name]) > 0.005:
            bad.append(f'mount_{name}\'s face is at {front:.3f}, not {MOUNT_Y[name]:.3f}')
        reach = WASP_R + 0.15
        for o in airframe:
            if any(p.y > MOUNT_Y[name] + 0.001 and abs(p.x - x) < reach and p.z > z - reach for p in _airframe(o)):
                bad.append(f'{o.name} stands in the {name} engine\'s way')
    nose = [obj[n] for n in ('engine_nose_cowl_port', 'engine_nose_cowl_starboard', 'engine_nose_exhaust_ring')
            if n in obj]
    bad += [f'{a} touches {b}' for a, b in check.clear([obj['mount_nose']], nose, 0.005)]
    return bad
