"""The workshop (#33), at C and D: a late-1920s aircraft shop (Robert chose the era, 2026-12-09), a
brick building with steel-sash windows and a sawtooth roof whose glazed north lights face away
from the sun, on steel trusses, girders and columns, with a concrete floor. Camera C sees its
forward wall (the closed timber doors and the windows either side) and the roof through the flight
deck's glazing; camera D looks to starboard at the starboard wall and what stands along it:
benches under the windows with vices and tools, a rack of sheet aluminium, a drill press, drums, crates,
sawhorses and a chain hoist. The work on the floor, the far wall's rack and signs and what runs
overhead (#82) are in workshop_work.py.

Every column stands clear of the aircraft and of the camera's path; check.py holds the camera to
INSIDE and clear of every object while the workshop is shown.
"""

import math
import random

from mathutils import Vector

import aircraft
from . import common, workshop_work

HALF_W = 22.0  # the inside's half width, across X
Y0, Y1 = -18.0, 26.0  # the inside's south and north walls
EAVE = 6.0  # the walls' height, and the trusses' bottom chords
TEETH = 5  # the sawtooth roof's teeth, from south to north
RISE = 2.6  # each tooth's height at its north light
BAY = 4.4  # the side walls' bays, one window to each
SILL, HEAD = 1.1, 4.7  # the windows' sill and head
BENCH_X = HALF_W - 0.65  # the starboard benches' centre line, clear of the pilasters
COLUMN_X = 15.0  # the columns' rows, either side, clear of the wing's tips (11.9 m)
TRUSS_X = (-18.75, -11.25, -3.75, 3.75, 11.25, 18.75)  # the sawtooth trusses, across the span
LAMP_X = TRUSS_X[1:-1]  # the lamps' rows, each along a truss
# The lamps the camera does not see, each by its row and its tooth from the south: the one over the
# port engine, which the move from D to E comes up 7 m under. It came into the frame as the
# workshop began to fade and was gone with it 12 frames later (Robert, 2026-12-11, #100). Its
# light, its shade's shadow and its shine in the metal stay.
UNSEEN = ((LAMP_X[1], 3),)
GIRDER_DEPTH = 0.7  # the lattice girders along each valley

# Where people walk: (from, to, width); and where oil has dripped: (x, y, radius, strength).
WALKS = (((19.6, -16.0), (19.6, 24.0), 1.5), ((19.0, 7.6), (4.6, 7.4), 1.3), ((4.6, 7.4), (-1.6, 4.4), 1.1),
         ((-1.6, 4.4), (-4.2, 1.0), 1.1), ((-4.2, 1.0), (-1.6, -5.5), 1.2), ((-1.6, 4.4), (-9.0, 9.0), 1.2))
OILED = ((-2.2, 0.3, 0.8, 0.95), (0.6, 1.2, 0.45, 0.8), (-1.0, -0.9, 0.4, 0.7), (2.2, 4.2, 0.6, 0.85), (0.2, 4.9, 0.3, 0.7),
         (6.6, 5.6, 0.9, 0.75), (-3.0, -1.2, 0.3, 0.6))

# Inside the walls and below the girders, with a margin.
INSIDE = (Vector((-HALF_W + 0.4, Y0 + 0.4, 0.2)), Vector((HALF_W - 0.4, Y1 - 0.4, EAVE - GIRDER_DEPTH - 0.2)))


def window_y(k):
    """The centre of the side walls' kth window from the south."""
    return Y0 + BAY * (k + 0.5)


def windows_along(s0, s1, width, skip=()):
    """A window in each bay of BAY from s0 to s1, width wide and centred, but for the bays in skip."""
    out = []
    n = round((s1 - s0) / BAY)
    for k in range(n):
        if k in skip:
            continue
        c = s0 + BAY * (k + 0.5)
        out.append((c - width / 2, c + width / 2))
    return out


def walls(c, m):
    """The four brick walls with their windows and pilasters, the sawtooth's gable ends on the side
    walls, and the forward wall's sliding doors."""
    objs = []
    side = windows_along(Y0, Y1, 2.8)
    for x, out, mat in ((-HALF_W, -1, m['brick yz']), (HALF_W, 1, m['brick yz'])):
        name = 'workshop starboard wall' if out > 0 else 'workshop port wall'
        pieces = common.wall(name, 'x', x, out, Y0 - 0.35, Y1 + 0.35, EAVE, c, mat, side, SILL, HEAD)
        if out > 0:  # D faces it
            common.unbury(pieces)
            for o in pieces:
                common.adaptive(o)
        objs += pieces
        for a, b in side:
            objs += common.sash('workshop side window', a, SILL, b - a, HEAD - SILL, 4, 6, 'x', x + out * 0.12, c,
                                m['sash'], m['glass'])
        # Pilasters inside, at the bays' ends, under the girders.
        for k in range(1, round((Y1 - Y0) / BAY)):
            y = Y0 + BAY * k
            objs.append(aircraft.box('workshop pilaster', (0.2, 0.55, EAVE), (x - out * 0.1, y, EAVE / 2), c, mat))
    # The south wall: windows across it.
    south = [(x - 1.4, x + 1.4) for x in (-17.6, -13.2, -8.8, -4.4, 0.0, 4.4, 8.8, 13.2, 17.6)]
    objs += common.wall('workshop south wall', 'y', Y0, -1, -HALF_W, HALF_W, EAVE, c, m['brick xz'], south, SILL, HEAD)
    for a, b in south:
        objs += common.sash('workshop south window', a, SILL, b - a, HEAD - SILL, 4, 6, 'y', Y0 - 0.12, c,
                            m['sash'], m['glass'])
    # The north wall, which C sees: the sliding doors in the middle, windows either side.
    door = 8.0
    north = [(-19.0, -16.2), (-14.6, -11.8), (11.8, 14.6), (16.2, 19.0)]
    objs += common.wall('workshop north wall', 'y', Y1, 1, -HALF_W, -door - 0.4, EAVE, c, m['brick xz'],
                        [o for o in north if o[1] < 0], SILL, HEAD)
    objs += common.wall('workshop north wall', 'y', Y1, 1, door + 0.4, HALF_W, EAVE, c, m['brick xz'],
                        [o for o in north if o[0] > 0], SILL, HEAD)
    objs += common.wall('workshop north wall lintel', 'y', Y1, 1, -door - 0.4, door + 0.4, EAVE, c, m['brick xz'],
                        z0=5.3)
    for a, b in north:
        objs += common.sash('workshop north window', a, SILL, b - a, HEAD - SILL, 4, 6, 'y', Y1 + 0.12, c,
                            m['sash'], m['glass'])
    objs += doors(c, m, door)
    # The gable ends of the sawtooth on the side walls, and its north lights.
    p = (Y1 - Y0) / TEETH
    for k in range(TEETH):
        ya, yb = Y0 + p * k, Y0 + p * (k + 1)
        for x, out in ((-HALF_W, -1), (HALF_W, 1)):
            objs.append(common.prism('workshop gable', [(ya - 0.35 * (k == 0), EAVE), (yb, EAVE), (yb, EAVE + RISE)],
                                     'x', x, out * 0.35, c, m['brick yz']))
    return objs


def doors(c, m, half):
    """The forward wall's pair of sliding timber doors, closed: vertical boards on ledges and
    braces, on a track above, in the doorway from -half to half, 5.3 m high."""
    objs = []
    y = Y1 - 0.08
    leaf = half
    for side in (-1, 1):
        x0 = 0.0 if side > 0 else -leaf
        boards = []
        n = round(leaf / 0.15)
        for i in range(n):
            bx = x0 + leaf * (i + 0.5) / n
            boards.append(aircraft.box('door board', (leaf / n - 0.006, 0.04, 5.2), (bx, y, 2.62), c, m['door']))
        objs.append(common.join('workshop door boards', boards))
        frame = []
        for z in (0.35, 2.6, 4.85):
            frame.append(aircraft.box('door ledge', (leaf - 0.1, 0.05, 0.2), (x0 + leaf / 2, y - 0.045, z), c, m['door']))
        for z0, z1 in ((0.35, 2.6), (2.6, 4.85)):
            a = Vector((x0 + 0.1, y - 0.045, z0 + 0.1))
            b = Vector((x0 + leaf - 0.1, y - 0.045, z1 - 0.1))
            if side < 0:
                a.x, b.x = b.x, a.x
            frame.append(common.beam('door brace', a, b, 0.18, 0.05, c, m['door'], up=Vector((0, -1, 0))))
        objs.append(common.join('workshop door frame', frame))
        objs.append(aircraft.box('door handle', (0.04, 0.06, 0.4), (side * 0.25, y - 0.1, 1.2), c, m['iron']))
    objs.append(aircraft.box('door track', (2 * half + 2.0, 0.12, 0.14), (0, Y1 - 0.12, 5.45), c, m['iron']))
    return objs


def roof(c, m, place):
    """The sawtooth roof: in each tooth a slope of boarding rising north to the glazed north light,
    lattice trusses under it, lattice girders along the valleys on columns, and a portal at each
    north light, where the sky comes in."""
    objs = []
    p = (Y1 - Y0) / TEETH
    W = HALF_W + 0.35
    for k in range(TEETH):
        ya, yb = Y0 + p * k, Y0 + p * (k + 1)
        objs.append(common.sheet('workshop roof slope', (-W, ya - 0.35 * (k == 0), EAVE),
                                 (2 * W, 0, 0), (0, p + 0.35 * (k == 0), RISE), 0.12, c, m['boards']))
        # The north light: steel sash from just above the valley to just under the ridge.
        objs += common.sash('workshop north light', -HALF_W, EAVE + 0.25, 2 * HALF_W, RISE - 0.45, 36, 2, 'y', yb, c,
                            m['sash'], m['glass'])
        # The sill under the north light, over the valley (or the north wall).
        objs.append(aircraft.box('workshop valley', (2 * W, 0.5, 0.25), (0, yb, EAVE + 0.125), c, m['boards']))
        place.lamp(common.area_lamp('workshop north light portal', (0, yb - 0.3, EAVE + RISE / 2),
                                    (2 * HALF_W, RISE - 0.5), 0.0, c, aim=Vector((0, -1, 0)), portal=True))
        # Trusses under the slope.
        for x in TRUSS_X:
            members = []
            bot = (Vector((x, ya, EAVE)), Vector((x, yb, EAVE)))
            members.append(common.beam('truss chord', *bot, 0.1, 0.12, c, m['steel']))
            top_a, top_b = Vector((x, ya, EAVE)), Vector((x, yb, EAVE + RISE))
            members.append(common.beam('truss chord', top_a, top_b, 0.1, 0.12, c, m['steel']))
            members.append(common.beam('truss post', bot[1], top_b, 0.1, 0.1, c, m['steel'], up=Vector((0, 1, 0))))
            n = 4
            for i in range(1, n):
                t0, t1 = i / n, (i + 0.5) / n
                lo = bot[0].lerp(bot[1], t0)
                hi = top_a.lerp(top_b, t0)
                members.append(common.beam('truss post', lo, hi, 0.07, 0.07, c, m['steel'], up=Vector((0, 1, 0))))
                members.append(common.beam('truss brace', lo, top_a.lerp(top_b, min(1.0, t1 + 0.12)), 0.06, 0.06, c,
                                           m['steel'], up=Vector((0, 1, 0))))
            objs.append(common.join('workshop truss', members))
    # The girders along the valleys (and the walls' ends), from wall to wall, on the columns.
    for k in range(TEETH + 1):
        y = Y0 + p * k
        members = []
        top, bot = EAVE, EAVE - GIRDER_DEPTH
        members.append(common.beam('girder chord', (-HALF_W, y, top), (HALF_W, y, top), 0.16, 0.12, c, m['steel']))
        members.append(common.beam('girder chord', (-HALF_W, y, bot), (HALF_W, y, bot), 0.16, 0.12, c, m['steel']))
        steps = 40
        for i in range(steps):
            x0 = -HALF_W + 2 * HALF_W * i / steps
            x1 = -HALF_W + 2 * HALF_W * (i + 1) / steps
            za, zb = (bot, top) if i % 2 == 0 else (top, bot)  # the lacing zigzags along the girder
            members.append(common.beam('girder lacing', (x0, y, za), (x1, y, zb), 0.05, 0.08, c, m['steel'],
                                       up=Vector((0, 1, 0))))
        objs.append(common.join('workshop girder', members))
        if 0 < k < TEETH:
            for x in (-COLUMN_X, COLUMN_X):
                col = [aircraft.box('column', (0.25, 0.25, EAVE - GIRDER_DEPTH), (x, y, (EAVE - GIRDER_DEPTH) / 2), c,
                                    m['steel']),
                       aircraft.box('column base', (0.5, 0.5, 0.25), (x, y, 0.125), c, m['concrete plinth'])]
                objs.append(common.join('workshop column', col))
    return objs


def lamps(c, m, place):
    """Pendant lamps on drop rods from the girders: enamelled shades over bare bulbs. The camera
    does not see those in UNSEEN, which light the shop as the others do."""
    objs = []
    p = (Y1 - Y0) / TEETH
    for k in range(1, TEETH + 1):
        y = Y0 + p * k - p / 2
        for x in LAMP_X:
            z = EAVE - GIRDER_DEPTH - 0.6
            fitting = [common.beam('lamp rod', (x, y, EAVE + 0.2), (x, y, z + 0.05), 0.015, 0.015, c, m['iron'],
                                   up=Vector((0, 1, 0))),
                       common.cone('lamp shade', (x, y, z + 0.05), 0.06, 0.24, 0.22, c, m['enamel']),
                       common.sphere('lamp bulb', (x, y, z - 0.14), 0.045, c, m['bulb'])]
            if (x, k) in UNSEEN:
                for o in fitting:
                    o.visible_camera = False  # every other ray still meets it
            objs += fitting
            place.lamp(common.point_lamp('workshop lamp', (x, y, z - 0.14), 60.0, c, radius=0.05))
    return objs


def bench(c, m, y, rng, length=3.2):
    """A heavy workbench under a window of the starboard wall, along Y at y: a timber top, legs, a
    shelf, a vice at its forward end, and what lies on it: a toolbox, tools, offcuts of sheet and
    an oil can."""
    x = BENCH_X
    objs = [aircraft.box('bench top', (0.8, length, 0.07), (x, y, 0.885), c, m['bench'])]
    for dx in (-0.33, 0.33):
        for dy in (-length / 2 + 0.1, length / 2 - 0.1):
            objs.append(aircraft.box('bench leg', (0.09, 0.09, 0.85), (x + dx, y + dy, 0.425), c, m['bench']))
    objs.append(aircraft.box('bench shelf', (0.7, length - 0.2, 0.03), (x, y, 0.2), c, m['bench']))
    vy = y + length / 2 - 0.25
    objs.append(aircraft.box('vice body', (0.2, 0.14, 0.14), (x - 0.35, vy, 0.99), c, m['vice']))
    objs.append(aircraft.box('vice jaw', (0.06, 0.16, 0.12), (x - 0.5, vy, 0.99), c, m['vice']))
    objs.append(common.beam('vice bar', (x - 0.56, vy - 0.15, 0.97), (x - 0.56, vy + 0.15, 0.97), 0.015, 0.015, c,
                            m['iron']))
    objs.append(aircraft.box('toolbox', (0.25, 0.5, 0.22), (x + 0.15, y - length / 4, 1.03), c, m['toolbox']))
    for i in range(5):  # hammers, files and spanners lying about
        h = rng.uniform(0.2, 0.35)
        ty, tx = y + rng.uniform(-length / 2 + 0.3, length / 2 - 0.6), x + rng.uniform(-0.3, 0.1)
        t = aircraft.box('tool handle', (0.03, h, 0.025), (0, 0, 0), c, m['handle'] if i % 2 else m['iron'])
        t.location, t.rotation_euler.z = (tx, ty, 0.935), rng.uniform(-0.6, 0.6)
        objs.append(t)
    for i in range(3):
        sh = aircraft.box('offcut', (rng.uniform(0.2, 0.4), rng.uniform(0.3, 0.6), 0.002), (0, 0, 0), c, m['alclad'])
        sh.location = (x - 0.1 + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.6, 0.4), 0.922 + 0.002 * i)
        sh.rotation_euler.z = rng.uniform(-0.4, 0.4)
        objs.append(sh)
    objs.append(common.cylinder('oil can', (x + 0.2, y + 0.5, 0.92), 0.06, 0.16, c, m['red']))
    return objs


def props(c, m, rng):
    """What stands about the shop, mostly along the starboard wall, which D sees."""
    objs = []
    # A bench under each window but those where the racks, the drill press and the drums stand.
    for k in (0, 1, 2, 4):
        objs += bench(c, m, window_y(k), rng)
    # A rack of sheet aluminium: sheets 2.4 m long on edge, leaning on the rail of a timber A-frame.
    ry, rx, rail = window_y(3), HALF_W - 0.9, 1.15
    for dy in (-1.1, 1.1):
        objs.append(common.beam('rack frame', (rx - 0.5, ry + dy, 0), (rx, ry + dy, rail + 0.05), 0.08, 0.08, c, m['bench']))
        objs.append(common.beam('rack frame', (rx + 0.5, ry + dy, 0), (rx, ry + dy, rail + 0.05), 0.08, 0.08, c, m['bench']))
    objs.append(aircraft.box('rack rail', (0.08, 2.4, 0.08), (rx, ry, rail), c, m['bench']))
    for i in range(9):
        foot = rx - 0.45 + 0.025 * i  # each sheet's foot, nearer the rail than the last
        lean = math.atan2(rx - 0.04 - foot, rail)
        sh = aircraft.box('sheet stock', (0.004, 2.4, 1.2), (0, 0, 0.6), c, m['alclad'])
        sh.location = (foot, ry + rng.uniform(-0.05, 0.05), 0.0)
        sh.rotation_euler.y = lean
        objs.append(sh)
    # A drill press.
    dx, dy = HALF_W - 0.8, window_y(6)
    objs.append(aircraft.box('drill base', (0.5, 0.4, 0.08), (dx, dy, 0.04), c, m['machine']))
    objs.append(common.cylinder('drill column', (dx + 0.12, dy, 0.08), 0.045, 1.65, c, m['machine']))
    objs.append(aircraft.box('drill head', (0.55, 0.28, 0.32), (dx - 0.05, dy, 1.6), c, m['machine']))
    objs.append(aircraft.box('drill table', (0.32, 0.32, 0.04), (dx - 0.05, dy, 0.95), c, m['machine']))
    objs.append(common.cylinder('drill quill', (dx - 0.15, dy, 1.25), 0.03, 0.2, c, m['iron']))
    # Drums, crates, sawhorses with a plank, a stepladder.
    dy = window_y(7)
    for i, (x, y) in enumerate(((HALF_W - 0.6, dy - 0.4), (HALF_W - 1.25, dy - 0.2), (HALF_W - 0.65, dy + 0.4))):
        objs.append(common.cylinder('drum', (x, y, 0), 0.29, 0.88, c, m['drum'] if i else m['red']))
    for i, (x, y, z, s) in enumerate(((18.6, -16.9, 0, 0.9), (17.5, -17.0, 0, 0.8),
                                      (18.5, -16.9, 0.72, 0.7))):
        cr = aircraft.box('crate', (s, s * 1.1, s * 0.8), (x, y, z + s * 0.4), c, m['crate'])
        cr.rotation_euler.z = rng.uniform(-0.15, 0.15)
        objs.append(cr)
    for y in (12.0, 15.0):
        for dx in (-0.25, 0.25):
            objs.append(common.beam('sawhorse leg', (13.0 + dx, y - 0.25, 0), (13.0, y, 0.75), 0.05, 0.08, c, m['bench']))
            objs.append(common.beam('sawhorse leg', (13.0 + dx, y + 0.25, 0), (13.0, y, 0.75), 0.05, 0.08, c, m['bench']))
        objs.append(aircraft.box('sawhorse beam', (0.6, 0.1, 0.1), (13.0, y, 0.76), c, m['bench']))
    objs.append(aircraft.box('plank', (0.3, 4.2, 0.05), (13.0, 13.5, 0.835), c, m['bench']))
    for side in (-1, 1):
        objs.append(common.beam('ladder rail', (17.2 + side * 0.25, -6.0 - 0.35, 0), (17.2 + side * 0.22, -6.0, 2.2),
                                0.06, 0.03, c, m['bench'], up=Vector((0, -1, 0))))
        objs.append(common.beam('ladder leg', (17.2 + side * 0.25, -6.0 + 0.6, 0), (17.2 + side * 0.22, -6.0 + 0.05, 2.2),
                                0.05, 0.03, c, m['bench'], up=Vector((0, 1, 0))))
    for i in range(1, 7):
        t = i / 7
        objs.append(aircraft.box('ladder step', (0.5, 0.12, 0.025), (17.2, -6.35 + 0.35 * t, 2.2 * t), c, m['bench']))
    # A chain hoist from the girder over the starboard side.
    hx, hy = 8.0, Y0 + 3 * (Y1 - Y0) / TEETH
    objs.append(aircraft.box('hoist block', (0.22, 0.3, 0.35), (hx, hy, EAVE - GIRDER_DEPTH - 0.3), c, m['machine']))
    objs.append(common.beam('hoist chain', (hx, hy - 0.05, EAVE - GIRDER_DEPTH - 0.5), (hx, hy - 0.05, 2.9),
                            0.02, 0.02, c, m['iron'], up=Vector((0, 1, 0))))
    objs.append(common.beam('hoist chain', (hx, hy + 0.06, EAVE - GIRDER_DEPTH - 0.5), (hx, hy + 0.06, 3.6),
                            0.02, 0.02, c, m['iron'], up=Vector((0, 1, 0))))
    objs.append(aircraft.box('hoist hook', (0.05, 0.12, 0.18), (hx, hy - 0.05, 2.82), c, m['iron']))
    # A bench under each of the forward wall's windows, which C sees.
    for x in (-15.4, 15.4):
        top = aircraft.box('bench top', (4.0, 0.8, 0.07), (x, Y1 - 0.45, 0.885), c, m['bench'])
        legs = [aircraft.box('bench leg', (0.09, 0.09, 0.85), (x + dx, Y1 - 0.45 + dy, 0.425), c, m['bench'])
                for dx in (-1.9, 1.9) for dy in (-0.33, 0.33)]
        objs += [top] + legs
        objs.append(aircraft.box('toolbox', (0.5, 0.25, 0.22), (x + rng.uniform(-1, 1), Y1 - 0.5, 1.03), c, m['toolbox']))
    return objs


def floor():
    """The floor: worn along the benches, from them round the nose and down the port side under the wing, and
    oiled where the work is (#82)."""
    return common.concrete('workshop floor', (0.55, 0.54, 0.51), stains=0.55, joints=(4.4, 4.4, 0.012), walks=WALKS, oiled=OILED)


def materials():
    return {
        'brick yz': common.brick('workshop brick', 'yz'),
        'brick xz': common.brick('workshop brick across', 'xz'),
        'sash': common.steel('workshop sash', (0.17, 0.19, 0.18), rough=0.5, rust=0.25),
        'glass': common.glass('workshop glass', dirt=0.3),
        'boards': common.timber('workshop roof boards', grain='X', painted=(0.80, 0.79, 0.74)),
        'steel': common.steel('workshop steel', (0.24, 0.26, 0.25)),
        'door': common.timber('workshop doors', grain='Z', painted=(0.36, 0.42, 0.38)),
        'iron': common.paint('workshop iron', (0.10, 0.10, 0.10), rough=0.4, metallic=0.7),
        'floor': floor(),
        'concrete plinth': common.concrete('workshop plinth', (0.6, 0.59, 0.56), stains=0.1),
        'enamel': common.paint('workshop lamp enamel', (0.18, 0.30, 0.22), rough=0.25),
        'bulb': common.lamp_glow('workshop bulb'),
        'bench': common.timber('workshop bench', (0.45, 0.32, 0.19), grain='Y'),
        'vice': common.paint('workshop vice', (0.22, 0.28, 0.33), rough=0.45, wear=0.5, under=(0.4, 0.4, 0.4)),
        'handle': common.timber('workshop tool handles', (0.55, 0.38, 0.22), grain='Z'),
        'toolbox': common.paint('workshop toolbox', (0.48, 0.10, 0.07), rough=0.45, wear=0.6, under=(0.3, 0.3, 0.3)),
        'alclad': common.paint('workshop sheet aluminium', (0.78, 0.79, 0.80), rough=0.3, metallic=1.0),
        'red': common.paint('workshop red', (0.55, 0.10, 0.07), rough=0.5, wear=0.4),
        'machine': common.paint('workshop machine', (0.20, 0.24, 0.22), rough=0.5, wear=0.35),
        'drum': common.paint('workshop drum', (0.23, 0.27, 0.30), rough=0.5, wear=0.5, under=(0.3, 0.16, 0.08)),
        'crate': common.timber('workshop crate', (0.62, 0.50, 0.33), grain='X'),
    }


def build(place):
    rng = random.Random(1928)
    c = place.coll
    m = materials()
    common.adaptive(aircraft.box('workshop floor', (2 * HALF_W + 0.7, Y1 - Y0 + 0.7, 0.2), (0, (Y0 + Y1) / 2, -0.1), c,
                                 m['floor']))
    walls(c, m)
    roof(c, m, place)
    lamps(c, m, place)
    props(c, m, rng)
    workshop_work.build(place, m, random.Random(82), HALF_W, Y0, Y1, TEETH, EAVE, GIRDER_DEPTH, LAMP_X, window_y(5))
    # Portals in the window bands of the side and south walls, where the daylight comes in.
    for x, aim in ((-HALF_W + 0.3, (1, 0, 0)), (HALF_W - 0.3, (-1, 0, 0))):
        place.lamp(common.area_lamp('workshop window portal', (x, (Y0 + Y1) / 2, (SILL + HEAD) / 2),
                                    (Y1 - Y0, HEAD - SILL), 0.0, c, aim=Vector(aim), portal=True))
    place.lamp(common.area_lamp('workshop window portal', (0, Y0 + 0.3, (SILL + HEAD) / 2), (2 * HALF_W, HEAD - SILL),
                                0.0, c, aim=Vector((0, 1, 0)), portal=True))
