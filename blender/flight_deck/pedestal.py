"""The control pedestal on the centreline between the seats: throttles, switch box, mixture lever,
their placards, and the brake lever (#30).

From the photograph of NC8407 and the 1929 Ford book of instruction, top to bottom:

- A grey quadrant under the panel's foot, with a CLOSED/OPEN placard on its aft face. Three levers
  rise from slots in its top, each ending in a black ball, fanned a little apart.
- Below it, the black oval switch box, tilted to face the pilot: three toggle switches for the left,
  centre and right engines' ignition, with their placard along its lower edge.
- Below that, on the pedestal's sloping aft face, the red mixture lever in its slotted gate, with
  its RICH and LEAN placard.
- At the bottom, a narrow box runs to the floor, with the brake lever rising in front of it from a
  T-shaped gate. The book has the lever pulled straight back for both brakes, or back and to one
  side for one brake, so the gate is a T.

The body is grey sheet metal (deck.mats['grey_paint']), narrower than the switch box. The
control columns' cross tube (controls.py) passes through it, at CROSS_Y and PIVOT_Z, through a slot
cut across the body with clearance all round (SLOT): the body is made in pieces around the slot, so
nothing touches the tube.

Objects: 'pedestal' (body, quadrant, base flange), 'throttles', 'switch box', 'mixture', 'brake lever',
and the placards 'throttles placard', 'switch box placard' and 'mixture placard', whose images
(renders/faces/<id>.png, with <id>-paint.png and <id>-age.png masks if there are any) are mapped
upright at their true aspect; a placard with no image is a plain plate.
"""

import math
import os

import bmesh
import bpy
from mathutils import Vector

from aircraft import Nodes, bevelled, mesh_object

from .controls import COLUMN_FOOT, CROSS_R, PIVOT_Z, Mesh
from .layout import FLOOR_Z, PEDESTAL

CROSS_Y = COLUMN_FOOT[1]
CLEAR = 0.014  # between the cross tube and the edge of the slot it passes through
SLOT = (CROSS_Y - CROSS_R - CLEAR, CROSS_Y + CROSS_R + CLEAR, PIVOT_Z - CROSS_R - CLEAR, PIVOT_Z + CROSS_R + CLEAR)

BODY_HALF = 0.05  # the body below the switch box is about 0.10 m across
QUADRANT_HALF = 0.075
SCREW = 0.0055  # a screw head's diameter

# The body's side profile, (y, z): the aft face is vertical from the floor, then slopes up and
# forward to the quadrant, where it slopes again.
Y_AFT = PEDESTAL[1]
Y_FRONT = PEDESTAL[0] - 0.005
SLOPE_FOOT = (Y_AFT, 1.70)
SLOPE_HEAD = (Y_AFT + 0.10, 1.98)
Q_FOOT = (Y_AFT + 0.10, 1.96)
Q_SHOULDER = (Y_AFT + 0.18, PEDESTAL[3] - 0.02)  # the quadrant's top starts here, 2 cm under the panel's foot
Q_TOP = PEDESTAL[3] - 0.02


def _frame(a, b):
    """The unit direction along a to b in (y, z), as a vector, and the normal facing aft and up."""
    d = (Vector((0, b[0] - a[0], b[1] - a[1]))).normalized()
    return d, Vector((0, -d.z, d.y))


def _clip(poly, keep):
    """Sutherland-Hodgman: the polygon's part where keep(p) >= 0, keep being linear in p."""
    out = []
    for i, p in enumerate(poly):
        q = poly[i - 1]
        kp, kq = keep(p), keep(q)
        if (kp >= 0) != (kq >= 0):
            t = kq / (kq - kp)
            out.append((q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t))
        if kp >= 0:
            out.append(p)
    return out


def slab(m, outline, origin, u, v, n, t0, t1, mat):
    """A prism: outline (u, v) points in the plane through origin spanned by u and v, from t0 to t1
    along n."""
    bm = m.bm
    o = Vector(origin)
    lo = [bm.verts.new(o + u * a + v * b + n * t0) for a, b in outline]
    hi = [bm.verts.new(o + u * a + v * b + n * t1) for a, b in outline]
    bm.faces.new(lo[::-1]).material_index = mat
    bm.faces.new(hi).material_index = mat
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = mat


def side_slab(m, profile, half, mat):
    """A body piece: a (y, z) profile extruded across x from -half to half."""
    if len(profile) >= 3:
        slab(m, profile, (0, 0, 0), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)), -half, half, mat)


def stadium(w, h, n=16):
    """A rounded-end oval: w across, h high, its ends half circles."""
    r = h / 2
    c = w / 2 - r
    pts = []
    for i in range(n + 1):  # right end, bottom to top
        a = -math.pi / 2 + math.pi * i / n
        pts.append((c + r * math.cos(a), r * math.sin(a)))
    for i in range(n + 1):  # left end, top to bottom
        a = math.pi / 2 + math.pi * i / n
        pts.append((-c + r * math.cos(a), r * math.sin(a)))
    return pts


def ball(m, centre, r, mat):
    m.revolve([(r * math.sin(a), -r * math.cos(a)) for a in [math.pi * i / 12 for i in range(13)]],
              centre, (0, 0, 1), mat, segments=24)


def screw(deck, p, facing):
    deck.fast.rivet(p, facing, SCREW)


def screws_on(deck, centre, u, v, n, half_u, half_v):
    """Screws at the four corners of a plate."""
    for a in (-1, 1):
        for b in (-1, 1):
            screw(deck, Vector(centre) + u * a * half_u + v * b * half_v, n)


def object_of(m, name, deck, mats, smooth=True):
    o = m.finish(name, deck.coll, mats, deck.parent)
    if smooth:
        o.data.shade_smooth()
    return deck.add(o)


# ---------------------------------------------------------------- placards

def _image(path):
    return bpy.data.images.load(path, check_existing=True) if os.path.exists(path) else None


def placard_material(deck, pid):
    """The placard's material from renders/faces/<pid>.png, its alpha as the plate's edge, with the
    <pid>-paint and <pid>-age masks, if they exist, moving the print's gloss and its wear. None,
    and one line printed, if there is no image."""
    img = _image(os.path.join(deck.faces, f'{pid}.png'))
    if img is None:
        print(f'pedestal: no placard image for {pid}; using a plain plate')
        return None, None
    m = bpy.data.materials.new(f'placard {pid}')
    m.use_nodes = True
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    tex = n.new('ShaderNodeTexImage', image=img, interpolation='Cubic', extension='CLIP')
    colour = tex.outputs['Color']
    rough = 0.5
    age = _image(os.path.join(deck.faces, f'{pid}-age.png'))
    paint = _image(os.path.join(deck.faces, f'{pid}-paint.png'))
    uv = n.new('ShaderNodeUVMap').outputs[0]
    nt.links.new(uv, tex.inputs['Vector'])
    if age:
        a = n.new('ShaderNodeTexImage', image=age, interpolation='Linear', extension='CLIP')
        a.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(uv, a.inputs['Vector'])
        colour = n.mix(colour, (0.05, 0.05, 0.05), n.math('MULTIPLY', _red(n, a), 0.25))
        rough = n.math('ADD', 0.5, n.math('MULTIPLY', _red(n, a), 0.2))
    if paint:
        p = n.new('ShaderNodeTexImage', image=paint, interpolation='Linear', extension='CLIP')
        p.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(uv, p.inputs['Vector'])
        rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', _red(n, p), 0.18))
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Alpha'], tex.outputs['Alpha'])
    return m, img


def _red(n, tex):
    return n.new('ShaderNodeSeparateColor', ((0, tex.outputs['Color']),)).outputs[0]


def placard(deck, pid, name, w, h, centre, u, v, n):
    """A flat plate w by h on a surface, its normal n, u reading left to right and v up, a hair
    above the surface at centre. The image's aspect is kept: if it isn't w:h, the plate is the
    largest of the image's aspect that fits in w by h."""
    mat, img = placard_material(deck, pid)
    if img is not None:
        ar = img.size[0] / img.size[1]
        if abs(ar - w / h) > 0.05 * w / h:
            if ar > w / h:
                h = w / ar
            else:
                w = h * ar
    elif mat is None:
        mat = deck.mats['grey_paint']
    bm = bmesh.new()
    c = Vector(centre)
    verts = [bm.verts.new(c + u * sx * w / 2 + v * sy * h / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(verts)
    uvl = bm.loops.layers.uv.new('UVMap')
    for loop, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uvl].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = mesh_object(name, me, deck.coll, mat, deck.parent)
    if (u.cross(v)).dot(n) < 0:
        o.data.flip_normals()
    return deck.add(o)


# ---------------------------------------------------------------- the parts

def body(deck):
    """The grey body: the narrow box from the floor to the quadrant, in pieces around the cross
    tube's slot, the quadrant and the base flange."""
    m = Mesh()
    top = (Y_FRONT, 2.00)
    profile = [(Y_AFT, FLOOR_Z), (Y_FRONT, FLOOR_Z), top, SLOPE_HEAD, SLOPE_FOOT, (Y_AFT, SLOPE_FOOT[1])]
    y0, y1, z0, z1 = SLOT
    below = _clip(profile, lambda p: z0 - p[1])
    above = _clip(profile, lambda p: p[1] - z1)
    band = _clip(_clip(profile, lambda p: p[1] - z0), lambda p: z1 - p[1])
    aft = _clip(band, lambda p: y0 - p[0])
    fore = _clip(band, lambda p: p[0] - y1)
    for piece in (below, above, aft, fore):
        side_slab(m, piece, BODY_HALF, 0)
    # the quadrant: a box, its aft face sloping up to a flat top
    q = [Q_FOOT, (Y_FRONT, Q_FOOT[1]), (Y_FRONT, Q_TOP), Q_SHOULDER]
    side_slab(m, q, QUADRANT_HALF, 0)
    # the base flange on the floor
    side_slab(m, [(Y_AFT, FLOOR_Z), (Y_FRONT, FLOOR_Z), (Y_FRONT, FLOOR_Z + 0.005), (Y_AFT, FLOOR_Z + 0.005)],
              0.09, 0)
    o = object_of(m, 'pedestal', deck, [deck.mats['grey_paint']], smooth=False)
    bevelled(o, 0.01)
    for sx in (-1, 1):
        for y in (Y_AFT + 0.02, Y_FRONT - 0.02):
            screw(deck, (sx * 0.07, y, FLOOR_Z + 0.005), (0, 0, 1))
    # screws along the quadrant's aft face and its sides
    d, nrm = _frame(Q_FOOT, Q_SHOULDER)
    for sx in (-1, 1):
        for s in (0.25, 0.75):
            p = Vector((sx * (QUADRANT_HALF - 0.012), *Q_FOOT)) + d * (0.136 * s)
            screw(deck, p, nrm)
    return o


def throttles(deck):
    """Three levers with black balls, rising from slots in the quadrant's top, fanned a little."""
    m = Mesh()
    mats = [deck.mats['steel'], deck.mats['black_paint'], deck.mats['grey_paint']]
    y = Q_SHOULDER[0] + 0.07
    z = Q_TOP
    # Short levers, so the balls stand at the panel's foot, as in the photograph.
    for x, lean, length in ((-0.04, -0.20, 0.075), (0.0, 0.0, 0.090), (0.04, 0.20, 0.075)):
        base = Vector((x, y, z))
        d = Vector((lean, -0.14, 1.0)).normalized()
        tip = base + d * length
        slot_y = (y - 0.045, y + 0.045)
        # the slot: a dark strip in the top, and a boss round the lever's foot
        slab(m, [(-0.0045, slot_y[0] - y), (0.0045, slot_y[0] - y), (0.0045, slot_y[1] - y), (-0.0045, slot_y[1] - y)],
             (x, y, z), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0, 0.0006, 1)
        m.revolve([(0.011, 0.0), (0.011, 0.006), (0.006, 0.010)], base, (0, 0, 1), 0, segments=20)
        m.tube(base - d * 0.004, tip, 0.0035, 0, segments=16)
        ball(m, tip + d * 0.016, 0.02, 1)
    # black slot strips lie on the top, so they are a separate material slot
    m.bm.faces.ensure_lookup_table()
    o = object_of(m, 'throttles', deck, [deck.mats['steel'], deck.mats['black_paint']])
    return o


def throttle_placard(deck):
    d, nrm = _frame(Q_FOOT, Q_SHOULDER)
    mid = (Vector((0, *Q_FOOT)) + Vector((0, *Q_SHOULDER))) / 2
    placard(deck, 'throttles', 'throttles placard', 0.06, 0.03, mid + nrm * 0.0008, Vector((1, 0, 0)), d, nrm)
    # the screws of its plate
    screws_on(deck, mid + nrm * 0.0008, Vector((1, 0, 0)), d, nrm, 0.036, 0.020)


# The switch box's face: tilted back to face the pilot, standing proud of the body's sloping aft
# face and overlapping the quadrant's foot, as in the photograph.
BOX_TILT = math.radians(35)
BOX_C = Vector((0.0, 2.72, 1.93))
BOX_U = Vector((1, 0, 0))
BOX_V = Vector((0, math.sin(BOX_TILT), math.cos(BOX_TILT)))
BOX_N = Vector((0, -math.cos(BOX_TILT), math.sin(BOX_TILT)))
BOX_W, BOX_H = 0.26, 0.115


def switch_box(deck):
    """The black oval box, its three toggles and the screws round its rim."""
    m = Mesh()
    slab(m, stadium(BOX_W, BOX_H), BOX_C, BOX_U, BOX_V, BOX_N, -0.05, 0.0, 0)
    slab(m, stadium(BOX_W - 0.014, BOX_H - 0.014), BOX_C, BOX_U, BOX_V, BOX_N, 0.0, 0.0025, 0)  # a raised panel
    face = BOX_C + BOX_N * 0.0025
    for x, lean in ((-0.075, -0.45), (0.0, -0.45), (0.075, 0.45)):
        base = face + BOX_U * x + BOX_V * 0.012
        m.revolve([(0.0095, 0.0), (0.0095, 0.004), (0.006, 0.007), (0.005, 0.011)], base, BOX_N, 1, segments=6)
        d = (BOX_N * 0.8 + BOX_U * lean + BOX_V * -0.5).normalized()
        tip = base + BOX_N * 0.009 + d * 0.036
        m.tube(base + BOX_N * 0.008, tip, 0.0035, 1, segments=12)
        ball(m, tip + d * 0.004, 0.0065, 1)
    o = object_of(m, 'switch box', deck, [deck.mats['black_paint'], deck.mats['steel']])
    bevelled(o, 0.01)
    for sx in (-1, 1):
        screw(deck, face + BOX_U * sx * 0.115 + BOX_V * 0.0, BOX_N)
    for x in (-0.037, 0.037):
        screw(deck, face + BOX_U * x + BOX_V * 0.045, BOX_N)
    return o


def switch_placard(deck):
    face = BOX_C + BOX_N * 0.0031
    placard(deck, 'switch_box', 'switch box placard', 0.2, 0.025, face - BOX_V * 0.036, BOX_U, BOX_V, BOX_N)


def mixture(deck):
    """The gate plate on the sloping face, its slot, and the red lever standing in it."""
    d, nrm = _frame(SLOPE_FOOT, SLOPE_HEAD)
    foot = Vector((0, *SLOPE_FOOT))
    s_c = (1.79 - SLOPE_FOOT[1]) / d.z
    centre = foot + d * s_c
    u = Vector((1, 0, 0))
    m = Mesh()
    slab(m, [(-0.04, -0.062), (0.04, -0.062), (0.04, 0.062), (-0.04, 0.062)], centre, u, d, nrm, 0.0, 0.004, 2)
    # the slot, on top of the placard
    slab(m, [(-0.004, -0.036), (0.004, -0.036), (0.004, 0.036), (-0.004, 0.036)], centre, u, d, nrm, 0.0052, 0.0058, 1)
    p = centre + nrm * 0.0058 + d * -0.004
    # the lever: a boss at the slot, a rod out and up, a red ball
    m.revolve([(0.009, 0.0), (0.009, 0.004), (0.005, 0.007)], p, nrm, 2, segments=16)
    tip = p + nrm * 0.032 + d * 0.035 + u * 0.018
    m.tube(p + nrm * 0.004, tip, 0.0035, 2, segments=12)
    ball(m, tip + (tip - p).normalized() * 0.006, 0.012, 0)
    o = object_of(m, 'mixture', deck, [deck.mats['red_paint'], deck.mats['black_paint'], deck.mats['steel']])
    screws_on(deck, centre + nrm * 0.004, u, d, nrm, 0.033, 0.055)
    placard(deck, 'mixture', 'mixture placard', 0.05, 0.1, centre + nrm * 0.0045, u, d, nrm)
    return o


def brake_lever(deck):
    """The tall brake lever: pivoted inside the body, leaving the aft face through a T gate and
    leaning aft to a rubber grip at the height of the mixture lever. The gate is a T: pulled
    straight back is both brakes, back and to one side is one."""
    m = Mesh()
    face_y = Y_AFT
    zc = 1.62
    u = Vector((1, 0, 0))
    v = Vector((0, 0, 1))
    n = Vector((0, -1, 0))
    origin = Vector((0, face_y, zc))
    plate = [(-0.04, -0.075), (0.04, -0.075), (0.04, 0.07), (-0.04, 0.07)]
    slab(m, plate, origin, u, v, n, 0.0, 0.004, 2)
    # the T: a bar across and a stem down, as dark slots
    slab(m, [(-0.03, -0.007), (0.03, -0.007), (0.03, 0.007), (-0.03, 0.007)], origin, u, v, n, 0.0042, 0.0048, 1)
    slab(m, [(-0.0045, -0.06), (0.0045, -0.06), (0.0045, 0.0), (-0.0045, 0.0)], origin, u, v, n, 0.0042, 0.0048, 1)
    pivot = Vector((0, face_y + 0.04, FLOOR_Z + 0.02))
    d = Vector((0, -0.4, 1.0)).normalized()
    top = pivot + d * (1.80 - pivot.z) / d.z
    m.tube(pivot, top, 0.0055, 2, segments=16)
    # a rubber grip on the upper part, with a button at its end
    grip0 = pivot + d * ((top - pivot).length - 0.10)
    m.tube(grip0, top, 0.011, 0, segments=20)
    m.revolve([(0.011, 0.0), (0.013, 0.004), (0.008, 0.012), (0.0, 0.014)], top, d, 0, segments=20)
    o = object_of(m, 'brake lever', deck, [deck.mats['rubber'], deck.mats['black_paint'], deck.mats['steel']])
    screws_on(deck, origin + n * 0.004, u, v, n, 0.033, 0.065)
    return o


def build(deck):
    body(deck)
    throttles(deck)
    throttle_placard(deck)
    switch_box(deck)
    switch_placard(deck)
    mixture(deck)
    brake_lever(deck)
