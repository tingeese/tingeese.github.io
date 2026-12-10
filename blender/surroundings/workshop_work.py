"""The work going on in the workshop (#82), placed by what the cameras see. The fuselage hides the
benches from D, which sees the floor: a band of it beyond the nose and a strip under the near wing.
So the near things (the toolbox, the rivet crate, the drip tray and the oil can) are low, under the
fuselage in D's frame, and the tall ones (the trestles with a fairing on them, the wheeled stand) are beyond the
nose. An air hose and a lead lamp's cable cross the floor between them, with chalk marks, offcuts and
swarf. On the far wall, left of the nose, are the parts rack under its sign, the rib templates and
the notice board. Overhead, for C too, are the lamps' conduits and a line shaft with its belts.

Nothing meets the aircraft or the engines' way down to their mounts: check.clear_of_aircraft()
holds it to that on every build. The lettering is approved (Robert, 2026-12-10).
"""

import math

import bmesh
from mathutils import Matrix, Vector

import aircraft

from . import common

FLAT = 0.006  # metres: how far the chalk lies above the floor, whose relief rises 4 mm


def cord(name, pts, radius, coll, mat, step=0.06, sides=8):
    """A hose, cable or wire through pts, curving smoothly from each to the next (a Catmull-Rom
    spline), as one swept tube."""
    pts = [Vector(p) for p in pts]
    ends = [2 * pts[0] - pts[1]] + pts + [2 * pts[-1] - pts[-2]]
    path = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        n = max(1, round((c - b).length / step))
        for i in range(n):
            t = i / n
            path.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                               + (3 * b - a - 3 * c + d) * t ** 3))
    path.append(pts[-1])
    bm = bmesh.new()
    rows = []
    for i, p in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        side = along.cross(Vector((0, 0, 1)) if abs(along.z) < 0.9 else Vector((1, 0, 0))).normalized()
        up = side.cross(along)
        rows.append([bm.verts.new(p + radius * (side * math.cos(a) + up * math.sin(a)))
                     for a in (math.tau * k / sides for k in range(sides))])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k])).smooth = True
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return common._object(name, bm, coll, mat)


def arc(name, radius, a0, a1, y0, y1, thick, coll, mat, steps=20, crimp=0.0):
    """A sheet rolled about the Y axis from angle a0 to a1 (0 along X, a quarter turn up), y0 to y1
    long; crimp corrugates it, that deep, along Y."""
    bm = bmesh.new()
    rows = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        r = radius + (crimp if i % 2 else 0.0)
        out = Vector((math.cos(t), 0, math.sin(t)))
        rows.append([bm.verts.new(out * q + Vector((0, y, 0)))
                     for q, y in ((r, y0), (r, y1), (r - thick, y1), (r - thick, y0))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return common._object(name, bm, coll, mat)


def plate_shape(name, outline, thick, coll, mat):
    """A flat piece cut to outline [(y, z)], thick along X, about the origin."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((0, y, z)) for y, z in outline])
    got = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(thick, 0, 0), verts=[v for v in got['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return common._object(name, bm, coll, mat)


def toolbox(c, m, rng):
    """An open steel toolbox, its lid back and its tray full, and the tools in use beside it."""
    w, d, h, t = 0.58, 0.26, 0.2, 0.006
    shell = [aircraft.box('shell', (w, d, t), (0, 0, t / 2), c, m['toolbox'])]
    for y in (-d / 2, d / 2):
        shell.append(aircraft.box('shell', (w, t, h), (0, y, h / 2), c, m['toolbox']))
    for x in (-w / 2, w / 2):
        shell.append(aircraft.box('shell', (t, d, h), (x, 0, h / 2), c, m['toolbox']))
    shell.append(common.beam('lid', (0, d / 2, h), (0, d / 2 + 0.08, h + 0.25), w, t, c, m['toolbox'], up=Vector((0, 1, 0))))
    out = [common.join('shop toolbox', shell), aircraft.box('shop toolbox tray', (w - 0.03, d - 0.03, 0.01), (0, 0, 0.13), c, m['iron'])]
    for i in range(9):
        y = -d / 2 + 0.03 + 0.2 * i / 8
        x = rng.uniform(-0.08, 0.08)
        half = rng.uniform(0.08, 0.16)
        out.append(common.tube('shop toolbox tool', (x - half, y, 0.15), (x + 0.02, y + rng.uniform(-0.01, 0.01), 0.15), 0.006, c, m['bright']))
        out.append(common.tube('shop toolbox tool', (x + 0.02, y, 0.152), (x + half, y, 0.155), 0.013, c, m['handle'] if i % 3 else m['red']))
    # A hammer and a spanner on the floor in front.
    out.append(common.tube('shop toolbox hammer', (-0.1, -0.36, 0.02), (0.22, -0.3, 0.02), 0.014, c, m['handle']))
    out.append(common.tube('shop toolbox hammer', (-0.115, -0.31, 0.022), (-0.085, -0.42, 0.022), 0.02, c, m['bright']))
    out.append(common.beam('shop toolbox spanner', (0.3, -0.2, 0.006), (0.52, -0.33, 0.006), 0.026, 0.008, c, m['bright']))
    return out


def rivet_crate(c, m, rng):
    """A slatted crate of rivets, open, its lid leant on its side, its lettering on the long face (-Y)."""
    w, d, h, t = 0.86, 0.46, 0.4, 0.018
    out = []
    boards = [aircraft.box('board', (w, d, t), (0, 0, t / 2), c, m['crate'])]
    for k in range(3):
        z = t + (h - t) * (k + 0.5) / 3
        tall = (h - t) / 3 - 0.005
        for y in (-d / 2, d / 2):
            boards.append(aircraft.box('board', (w, t, tall), (0, y, z), c, m['crate']))
        for x in (-w / 2 + t / 2, w / 2 - t / 2):
            boards.append(aircraft.box('board', (t, d - t, tall), (x, 0, z), c, m['crate']))
    for x in (-w / 2 - t / 2, w / 2 + t / 2):
        for y in (-d / 2 + 0.03, d / 2 - 0.03):
            boards.append(aircraft.box('board', (t, 0.06, h), (x, y, h / 2), c, m['crate']))
    out.append(common.join('shop rivet crate', boards))
    for i in range(4):
        x = -w / 2 + 0.1 + i * (w - 0.1) / 4
        out.append(common.beam('shop rivet crate lid', (x + 0.04, d / 2 + 0.2, 0.004), (x + 0.04, d / 2 + 0.035, 0.46), 0.18, t, c, m['crate'],
                               up=Vector((0, 1, 0))))
    out.append(aircraft.box('shop rivet crate fill', (w - 2 * t, d - 2 * t, 0.02), (0, 0, h - 0.1), c, m['bright']))
    out.append(scatter('shop rivet crate rivets', rng, 900, lambda: Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.2, 0.2), h - 0.085 + rng.uniform(0, 0.025))),
                       (0.007, 0.011), c, m['bright']))
    p = common.plate('rivet_crate')
    y, z = -d / 2 - t / 2 - 0.0015, h / 2
    out.append(common.quad('shop rivet crate lettering',
                           [(-p['w'] / 2, y, z - p['h'] / 2), (p['w'] / 2, y, z - p['h'] / 2),
                            (p['w'] / 2, y, z + p['h'] / 2), (-p['w'] / 2, y, z + p['h'] / 2)], c, m['crate lettering']))
    return out


def scatter(name, rng, n, where, size, coll, mat, flat=1.0):
    """n small rough pieces as one object, at where() each, of size (least, most) metres, flattened
    to flat of their width."""
    bm = bmesh.new()
    for _ in range(n):
        s = rng.uniform(*size)
        turn = Matrix.Rotation(rng.uniform(0, math.tau), 4, 'Z') @ Matrix.Rotation(rng.uniform(-0.3, 0.3) * flat, 4, 'X')
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(where()) @ turn
                              @ Matrix.Diagonal((s, s * rng.uniform(0.4, 1.0), s * flat, 1.0)))
    return common._object(name, bm, coll, mat)


def swarf(name, rng, n, where, coll, mat):
    """n curls of turned and drilled aluminium as one object: ribbons coiled tight, up to 3 cm long,
    each bent its own way and opening out towards one end. Longer, straight and loosely coiled, they
    look like writing on the floor from D."""
    bm = bmesh.new()
    for _ in range(n):
        at, turn = where(), Matrix.Rotation(rng.uniform(0, math.tau), 3, 'Z')
        r0, r1 = rng.uniform(0.002, 0.004), rng.uniform(0.003, 0.008)
        turns, wide = rng.uniform(0.7, 3.5), rng.uniform(0.002, 0.005)
        long, bend = turns * wide * rng.uniform(0.9, 1.6), rng.uniform(-2.2, 2.2)
        rows, steps = [], max(6, round(turns * 10))
        spine = Vector((0, 0, 0))
        for i in range(steps + 1):
            t = i / steps
            way = Vector((math.cos(bend * t), math.sin(bend * t), 0))
            a, r = math.tau * turns * t, r0 + (r1 - r0) * t
            p = spine + Vector((-way.y, way.x, 0)) * r * math.cos(a) + Vector((0, 0, r + r * math.sin(a)))
            rows.append([bm.verts.new(at + turn @ (p + way * d)) for d in (0.0, wide)])
            spine += way * long / steps
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0])).smooth = True
    return common._object(name, bm, coll, mat)


def drip_tray(c, m):
    """A shallow steel tray with used oil in it."""
    w, d, h = 0.62, 0.46, 0.06
    sides = [aircraft.box('tray', (w, d, 0.004), (0, 0, 0.004), c, m['tray'])]
    sides += [aircraft.box('tray', (w, 0.006, h), (0, y, h / 2), c, m['tray']) for y in (-d / 2, d / 2)]
    sides += [aircraft.box('tray', (0.006, d, h), (x, 0, h / 2), c, m['tray']) for x in (-w / 2, w / 2)]
    return [common.join('shop drip tray', sides), aircraft.box('shop drip tray oil', (w - 0.01, d - 0.01, 0.002), (0, 0, 0.022), c, m['oil'])]


def oil_can(c, m):
    """A two-gallon oil can with a long spout and a hooped handle. It has no lettering."""
    return [common.cylinder('shop oil can', (0, 0, 0), 0.11, 0.24, c, m['can'], segments=32),
            common.cone('shop oil can shoulder', (0, 0, 0.31), 0.03, 0.11, 0.07, c, m['can'], segments=32),
            common.tube('shop oil can spout', (0.07, 0, 0.2), (0.25, 0, 0.4), 0.012, c, m['can']),
            cord('shop oil can handle', [(-0.1, 0, 0.06), (-0.18, 0, 0.14), (-0.15, 0, 0.27), (-0.03, 0, 0.31)], 0.007, c, m['iron'])]


def trestles(c, m, rng):
    """Two trestles with planks across, and on them a corrugated fairing being fitted to its formers."""
    out = []
    top = 0.72
    for y in (-0.85, 0.85):
        legs = [common.beam('leg', (x * 2.0, y + dy, 0.0175), (x, y, top - 0.04), 0.05, 0.08, c, m['bench'])
                for x in (-0.22, 0.22) for dy in (-0.2, 0.2)]
        legs.append(aircraft.box('head', (0.8, 0.09, 0.1), (0, y, top - 0.05), c, m['bench']))
        legs.append(aircraft.box('tie', (0.72, 0.03, 0.08), (0, y, 0.28), c, m['bench']))
        out.append(common.join('shop trestle', legs))
    for i, x in enumerate((-0.25, 0.0, 0.25)):
        out.append(aircraft.box('shop trestle plank', (0.235, 2.5 + 0.1 * (i % 2), 0.04), (x, 0.05 * i, top + 0.02), c, m['bench']))
    z = top + 0.04
    fairing = arc('shop trestle fairing', 0.33, 0.12, math.pi - 0.12, -0.75, 0.55, 0.002, c, m['alclad'], steps=44, crimp=0.008)
    formers = [arc('shop trestle former', 0.325, 0.06, math.pi - 0.06, y, y + 0.02, 0.05, c, m['alclad'], steps=24) for y in (-0.72, -0.1, 0.5, 0.72)]
    for o in [fairing] + formers:
        o.data.transform(Matrix.Translation((0, 0, z - 0.02)))
    out += [fairing] + formers
    # Spring clips along the fairing's edge, and a mallet and the snips at the free end.
    for y in (-0.6, -0.3, 0.0, 0.3):
        out.append(aircraft.box('shop trestle clip', (0.03, 0.02, 0.06), (-0.335, y, z + 0.05), c, m['red']))
    out.append(common.tube('shop trestle mallet', (0.1, 0.95, z + 0.035), (-0.2, 1.08, z + 0.02), 0.013, c, m['handle']))
    out.append(common.tube('shop trestle mallet', (0.07, 0.9, z + 0.04), (0.13, 1.02, z + 0.04), 0.038, c, m['handle']))
    out.append(common.beam('shop trestle snips', (-0.3, 0.85, z + 0.01), (-0.15, 1.1, z + 0.01), 0.03, 0.012, c, m['iron']))
    return out


def stand(c, m):
    """A wheeled work stand: a platform 1.3 m up in a frame of steel tube, with a rail and steps."""
    out = []
    tubes = []
    w, d, deck, rail = 1.1, 0.75, 1.3, 2.15
    posts = [(x, y) for x in (-w / 2, w / 2) for y in (-d / 2, d / 2)]
    for x, y in posts:
        tubes.append(common.tube('t', (x, y, 0.16), (x, y, rail if y > 0 or x > 0 else deck), 0.02, c, m['stand']))
        out.append(common.ring('shop stand castor', (x, y, 0.08), (1, 0, 0), 0.055, 0.025, c, m['rubber'], segments=20))
        out.append(aircraft.box('shop stand fork', (0.07, 0.03, 0.1), (x, y, 0.13), c, m['iron']))
    for z in (0.3, deck - 0.04):
        for y in (-d / 2, d / 2):
            tubes.append(common.tube('t', (-w / 2, y, z), (w / 2, y, z), 0.016, c, m['stand']))
        for x in (-w / 2, w / 2):
            tubes.append(common.tube('t', (x, -d / 2, z), (x, d / 2, z), 0.016, c, m['stand']))
    for y in (-d / 2, d / 2):
        tubes.append(common.tube('t', (-w / 2, y, 0.3), (w / 2, y, deck - 0.04), 0.012, c, m['stand']))
    for z in (rail, (deck + rail) / 2):
        tubes.append(common.tube('t', (-w / 2, d / 2, z), (w / 2, d / 2, z), 0.018, c, m['stand']))
        tubes.append(common.tube('t', (w / 2, -d / 2, z), (w / 2, d / 2, z), 0.018, c, m['stand']))
    for y in (-0.25, 0.25):  # the steps' two strings, up the -X end
        tubes.append(common.tube('t', (-w / 2 - 0.55, y, 0.02), (-w / 2, y, deck), 0.018, c, m['stand']))
    out.append(common.join('shop stand frame', tubes))
    for i in range(1, 5):
        t = i / 5
        out.append(aircraft.box('shop stand step', (0.16, 0.5, 0.025), (-w / 2 - 0.55 * (1 - t), 0, deck * t), c, m['bench']))
    for i in range(5):
        out.append(aircraft.box('shop stand deck', (w, d / 5 - 0.008, 0.03), (0, -d / 2 + d * (i + 0.5) / 5, deck), c, m['bench']))
    return out


def lead_lamp(c, m):
    """A caged inspection lamp lying on the floor, lit, along X."""
    out = [common.tube('shop lead lamp handle', (-0.2, 0, 0.045), (-0.04, 0, 0.05), 0.02, c, m['rubber']),
           common.sphere('shop lead lamp bulb', (0.03, 0, 0.055), 0.028, c, m['lead bulb'])]
    for k in range(6):
        a = math.tau * k / 6
        y, z = 0.045 * math.cos(a), 0.045 * math.sin(a)
        out.append(common.pipe('shop lead lamp cage', [(-0.04, y * 0.5, 0.055 + z * 0.5), (0.0, y, 0.055 + z), (0.07, y, 0.055 + z), (0.11, 0, 0.055)],
                               0.0025, c, m['iron'], segments=6))
    for o in out:
        o.data.transform(Matrix.Translation((0, 0, -0.0125)))  # it lies on its cage
    return out


def far_wall(c, m, rng, half_w, window):
    """What D sees on the starboard wall left of the nose: the parts rack under the window at window
    (its centre, y) with its sign over it, rib templates on the pier aft of it and the notice board
    on the pier forward."""
    out = []
    x = half_w - 0.45
    w, d, h = 3.0, 0.5, 1.9
    frame = [aircraft.box('post', (0.07, 0.07, h), (x + dx, window + dy, h / 2), c, m['bench'])
             for dx in (-d / 2, d / 2) for dy in (-w / 2, 0.0, w / 2)]
    for k in range(5):
        frame.append(aircraft.box('shelf', (d, w, 0.03), (x, window, 0.12 + k * 0.43), c, m['bench']))
    out.append(common.join('shop rack', frame))
    for k in range(4):  # on each shelf: tins, boxes of parts, rolls of sheet and tube
        z = 0.135 + k * 0.43
        y = window - w / 2 + 0.12
        while y < window + w / 2 - 0.3:
            kind = rng.random()
            size = rng.uniform(0.16, 0.34)
            mat = m[rng.choice(('crate', 'machine', 'drum', 'red', 'tray', 'alclad'))]
            tall = rng.uniform(0.14, 0.33)
            if kind < 0.6:
                out.append(aircraft.box('shop rack box', (rng.uniform(0.25, 0.42), size, tall), (x, y + size / 2, z + tall / 2), c, mat))
            else:
                out.append(common.cylinder('shop rack tin', (x - rng.uniform(0, 0.1), y + size / 2, z), size / 2, tall, c, mat))
            y += size + rng.uniform(0.02, 0.12)
    p = common.plate('tool_stores')
    out.append(wall_sign('shop tool stores sign', half_w - 0.003, window + 0.25, 5.25, p, c, m['sign lettering']))
    # Wing-rib templates in plywood, hung on the pier aft of the window, nose up.
    pier = window - 2.2
    for i, (dy, size) in enumerate(((-0.14, 1.0), (0.1, 0.9))):
        line = [(0.0, -1.25), (0.05, -0.6), (0.14, 0.2), (0.19, 0.75), (0.16, 1.05), (0.06, 1.22), (-0.03, 1.2),
                (-0.08, 1.0), (-0.07, 0.3), (-0.03, -0.6)]
        o = plate_shape('shop rib template', [(a * size, b * size) for a, b in line], 0.012, c, m['ply'])
        o.data.transform(Matrix.Translation((half_w - 0.23 - 0.03 * i, pier + dy, 3.2)) @ Matrix.Rotation(0.03 * (1 - 2 * i), 4, 'X'))
        out.append(o)
    # The notice board, on the pier forward of it.
    pier = window + 2.2
    bx = half_w - 0.22
    out.append(aircraft.box('shop notice board', (0.03, 1.5, 1.15), (bx, pier, 2.0), c, m['board']))
    for dy in (-0.77, 0.77):
        out.append(aircraft.box('shop notice board frame', (0.05, 0.05, 1.25), (bx, pier + dy, 2.0), c, m['bench']))
    for dz in (-0.6, 0.6):
        out.append(aircraft.box('shop notice board frame', (0.05, 1.59, 0.05), (bx, pier, 2.0 + dz), c, m['bench']))
    p = common.plate('shop_notices')
    out.append(wall_sign('shop notices heading', bx - 0.018, pier, 2.44, p, c, m['notice lettering']))
    for dy, dz, w, h in ((-0.55, -0.02, 0.21, 0.3), (-0.25, 0.04, 0.21, 0.3), (0.06, -0.05, 0.3, 0.21), (0.42, 0.02, 0.21, 0.33),
                         (-0.45, -0.36, 0.3, 0.2), (0.0, -0.37, 0.21, 0.28), (0.4, -0.38, 0.28, 0.2)):
        o = aircraft.box('shop notice', (0.002, w, h), (0, 0, 0), c, m['paper'])
        o.data.transform(Matrix.Translation((bx - 0.018, pier + dy, 2.0 + dz)) @ Matrix.Rotation(rng.uniform(-0.05, 0.05), 4, 'X'))
        out.append(o)
    return out


def wall_sign(name, x, y, z, p, c, mat):
    """Lettering p on a face that looks to port (-X), about (x, y, z): read from the shop, where +Y is
    on the left."""
    w, h = p['w'] / 2, p['h'] / 2
    return common.quad(name, [(x, y + w, z - h), (x, y - w, z - h), (x, y - w, z + h), (x, y + w, z + h)], c, mat)


def chalk(c, m):
    """Setting-out marks on the floor: the aircraft's centreline run out ahead of the nose, station
    lines across it, one with its number, which reads from D, and ticks where the trestles go."""
    def line(a, b, w=0.014):
        a, b = Vector((*a, FLAT)), Vector((*b, FLAT))
        side = (b - a).cross(Vector((0, 0, 1))).normalized() * w / 2
        return common.quad('shop chalk line', [a - side, b - side, b + side, a + side], c, m['chalk'])
    out = [line((0.0, 2.6), (0.0, 9.5)), line((-1.5, 4.1), (1.3, 4.1)), line((-0.5, 6.1), (0.5, 6.1)), line((-2.6, 2.9), (-1.2, 2.9))]
    p = common.plate('chalk_station')
    x, y, w, h = -1.0, 3.6, p['w'] / 2, p['h'] / 2
    out.append(common.quad('shop chalk station', [(x - h, y + w, FLAT), (x - h, y - w, FLAT), (x + h, y - w, FLAT), (x + h, y + w, FLAT)],
                           c, m['chalk lettering']))
    return out


def overhead(c, m, y0, y1, teeth, eave, girder, lamp_x):
    """The lamps' conduits along the trusses, with a box over each lamp, and the line shafts: one
    along the starboard side, over the benches, and one across the shop forward, which C sees."""
    out = []
    p = (y1 - y0) / teeth
    z = eave - 0.1
    for x in lamp_x:
        side = -math.copysign(1, x)  # on the truss's inner face, which C sees
        for k in range(teeth):
            a, b = y0 + p * k, y0 + p * (k + 1)
            out.append(common.tube('shop conduit', (x + side * 0.07, a, z), (x + side * 0.07, b, z), 0.014, c, m['iron']))
            out.append(aircraft.box('shop conduit box', (0.12, 0.12, 0.07), (x + side * 0.03, (a + b) / 2, z), c, m['iron']))
            for t in (0.2, 0.8):
                out.append(aircraft.box('shop conduit clip', (0.05, 0.02, 0.04), (x + side * 0.06, a + p * t, z + 0.01), c, m['iron']))
    up = Vector((0, 0, 1))

    def shaft(a, b, across, hangers, drop, pulleys):
        """A shaft from a to b, hung by drop from the steel over each of hangers (how far along), with
        a pulley at each of pulleys (how far along, radius, width, belted). A belted one drives a grinder."""
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        out.append(common.tube('shop line shaft', a, b, 0.035, c, m['iron']))
        for s in hangers:
            q = a + axis * s
            for side in (-1, 1):
                out.append(common.beam('shop shaft hanger', q + across * 0.16 * side + up * drop, q + across * 0.03 * side, 0.05, 0.03, c,
                                       m['machine'], up=axis))
            out.append(common.tube('shop shaft bearing', q - axis * 0.07, q + axis * 0.07, 0.065, c, m['machine']))
        for s, r, w, belted in pulleys:
            q = a + axis * s
            out.append(common.ring('shop pulley rim', q, axis, r - 0.02, 0.02, c, m['machine'], segments=40))
            for k in range(3):
                spoke = (across * math.cos(math.pi * k / 3) + up * math.sin(math.pi * k / 3)) * (r - 0.01)
                out.append(common.beam('shop pulley spoke', q - spoke, q + spoke, 0.03, 0.02, c, m['machine'], up=axis))
            out.append(band('shop pulley face', q, axis, across, r, w, c, m['machine']))
            if belted:
                foot = Vector((q.x, q.y, GRINDER_AXLE))
                for side in (-1, 1):
                    out.append(common.beam('shop belt', q + across * (r + 0.004) * side, foot + across * 0.084 * side, w * 0.75, 0.006, c,
                                           m['belt'], up=across))
                grinder(out, foot, axis, across, w, c, m)

    # Along the starboard benches, under the girders, below the sign in D's view.
    z = eave - girder - 0.95
    shaft((19.4, y0 + 1.0, z), (19.4, y0 + 12.7, z), Vector((1, 0, 0)), (p - 1.0,), 0.95, ((3.0, 0.2, 0.12, False),))
    shaft((19.4, y0 + 15.0, z), (19.4, y0 + 26.7, z), Vector((1, 0, 0)), (2 * p - 15.0, 3 * p - 15.0), 0.95,
          ((8.2, 0.26, 0.13, False), (9.9, 0.2, 0.12, True)))
    # Across the shop under the trusses, where C sees it through the windscreen, against the north lights,
    # between two of their bars.
    y, z = 12.0, eave - 0.62
    for x0, pulleys in ((-11.9, ((6.2, 0.2, 0.12, False), (9.6, 0.28, 0.14, False))),
                        (0.1, ((2.2, 0.2, 0.12, False), (5.6, 0.28, 0.14, False), (9.4, 0.2, 0.12, True)))):
        shaft((x0, y, z), (x0 + 11.8, y, z), Vector((0, 1, 0)), tuple(s - x0 for s in lamp_x if x0 < s < x0 + 11.8), 0.62, pulleys)
    return out


GRINDER_AXLE = 1.02  # metres: the height of a pedestal grinder's axle


def grinder(out, at, axis, across, w, c, m):
    """A pedestal grinder under its belt, its axle through at along axis, the belt's pulley in the
    middle and a wheel at each end. Adds it to out."""
    for side in (-1, 1):
        post = at + axis * (w / 2 + 0.05) * side
        out.append(common.beam('shop grinder post', (post.x, post.y, 0.04), post + Vector((0, 0, 0.05)), 0.07, 0.16, c, m['machine'], up=across))
        out.append(common.tube('shop grinder wheel', at + axis * 0.24 * side, at + axis * 0.28 * side, 0.13, c, m['concrete plinth'], segments=32))
    long = [abs(v) * 0.5 + 0.3 for v in axis]
    out.append(aircraft.box('shop grinder foot', (long[0], long[1], 0.05), (at.x, at.y, 0.025), c, m['machine']))
    out.append(common.tube('shop grinder axle', at - axis * 0.3, at + axis * 0.3, 0.014, c, m['bright']))
    out.append(common.tube('shop grinder pulley', at - axis * w / 2, at + axis * w / 2, 0.08, c, m['machine'], segments=32))


def band(name, at, axis, across, radius, w, coll, mat, steps=40):
    """A pulley's rim: a thin band w wide of radius about axis through at."""
    bm = bmesh.new()
    rows = []
    for k in range(steps):
        a = math.tau * k / steps
        out = across * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)
        rows.append([bm.verts.new(at + out * r + axis * s) for r, s in
                     ((radius, -w / 2), (radius, w / 2), (radius - 0.012, w / 2), (radius - 0.012, -w / 2))])
    for a, b in zip(rows, rows[1:] + rows[:1]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return common._object(name, bm, coll, mat)


def materials():
    return {
        'bright': common.paint('workshop bright steel', (0.62, 0.62, 0.61), rough=0.32, metallic=1.0),
        'offcut': common.paint('workshop offcuts', (0.50, 0.51, 0.52), rough=0.5, metallic=1.0),
        'lead bulb': common.lamp_glow('workshop lead lamp bulb', watts=9.0),
        'tray': common.paint('workshop tray', (0.33, 0.34, 0.34), rough=0.45, metallic=0.6),
        'oil': common.paint('workshop used oil', (0.035, 0.028, 0.02), rough=0.08),
        'can': common.paint('workshop oil can', (0.20, 0.30, 0.27), rough=0.4, wear=0.5),
        'stand': common.paint('workshop stand', (0.60, 0.44, 0.15), rough=0.5, wear=0.6),
        'rubber': common.paint('workshop rubber', (0.09, 0.085, 0.08), rough=0.75),
        'hose': common.paint('workshop air hose', (0.30, 0.12, 0.09), rough=0.7),
        'belt': common.paint('workshop belting', (0.30, 0.20, 0.12), rough=0.7),
        'ply': common.timber('workshop plywood', (0.62, 0.47, 0.29), grain='Z'),
        'board': common.paint('workshop notice board', (0.17, 0.24, 0.19), rough=0.8),
        'paper': common.paint('workshop notices', (0.80, 0.76, 0.65), rough=0.8),
        'chalk': chalk_material(),
        'crate lettering': common.lettering('workshop crate lettering', 'rivet_crate', wear=0.3),
        'sign lettering': common.lettering('workshop sign lettering', 'tool_stores', wear=0.5),
        'notice lettering': common.lettering('workshop notice lettering', 'shop_notices', wear=0.2),
        'chalk lettering': common.lettering('workshop chalk lettering', 'chalk_station', wear=0.9),
    }


def chalk_material():
    """Chalk dragged over concrete: it takes on the high grains and is scuffed away in places."""
    n = common.Nodes('workshop chalk')
    p = n.coords('Object')
    cover = n.math('MULTIPLY', n.ramp(n.noise(p, 160.0, 3.0, 0.6), 0.38, 0.55), n.ramp(n.noise(p, 2.2, 4.0, 0.6), 0.3, 0.5))
    mix = n.new('ShaderNodeMixShader')
    n.link(n.math('MULTIPLY', cover, 0.85), mix.inputs['Fac'])
    n.link(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    n.link(n.principled(common.lin((0.88, 0.87, 0.83)), 0.95).outputs[0], mix.inputs[2])
    return n.finish(mix)


def build(place, m, rng, half_w, y0, y1, teeth, eave, girder, lamp_x, window):
    """Builds it all in place. m: the workshop's materials, to which this module's are added; the rest
    is the building's measures (workshop.py) and window, the centre of the window the rack is under."""
    c = place.coll
    m = {**m, **materials()}

    def at(objs, where, aim):
        """objs, whose front is -Y, put down at where with their front turned to aim, degrees from -Y."""
        return common.moved(objs, (*where, 0.0), math.radians(aim))
    at(toolbox(c, m, rng), (-1.75, -0.75), -62)
    at(rivet_crate(c, m, rng), (-1.95, -2.0), -116)
    at(drip_tray(c, m), (-2.2, 0.35), 12)
    at(oil_can(c, m), (-2.55, -0.3), 150)
    at(trestles(c, m, rng), (3.6, 5.75), 24)
    at(stand(c, m), (9.4, 6.9), 65)
    at(lead_lamp(c, m), (-1.45, 2.95), 200)
    far_wall(c, m, rng, half_w, window)
    chalk(c, m)
    overhead(c, m, y0, y1, teeth, eave, girder, lamp_x)
    # The air hose, from the wall to the toolbox, and the lead lamp's cable, each in lengths under check.LARGE.
    r = 0.013
    hose = [(20.8, 8.9), (17.0, 8.6), (13.5, 7.2), (11.2, 5.2)], [(11.2, 5.2), (8.6, 4.3), (6.6, 4.9), (5.0, 4.2), (4.2, 3.1), (2.2, 3.5), (1.0, 2.9)], \
        [(1.0, 2.9), (0.2, 1.9), (0.5, 0.7), (-0.4, -0.2), (-0.2, -1.0), (-0.9, -1.35), (-1.35, -1.05), (-1.1, -0.6), (-0.75, -0.95), (-1.2, -1.45), (-1.75, -1.3)]
    for pts in hose:
        cord('shop air hose', [(x, y, r) for x, y in pts], r, c, m['hose'])
    r = 0.006
    cable = [(19.5, 9.3), (14.0, 8.1), (9.0, 8.2)], [(9.0, 8.2), (6.2, 7.5), (4.7, 6.9), (2.5, 4.6), (1.4, 4.7), (0.5, 4.0), (-0.3, 4.3), (-0.8, 3.0), (-1.26, 3.02)]
    for pts in cable:
        cord('shop lamp cable', [(x, y, r) for x, y in pts], r, c, m['rubber'])
    # Offcuts, swarf and dropped rivets, thickest round the trestles and the toolbox.
    spots = ((3.6, 5.4, 1.0), (-1.4, -1.0, 0.8), (-1.3, -2.0, 0.6), (1.0, 4.3, 0.9))

    def near():
        x, y, s = rng.choice(spots)
        return Vector((rng.gauss(x, s * 0.6), rng.gauss(y, s * 0.6), 0.004))
    scatter('shop offcuts', rng, 40, near, (0.02, 0.075), c, m['offcut'], flat=0.03)
    scatter('shop dropped rivets', rng, 160, near, (0.006, 0.011), c, m['bright'])
    swarf('shop swarf', rng, 170, near, c, m['offcut'])
