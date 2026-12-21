"""The hangar (#33, #80), behind the aircraft at E: a late-1920s steel hangar (Robert chose the era,
2026-12-09), its roof of corrugated sheet on lattice arches with strips of skylight, its side walls
clad in corrugated sheet over a concrete plinth with a band of clerestory windows, and its north
end open, the sliding doors run back to either side under the clad door girder.

It is part of the apron (apron.py), not a place of its own: the aircraft stands on the apron in
front of it, because engines are not run in a hangar (Robert, 2026-12-09, #78). The hangar stands
south of the aircraft, its open north end facing the tail across the apron, so camera E, in front
of the aircraft looking aft, sees the aircraft against the open doors and the hangar's dark inside.
Its outside is built as far as the views at E and the moves either side show it: the north façade
with the clad door girder, the door leaves run back on their tracks, the gable's verge, and the
side walls' gutters and downpipes. Inside, the south end wall and what stands against it: a long
bench, a rolling work platform, a ladder, fire buckets, drums, crates and a hand cart. The work in its
front, which E sees, is hangar_work.py's (#83), with the lamps over it lit. Outside, rust runs down
from the door girder's joints, and lamps stand over the doors.

INSIDE is the space under the arches and inside the walls, which apron.INSIDE uses to keep the
camera out of the hangar's shell.
"""

import math
import random

import bmesh
import bpy
from mathutils import Vector

import aircraft
from . import common

HALF_W = 34.0  # the inside's half width, across X
# The south end wall and the open north end. The north end is 36 m south of the aircraft's
# origin, 25 m behind the tail: far enough that the door girder is in view at E, above the aircraft,
# and that the hangar's shadow, cast by the sun from the south-west, ends short of the tail.
Y1 = -36.0
Y0 = Y1 - 74.0
SPRING = 8.0  # the side walls' height, where the arches spring
CROWN = 18.0  # the arches' height at the middle
RIBS = 11  # lattice arches, from end to end
RIB_DEPTH = 0.9
ROOF_LIFT = 0.05  # the roof sheet's height above the arch
# The end walls' cladding runs this far up through the roof sheet (#100): stopped at the arch, it
# left a slit under the sheet, and from E the sky showed through it along the south wall's top.
# It is more than the sheets' corrugation moves either of them (common.CORRUGATED_DEPTH).
ROOF_LAP = 0.03
CLERESTORY = (5.0, 7.3)  # the side walls' window band
DOOR_TOP = 12.0  # the door girder's underside
DOOR_GIRDER = 2.0  # its depth
LIT = 25.0  # the lamps within this of the doors are on for the work under them
GIRDER_JOINT = 6.0  # the door girder's joints, either side of the middle
DOOR_STACK = 8.0  # the width of each stack of door leaves, run back against the side walls
SKYLIGHTS = ((8.0, 13.0), (-13.0, -8.0))  # strips of the roof glazed, across X
RADIUS = (HALF_W ** 2 + (CROWN - SPRING) ** 2) / (2 * (CROWN - SPRING))
CENTRE_Z = CROWN - RADIUS
# The mark painted on the north gable (#34; plan, "The mark"): the goose between the two words of
# the name, on a curve of the roof's own. Its paint stays this far under the roof's edge, and above
# the necks of the lamps over the doors.
SIGN_CLEAR = 0.4
SIGN_FOOT = DOOR_TOP + DOOR_GIRDER + 0.75


def arch(x, inset=0.0):
    """The roof's height at x, or inset below it, measured along the radius."""
    r = RADIUS - inset
    return CENTRE_Z + math.sqrt(max(0.0, r * r - x * x))


def INSIDE(p):
    """Whether point p is inside the hangar, where the camera may be: inside the walls, under the
    arches' inner chords with a margin, and under the door girder where it passes the doorway."""
    if not (-HALF_W + 0.5 < p.x < HALF_W - 0.5 and Y0 + 0.5 < p.y < Y1 + 8.0 and 0.2 < p.z):
        return False
    if p.y > Y1 - 1.0 and p.z > DOOR_TOP - 0.3:
        return False
    return p.z < arch(p.x, RIB_DEPTH + 0.5)


def roof(c, m, place):
    """The corrugated roof over the arches, with its skylight strips, and the purlins under it."""
    objs = []
    n = 64
    xs = [-HALF_W - 0.3 + (2 * HALF_W + 0.6) * i / n for i in range(n + 1)]
    for glazed in (False, True):
        bm = bmesh.new()
        for x0, x1 in zip(xs, xs[1:]):
            mid = (x0 + x1) / 2
            sky = any(a < mid < b for a, b in SKYLIGHTS)
            if sky != glazed:
                continue
            v = [bm.verts.new((x, y, arch(x) + ROOF_LIFT)) for x, y in ((x0, Y0 - 0.3), (x1, Y0 - 0.3), (x1, Y1 + 0.3),
                                                                       (x0, Y1 + 0.3))]
            bm.faces.new(v)
        me = bpy.data.meshes.new('hangar roof')
        bm.to_mesh(me)
        bm.free()
        name = 'hangar skylights' if glazed else 'hangar roof'
        objs.append(aircraft.mesh_object(name, me, c, m['glass'] if glazed else m['roof']))
    for a, b in SKYLIGHTS:
        x = (a + b) / 2
        z = arch(x) - 0.4
        # Facing in, along the roof's radius.
        place.lamp(common.area_lamp('hangar skylight portal', (x, (Y0 + Y1) / 2, z), (b - a, Y1 - Y0), 0.0, c,
                                    aim=Vector((-x / RADIUS, 0, -(z - CENTRE_Z) / RADIUS)), portal=True))
    purlins = []
    for i in range(1, 16):
        x = -HALF_W + 2 * HALF_W * i / 16
        z = arch(x) - 0.12
        purlins.append(common.beam('purlin', (x, Y0, z), (x, Y1, z), 0.1, 0.18, c, m['steel']))
    objs.append(common.join('hangar purlins', purlins))
    return objs


def ribs(c, m):
    """The lattice arches: an outer and an inner chord, laced in a zigzag, springing from stanchions
    at the side walls; a tie of steel rod at the springing."""
    objs = []
    n = 36
    for k in range(RIBS):
        y = Y0 + (Y1 - Y0) * k / (RIBS - 1)
        members = []
        pts_o = [Vector((x, y, arch(x, 0.15))) for x in (-HALF_W + 2 * HALF_W * i / n for i in range(n + 1))]
        pts_i = [Vector((x, y, arch(x, 0.15 + RIB_DEPTH))) for x in (-HALF_W + 2 * HALF_W * i / n for i in range(n + 1))]
        for pts in (pts_o, pts_i):
            for a, b in zip(pts, pts[1:]):
                members.append(common.beam('rib chord', a, b, 0.14, 0.12, c, m['steel'], up=Vector((0, 1, 0))))
        for i in range(n):
            a, b = (pts_o[i], pts_i[i + 1]) if i % 2 == 0 else (pts_i[i], pts_o[i + 1])
            members.append(common.beam('rib lacing', a, b, 0.06, 0.06, c, m['steel']))
        for x in (-HALF_W + 0.2, HALF_W - 0.2):
            members.append(aircraft.box('stanchion', (0.4, 0.3, SPRING), (x, y, SPRING / 2), c, m['steel']))
        objs.append(common.join('hangar rib', members))
    return objs


def side_walls(c, m, place):
    """The side walls: corrugated sheet over a concrete plinth, the clerestory windows in a band."""
    objs = []
    bays = [(Y0 + (Y1 - Y0) * k / (RIBS - 1) + 0.35, Y0 + (Y1 - Y0) * (k + 1) / (RIBS - 1) - 0.35)
            for k in range(RIBS - 1)]
    for x, out in ((-HALF_W, -1), (HALF_W, 1)):
        objs += common.wall('hangar side wall', 'x', x, out, Y0 - 0.2, Y1, SPRING + 0.3, c, m['cladding yz'], bays,
                            *CLERESTORY, thick=0.12)
        objs.append(aircraft.box('hangar plinth', (0.35, Y1 - Y0 + 0.2, 1.0), (x - out * 0.05, (Y0 + Y1) / 2, 0.5), c,
                                 m['plinth']))
        for a, b in bays:
            objs += common.sash('hangar clerestory', a, CLERESTORY[0], b - a, CLERESTORY[1] - CLERESTORY[0], 8, 2, 'x',
                                x + out * 0.06, c, m['sash'], m['glass'])
        place.lamp(common.area_lamp('hangar clerestory portal', (x - out * 0.3, (Y0 + Y1) / 2, sum(CLERESTORY) / 2),
                                    (Y1 - Y0, CLERESTORY[1] - CLERESTORY[0]), 0.0, c,
                                    aim=Vector((-out, 0, 0)), portal=True))
    return objs


def sign_box():
    """The mark's image on the north gable: (x of its middle, z of its top edge, width, height), from
    its entry in instruments.json. It is set at the height where the name's baseline, an arc of the
    entry's radius, has the roof's own centre, so the name runs parallel to the roof."""
    p = common.plate('mark_hangar')
    baseline = CENTRE_Z + p['radius']  # the baseline's height at the crown
    return 0.0, baseline + p['baseline'], p['w'], p['h']


def end_cladding(name, y, c, mat, holes, z_from=0.0):
    """Corrugated cladding across the end at y, from z_from up through the roof sheet (ROOF_LAP), in
    strips a metre wide, leaving out the holes [(x0, x1, z0, z1)]."""
    def edge(x):
        return arch(x) + ROOF_LIFT + ROOF_LAP

    bm = bmesh.new()
    for i in range(int(2 * HALF_W)):
        x0, x1 = -HALF_W + i, -HALF_W + i + 1
        top = min(edge(x0), edge(x1))
        cuts = sorted((z0, z1) for hx0, hx1, z0, z1 in holes if hx0 <= x0 and x1 <= hx1)
        z = z_from
        for z0, z1 in cuts + [(top, top)]:
            if z0 > z:
                v = [bm.verts.new((xx, y, zz)) for xx, zz in ((x0, z), (x1, z), (x1, z0), (x0, z0))]
                bm.faces.new(v)
            z = max(z, z1)
        # Up to its top edge's curve over this strip.
        v = [bm.verts.new((xx, y, zz)) for xx, zz in ((x0, top), (x1, top), (x1, edge(x1)), (x0, edge(x0)))]
        if edge(x0) - top > 1e-4 or edge(x1) - top > 1e-4:
            bm.faces.new(v)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return aircraft.mesh_object(name, me, c, mat)


def ends(c, m, place):
    """The south end wall, seen through the doors from E, with its window band and a door, its girts
    and wind columns; and the north end, open under the door girder, its leaves run back to either side."""
    objs = []
    win = (8.5, 11.0)
    windows = [(x, x + 4.0) for x in (-22.0, -16.0, -10.0, -4.0, 2.0, 8.0, 14.0, 20.0)]
    door = (-7.0, -6.0, 0.0, 2.2)
    holes = [(a, b, *win) for a, b in windows] + [door]
    objs.append(end_cladding('hangar south wall', Y0 - 0.05, c, m['cladding xz'], holes))
    for a, b in windows:
        objs += common.sash('hangar end window', a, win[0], b - a, win[1] - win[0], 6, 3, 'y', Y0 - 0.03, c, m['sash'],
                            m['glass'])
    objs.append(aircraft.box('hangar door leaf', (0.95, 0.05, 2.15), (-6.5, Y0 + 0.02, 1.075), c, m['door']))
    objs.append(aircraft.box('hangar door frame', (1.15, 0.12, 0.1), (-6.5, Y0 + 0.05, 2.25), c, m['steel']))
    girts = []
    for z in (2.5, 5.0, 8.4, 11.1, 14.0, 16.5):
        xs = math.sqrt(max(0.0, (RADIUS - 0.3) ** 2 - (z - CENTRE_Z) ** 2))
        x_end = min(HALF_W - 0.4, xs)
        if x_end > 1.0:
            girts.append(common.beam('girt', (-x_end, Y0 + 0.12, z), (x_end, Y0 + 0.12, z), 0.12, 0.16, c, m['steel']))
    for x in (-24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0):
        girts.append(common.beam('wind column', (x, Y0 + 0.2, 0), (x, Y0 + 0.2, arch(x, 0.2)), 0.3, 0.25, c, m['steel'],
                                 up=Vector((0, 1, 0))))
    objs.append(common.join('hangar end framing', girts))
    # The north end: the door girder, the cladding over it, the leaves run back to the sides.
    objs.append(end_cladding('hangar north gable', Y1 + 0.05, c, m['cladding gable'], [], z_from=DOOR_TOP + DOOR_GIRDER))
    members = [common.beam('door girder chord', (-HALF_W, Y1, z), (HALF_W, Y1, z), 0.3, 0.25, c, m['steel'])
               for z in (DOOR_TOP + 0.12, DOOR_TOP + DOOR_GIRDER - 0.12)]
    for i in range(34):
        x0 = -HALF_W + 2 * HALF_W * i / 34
        x1 = -HALF_W + 2 * HALF_W * (i + 1) / 34
        za, zb = (DOOR_TOP, DOOR_TOP + DOOR_GIRDER) if i % 2 == 0 else (DOOR_TOP + DOOR_GIRDER, DOOR_TOP)
        members.append(common.beam('door girder lacing', (x0, Y1, za), (x1, Y1, zb), 0.1, 0.1, c, m['steel'],
                                   up=Vector((0, 1, 0))))
    objs.append(common.join('hangar door girder', members))
    for side in (-1, 1):
        for j in range(4):
            x = side * (HALF_W - 1.0 - 1.9 * j)
            yy = Y1 + 0.3 + 0.25 * j
            objs.append(aircraft.box('hangar door', (2.0, 0.12, DOOR_TOP - 0.1), (x, yy, (DOOR_TOP - 0.1) / 2), c,
                                     m['cladding door']))
    place.lamp(common.area_lamp('hangar door portal', (0, Y1 - 0.5, DOOR_TOP / 2), (2 * HALF_W - 2 * DOOR_STACK, DOOR_TOP),
                                0.0, c, aim=Vector((0, -1, 0)), portal=True))
    return objs


def outside(c, m):
    """The outside, as far as the views show it: the door girder clad on its outer face, with a
    capping over it; the tracks the door leaves run on; the verge along the gable's arch; posts at
    the north corners; and the gutters along the eaves with their downpipes."""
    objs = []
    # The girder's cladding stands just outside the leaves, down over their top guides.
    front = Y1 + 0.3 + 0.25 * 3 + 0.25
    objs.append(aircraft.box('hangar girder cladding', (2 * HALF_W + 0.5, 0.08, DOOR_GIRDER + 0.25),
                             (0, front, DOOR_TOP + (DOOR_GIRDER - 0.25) / 2), c, m['cladding door']))
    # The plates over the girder's joints, with their bolts, which rust runs down from (materials()).
    face = front + 0.04
    plates = []
    for k in range(-5, 6):
        x = k * GIRDER_JOINT
        plates.append(aircraft.box('hangar girder plates', (0.26, 0.02, 1.9), (x, face + 0.02, DOOR_TOP + 0.95), c, m['flashing']))
        for dx in (-0.08, 0.08):
            for j in range(7):
                z = DOOR_TOP + 0.15 + 0.265 * j
                plates.append(common.tube('hangar girder plates', (x + dx, face + 0.02, z), (x + dx, face + 0.05, z), 0.022, c,
                                          m['flashing'], 6))
    objs.append(common.join('hangar girder plates', plates))
    # The lamps over the doors, on swan necks from the capping; unlit by day.
    necks, shades = [], []
    for x in (-21.0, -12.6, -4.2, 4.2, 12.6, 21.0):
        z = DOOR_TOP + DOOR_GIRDER + 0.05
        necks.append(common.pipe('hangar door lamps', ((x, front - 0.1, z), (x, front - 0.1, z + 0.45), (x, front + 0.1, z + 0.68),
                                                       (x, front + 0.65, z + 0.68), (x, front + 0.85, z + 0.5)), 0.025, c, m['iron']))
        shades.append(common.cone('hangar door lamp shades', (x, front + 0.85, z + 0.55), 0.07, 0.30, 0.26, c, m['enamel']))
    objs += [common.join('hangar door lamps', necks), common.join('hangar door lamp shades', shades)]
    objs.append(aircraft.box('hangar girder capping', (2 * HALF_W + 0.6, front - Y1 + 0.2, 0.06),
                             (0, (front + Y1) / 2, DOOR_TOP + DOOR_GIRDER + 0.03), c, m['flashing']))
    # A steel track under each line of leaves, let into the floor.
    for j in range(4):
        yy = Y1 + 0.3 + 0.25 * j
        objs.append(aircraft.box('hangar door track', (2 * HALF_W, 0.07, 0.012), (0, yy, 0.006), c, m['iron']))
    # The verge: a flashing along the gable's arch, over the cladding's edge.
    n = 48
    pts = [Vector((x, Y1 + 0.1, arch(x) + 0.1)) for x in (-HALF_W - 0.3 + (2 * HALF_W + 0.6) * i / n
                                                         for i in range(n + 1))]
    objs.append(common.join('hangar verge', [common.beam('verge', a, b, 0.3, 0.12, c, m['flashing'],
                                                           up=Vector((0, 1, 0))) for a, b in zip(pts, pts[1:])]))
    pipes = []
    for side in (-1, 1):
        x = side * (HALF_W + 0.12)
        objs.append(aircraft.box('hangar corner post', (0.3, 0.3, SPRING + 0.3), (x, Y1 - 0.1, (SPRING + 0.3) / 2),
                                 c, m['flashing']))
        # The gutter along the eaves, and a downpipe every other bay.
        gx = side * (HALF_W + 0.35)
        pipes.append(common.beam('gutter', (gx, Y0 - 0.3, SPRING + 0.25), (gx, Y1 + 0.3, SPRING + 0.25), 0.2, 0.14,
                                 c, m['flashing']))
        for k in range(1, RIBS - 1, 2):
            y = Y1 - (Y1 - Y0) * k / (RIBS - 1)
            pipes.append(common.beam('downpipe', (gx, y, 0.15), (gx, y, SPRING + 0.2), 0.1, 0.1, c, m['flashing'],
                                     up=Vector((0, 1, 0))))
            pipes.append(aircraft.box('downpipe shoe', (0.25, 0.12, 0.12), (gx + side * 0.08, y, 0.12), c,
                                      m['flashing']))
    objs.append(common.join('hangar gutters', pipes))
    return objs


def props(c, m, rng):
    """What stands against the south end wall and about it."""
    objs = []
    y = Y0 + 0.55
    # A long bench with a vice and a toolbox.
    objs.append(aircraft.box('bench top', (8.0, 0.9, 0.07), (-13.0, y, 0.885), c, m['bench']))
    for dx in (-3.9, -1.3, 1.3, 3.9):
        for dy in (-0.35, 0.35):
            objs.append(aircraft.box('bench leg', (0.09, 0.09, 0.85), (-13.0 + dx, y + dy, 0.425), c, m['bench']))
    objs.append(aircraft.box('bench shelf', (7.8, 0.8, 0.03), (-13.0, y, 0.2), c, m['bench']))
    objs.append(aircraft.box('vice body', (0.14, 0.2, 0.14), (-16.5, y + 0.35, 0.99), c, m['vice']))
    objs.append(aircraft.box('toolbox', (0.5, 0.25, 0.22), (-11.5, y, 1.03), c, m['toolbox']))
    objs.append(aircraft.box('tool board', (6.0, 0.02, 1.2), (-13.0, Y0 + 0.05, 1.8), c, m['board']))
    for i in range(14):
        tx = -15.8 + 5.6 * (i + rng.uniform(0.2, 0.8)) / 14
        h = rng.uniform(0.2, 0.45)
        objs.append(aircraft.box('tool', (0.03, 0.025, h), (tx, Y0 + 0.08, rng.uniform(1.5, 2.1)), c,
                                 m['handle'] if i % 3 else m['iron']))
    # Fire buckets on a rack.
    objs.append(aircraft.box('bucket rack', (1.8, 0.06, 0.08), (-3.0, Y0 + 0.1, 1.55), c, m['red']))
    for i in range(4):
        objs.append(common.cone('fire bucket', (-3.6 + 0.4 * i, Y0 + 0.25, 1.5), 0.15, 0.11, 0.3, c, m['red'],
                                open_bottom=False))
    # A rolling work platform: posts, braces, two decks and a rail, on castors.
    px, py = 17.0, Y0 + 3.0
    tower = []
    for dx in (-0.9, 0.9):
        for dy in (-0.9, 0.9):
            tower.append(common.beam('platform post', (px + dx, py + dy, 0.15), (px + dx, py + dy, 4.0), 0.05, 0.05, c, m['scaffold']))
            tower.append(common.cylinder('castor', (px + dx, py + dy, 0), 0.07, 0.15, c, m['iron']))
    for z in (1.5, 3.0):
        tower.append(aircraft.box('platform deck', (1.9, 1.9, 0.05), (px, py, z), c, m['bench']))
    for z in (0.3, 4.0):
        for dx, dy, sx, sy in ((0, -0.9, 1.8, 0.04), (0, 0.9, 1.8, 0.04), (-0.9, 0, 0.04, 1.8), (0.9, 0, 0.04, 1.8)):
            tower.append(aircraft.box('platform rail', (sx, sy, 0.04), (px + dx, py + dy, z), c, m['scaffold']))
    for dx in (-0.9, 0.9):
        tower.append(common.beam('platform brace', (px + dx, py - 0.9, 0.3), (px + dx, py + 0.9, 3.0), 0.03, 0.03, c,
                                 m['scaffold']))
    objs.append(common.join('hangar work platform', tower))
    # A ladder against the wall.
    for dx in (-0.22, 0.22):
        objs.append(common.beam('ladder rail', (5.5 + dx, Y0 + 1.3, 0), (5.5 + dx, Y0 + 0.15, 5.5), 0.06, 0.03, c, m['bench'],
                                up=Vector((0, 1, 0))))
    for i in range(1, 18):
        t = i / 18
        objs.append(aircraft.box('ladder rung', (0.44, 0.03, 0.03), (5.5, Y0 + 1.3 - 1.15 * t, 5.5 * t), c, m['bench']))
    # Drums, crates and a hand cart.
    for i, (x, yy) in enumerate(((24.0, Y0 + 0.6), (24.62, Y0 + 0.62), (25.24, Y0 + 0.6), (24.3, Y0 + 1.2))):
        objs.append(common.cylinder('drum', (x, yy, 0), 0.29, 0.88, c, m['red'] if i == 2 else m['drum']))
    for x, yy, z, s in ((-24.0, Y0 + 0.8, 0, 1.2), (-22.6, Y0 + 0.75, 0, 1.0), (-23.5, Y0 + 0.8, 1.2, 0.8)):
        cr = aircraft.box('crate', (s * 1.2, s, s * 0.9), (x, yy, z + s * 0.45), c, m['crate'])
        cr.rotation_euler.z = rng.uniform(-0.08, 0.08)
        objs.append(cr)
    cart = [aircraft.box('cart bed', (0.7, 1.0, 0.05), (9.5, Y0 + 3.5, 0.32), c, m['bench'])]
    for dx in (-0.4, 0.4):
        w = common.cylinder('cart wheel', (0, 0, -0.04), 0.3, 0.08, c, m['iron'])
        w.rotation_euler.y = math.pi / 2
        w.location = (9.5 + dx, Y0 + 3.5, 0.3)
        cart.append(w)
        cart.append(common.beam('cart handle', (9.5 + dx * 0.7, Y0 + 4.0, 0.34), (9.5 + dx * 0.7, Y0 + 5.0, 0.8),
                                0.04, 0.04, c, m['bench']))
    objs += cart
    return objs


def lamps(c, m, place):
    """Wide reflector lamps hanging from every other arch; those over the work in the front (#83) are lit
    brighter, their bulbs low enough in the reflectors for E to see."""
    objs = []
    for k in range(1, RIBS - 1, 2):
        y = Y0 + (Y1 - Y0) * k / (RIBS - 1)
        for x in (-14.0, 14.0):
            top = arch(x, 0.15 + RIB_DEPTH)
            z = 10.0
            objs.append(common.beam('lamp rod', (x, y, top), (x, y, z), 0.02, 0.02, c, m['iron'], up=Vector((0, 1, 0))))
            objs.append(common.cone('lamp reflector', (x, y, z), 0.08, 0.45, 0.3, c, m['enamel']))
            lit = y > Y1 - LIT
            drop, watts = (0.36, 1200.0) if lit else (0.2, 200.0)
            objs.append(common.sphere('lamp bulb', (x, y, z - drop), 0.09 if lit else 0.06, c, m['bulb']))
            place.lamp(common.point_lamp('hangar lamp', (x, y, z - drop), watts, c, radius=0.08))
    return objs


def materials():
    return {
        'roof': common.corrugated('hangar roof sheet', (0.46, 0.47, 0.46), axis='X', rust=0.25, swizzle='xy'),
        'cladding yz': common.corrugated('hangar cladding', (0.52, 0.54, 0.53), axis='Z', rust=0.2, swizzle='yz'),
        'cladding xz': common.corrugated('hangar end cladding', (0.52, 0.54, 0.53), axis='Z', rust=0.2, swizzle='xz',
                                          renewed=0.14, bled=(3.0, 16.6, 2.4)),
        # The north gable's, with the mark painted on it (#34).
        'cladding gable': common.corrugated('hangar gable cladding', (0.52, 0.54, 0.53), axis='Z', rust=0.2, swizzle='xz',
                                             renewed=0.14, bled=(3.0, 16.6, 2.4), sign=('mark_hangar', *sign_box())),
        'cladding door': common.corrugated('hangar door cladding', (0.40, 0.45, 0.43), axis='Z', rust=0.3, swizzle='xz',
                                            renewed=0.12, bled=(GIRDER_JOINT, DOOR_TOP + DOOR_GIRDER, 2.6)),
        'plinth': common.concrete('hangar plinth', (0.6, 0.59, 0.56), stains=0.2),
        'floor': common.concrete('hangar floor', (0.58, 0.57, 0.54), stains=0.6, joints=(6.0, 6.0, 0.015)),
        'steel': common.steel('hangar steel', (0.30, 0.32, 0.31)),
        'flashing': common.paint('hangar flashing', (0.30, 0.33, 0.31), rough=0.5, metallic=0.4, wear=0.3,
                                 under=(0.32, 0.18, 0.10)),
        'sash': common.steel('hangar sash', (0.17, 0.19, 0.18), rough=0.5, rust=0.3),
        'glass': common.glass('hangar glass', dirt=0.35),
        'door': common.timber('hangar door', grain='Z', painted=(0.36, 0.42, 0.38)),
        'bench': common.timber('hangar bench', (0.45, 0.32, 0.19), grain='X'),
        'board': common.paint('hangar tool board', (0.70, 0.68, 0.60), rough=0.8),
        'vice': common.paint('hangar vice', (0.22, 0.28, 0.33), rough=0.45, wear=0.5, under=(0.4, 0.4, 0.4)),
        'handle': common.timber('hangar tool handles', (0.55, 0.38, 0.22), grain='Z'),
        'toolbox': common.paint('hangar toolbox', (0.48, 0.10, 0.07), rough=0.45, wear=0.6, under=(0.3, 0.3, 0.3)),
        'iron': common.paint('hangar iron', (0.10, 0.10, 0.10), rough=0.4, metallic=0.7),
        'red': common.paint('hangar red', (0.58, 0.09, 0.06), rough=0.45, wear=0.3),
        'scaffold': common.paint('hangar scaffold', (0.40, 0.42, 0.42), rough=0.4, metallic=0.6, wear=0.3),
        'drum': common.paint('hangar drum', (0.23, 0.27, 0.30), rough=0.5, wear=0.5, under=(0.3, 0.16, 0.08)),
        'crate': common.timber('hangar crate', (0.62, 0.50, 0.33), grain='X'),
        'enamel': common.paint('hangar lamp enamel', (0.20, 0.22, 0.22), rough=0.3),
        'bulb': common.lamp_glow('hangar bulb'),
        'gantry': common.paint('hangar gantry', (0.55, 0.42, 0.13), rough=0.45, wear=0.4, under=(0.32, 0.16, 0.09)),
    }


def build(place):
    rng = random.Random(1929)
    c = place.coll
    m = materials()
    aircraft.box('hangar floor', (2 * HALF_W + 1.0, Y1 - Y0 + 1.0, 0.2), (0, (Y0 + Y1) / 2, -0.1), c, m['floor'])
    roof(c, m, place)
    ribs(c, m)
    side_walls(c, m, place)
    ends(c, m, place)
    outside(c, m)
    props(c, m, rng)
    from . import hangar_work  # here, not at the top: it reads this module's dimensions
    hangar_work.build(c, m, random.Random(83))
    lamps(c, m, place)
