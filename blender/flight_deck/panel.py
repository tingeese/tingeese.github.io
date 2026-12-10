"""The instrument panel, the grey skin round it (its sheet, hood and cheeks), the plate and the
panel's placards, the primers' knobs and the panel lights (#30).

As in the reference photograph of NC8407's cockpit: a black-painted board, PANEL_W across, with a
raised centre section and, at its top, a narrower raised part carrying the registration plate,
every corner rounded, the shoulders either side lower. Each instrument sits in a hole a little
larger than its bezel (instruments.json), and the board is screwed to a grey sheet behind it,
which closes the nose off from the flight deck and runs up into the hood. The hood rises from
the sheet's top to the windscreen's sill (layout.SILL). Either side, a curved, riveted cheek
sweeps down and aft from under the nose deck round the board's end to the sill ledge, an arched
rib along its edge, and back along the wall to the corner post, as in the photograph; the board
sits within the arch. The lower row of fuel-pressure gauges is on a small board of its own below
the main one. The board's paint is worn at its edges where hands reach, its lower edges and outer
corners, and chipped to the metal here and there.

The plate and the placards are thin plates on the board, printed with the faces script's images
(renders/faces/<id>.png, with -paint and -age masks); the environment variable PANEL_FACES names
another folder to read them from. A placard whose image is missing is left plain.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from aircraft import LONGERON, POSTS, SKIN_GAP, Nodes, frame_gap, inset_ring, mesh_object, rounded

from .layout import CHEEK, EYE_C, PANEL_H, PANEL_UV, PANEL_W, PANEL_Y, PANEL_Z, SILL

HERE = os.path.dirname(os.path.abspath(__file__))

BOARD_T = 0.0032  # the board: 1/8 in sheet
SHEET_T = 0.0016  # the grey sheet behind it and the hood
HOLE_GAP = 0.001  # each hole's radius beyond its bezel's
EDGE_IN = 0.012  # the grey sheet's opening is this far inside the board's outline
WALL_GAP = 0.004  # the sheet and hood stop this short of the fuselage's inner surface

# The board's outline, from the photograph, (x, z) above PANEL_Z: the shoulders' top, the centre
# section's half width and top, and the raised top's half width; the outline's corner radii.
SHOULDER_Z = 0.60 * PANEL_H
CENTRE_X, CENTRE_Z = 0.79 * PANEL_W / 2, 0.807 * PANEL_H
TOP_X = 0.29
R_FOOT, R_SHOULDER, R_CENTRE, R_TOP, R_FILLET = 0.012, 0.035, 0.04, 0.06, 0.015

# The fuel-pressure gauges' board, (u0, u1, v0, v1) in PANEL_UV's terms, behind the left wheel.
LOWER = (-0.560, -0.062, -0.29, -0.032)
SHEET_FOOT = 0.30  # the grey sheet reaches this far below PANEL_Z

# The cheeks: the arch round the board clears its outline by ARCH_CLEAR, stands ARCH_AFT behind
# the sheet and meets the nose deck ARCH_TOP_IN inboard of the centre section's corner; its edge
# rolls forward into the sheet over LIP_R. Each cheek runs forward from CHEEK_AFT, at the corner
# post's forward face, in CHEEK_N points, along the wall's inner face and curving in under the top
# longeron over TUCK below it.
FRAME_CLEAR = 0.004  # the cheeks stand this far clear of the top longeron
TUCK = 0.035
ARCH_CLEAR = 0.028
ARCH_AFT = 0.014
ARCH_TOP_IN = 0.09
LIP_R = 0.007
CHEEK_AFT = POSTS[1] + 0.003
CHEEK_N = 28
RIB = (0.020, 0.0022)  # the cheeks' rib: a flat strip, width and thickness
RIB_IN = 0.035  # the rib's middle, back from the arch along the cheek
RIB_PITCH = 0.032

CORNER_R = 0.05  # the paint chips most within this of the boards' outer corners
SCREW = 0.006  # the board's round-headed screws
SCREW_PITCH = 0.10
PRIMERS = [(-0.08, 0.12), (0.0, 0.12), (0.08, 0.12)]  # (u, v): the three primers' knobs
LAMPS = [(-0.75, 0.72), (-0.26, 0.90), (0.26, 0.90), (0.75, 0.72)]  # (u, v): the panel lights

AFT = Vector((0, -1, 0))  # the board faces aft


def catalogue():
    with open(os.path.join(HERE, 'instruments.json')) as f:
        return json.load(f)


def panel_instruments():
    return [i for i in catalogue()['instruments'] if i['where'] == 'panel']


def panel_placards():
    return [p for p in catalogue()['placards'] if p['where'] == 'panel']


def holes(o):
    """The number of holes through o, evaluated: its genus, from Euler's formula on each closed
    piece (V - E + F = 2 - 2g)."""
    deps = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_object(o, deps)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    pieces, seen = 0, set()
    for v in bm.verts:
        if v.index in seen:
            continue
        pieces += 1
        todo = [v]
        while todo:
            w = todo.pop()
            if w.index in seen:
                continue
            seen.add(w.index)
            todo.extend(e.other_vert(w) for e in w.link_edges)
    chi = len(bm.verts) - len(bm.edges) + len(bm.faces)
    bm.free()
    return pieces - chi // 2


def check_holes(*objs):
    """Raises unless the panel's boards have a hole for every instrument on them."""
    want, got = len(panel_instruments()), sum(holes(o) for o in objs)
    print(f'panel holes: {got} of {want}')
    if got != want:
        raise AssertionError(f'the panel has {got} holes for {want} instruments')


# --- Outlines, as (x, z) with z from PANEL_Z ----------------------------------------------------

def board_outline(d=0.0, top=True):
    """The board's outline, anticlockwise seen from aft, moved in by d: its straight edges are all
    upright or level, so each moves by d and each corner's radius shrinks (convex) or grows
    (concave) by d. Without top, the raised top is left off."""
    a, b, c = PANEL_W / 2 - d, CENTRE_X - d, TOP_X - d
    s, m, h, f = SHOULDER_Z - d, CENTRE_Z - d, PANEL_H - d, d
    rf = R_FILLET + d
    right = [((a, f), R_FOOT - d), ((a, s), R_SHOULDER - d), ((b, s), rf), ((b, m), R_CENTRE - d),
             ((c, m), rf), ((c, h), R_TOP - d)]
    if not top:
        right = right[:4]
    left = [((-x, z), r) for (x, z), r in reversed(right)]
    return [(Vector(p).to_tuple()) for p in rounded(right + left, arc=8)]


def rect_outline(u0, u1, v0, v1, r, d=0.0):
    x0, x1 = u0 * PANEL_W / 2 + d, u1 * PANEL_W / 2 - d
    z0, z1 = v0 * PANEL_H + d, v1 * PANEL_H - d
    return [tuple(p) for p in rounded([((x0, z0), r - d), ((x1, z0), r - d), ((x1, z1), r - d), ((x0, z1), r - d)], 6)]


def circle(cx, cz, r, n=48):
    """Clockwise seen from aft, as a hole's outline."""
    return [(cx + r * math.cos(-2 * math.pi * k / n), cz + r * math.sin(-2 * math.pi * k / n)) for k in range(n)]


def _crossings(y, axis, at):
    """Where the fuselage's inner surface at y crosses the level line z = at (axis 'z', giving
    x's) or the upright line x = at (axis 'x', giving z's)."""
    ring, _ = inset_ring(y, SKIN_GAP)
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        (pa, qa), (pb, qb) = ((a.z, a.x), (b.z, b.x)) if axis == 'z' else ((a.x, a.z), (b.x, b.z))
        if (pa - at) * (pb - at) <= 0 and pa != pb:
            out.append(qa + (at - pa) * (qb - qa) / (pb - pa))
    return out


def half_width(y, z):
    """The fuselage's inner half width at (y, z), less WALL_GAP; 0 above its top."""
    xs = _crossings(y, 'z', z)
    return max(0.0, max(xs) - WALL_GAP) if xs else 0.0


def roof(y, x):
    """The height of the fuselage's inner surface above (x, y), less WALL_GAP."""
    return max(_crossings(y, 'x', x)) - WALL_GAP


# --- Meshes -----------------------------------------------------------------------------------

def sheet(name, outlines, y, thick, coll, mat, attrs=None):
    """A flat sheet in the plane y, its aft face there and thick forward: the first outline its
    edge, the rest holes through it, each as (x, z) with z from PANEL_Z. attrs, {name: f(x, z)},
    sets float attributes on its points, for the worn paint."""
    bm = bmesh.new()
    edges = []
    for poly in outlines:
        vs = [bm.verts.new((x, y, PANEL_Z + z)) for x, z in poly]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=True, edges=edges, normal=AFT)
    bmesh.ops.delete(bm, geom=[e for e in bm.edges if not e.link_faces], context='EDGES')
    for f in bm.faces:
        if f.normal.dot(AFT) < 0:
            f.normal_flip()
    for key, f in (attrs or {}).items():
        layer = bm.verts.layers.float.new(key)
        for v in bm.verts:
            v[layer] = f(v.co.x, v.co.z - PANEL_Z)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = mesh_object(name, me, coll, mat)
    solid = o.modifiers.new('thickness', 'SOLIDIFY')
    solid.thickness, solid.offset, solid.use_even_offset = thick, -1.0, True
    return edged(o, thick)


def edged(o, thick):
    """Rounds o's edges a little, so they catch the light."""
    o.data.shade_smooth()
    mod = o.modifiers.new('edges', 'BEVEL')
    mod.width = min(0.001, thick / 3)
    mod.segments = 2
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(30)
    mod.use_clamp_overlap = True
    mod.harden_normals = True
    return o


def lathe(bm, profile, centre, axis, mat_index=0, n=32):
    """A solid of revolution: profile is [(r, t)] from one end to the other along axis from
    centre, closed at both ends."""
    q = Vector((0, 0, 1)).rotation_difference(axis).to_matrix()
    rings = [[bm.verts.new(centre + q @ Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), t)))
              for k in range(n)] for r, t in profile]
    faces = []
    for a, b in zip(rings, rings[1:]):
        faces += [bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])) for k in range(n)]
    faces += [bm.faces.new(list(reversed(rings[0]))), bm.faces.new(rings[-1])]
    for f in faces:
        f.material_index = mat_index
        f.smooth = True
    return faces


# --- Materials --------------------------------------------------------------------------------

def worn(black):
    """The board's black paint, worn where hands reach: by the 'reach' attribute and each edge's
    sharpness (a bevel normal against the true normal), the paint rubbed shiny and a little paler,
    and chipped through to the aluminium at the most worn edges, most of all at the outer corners
    (the 'corner' attribute)."""
    name = 'black paint worn'
    if bpy.data.materials.get(name):
        return bpy.data.materials[name]
    m = black.copy()
    m.name = name
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    paint = bsdf.inputs['Base Color'].links[0].from_socket
    rough = bsdf.inputs['Roughness'].links[0].from_socket
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    bevel = n.new('ShaderNodeBevel', ((0, 0.010),), samples=8).outputs[0]
    true = n.new('ShaderNodeNewGeometry').outputs['True Normal']
    edge = n.ramp(n.math('SUBTRACT', 1.0, n.new('ShaderNodeVectorMath', ((0, bevel), (1, true)), operation='DOT_PRODUCT').outputs['Value']), 0.004, 0.05)
    reach = n.new('ShaderNodeAttribute', attribute_name='reach', attribute_type='GEOMETRY').outputs['Fac']
    wear = n.math('MULTIPLY', edge, reach)
    rub = n.math('MULTIPLY', wear, n.ramp(n.noise(pos, 40.0, 4.0, 0.6), 0.35, 0.7))
    corner = n.new('ShaderNodeAttribute', attribute_name='corner', attribute_type='GEOMETRY').outputs['Fac']
    exposed = n.math('ADD', n.math('MULTIPLY', reach, 0.7), n.math('MULTIPLY', corner, 0.9))
    chip = n.ramp(n.math('MULTIPLY', n.math('MULTIPLY', edge, exposed), n.noise(pos, 220.0, 6.0, 0.7)), 0.42, 0.45)
    # hands on the face too: a faint polish low down, broken up
    smudge = n.math('MULTIPLY', n.math('MULTIPLY', reach, 0.35), n.ramp(n.noise(pos, 9.0, 3.0, 0.6), 0.45, 0.75))
    colour = n.mix(paint, (0.07, 0.068, 0.065), n.math('MULTIPLY', rub, 0.6))
    colour = n.mix(colour, (0.62, 0.62, 0.60), chip)
    rough_out = n.mix(rough, 0.22, n.math('ADD', n.math('MULTIPLY', rub, 0.8), smudge, clamp=True))
    rough_out = n.mix(rough_out, 0.32, chip)
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough_out)
    n.put(bsdf.inputs['Metallic'], chip)
    return m


def faces_dir(deck):
    return deck.faces


def print_image(n, file, colour, uv, extension='EXTEND', interpolation='Cubic'):
    """An image texture node in the tree n (aircraft.Nodes) reading file at the uv socket: in sRGB
    for a colour image, Non-Color for a mask."""
    node = n.new('ShaderNodeTexImage', ((0, uv),), extension=extension, interpolation=interpolation)
    node.image = bpy.data.images.load(file, check_existing=True)
    node.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return node


def printed(pid, folder):
    """A placard's material, from its image and masks in folder: the image's colour (over black
    paint where it is clear), the printed paint a little glossier than the plate, and the aged
    areas yellowed and duller. None if its image is missing."""
    path = os.path.join(folder, f'{pid}.png')
    if not os.path.exists(path):
        return None
    m = bpy.data.materials.new(f'placard {pid}')
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    uv = n.new('ShaderNodeUVMap', uv_map='print').outputs[0]

    face = print_image(n, path, True, uv)
    colour = n.mix((0.02, 0.02, 0.021), face.outputs['Color'], face.outputs['Alpha'])
    paint, age = 0.0, 0.0
    for kind in ('paint', 'age'):
        mask = os.path.join(folder, f'{pid}-{kind}.png')
        if os.path.exists(mask):
            if kind == 'paint':
                paint = print_image(n, mask, False, uv).outputs['Color']
            else:
                age = print_image(n, mask, False, uv).outputs['Color']
    if not isinstance(age, float):
        colour = n.mix(colour, n.new('ShaderNodeMix', ((0, 1.0), (6, colour), (7, (1.0, 0.82, 0.55, 1))),
                                     data_type='RGBA', blend_type='MULTIPLY').outputs[2], n.math('MULTIPLY', age, 0.7))
    n.put(bsdf.inputs['Base Color'], colour)
    roughness = n.mix(0.5, 0.32, paint) if not isinstance(paint, float) else 0.45
    if not isinstance(age, float):
        roughness = n.math('ADD', roughness, n.math('MULTIPLY', age, 0.2), clamp=True)
    n.put(bsdf.inputs['Roughness'], roughness)
    return m


# --- The parts --------------------------------------------------------------------------------

def reach(x, z):
    """Where hands reach the board, 0 to 1: its lower edge most, then its outer ends."""
    low = max(0.0, 1.0 - z / (0.55 * PANEL_H))
    side = max(0.0, (abs(x) / (PANEL_W / 2) - 0.75) / 0.25)
    return min(1.0, 0.15 + 0.85 * max(low, 0.8 * side))


def corners(*points):
    """1 at any of the points, (x, z), falling to 0 CORNER_R from them: where the paint chips."""
    def f(x, z):
        return max(0.0, 1.0 - min(math.hypot(x - px, z - pz) for px, pz in points) / CORNER_R)
    return f


def instrument_holes(where_low):
    out = []
    for i in panel_instruments():
        if (i['v'] < 0) == where_low:
            c = PANEL_UV(i['u'], i['v'])
            out.append(circle(c.x, c.z - PANEL_Z, i['d'] / 2 + HOLE_GAP))
    return out


def board(deck, mat):
    """The board, 'panel', and the fuel-pressure gauges' board below it, 'panel lower board'."""
    main = [board_outline()] + instrument_holes(False)
    low = [rect_outline(*LOWER, 0.01)] + instrument_holes(True)
    a = PANEL_W / 2
    main_corners = corners((-a, 0), (a, 0), (-a, SHOULDER_Z), (a, SHOULDER_Z), (-CENTRE_X, CENTRE_Z), (CENTRE_X, CENTRE_Z))
    u0, u1, v0, v1 = LOWER
    low_corners = corners(*[(u * a, v * PANEL_H) for u in (u0, u1) for v in (v0, v1)])
    return (deck.add(sheet('panel', main, PANEL_Y, BOARD_T, deck.coll, mat, {'reach': reach, 'corner': main_corners})),
            deck.add(sheet('panel lower board', low, PANEL_Y, BOARD_T, deck.coll, mat,
                           {'reach': lambda x, z: 0.8, 'corner': low_corners})))


def board_screws(fast):
    """Round-headed screws round the board's edge, and at the lower board's corners, clear of the
    holes and placards."""
    keep_out = [(PANEL_UV(i['u'], i['v']), i['d'] / 2 + 0.008) for i in panel_instruments()]
    plates = [(PANEL_UV(p['u'], p['v']), p['w'] / 2 + 0.006, p['h'] / 2 + 0.006) for p in panel_placards()]

    def clear(p):
        if any((p - c).length < r for c, r in keep_out):
            return False
        return not any(abs(p.x - c.x) < w and abs(p.z - c.z) < h for c, w, h in plates)

    line = board_outline(0.009)
    run = list(zip(line, line[1:] + line[:1]))
    total = sum((Vector(b) - Vector(a)).length for a, b in run)
    count = int(total / SCREW_PITCH)
    places, walked, k = [], 0.0, 0
    for a, b in run:
        a, b = Vector(a), Vector(b)
        seg = (b - a).length
        while k < count and k * total / count <= walked + seg:
            t = (k * total / count - walked) / seg
            q = a.lerp(b, t)
            places.append(Vector((q.x, PANEL_Y, PANEL_Z + q.y)))
            k += 1
        walked += seg
    for x, z in rect_outline(*LOWER, 0.01, 0.007)[3::7]:
        places.append(Vector((x, PANEL_Y, PANEL_Z + z)))
    n = 0
    for p in places:
        if clear(p):
            fast.rivet(p, AFT, SCREW)
            n += 1
    return n


def catmull(pts, ends, steps=8):
    """A smooth curve through pts (Vectors), each span cut into steps, its ends' directions set by
    the phantom points ends = (before the first, after the last)."""
    ctrl = [ends[0], *pts, ends[1]]
    out = []
    for i in range(1, len(ctrl) - 2):
        p0, p1, p2, p3 = ctrl[i - 1:i + 3]
        for k in range(steps):
            t = k / steps
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return out + [pts[-1]]


def top_longeron(y):
    """The port top longeron's inner face (x) and underside (z) at y: it runs along the top of the
    side, where the nose deck meets the wall, inside the skin."""
    ring, at = inset_ring(y, frame_gap(y) + 0.004 + LONGERON / 2)
    c = ring[at['head port']]
    return c.x + LONGERON / 2, c.z - LONGERON / 2


def wall_line(y, z):
    """The port x of the cheek's outer surface at (y, z): on the wall's inner face (CHEEK's lines,
    less the gap everything inside keeps from the skin) up to TUCK below the top longeron, then
    curving in to pass FRAME_CLEAR inboard of the longeron's inner face above that."""
    wall = -half_width(y, z)
    x_in, z_under = top_longeron(y)
    t = min(1.0, max(0.0, (z - (z_under - TUCK)) / TUCK))
    t = t * t * (3 - 2 * t)
    return wall + (x_in + FRAME_CLEAR - wall) * t


def arch(y_sheet, z_top):
    """The port cheek's inboard edge, the arch round the board, as points from its foot on the sill
    ledge's front end (CHEEK[2]) up and in, clear of the shoulder's and the centre section's top
    corners, to its top under the nose deck at z_top, ARCH_AFT behind the sheet. The foot stands
    a little further aft, at the ledge's front end, on the wall's inner face."""
    foot = CHEEK[2]
    fz = foot.z + 0.001
    p0 = Vector((wall_line(y_sheet, fz) + SHEET_T, foot.y, fz))  # its flange runs forward to the sheet, where the wall is narrower
    y = y_sheet - ARCH_AFT
    z1 = PANEL_Z + SHOULDER_Z + ARCH_CLEAR
    p1 = Vector((max(-(PANEL_W / 2 + ARCH_CLEAR), wall_line(y, z1)), y, z1))
    p2 = Vector((-(CENTRE_X + ARCH_CLEAR), y, min(PANEL_Z + CENTRE_Z + ARCH_CLEAR, z_top - 0.012)))
    p3 = Vector((-(CENTRE_X - ARCH_TOP_IN), y, z_top))
    return catmull([p0, p1, p2, p3], (p0 - Vector((0, 0, 0.06)), p3 + Vector((0.10, 0, 0))))


def cheek_grid(edge, y_sheet):
    """The port cheek's points: rows from its foot to its top, each row level and the same length,
    one surface from the corner post (CHEEK_AFT) forward round to the arch, then curling forward
    over LIP_R into a flange back to the sheet's plane. It lies on the wall's inner face down to the
    sill ledge and tucks in under the top longeron (wall_line), and turns in harder towards the
    arch, so it is concave seen from the seats. Also each row's point on the cheek RIB_IN back from
    the arch, for the rib."""
    rows, rib = [], []
    for a in edge:
        z = a.z
        da = a.x - wall_line(a.y, z)  # the arch's distance in from the wall

        def at(y):
            s_ = (y - CHEEK_AFT) / (a.y - CHEEK_AFT)
            return Vector((wall_line(y, z) + da * s_ ** 2, y, z))
        t = (at(a.y) - at(a.y - 0.002)).normalized()  # along the cheek at the arch
        y_end = a.y - t.y * LIP_R
        row = [at(CHEEK_AFT + (y_end - CHEEK_AFT) * k / CHEEK_N) for k in range(CHEEK_N + 1)]
        f = a + Vector((0, LIP_R, 0))
        curl = [(1 - k) ** 2 * row[-1] + 2 * k * (1 - k) * a + k * k * f for k in (j / 4 for j in range(1, 5))]
        rows.append(row + curl + [Vector((a.x, y_sheet, a.z))])
        rib.append(a - t * RIB_IN)
    return rows, rib


def hood(deck, fast):
    """The grey skin round the board, as the photograph has it: the flat sheet behind the board
    ('panel sheet'), the hood over it forward to the windscreen's sill ('panel hood'), and the
    curved, riveted cheeks either side ('panel cheeks'), each carrying an arched rib ('panel cheek
    ribs'). Each cheek sweeps down and aft from under the nose deck round the board's end to the
    sill ledge: its inboard edge an arch round the board, rolled forward into the sheet, its
    outboard edge along the wall from the nose deck down to the ledge (layout.CHEEK). The sheet
    fills the arch and runs wall to wall below the ledge; the black board sits within it."""
    grey = deck.mats['grey_paint']
    y = PANEL_Y + BOARD_T  # the sheet's aft face
    # the hood's aft edge, under the nose deck where the arch's top meets it
    x_top = -(CENTRE_X - ARCH_TOP_IN)
    # Under the nose deck where the panel is ahead of the panes, as it was before #76. Since then
    # the windscreen's corners are beside the panel and the panel stands inside its V, in the
    # cab: there the hood starts just under the height of the panes' foot, and runs forward
    # between the panes to the sill, as a glare shield does.
    z_top = min(roof(y, x_top) - SHEET_T - 0.004, SILL[1] - 0.02)
    edge = arch(y, z_top)
    for x, z in board_outline(top=False):  # the board's ends stand clear inside the arch
        if x < 0 and PANEL_Z + z >= edge[0].z:
            ex = min((a for a in edge), key=lambda a: abs(a.z - (PANEL_Z + z))).x
            assert ex < x - 0.004, f'the arch ({ex:.3f}) does not clear the board ({x:.3f}) at z {PANEL_Z + z:.3f}'

    # the sheet: up the starboard wall to the ledge, round the arches, down the port wall
    ledge_z = edge[0].z - PANEL_Z
    zs = [-SHEET_FOOT + (ledge_z + SHEET_FOOT) * k / 8 for k in range(9)]
    side = [(half_width(y, PANEL_Z + z), z) for z in zs]
    arch_xz = [(a.x, a.z - PANEL_Z) for a in edge]  # port, foot to top
    outer = ([(-side[0][0], side[0][1])] + side[:-1] + [(-x, z) for x, z in arch_xz]
             + list(reversed(arch_xz)) + [(-x, z) for x, z in reversed(side[1:-1])])
    openings = [board_outline(EDGE_IN, top=False), rect_outline(*LOWER, 0.01, 0.008)]
    deck.add(sheet('panel sheet', [outer] + openings, y, SHEET_T, deck.coll, grey))
    for x, z in side[1:-1]:  # riveted to the frames down its sides
        for s in (-1, 1):
            fast.rivet((s * (x - 0.012), y - 0.0005, PANEL_Z + z), AFT)

    # the hood: lofted from the sheet's top edge forward to the sill, rising and flattening out
    y0, z0 = y + SHEET_T, z_top
    y1, z1 = SILL
    nx, ny = 48, 14
    bm = bmesh.new()
    grid = []
    for j in range(ny + 1):
        t = j / ny
        # a quadratic curve: starts rising, ends level at the sill
        cy = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * (y0 + 0.4 * (y1 - y0)) + t * t * y1
        cz = min((1 - t) ** 2 * z0 + 2 * t * (1 - t) * z1 + t * t * z1, roof(cy, 0.0) - 0.01)
        w = min(half_width(cy, cz) - SHEET_T, -wall_line(cy, cz))  # inboard of the top longeron
        row = []
        for i in range(nx + 1):
            x = w * (2 * i / nx - 1)  # under the skin where it curves down over the hood
            row.append(bm.verts.new((x, cy, min(cz, roof(cy, x) - SHEET_T))))
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces[0].normal.z < 0:
        for f in bm.faces:
            f.normal_flip()
    front = [v.co.copy() for v in grid[-2]]  # one row short of the forward edge
    me = bpy.data.meshes.new('panel hood')
    bm.to_mesh(me)
    bm.free()
    o = mesh_object('panel hood', me, deck.coll, grey)
    solid = o.modifiers.new('thickness', 'SOLIDIFY')
    solid.thickness, solid.offset = SHEET_T, -1.0
    deck.add(edged(o, SHEET_T))
    for v in front[2:-2:2]:
        fast.rivet(v + Vector((0, 0, 0.0005)), (0, 0, 1))

    cheeks(deck, fast, edge, y)
    return o


def cheeks(deck, fast, edge, y_sheet):
    """The two cheeks, built on the port side and mirrored, and their ribs, riveted along the ribs,
    along the cheeks' top edge and their foot, and up their aft edge at the corner post."""
    grid, rib_line = cheek_grid(edge, y_sheet)
    eye = Vector(EYE_C)

    def mirror(v):
        return Vector((-v.x, v.y, v.z))
    bm = bmesh.new()
    for flip in (lambda v: v, mirror):
        vs = [[bm.verts.new(flip(p)) for p in r] for r in grid]
        for a, b in zip(vs, vs[1:]):
            for i in range(len(a) - 1):
                f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
                f.normal_update()
                if f.normal.dot(eye - f.calc_center_median()) < 0:  # faces the seats
                    f.normal_flip()
    me = bpy.data.meshes.new('panel cheeks')
    bm.to_mesh(me)
    bm.free()
    o = mesh_object('panel cheeks', me, deck.coll, deck.mats['grey_paint'])
    solid = o.modifiers.new('thickness', 'SOLIDIFY')
    solid.thickness, solid.offset, solid.use_even_offset = SHEET_T, -1.0, True
    deck.add(edged(o, SHEET_T))

    def normal_at(r, i):
        """The cheek's normal towards the seats at grid point (r, i)."""
        j0, j1 = (i, i + 1) if i == 0 else (i - 1, i) if i == len(grid[r]) - 1 else (i - 1, i + 1)
        du = grid[r][j1] - grid[r][j0]
        dv = grid[min(r + 1, len(grid) - 1)][i] - grid[max(r - 1, 0)][i]
        n = du.cross(dv).normalized()
        return n if n.dot(eye - grid[r][i]) > 0 else -n

    def inset(r, i, towards, d=0.010):
        """Grid point (r, i) moved d along the cheek towards grid point towards, on its face."""
        p = grid[r][i]
        return p + (grid[towards[0]][towards[1]] - p).normalized() * d + normal_at(r, i) * 0.0003

    # the rib: a flat strip along the arch, RIB_IN back from it on the cheek, riveted along it
    nearest = [min(range(len(grid[r])), key=lambda i: (grid[r][i] - p).length) for r, p in enumerate(rib_line)]
    normals = [normal_at(r, i) for r, i in enumerate(nearest)]
    line = [p + n * SHEET_T * 0.2 for p, n in zip(rib_line, normals)]

    def fits(k):
        """Whether the rib's width at point k is inside the wall's inner face."""
        t = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        s = t.cross(normals[k]).normalized() * RIB[0] / 2
        return all(-q.x < aircraft.wall_x(q.y, q.z) - aircraft.INSIDE_DRAWN - aircraft.SKIN_THICK
                   for q in (line[k] + s, line[k] - s))
    # Where the rib's width does not fit inside the wall it stands in from the cheek until it does
    # (#76): by the corner post its outer edge stood through the skin, which is smooth there now
    # and no longer hid it.
    for k in range(len(line)):
        for _ in range(12):
            if fits(k):
                break
            line[k] = line[k] + Vector((0.001, 0.0, 0.0))  # the port side: inboard is +x
    rivets, walked = [(line[0] + normals[0] * RIB[1], normals[0])], 0.0
    for k in range(1, len(line)):
        walked += (line[k] - line[k - 1]).length
        if walked >= RIB_PITCH:
            rivets.append((line[k] + normals[k] * RIB[1], normals[k]))
            walked = 0.0
    top = len(grid) - 1
    for i in range(2, CHEEK_N - 2, 2):  # the top edge and the foot
        rivets.append((inset(top, i, (top - 1, i)), normal_at(top, i)))
        rivets.append((inset(0, i, (1, i)), normal_at(0, i)))
    for r in range(1, top, 3):  # up the aft edge
        rivets.append((inset(r, 0, (r, 1)), normal_at(r, 0)))
    rbm = bmesh.new()
    for flip in (lambda v: v, mirror):
        strip(rbm, [flip(p) for p in line], [flip(n) for n in normals], RIB[0], RIB[1])
        for p, n in rivets:
            fast.rivet(flip(p), flip(n))
    me = bpy.data.meshes.new('panel cheek ribs')
    rbm.to_mesh(me)
    rbm.free()
    deck.add(edged(mesh_object('panel cheek ribs', me, deck.coll, deck.mats['grey_paint']), RIB[1]))


def strip(bm, line, normals, width, thick):
    """A flat strip, width across and thick, lying along the line of points on the surface whose
    normals are given, closed at its ends."""
    rings, faces = [], []
    for k, (p, n) in enumerate(zip(line, normals)):
        t = (line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]).normalized()
        s = t.cross(n).normalized()
        rings.append([bm.verts.new(p + s * a + n * b) for a, b in
                      ((-width / 2, 0), (width / 2, 0), (width / 2, thick), (-width / 2, thick))])
    for a, b in zip(rings, rings[1:]):
        faces += [bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i])) for i in range(4)]
    faces += [bm.faces.new(rings[0][::-1]), bm.faces.new(rings[-1])]
    bmesh.ops.recalc_face_normals(bm, faces=faces)


def placards(deck):
    """The plate and the panel's placards: thin plates on the board, each printed with its image,
    which reads left to right and upright, at its true aspect ('print' UVs: u along its width,
    v up)."""
    folder = faces_dir(deck)
    plain = bpy.data.materials.get('placard plain')
    if plain is None:
        plain = bpy.data.materials.new('placard plain')
        plain.diffuse_color = (0.03, 0.03, 0.03, 1)
        bsdf = plain.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (0.03, 0.03, 0.03, 1)
        bsdf.inputs['Roughness'].default_value = 0.45
    missing, out = [], []
    t = 0.0008
    for p in panel_placards():
        mat = printed(p['id'], folder)
        if mat is None:
            missing.append(p['id'])
            mat = plain
        c = PANEL_UV(p['u'], p['v'])
        w, h = p['w'], p['h']
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new('print')
        corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
        back = [bm.verts.new((c.x + x, PANEL_Y, c.z + z)) for x, z in corners]
        front = [bm.verts.new((c.x + x, PANEL_Y - t, c.z + z)) for x, z in corners]
        faces = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
        faces += [bm.faces.new((front[k], back[k], back[(k + 1) % 4], front[(k + 1) % 4])) for k in range(4)]
        for f in faces:
            for loop in f.loops:
                co = loop.vert.co
                loop[uv].uv = ((co.x - c.x) / w + 0.5, (co.z - c.z) / h + 0.5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        name = 'panel plate' if p['id'] == 'plate' else f'panel placard {p["id"].replace("_", " ")}'
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = deck.add(edged(mesh_object(name, me, deck.coll, mat), t))
        o.modifiers['edges'].width = 0.0002
        out.append(o)
        if p['id'] == 'plate':  # the plate is screwed on at its ends
            for s in (-1, 1):
                deck.fast.rivet((c.x + s * (w / 2 - 0.006), PANEL_Y - t, c.z), AFT, 0.004)
    if missing:
        print(f'panel: no image for {", ".join(missing)} in {folder}: left plain')
    return out


def primers(deck):
    """The three primers' black knobs below the centre: each a knob on a steel shaft, through a
    hex nut on the board."""
    bm = bmesh.new()
    for u, v in PRIMERS:
        c = PANEL_UV(u, v)
        lathe(bm, [(0.008, 0.0), (0.008, 0.004)], c, AFT, 1, n=6)  # the nut
        lathe(bm, [(0.003, 0.003), (0.003, 0.016)], c, AFT, 1, n=16)  # the shaft
        lathe(bm, [(0.0035, 0.014), (0.010, 0.016), (0.0105, 0.020), (0.0105, 0.028), (0.0095, 0.031),
                   (0.006, 0.0325), (0.001, 0.033)], c, AFT, 0, n=32)  # the knob, rounded at its end
    me = bpy.data.meshes.new('primers')
    bm.to_mesh(me)
    bm.free()
    o = mesh_object('primers', me, deck.coll, deck.mats['black_paint'])
    o.data.materials.append(deck.mats['steel'])
    return deck.add(o)


def lamps(deck):
    """Four small hooded lamps on the board, each a round body standing out from a flange, tipped
    down, under a hood open below, with its reflector inside."""
    bm = bmesh.new()
    tilt = Matrix.Rotation(math.radians(-35), 3, 'X')  # aft and down
    axis = tilt @ AFT
    for u, v in LAMPS:
        c = PANEL_UV(u, v)
        lathe(bm, [(0.004, 0.0), (0.011, 0.0), (0.011, 0.002), (0.004, 0.003)], c, AFT, 0, n=24)  # flange
        base = c + AFT * 0.002
        lathe(bm, [(0.007, 0.0), (0.007, 0.016)], base, axis, 0, n=24)  # body
        lathe(bm, [(0.0055, 0.0150), (0.0055, 0.0162)], base, axis, 1, n=24)  # reflector
        # the hood: the upper part of a tube beyond the body, over the lamp's mouth
        up = (Vector((0, 0, 1)) - axis * axis.z).normalized()
        side = up.cross(axis)
        arc = [math.radians(a) for a in range(-20, 201, 20)]  # its middle, 90 degrees, on top

        def ring(r, t):
            return [bm.verts.new(base + axis * t + (side * math.cos(a) + up * math.sin(a)) * r) for a in arc]

        rings = [ring(0.0085, 0.004), ring(0.0085, 0.026)]
        inner = [ring(0.0075, 0.004), ring(0.0075, 0.026)]
        m = len(arc)
        faces = []
        for k in range(m - 1):
            faces.append(bm.faces.new((rings[0][k], rings[0][k + 1], rings[1][k + 1], rings[1][k])))
            faces.append(bm.faces.new((inner[1][k], inner[1][k + 1], inner[0][k + 1], inner[0][k])))
            faces.append(bm.faces.new((rings[1][k], rings[1][k + 1], inner[1][k + 1], inner[1][k])))
            faces.append(bm.faces.new((inner[0][k], inner[0][k + 1], rings[0][k + 1], rings[0][k])))
        for a in (0, m - 1):
            faces.append(bm.faces.new((rings[0][a], rings[1][a], inner[1][a], inner[0][a])))
        for f in faces:
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('panel lights')
    bm.to_mesh(me)
    bm.free()
    o = mesh_object('panel lights', me, deck.coll, deck.mats['black_paint'])
    o.data.materials.append(deck.mats['polished'])
    return deck.add(o)


def build(deck):
    check_holes(*board(deck, worn(deck.mats['black_paint'])))
    board_screws(deck.fast)
    hood(deck, deck.fast)
    placards(deck)
    primers(deck)
    lamps(deck)
