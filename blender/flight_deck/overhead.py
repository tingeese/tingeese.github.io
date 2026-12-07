"""Overhead: the stabilizer's handwheel, its indicator, chain and sprocket, and the compass (#30).

As in the reference photograph of NC8407 (top centre), and the 1929 Ford book of instruction:

- The stabilizer's handwheel is a red spoked wheel lying flat under the roof's centreline at the
  top of the windscreen, on a vertical shaft that turns in a bearing plate on the roof. It has a
  handle on its rim. A sprocket on the shaft, above the wheel, drives the chain, which runs aft
  along the roof's centreline, a few centimetres below it, to an idler at the wing's leading edge
  and back, and so to the tail's screw jack (not built: it is behind the cabin's roof).
- The indicator hangs from the roof just ahead of the wheel on a strap, its face turned down and
  aft to the pilots: a small dial reading NOSE DOWN to NOSE UP, from the faces script's images
  (renders/faces/stab_indicator*.png). With no image the face is left a plain dark disc.
- The compass hangs on the windscreen's centre post: a black housing with a round window on its
  aft face, a card behind the glass and a lubber line.

Everything is placed from layout.CRANK_C, CRANK_D and COMPASS_C, and the roof's height from the
fuselage's inner surface (aircraft.inset_ring), so it follows Task 11's changes to them. Until the
windscreen's frame is built, the compass hangs free.

Objects: 'stabilizer crank' (handwheel, shaft and bearing plate), 'stabilizer chain' (chain,
sprocket, idler and hangers), 'stabilizer indicator' (case, bezel, strap), with 'stabilizer
indicator face', '... needle' and '... glass'; 'compass' (housing, bezel, bracket, lubber line)
with 'compass card' and 'compass glass'. The bolts go through deck.fast.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from aircraft import BOLT, SKIN_GAP, WING_LE, Nodes, bevelled, inset_ring, material

from .controls import Mesh
from . import layout
from .layout import COMPASS_C, CRANK_C, CRANK_D, EYE_C

RED, STEEL, POLISHED, BLACK, GREY = range(5)  # slots, in the order of mats()

# The handwheel.
RIM_R = 0.0085  # the rim's tube
SPOKES = 6
HANDLE_AT = math.radians(215)  # the handle's angle round the rim, from +x, towards the aft-port
SHAFT_R = 0.0075
BEARING_PLATE = 0.07  # the plate on the roof, square

# The chain: a half-inch roller chain on a 16-tooth sprocket and idler, DROP below the roof.
PITCH = 0.0127
TEETH = 16
DROP = 0.042
IDLER_Y = WING_LE + 0.04

# The indicator, ahead of the wheel and hung from the roof by a strap.
DIAL_D = 0.06
DIAL_AHEAD = 0.115  # its centre's distance ahead of the wheel's rim

# The compass's centre is this far aft of the windscreen's centre post, which it hangs on.
POST_OFF = getattr(layout, 'COMPASS_OFF', 0.10)


def mats(deck):
    m = deck.mats
    return [m['red_paint'], m['steel'], m['polished'], m['black_paint'], m['grey_paint']]


def roof_z(y, x=0.0):
    """The height of the fuselage's inner surface at y, x metres off the centreline."""
    ring, _ = inset_ring(y, SKIN_GAP)
    zs = [a.z + (x - a.x) * (b.z - a.z) / (b.x - a.x) for a, b in zip(ring, ring[1:] + ring[:1])
          if a.x != b.x and min(a.x, b.x) <= x <= max(a.x, b.x)]
    return max(zs)


def under(y, hx, hy):
    """The lowest the roof comes over a plate hx either side of the centreline and hy either side of y."""
    return min(roof_z(y + sy * hy, hx) for sy in (-1, 0, 1))


def box(bm, centre, size, mat, yaw=0.0, tilt=None):
    """A box in bm, size (x, y, z), turned about z by yaw (or by the matrix tilt) at centre."""
    cube = bmesh.ops.create_cube(bm, size=1.0)
    verts = cube['verts']
    bmesh.ops.scale(bm, vec=size, verts=verts)
    bmesh.ops.rotate(bm, verts=verts, matrix=tilt if tilt is not None else Matrix.Rotation(yaw, 3, 'Z'))
    bmesh.ops.translate(bm, vec=centre, verts=verts)
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mat


def slab(bm, outline, z0, z1, mat):
    """A prism of an (x, y) outline between heights z0 and z1: a plate, a gear."""
    low = [bm.verts.new((x, y, z0)) for x, y in outline]
    high = [bm.verts.new((x, y, z1)) for x, y in outline]
    faces = [bm.faces.new(low[::-1]), bm.faces.new(high)]
    n = len(outline)
    faces += [bm.faces.new((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i])) for i in range(n)]
    for f in faces:
        f.material_index = STEEL


def finish(mesh, name, deck, mat_list):
    o = mesh.finish(name, deck.coll, mat_list, deck.parent)
    deck.add(o)
    return o


# --- The handwheel -----------------------------------------------------------------------------

def crank(deck):
    c = Vector(CRANK_C)
    up = Vector((0, 0, 1))
    r = CRANK_D / 2 - RIM_R
    roof = roof_z(c.y)
    m = Mesh()
    # The rim, a round tube.
    ring = [(r + RIM_R * math.cos(a), RIM_R * math.sin(a)) for a in (2 * math.pi * k / 14 for k in range(14))]
    m.revolve(ring, c, up, RED, closed=True, segments=72)
    # The hub: a boss with a flange, the spokes' roots, and a nut on top, on the shaft.
    hub = [(0.0, -0.016), (0.020, -0.016), (0.022, -0.012), (0.022, 0.004), (0.016, 0.008), (0.016, 0.018), (0.0, 0.018)]
    m.revolve(hub, c, up, RED)
    m.revolve([(0.0, 0.018), (0.013, 0.018), (0.013, 0.028), (0.0, 0.028)], c, up, STEEL, segments=6)
    # The spokes: round bars from the hub to the rim.
    for k in range(SPOKES):
        a = 2 * math.pi * k / SPOKES + math.radians(15)
        d = Vector((math.cos(a), math.sin(a), 0))
        m.tube(c + d * 0.018, c + d * (r - 0.002), 0.0055, RED, segments=12)
    # The handle: a stalk standing up from the rim, with a grip on it.
    d = Vector((math.cos(HANDLE_AT), math.sin(HANDLE_AT), 0))
    foot = c + d * r
    m.tube(foot + up * 0.004, foot + up * 0.078, 0.0045, STEEL, segments=10)
    m.revolve([(0.0, 0.0), (0.0120, 0.0), (0.0125, 0.003), (0.0125, 0.050), (0.0105, 0.056), (0.0, 0.058)],
              foot + up * 0.018, up, RED)
    m.revolve([(0.0, 0.0), (0.009, 0.0), (0.009, 0.007), (0.0, 0.007)], foot - up * 0.0, up, STEEL, segments=12)
    # The shaft, up to a bearing on the roof, and the bearing's plate.
    m.tube(c + up * 0.018, Vector((c.x, c.y, roof - 0.014)), SHAFT_R, STEEL)
    m.revolve([(0.0, 0.0), (0.021, 0.0), (0.021, 0.007), (0.013, 0.010), (0.013, 0.012), (0.0, 0.012)],
              Vector((c.x, c.y, roof - 0.014)), up, STEEL, segments=24)
    plate = Vector((c.x, c.y, under(c.y, BEARING_PLATE / 2, BEARING_PLATE / 2) - 0.003))
    box(m.bm, plate, (BEARING_PLATE, BEARING_PLATE, 0.004), STEEL)
    o = finish(m, 'stabilizer crank', deck, mats(deck))
    bevelled(o, 0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            deck.fast.bolt(plate - up * 0.002 + Vector((sx, sy, 0)) * 0.025, up, 0.006, BOLT * 0.7)
    return o


# --- The chain ---------------------------------------------------------------------------------

def gear(bm, centre, pitch_r, teeth, thickness):
    """A sprocket in bm, lying flat, centred at centre: a tooth for each roller, with its boss."""
    tip, root = pitch_r + 0.0045, pitch_r - 0.0048
    pts = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        s = 2 * math.pi / teeth
        for share, rad in ((-0.36, root), (-0.17, tip), (0.17, tip), (0.36, root)):
            ang = a + share * s
            pts.append((centre.x + rad * math.cos(ang), centre.y + rad * math.sin(ang)))
    slab(bm, pts, centre.z - thickness / 2, centre.z + thickness / 2, STEEL)
    boss = [(centre.x + 0.011 * math.cos(2 * math.pi * k / 20), centre.y + 0.011 * math.sin(2 * math.pi * k / 20))
            for k in range(20)]
    slab(bm, boss, centre.z + thickness / 2, centre.z + thickness / 2 + 0.006, STEEL)


def chain(deck):
    """The chain's loop between the sprocket on the wheel's shaft and an idler at the wing's
    leading edge, with the sprocket, the idler and the hangers that hold it to the roof."""
    s_y, i_y = CRANK_C.y, IDLER_Y
    rp = PITCH / (2 * math.sin(math.pi / TEETH))
    heights = {y: roof_z(y) - DROP for y in (i_y, s_y)}

    def z_at(y):
        t = (y - i_y) / (s_y - i_y)
        return heights[i_y] + (heights[s_y] - heights[i_y]) * t

    # The loop's path, as a polyline: out on the starboard strand, round the idler, back on port.
    sweep = 40
    # From x = -rp round the sprocket's forward side to +rp, then down the starboard strand
    # (the polyline's straight run) round the idler's aft side and back.
    path = [(rp * math.cos(a), s_y + rp * math.sin(a)) for a in (math.pi - math.pi * k / sweep for k in range(sweep + 1))]
    path += [(rp * math.cos(a), i_y + rp * math.sin(a)) for a in (0 - math.pi * k / sweep for k in range(sweep + 1))]
    path.append(path[0])
    lengths = [math.dist(p, q) for p, q in zip(path, path[1:])]
    total = sum(lengths)
    n = round(total / PITCH)
    step = total / n
    pins, k, acc = [], 0, 0.0
    for i in range(n):
        want = i * step
        while acc + lengths[k] < want - 1e-12:
            acc += lengths[k]
            k += 1
        t = (want - acc) / lengths[k]
        x = path[k][0] + (path[k + 1][0] - path[k][0]) * t
        y = path[k][1] + (path[k + 1][1] - path[k][1]) * t
        pins.append(Vector((x, y, z_at(y))))

    m = Mesh()
    roller_h, plate_t = 0.0072, 0.0012
    for i, p in enumerate(pins):
        q = pins[(i + 1) % n]
        m.tube(p - Vector((0, 0, roller_h / 2)), p + Vector((0, 0, roller_h / 2)), 0.0037, STEEL, segments=8)
        mid = (p + q) / 2
        d = q - p
        yaw = math.atan2(d.y, d.x)
        for side in (-1, 1):
            box(m.bm, mid + Vector((0, 0, side * (roller_h / 2 + plate_t / 2))),
                (d.length + 0.0072, 0.0062, plate_t), STEEL, yaw=yaw)
        # The pins' heads, riveted over the plates.
        for side in (-1, 1):
            m.tube(p + Vector((0, 0, side * (roller_h / 2 + plate_t))), p + Vector((0, 0, side * (roller_h / 2 + plate_t + 0.0008))),
                   0.0022, STEEL, segments=6)
    for y in (s_y, i_y):
        gear(m.bm, Vector((0, y, z_at(y))), rp, TEETH, 0.007)
    # The idler's pin, up to a bracket on the roof; the sprocket's is the wheel's shaft.
    roof_i = roof_z(i_y)
    zi = z_at(i_y)
    m.tube(Vector((0, i_y, zi)), Vector((0, i_y, roof_i - 0.003)), 0.0055, STEEL, segments=10)
    box(m.bm, Vector((0, i_y, under(i_y, 0.025, 0.025) - 0.003)), (0.05, 0.05, 0.004), STEEL)
    for sx in (-1, 1):
        for sy in (-1, 1):
            deck.fast.bolt(Vector((sx * 0.018, i_y + sy * 0.018, roof_i - 0.005)), (0, 0, 1), 0.006, BOLT * 0.6)
    # Hangers, clips under the roof straddling both strands, every 0.15 m or so.
    for y in [s_y - 0.16 * (j + 1) for j in range(int((s_y - i_y - 0.1) / 0.16))]:
        roof, zc = roof_z(y), z_at(y)
        box(m.bm, Vector((0, y, under(y, rp + 0.016, 0.011) - 0.003)), (2 * (rp + 0.016), 0.022, 0.004), STEEL)
        for sx in (-1, 1):
            box(m.bm, Vector((sx * (rp + 0.011), y, (roof + zc) / 2 - 0.004)), (0.003, 0.012, roof - zc - 0.004), STEEL)
            box(m.bm, Vector((sx * (rp + 0.0035), y, zc - 0.0066)), (0.016, 0.012, 0.003), STEEL)
            deck.fast.bolt(Vector((sx * (rp + 0.011), y, roof - 0.005)), (0, 0, 1), 0.006, BOLT * 0.6)
    o = finish(m, 'stabilizer chain', deck, mats(deck))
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
    """The stabilizer indicator, hung from the roof ahead of the wheel and turned to the pilots."""
    at = Vector((0, CRANK_C.y + CRANK_D / 2 + DIAL_AHEAD, 0))
    roof = roof_z(at.y)
    at.z = roof - 0.02 - DIAL_D / 2 - 0.004
    normal = (EYE_C - at).normalized()
    R = DIAL_D / 2
    axis = Vector((0, 0, 1))
    # The case and its bezel, in the local frame: black paint and polished metal.
    m = Mesh()
    m.revolve([(0.0, -0.026), (R + 0.002, -0.026), (R + 0.004, -0.022), (R + 0.004, -0.004), (R + 0.0015, -0.001),
               (R - 0.001, -0.003), (0.0, -0.003)], Vector(), axis, BLACK, segments=64)
    m.revolve([(R - 0.002, 0.0), (R + 0.0045, 0.0), (R + 0.0045, 0.006), (R + 0.001, 0.0075), (R - 0.001, 0.0065)],
              Vector(), axis, POLISHED, closed=True, segments=64)
    o = place(finish(m, 'stabilizer indicator', deck, mats(deck)), at, normal)
    # The strap from the case's back up to a plate on the roof, in the airframe's frame.
    top = Vector((0, at.y, under(at.y, 0.02, 0.02) - 0.003))
    back = at - normal * 0.024
    d = (top - back).normalized()
    tilt = Matrix((Vector((1, 0, 0)), d.cross(Vector((1, 0, 0))), d)).transposed()
    s = Mesh()
    box(s.bm, back.lerp(top, 0.5), (0.016, 0.003, (top - back).length), STEEL, tilt=tilt)
    box(s.bm, top, (0.04, 0.04, 0.004), STEEL)
    bevelled(finish(s, 'stabilizer indicator strap', deck, mats(deck)), 0.003)
    for sx in (-1, 1):
        deck.fast.bolt(Vector((sx * 0.014, top.y, roof - 0.005)), (0, 0, 1), 0.006, BOLT * 0.6)
    # The face, the needle and the glass.
    folder = os.environ.get('PANEL_FACES') or deck.faces
    stem = 'stab_indicator'
    face = face_material('stabilizer indicator face', folder, stem)
    if face is None:
        print(f"overhead: no face image in {folder}: the indicator's face left plain")
        face = deck.mats['black_paint']
    place(finish(disc_mesh(R - 0.001, -0.002), 'stabilizer indicator face', deck, [face]), at, normal)
    # The needle: its image is a tall strip cut round the needle, pivoting at a pixel of its own,
    # at a scale of pixelsPerDial pixels to the dial's diameter (faces.json); it rests at its angle,
    # clockwise from twelve o'clock.
    needle = face_material('stabilizer indicator needle', folder, stem, needle=True)
    if needle is not None:
        try:
            with open(os.path.join(folder, 'faces.json')) as fh:
                info = json.load(fh)['instruments'][stem]['needles'][0]
            w, h, (px, py), per, angle = info['width'], info['height'], info['pivot'], info['pixelsPerDial'], info['angle']
        except (OSError, KeyError, ValueError):
            w, h, (px, py), per, angle = 148, 1033, (73.7, 868.4), 2048, 0.0
        k = DIAL_D / per
        nd = Mesh()
        uv = nd.bm.loops.layers.uv.new('UVMap')
        corners = [(0, 0), (w, 0), (w, h), (0, h)]  # image pixels from the strip's top left, y down
        vs = [nd.bm.verts.new(((cx - px) * k, (py - cy) * k, 0.0)) for cx, cy in corners]
        face = nd.bm.faces.new(vs[::-1])
        for loop, (cx, cy) in zip(face.loops, corners[::-1]):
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
    crank(deck)
    chain(deck)
    indicator(deck)
    compass(deck)
