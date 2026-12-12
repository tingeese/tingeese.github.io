"""Tests of the main landing gear (#32, blender/engines/gear.py) and the attitude it sets: each
member's ends meet the nacelle's joints, the fuselage's lower longeron or the axle; the tyres stand
on the ground at rest, and so does the blockout tailwheel once the airframe is pitched up on them;
each wheel is under its wing engine; and the gear's own checks pass. The tyres' relief is cut
into their outline, they wear their own rubber and the drawing draws them plain; each hub's flange
carries its bolts; and no two flat faces along an axle share a plane (#103). In the engine loops the gear
takes the airframe's shake (gear.absorb()): the tyres stay planted, the pistons slide in their
cylinders, the leg and the radius rods stay joined, the loops close, the parts hold still through
each shutter; and outside the loops the gear is exactly where it rests.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_gear.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from engines import check, gear, nacelle  # noqa: E402
from engines.layout import ENGINES  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []
SIDES = ('left', 'right')
TOL = 0.01  # metres: how near a member's end must come to what it is fixed to


def scene():
    """The scene, built once, at D, where the airframe is built and the aircraft rests on its wheels."""
    if not SCENE:
        s = aircraft.build_scene(320, 1, need_faces=False)
        aircraft.go_to(s.sc, s.stop_frame['skin'])
        SCENE.append(s)
    return SCENE[0]


def reaches(o, p):
    """Whether object o's surface comes within TOL of the world point p, or holds it."""
    pts, faces = check._evaluated(o)
    tree = BVHTree.FromPolygons(pts, faces)
    near = tree.find_nearest(p)
    if near[3] is not None and near[3] <= TOL:
        return True
    # Inside: a ray out from p crosses o's surface an odd number of times.
    hits, start = 0, p.copy()
    d = Vector((0.0, 0.0, 1.0))
    while True:
        loc, _, _, _ = tree.ray_cast(start, d)
        if loc is None:
            return hits % 2 == 1
        hits += 1
        start = loc + d * 1e-5


def test_joined():
    s = scene()
    obj = bpy.data.objects
    m = s.att.matrix_world
    longerons = obj['fuselage_lower_longerons']
    for side in SIDES:
        fittings = obj[f'nacelle_{side}_gear_fittings']
        axle = obj[f'gear_{side}_axle']
        joints = nacelle.joints()[side]
        for name, key in (('shock', 'shock'), ('leg', 'leg')):
            member = obj[f'gear_{side}_{name}']
            assert check.joined(member, fittings), f'{member.name} does not meet its nacelle\'s fitting'
            assert reaches(member, m @ joints[key]), f'{member.name} does not reach the {key} joint'
        for name in ('piston', 'leg'):
            member = obj[f'gear_{side}_{name}']
            assert check.joined(member, axle), f'{member.name} does not meet the axle'
        assert check.joined(obj[f'gear_{side}_piston'], obj[f'gear_{side}_shock']), f'gear_{side}_piston is out of its cylinder'
        for which, p in zip(('fore', 'aft'), gear.longeron_ends(side)):
            rod = obj[f'gear_{side}_radius_rod_{which}']
            assert check.joined(rod, longerons), f'{rod.name} does not meet the lower longeron'
            assert check.joined(rod, axle), f'{rod.name} does not meet the axle'
            assert reaches(rod, m @ p), f'{rod.name} does not reach the longeron at {tuple(p)}'
            assert reaches(longerons, m @ p), f'{tuple(p)} is not on the lower longeron'
        for name in ('wheel', 'brake'):
            assert check.joined(obj[f'gear_{side}_{name}'], axle), f'gear_{side}_{name} is not on the axle'
        assert check.joined(obj[f'gear_{side}_tyre'], obj[f'gear_{side}_wheel']), f'gear_{side}_tyre is off its wheel'


def test_grounded():
    scene()
    tyres = gear.tyres()
    assert sorted(o.name for o in tyres) == ['gear_left_tyre', 'gear_right_tyre'], [o.name for o in tyres]
    assert check.grounded(tyres) == []


def test_tailwheel_on_ground():
    scene()
    low = min(p.z for p in check._evaluated(bpy.data.objects['tailwheel'])[0])
    assert abs(low) <= 0.005, low


def test_asphalt_knows_the_contacts():
    """The asphalt comes up to meet the tyres (surroundings.common.contacts()) where they touch the ground."""
    from surroundings import common
    scene()
    tyres = [bpy.data.objects[name] for name in ('gear_left_tyre', 'gear_right_tyre', 'tailwheel')]
    for o in tyres:
        pts = check._evaluated(o)[0]
        z = min(p.z for p in pts)
        low = [p for p in pts if p.z < z + 0.002]
        x, y = (sum((min(p[a] for p in low), max(p[a] for p in low))) / 2 for a in (0, 1))
        off = min(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for cx, cy in common.contacts())
        assert off < 0.05, (o.name, x, y, common.contacts())


def test_wheels_under_engines():
    s = scene()
    to_airframe = s.att.matrix_world.inverted()
    for side in SIDES:
        pts = [to_airframe @ p for p in check._evaluated(bpy.data.objects[f'gear_{side}_tyre'])[0]]
        x = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
        assert abs(x - ENGINES[side][0]) <= 0.15, (side, x)


def test_checks():
    scene()
    assert gear.checks() == []


def test_fairing():
    """The fairing covers the barrel and its gland nut, rounded in below the joint's eye, and the
    polished piston shows below its foot."""
    from engines.gear import BARREL_END, BARREL_R, FAIRING_STATIONS, GLAND, PISTON_R, fairing_section
    sec = fairing_section()
    for h, k, cone in FAIRING_STATIONS:
        if cone == 0 and h >= 0.13:  # round the barrel, or its gland nut
            r = GLAND[0] if h >= BARREL_END else BARREL_R
            for i in range(360):
                a = math.radians(i)
                p = Vector((r * math.cos(a), r * math.sin(a)))
                assert inside(p, [Vector((k * u, k * v)) for u, v in sec]), (h, i)
    assert FAIRING_STATIONS[-1][2] == 1.0
    # The radius rods' fairings cover each tube and its collars, 2.5 to 3 times as deep as the tube.
    rsec = [Vector(p) for p in fairing_section(gear.ROD_FAIRING)]
    r = gear.ROD_R + gear.COLLARS[1]
    for i in range(360):
        a = math.radians(i)
        assert inside(Vector((r * math.cos(a), r * math.sin(a))), rsec), i
    assert 2.5 <= gear.ROD_FAIRING[0] / (2 * gear.ROD_R) <= 3.0
    # and stop short of the rod ends' tapers and of the fork: no point of a rod's object as wide as
    # the fairing within ROD_FAIRING_SHORT of either taper, measured along the rod.
    s = scene()
    obj = bpy.data.objects
    r_end, l_end, l_taper = gear.ROD_END
    for side in SIDES:
        for which, (top, start) in (('fore', ends(side)['radius_rod_fore']), ('aft', ends(side)['radius_rod_aft'])):
            o = obj[f'gear_{side}_radius_rod_{which}']
            to_level = s.att.matrix_world.inverted()
            u = (top - start).normalized()
            n = (top - start).length
            wide = gear.ROD_R + gear.COLLARS[1] + 0.002
            spans = []
            for p in check._evaluated(o)[0]:
                q = to_level @ p - start
                h = q.dot(u)
                if (q - u * h).length > wide and 0.0 < h < n - gear.ROD_FORK[0] * 2:
                    spans.append(h)
            assert spans, o.name
            assert min(spans) >= l_taper + gear.ROD_FAIRING_SHORT - 1e-3, (o.name, min(spans))
            assert max(spans) <= n - l_taper - 0.03 - gear.ROD_FAIRING_SHORT + 1e-3, (o.name, max(spans))
            # The fork, at the longeron's end, is clear of the fairing's end.
            assert n - 2 * gear.ROD_FORK[0] > max(spans) + 0.02, (o.name, max(spans))
    foot = FAIRING_STATIONS[-1][0]
    length = (gear.knuckle_centre(-1) + Vector((0, 0, gear.KNUCKLE[2] - 0.01)) - nacelle.joints()['left']['shock']).length
    assert length - 0.09 - foot > 0.15, 'too little of the piston shows'  # above the fork
    assert BARREL_END + GLAND[1] < FAIRING_STATIONS[3][0] and PISTON_R < BARREL_R


def inside(p, poly):
    """Whether the 2D point p is inside the polygon poly."""
    hits = 0
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y):
            hits += 1
    return hits % 2 == 1


# --- The tyres, the hubs and the axles' ends (#103) --------------------------------------------------
SQUARE = 2 / 2.6  # the tyre's outline's squareness, as #32 drew it: between an ellipse (1) and a box (0)


def on_wheel(p, sgn):
    """The level airframe's point p on the side sgn's wheel: (radius from the axle, across from the
    wheel's middle, outboard positive)."""
    c = gear.wheel_centre(sgn)
    return math.hypot(p.y - c.y, p.z - c.z), sgn * (p.x - c.x)


def outline(n=4000):
    """The tyre's plain outline, (radius, across) round from its tread's middle: a rounded oblong
    from the bead seat to WHEEL_R, TYRE_W across, n points."""
    rc, hh, hw = (gear.BEAD_R + gear.WHEEL_R) / 2, (gear.WHEEL_R - gear.BEAD_R) / 2, gear.TYRE_W / 2
    out = []
    for i in range(n):
        c, sn = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
        out.append((rc + hh * math.copysign(abs(c) ** SQUARE, c), hw * math.copysign(abs(sn) ** SQUARE, sn)))
    return out


def outside(r, u):
    """Above 1 where (radius, across) is outside the tyre's plain outline, 1 on it, below 1 inside."""
    rc, hh, hw = (gear.BEAD_R + gear.WHEEL_R) / 2, (gear.WHEEL_R - gear.BEAD_R) / 2, gear.TYRE_W / 2
    return (abs(r - rc) / hh) ** (2 / SQUARE) + (abs(u) / hw) ** (2 / SQUARE)


def test_tyres_in_their_outline():
    """The tyres' relief is cut into the outline #32 gave them, so what stands on the ground, meets
    the chocks and clears the struts is as it was: the crown at WHEEL_R, the widest point TYRE_W
    across, the bead on the rim at BEAD_R, and no point outside the outline."""
    scene()
    for side, sgn in (('left', -1), ('right', 1)):
        pts = [on_wheel(v.co, sgn) for v in bpy.data.objects[f'gear_{side}_tyre'].data.vertices]
        assert abs(max(r for r, _ in pts) - gear.WHEEL_R) < 1e-5, (side, 'crown', max(r for r, _ in pts))
        for way in (-1, 1):
            assert abs(max(way * u for _, u in pts) - gear.TYRE_W / 2) < 1e-5, (side, 'width', way)
        assert abs(min(r for r, _ in pts) - gear.BEAD_R) < 1e-5, (side, 'bead', min(r for r, _ in pts))
        worst = max(outside(r, u) for r, u in pts)
        assert worst < 1 + 1e-4, (side, worst)


def cuts(half, line):
    """The grooves and channels along half, a tyre's section from the middle of its tread to its
    bead on one side: each as (where along the outline it starts, how deep, how wide its flat
    bottom, how far its wider wall runs along the outline, the radius at its middle), in metres.
    line is the plain outline (outline()), from the same place, the same way round."""
    from mathutils.kdtree import KDTree
    tree = KDTree(len(line))
    for i, (r, u) in enumerate(line):
        tree.insert((r, u, 0.0), i)
    tree.balance()
    step = math.hypot(line[1][0] - line[0][0], line[1][1] - line[0][1])
    at = [0.0]
    for (r0, u0), (r1, u1) in zip(line, line[1:]):
        at.append(at[-1] + math.hypot(r1 - r0, u1 - u0))
    pts = []  # (along the outline, depth below it, radius)
    for r, u in half:
        _, i, d = tree.find((r, u, 0.0))
        pts.append((at[i], d if d > step else 0.0, r))
    assert pts[0][1] == 0.0 and pts[-1][1] == 0.0, 'the section is cut at the middle of its tread or of its bead'
    out, run = [], []
    for k, p in enumerate(pts):
        if p[1] > 0.0005:
            run.append(k)
        elif run:
            deep = max(pts[i][1] for i in run)
            flat = [i for i in run if pts[i][1] > deep - 0.0001]
            walls = (pts[flat[0]][0] - pts[run[0] - 1][0], pts[k][0] - pts[flat[-1]][0])
            out.append((pts[run[0]][0], deep, pts[flat[-1]][0] - pts[flat[0]][0], max(walls),
                        pts[(run[0] + run[-1]) // 2][2]))
            run = []
    return out


def test_tyre_relief():
    """The tyre's section (#103): the tread's middle is a rib, with two grooves each side of it cut
    square, 4 mm deep or more with a flat bottom; each sidewall has a rib at its shoulder, rings and
    a band at its bead, standing between channels 1.5 mm deep or more, five at least; and the
    section is the same both sides."""
    section = gear.tyre_section()
    line = outline()
    k = min(range(len(section)), key=lambda i: abs(section[i][1]) - section[i][0])  # the tread's middle
    assert abs(section[k][0] - gear.WHEEL_R) < 1e-6 and abs(section[k][1]) < 1e-6, section[k]
    section = section[k:] + section[:k]
    assert section[1][1] > 0, 'the section goes round outboard first'
    foot = min(range(len(section)), key=lambda i: abs(section[i][1]) + section[i][0])  # the bead's middle
    halves = (section[:foot + 1], [(r, -u) for r, u in reversed(section[foot:] + section[:1])])
    assert len(halves[0]) == len(halves[1])
    for a, b in zip(*halves):
        assert abs(a[0] - b[0]) < 1e-9 and abs(a[1] - b[1]) < 1e-9, (a, b)
    found = cuts(halves[0], line[:len(line) // 2 + 1])
    shoulder = (gear.BEAD_R + gear.WHEEL_R) / 2 + 0.8 * (gear.WHEEL_R - gear.BEAD_R) / 2  # the tread is above it
    tread = [c for c in found if c[4] > shoulder]
    wall = [c for c in found if c[4] <= shoulder]
    assert len(tread) == 2, tread
    for start, deep, flat, run, _ in tread:
        assert start > 0.005, 'a groove at the crown'
        assert deep >= 0.004 and flat >= 0.003 and run <= 0.001, (start, deep, flat, run)
    assert len(wall) >= 5, wall
    for start, deep, flat, run, _ in wall:
        assert deep >= 0.0015 and flat >= 0.003 and run <= 0.001, (start, deep, flat, run)


def test_tyre_material():
    """The main tyres wear their own rubber, 'gear tyre' (#103): procedural, no image, fading in
    with the skin group; the tailwheel keeps the blockout's plain 'tyre'."""
    scene()
    obj = bpy.data.objects
    for side in SIDES:
        assert [slot.material.name for slot in obj[f'gear_{side}_tyre'].material_slots] == ['gear tyre'], side
    m = bpy.data.materials['gear tyre']
    kinds = {n.bl_idname for n in m.node_tree.nodes}
    assert 'ShaderNodeTexImage' not in kinds and 'ShaderNodeTexNoise' in kinds, sorted(kinds)
    assert 'built' in m.node_tree.nodes, 'the tyres do not fade in with the skin group'
    assert [slot.material.name for slot in obj['tailwheel'].material_slots] == ['tyre']


def test_tyre_standins():
    """The drawing draws each tyre plain (#103): the tyre is in no lines, and a clear stand-in,
    'drawn gear_<side>_tyre', the plain outline pushed out past it, is in the skin group's lines
    and among the engines' stand-ins, so the relief adds no line to the drawing."""
    scene()
    obj, coll = bpy.data.objects, bpy.data.collections
    for side, sgn in (('left', -1), ('right', 1)):
        tyre, standin = obj[f'gear_{side}_tyre'], obj[f'drawn gear_{side}_tyre']
        assert tyre.name not in coll['skin lines'].objects, side
        assert standin.name in coll['skin lines'].objects and standin.name in coll['engine stand-ins'].objects, side
        assert [slot.material.name for slot in standin.material_slots] == ['drawn'], side
        assert not standin.get('tyre'), 'the stand-in would be taken for a tyre'
        assert standin.parent is tyre.parent
        clear = min(outside(*on_wheel(v.co, sgn)) for v in standin.data.vertices)
        assert clear > 1.0, (side, clear)
        low = min(on_wheel(v.co, sgn)[0] for v in standin.data.vertices)
        assert gear.WHEEL_R < max(on_wheel(v.co, sgn)[0] for v in standin.data.vertices) < gear.WHEEL_R + 0.005
        assert low > gear.BEAD_R - 0.005, low
    # They are there while anything is drawn, and go with the engines' stand-ins once nothing is.
    s = scene()
    try:
        for stop, shown in (('skin', True), ('engines', False), ('complete', False)):
            aircraft.go_to(s.sc, s.stop_frame[stop])
            for side in SIDES:
                assert obj[f'drawn gear_{side}_tyre'].hide_render != shown, (side, stop)
    finally:
        aircraft.go_to(s.sc, s.stop_frame['skin'])


def turned(euler):
    """Where a fastener with the 'turn' attribute euler faces: the prototype's z, turned."""
    from mathutils import Euler
    return Euler(euler, 'XYZ').to_matrix() @ Vector((0, 0, 1))


def test_hub_bolts():
    """Each main wheel's hub has a flat flange round its boss with gear.HUB_BOLTS bolts through it
    (#103): their heads outboard on the flange's face, evenly spaced round their circle, their
    washers on the flat, their nuts inside the brake drum. They are fasteners hung from the gear's
    anchor, among 'engine fasteners', which the composite lines leave out."""
    scene()
    obj = bpy.data.objects
    bolts, nuts = obj['gear_bolts'], obj['gear_nuts']
    for o in (bolts, nuts):
        assert o.parent is obj['gear anchor'], o.name
        assert o.name in bpy.data.collections['engine fasteners'].objects, o.name
    count, circle, size = gear.HUB_BOLTS
    lo, hi, face = gear.FLANGE
    washer = 0.72 * size  # the prototype's washer's radius (aircraft._prototype())
    assert lo + 0.002 <= circle - washer and circle + washer <= hi - 0.002, 'the washers overhang the flange'
    for side, sgn in (('left', -1), ('right', 1)):
        wheel = obj[f'gear_{side}_wheel'].data
        tree = BVHTree.FromPolygons([v.co for v in wheel.vertices], [tuple(p.vertices) for p in wheel.polygons])
        c = gear.wheel_centre(sgn)
        turn = bolts.data.attributes['turn'].data
        heads = [(v.co, turned(turn[v.index].vector)) for v in bolts.data.vertices
                 if abs(on_wheel(v.co, sgn)[0] - circle) < 1e-4 and 0 < on_wheel(v.co, sgn)[1] < 0.5]
        assert len(heads) == count, (side, len(heads))
        angles = sorted(math.atan2(p.z - c.z, p.y - c.y) for p, _ in heads)
        for a, b in zip(angles, angles[1:]):
            assert abs(b - a - 2 * math.pi / count) < 1e-4, (side, a, b)
        for p, facing in heads:
            assert abs(on_wheel(p, sgn)[1] - face) < 1e-5, (side, on_wheel(p, sgn))
            assert (facing - Vector((sgn, 0, 0))).length < 1e-4, (side, tuple(facing))
            # The flange is flat under the washer: straight in from outboard, the wheel's surface is
            # the flange's face at the bolt and all round its washer.
            radial = Vector((0, p.y - c.y, p.z - c.z)).normalized()
            round_ = radial.cross(Vector((1, 0, 0)))
            for d in (Vector(), radial * washer, -radial * washer, round_ * washer, -round_ * washer):
                hit = tree.ray_cast(p + d + Vector((sgn * 0.2, 0, 0)), Vector((-sgn, 0, 0)))[0]
                assert hit is not None and abs(on_wheel(hit, sgn)[1] - face) < 1e-5, (side, hit)
        drum = [on_wheel(v.co, sgn)[1] for v in nuts.data.vertices
                if abs(on_wheel(v.co, sgn)[0] - circle) < 1e-4 and -0.5 < on_wheel(v.co, sgn)[1] < 0]
        assert len(drum) == count, (side, len(drum))
        for u in drum:  # the drum, a solid here, runs from 0.05 to 0.125 inboard of the wheel's middle
            assert -0.125 < u - 0.74 * size and u < -0.05, (side, u)


def flats(o, sgn):
    """o's flat faces square to the axle on the side sgn, gathered by the piece of the mesh they
    are on and their place along the axle: {(piece, across in tenths of a millimetre, facing):
    [least radius, most]}, a face round the axle itself reaching in to 0."""
    me = o.data
    piece = list(range(len(me.vertices)))

    def root(i):
        while piece[i] != i:
            piece[i] = piece[piece[i]]
            i = piece[i]
        return i

    for e in me.edges:
        a, b = (root(i) for i in e.vertices)
        piece[a] = b
    out = {}
    for p in me.polygons:
        if abs(p.normal.x) < 0.9999:
            continue
        rs = [on_wheel(me.vertices[i].co, sgn)[0] for i in p.vertices]
        inner = 0.0 if on_wheel(p.center, sgn)[0] < 0.001 else min(rs)
        key = (f'{o.name} {root(p.vertices[0])}', round(on_wheel(p.center, sgn)[1] * 1e4), p.normal.x * sgn > 0)
        span = out.setdefault(key, [inner, max(rs)])
        span[0], span[1] = min(span[0], inner), max(span[1], max(rs))
    return out


def test_no_caps_share_a_plane():
    """Along each axle no two flat faces of different pieces lie in one plane where they overlap
    (#103): the axle's end is inside its nut, short of the nut's face, and the washer and the nut
    are each let into what they sit on. Two faces in one plane are drawn differently by each
    machine's ray tracer (the plan, "The gear's axle differs between the machines")."""
    scene()
    obj = bpy.data.objects
    for side, sgn in (('left', -1), ('right', 1)):
        found = {}
        for name in ('axle', 'wheel', 'brake'):
            found.update(flats(obj[f'gear_{side}_{name}'], sgn))
        keys = sorted(found)
        shared = [(a, b) for i, a in enumerate(keys) for b in keys[i + 1:]
                  if a[0] != b[0] and abs(a[1] - b[1]) < 5  # within half a millimetre
                  and min(found[a][1], found[b][1]) - max(found[a][0], found[b][0]) > 0.001]
        assert not shared, (side, shared)
        # The axle's end is inside the nut: the outermost face on the axle's line is the nut's.
        axle = obj[f'gear_{side}_axle'].data
        far = max(axle.vertices, key=lambda v: (round(on_wheel(v.co, sgn)[1], 5), on_wheel(v.co, sgn)[0]))
        assert on_wheel(far.co, sgn)[0] > gear.AXLE_R + 0.005, 'the axle stands out of its nut'
        rod = [on_wheel(v.co, sgn)[1] for v in axle.vertices if abs(on_wheel(v.co, sgn)[0] - gear.AXLE_R) < 1e-5]
        assert on_wheel(far.co, sgn)[1] - max(rod) >= 0.002, (side, on_wheel(far.co, sgn)[1], max(rod))


# --- The loops (gear.absorb()) ----------------------------------------------------------------------
PLANT = 0.002  # metres: how near the ground each tyre's lowest point stays, and how still its centre
JOIN = 0.001  # metres: how near each member's ends stay to what they are fixed to


def loop_frames(s):
    return [f for lp in s.loops for f in range(lp['first'], lp['last'] + 1)]


def ends(side):
    """The level airframe's points (rest) of each member's two ends on the side: the shock strut's
    joint and foot, the leg's, and each radius rod's longeron end and knuckle end."""
    sgn = -1 if side == 'left' else 1
    j = nacelle.joints()[side]
    k = gear.knuckle_centre(sgn)
    rods = gear.longeron_ends(side)
    start = k + Vector((-sgn * (gear.KNUCKLE[0] - 0.01), 0, 0))
    return {'shock': (j['shock'], k + Vector((0, 0, gear.KNUCKLE[2] - 0.01))),
            'leg': (j['leg'], k + Vector((0, -0.03, 0.03))),
            'radius_rod_fore': (rods[0], start), 'radius_rod_aft': (rods[1], start)}


def state(s):
    """At the current frame, per side: the tyre's lowest point's height and its centre, and each
    member's two ends as its object carries them, with where they should be: the airframe's end
    with the attitude empty, the knuckle's with the tyre."""
    obj = bpy.data.objects
    out = {}
    for side in SIDES:
        sgn = -1 if side == 'left' else 1
        tyre = obj[f'gear_{side}_tyre']
        low = min(p.z for p in check._evaluated(tyre)[0])
        centre = tyre.matrix_world @ gear.wheel_centre(sgn)
        att, ground = s.att.matrix_world, tyre.matrix_world  # the airframe's and the knuckle's frames
        members = {}
        for name, (top, foot) in ends(side).items():
            o = obj[f'gear_{side}_{name}']
            members[name] = ((o.matrix_world @ top, att @ top), (o.matrix_world @ foot, ground @ foot))
        out[side] = (low, centre, members)
    return out


def test_loops_planted():
    """In every loop frame each tyre's lowest point is on the ground and its centre stays where it
    rests but for the tyre's give, straight down, while the aircraft shakes."""
    s = scene()
    sc = s.sc
    sc.frame_set(s.stop_frame['complete (after return)'])  # where the root rests, at the origin
    rest = {side: v[1] for side, v in state(s).items()}
    root0 = bpy.data.objects['aircraft'].matrix_world.translation.copy()
    moved = 0.0
    for f in loop_frames(s):
        sc.frame_set(f)
        moved = max(moved, (bpy.data.objects['aircraft'].matrix_world.translation - root0).length)
        for side, (low, centre, _) in state(s).items():
            assert abs(low) <= PLANT, (side, f, low)
            d = centre - rest[side]
            assert math.hypot(d.x, d.y) <= 1e-4, (side, f, tuple(d))
            assert -gear.SQUASH - 1e-4 <= d.z <= 1e-4, (side, f, d.z)
    assert moved > 0.01, moved
    sc.frame_set(s.stop_frame['skin'])


def test_loops_joined():
    """In every loop frame the shock strut's piston is on its cylinder's axis and inside it, the
    cylinder at its joint and the piston's fork at the knuckle; the leg and each radius rod are
    joined at both ends, stretching at most STRETCH; and the pistons slide."""
    s = scene()
    sc = s.sc
    obj = bpy.data.objects
    travel, stretch = {}, 0.0
    for f in loop_frames(s):
        sc.frame_set(f)
        for side, (_, _, members) in state(s).items():
            for name, ((top, top_want), (foot, foot_want)) in members.items():
                if name == 'shock':
                    continue
                assert (top - top_want).length <= JOIN, (side, name, f, 'airframe', (top - top_want).length)
                assert (foot - foot_want).length <= JOIN, (side, name, f, 'knuckle', (foot - foot_want).length)
                if name.startswith('radius_rod'):
                    # The fairing stays on its rod: every point within its chord of the rod's line.
                    u = (foot - top).normalized()
                    far = max(((p - top) - u * (p - top).dot(u)).length for p in check._evaluated(obj[f'gear_{side}_{name}'])[0])
                    assert far <= gear.ROD_FAIRING[0] * 0.75, (side, name, f, far)
                e = obj[f'gear_{side}_{name} pivot']
                length = (Vector(e['aim']) - e.location).length
                stretch = max(stretch, abs(e.matrix_basis.to_scale().z - 1) * length)
            (top, top_want), _ = members['shock']
            cyl, pis = obj[f'gear_{side}_shock'], obj[f'gear_{side}_piston']
            j, foot_rest = ends(side)['shock']
            # The cylinder at its joint, the piston's fork at the knuckle.
            assert (cyl.matrix_world @ j - s.att.matrix_world @ j).length <= JOIN, (side, f)
            foot = pis.matrix_world @ foot_rest
            assert (foot - obj[f'gear_{side}_tyre'].matrix_world @ foot_rest).length <= JOIN, (side, f)
            # Both on the line from the joint to the knuckle, the piston's top inside the barrel.
            top = cyl.matrix_world @ j
            u = (foot - top).normalized()
            axis = (foot_rest - j).normalized()
            for o in (cyl, pis):
                assert (o.matrix_world.to_3x3() @ axis).normalized().angle(u) < 1e-4, (o.name, f)
            p_top = pis.matrix_world @ (j + axis * gear.PISTON_TOP)
            h = (p_top - top).dot(u)
            assert 0.13 < h < gear.BARREL_END, (side, f, h)
            assert (p_top - top - u * h).length < JOIN, (side, f)
            travel.setdefault(side, []).append((foot - top).length)
    for side, lengths in travel.items():
        assert max(lengths) - min(lengths) > 0.01, (side, max(lengths) - min(lengths))
    print(f'  the leg and radius rods stretch at most {stretch * 1000:.1f} mm; the oleos travel '
          f'{max(max(v) - min(v) for v in travel.values()) * 1000:.1f} mm')
    assert stretch <= STRETCH, stretch
    sc.frame_set(s.stop_frame['skin'])


STRETCH = 0.015  # metres the leg and the radius rods may stretch, at most, to stay on the knuckle


def test_loops_checks():
    """The gear's own checks pass at each loop's highest and lowest frames."""
    s = scene()
    for lp in s.loops:
        frames = range(lp['first'], lp['last'] + 1)
        zs = {}
        for f in frames:
            s.sc.frame_set(f)
            zs[f] = bpy.data.objects['aircraft'].matrix_world.translation.z
        for f in (min(zs, key=zs.get), max(zs, key=zs.get)):
            s.sc.frame_set(f)
            assert gear.checks() == [], (f, gear.checks())
    s.sc.frame_set(s.stop_frame['skin'])


def gear_state():
    """Every keyed value the gear's loops set, at the current frame: the anchor's place, each
    pivot's turn and scale and each tyre's give."""
    obj = bpy.data.objects
    out = list(obj['gear anchor'].location)
    for o in sorted((o for o in bpy.context.scene.objects if o.get('gear_pivot')), key=lambda o: o.name):
        out += list(o.rotation_quaternion) + list(o.scale)
    for side in SIDES:
        out.append(obj[f'gear_{side}_tyre'].data.shape_keys.key_blocks['squash'].value)
    return out


def test_loops_seamless():
    """Each loop's last frame leads into its first as smoothly as its frames lead one to the next,
    for the gear as for the shake."""
    s = scene()
    for lp in s.loops:
        values = []
        for f in range(lp['first'], lp['last'] + 1):
            s.sc.frame_set(f)
            values.append(gear_state())
        steps = [max(abs(a - b) for a, b in zip(values[i], values[i + 1])) for i in range(len(values) - 1)]
        wrap = max(abs(a - b) for a, b in zip(values[-1], values[0]))
        assert wrap <= 1.5 * max(steps), (lp['stop'], wrap, max(steps))
    s.sc.frame_set(s.stop_frame['skin'])


def test_loops_hold_through_shutter():
    """Through every loop frame's shutter the tyres, pistons and members hold still where they are
    at the frame, so only the propellers blur."""
    from engines import spin
    s = scene()
    h = spin.SHUTTER / 2
    names = [f'gear_{side}_{n}' for side in SIDES for n in ('tyre', 'piston', 'shock', 'leg', 'radius_rod_fore')]

    def at(f):
        s.sc.frame_set(math.floor(f), subframe=f - math.floor(f))
        return [bpy.data.objects[n].matrix_world.copy() for n in names] + [gear_state()]

    for f in loop_frames(s):
        mid = at(f)
        for d in (-h, h):
            side = at(f + d)
            for a, b in zip(side[:-1], mid[:-1]):
                assert max(abs(x - y) for ra, rb in zip(a, b) for x, y in zip(ra, rb)) < 1e-5, (f, d)
            assert max(abs(x - y) for x, y in zip(side[-1], mid[-1])) < 1e-5, (f, d)
    s.sc.frame_set(s.stop_frame['skin'])


def test_rest_outside_loops():
    """Outside the loops the gear is exactly where it rests: every gear part's world matrix is the
    attitude empty's (their meshes are in the level airframe's frame), the tyres have not given,
    at every stop and through every move."""
    s = scene()
    obj = bpy.data.objects
    parts = [o for o in s.sc.objects if o.type == 'MESH' and o.name.startswith(('gear_left_', 'gear_right_'))]
    assert len(parts) == 2 * 9, sorted(o.name for o in parts)
    loops = set(loop_frames(s))
    first = min(loops)
    frames = sorted(set(s.stop_frame.values()) | set(range(1, first, 3)) | {first - 1})
    for f in frames:
        s.sc.frame_set(f)
        att = s.att.matrix_world
        for o in parts:
            d = max(abs(x - y) for ra, rb in zip(o.matrix_world, att) for x, y in zip(ra, rb))
            assert d < 1e-4, (o.name, f, d)  # float32, with the root hundreds of metres out in the takeoff
        for side in SIDES:
            assert obj[f'gear_{side}_tyre'].data.shape_keys.key_blocks['squash'].value == 0.0, (side, f)
    assert obj['gear anchor'].matrix_basis == Matrix(), 'the anchor is not back at rest'
    s.sc.frame_set(s.stop_frame['skin'])


def test_loops_start_at_their_stills():
    """At E's and F's stills the aircraft is exactly at the origin, and each loop's first frame is
    its stop's still: the root, the camera, the gear and the propellers."""
    s = scene()
    root = bpy.data.objects['aircraft']
    for lp in s.loops:
        still = s.stop_frame[lp['stop']]
        s.sc.frame_set(still)
        assert tuple(root.matrix_world.translation) == (0.0, 0.0, 0.0), (lp['stop'], tuple(root.matrix_world.translation))
        want = (s.cam.matrix_world.copy(), gear_state(), [u.prop.rotation_euler[1] for u in s.engines.values()])
        s.sc.frame_set(lp['first'])
        assert root.matrix_world.translation.length < 1e-7, (lp['stop'], tuple(root.matrix_world.translation))
        got = (s.cam.matrix_world.copy(), gear_state(), [u.prop.rotation_euler[1] for u in s.engines.values()])
        cam = max(abs(x - y) for ra, rb in zip(got[0], want[0]) for x, y in zip(ra, rb))
        assert cam < 1e-6, (lp['stop'], 'camera', cam)
        assert max(abs(x - y) for x, y in zip(got[1], want[1])) < 1e-6, (lp['stop'], 'gear')
        for a, b in zip(got[2], want[2]):
            d = (a - b) % math.pi  # a two-blade propeller looks the same every half turn
            assert min(d, math.pi - d) < 1e-4, (lp['stop'], 'propeller', a, b)
    s.sc.frame_set(s.stop_frame['skin'])


run([test_joined, test_grounded, test_tailwheel_on_ground, test_asphalt_knows_the_contacts,
     test_wheels_under_engines, test_checks, test_fairing,
     test_tyres_in_their_outline, test_tyre_relief, test_tyre_material, test_tyre_standins, test_hub_bolts,
     test_no_caps_share_a_plane,
     test_loops_planted, test_loops_joined, test_loops_checks, test_loops_seamless, test_loops_hold_through_shutter,
     test_rest_outside_loops, test_loops_start_at_their_stills])
