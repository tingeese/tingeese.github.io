"""The seats, the floor and its step, the fittings on the port wall (the centre engine's fuel
valve, the light switches) and the pen (#30).

From the photograph of NC8407 and the 1929 Ford book of instruction:

- The seats are low, with fabric cushions, which is all camera C sees of them: the tops of the
  cushions at the foot of the frame. Each stands on a frame of steel tube (two side frames with
  front and rear legs, cross tubes and raked back posts), with a pan under a sagged, creased
  cushion piped at its edges, and a back cushion on the posts. A lap belt lies on each, a little
  used: on the port seat the buckle half lies across the cushion and the other hangs down the
  aisle side; on the starboard seat both lie across it.
- The floor is grey painted plates on the floor beam, level from the bulkhead to under the panel,
  with a step down at the bulkhead, lightening holes (flanged, as stamped), overlap seams riveted
  at their edges, notches where the heavy and light frames come through, and holes where the cables
  go down: under each column's bearing, each elevator horn and each rudder horn. A worn walkway
  down the middle is in its material, as the structure's wear is.
- The centre engine's fuel valve is on the port wall beside the pilot's seat: a brass plug cock on
  a bracket, with a red lever, the supply line running up the wall and aft under the sill ledge,
  clear of the open side window, into the skin, and the outlet down and forward.
- The light switches are on a black plate on a bracket at the port seat's outer rear post, facing
  aft, with their wire running to the wall.
- The pen is a capped fountain pen (a dark barrel with a shine, a chrome clip and cap bands) left on
  the sill ledge, as in the photograph: against the skin, its cap end tucked in behind the left
  corner post where the post comes down to the sill (layout.CORNER_POST, SILL_LEDGE), so the post
  hides it from camera C, its point forward along the ledge.

Objects: 'seat left', 'seat right', 'seat belt left', 'seat belt right', 'deck floor', 'fuel
valve', 'light switches' and 'pen'. Left is port, at -x.
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import aircraft
from aircraft import BOLT, FIREWALL_Y, LEDGE, SKIN_GAP, Nodes, frame_ys, inset_ring

from .controls import Mesh
from . import controls, pedals
from .layout import BULKHEAD_Y, COLUMN_FOOT, CORNER_POST, FLOOR_Z, PEDESTAL, SEAT, SEAT_W, SILL_LEDGE
from .materials import FINISHES, finish
from .pedals import sweep

# ---------------------------------------------------------------------------------------------
# The fuselage's inner surface, for fitting things to the wall.

_rings = {}


def span(y, z):
    """(port x, starboard x) of the fuselage's inner surface at y and height z, or None."""
    k = round(y * 1000)
    if k not in _rings:
        pts, _ = inset_ring(k / 1000, SKIN_GAP)
        _rings[k] = [(p.x, p.z) for p in pts]
    poly = _rings[k]
    xs = [x0 + (z - z0) * (x1 - x0) / (z1 - z0)
          for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]) if (z0 > z) != (z1 > z)]
    return (min(xs), max(xs)) if xs else None


def wall_x(y, z, gap=0.004):
    """The port wall's x at y and z, moved in by gap."""
    return span(y, z)[0] + gap


# ---------------------------------------------------------------------------------------------
# Small builders on the shared Mesh (controls.Mesh).

def cuboid(m, centre, size, mat, rot=None):
    """A box of size (x, y, z) at centre, turned by the 3x3 matrix rot."""
    at = Matrix.Translation(centre) @ (rot.to_4x4() if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1.0))
    res = bmesh.ops.create_cube(m.bm, size=1.0, matrix=at)
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = mat


def fillet(pts, rad, steps=6):
    """The polyline pts with each interior corner rounded to a curve of about rad."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for a, p, b in zip(pts, pts[1:], pts[2:]):
        d = min(rad, 0.45 * (p - a).length, 0.45 * (b - p).length)
        s, e = p + (a - p).normalized() * d, p + (b - p).normalized() * d
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e for t in (k / steps for k in range(steps + 1))]
    return out + [pts[-1]]


def ribbon(m, pts, width, thick, mat, normal=Vector((0, 0, 1))):
    """A flat strap of width and thick along the polyline pts, its face towards normal at the
    start and carried along by the smallest turn."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    nrm = Vector(normal)
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = (nrm - t * nrm.dot(t)).normalized()
        s = t.cross(nrm)
        rows.append([p + s * w + nrm * h for w, h in ((-width / 2, thick / 2), (width / 2, thick / 2),
                                                      (width / 2, -thick / 2), (-width / 2, -thick / 2))])
    bm = m.bm
    vs = [[bm.verts.new(v) for v in row] for row in rows]
    for a, b in zip(vs, vs[1:]):
        for k in range(4):
            f = bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
            f.material_index = mat
            f.smooth = True
    for ring, flip in ((vs[0], True), (vs[-1], False)):
        bm.faces.new(ring[::-1] if flip else ring).material_index = mat


def merge(dst, src, matrix, mat):
    """Copies the bmesh src into dst, moved by matrix, smooth, in material slot mat."""
    new = {v: dst.verts.new(matrix @ v.co) for v in src.verts}
    for f in src.faces:
        nf = dst.faces.new([new[v] for v in f.verts])
        nf.material_index = mat
        nf.smooth = True


# ---------------------------------------------------------------------------------------------
# Cushions.

EDGE_R = 0.028  # a cushion's rounded edge


def _bump(u, w):
    """0 at a cushion's edges to 1 in the middle, a little aft of centre where the weight sits."""
    a = max(0.0, 1 - u * u) ** 1.2
    b = max(0.0, 1 - ((w + 0.12) / 1.12) ** 2) ** 1.2
    return a * b


def pillow(m, half, matrix, mat, sag, creases, seed, cuts=90):
    """A rounded, stuffed cushion of half sizes half = (hx, hy, hz), its top (+z) sagged by sag in
    the middle and creased along each (angle, depth) of creases, moved by matrix."""
    hx, hy, hz = half
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    inner = Vector((hx - EDGE_R, hy - EDGE_R, hz - EDGE_R))
    for v in bm.verts:
        p = Vector((v.co.x * hx, v.co.y * hy, v.co.z * hz))
        q = Vector([max(-i, min(i, c)) for c, i in zip(p, inner)])
        d = p - q
        if d.length > 1e-9:
            p = q + d.normalized() * EDGE_R
        u, w = p.x / hx, p.y / hy
        top = min(1.0, max(0.0, (p.z / hz + 0.3) / 1.3))
        top = top * top * (3 - 2 * top)
        bump = _bump(u, w)
        dz = -sag * bump
        for a, depth in creases:
            dist = abs(-math.sin(a) * p.x + math.cos(a) * (p.y + 0.12 * hy))
            dz -= depth * math.exp(-(dist / 0.006) ** 2) * math.sqrt(bump)
        dz += 0.0016 * noise.noise(Vector((p.x * 16, p.y * 16, seed))) * math.sqrt(bump)
        p.z += dz * top
        v.co = p
    merge(m.bm, bm, matrix, mat)
    bm.free()


def piping(m, half, matrix, mat, top=True):
    """The piped seam round a cushion's top (or bottom) shoulder, as a closed tube."""
    hx, hy, hz = half
    e = 0.012
    cr = EDGE_R - e
    z = hz - EDGE_R + math.sqrt(EDGE_R ** 2 - (EDGE_R - e) ** 2)
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx, cy = sx * (hx - e - cr), sy * (hy - e - cr)
        for k in range(7):
            a = math.radians(a0 + 90 * k / 6)
            pts.append(Vector((cx + cr * math.cos(a), cy + cr * math.sin(a), z if top else -z)))
    sweep(m, [matrix @ p for p in pts], 0.0043, mat, closed=True, segments=8)


def cushion_top(half, sag, x, y):
    """The height of a cushion's sagged top above its middle plane, at (x, y) in its plan."""
    hx, hy, hz = half
    return hz - sag * _bump(x / hx, y / hy)


# ---------------------------------------------------------------------------------------------
# Materials made here.

def _once(name, make):
    return bpy.data.materials.get(name) or make()


def floor_material():
    """Grey painted plates, the paint scuffed through to bare metal down the walkway and along the
    seams, which are in the object's own (airframe) coordinates."""
    def make():
        m = bpy.data.materials.new('floor plate')
        grey = FINISHES['grey_paint'][0]  # the flight deck's grey paint
        m.diffuse_color = (*grey, 1)
        nt = m.node_tree
        n = Nodes(nt)
        bsdf = nt.nodes['Principled BSDF']
        member = n.new('ShaderNodeAttribute', attribute_name='member', attribute_type='GEOMETRY').outputs['Fac']
        rnd = n.new('ShaderNodeObjectInfo').outputs['Random']
        vary = n.math('SUBTRACT', n.math('FRACT', n.math('ADD', member, rnd)), 0.5)
        paint = n.scale((*grey, 1), n.math('ADD', 1.0, n.math('MULTIPLY', vary, 0.16)))
        pos = n.new('ShaderNodeSeparateXYZ', ((0, n.new('ShaderNodeTexCoord').outputs['Object']),))
        x, y = pos.outputs[0], pos.outputs[1]
        ax = n.math('ABSOLUTE', x)
        walk = n.new('ShaderNodeMapRange', ((0, ax), (1, 0.19), (2, 0.07), (3, 0.0), (4, 1.0)),
                     interpolation_type='SMOOTHSTEP').outputs[0]
        scuff = n.ramp(n.noise(n.xyz(x, y, 0.0), 28.0, 5.0, 0.6), 0.38, 0.62)
        patch = n.ramp(n.noise(n.xyz(x, y, 3.0), 6.0, 2.0, 0.5), 0.25, 0.7)
        wear = n.math('MULTIPLY', walk, n.math('ADD', 0.18, n.math('MULTIPLY', scuff, patch)), clamp=True)
        grime = n.ramp(n.noise(n.xyz(x, y, 9.0), 9.0, 3.0, 0.6), 0.3, 0.8)
        paint = n.scale(paint, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', grime, 0.22)))
        n.put(bsdf.inputs['Base Color'], n.mix(paint, (0.52, 0.53, 0.53), wear))
        n.put(bsdf.inputs['Roughness'], n.mix(0.5, 0.42, wear))
        n.put(bsdf.inputs['Metallic'], n.math('MULTIPLY', wear, 0.9))
        return m
    return _once('floor plate', make)


def extra_materials():
    out = {'floor': floor_material()}
    out['belt'] = _once('belt webbing', lambda: finish('belt webbing', (0.30, 0.26, 0.17), 0.85, 0.0, 0.12))
    out['brass'] = _once('brass', lambda: finish('brass', (0.55, 0.32, 0.08), 0.30, 1.0, 0.10))

    def lacquer():
        m = finish('pen lacquer', (0.010, 0.009, 0.012), 0.16, 0.0, 0.10)
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Coat Weight'].default_value = 0.5
        b.inputs['Coat Roughness'].default_value = 0.03
        return m
    out['lacquer'] = _once('pen lacquer', lacquer)
    return out


# ---------------------------------------------------------------------------------------------
# The seats.

CUSHION_T = 0.09
RAIL_R = 0.0095
RAKE = math.radians(8)
BACK_T = 0.0375  # the back cushion's half thickness
FRAME_X = SEAT_W / 2 - 0.04  # each side frame's distance from the seat's centre


def post_y(y_back, cushion_z, z):
    """y of a seat's back posts at height z: behind the raked back cushion."""
    return y_back - 2 * BACK_T - 0.016 - math.tan(RAKE) * (z - cushion_z)


STEEL, FABRIC, GREY = range(3)


def seat_frame(m, x0, y_front, y_back, cushion_z, back_top, rail_z):
    """The tube frame: each side's front leg, rail and raked back post, a rear leg, the cross tubes
    and feet."""
    yf, yr = y_front - 0.05, y_back - 0.07
    pad = rail_z - FLOOR_Z

    top = back_top - 0.03
    for s in (-1, 1):
        xs = x0 + s * FRAME_X
        m.revolve([(0, 0), (0.026, 0), (0.026, 0.004), (0, 0.004)], (xs, yf, FLOOR_Z), (0, 0, 1), STEEL)
        m.revolve([(0, 0), (0.026, 0), (0.026, 0.004), (0, 0.004)], (xs, yr, FLOOR_Z), (0, 0, 1), STEEL)
        path = [(xs, yf, FLOOR_Z + 0.004), (xs, yf, rail_z), (xs, yr, rail_z), (xs, post_y(y_back, cushion_z, rail_z + 0.06), rail_z + 0.06),
                (xs, post_y(y_back, cushion_z, top), top)]
        sweep(m, fillet(path, 0.05), RAIL_R, STEEL)
        sweep(m, [(xs, yr, rail_z), (xs, yr, FLOOR_Z + 0.004)], RAIL_R, STEEL)
    for y, z in ((yf, rail_z), (yr, rail_z), (post_y(y_back, cushion_z, top), top)):
        sweep(m, [(x0 - FRAME_X, y, z), (x0 + FRAME_X, y, z)], RAIL_R * 0.85, STEEL)
    # a diagonal brace each side, from the rear leg's foot to the rail's middle
    for s in (-1, 1):
        xs = x0 + s * FRAME_X
        sweep(m, [(xs, yr + 0.0, FLOOR_Z + 0.07), (xs, (yf + yr) / 2, rail_z)], RAIL_R * 0.6, STEEL, segments=8)
    return pad


def seat(deck, side, params):
    x0, y_front, y_back, cushion_z, back_top = params
    m = Mesh()
    rail_z = cushion_z - CUSHION_T - 0.0125
    seat_frame(m, x0, y_front, y_back, cushion_z, back_top, rail_z)
    pan_z = rail_z + RAIL_R + 0.0015
    cuboid(m, (x0, (y_front + y_back) / 2 - 0.035, pan_z), (0.43, y_front - y_back + 0.04, 0.003), GREY)
    # the seat cushion: sagged, creased, piped
    half = (SEAT_W / 2, (y_front - y_back) / 2, CUSHION_T / 2)
    at = Matrix.Translation((x0, (y_front + y_back) / 2, cushion_z - CUSHION_T / 2))
    rng = random.Random(f'seat {side}')
    creases = [(math.radians(rng.uniform(-70, 70)), rng.uniform(0.0015, 0.0032)) for _ in range(4)]
    sag = 0.026
    pillow(m, half, at, FABRIC, sag, creases, rng.random() * 50)
    piping(m, half, at, FABRIC, True)
    piping(m, half, at, FABRIC, False)
    # the back cushion, stood up and raked: its top aft
    bottom = pan_z + 0.002
    bh = (back_top - bottom) / 2
    zc = bottom + bh
    yc = y_back - BACK_T - math.tan(RAKE) * (zc - cushion_z)
    bhalf = (SEAT_W / 2 - 0.005, bh, BACK_T)
    bat = Matrix.Translation((x0, yc, zc)) @ Matrix.Rotation(RAKE - math.pi / 2, 4, 'X')
    pillow(m, bhalf, bat, FABRIC, 0.016, [(math.radians(rng.uniform(-60, 60)), 0.0025) for _ in range(3)],
           rng.random() * 50)
    piping(m, bhalf, bat, FABRIC, True)
    piping(m, bhalf, bat, FABRIC, False)
    o = m.finish(f'seat {side}', deck.coll, [deck.mats['steel'], deck.mats['fabric'], deck.mats['grey_paint']],
                 deck.parent)
    o.data.shade_smooth()
    for s in (-1, 1):
        for y in (y_front - 0.05, y_back - 0.07):
            deck.fast.bolt((x0 + s * FRAME_X, y, FLOOR_Z + 0.004), (0, 0, -1), 0.006, BOLT * 0.8)
    return deck.add(o), half, at, sag, rail_z


def lap_belt(deck, side, params, half, at, sag, rail_z):
    """A lap belt lying on the cushion: the buckle half from the outer side, the tongue half from
    the inner side, lying across or hanging down the aisle side."""
    x0, y_front, y_back, cushion_z, back_top = params
    mats = extra_materials()
    out = -1 if x0 < 0 else 1  # the outer side's sign in x
    m = Mesh()
    BELT, METAL = 0, 1
    ym = (y_front + y_back) / 2 + 0.01
    base = at.translation
    hx, hy, hz = half

    def on_top(x, y):  # world point just above the cushion's top at plan (x, y)
        return Vector((x, y, base.z + cushion_top(half, sag, x - base.x, y - base.y) + 0.0032))

    # the buckle half: from the outer anchor, over the shoulder, across to the middle
    a = [Vector((x0 + out * (hx + 0.004), ym + 0.01, cushion_z - 0.055)),
         Vector((x0 + out * (hx - 0.004), ym + 0.01, cushion_z - 0.02))]
    across = []
    for k in range(1, 13):
        t = k / 12
        x = x0 + out * (hx - 0.03 - t * (hx - 0.03 - 0.02))
        across.append(on_top(x, ym + 0.01 + 0.05 * t + 0.012 * math.sin(t * 5)))
    ribbon(m, fillet(a + across, 0.03), 0.050, 0.003, BELT)
    end = across[-1]
    cuboid(m, end + Vector((-out * 0.020, 0.012, 0.003)), (0.052, 0.040, 0.007), METAL,
           Matrix.Rotation(math.radians(8 * out), 3, 'Z'))
    cuboid(m, end + Vector((-out * 0.020, 0.012, 0.0072)), (0.030, 0.022, 0.003), METAL,
           Matrix.Rotation(math.radians(8 * out), 3, 'Z'))
    # the tongue half, from the inner side
    inner = -out
    if side == 'left':
        # hangs down the aisle side from its anchor on the frame, the tongue near the floor
        ax = x0 + inner * FRAME_X
        path = [Vector((ax, ym - 0.02, rail_z + 0.02)), Vector((ax + inner * 0.043, ym - 0.02, rail_z - 0.01)),
                Vector((ax + inner * 0.050, ym - 0.018, rail_z - 0.07)), Vector((ax + inner * 0.046, ym - 0.012, FLOOR_Z + 0.07)),
                Vector((ax + inner * 0.040, ym - 0.01, FLOOR_Z + 0.03))]
        ribbon(m, fillet(path, 0.05), 0.050, 0.003, BELT, normal=Vector((inner, 0, 0)))
        cuboid(m, path[-1] + Vector((0, 0, -0.018)), (0.022, 0.006, 0.046), METAL)
    else:
        b = [Vector((x0 + inner * (hx + 0.004), ym - 0.05, cushion_z - 0.055)),
             Vector((x0 + inner * (hx - 0.004), ym - 0.05, cushion_z - 0.02))]
        across = []
        for k in range(1, 13):
            t = k / 12
            x = x0 + inner * (hx - 0.03 - t * (hx - 0.03 - 0.045))
            across.append(on_top(x, ym - 0.05 - 0.07 * t + 0.014 * math.sin(t * 4)))
        ribbon(m, fillet(b + across, 0.03), 0.050, 0.003, BELT)
        cuboid(m, across[-1] + Vector((inner * 0.010, -0.014, 0.0065)), (0.020, 0.034, 0.004), METAL,
               Matrix.Rotation(math.radians(-14 * inner), 3, 'Z'))
    o = m.finish(f'seat belt {side}', deck.coll, [mats['belt'], deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    return deck.add(o)


# ---------------------------------------------------------------------------------------------
# The floor.

PLATE_T = 0.004
INSET = 0.03  # the floor's edge from the wall
HOLE_R = 0.038

def cable_holes():
    """(x, y, r) of each hole where a cable goes down through the floor, read from the cable exits
    the columns and pedals recorded when they were built; without them (a seats-only preview), from
    the same modules' constants."""
    out = []
    aileron = [v for k, v in controls.CABLE_EXITS.items() if k.startswith('aileron')]
    if aileron:
        out += [((p['left'].x + p['right'].x) / 2, p['left'].y, 0.034) for p in aileron]
    else:
        out += [(sx * COLUMN_FOOT[0], COLUMN_FOOT[1], 0.034) for sx in (-1, 1)]
    horns = controls.CABLE_EXITS.get('elevator horns')
    out += [(p.x, p.y, 0.022) for p in horns.values()] if horns else \
        [(sx * controls.HORN_X, COLUMN_FOOT[1], 0.022) for sx in (-1, 1)]
    rudder = pedals.CABLE_EXITS.get('rudder')
    out += [(p.x, p.y, 0.022) for p in rudder.values()] if rudder else \
        [(x, pedals.TUBE_Y, 0.022) for x in pedals.HORN_X.values()]
    return out


LIGHTENING = [(sx * 0.075, y, HOLE_R) for sx in (-1, 1) for y in (1.85, 2.05, 2.25, 2.45)]
LIGHTENING += [(sx * 0.60, y, HOLE_R) for sx in (-1, 1) for y in (2.65, 2.82, 2.99)]
SEAMS_X = (-0.15, 0.15)
# The forward seam lies between the rudder horns' holes (y 3.05) and the firewall's aft face.
SEAMS_Y = (2.20, FIREWALL_Y - 0.05)
STEP_DROP = 0.06  # the cabin floor's top below the flight deck's


def floor_front():
    """Where the floor ends: the last y at which the fuselage's inside is wide enough above the
    plate's underside."""
    y = 3.60
    while y > BULKHEAD_Y:
        s = span(y, FLOOR_Z - PLATE_T - 0.004)
        if s and s[1] - s[0] > 0.7:
            return min(y - 0.02, FIREWALL_Y)
        y -= 0.01
    raise ValueError('no floor')


def floor_edge(front):
    """The floor's port edge, nose to tail, as (x, y) points: inset from the wall, notched where
    the heavy and light frames stand."""
    ys = frame_ys()
    notches = [(y, 0.034, 0.09) for y in ys] + [(y + s * 0.3167, 0.02, 0.045) for y in ys for s in (-1, 1)]
    notches = [(y, w, d) for y, w, d in notches if BULKHEAD_Y < y < front]
    cut = sorted({round(y, 4) for y, w, _ in notches for y in (y - w, y + w)})

    def edge(y, aft):
        x = span(y, FLOOR_Z - 0.001)[0] + INSET
        for yy, w, d in notches:
            if yy - w + 1e-6 < y < yy + w - 1e-6 or (y == yy - w and aft) or (y == yy + w and not aft):
                x += d
        return x

    samples = sorted({round(front - k * 0.06, 4) for k in range(60) if front - k * 0.06 > BULKHEAD_Y} |
                     {front, BULKHEAD_Y})
    pts = []
    for y in sorted(set(samples) | set(cut), reverse=True):
        inside = any(yy - w < y < yy + w for yy, w, _ in notches)
        if inside:
            pts.append((edge(y, True), y))
            continue
        if any(abs(y - (yy + w)) < 1e-6 for yy, w, _ in notches):  # the notch's forward edge, going aft
            pts.append((span(y, FLOOR_Z - 0.001)[0] + INSET, y))
            pts.append((edge(y - 1e-5, True), y))
        elif any(abs(y - (yy - w)) < 1e-6 for yy, w, _ in notches):  # its aft edge
            pts.append((edge(y + 1e-5, True), y))
            pts.append((span(y, FLOOR_Z - 0.001)[0] + INSET, y))
        else:
            pts.append((span(y, FLOOR_Z - 0.001)[0] + INSET, y))
    return pts


def plate_with_holes(m, outline, holes, mat):
    """The outline (x, y points, round the plate once) with round holes as a plate PLATE_T thick,
    its top at FLOOR_Z."""
    bm = bmesh.new()
    loops = [[(x, y) for x, y in outline]]
    for hx, hy, r in holes:
        loops.append([(hx + r * math.cos(2 * math.pi * k / 28), hy + r * math.sin(2 * math.pi * k / 28))
                      for k in range(28)])
    edges = []
    for loop in loops:
        vs = [bm.verts.new((x, y, 0.0)) for x, y in loop]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    res = bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=False)
    faces = [f for f in res['geom'] if isinstance(f, bmesh.types.BMFace)]
    drop = [f for f in faces if any((f.calc_center_median().x - hx) ** 2 + (f.calc_center_median().y - hy) ** 2
                                    < r * r for hx, hy, r in holes)]
    bmesh.ops.delete(bm, geom=drop, context='FACES_ONLY')
    faces = [f for f in faces if f.is_valid]
    bmesh.ops.solidify(bm, geom=faces, thickness=PLATE_T)
    top = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z += FLOOR_Z - top
    for f in bm.faces:
        f.material_index = mat
    for f in bm.faces:
        f.smooth = False
    merge(m.bm, bm, Matrix.Identity(4), mat)
    bm.free()


def floor(deck):
    mats = extra_materials()
    m = Mesh()
    PLATE, STEELM = 0, 1
    front = floor_front()
    port = floor_edge(front)
    outline = port + [(-x, y) for x, y in reversed(port)]
    cable = cable_holes()
    plate_with_holes(m, outline, cable + LIGHTENING, PLATE)
    # flanges round the lightening holes: a stamped lip
    for hx, hy, r in LIGHTENING:
        m.revolve([(r - 0.003, 0.0), (r - 0.003, 0.0045), (r + 0.002, 0.0045), (r + 0.0085, 0.0)], (hx, hy, FLOOR_Z),
                  (0, 0, 1), PLATE, sharp=math.pi, segments=28)
    # overlap seams: strips along and across, riveted at their edges
    for x in SEAMS_X:
        cuboid(m, (x, (front + BULKHEAD_Y) / 2, FLOOR_Z + 0.0013), (0.032, front - BULKHEAD_Y - 0.02, 0.0026), PLATE)
    for y in SEAMS_Y:
        lo, hi = span(y, FLOOR_Z)[0] + INSET + 0.1, span(y, FLOOR_Z)[1] - INSET - 0.1
        cuboid(m, ((lo + hi) / 2, y, FLOOR_Z + 0.0013), (hi - lo, 0.032, 0.0026), PLATE)
    # the step down at the bulkhead: a riser, its nosing and the cabin floor's stub behind it
    inner = span(BULKHEAD_Y, FLOOR_Z)
    lo, hi = inner[0] + INSET, inner[1] - INSET
    cuboid(m, ((lo + hi) / 2, BULKHEAD_Y - 0.002, FLOOR_Z - STEP_DROP / 2), (hi - lo, 0.004, STEP_DROP), PLATE)
    cuboid(m, ((lo + hi) / 2, BULKHEAD_Y + 0.012, FLOOR_Z + 0.003), (hi - lo, 0.034, 0.006), STEELM)
    cuboid(m, ((lo + hi) / 2, BULKHEAD_Y + 0.0285, FLOOR_Z + 0.0015), (hi - lo, 0.003, 0.003), STEELM)
    z = FLOOR_Z - STEP_DROP
    back = BULKHEAD_Y - 0.32
    sl, sr = (max(span(y, z - 0.004)[0] for y in (back, BULKHEAD_Y)) + INSET,
              min(span(y, z - 0.004)[1] for y in (back, BULKHEAD_Y)) - INSET)
    cuboid(m, ((sl + sr) / 2, (back + BULKHEAD_Y) / 2, z - PLATE_T / 2), (sr - sl, BULKHEAD_Y - back, PLATE_T), PLATE)
    o = m.finish('deck floor', deck.coll, [mats['floor'], deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    o.data.polygons.foreach_set('use_smooth', [False] * len(o.data.polygons))
    deck.add(o)
    rivet_floor(deck, front, lo, hi, cable)
    return o


def rivet_floor(deck, front, lo, hi, cable):
    """Rivets along each seam's edges, and along the step's nosing, clear of the holes and of
    whatever stands on the floor."""
    def clear(x, y):
        if any((x - hx) ** 2 + (y - hy) ** 2 < (r + 0.014) ** 2 for hx, hy, r in cable + LIGHTENING):
            return False
        if abs(x) < 0.16 and PEDESTAL[1] - 0.01 < y < PEDESTAL[0] + 0.01:  # the pedestal's foot
            return False
        if abs(abs(x) - COLUMN_FOOT[0]) < 0.07 and abs(y - COLUMN_FOOT[1]) < 0.07:
            return False
        return True

    up = (0, 0, 1)
    ys = [BULKHEAD_Y + 0.05 + k * 0.05 for k in range(int((front - BULKHEAD_Y - 0.1) / 0.05) + 1)]
    for x in SEAMS_X:
        for dx in (-0.0125, 0.0125):
            for y in ys:
                if clear(x + dx, y):
                    deck.fast.rivet((x + dx, y, FLOOR_Z + 0.0026), up)
    for y in SEAMS_Y:
        a, b = span(y, FLOOR_Z)[0] + INSET + 0.1, span(y, FLOOR_Z)[1] - INSET - 0.1
        n = int((b - a) / 0.05)
        for dy in (-0.0125, 0.0125):
            for k in range(n + 1):
                x = a + k * (b - a) / n
                if clear(x, y + dy) and not any(abs(x - sx) < 0.03 for sx in SEAMS_X):
                    deck.fast.rivet((x, y + dy, FLOOR_Z + 0.0026), up)
    n = int((hi - lo) / 0.06)
    for k in range(n + 1):
        deck.fast.rivet((lo + 0.03 + k * (hi - lo - 0.06) / n, BULKHEAD_Y + 0.012, FLOOR_Z + 0.006), up)


# ---------------------------------------------------------------------------------------------
# The fuel valve and the light switches.

SUPPLY_UNDER = 0.030  # the fuel valve's supply line runs aft this far below the sill ledge's underside
SUPPLY_AFT = 0.27  # and turns out into the skin this far aft of the valve
SUPPLY_OFF = 0.064  # its run's axis off the wall, inboard of the light frame it passes


def fuel_valve(deck):
    mats = extra_materials()
    BRASS, STEELM, RED, GREY_ = range(4)
    m = Mesh()
    _, y_front, y_back, cushion_z, back_top = SEAT[0]
    vy, vz = y_front - 0.14, cushion_z + 0.10  # beside the pilot's seat, above its cushion
    plate_h = 0.16
    px = wall_x(vy, vz + plate_h / 2, 0.003)  # clear of the wall at the plate's top, which leans in
    cuboid(m, (px + 0.002, vy, vz), (0.004, 0.10, plate_h), GREY_)
    vx = px + 0.080
    for dy in (-0.035, 0.035):
        for dz in (-0.06, 0.06):
            deck.fast.bolt((px + 0.004, vy + dy, vz + dz), (-1, 0, 0), 0.005, BOLT * 0.8)
    cuboid(m, ((px + vx) / 2, vy, vz - 0.01), (vx - px, 0.030, 0.034), GREY_)  # the arm
    # the plug cock: a barrel on the arm, its taper and stem on top, port stubs each end
    m.revolve([(0, -0.036), (0.020, -0.036), (0.025, -0.030), (0.025, 0.020), (0.019, 0.026), (0, 0.026)],
              (vx, vy, vz), (0, 0, 1), BRASS, sharp=math.radians(50))
    m.revolve([(0.014, 0.026), (0.020, 0.026), (0.020, 0.034), (0.013, 0.036), (0.013, 0.050), (0.0, 0.050)],
              (vx, vy, vz), (0, 0, 1), BRASS, sharp=math.radians(50))
    for sy in (-1, 1):  # the ports' flanged stubs along the wall
        m.revolve([(0.0, 0.0), (0.0145, 0.0), (0.0145, 0.026), (0.021, 0.026), (0.021, 0.034), (0, 0.034)],
                  (vx, vy + sy * 0.020, vz), (0, sy, 0), BRASS, sharp=math.radians(50))
    # the lever: red, flat, swung aft and out, with a ball at its end
    lever = Vector((0.45, -1.0, 0)).normalized()
    top = Vector((vx, vy, vz + 0.056))
    cuboid(m, top + lever * 0.04, (0.016, 0.115, 0.007), RED,
           Matrix.Rotation(-math.atan2(lever.x, -lever.y), 3, 'Z'))
    m.revolve([(0.0, -0.013), (0.011, -0.009), (0.013, 0.0), (0.011, 0.009), (0.0, 0.013)], top + lever * 0.098,
              (0, 0, 1), RED)
    m.revolve([(0.0, 0.0), (0.011, 0.0), (0.011, 0.004), (0, 0.004)], top + Vector((0, 0, 0.0035)), (0, 0, 1), STEELM)
    # the lines: the supply aft along the wall from the aft port, the outlet down and forward
    def line(points, off=0.050):
        return [Vector((wall_x(y, z, 0.0) + off, y, z)) for y, z in points]

    r = 0.0095
    # The supply comes from the tanks in the wing: it rises up the wall to run aft under the sill
    # ledge, clear of the open side window above it, and turns out to a flanged bulkhead fitting,
    # where it passes out through the skin to go up inside the wall. The fitting's flange stands at
    # the structure's distance inside the skin (SKIN_GAP), as everything inside does.
    run_z = SILL_LEDGE[0] - LEDGE[0] - SUPPLY_UNDER
    out_y = vy - SUPPLY_AFT
    wall = Vector((wall_x(out_y, run_z + r + 0.012, 0.0) + 0.002, out_y, run_z))  # clear of the wall at its top, which leans in
    sweep(m, [Vector((vx, vy - 0.054, vz))] + fillet(line([(vy - 0.11, vz), (vy - 0.11, run_z - 0.05)])
                                                     + line([(vy - 0.13, run_z), (out_y + 0.06, run_z)], SUPPLY_OFF)
                                                     + [Vector((wall_x(out_y, run_z, 0.0) + 0.020, out_y, run_z)), wall], 0.05),
          r, STEELM)
    m.revolve([(0.0, 0.0), (r + 0.010, 0.0), (r + 0.010, 0.004), (r + 0.003, 0.006), (r + 0.003, 0.016), (0.0, 0.016)],
              wall, (1, 0, 0), BRASS)
    for a in (math.pi / 4 + k * math.pi / 2 for k in range(4)):  # the flange's screws
        deck.fast.rivet(wall + Vector((0.004, math.cos(a) * (r + 0.006), math.sin(a) * (r + 0.006))), (1, 0, 0), 0.005)
    sweep(m, [Vector((vx, vy + 0.054, vz))] + fillet(line([(vy + 0.10, vz), (vy + 0.10, FLOOR_Z + 0.12), (PEDESTAL[0] + 0.02, FLOOR_Z + 0.12)]), 0.06),
          r, STEELM)
    for y, z, along, off in ((vy - 0.11, vz + 0.12, (0, 0, 1), 0.050), (vy - 0.11, (vz + run_z) / 2, (0, 0, 1), 0.050),
                             ((vy - 0.13 + out_y + 0.06) / 2, run_z, (0, 1, 0), SUPPLY_OFF),
                             (vy + 0.10, FLOOR_Z + 0.20, (0, 0, 1), 0.050), (vy + 0.35, FLOOR_Z + 0.12, (0, 1, 0), 0.050)):
        x = wall_x(y, z, 0.0) + off  # clips on stand-offs
        cuboid(m, (x - off / 2 + 0.004, y, z), (off, 0.012, 0.012), GREY_)
        m.revolve([(r, -0.007), (r + 0.003, -0.007), (r + 0.003, 0.007), (r, 0.007)], (x, y, z), along, STEELM)
    o = m.finish('fuel valve', deck.coll, [mats['brass'], deck.mats['steel'], deck.mats['red_paint'],
                                          deck.mats['grey_paint']], deck.parent)
    o.data.shade_smooth()
    return deck.add(o)


def light_switches(deck):
    """A black plate on a bracket at the port seat's outer rear post, facing aft, two toggles and
    the wire to the wall."""
    x0, y_front, y_back, cushion_z, back_top = SEAT[0]
    BLACK, STEELM, RUBBER, POLISHED = range(4)
    m = Mesh()

    z = cushion_z + 0.20
    post_x = x0 - FRAME_X
    py = post_y(y_back, cushion_z, z) - 0.014
    px = post_x - 0.075
    cuboid(m, ((post_x + px) / 2 - 0.01, post_y(y_back, cushion_z, z) - 0.006, z), (abs(post_x - px) + 0.04, 0.020, 0.030), STEELM)
    cuboid(m, (px, py, z), (0.075, 0.004, 0.105), BLACK)
    for dx in (-0.030, 0.030):
        for dz in (-0.045, 0.045):
            deck.fast.rivet((px + dx, py - 0.002, z + dz), (0, -1, 0), 0.0072)
    for k, dx in enumerate((-0.016, 0.016)):
        base = Vector((px + dx, py - 0.002, z + 0.004))
        m.revolve([(0.0, 0.0), (0.0075, 0.0), (0.0075, 0.0035), (0.0050, 0.0045), (0, 0.0045)], base, (0, -1, 0), STEELM,
                  sharp=math.radians(50), segments=12)
        tilt = math.radians(24 if k == 0 else -24)
        tip = base + Vector((0, -0.012, 0.014 * math.sin(tilt) * 2.0))
        m.tube(base, tip, 0.0036, POLISHED, segments=10)
        m.revolve([(0.0, -0.0055), (0.0048, -0.0030), (0.0058, 0), (0.0048, 0.003), (0, 0.0055)], tip,
                  tip - base, POLISHED, segments=10)
    # the wire to the wall, black rubber
    wy = py - 0.008
    pts = [Vector((px + 0.016, py - 0.004, z - 0.052)), Vector((px + 0.016, wy, z - 0.085)),
           Vector((px - 0.01, wy - 0.004, z - 0.12)), Vector((wall_x(wy - 0.004, z - 0.16, 0.007), wy - 0.004, z - 0.16))]
    sweep(m, fillet(pts, 0.04), 0.0032, RUBBER, segments=8)
    o = m.finish('light switches', deck.coll, [deck.mats['black_paint'], deck.mats['steel'], deck.mats['rubber'],
                                              deck.mats['polished']], deck.parent)
    o.data.shade_smooth()
    return deck.add(o)


# ---------------------------------------------------------------------------------------------
# The pen.

PEN_LENGTH = 0.135
PEN_R = 0.0058
PEN_YAW = math.radians(7)  # its point turned this far in from along the wall


_ledge_tree = None


def ledge(x, y):
    """The height of the first upward-facing surface under (x, y) in the level airframe's frame
    below SILL_LEDGE's height, by rays cast down from just above it: onto the scene as built so
    far (the structure, whose sill longeron runs along the ledge), and onto the sill ledge's top
    faces as aircraft.cockpit_frames() lays them out (box_section(*LEDGE) along each of its lines,
    its depth inwards), since the ledge is built after the flight deck. None if both miss."""
    global _ledge_tree
    if _ledge_tree is None:
        verts, faces = [], []
        for a, b, towards in aircraft.cockpit_frames()['ledges']:
            a, b = Vector(a), Vector(b)
            mid = (a + b) / 2
            inward = Vector(towards) - mid
            inward = (inward - (b - a).normalized() * inward.dot((b - a).normalized())).normalized()
            up = Vector((0, 0, LEDGE[0] / 2))
            k = len(verts)
            verts += [a + up, b + up, b + up + inward * LEDGE[1], a + up + inward * LEDGE[1]]
            faces.append((k, k + 1, k + 2, k + 3))
        _ledge_tree = BVHTree.FromPolygons(verts, faces)
    start = Vector((x, y, SILL_LEDGE[0] + 0.05))
    hits = []
    hit, _, _, _ = _ledge_tree.ray_cast(start, Vector((0, 0, -1)), 0.12)
    if hit is not None:
        hits.append(hit.z)
    att = bpy.data.objects['attitude'].matrix_world
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ok, loc, normal, _, _, _ = bpy.context.scene.ray_cast(deps, att @ start, att.to_3x3() @ Vector((0, 0, -1)), distance=0.12)
    if ok and (att.to_3x3().inverted() @ normal).z > 0.3:
        hits.append((att.inverted() @ loc).z)
    return max(hits) if hits else None


def pen(deck):
    """A capped fountain pen: finial, cap with two bands and a clip, barrel and section tapering to
    the tip. Built along +y with its middle at the origin, the clip end aft, then laid on the sill
    ledge with its cap end behind the left corner post."""
    LAC, CHROME = 0, 1
    m = Mesh()
    h = PEN_LENGTH / 2
    r = PEN_R
    o = Vector((0, -h, 0))
    axis = (0, 1, 0)
    profile = [(0.0, 0.0), (0.0030, 0.0004), (0.0050, 0.0026), (r + 0.0003, 0.0072), (r + 0.0004, 0.052),
               (r - 0.0004, 0.0535), (r - 0.0004, 0.090), (r - 0.0014, 0.098), (r - 0.0030, 0.1105),
               (0.0030, 0.1280), (0.0012, 0.1335), (0.0, 0.135)]
    m.revolve(profile, o, axis, LAC, sharp=math.radians(70), segments=40)
    for t, w in ((0.0075, 0.0022), (0.0505, 0.0030)):  # the cap's bands
        m.revolve([(r + 0.0003, t - w / 2), (r + 0.0012, t - w / 2), (r + 0.0012, t + w / 2), (r + 0.0003, t + w / 2)],
                  o, axis, CHROME, segments=40)
    # the clip: a flat strip from near the finial, standing off the cap, with a rounded tip
    m.prism([(-0.0017, r + 0.0003), (0.0017, r + 0.0003), (0.0017, r + 0.0016), (-0.0017, r + 0.0016)],
            (o.y + 0.012, o.y + 0.046), CHROME)
    m.revolve([(0.0, 0.0), (0.0021, 0.0), (0.0021, 0.0013), (0.0, 0.0013)], o + Vector((0, 0.046, r + 0.0016)),
              (0, 1, 0), CHROME, segments=12)
    m.prism([(-0.0017, r - 0.0004), (0.0017, r - 0.0004), (0.0017, r + 0.0016), (-0.0017, r + 0.0016)],
            (o.y + 0.0085, o.y + 0.0135), CHROME)
    # pushed in and left on the sill ledge, against the skin, its cap end against the left corner
    # post where the post comes down to the sill, its point aft along the ledge, a little turned
    # out and rolled. (Before #76 it lay forward of the post; the ledge now ends beside the panel,
    # just ahead of the post.) Where the ledge's top is comes
    # from rays cast down onto it at the pen's two ends, so it follows the ledge.
    post, _, (post_w, _) = CORNER_POST
    rear_y = post.y - post_w / 2 - 0.0015
    tip_y = rear_y - 2 * h * math.cos(PEN_YAW)
    rear_x = wall_x(rear_y, SILL_LEDGE[0] + r, r + 0.0015)
    tip_x = rear_x + 2 * h * math.sin(PEN_YAW)
    hits = [ledge(rear_x, rear_y), ledge(tip_x, tip_y)]
    if None in hits:
        raise RuntimeError(f'pen: no sill ledge under it at y {rear_y:.3f} to {tip_y:.3f}')
    rear_z, tip_z = hits[0] + r, hits[1] + r
    rear = Vector((rear_x, rear_y, rear_z))
    tip = Vector((tip_x, tip_y, tip_z))
    along = (tip - rear).normalized().to_track_quat('Y', 'Z').to_matrix().to_4x4()
    at = Matrix.Translation((rear + tip) / 2) @ along @ Matrix.Rotation(math.radians(38), 4, 'Y')
    bmesh.ops.transform(m.bm, matrix=at, verts=m.bm.verts)
    p = m.finish('pen', deck.coll, [extra_materials()['lacquer'], deck.mats['polished']], deck.parent)
    p.data.shade_smooth()
    return deck.add(p)


def floor_clearance(deck):
    """The names of the objects that cut into the floor: the columns, the pedals and their frame,
    and the pedestal, tested by BVH overlap against 'deck floor'. Their points are raised half a
    millimetre first, so parts that stand on the floor's top (coplanar) do not count, only those
    that sink into it or run through its raised seams and flanges."""
    from .check import _world_points
    fl = deck.coll.objects.get('deck floor')
    pts, faces = _world_points(fl)
    tree = BVHTree.FromPolygons(pts, faces)
    bad, tested = [], 0
    for o in deck.coll.objects:
        if o.type != 'MESH' or not o.name.startswith(('column', 'pedal', 'panel frame', 'pedestal')):
            continue
        tested += 1
        p, f = _world_points(o)
        p = [Vector((v.x, v.y, v.z + 0.0005)) for v in p]
        if tree.overlap(BVHTree.FromPolygons(p, f)):
            bad.append(o.name)
    print(f'floor clearance: {", ".join(sorted(bad)) if bad else "ok"} ({tested} objects tested)')
    if bad:
        raise RuntimeError(f'the floor is cut by: {", ".join(sorted(bad))}')
    return []


def build(deck):
    extra_materials()
    floor(deck)
    for side, params in zip(('left', 'right'), SEAT):
        s, half, at, sag, rail_z = seat(deck, side, params)
        lap_belt(deck, side, params, half, at, sag, rail_z)
    fuel_valve(deck)
    light_switches(deck)
    pen(deck)
    floor_clearance(deck)
