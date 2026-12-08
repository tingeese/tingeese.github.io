"""The instruments in the panel's holes: bezels, faces, needles, glass and knobs (#30).

Each instrument on the panel (instruments.json, "where": "panel") is one object, 'instrument
<id>', built about its centre on the panel's face (layout.PANEL_UV), facing aft:

- the bezel: a turned ring, black like the photograph's, whose outside diameter is the
  instrument's d. A thin flange at its foot sits on the board over the hole (panel.py makes each
  hole HOLE_GAP wider than the bezel) and reaches FLANGE_OUT beyond it, less where a neighbour is
  close. Its inner lip is at LIP of the dial's radius, just inside the screws the faces script
  prints at 0.97, so they sit under it. Four round-headed screws through its front face
  (deck.fast).
- the dial: a disc at DIAL of the bezel's radius, DIAL_T proud of the board inside the bezel's
  bore, carrying the face image (renders/faces, faces.json; the folder can be moved with
  PANEL_FACES, as for the panel's placards). Its -paint mask gives the print its own roughness, the
  -lume mask tints the luminous marks greenish cream with a touch of sheen (they do not glow: it is
  daylight), and the -age mask yellows and dulls the print. A face whose image is missing is plain
  black.
- the needles: thin planes carrying the needle images, NEEDLE_UP above the dial and each further
  one NEEDLE_STEP higher, pivoting where faces.json puts each image's pivot, at its rest angle
  (degrees clockwise from twelve o'clock seen from the front). A needle whose image is missing is
  left out.
- the glass: a disc domed GLASS_DOME towards the pilot, under the bezel's lip, in
  deck.mats['glass'].
- knobs where the real instrument has one (KNOBS): the altimeter's setting knob, the clock's
  winding knob and the attitude indicator's adjusting knob, knurled black on a steel shaft beside
  the bezel.

The attitude indicator's face is its fixed mask with the miniature aircraft, clear in its window;
behind it is the ball, a sphere carrying attitude-ball.png (equirectangular, straight ahead at
its 'front'), with its horizon level, as for the aircraft on the ground.

The needles, the dial's edge, the glass and the ball are marked for Freestyle, so the drawing
before C draws the bezels and knobs but not the needles' strips or the glass's rim.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from aircraft import Nodes, mesh_object

from .layout import PANEL_UV
from .panel import AFT, HOLE_GAP, faces_dir, panel_instruments, print_image

DIAL = 0.92  # the dial's radius, as a share of the bezel's
LIP = 0.94  # the bezel's inner lip, as a share of the dial's radius
FLANGE_T = 0.0012  # the flange's thickness, on the board
FLANGE_OUT = 0.003  # how far the flange reaches beyond the bezel, at most
NEIGHBOUR_GAP = 0.001  # the least gap left between two instruments' flanges
DIAL_T = 0.0008  # the dial's height above the board's face
NEEDLE_UP = 0.002  # the first needle's height above the dial
NEEDLE_STEP = 0.0004  # each further needle's above the one before
GLASS_DOME = 0.0015  # the glass's rise at its centre
SEGMENTS = 48  # round the bezel
DIAL_SEGMENTS = 64  # round the dial and the glass

# The knobs: the angle round the bezel, degrees clockwise from twelve o'clock seen from the front.
KNOBS = {'altimeter': 225, 'clock': 225, 'attitude': 180}

BLACK = (0.018, 0.018, 0.019)  # the dial's paint where its image is clear


# --- Geometry -------------------------------------------------------------------------------

class Frame:
    """An instrument's frame: c its centre on the board's face, x to the right and z up as seen
    from aft, t the height above the board (aft)."""

    def __init__(self, c):
        self.c = c

    def at(self, x, z, t):
        return self.c + Vector((x, 0.0, z)) + AFT * t

    def polar(self, r, a, t):
        """At radius r and angle a (radians clockwise from twelve o'clock, seen from aft)."""
        return self.at(r * math.sin(a), r * math.cos(a), t)


class Builder:
    """One instrument's mesh: faces with material indices and 'UVMap' coordinates."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.mats = []
        self.marked = []  # faces whose edges are marked for Freestyle

    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def face(self, verts, mat, uvs=None, smooth=True, mark=False):
        f = self.bm.faces.new(verts)
        f.material_index = self.slot(mat)
        f.smooth = smooth
        if uvs:
            for loop, uv in zip(f.loops, uvs):
                loop[self.uv].uv = uv
        if mark:
            self.marked.append(f)
        return f

    def revolve(self, frame, profile, mat, n=SEGMENTS, phase=0.0):
        """A closed ring turned from profile, a closed loop of (r, t)."""
        rings = [[self.bm.verts.new(frame.polar(r, 2 * math.pi * (k + phase) / n, t)) for k in range(n)]
                 for r, t in profile]
        faces = []
        for a, b in zip(rings, rings[1:] + rings[:1]):
            faces += [self.face((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]), mat) for k in range(n)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)

    def lathe(self, frame, profile, mat, centre=(0.0, 0.0), n=24, knurl=None):
        """A solid of revolution about the axis through (x, z) = centre, profile [(r, t)] from one
        end to the other, closed at both ends. With knurl (teeth, depth), the rings marked True
        in a third profile element are cut into teeth."""
        cx, cz = centre
        rings = []
        for p in profile:
            r, t = p[0], p[1]
            cut = knurl and len(p) > 2 and p[2]
            ring = []
            for k in range(n):
                a = 2 * math.pi * k / n
                rr = r * (1 - knurl[1] * (0.5 + 0.5 * math.cos(a * knurl[0]))) if cut else r
                ring.append(self.bm.verts.new(frame.at(cx + rr * math.sin(a), cz + rr * math.cos(a), t)))
            rings.append(ring)
        faces = []
        for a, b in zip(rings, rings[1:]):
            faces += [self.face((a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]), mat) for k in range(n)]
        faces += [self.face(rings[0], mat), self.face(list(reversed(rings[-1])), mat)]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)

    def object(self, name, coll):
        self.bm.edges.index_update()
        tagged = {e.index for f in self.marked for e in f.edges}
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for i in tagged:
            me.edges[i].use_freestyle_mark = True
        me.set_sharp_from_angle(angle=math.radians(35))
        o = mesh_object(name, me, coll, None)
        for m in self.mats:
            o.data.materials.append(m)
        return o


def arc(cx, ct, r, a0, a1, steps=4):
    """Points on a quarter-round in the (r, t) plane, about (cx, ct), from angle a0 to a1 (degrees,
    0 along +r, 90 along +t)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps)),
             ct + r * math.sin(math.radians(a0 + (a1 - a0) * k / steps))) for k in range(steps + 1)]


def bezel_height(s):
    """How far the bezel stands proud of the board, for a bezel of radius s."""
    return 0.004 + 0.10 * s


def bezel(b, frame, s, out, mat):
    """The turned ring: its flange on the board out to s + out, a rounded outer wall up to its
    front face, the inner lip rounded down into the bore over the dial."""
    rd = DIAL * s
    rl = LIP * rd
    bore = rd + 0.0005
    h = bezel_height(s)
    under = h - 0.0022  # the lip's underside, where the glass sits
    cr = min(0.003, 0.4 * (s - rl))  # the outer edge's round
    lr = 0.0008  # the lip's round
    rf = s + out
    profile = ([(bore, 0.0), (rf - 0.0003, 0.0), (rf, 0.0003), (rf, FLANGE_T - 0.0003), (rf - 0.0003, FLANGE_T),
                (s + 0.0004, FLANGE_T)]
               + arc(s + 0.0004, FLANGE_T + 0.0004, 0.0004, 270, 180, 2)[1:]
               + arc(s - cr, h - cr, cr, 0, 90, 5)
               + arc(rl + lr, h - lr, lr, 90, 180, 3)
               + [(rl, under + 0.0003), (rl + 0.0003, under), (bore, under)])
    b.revolve(frame, profile, mat)
    return h, under, rl, (s - cr + rl + lr) / 2, s - cr - rl - lr


def dial(b, frame, rd, mat):
    """The dial: a disc of radius rd, its image's square fitted to it."""
    centre = b.bm.verts.new(frame.at(0, 0, DIAL_T))
    ring = [b.bm.verts.new(frame.polar(rd, 2 * math.pi * k / DIAL_SEGMENTS, DIAL_T)) for k in range(DIAL_SEGMENTS)]

    def uv(k):
        a = 2 * math.pi * k / DIAL_SEGMENTS
        return (0.5 + 0.5 * math.sin(a), 0.5 + 0.5 * math.cos(a))

    for k in range(DIAL_SEGMENTS):
        j = (k + 1) % DIAL_SEGMENTS
        # anticlockwise seen from aft, so the face's normal points aft
        f = b.face((centre, ring[j], ring[k]), mat, [(0.5, 0.5), uv(j), uv(k)], mark=True)
        if f.normal.dot(AFT) < 0:
            f.normal_flip()


def needle(b, frame, rd, entry, image, t, mat):
    """A needle's plane at height t, its image's pivot on the dial's centre, turned to its rest
    angle. The image points up; faces.json gives its pivot in the image's pixels (from its top
    left) and its scale, the dial's diameter in its pixels; an older square image without them
    pivots at its centre at the face's scale."""
    w, h = entry.get('width', image.size[0]), entry.get('height', image.size[1])
    px, py = entry.get('pivot', (w / 2, h / 2))
    k = 2 * rd / entry.get('pixelsPerDial', w)
    a = math.radians(entry['angle'])
    ca, sa = math.cos(a), math.sin(a)
    corners = [(0, h), (w, h), (w, 0), (0, 0)]  # pixels: bottom left, bottom right, top right, top left
    verts, uvs = [], []
    for ix, iy in corners:
        x, z = (ix - px) * k, (py - iy) * k  # on the dial, the needle pointing up
        verts.append(b.bm.verts.new(frame.at(x * ca + z * sa, -x * sa + z * ca, t)))
        uvs.append((ix / w, 1 - iy / h))
    f = b.face(verts, mat, uvs, smooth=False, mark=True)
    if f.normal.dot(AFT) < 0:
        f.normal_flip()


def glass(b, frame, rl, under, mat):
    """The glass: a disc just wider than the lip's opening, under the lip, domed towards the
    pilot."""
    rg = rl + 0.001
    t0 = under - 0.0002
    steps = 8
    centre = b.bm.verts.new(frame.at(0, 0, t0 + GLASS_DOME))
    rings = []
    for j in range(1, steps + 1):
        r = rg * j / steps
        t = t0 + GLASS_DOME * (1 - (r / rg) ** 2)
        rings.append([b.bm.verts.new(frame.polar(r, 2 * math.pi * k / DIAL_SEGMENTS, t)) for k in range(DIAL_SEGMENTS)])
    n = DIAL_SEGMENTS
    faces = [b.face((centre, rings[0][(k + 1) % n], rings[0][k]), mat, mark=True) for k in range(n)]
    for p, q in zip(rings, rings[1:]):
        faces += [b.face((p[k], p[(k + 1) % n], q[(k + 1) % n], q[k]), mat, mark=True) for k in range(n)]
    for f in faces:
        if f.normal.dot(AFT) < 0:
            f.normal_flip()


def ball(b, frame, rd, info, mat):
    """The attitude indicator's ball: a sphere behind the dial, its front 0.6 mm behind it, mapped
    with the equirectangular ball image, straight ahead (info['front'], in the image's terms from
    its top left) facing aft, the horizon level, turned by info's pitch and roll (degrees)."""
    rb = 0.80 * rd
    t_c = DIAL_T - 0.0006 - rb
    fu, fv = info.get('front', (0.5, 0.5))
    turn = (Matrix.Rotation(math.radians(info.get('roll', 0)), 3, 'Y')
            @ Matrix.Rotation(math.radians(info.get('pitch', 0)), 3, 'X'))
    nlon, nlat = 48, 24
    lat_max = math.radians(86)  # the poles, never in view, are left open
    grid = []
    for j in range(nlat + 1):
        lat = -lat_max + 2 * lat_max * j / nlat
        row = []
        for i in range(nlon + 1):
            lon = -math.pi + 2 * math.pi * i / nlon  # 0 straight ahead (aft), + to the right
            d = turn @ Vector((math.sin(lon) * math.cos(lat), -math.cos(lon) * math.cos(lat), math.sin(lat)))
            p = frame.c + AFT * t_c + d * rb
            row.append((b.bm.verts.new(p), (fu + lon / (2 * math.pi), (1 - fv) + lat / math.pi)))
        grid.append(row)
    for j in range(nlat):
        for i in range(nlon):
            q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            f = b.face([v for v, _ in q], mat, [uv for _, uv in q], mark=True)
            centre = frame.c + AFT * t_c
            if f.normal.dot(f.calc_center_median() - centre) < 0:
                f.normal_flip()


def knob(b, frame, s, h, a_deg, black, steel):
    """A knurled knob on a steel shaft through the flange, just outside the bezel at angle a_deg,
    standing a little proud of the bezel's front face."""
    a = math.radians(a_deg)
    kr = 0.065 * 2 * s  # the knob's radius
    rk = s + 0.0025
    centre = (rk * math.sin(a), rk * math.cos(a))
    t0 = h + 0.001
    b.lathe(frame, [(0.0018, FLANGE_T - 0.0002), (0.0018, t0 + 0.001)], steel, centre, n=16)
    length = 0.0075
    b.lathe(frame, [(0.0025, t0), (kr * 0.9, t0), (kr, t0 + 0.0008, True), (kr, t0 + length - 0.0012, True),
                    (kr * 0.88, t0 + length), (kr * 0.5, t0 + length + 0.0004), (0.0002, t0 + length + 0.0005)],
            black, centre, n=56, knurl=(28, 0.07))


def screws(fast, frame, r, h, size, knob_at):
    """Four round-headed screws through the bezel's front face, on the diagonals, or square to
    the panel where a knob would be in the way."""
    diagonal = knob_at is None or knob_at % 90 != 45
    for k in range(4):
        a = math.radians(90 * k + (45 if diagonal else 0))
        fast.rivet(frame.polar(r, a, h), AFT, size)


def flange_reach(on_panel):
    """How far each instrument's flange may reach beyond its bezel: FLANGE_OUT, or less, to keep
    NEIGHBOUR_GAP from its nearest neighbour's; never so little that the hole shows."""
    out = {}
    for i in on_panel:
        c = PANEL_UV(i['u'], i['v'])
        gap = min(((c - PANEL_UV(j['u'], j['v'])).length - (i['d'] + j['d']) / 2
                   for j in on_panel if j is not i), default=1.0)
        reach = min(FLANGE_OUT, (gap - NEIGHBOUR_GAP) / 2)
        if reach < HOLE_GAP + 0.0003:
            raise AssertionError(f"{i['id']}: its flange would reach only {reach * 1000:.1f} mm, not over its hole")
        out[i['id']] = reach
    return out


# --- Materials ------------------------------------------------------------------------------

def image(n, path, colour):
    """panel.print_image() on this mesh's 'UVMap', clipped, so nothing repeats past a needle's strip."""
    return print_image(n, path, colour, n.new('ShaderNodeUVMap', uv_map='UVMap').outputs[0], 'CLIP', 'Linear')


def see_through(m, n, bsdf, alpha):
    """Where alpha is 0 the surface is clear."""
    nt = m.node_tree
    mix = n.new('ShaderNodeMixShader', ((0, alpha),))
    nt.links.new(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])


def face_material(iid, entry, folder, clear_window=False):
    # Not panel.printed(): a dial adds the lume's tint and sheen and the attitude's clear window.
    """The dial's paint and print: the face image over black (or clear, for the attitude
    indicator's window), the print a little glossier than the matte dial, the luminous marks
    tinted greenish cream with a touch of sheen, and the aged print yellowed and duller."""
    m = bpy.data.materials.new(f'instrument {iid} face')
    m.diffuse_color = (*BLACK, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    face = image(n, os.path.join(folder, entry['face']), True)
    colour = face.outputs['Color'] if clear_window else n.mix(BLACK, face.outputs['Color'], face.outputs['Alpha'])

    def mask(key):
        path = os.path.join(folder, entry.get(key) or '')
        return image(n, path, False).outputs['Color'] if entry.get(key) and os.path.exists(path) else 0.0

    paint, lume, age = mask('paint'), mask('lume'), mask('age')
    tint = n.new('ShaderNodeMix', ((0, 1.0), (6, colour), (7, (0.92, 1.0, 0.86, 1))), data_type='RGBA', blend_type='MULTIPLY')
    colour = n.mix(colour, tint.outputs[2], n.math('MULTIPLY', lume, 0.8))
    aged = n.new('ShaderNodeMix', ((0, 1.0), (6, colour), (7, (0.92, 0.79, 0.56, 1))), data_type='RGBA', blend_type='MULTIPLY')
    colour = n.mix(colour, aged.outputs[2], n.math('MULTIPLY', n.math('MULTIPLY', age, paint), 0.6))
    # the black ground fades a little with age too
    colour = n.new('ShaderNodeMix', ((0, n.math('MULTIPLY', n.math('MULTIPLY', age, n.math('SUBTRACT', 1.0, paint)), 0.005)),
                                      (6, colour), (7, (1, 1, 1, 1))), data_type='RGBA', blend_type='ADD').outputs[2]
    rough = n.mix(0.62, 0.48, paint)
    rough = n.mix(rough, 0.42, lume)
    rough = n.math('ADD', rough, n.math('MULTIPLY', age, 0.14), clamp=True)
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Sheen Weight'], n.math('MULTIPLY', lume, 0.5))
    n.put(bsdf.inputs['Sheen Roughness'], 0.35)
    n.put(bsdf.inputs['Sheen Tint'], (0.85, 1.0, 0.78, 1))
    if clear_window:
        see_through(m, n, bsdf, face.outputs['Alpha'])
    return m


def needle_material(iid, entry, path):
    """A needle's plain paint: its image's colour, clear outside it."""
    m = bpy.data.materials.new(f'instrument {iid} needle {entry["name"]}')
    m.diffuse_color = (0.8, 0.78, 0.7, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    tex = image(n, path, True)
    n.put(bsdf.inputs['Base Color'], tex.outputs['Color'])
    n.put(bsdf.inputs['Roughness'], 0.38)
    see_through(m, n, bsdf, tex.outputs['Alpha'])
    return m, tex.image


def ball_material(path):
    """The ball's painted sky and ground."""
    m = bpy.data.materials.new('instrument attitude ball')
    m.diffuse_color = (0.2, 0.3, 0.4, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    tex = image(n, path, True)
    tex.extension = 'REPEAT'  # round the seam in U; safe in V, which ball() keeps within 0.02 to 0.98
    n.put(bsdf.inputs['Base Color'], tex.outputs['Color'])
    n.put(bsdf.inputs['Roughness'], 0.4)
    return m


def plain_face():
    m = bpy.data.materials.get('instrument plain face')
    if m is None:
        m = bpy.data.materials.new('instrument plain face')
        m.diffuse_color = (*BLACK, 1)
        m.use_nodes = True
        bsdf = m.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*BLACK, 1)
        bsdf.inputs['Roughness'].default_value = 0.62
    return m


# --- The instruments ------------------------------------------------------------------------

def manifest(folder):
    path = os.path.join(folder, 'faces.json')
    if not os.path.exists(path):
        return {}
    with open(path) as fh:
        return json.load(fh).get('instruments', {})


def instrument(deck, inst, entry, folder, reach):
    iid = inst['id']
    s = inst['d'] / 2
    rd = DIAL * s
    frame = Frame(PANEL_UV(inst['u'], inst['v']))
    black, steel = deck.mats['black_paint'], deck.mats['steel']
    b = Builder()
    h, under, rl, screw_r, flat = bezel(b, frame, s, reach, black)

    face_path = os.path.join(folder, entry.get('face', ''))
    has_face = bool(entry.get('face')) and os.path.exists(face_path)
    is_attitude = 'ball' in entry
    dial(b, frame, rd, face_material(iid, entry, folder, is_attitude) if has_face else plain_face())
    missing = [] if has_face else ['face']

    for k, nd in enumerate(entry.get('needles', [])):
        path = os.path.join(folder, nd['file'])
        if not os.path.exists(path):
            missing.append(nd['file'])
            continue
        mat, img = needle_material(iid, nd, path)
        needle(b, frame, rd, nd, img, DIAL_T + NEEDLE_UP + k * NEEDLE_STEP, mat)

    if is_attitude:
        path = os.path.join(folder, entry['ball']['file'])
        if os.path.exists(path):
            ball(b, frame, rd, entry['ball'], ball_material(path))
        else:
            missing.append(entry['ball']['file'])

    glass(b, frame, rl, under, deck.mats['glass'])
    knob_at = KNOBS.get(inst['kind'])
    if knob_at is not None:
        knob(b, frame, s, h, knob_at, black, steel)
    screws(deck.fast, frame, screw_r, h, min(0.003, 0.55 * (s - rl), 0.9 * flat), knob_at)
    deck.add(b.object(f'instrument {iid}', deck.coll))
    return missing


def build(deck):
    folder = faces_dir(deck)
    faces = manifest(folder)
    on_panel = panel_instruments()
    reach = flange_reach(on_panel)
    for inst in on_panel:
        missing = instrument(deck, inst, faces.get(inst['id'], {}), folder, reach[inst['id']])
        if missing:
            print(f'instrument {inst["id"]}: no {", ".join(missing)} in {folder}')
