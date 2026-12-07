"""The control cables, from the columns and pedals under the floor, round the pulleys and through
the fairleads (aircraft.cable_route_points()) to the tail and the ailerons (#30). They are in no
drawing: they only fade in as material.

From the 1929 Ford book of instruction, and #66's pulleys and fairleads:

- The aileron cables run inside the columns and leave at the columns' feet (controls.CABLE_EXITS).
  Each column's pair goes down to the outer pulley under the floor on its side, runs aft through
  the first cabin floor beam's fairlead, rises behind the seats to the pulley under the front
  spar, and turns outboard through a fairlead in every rib to the aileron, where the pair is
  shackled to a small horn bracket on the last rib.
- The elevator cables hang from the horns on the cross tube, and the rudder cables from the horns
  on the pedal tubes (pedals.CABLE_EXITS). They go down through the floor to the inner pulley on
  their side, aft through every cabin floor beam's fairlead, and up to the corner pulleys behind
  the cabin (the rudder's the lower). There each turns out through the skin over a small roller on
  the outside, and runs aft along the fuselage's side through small guide eyes to the tail. The
  elevator cable ends on a horn plate hung under its elevator; the rudder cable on a horn plate
  at the rudder's hinge line, beside the tail post. (The tail's horns are not modelled by the
  tail; these plates are the cables' own.)
- Each cable wraps a pulley over the arc it turns through, runs dead straight between contact
  points, and is slightly taut: no sag. A turnbuckle, a short barrel, sits in one place in each run.

Objects, all in no drawing (deck.add(o, drawn=False)):
- 'control cables': the cables' lengths inside the fuselage's skin.
- 'control cables outside': their lengths outside it: along the wing to the ailerons, and along
  the fuselage's side to the tail.
- 'cable turnbuckles': the barrels.
- 'cable hardware outside': the exit rollers, the guide eyes with their stems, and the horn plates.
"""

import math

import bmesh
import bpy
from mathutils import Vector

from aircraft import (CONTROL_DEPTH, FUSELAGE, SKIN_GAP, SPAN, TIP_ROUND,
                      aileron_riser, cable_route_points, frame_ys, fuselage_section, inset_ring, mesh_object, tail_point,
                      tail_span)

from . import controls, pedals
from .controls import Mesh

CABLE_R = 0.0015  # 3 mm cable
SIDES = 8  # a circle of 8 on a 3 mm cable is enough
LANE = 0.0045  # two cables side by side on one pulley, either side of its middle
STEEL = 0


# --------------------------------------------------------------------------------------------
# The path of a cable: points it passes through, and wheels it wraps.
#
# A node is ('pt', point, tag) or ('wheel', centre, axis, radius, lane). Between nodes the cable
# runs straight; round a wheel it follows the arc between the tangent it arrives on and the one it
# leaves on, the wheel being on the inside of the turn.

def pt(p, tag=None):
    return ('pt', Vector(p), tag)


def wheel(pulley, lane=0.0, r=None, tag=None, centre=None, axis=None):
    """A wheel for the cable to wrap: a route Pulley (its radius and the cable's) or, with r, a centre and axis."""
    if r is None:
        (centre, axis), r = pulley, pulley.radius + CABLE_R
    return ('wheel', Vector(centre), Vector(axis).normalized(), r, lane, tag)


def _basis(axis):
    e1 = axis.orthogonal().normalized()
    return e1, axis.cross(e1)


def _cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def _centre(n):
    return n[1] + n[2] * n[4] if n[0] == 'wheel' else n[1]


def _coplanar(a, b):
    return (a[0] == b[0] == 'wheel' and abs(a[2].dot(b[2])) > 0.9999
            and abs((_centre(b) - _centre(a)).dot(a[2])) < 1e-6)


def _direction(c1, r1, s1, c2, r2, s2):
    """The angle of the directed line leaving the circle (c1, r1, turning s1) and reaching the
    circle (c2, r2, turning s2), as 2D points; a point has radius 0."""
    d = c2 - c1
    k = s1 * r1 - s2 * r2
    return math.atan2(d.y, d.x) + math.asin(max(-1.0, min(1.0, k / d.length)))


def solve(nodes):
    """The cable's centreline for the nodes: a list of (point, corner, tag), corner true for a
    point node, which may be a bend. Tags mark the points the caller wants to find again."""
    sense = [0] * len(nodes)  # +1 anticlockwise about each wheel's axis, as e1 towards e2
    frame = {}
    for i, node in enumerate(nodes):
        if node[0] != 'wheel':
            continue
        axis = node[2]
        e1, e2 = _basis(axis)
        frame[i] = (e1, e2)
        c = _centre(node)

        def flat(q):
            v = _centre(q) - c
            return (v.dot(e1), v.dot(e2))
        a, b = flat(nodes[i - 1]), flat(nodes[i + 1])  # the way in and the way out, from the centre
        sense[i] = 1 if _cross2((-a[0], -a[1]), b) > 0 else -1

    def flat_to(i, other):
        """Node `other` as seen in wheel i's plane: (centre, radius, turning)."""
        e1, e2 = frame[i]
        c = _centre(nodes[i])
        v = _centre(nodes[other]) - c
        q = Vector((v.dot(e1), v.dot(e2)))
        if _coplanar(nodes[i], nodes[other]):
            return q, nodes[other][3], sense[other]
        return q, 0.0, 0

    # each wheel's arrival and departure angles
    out = []
    for i, node in enumerate(nodes):
        if node[0] == 'pt':
            out.append([(node[1], True, node[2])])
            continue
        e1, e2 = frame[i]
        c, r, s = _centre(node), node[3], sense[i]
        origin = Vector((0, 0))
        qa, ra, sa = flat_to(i, i - 1)
        qb, rb, sb = flat_to(i, i + 1)
        t_in = _direction(qa, ra, sa, origin, r, s)
        t_out = _direction(origin, r, s, qb, rb, sb)

        def contact(t):  # the touching point is c - s r rot90(t), with rot90(t) = (-sin t, cos t)
            return math.atan2(-s * math.cos(t), s * math.sin(t))
        a0, a1 = contact(t_in), contact(t_out)
        sweep = ((a1 - a0) * s) % (2 * math.pi)
        steps = max(2, math.ceil(sweep / math.radians(8)))
        arc = []
        for k in range(steps + 1):
            a = a0 + s * sweep * k / steps
            tag = node[5] and {0: node[5] + '<', steps: node[5] + '>'}.get(k)
            arc.append((c + (e1 * math.cos(a) + e2 * math.sin(a)) * r, False, tag))
        out.append(arc)
    return [p for group in out for p in group]


def fillet(points, radius=0.02):
    """Rounds the corners of the point nodes, each as a quadratic curve tangent to both lines."""
    out = [points[0][0]]
    tags = {}
    for i in range(1, len(points) - 1):
        p, corner, tag = points[i]
        a, b = points[i - 1][0], points[i + 1][0]
        u, w = (a - p), (b - p)
        if not corner or u.length < 1e-6 or w.length < 1e-6:
            out.append(p)
            if tag:
                tags[tag] = len(out) - 1
            continue
        turn = math.pi - u.angle(w)
        if turn < math.radians(4):
            out.append(p)
            if tag:
                tags[tag] = len(out) - 1
            continue
        length = min(radius * math.tan(turn / 2), 0.45 * u.length, 0.45 * w.length)
        p0, p2 = p + u.normalized() * length, p + w.normalized() * length
        steps = max(4, math.ceil(turn / math.radians(10)))
        if tag:
            tags[tag] = len(out) + steps // 2
        for k in range(steps + 1):
            t = k / steps
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p + t ** 2 * p2)
    out.append(points[-1][0])
    if points[-1][2]:
        tags[points[-1][2]] = len(out) - 1
    if points[0][2]:
        tags[points[0][2]] = 0
    dedup = []
    keep = {}
    for i, p in enumerate(out):
        if dedup and (p - dedup[-1]).length < 1e-6:
            keep[i] = len(dedup) - 1
            continue
        dedup.append(p)
        keep[i] = len(dedup) - 1
    return dedup, {t: keep[i] for t, i in tags.items()}


# --------------------------------------------------------------------------------------------
# Geometry helpers.

def sweep(bm, pts, r=CABLE_R, sides=SIDES):
    """A tube of radius r along the polyline pts, capped at both ends, in bm."""
    pts = [p for i, p in enumerate(pts) if i == 0 or (p - pts[i - 1]).length > 1e-7]
    if len(pts) < 2:
        return
    d = [(pts[i + 1] - pts[i]).normalized() for i in range(len(pts) - 1)]
    t = [d[0]] + [(d[i - 1] + d[i]).normalized() if (d[i - 1] + d[i]).length > 1e-6 else d[i] for i in range(1, len(d))] + [d[-1]]
    n = t[0].orthogonal().normalized()
    rings = []
    for p, tan in zip(pts, t):
        n = (n - tan * n.dot(tan)).normalized()
        b = tan.cross(n)
        rings.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * r)
                      for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            f = bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
            f.smooth = True
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])


def slab(m, centre, ex, ey, size, mat=STEEL):
    """A box centred at `centre`, with its x along ex and y along ey, of the given size."""
    ex, ey = Vector(ex).normalized(), Vector(ey).normalized()
    ez = ex.cross(ey)
    bm = m.bm
    vs = {}
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                vs[i, j, k] = bm.verts.new(Vector(centre) + ex * i * size[0] / 2 + ey * j * size[1] / 2 + ez * k * size[2] / 2)
    for axis in range(3):
        for sign in (-1, 1):
            quad = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[axis] = sign
                key[(axis + 1) % 3] = a
                key[(axis + 2) % 3] = b
                quad.append(vs[tuple(key)])
            if sign < 0:
                quad.reverse()
            if axis == 1:
                quad.reverse()
            bm.faces.new(quad).material_index = mat


def skin_half(y, z):
    """The fuselage's outer half-width at y and height z (the larger |x| of the outline there)."""
    pts, _ = fuselage_section(y)
    z = min(max(z, min(p[1] for p in pts) + 0.001), max(p[1] for p in pts) - 0.001)
    best = 0.0
    for p, q in zip(pts, pts[1:] + pts[:1]):
        if (p[1] - z) * (q[1] - z) <= 0 and p[1] != q[1]:
            best = max(best, abs(p[0] + (z - p[1]) * (q[0] - p[0]) / (q[1] - p[1])))
    return best


_sections = {}


def inside_fuselage(p):
    """Whether p, with room for the cable's thickness, is inside the fuselage's inner surface."""
    y = round(p.y / 0.01) * 0.01
    if y not in _sections:
        if not FUSELAGE[-1][0] < y < FUSELAGE[0][0]:
            return False
        ring, _ = inset_ring(y, SKIN_GAP + 2 * CABLE_R)
        _sections[y] = [(v.x, v.z) for v in ring]
    poly = _sections[y]
    hit = False
    x, z = p.x, p.z
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            hit = not hit
    return hit


def runs(pts):
    """The polyline cut where it crosses the fuselage's inner surface: a list of (inside, points),
    each run starting where the last ended."""
    out = []
    cur = [pts[0]]
    state = inside_fuselage(pts[0])
    for a, b in zip(pts, pts[1:]):
        n = max(1, math.ceil((b - a).length / 0.02))
        lo, lo_state = a, state
        for i in range(1, n + 1):
            q = a.lerp(b, i / n)
            q_state = inside_fuselage(q)
            if q_state != lo_state:
                x, y = lo, q  # the crossing, found to within a hair
                for _ in range(14):
                    mid = (x + y) / 2
                    if inside_fuselage(mid) == lo_state:
                        x = mid
                    else:
                        y = mid
                cur.append(x)
                out.append((state, cur))
                cur = [x]
                state = q_state
            lo, lo_state = q, q_state
        cur.append(b)
    out.append((state, cur))
    return [(s, c) for s, c in out if len(c) > 1 and sum((q - p).length for p, q in zip(c, c[1:])) > 1e-4]


# --------------------------------------------------------------------------------------------
# The cables.

def turnbuckle(m, a, b):
    """A barrel on the straight run from a to b: 85 mm long, with a nut at each end."""
    d = (b - a).normalized()
    mid = (a + b) / 2
    m.revolve([(0.0030, -0.0425), (0.0055, -0.0405), (0.0066, -0.034), (0.0066, 0.034), (0.0055, 0.0405), (0.0030, 0.0425)],
              mid, d, STEEL, segments=16, sharp=math.radians(60))
    for s in (-1, 1):
        m.tube(mid + d * s * 0.0425, mid + d * s * 0.0525, 0.0042, STEEL, segments=6)


def roller(m, c, skin_x):
    """The exit roller outside the skin, centre c: a wheel between two cheeks on a base plate."""
    sx = math.copysign(1, c.x)
    m.tube(c - Vector((0, 0, 0.007)), c + Vector((0, 0, 0.007)), 0.020, STEEL, segments=24)
    m.tube(c - Vector((0, 0, 0.016)), c + Vector((0, 0, 0.016)), 0.0035, STEEL, segments=8)
    for dz in (-0.011, 0.011):
        slab(m, Vector((sx * (abs(skin_x) + 0.0225), c.y, c.z + dz)), (1, 0, 0), (0, 1, 0), (0.045, 0.034, 0.004))
    slab(m, Vector((sx * (abs(skin_x) + 0.003), c.y, c.z)), (1, 0, 0), (0, 1, 0), (0.006, 0.05, 0.05))


def eye(m, p):
    """A guide eye: a block round the cable, on a stem to a foot on the skin."""
    sx = math.copysign(1, p.x)
    skin = abs(p.x) - 0.035
    slab(m, p, (1, 0, 0), (0, 1, 0), (0.016, 0.034, 0.028))
    slab(m, Vector((sx * (skin + 0.0125), p.y, p.z)), (1, 0, 0), (0, 1, 0), (0.025, 0.012, 0.012))
    slab(m, Vector((sx * (skin + 0.003), p.y, p.z)), (1, 0, 0), (0, 1, 0), (0.006, 0.05, 0.05))


def build(deck):
    route = cable_route_points()
    up = Vector((0, 0, 1))
    deck_pulleys = sorted(route['deck_pulleys'], key=lambda p: p[0].x)
    corners = route['corner_pulleys']
    fairleads = sorted(route['floor_fairleads'], key=lambda p: -p.y)
    ribs = route['rib_fairleads']
    aileron_pulleys = sorted(route['aileron_pulleys'], key=lambda p: p[0].x)
    ys = frame_ys()
    cabin = {s: [p for p in fairleads if p.x * s > 0] for s in (-1, 1)}  # nose to tail
    assert all(len(c) >= 4 for c in cabin.values()), 'the turnbuckles need four cabin fairleads a side'
    mid = len(cabin[-1]) // 2  # the turnbuckles sit between the middle two fairleads
    _sections.clear()
    if not controls.CABLE_EXITS:  # built alone, as the preview does: the starts are theirs
        controls.build(deck)
    if not pedals.CABLE_EXITS:
        pedals.build(deck)
    horns = controls.CABLE_EXITS['elevator horns']
    rudder = pedals.CABLE_EXITS['rudder']

    cables = []  # (name, points, tags)
    hardware, barrels = Mesh(), Mesh()

    def run(name, nodes, barrel):
        """Solves the nodes into a cable, with a turnbuckle between two of its tagged points."""
        pts, tags = fillet(solve(nodes))
        cables.append((name, pts, tags))
        a, b, t = barrel
        p, q = pts[tags[a]], pts[tags[b]]
        c, d = p.lerp(q, t), (q - p).normalized()
        turnbuckle(barrels, c - d * 0.0425, c + d * 0.0425)
        return pts, tags

    # ---- the ailerons: each column's pair to its wing, ending on a horn bracket on the outer rib
    for side, key in ((-1, 'left'), (1, 'right')):
        exits = controls.CABLE_EXITS[f'aileron {key} column']
        deck_pulley = deck_pulleys[0 if side < 0 else 3]
        deck_p = deck_pulley[0]
        ail_pulley = aileron_pulleys[0 if side < 0 else 1]
        ail_p = ail_pulley[0]
        top = aileron_riser(ail_p)  # where the risers leave the bulkhead for the pulley, through its cable holes
        riser_x, y_r = abs(top.x), top.y
        wing = sorted((p for p in ribs if p.x * side > 0), key=lambda p: abs(p.x))
        beam = cabin[side][0]
        for z in (beam.z + 0.45, beam.z + 1.0, beam.z + 1.55):  # guide brackets on the bulkhead, round the pair
            slab(hardware, Vector((side * (riser_x - LANE / 2), y_r + 0.0125, z)), (1, 0, 0), (0, 1, 0), (0.028, 0.012, 0.03))
            slab(hardware, Vector((side * (riser_x - LANE / 2), y_r + 0.027, z)), (1, 0, 0), (0, 1, 0), (0.05, 0.016, 0.05))
        # the aileron's horn bracket, on the outer rib (where the wing's tip rounding begins): on
        # the line of the rib fairleads, carried out to it
        outer = side * (SPAN / 2 - TIP_ROUND - 0.03)
        f0, f1 = wing[-2], wing[-1]
        end = f1 + (f1 - f0) * ((outer - f1.x) / (f1.x - f0.x))
        slab(hardware, end + Vector((side * 0.0025, 0, 0)), (1, 0, 0), (0, 1, 0), (0.005, 0.05, 0.07))
        # k = 0 is the pair's outboard cable, and the one aft on the pulley under the spar
        for k, tube in enumerate(('left', 'right') if side < 0 else ('right', 'left')):
            x_lane = side * LANE * (1 if k == 0 else -1)
            y_lane = LANE * (-1 if k == 0 else 1)
            # behind the bulkhead's aft face, beside its doorway (0.56 wide), then through it just
            # above the pair's guides and on to the pulley under the spar, arriving on its inboard side
            xr = side * (riser_x + (0.0 if k == 0 else -LANE))
            nodes = [pt(exits[tube]),
                     wheel(deck_pulley, x_lane, tag='deck'),
                     pt((deck_p.x + x_lane, beam.y + y_lane, beam.z), 'beam'),
                     pt((xr, y_r + y_lane, beam.z + 0.03)),
                     pt((xr, y_r + y_lane, top.z)),
                     pt((ail_p.x - side * 0.03, ail_p.y - 0.05 + y_lane, ail_p.z - 0.06)),
                     wheel(ail_pulley, y_lane, tag='aileron')]
            nodes += [pt(f + Vector((0, y_lane, 0))) for f in wing]
            nodes.append(pt(end + Vector((0, y_lane, 0)), 'end'))
            run(f'aileron {key} {k}', nodes, ('deck>', 'beam', 0.40 + 0.25 * k))

    # ---- the rudder and the elevators: to the tail
    pulley_in = {-1: deck_pulleys[1], 1: deck_pulleys[2]}
    for side, key in ((-1, 'left'), (1, 'right')):
        deck_pulley = pulley_in[side]
        corner = sorted((c for c in corners if c[0].x * side > 0), key=lambda c: c[0].z)  # lowest first
        for name, start, lane, pass_x, corner_pulley, t in (
                ('rudder', rudder[key], 1, 0.19, corner[0], 0.35),  # the outboard lane
                ('elevator', horns[key], -1, 0.12, corner[1], 0.65)):
            nodes = [pt(start), wheel(deck_pulley, side * LANE * lane, tag='deck')]
            nodes += [pt((side * pass_x, f.y, f.z), f'f{i}') for i, f in enumerate(cabin[side])]
            # the corner pulley, then the roller outside the skin that takes the cable aft
            (c, axis), y_out = corner_pulley, corner_pulley[0].y - corner_pulley.radius - CABLE_R
            skin = skin_half(y_out, c.z)
            roller_c = Vector((side * (skin + 0.026), y_out - 0.0215, c.z))
            roller(hardware, roller_c, side * skin)
            nodes += [wheel(corner_pulley, tag='corner'), wheel(None, r=0.0215, tag='roller', centre=roller_c, axis=axis)]
            # the way aft to the tail's horn
            if name == 'elevator':  # a plate hung under the elevator, 0.30 out, shackled on its inboard face
                along = tail_span('tailplane', True)[0] + 0.18  # out from the elevator's inner end
                under = tail_point('tailplane', along, 0.10, 'lower', True)  # the plate's top, 10% back from the hinge
                hole = Vector((side * (along - 0.0025), under.y - 0.003, under.z - 0.085))
                slab(hardware, hole + Vector((side * 0.0025, -0.005, 0.03)), (1, 0, 0), (0, 1, 0), (0.005, 0.12, 0.11))
            else:  # a plate out from the rudder's hinge line, beside the tail post, shackled on its forward edge
                hinge = tail_point('fin', tail_span('fin', True)[0] + 0.25, 0.0, 0.5, True)  # 0.25 above the rudder's foot
                arm = (CONTROL_DEPTH['fin'] / 2, CONTROL_DEPTH['fin'] / 2 + 0.11)  # from the rudder's side outwards
                hole = Vector((side * (arm[1] - 0.01), hinge.y - 0.01, hinge.z))
                slab(hardware, Vector((side * sum(arm) / 2, hinge.y - 0.055, hinge.z)), (1, 0, 0), (0, 1, 0), (arm[1] - arm[0], 0.09, 0.004))
            z0 = c.z
            for i, y in enumerate(v for v in ys if hole.y + 0.5 < v < roller_c.y - 0.4):
                f = (roller_c.y - y) / (roller_c.y - hole.y)
                z = z0 + (hole.z - z0) * f
                p = Vector((side * (skin_half(y, z) + 0.035), y, z))
                eye(hardware, p)
                nodes.append(pt(p))
            nodes.append(pt(hole, 'end'))
            run(f'{name} {key}', nodes, (f'f{mid - 1}', f'f{mid}', t))

    # ---- the meshes: the lengths inside the fuselage's skin, and those outside it
    inside, outside = bmesh.new(), bmesh.new()
    for name, pts, tags in cables:
        for within, part in runs(pts):
            sweep(inside if within else outside, part)

    made = []
    for name, bm in (('control cables', inside), ('control cables outside', outside)):
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        made.append(mesh_object(name, me, deck.coll, deck.mats['cable'], deck.parent))
    for name, m in (('cable turnbuckles', barrels), ('cable hardware outside', hardware)):
        o = m.finish(name, deck.coll, [deck.mats['steel']], deck.parent)
        o.data.shade_smooth()
        made.append(o)
    for o in made:
        deck.add(o, drawn=False)
    return made
