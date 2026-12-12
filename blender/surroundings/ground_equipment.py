"""The ground equipment on the apron at E (#83), of the late 1920s: to one side a hand-drawn fuel bowser
and oil drums, to the other rolling steps, a fire extinguisher cart and an oil cart; timber chocks at the
main wheels; and a drain across the front of the hangar's doors.

The wing hides what stands behind it from about 2 m to 4 m up, and the wing engines and the gear hide
the middle, so the equipment stands low, behind the tail, between each wing engine's propeller and
the frame's edge. The engines run at E, so nothing but the chocks stands from the wing forward. The
pieces stand where they were last used, not in a row (Robert, 2026-12-11, #100): from just behind
the tail back towards the hangar's doors, each at its own angle to the camera and to the others.

Each piece is built round the origin, facing +Y (camera E), and moved to its place in its mesh
(common.moved()), so the materials read world metres.
"""

import math

import bmesh
import bpy
from mathutils import Vector

import aircraft
from . import common, hangar

# Where each piece stands: (x, y), and its turn about Z in degrees. No piece is within 10 degrees
# of square to the camera, and no two are within 4 of parallel or square (test_surroundings.py).
# On each side one piece stands close behind the wing, one further back and one out towards the
# doors, so their feet are not on one line in E's frame, nor the two sides level with each other:
# the drums and the extinguisher close, the bowser (its pump end towards the wing) and the steps
# (their platform towards the aircraft) further back, and a drum and the oil cart further back
# still. All of them stand outboard of the propellers' discs in E's frame, where they are seen
# whole and not through the blur of the blades (test_surroundings.py). That margin is narrow, so
# the near and middle pieces stand in its inner half, inside the safe box, the near in front of the
# middle one's foot, and the far ones in its outer half, where nothing stands in front of them. The
# long pieces are turned well off side on to the camera, since from E's height a turn of less than
# about 30 degrees does not show.
BOWSER = ((-12.8, -21.5), 76.0)
DRUMS = (((-9.5, -12.3), 8.0), ((-10.15, -12.75), -14.0), ((-17.5, -29.5), 25.0))
STEPS = ((12.0, -18.5), 140.0)
EXTINGUISHER = ((9.9, -12.6), 24.0)
OIL_CART = ((17.6, -28.5), -55.0)
DRAIN_Y = hangar.Y1 + 2.6  # in front of the door leaves' tracks

# The apron's wear (common.asphalt()): its bays, the oil under the three engines, which drip at and
# behind their cylinders, and under the oil cart, and the fuel spilt at the bowser's pump.
WEAR = {
    'bays': (7.5, 7.5),
    'oiled': ((0.0, 4.1, 1.15, 1.0), (-aircraft.ENGINE_X + 0.2, 3.1, 1.0, 1.0), (aircraft.ENGINE_X - 0.3, 3.0, 1.15, 1.0),
              (OIL_CART[0][0] + 0.25, OIL_CART[0][1] + 0.1, 0.6, 0.8)),
    'spilt': ((BOWSER[0][0] + 1.7 * math.cos(math.radians(BOWSER[1])), BOWSER[0][1] + 1.7 * math.sin(math.radians(BOWSER[1])), 1.3, 1.0), (-5.2, -0.6, 0.9, 0.7), (5.0, -0.9, 1.0, 0.7)),
}


def materials():
    return {
        'green': common.paint('apron bowser green', (0.13, 0.25, 0.19), rough=0.4, wear=0.35, under=(0.36, 0.17, 0.10)),
        'frame': common.paint('apron cart frame', (0.11, 0.12, 0.12), rough=0.45, wear=0.45, under=(0.32, 0.16, 0.09)),
        'red': common.paint('apron fire red', (0.56, 0.08, 0.05), rough=0.35, wear=0.3, under=(0.35, 0.33, 0.30)),
        'drum': common.paint('apron drum blue', (0.11, 0.19, 0.29), rough=0.45, wear=0.5, under=(0.34, 0.17, 0.09)),
        'grey': common.paint('apron oil cart grey', (0.36, 0.38, 0.37), rough=0.45, wear=0.45, under=(0.32, 0.16, 0.09)),
        'steps': common.timber('apron steps', (0.41, 0.36, 0.29), grain='X'),
        'chock': common.timber('apron chocks', (0.33, 0.28, 0.22), grain='X'),
        'rope': common.paint('apron rope', (0.52, 0.43, 0.29), rough=0.9),
        'rubber': common.paint('apron rubber', (0.075, 0.073, 0.07), rough=0.85),
        'brass': common.paint('apron brass', (0.62, 0.47, 0.22), rough=0.35, metallic=0.9),
        'iron': common.paint('apron iron', (0.13, 0.13, 0.13), rough=0.5, metallic=0.7),
    }


def smooth(o, angle=35.0):
    """Shades o smooth but at its edges sharper than angle degrees. Returns o."""
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(angle))
    return o


def turned(name, profile, a, axis, coll, mat, segments=40):
    """A body of revolution from a along axis: profile [(distance along, radius)], closed at its ends."""
    turn = Vector(axis).to_track_quat('Z', 'Y').to_matrix()
    bm = bmesh.new()
    rows = [[bm.verts.new(Vector(a) + turn @ Vector((r * math.cos(t), r * math.sin(t), d)))
             for t in (2 * math.pi * i / segments for i in range(segments))] for d, r in profile]
    for p, q in zip(rows, rows[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((p[i], p[j], q[j], q[i]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return smooth(aircraft.mesh_object(name, me, coll, mat))


def wheel(name, centre, axis, radius, coll, m, spokes=10, tyre=0.035):
    """A spoked iron wheel with a solid rubber tyre: [its ironwork, its tyre]."""
    centre, axis = Vector(centre), Vector(axis).normalized()
    rim = radius - 2 * tyre
    iron = [common.ring(name, centre, axis, rim, 0.016, coll, m['frame']),
            common.tube(name, centre - axis * 0.07, centre + axis * 0.07, 0.045, coll, m['frame'])]
    turn = axis.to_track_quat('Z', 'Y').to_matrix()
    for i in range(spokes):
        t = 2 * math.pi * i / spokes
        out = turn @ Vector((math.cos(t), math.sin(t), 0))
        iron.append(common.tube(name, centre + out * 0.03, centre + out * rim, 0.009, coll, m['frame'], 6))
    return [common.join(name, iron), common.ring(f'{name} tyre', centre, axis, radius - tyre, tyre, coll, m['rubber'])]


def bowser(c, m):
    """The fuel bowser: a riveted tank on a four-wheeled frame along X, its hand pump and coiled hose
    at the +X end, which is turned towards the aircraft, its drawbar at the other."""
    r, half, z = 0.50, 1.02, 1.10
    tank = [turned('fuel bowser tank', [(0, 0.2), (0.015, 0.34), (0.06, 0.45), (0.12, r), (2 * half - 0.12, r),
                                        (2 * half - 0.06, 0.45), (2 * half - 0.015, 0.34), (2 * half, 0.2)],
                   (-half, 0, z), (1, 0, 0), c, m['green'])]
    tank.append(common.cylinder('fuel bowser tank', (0, 0, z + r - 0.03), 0.19, 0.12, c, m['green'], 28))
    tank.append(common.cylinder('fuel bowser tank', (0, 0, z + r + 0.08), 0.21, 0.025, c, m['green'], 28))
    out = [common.join('fuel bowser tank', tank)]
    straps = []
    for x in (-half + 0.14, half - 0.14):  # the straps that hold it down, with a row of rivets inside each
        straps.append(turned('fuel bowser straps', [(0, r + 0.001), (0.001, r + 0.009), (0.054, r + 0.009), (0.055, r + 0.001)],
                             (x - 0.027, 0, z), (1, 0, 0), c, m['frame']))
        for i in range(40):
            t = 2 * math.pi * i / 40
            straps.append(common.sphere('fuel bowser straps', (x - math.copysign(0.06, x), r * math.cos(t), z + r * math.sin(t)),
                                        0.009, c, m['frame']))
    out.append(common.join('fuel bowser straps', straps))
    frame = []
    for y in (-0.36, 0.36):
        frame.append(common.beam('fuel bowser frame', (-1.35, y, 0.56), (1.45, y, 0.56), 0.06, 0.11, c, m['frame']))
    for x in (-1.32, -0.8, 0.0, 0.8, 1.42):
        frame.append(common.beam('fuel bowser frame', (x, -0.36, 0.55), (x, 0.36, 0.55), 0.06, 0.08, c, m['frame']))
    for x in (-0.7, 0.7):  # the saddles under the tank
        frame.append(aircraft.box('fuel bowser frame', (0.07, 0.74, 0.16), (x, 0, 0.66), c, m['frame']))
    for x, rad in ((-0.88, 0.27), (0.92, 0.31)):
        frame.append(common.tube('fuel bowser frame', (x, -0.5, rad), (x, 0.5, rad), 0.025, c, m['frame']))
        for y in (-0.36, 0.36):
            frame.append(common.beam('fuel bowser frame', (x, y, rad), (x, y, 0.55), 0.09, 0.03, c, m['frame'], up=Vector((0, 1, 0))))
        for y in (-0.5, 0.5):
            out += wheel('fuel bowser wheel', (x, y, rad), (0, 1, 0), rad, c, m)
    # The drawbar, let down to the ground, with its cross handle.
    frame.append(common.tube('fuel bowser frame', (-1.3, 0, 0.5), (-1.72, 0, 0.07), 0.02, c, m['frame']))
    frame.append(common.tube('fuel bowser frame', (-1.72, -0.2, 0.07), (-1.72, 0.2, 0.07), 0.018, c, m['frame']))
    out.append(common.join('fuel bowser frame', frame))
    # The pump: a cast body with a wobble lever, its pipe from the tank, and the hose.
    px = 1.27
    pump = [common.cylinder('fuel bowser pump', (px, 0.1, 0.61), 0.10, 0.36, c, m['red'], 24),
            common.cylinder('fuel bowser pump', (px, 0.1, 0.97), 0.125, 0.03, c, m['red'], 24),
            common.tube('fuel bowser pump', (px, 0.2, 0.84), (px, 0.27, 0.84), 0.075, c, m['red'], 24)]
    out.append(common.join('fuel bowser pump', pump))
    brass = [common.pipe('fuel bowser pipe', ((half - 0.05, 0, 0.82), (px, 0, 0.82), (px, 0.1, 0.82)), 0.022, c, m['brass']),
             common.tube('fuel bowser pipe', (px, 0.28, 0.84), (px + 0.1, 0.30, 1.28), 0.011, c, m['brass'])]
    out.append(common.join('fuel bowser pipe', brass))
    hose = [common.ring('fuel bowser hose', (px, 0.36 + 0.035 * k, 0.60), (0.04, 1, 0.03 * (k - 1)), 0.19 - 0.012 * k, 0.019, c, m['rubber'])
            for k in range(3)]
    hose.append(common.pipe('fuel bowser hose', ((px, 0.2, 0.95), (px + 0.1, 0.33, 0.92), (px + 0.17, 0.4, 0.75), (px + 0.18, 0.4, 0.6)),
                            0.019, c, m['rubber']))
    out.append(common.join('fuel bowser hose', hose))
    return out


def drum(c, m):
    """An oil drum with its rims and two rolling hoops, and its bung."""
    r, h = 0.29, 0.88
    hoop = lambda z: [(z - 0.022, r), (z - 0.01, r + 0.014), (z + 0.01, r + 0.014), (z + 0.022, r)]  # noqa: E731
    body = turned('oil drum', [(0, r - 0.01), (0.0, r + 0.008), (0.022, r + 0.008), (0.026, r)] + hoop(0.27) + hoop(0.61) +
                  [(h - 0.026, r), (h - 0.022, r + 0.008), (h, r + 0.008), (h, r - 0.01), (h - 0.018, r - 0.012)],
                  (0, 0, 0), (0, 0, 1), c, m['drum'])
    bung = common.cylinder('oil drum', (0.17, 0.05, h - 0.018), 0.035, 0.02, c, m['drum'], 12)
    return [common.join('oil drum', [body, bung])]


def steps(c, m):
    """Rolling steps for reaching the engines and the wing: timber stringers, treads and a platform,
    with a handrail, on two wheels, climbing towards +X."""
    n, rise, go = 7, 0.27, 0.15
    top, reach = n * rise, n * go
    wood = []
    for y in (-0.34, 0.34):
        wood.append(common.beam('steps', (-reach / 2 - 0.1, y, 0.02), (reach / 2, y, top - 0.03), 0.045, 0.15, c, m['steps']))
        for x in (reach / 2 + 0.06, reach / 2 + 0.52):
            wood.append(common.beam('steps', (x, y, 0.0), (x, y, top - 0.04), 0.07, 0.07, c, m['steps'], up=Vector((0, 1, 0))))
        wood.append(common.beam('steps', (reach / 2 + 0.06, y, 0.35), (reach / 2 + 0.52, y, top - 0.15), 0.03, 0.07, c, m['steps']))
        wood.append(common.beam('steps', (-reach / 2 + 0.1, y, 0.16), (reach / 2 + 0.52, y, 0.16), 0.04, 0.09, c, m['steps']))
    for i in range(1, n):
        wood.append(aircraft.box('steps', (0.22, 0.64, 0.032), (-reach / 2 - 0.02 + i * go, 0, i * rise - 0.016), c, m['steps']))
    for i in range(4):
        wood.append(aircraft.box('steps', (0.145, 0.78, 0.035), (reach / 2 + 0.03 + 0.15 * i, 0, top - 0.018), c, m['steps']))
    out = [common.join('steps', wood)]
    rails = [common.pipe('steps rail', ((-reach / 2 + 0.2, y, 0.55), (-reach / 2 + 0.2, y, 1.25), (reach / 2, y, top + 0.85),
                                        (reach / 2 + 0.52, y, top + 0.85), (reach / 2 + 0.52, y, top)), 0.016, c, m['frame'])
             for y in (-0.37, 0.37)]
    out.append(common.join('steps rail', rails))
    for y in (-0.44, 0.44):
        out += wheel('steps wheel', (reach / 2 + 0.29, y, 0.17), (0, 1, 0), 0.17, c, m, 6, 0.022)
    return out


def extinguisher(c, m):
    """A fire extinguisher cart: a soda-acid cylinder upright between two tall wheels, with its hose
    and its brass cap, its handle down to the ground behind."""
    out = [turned('extinguisher cart', [(0, 0.14), (0.02, 0.2), (0.06, 0.215), (0.86, 0.215), (0.95, 0.17), (1.0, 0.09)],
                  (0, 0, 0.24), (0, 0, 1), c, m['red'])]
    brass = [turned('extinguisher cart cap', [(0, 0.085), (0.05, 0.09), (0.08, 0.06), (0.09, 0.02)], (0, 0, 1.23), (0, 0, 1), c, m['brass']),
             common.tube('extinguisher cart cap', (-0.13, 0, 1.30), (0.13, 0, 1.30), 0.012, c, m['brass']),
             common.tube('extinguisher cart cap', (0.19, 0.2, 0.60), (0.19, 0.2, 0.86), 0.014, c, m['brass'])]
    out.append(common.join('extinguisher cart cap', brass))
    hose = [common.ring('extinguisher cart hose', (0, 0.245 + 0.032 * k, 0.78), (0, 1, 0), 0.15, 0.016, c, m['rubber']) for k in range(3)]
    hose.append(common.pipe('extinguisher cart hose', ((0.05, 0.05, 1.2), (0.16, 0.2, 1.12), (0.15, 0.3, 0.8)), 0.016, c, m['rubber']))
    out.append(common.join('extinguisher cart hose', hose))
    frame = [common.tube('extinguisher cart frame', (-0.42, 0, 0.42), (0.42, 0, 0.42), 0.02, c, m['frame'])]
    for x in (-0.23, 0.23):
        frame.append(common.pipe('extinguisher cart frame', ((x, 0.1, 0.02), (x, 0.0, 0.42), (x, -0.15, 1.0), (x, -0.45, 1.25)), 0.014, c, m['frame']))
    frame.append(common.tube('extinguisher cart frame', (-0.23, -0.45, 1.25), (0.23, -0.45, 1.25), 0.016, c, m['frame']))
    out.append(common.join('extinguisher cart frame', frame))
    for x in (-0.38, 0.38):
        out += wheel('extinguisher cart wheel', (x, 0, 0.42), (1, 0, 0), 0.42, c, m, 12, 0.02)
    return out


def oil_cart(c, m):
    """An oil cart: a small tank lying on two wheels and a prop, its rotary pump on top, a drip can
    and a funnel beside it."""
    out = [turned('oil cart', [(0, 0.1), (0.03, 0.24), (0.07, 0.27), (0.83, 0.27), (0.87, 0.24), (0.9, 0.1)],
                  (-0.45, 0, 0.62), (1, 0, 0), c, m['grey'])]
    frame = [common.beam('oil cart frame', (-0.62, y, 0.36), (0.55, y, 0.36), 0.04, 0.06, c, m['frame']) for y in (-0.2, 0.2)]
    frame += [common.beam('oil cart frame', (-0.5, y, 0.0), (-0.5, y, 0.36), 0.03, 0.04, c, m['frame'], up=Vector((0, 1, 0))) for y in (-0.2, 0.2)]
    frame.append(common.tube('oil cart frame', (0.15, -0.42, 0.27), (0.15, 0.42, 0.27), 0.018, c, m['frame']))
    frame += [common.beam('oil cart frame', (0.15, y, 0.27), (0.15, y, 0.36), 0.05, 0.03, c, m['frame'], up=Vector((0, 1, 0))) for y in (-0.2, 0.2)]
    out.append(common.join('oil cart frame', frame))
    for y in (-0.38, 0.38):
        out += wheel('oil cart wheel', (0.15, y, 0.27), (0, 1, 0), 0.27, c, m, 8, 0.025)
    pump = [common.cylinder('oil cart pump', (0.1, 0, 0.88), 0.045, 0.22, c, m['brass'], 16),
            common.tube('oil cart pump', (0.1, 0, 1.12), (0.1, 0.12, 1.12), 0.06, c, m['brass'], 20),
            common.tube('oil cart pump', (0.1, 0.15, 1.12), (0.26, 0.15, 1.20), 0.010, c, m['brass']),
            common.tube('oil cart pump', (0.26, 0.15, 1.20), (0.26, 0.24, 1.20), 0.014, c, m['brass'])]
    out.append(common.join('oil cart pump', pump))
    out.append(common.pipe('oil cart hose', ((0.05, 0, 1.1), (-0.15, 0.12, 1.1), (-0.3, 0.29, 0.85), (-0.32, 0.31, 0.5), (-0.25, 0.33, 0.3)),
                           0.016, c, m['rubber']))
    can = [common.cylinder('oil cart can', (-0.2, 0.62, 0), 0.11, 0.2, c, m['grey'], 20),
           common.cone('oil cart can', (-0.2, 0.62, 0.29), 0.025, 0.11, 0.09, c, m['grey'], 20),
           common.tube('oil cart can', (-0.14, 0.62, 0.22), (0.03, 0.66, 0.36), 0.011, c, m['grey'])]
    out.append(common.join('oil cart can', can))
    return out


def chocks(c, m):
    """Timber chocks ahead of and behind each main wheel, each pair roped together outboard."""
    from engines import layout  # it imports aircraft, which imports this package: read at call time
    x, y = layout.WHEELS
    half = layout.TYRE_W / 2 + 0.09
    out = []
    # The wedge, as (distance from under the axle, height): its face just clear of the tyre.
    wedge = ((0.215, 0.0), (0.40, 0.185), (0.48, 0.185), (0.53, 0.0))
    for side in (-1, 1):
        for end in (-1, 1):
            bm = bmesh.new()
            rows = [[bm.verts.new((side * x + dx, y + end * d, z)) for d, z in wedge] for dx in (-half, half)]
            bm.faces.new(rows[0])
            bm.faces.new(list(reversed(rows[1])))
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((rows[0][i], rows[1][i], rows[1][j], rows[0][j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            out.append(common._object('wheel chock', bm, c, m['chock']))
        rx = side * (x + half)
        rope = [(rx - side * 0.02, y + 0.45, 0.10), (rx + side * 0.05, y + 0.45, 0.04), (rx + side * 0.13, y + 0.3, 0.012),
                (rx + side * 0.07, y + 0.05, 0.012), (rx + side * 0.15, y - 0.2, 0.012), (rx + side * 0.06, y - 0.42, 0.03),
                (rx - side * 0.02, y - 0.45, 0.10)]
        out.append(common.pipe('chock rope', rope, 0.011, c, m['rope'], 6))
    return out


def drain(c, m):
    """The drain across the front of the doors: an iron grating in a frame, flush with the apron."""
    half, w = hangar.HALF_W - 2.0, 0.32
    bars = [aircraft.box('apron drain', (2 * half, 0.04, 0.006), (0, DRAIN_Y + s * w / 2, 0.002), c, m['iron']) for s in (-1, 1)]
    bm = bmesh.new()
    k = int(2 * half / 0.06)
    for i in range(k):
        x = -half + (i + 0.5) * 0.06
        bm.faces.new([bm.verts.new((x + dx, DRAIN_Y + dy, 0.003)) for dx, dy in ((-0.013, -w / 2), (0.013, -w / 2), (0.013, w / 2), (-0.013, w / 2))])
    bars.append(common._object('apron drain', bm, c, m['iron']))
    dark = common.quad('apron drain channel', [(-half, DRAIN_Y - w / 2, 0.001), (half, DRAIN_Y - w / 2, 0.001),
                                               (half, DRAIN_Y + w / 2, 0.001), (-half, DRAIN_Y + w / 2, 0.001)], c, m['rubber'])
    return [common.join('apron drain', bars), dark]


def build(place):
    c = place.coll
    m = materials()
    for make, (at, turn) in ((bowser, BOWSER), (steps, STEPS), (extinguisher, EXTINGUISHER), (oil_cart, OIL_CART)):
        common.moved(make(c, m), (*at, 0.0), math.radians(turn))
    for at, turn in DRUMS:
        common.moved(drum(c, m), (*at, 0.0), math.radians(turn))
    chocks(c, m)
    drain(c, m)
