"""Overhead and on the bulkhead: the hatch's pull ring and its cable, the stabilizer's crank and
indicator, and the compass (#30).

As in the reference photograph of NC8407 (top centre), and the 1929 Ford book of instruction:

- The pull ring is a red T-handle: a ring lying nearly flat with a short bar across it, hung on a
  short bracket from the roof's centre spine (layout.SPINE), where the photograph's falls from
  camera C. Its release cable runs aft under the spine, through a small guide, to the hatch's latch
  (layout.HATCH_LATCH), where it ends at a small latch fitting. Pulled aft, it pops the hatch.
- The stabilizer's crank is on the forward face of the bulkhead behind the seats, over the doorway
  (layout.BULKHEAD_Y, aircraft.DOORWAY), facing the pilots, who reach it over their shoulders: a
  red crank arm with a turning grip, on a shaft in a bearing on a plate on the bulkhead. The shaft
  runs aft through the bulkhead to a bevel box on its aft face, whose cross shaft carries the
  chain's sprocket; the chain runs up and aft from it into a fairlead in the cabin's roof, and so
  to the tail's screw jack (not built: it is above the cabin's roof).
- The indicator is directly above the crank, on a bracket on the bulkhead, its face turned forward
  and a little down to the pilots: a small dial reading NOSE DOWN to NOSE UP, from the faces
  script's images (renders/faces/stab_indicator*.png). With no image the face is left a plain
  dark disc.
- The compass hangs on the windscreen's centre post: a black housing with a round window on its
  aft face, a card behind the glass and a lubber line.

Everything is placed from the layout's constants and the fuselage's inner surface
(aircraft.inset_ring), so it follows changes to them.

Objects: 'pull ring' (ring, bar, hub and bracket), 'pull ring cable' (cable, guide and latch
fitting); 'stabilizer crank' (crank, grip, shaft, bearing, plate, bevel box and sprocket),
'stabilizer chain', 'stabilizer indicator' (case, bezel) with 'stabilizer indicator bracket',
'... face', '... needle' and '... glass'; 'compass' (housing, bezel, bracket, lubber line) with
'compass card' and 'compass glass'. The bolts go through deck.fast.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from aircraft import BOLT, DOORWAY, LIGHT_FRAME, SKIN_GAP, SKIN_THICK, Nodes, bevelled, inset_ring, material

from .controls import Mesh
from .layout import BULKHEAD_Y, COMPASS_C, COMPASS_OFF, HATCH_LATCH, SPINE

RED, STEEL, POLISHED, BLACK, GREY = range(5)  # slots, in the order of mats()

# The pull ring: where it hangs along the spine, which puts it where the photograph's falls from
# camera C (about halfway from the header to the arch: a ring of its size any further forward
# would have to hang above the roof to fall there), and how far below the spine's underside its
# middle hangs, on its bracket. The ring is RING_W across and RING_D fore and aft, of RING_R tube.
RING_Y = 2.78
RING_DROP = 0.05
RING_W, RING_D, RING_R = 0.15, 0.052, 0.0055
CABLE_R = 0.0017

# The bulkhead behind the seats: its sheet's forward and aft faces.
BULKHEAD_FWD = BULKHEAD_Y + LIGHT_FRAME[0] / 2 + SKIN_THICK + 0.001
BULKHEAD_AFT = BULKHEAD_Y + LIGHT_FRAME[0] / 2 - SKIN_THICK - 0.001

# The stabilizer's crank: its shaft's axis, on the bulkhead's forward face over the doorway's top,
# the crank arm turning CRANK_OUT ahead of the face. The arm is CRANK_ARM long to the grip's axis,
# and stands at CRANK_AT (from +x, seen from the seats); its whole sweep clears the doorway.
CRANK_OUT = 0.062
CRANK_ARM = 0.080
CRANK_AT = math.radians(235)
CRANK_C = Vector((0.0, BULKHEAD_FWD + CRANK_OUT, DOORWAY[1] + CRANK_ARM + 0.032))

# The indicator, directly above the crank, its face tipped TIP down from upright, towards the seats.
DIAL_D = 0.05
DIAL_ABOVE = 0.125  # its centre above the crank's axis
TIP = math.radians(14)

# The chain: a half-inch roller chain on a 12-tooth sprocket, rising aft at CHAIN_RISE from the
# horizontal, from the sprocket on the bevel box's cross shaft to the roof.
PITCH = 0.0127
TEETH = 12
CHAIN_RISE = math.radians(52)
SPROCKET_X = 0.052  # the sprocket's plane, to starboard of the crank's axis

# The compass's centre is this far aft of the windscreen's centre post, which it hangs on.
POST_OFF = COMPASS_OFF


def mats(deck):
    m = deck.mats
    return [m['red_paint'], m['steel'], m['polished'], m['black_paint'], m['grey_paint']]


def inner_roof_z(x, y):
    """The height of the fuselage's inner surface over (x, y), anywhere along it (the cabin's roof
    included), its arguments in aircraft.roof_z's order; aircraft.roof_z is the flight deck's roof
    skin only."""
    ring, _ = inset_ring(y, SKIN_GAP)
    zs = [a.z + (x - a.x) * (b.z - a.z) / (b.x - a.x) for a, b in zip(ring, ring[1:] + ring[:1])
          if a.x != b.x and min(a.x, b.x) <= x <= max(a.x, b.x)]
    return max(zs)


def spine_z(y):
    """The spine's underside on the centreline at y, between its ends (layout.SPINE)."""
    a, b, _ = SPINE
    return a.z + (b.z - a.z) * (y - a.y) / (b.y - a.y)


def box(bm, centre, size, mat, yaw=0.0, tilt=None):
    """A box in bm, size (x, y, z), turned about z by yaw (or by the matrix tilt) at centre."""
    cube = bmesh.ops.create_cube(bm, size=1.0)
    verts = cube['verts']
    bmesh.ops.scale(bm, vec=size, verts=verts)
    bmesh.ops.rotate(bm, verts=verts, matrix=tilt if tilt is not None else Matrix.Rotation(yaw, 3, 'Z'))
    bmesh.ops.translate(bm, vec=centre, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat


def finish(mesh, name, deck, mat_list):
    o = mesh.finish(name, deck.coll, mat_list, deck.parent)
    deck.add(o)
    return o


def sweep(m, pts, r, mat, segments=10):
    """A round wire along the polyline pts, its rings carried along by the smallest turn, capped."""
    bm = m.bm
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tang = [((pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])).normalized() for i in range(n)]
    up = tang[0].orthogonal().normalized()
    rings = []
    for i in range(n):
        if i:
            up = tang[i - 1].rotation_difference(tang[i]) @ up
            up = (up - tang[i] * up.dot(tang[i])).normalized()
        side = tang[i].cross(up)
        rings.append([bm.verts.new(pts[i] + (up * math.cos(2 * math.pi * k / segments)
                                             + side * math.sin(2 * math.pi * k / segments)) * r)
                      for k in range(segments)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            f = bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
            f.material_index, f.smooth = mat, True
    for ring, rev in ((rings[0], True), (rings[-1], False)):
        bm.faces.new(ring[::-1] if rev else ring).material_index = mat


def bezier(a, c, b, n=8):
    """A quadratic curve from a to b about c, as n + 1 points."""
    return [(1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for t in (k / n for k in range(n + 1))]


# --- The pull ring -----------------------------------------------------------------------------

def pull_ring(deck):
    """The red T-handle ring on its bracket under the spine, and its cable aft to the latch."""
    top = spine_z(RING_Y)
    c = Vector((0.0, RING_Y, top - RING_DROP))
    up = Vector((0, 0, 1))
    hang = Matrix.Rotation(math.radians(-8), 3, 'X')  # pulled a little aft at its forward edge
    m = Mesh()
    # The ring: an oval loop of tube, its long axis across.
    n = 64
    loop = [c + hang @ Vector((RING_W / 2 * math.cos(2 * math.pi * k / n), RING_D / 2 * math.sin(2 * math.pi * k / n), 0))
            for k in range(n)]
    sweep(m, loop + loop[:1], RING_R, RED, segments=12)
    # The bar across it, fore and aft through the hub, and the hub: a red block on the bar.
    m.tube(c + hang @ Vector((0, -RING_D / 2, 0)), c + hang @ Vector((0, RING_D / 2, 0)), 0.0045, RED, segments=12)
    box(m.bm, c + up * 0.006, (0.026, 0.020, 0.020), RED, tilt=hang)
    # The bracket: a strap up from the hub to two lugs on a plate bolted to the spine, and the pin.
    lug_z = top - 0.012
    m.tube(c + up * 0.014, Vector((0, RING_Y, lug_z - 0.004)), 0.004, STEEL, segments=10)
    m.revolve([(0.0, -0.007), (0.0065, -0.007), (0.0065, 0.007), (0.0, 0.007)], Vector((0, RING_Y, lug_z - 0.004)),
              (1, 0, 0), STEEL, segments=14)  # the eye, round the pin
    for sx in (-1, 1):
        box(m.bm, Vector((sx * 0.010, RING_Y, lug_z + 0.002)), (0.003, 0.018, 0.020), STEEL)
    m.tube(Vector((-0.014, RING_Y, lug_z - 0.004)), Vector((0.014, RING_Y, lug_z - 0.004)), 0.0022, STEEL, segments=8)
    box(m.bm, Vector((0, RING_Y, top - 0.0035)), (0.036, 0.040, 0.004), STEEL)
    o = finish(m, 'pull ring', deck, mats(deck))
    bevelled(o, 0.002)
    for sy in (-1, 1):
        deck.fast.bolt(Vector((0, RING_Y + sy * 0.014, top - 0.004)), (0, 0, 1), 0.008, BOLT * 0.6)

    # The cable: from the hub's aft face up under the spine, through a guide, aft to the latch.
    latch = Vector(HATCH_LATCH)
    run_z = lambda y: spine_z(y) - 0.008  # noqa: E731  its run, just under the spine
    start = c + hang @ Vector((0, -0.010, 0.010))
    turn = Vector((0, RING_Y - 0.030, run_z(RING_Y - 0.030)))
    end = Vector((0, latch.y + 0.016, run_z(latch.y + 0.016)))
    path = bezier(start, Vector((0, start.y - 0.004, turn.z)), turn, 10) + [end]
    k = Mesh()
    sweep(k, path, CABLE_R, STEEL)
    guide_y = (turn.y + end.y) / 2
    gz = run_z(guide_y)
    k.revolve([(CABLE_R + 0.0006, -0.004), (0.0048, -0.004), (0.0048, 0.004), (CABLE_R + 0.0006, 0.004)],
              Vector((0, guide_y, gz)), (0, 1, 0), STEEL, closed=True, segments=16)  # the guide's eye
    box(k.bm, Vector((0, guide_y, (gz + spine_z(guide_y)) / 2 + 0.002)), (0.004, 0.008, spine_z(guide_y) - gz), STEEL)
    # the latch fitting: a block under the spine with the bolt the cable draws, and its spring
    box(k.bm, Vector((0, latch.y, latch.z - 0.009)), (0.030, 0.034, 0.016), GREY)
    k.tube(Vector((0, latch.y + 0.017, run_z(latch.y + 0.017))), Vector((0, latch.y + 0.024, run_z(latch.y + 0.024))),
           0.0032, STEEL, segments=10)  # the cable's swaged end
    k.tube(Vector((0, latch.y - 0.017, latch.z - 0.009)), Vector((0, latch.y - 0.030, latch.z - 0.009)), 0.004, STEEL, segments=10)
    cable = finish(k, 'pull ring cable', deck, mats(deck))
    for sx in (-1, 1):
        deck.fast.bolt(Vector((sx * 0.010, latch.y, latch.z - 0.017)), (0, 0, 1), 0.017, BOLT * 0.55)
    return o, cable


# --- The stabilizer's crank, on the bulkhead -----------------------------------------------------

def gear(bm, centre, axis, pitch_r, teeth, thickness, mat):
    """A sprocket in bm about the axis through centre: a tooth for each roller, and its boss."""
    a = Vector(axis).normalized()
    e1 = a.orthogonal().normalized()
    e2 = a.cross(e1)
    tip, root = pitch_r + 0.0045, pitch_r - 0.0048
    pts = []
    for k in range(teeth):
        ang0 = 2 * math.pi * k / teeth
        s = 2 * math.pi / teeth
        for share, rad in ((-0.36, root), (-0.17, tip), (0.17, tip), (0.36, root)):
            ang = ang0 + share * s
            pts.append(e1 * rad * math.cos(ang) + e2 * rad * math.sin(ang))
    lo = [bm.verts.new(centre + p - a * thickness / 2) for p in pts]
    hi = [bm.verts.new(centre + p + a * thickness / 2) for p in pts]
    faces = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
    n = len(pts)
    faces += [bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i])) for i in range(n)]
    for f in faces:
        f.material_index = mat


def crank(deck):
    """The crank on the bulkhead's forward face: its plate, bearing, shaft, red arm and grip; and,
    on the aft face, the bevel box the shaft drives and the sprocket on its cross shaft."""
    c = Vector(CRANK_C)
    fwd = Vector((0, 1, 0))
    face = Vector((0, BULKHEAD_FWD, c.z))
    m = Mesh()
    # The plate on the bulkhead, and the bearing standing out from it.
    box(m.bm, face + Vector((0, 0.0025, 0)), (0.120, 0.005, 0.090), GREY)
    m.revolve([(0.0, 0.005), (0.040, 0.005), (0.040, 0.010), (0.028, 0.014), (0.026, 0.038), (0.020, 0.044),
               (0.0, 0.044)], face, fwd, GREY, segments=40)
    # The shaft, and the crank's hub on it, held by a nut.
    m.tube(face + fwd * 0.040, c + fwd * 0.012, 0.009, STEEL, segments=16)
    m.revolve([(0.0, -0.008), (0.019, -0.008), (0.021, -0.005), (0.021, 0.005), (0.019, 0.008), (0.0, 0.008)],
              c, fwd, RED, segments=32)
    m.revolve([(0.0, 0.008), (0.010, 0.008), (0.010, 0.015), (0.0, 0.015)], c, fwd, STEEL, segments=6)
    # The arm: a flat bar, tapering, from the hub to the grip's boss.
    d = Vector((math.cos(CRANK_AT), 0, math.sin(CRANK_AT)))
    side = fwd.cross(d)
    end = c + d * CRANK_ARM
    outline = []
    for t, w in ((0.0, 0.013), (CRANK_ARM, 0.009)):
        outline.append((t, w))
    bm = m.bm
    quad = [c + d * t + side * s * w for (t, w), s in ((outline[0], -1), (outline[1], -1), (outline[1], 1), (outline[0], 1))]
    lo = [bm.verts.new(p - fwd * 0.005) for p in quad]
    hi = [bm.verts.new(p + fwd * 0.005) for p in quad]
    for f in [bm.faces.new(lo[::-1]), bm.faces.new(hi)] + [bm.faces.new((lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]))
                                                           for i in range(4)]:
        f.material_index = RED
    m.revolve([(0.0, -0.006), (0.013, -0.006), (0.013, 0.006), (0.0, 0.006)], end, fwd, RED, segments=24)
    # The grip, turning on its pin, standing out towards the pilots.
    m.tube(end, end + fwd * 0.016, 0.0045, STEEL, segments=10)
    m.revolve([(0.0, 0.0), (0.0105, 0.0), (0.0125, 0.010), (0.0130, 0.040), (0.0115, 0.060), (0.0080, 0.066),
               (0.0, 0.068)], end + fwd * 0.008, fwd, RED, segments=24)

    # Aft of the bulkhead: a plate, the bevel box on the shaft, the cross shaft and the sprocket.
    back = Vector((0, BULKHEAD_AFT, c.z))
    aft = -fwd
    box(m.bm, back + aft * 0.0025, (0.120, 0.005, 0.090), GREY)
    m.revolve([(0.0, 0.005), (0.034, 0.005), (0.034, 0.010), (0.030, 0.012), (0.030, 0.050), (0.026, 0.054),
               (0.0, 0.054)], back, aft, GREY, segments=40)
    gear_c = back + aft * 0.032
    m.revolve([(0.0, -0.010), (0.018, -0.010), (0.022, -0.006), (0.022, 0.034), (0.0, 0.034)], gear_c, (1, 0, 0),
              GREY, segments=32)  # the cross shaft's housing, to starboard
    sprocket = Vector((SPROCKET_X, gear_c.y, gear_c.z))
    m.tube(gear_c + Vector((0.034, 0, 0)), sprocket + Vector((0.010, 0, 0)), 0.008, STEEL, segments=14)
    rp = PITCH / (2 * math.sin(math.pi / TEETH))
    gear(m.bm, sprocket, (1, 0, 0), rp, TEETH, 0.007, STEEL)
    m.revolve([(0.0, 0.0035), (0.012, 0.0035), (0.012, 0.010), (0.0, 0.010)], sprocket, (1, 0, 0), STEEL, segments=20)
    o = finish(m, 'stabilizer crank', deck, mats(deck))
    bevelled(o, 0.002)
    for sx in (-1, 1):
        for sz in (-1, 1):
            deck.fast.bolt(face + Vector((sx * 0.046, 0.005, sz * 0.032)), aft, BULKHEAD_FWD - BULKHEAD_AFT + 0.010,
                           BOLT * 0.7)
    return o, sprocket, rp


def chain(deck, sprocket, rp):
    """The chain's two strands from the sprocket up and aft into a fairlead in the cabin's roof, a
    roller and its plates at every pitch, wrapped round the sprocket's lower side; and the
    fairlead."""
    d = Vector((0, -math.cos(CHAIN_RISE), math.sin(CHAIN_RISE)))  # up and aft
    n = Vector((0, d.z, -d.y))  # across the strands, in the chain's plane (forward and up)
    # where the strands reach the roof
    length = 0.0
    while sprocket.z + d.z * (length + 0.01) < inner_roof_z(0.0, sprocket.y + d.y * (length + 0.01)) - 0.016:
        length += 0.01
    path = [sprocket - n * rp + d * length * (1 - k / 10) for k in range(10)]  # down the aft strand
    path += [sprocket + (-n * math.cos(a) - d * math.sin(a)) * rp for a in (math.pi * k / 16 for k in range(17))]
    path += [sprocket + n * rp + d * length * k / 10 for k in range(1, 11)]  # and up the forward one
    lengths = [(q - p).length for p, q in zip(path, path[1:])]
    total = sum(lengths)
    count = int(total / PITCH)
    pins, k, acc = [], 0, 0.0
    for i in range(count + 1):
        want = i * PITCH
        while k < len(lengths) - 1 and acc + lengths[k] < want:
            acc += lengths[k]
            k += 1
        pins.append(path[k].lerp(path[k + 1], min(1.0, (want - acc) / lengths[k])))
    m = Mesh()
    x = Vector((1, 0, 0))
    roller_w, plate_t = 0.0072, 0.0012
    for p, q in zip(pins, pins[1:]):
        m.tube(p - x * roller_w / 2, p + x * roller_w / 2, 0.0037, STEEL, segments=8)
        along = (q - p).normalized()
        frame = Matrix((x, along, x.cross(along))).transposed()
        for s in (-1, 1):
            box(m.bm, (p + q) / 2 + x * s * (roller_w / 2 + plate_t / 2), (plate_t, (q - p).length + 0.0072, 0.0062),
                STEEL, tilt=frame)
    # the fairlead: a block on the roof with a slot the strands run up into
    top = sprocket + d * length
    tz = inner_roof_z(0.0, top.y)
    box(m.bm, Vector((sprocket.x, top.y, tz - 0.010)), (0.030, 0.060, 0.018), GREY)
    o = finish(m, 'stabilizer chain', deck, mats(deck))
    for sy in (-1, 1):
        deck.fast.bolt(Vector((sprocket.x, top.y + sy * 0.022, tz - 0.019)), (0, 0, 1), 0.018, BOLT * 0.6)
    return o


# --- Instruments: the indicator and the compass ------------------------------------------------

def image_node(n, path, uv, colour):
    node = n.new('ShaderNodeTexImage', ((0, uv),), extension='EXTEND', interpolation='Cubic')
    node.image = bpy.data.images.load(path, check_existing=True)
    node.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return node


def face_material(name, folder, stem, needle=False):
    """A printed face from its image and its paint and age masks, mapped by the disc's own
    coordinates (x and y across it, from -R to R) so it reads upright and left to right; or, for
    the needle, only the needle's image, clear where it has none. None if the image is missing."""
    path = os.path.join(folder, f'{stem}{"-needle" if needle else ""}.png')
    if not os.path.exists(path):
        return None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    coord = n.new('ShaderNodeTexCoord').outputs['UV' if needle else 'Object']
    # (x, y) in -R..R to 0..1: the image's own v runs up.
    if needle:
        uv = coord  # the strip's own UVs
    else:
        k = 0.5 / (DIAL_D / 2)
        mapping = n.new('ShaderNodeMapping', ((1, (0.5, 0.5, 0.0)), (3, (k, k, 1.0))))
        nt.links.new(coord, mapping.inputs[0])
        uv = mapping.outputs[0]
    img = image_node(n, path, uv, True)
    if needle:
        n.put(bsdf.inputs['Base Color'], img.outputs['Color'])
        n.put(bsdf.inputs['Roughness'], 0.45)
        mix = n.new('ShaderNodeMixShader', ((0, img.outputs['Alpha']),))
        nt.links.new(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
        nt.links.new(bsdf.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
        return m
    colour = n.mix((0.02, 0.02, 0.021), img.outputs['Color'], img.outputs['Alpha'])
    rough = 0.5
    age = os.path.join(folder, f'{stem}-age.png')
    paint = os.path.join(folder, f'{stem}-paint.png')
    if os.path.exists(age):
        a = image_node(n, age, uv, False).outputs['Color']
        tint = n.new('ShaderNodeMix', ((0, 1.0), (6, colour), (7, (1.0, 0.82, 0.55, 1))),
                     data_type='RGBA', blend_type='MULTIPLY').outputs[2]
        colour = n.mix(colour, tint, n.math('MULTIPLY', a, 0.7))
        rough = n.math('ADD', rough, n.math('MULTIPLY', a, 0.2), clamp=True)
    if os.path.exists(paint):
        rough = n.math('MULTIPLY', rough, n.mix(1.0, 0.65, image_node(n, paint, uv, False).outputs['Color']))
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough)
    return m


def place(o, at, normal):
    """Puts an object built in a local frame (x right, y up, z towards the viewer) at at, its z
    along normal and its x along the airframe's. Its parent is the airframe, so this is in the
    airframe's frame; the mesh stays local, so its own coordinates still read across the part."""
    x = Vector((1, 0, 0))
    up = normal.cross(x).normalized()
    o.matrix_basis = Matrix.Translation(at) @ Matrix((x, up, normal)).transposed().to_4x4()
    return o


def dome(depth, r):
    """A shallow glass cap's profile on the axis: radius and height."""
    return [(r * math.sin(a), depth * math.cos(a)) for a in (math.pi / 2 * k / 6 for k in range(7))][::-1]


def disc_mesh(r, z, n=64):
    """A flat disc, facing +z at z, as a mesh of its own."""
    m = Mesh()
    ring = [m.bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)]
    m.bm.faces.new(ring)
    return m


def indicator(deck):
    """The stabilizer indicator, directly above the crank on a bracket on the bulkhead, turned
    forward and a little down to the pilots."""
    normal = Vector((0, math.cos(TIP), -math.sin(TIP)))
    R = DIAL_D / 2
    at = Vector((0, BULKHEAD_FWD + 0.030, CRANK_C.z + DIAL_ABOVE))
    axis = Vector((0, 0, 1))
    # The case and its bezel, in the local frame: black paint and polished metal.
    m = Mesh()
    m.revolve([(0.0, -0.026), (R + 0.002, -0.026), (R + 0.004, -0.022), (R + 0.004, -0.004), (R + 0.0015, -0.001),
               (R - 0.001, -0.003), (0.0, -0.003)], Vector(), axis, BLACK, segments=64)
    m.revolve([(R - 0.002, 0.0), (R + 0.0045, 0.0), (R + 0.0045, 0.006), (R + 0.001, 0.0075), (R - 0.001, 0.0065)],
              Vector(), axis, POLISHED, closed=True, segments=64)
    o = place(finish(m, 'stabilizer indicator', deck, mats(deck)), at, normal)
    # The bracket: a plate on the bulkhead and a strap out under the case's back.
    s = Mesh()
    plate = Vector((0, BULKHEAD_FWD + 0.002, at.z - 0.004))
    box(s.bm, plate, (0.050, 0.004, 0.050), GREY)
    back = at - normal * 0.026
    box(s.bm, Vector((0, (plate.y + back.y) / 2 + 0.001, back.z - R * 0.55)), (0.018, back.y - plate.y + 0.004, 0.003), GREY)
    # and the drive from the crank's bearing up to it: a small steel tube
    s.tube(Vector((0, BULKHEAD_FWD + 0.022, CRANK_C.z + 0.028)), Vector((0, BULKHEAD_FWD + 0.022, back.z - R * 0.55 - 0.002)),
           0.0035, STEEL, segments=10)
    bevelled(finish(s, 'stabilizer indicator bracket', deck, mats(deck)), 0.002)
    for sx in (-1, 1):
        deck.fast.bolt(plate + Vector((sx * 0.017, 0.002, 0.015)), (0, -1, 0), 0.012, BOLT * 0.55)
    # The face, the needle and the glass.
    folder = deck.faces
    stem = 'stab_indicator'
    face = face_material('stabilizer indicator face', folder, stem)
    if face is None:
        print(f"overhead: no face image in {folder}: the indicator's face left plain")
        face = deck.mats['black_paint']
    place(finish(disc_mesh(R - 0.001, -0.002), 'stabilizer indicator face', deck, [face]), at, normal)
    # The needle: its image is a tall strip cut round the needle, pivoting at a pixel of its own,
    # at a scale of pixelsPerDial pixels to the dial's diameter (faces.json); it rests at its angle,
    # clockwise from twelve o'clock.
    needle, info = face_material('stabilizer indicator needle', folder, stem, needle=True), None
    if needle is not None:
        try:
            with open(os.path.join(folder, 'faces.json')) as fh:
                info = json.load(fh)['instruments'][stem]['needles'][0]
        except (OSError, KeyError, IndexError, ValueError):
            print(f"overhead: no needle for {stem} in {folder}'s faces.json: the indicator left without one")
    if info is not None:
        w, h, (px, py), per, angle = info['width'], info['height'], info['pivot'], info['pixelsPerDial'], info['angle']
        k = DIAL_D / per
        nd = Mesh()
        uv = nd.bm.loops.layers.uv.new('UVMap')
        corners = [(0, 0), (w, 0), (w, h), (0, h)]  # image pixels from the strip's top left, y down
        vs = [nd.bm.verts.new(((cx - px) * k, (py - cy) * k, 0.0)) for cx, cy in corners]
        f = nd.bm.faces.new(vs[::-1])
        for loop, (cx, cy) in zip(f.loops, corners[::-1]):
            loop[uv].uv = (cx / w, 1 - cy / h)
        bmesh.ops.rotate(nd.bm, verts=nd.bm.verts, matrix=Matrix.Rotation(-math.radians(angle), 3, 'Z'))
        bmesh.ops.translate(nd.bm, vec=(0, 0, 0.0008), verts=nd.bm.verts)
        place(finish(nd, 'stabilizer indicator needle', deck, [needle]), at, normal)
    g = Mesh()
    g.revolve(dome(0.004, R - 0.0005) + [(0.0, 0.0)], Vector((0, 0, 0.001)), axis, 0, segments=48)
    place(finish(g, 'stabilizer indicator glass', deck, [deck.mats['glass']]), at, normal)
    return o


def compass_card():
    """The card's material: dark, with white marks every 5 degrees, longer ones every 30, bolder
    cardinal points and a bright ring at its edge, from the disc's own coordinates."""
    cm = bpy.data.materials.new('compass card')
    cm.use_nodes = True
    nt = cm.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    co = n.new('ShaderNodeSeparateXYZ', ((0, n.new('ShaderNodeTexCoord').outputs['Object']),))
    x, y = co.outputs[0], co.outputs[1]
    deg = n.math('ADD', n.math('MULTIPLY', n.math('ARCTAN2', x, y), 180 / math.pi), 180.0)
    rad = n.new('ShaderNodeVectorMath', ((0, n.xyz(x, y, 0.0)),), operation='LENGTH').outputs['Value']

    def near(step, width):
        """1 within width degrees of a multiple of step."""
        k = n.math('FRACT', n.math('ADD', n.math('DIVIDE', deg, step), 0.5))
        dist = n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', k, 0.5)), step)
        return n.math('LESS_THAN', dist, width)

    def beyond(r):
        return n.math('GREATER_THAN', rad, r)
    mark = n.math('ADD', n.math('MULTIPLY', near(5, 0.7), beyond(0.0215)),
                  n.math('ADD', n.math('MULTIPLY', near(30, 1.4), beyond(0.0175)),
                         n.math('MULTIPLY', near(90, 2.8), beyond(0.0135))))
    mark = n.math('MAXIMUM', n.math('MINIMUM', mark, 1.0), beyond(0.0285))
    n.put(bsdf.inputs['Base Color'], n.mix((0.018, 0.018, 0.02), (0.80, 0.78, 0.70), mark))
    n.put(bsdf.inputs['Roughness'], 0.55)
    return cm


def compass(deck):
    """The compass: a black housing on the windscreen's centre post, a round window on its aft
    face with a card behind the glass and a lubber line."""
    W, H, D = 0.088, 0.088, 0.066
    RECESS = 0.012  # the card's bowl: the housing's front face is this far behind the bezel's rim
    at = Vector(COMPASS_C) - Vector((0, D / 2, 0))  # COMPASS_C is the housing's centre
    reach = POST_OFF + D / 2 - 0.006  # from the face forward to the bracket's plate, just short of the post
    normal = Vector((0, -1, 0))
    R = 0.030
    axis = Vector((0, 0, 1))
    white = bpy.data.materials.get('compass lubber') or material('compass lubber', (0.85, 0.84, 0.80))
    # In the local frame, z towards the pilots: the housing runs forward from the face.
    m = Mesh()
    box(m.bm, Vector((0, 0, -(D + RECESS) / 2)), (W, H, D - RECESS), BLACK)  # its front face is RECESS behind the bezel's
    m.revolve([(R + 0.004, -RECESS), (R + 0.004, 0.005), (R + 0.0015, 0.0075), (R - 0.0005, 0.0065), (R - 0.0005, -RECESS)],
              Vector(), axis, POLISHED, closed=True, segments=64)
    box(m.bm, Vector((0, R - 0.005, 0.0012)), (0.0016, 0.010, 0.0008), 5)  # the lubber line
    # The bracket: a strap from the housing's back to a plate against the post.
    box(m.bm, Vector((0, -0.01, -(D + reach) / 2)), (0.026, 0.02, reach - D + 0.004), STEEL)
    box(m.bm, Vector((0, -0.01, -reach)), (0.04, 0.026, 0.004), STEEL)
    o = place(finish(m, 'compass', deck, [*mats(deck), white]), at, normal)
    bevelled(o, 0.003)
    for sx in (-1, 1):
        deck.fast.bolt(at + Vector((sx * 0.012, reach - 0.002, -0.01)), (0, 1, 0), 0.004, BOLT * 0.6)
    place(finish(disc_mesh(R - 0.0008, -RECESS + 0.002), 'compass card', deck, [compass_card()]), at, normal)
    g = Mesh()
    g.revolve(dome(0.006, R - 0.0005) + [(0.0, 0.0)], Vector((0, 0, 0.0005)), axis, 0, segments=48)
    place(finish(g, 'compass glass', deck, [deck.mats['glass']]), at, normal)
    return o


def build(deck):
    pull_ring(deck)
    _, sprocket, rp = crank(deck)
    chain(deck, sprocket, rp)
    indicator(deck)
    compass(deck)
