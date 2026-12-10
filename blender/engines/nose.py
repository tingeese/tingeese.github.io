"""The nose as an open engine bay (#32; Robert, 2026-12-08): airframe, built at D in the skin group
and drawn by their own edges until then (engines.Engines.add(..., drawn=True)), waiting for the nose
engine, which lands in it at E with its accessory cowling (radial.py).

The fuselage's skin, its drawing and the flight deck's finished skin with its nose deck end at the
firewall (aircraft.FUSELAGE starts there; skin/fuselage.py rivets the sheet's open end to the frame),
and ahead of it the bay is open. In the level airframe's frame (metres; nose +y, span x, up z):

- the firewall ('nose_firewall'): a steel sheet over the foremost frame's forward face
  (layout.FIREWALL_Y), its outline the frame's own, the fuselage's section inset to the frame
  (aircraft.frame_gap()), riveted to the frame round its edge. The nose engine's mount
  ('mount_nose', the nacelle's) stands on it, its pads bolted through it.
- what the real bay carries behind the engine, as on the 5-AT's nose and kept plain (Claude's
  call): the engine's oil tank ('nose_oil_tank'), a drum across the top of the bay over the mount's
  upper tubes, on two cradles from the firewall; its supply and return lines down between the upper
  tubes into the mount ('nose_lines'), with the fuel line from a strainer on the firewall; the
  throttle and mixture rods through the firewall ('nose_controls'); and the magnetos' ignition leads
  through a grommet in it ('nose_leads'). Each ends inside the mount's cage, at a fitting beside the
  accessory of the engine's it serves (radial.port(): the oil pump, the fuel pump, the carburettor's
  levers and the magnetos' ground terminals), clear of the engine's accessory section by
  radial.ACC_CLEAR once it has landed, and everything is inside its accessory cowling.
"""

import math

import bpy
from mathutils import Vector

import aircraft
from . import check
from .layout import ENGINES, FIREWALL_Y
from .nacelle import MOUNT_FOOT, block
from . import radial
from .radial import Part

FIREWALL_T = 0.0015  # the firewall's sheet
FIREWALL_FRONT = FIREWALL_Y + aircraft.DECK_FRAME[0] / 2 + FIREWALL_T  # its front face: the mount's pads stand on it
# The firewall's edge inside the frame's outside (#76): its front face is ahead of the frame, where
# the nose engine's cowling, closing in from the nose's taller top to its accessory ring, has come
# inwards.
FIREWALL_IN = 0.010
EDGE_RIVETS = 0.035  # the ring of rivets inside the firewall's edge, over the frame
TANK = (0.07, 0.22, 2.31)  # the oil tank's radius, half length across and the height of its axis
LINE_R = 0.008  # the oil and fuel lines' radius
ROD_R = 0.005  # the throttle and mixture rods'
LEAD_R = 0.006  # the ignition leads'
GROMMET_Z = 2.16  # the leads' grommet's height in the firewall, over the magnetos


def outline():
    """The firewall's outline, (x, z) round from the floor's port corner: FIREWALL_IN inside the
    frame's outside."""
    ring, _ = aircraft.inset_ring(FIREWALL_Y, aircraft.frame_gap(FIREWALL_Y) + FIREWALL_IN)
    out = []
    for p in ring:
        if not out or (Vector((p.x, p.z)) - Vector(out[-1])).length > 1e-6:
            out.append((p.x, p.z))
    if (Vector(out[0]) - Vector(out[-1])).length < 1e-6:
        out.pop()
    return out


def _prism(p, key, poly, y0, y1):
    """A flat sheet on the Part p: the outline poly, (x, z), from y0 to y1."""
    start = p._start()
    bm = p.bm
    back = [bm.verts.new((x, y0, z)) for x, z in poly]
    front = [bm.verts.new((x, y1, z)) for x, z in poly]
    bm.faces.new(list(reversed(back)))
    bm.faces.new(front)
    n = len(poly)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((back[i], back[k], front[k], front[i]))
    p._done(start, key)


def feet():
    """The mount's feet on the firewall, (x, z): as nacelle.mount() puts them."""
    _, _, zc = ENGINES['nose']
    return [(MOUNT_FOOT * math.sin(a), zc + MOUNT_FOOT * math.cos(a))
            for a in (math.pi / 4 + math.pi * k / 2 for k in range(4))]


def firewall(eng):
    """The firewall, and its rivets round its edge into the frame, clear of the mount's pads."""
    p = Part(['metal'])
    poly = outline()
    _prism(p, 'metal', poly, FIREWALL_FRONT - FIREWALL_T, FIREWALL_FRONT)
    o = eng.add(p.object('nose_firewall', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)
    ring, _ = aircraft.inset_ring(FIREWALL_Y, aircraft.frame_gap(FIREWALL_Y) + FIREWALL_IN + EDGE_RIVETS)
    line = [Vector((q.x, FIREWALL_FRONT, q.z)) for q in ring]
    from skin.common import length, resample
    pads = [Vector((x, FIREWALL_FRONT, z)) for x, z in feet()]
    for q in resample(line, True, round(length(line, True) / aircraft.RIVET_PITCH)):
        if min((q - f).length for f in pads) > 0.06:
            eng.fast.rivet(q, (0, 1, 0))
    return o


def oil_tank(eng):
    """The oil tank across the top of the bay, against the firewall, on two cradles from it."""
    r, half, z = TANK
    y = FIREWALL_FRONT + 0.012 + r
    p = Part(['metal', 'mount'])
    p.lathe('metal', [(0.001, -half), (r * 0.8, -half), (r, -half + 0.02), (r, half - 0.02), (r * 0.8, half),
                      (0.001, half)], 32, 'X', (0, y, z), caps=True)
    p.lathe('metal', [(0.018, 0.0), (0.018, 0.03)], 16, 'Z', (0.12, y, z + r - 0.005), caps=True)  # the filler neck
    for x in (-0.13, 0.13):
        # A cradle: a strap round the drum's underside, on an arm back to a foot on the firewall.
        p.lathe('mount', [(r + 0.003, -0.012), (r + 0.003, 0.012)], 32, 'X', (x, y, z), caps=True)
        block(p, 'mount', Vector((x, (FIREWALL_FRONT + y) / 2, z - r * 0.6)),
              (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.012, (y - FIREWALL_FRONT) / 2, 0.004))
        block(p, 'mount', Vector((x, FIREWALL_FRONT + 0.002, z - r * 0.6)),
              (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.03, 0.002, 0.025))
        for dx in (-0.018, 0.018):
            eng.fast.bolt(Vector((x + dx, FIREWALL_FRONT + 0.004, z - r * 0.6)), (0, -1, 0), 0.006)
    return eng.add(p.object('nose_oil_tank', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def _fitting(p, key, at, r):
    """A fitting at a line's end, along y: a short hexagon-ish sleeve."""
    p.lathe(key, [(r, -0.012), (r, 0.012)], 6, 'Y', at, caps=True)


def lines(eng):
    """The oil tank's supply and return lines, down from its underside between the mount's upper
    tubes to behind the engine's oil pump; and the fuel line, from a strainer on the firewall
    low in the bay, forward to the fuel pump on the engine's accessory case. Each ends at its
    fitting at radial.port(), beside the accessory it serves."""
    r, _, zt = TANK
    y = FIREWALL_FRONT + 0.012 + r
    p = Part(['polished', 'case'])
    for i in range(2):
        end = radial.port('nose', 'oil', i)
        x = end.x
        run = [(x, y, zt - r + 0.004), (x, y, end.z + 0.03), end]
        p.tube('polished', run, LINE_R, 10, bend=0.04)
        _fitting(p, 'case', end, LINE_R + 0.005)
    # The fuel strainer, a bowl on a bracket on the firewall, and the line from it.
    sx, sz = 0.13, 1.76
    block(p, 'case', Vector((sx, FIREWALL_FRONT + 0.015, sz + 0.03)),
          (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.03, 0.015, 0.012))
    p.lathe('case', [(0.001, -0.05), (0.022, -0.045), (0.025, -0.01), (0.025, 0.01)], 16, 'Z',
            (sx, FIREWALL_FRONT + 0.03, sz + 0.008), caps=True)
    end = radial.port('nose', 'fuel')
    run = [(sx, FIREWALL_FRONT + 0.03, sz + 0.042), (sx, FIREWALL_FRONT + 0.03, sz + 0.07),
           (end.x, end.y - 0.07, end.z), end]
    p.tube('polished', run, LINE_R, 10, bend=0.04)
    _fitting(p, 'case', end, LINE_R + 0.005)
    return eng.add(p.object('nose_lines', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def controls(eng):
    """The throttle and mixture rods, through bushes in the firewall, straight forward beside the
    engine's generator and carburettor to its levers, each ending in a rod end at radial.port()."""
    p = Part(['polished', 'case'])
    for i in range(2):
        end = radial.port('nose', 'controls', i)
        x, z = end.x, end.z
        p.lathe('case', [(0.014, 0.0), (0.014, 0.012)], 12, 'Y', (x, FIREWALL_FRONT, z), caps=True)  # the bush
        p.tube('polished', [(x, FIREWALL_FRONT, z), (x, end.y, z)], ROD_R, 8)
        block(p, 'case', end, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), (0.006, 0.012, 0.012))
    return eng.add(p.object('nose_controls', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def leads(eng):
    """The magnetos' ground leads, through a grommet high in the firewall, out each side over the
    magnetos and down beside each to its ground terminal, ending at a fitting at radial.port()."""
    p = Part(['lead', 'case'])
    gz = GROMMET_Z
    p.lathe('case', [(0.026, 0.0), (0.026, 0.01)], 16, 'Y', (0.0, FIREWALL_FRONT, gz), caps=True)  # the grommet
    for i, side in enumerate((-1, 1)):
        end = radial.port('nose', 'leads', i)
        run = [(side * 0.012, FIREWALL_FRONT, gz), (side * 0.012, FIREWALL_FRONT + 0.03, gz),
               (side * 0.13, FIREWALL_FRONT + 0.05, ENGINES['nose'][2] + 0.23),
               (end.x, FIREWALL_FRONT + 0.08, end.z + 0.05), (end.x, end.y - 0.02, end.z), end]
        p.tube('lead', run, LEAD_R, 8, bend=0.04)
        _fitting(p, 'case', end, LEAD_R + 0.004)
    return eng.add(p.object('nose_leads', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def build(eng):
    """The firewall and what the bay carries. Returns the objects."""
    return [firewall(eng), oil_tank(eng), lines(eng), controls(eng), leads(eng)]


# --- Checks -----------------------------------------------------------------------------------------


def checks():
    """The bay's own checks, at the current frame: the firewall is on the foremost frame and the
    nose engine's mount on the firewall; the oil tank, lines, rods and leads are fixed to the
    firewall (the oil lines to the tank) and clear of the mount's tubes; and they clear the nose
    engine and its accessory cowling, if built and landed, so at E none shows through it."""
    obj = bpy.data.objects
    if 'nose_firewall' not in obj:
        return []  # built as its placeholder
    bad = []
    wall, mount = obj['nose_firewall'], obj['mount_nose']
    if not check.joined(wall, obj['fuselage_deck_frames']):
        bad.append('nose_firewall is off the foremost frame')
    mounts = [mount] if mount.type == 'MESH' else []  # the nacelle's placeholder is an empty
    if mounts and not check.joined(mount, wall):
        bad.append('mount_nose is off the firewall')
    parts = [obj[n] for n in ('nose_oil_tank', 'nose_lines', 'nose_controls', 'nose_leads')]
    for o in parts:
        if not check.joined(o, wall) and not (o.name == 'nose_lines' and check.joined(o, obj['nose_oil_tank'])):
            bad.append(f'{o.name} is fixed to nothing')
    bad += [f'{a} touches {b}' for a, b in check.clear(parts, mounts, 0.003)]
    engine = [o for o in obj if o.get('engine') == 'nose' and o.type == 'MESH' and not o.hide_render]  # landed
    bad += [f'{a} touches {b}' for a, b in check.clear(parts + [wall], engine, 0.005)]
    return bad
