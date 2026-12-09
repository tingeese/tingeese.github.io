"""Tests of the nacelles, their struts and gauges, and the engine mounts (#32,
blender/engines/nacelle.py): the struts end on the wing's spars, the fuselage's lower longerons and
the nacelles' frames; each mount waits at its engine's mount face, and the engine seats on it; the
gauges face the nearer seated pilot, who sees them; no strut crosses a luggage bay's door; the
exhaust pipes take on the engines' outlets; nothing of the airframe stands in an engine's way as it
slides down, and the engines slide past the wing's leading edge; and the gear's joints are on the
nacelles' undersides.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_nacelle.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from engines import check, nacelle  # noqa: E402
from engines.layout import ENGINES, MOUNT_Y, WASP_R  # noqa: E402
from flight_deck.layout import EYE_C  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []
SLIDE_MARGIN = 0.02  # metres an engine's back clears the wing's leading edge by, at least
SIDES = ('left', 'right')


def scene():
    """The scene, built once, at D, where the airframe is built and the engines are not yet hung."""
    if not SCENE:
        s = aircraft.build_scene(320, 1, need_faces=False)
        aircraft.go_to(s.sc, s.stop_frame['skin'])
        SCENE.append(s)
    return SCENE[0]


def airframe_points(o):
    """o's evaluated vertices in the level airframe's frame (the attitude empty's)."""
    to_airframe = bpy.data.objects['attitude'].matrix_world.inverted()
    return [to_airframe @ p for p in check._evaluated(o)[0]]


def struts(side):
    obj = bpy.data.objects
    return [o for o in obj if o.name.startswith(f'nacelle_{side}_strut_') or o.name == f'nacelle_{side}_brace']


def test_struts_joined():
    scene()
    obj = bpy.data.objects
    wing, fuselage = obj['wing_spar_chords'], obj['fuselage_lower_longerons']
    for side in SIDES:
        frames = obj[f'nacelle_{side}_frames']
        found = struts(side)
        assert len(found) == 5, [o.name for o in found]  # four to the wing, one to the fuselage
        to_wing = [o for o in found if check.joined(o, wing)]
        to_fuselage = [o for o in found if check.joined(o, fuselage)]
        assert len(to_wing) == 4, [o.name for o in to_wing]
        assert [o.name for o in to_fuselage] == [f'nacelle_{side}_brace'], [o.name for o in to_fuselage]
        for o in found:
            assert check.joined(o, frames), f'{o.name} does not meet its nacelle\'s frames'


def test_mounts_wait():
    s = scene()
    obj = bpy.data.objects
    airframe = bpy.data.collections['engine airframe'].all_objects
    for name, (x, _, z) in ENGINES.items():
        mount = obj[f'mount_{name}']
        assert mount.name in airframe, name
        assert mount.type == 'MESH', name
        pts = airframe_points(mount)
        front = max(p.y for p in pts)
        assert abs(front - MOUNT_Y[name]) <= 0.005, (name, front)
        # Its ring round the thrust line.
        face = [p for p in pts if p.y > MOUNT_Y[name] - 0.04]
        cx = (min(p.x for p in face) + max(p.x for p in face)) / 2
        cz = (min(p.z for p in face) + max(p.z for p in face)) / 2
        assert abs(cx - x) <= 0.005 and abs(cz - z) <= 0.005, (name, cx, cz)
    # Hung, each engine seats on its mount.
    aircraft.go_to(s.sc, s.stop_frame['engines'])
    try:
        for name in ENGINES:
            assert check.joined(obj[f'mount_{name}'], obj[f'engine_{name}_crankcase'], 0.002), name
    finally:
        aircraft.go_to(s.sc, s.stop_frame['skin'])


def gauges():
    with open(os.path.join(os.path.dirname(HERE), 'flight_deck', 'instruments.json')) as fh:
        return [i for i in json.load(fh)['instruments'] if i['where'] == 'nacelle']


def dial(o):
    """o's dial: its centre, its normal and its diameter, from the faces in its face material, in
    the level airframe's frame."""
    m = bpy.data.objects['attitude'].matrix_world.inverted() @ o.matrix_world
    normal, centre, area = Vector(), Vector(), 0.0
    for f in o.data.polygons:
        if o.material_slots[f.material_index].material.name.endswith(' face'):
            normal += (m.to_3x3() @ f.normal) * f.area
            centre += (m @ f.center) * f.area
            area += f.area
    assert area > 0, f'{o.name} has no dial'
    return centre / area, normal.normalized(), 2 * math.sqrt(area / math.pi)


def test_gauges_face_windscreen():
    scene()
    listed = gauges()
    assert {i['id'] for i in listed} >= {f'nacelle_{side}_oil_press' for side in SIDES}
    for inst in listed:
        o = bpy.data.objects[inst['id']]
        assert o.name in bpy.data.collections['engine airframe'].all_objects, o.name
        side = 'left' if '_left_' in inst['id'] else 'right'
        centre, normal, diameter = dial(o)
        assert abs(diameter / 0.92 - inst['d']) < 0.01, (o.name, diameter)  # the dial is 0.92 of the bezel
        for eye, limit in ((nacelle.pilot_eye(side), 15), (Vector(EYE_C), 30)):
            angle = math.degrees(normal.angle(eye - centre))
            assert angle <= limit, (o.name, tuple(eye), angle)


def test_pilots_see_gauges():
    """Each seated pilot sees the dials of the nearer engine's gauges: nothing the scene shows
    (glass and the drawing's clear stand-ins aside) lies between the eye and a dial's centre. And
    the test can fail: camera C's eye, behind the side windows, does not see them."""
    scene()
    for inst in gauges():
        o = bpy.data.objects[inst['id']]
        side = 'left' if '_left_' in inst['id'] else 'right'
        centre, normal, _ = dial(o)
        hit = nacelle.sight(nacelle.pilot_eye(side), centre + normal * 0.0004, skip=(o.name,))  # its needle aside
        assert hit is None, (o.name, hit)
        assert nacelle.sight(Vector(EYE_C), centre + normal * 0.0004, skip=(o.name,)) is not None, o.name


def test_luggage_bay_clear():
    scene()
    # The bay's door, as wing_structure() builds it: in the bay just outboard of each nacelle,
    # between the second and third spars, its frame inside the bay's spars and ribs by a spar's
    # chord (its corners' low()). The rear outboard strut ends under the bay's inboard rib, at the
    # second spar, so it may meet the bay's corner but not the door.
    half = aircraft.SPAN / 2
    end = half - aircraft.TIP_ROUND
    n = max(2, round(2 * end / aircraft.SPAR_BAY))
    xs = [-end + 2 * end * i / n for i in range(n + 1)]
    x0 = min(x for x in xs if x > aircraft.ENGINE_X + 0.5)
    x1 = min(x for x in xs if x > x0)
    y_front = aircraft.wing_point(x0, aircraft.SPARS[1], 'lower').y
    y_back = aircraft.wing_point(x0, aircraft.SPARS[2], 'lower').y
    m = aircraft.SPAR_CHORD
    x0, x1 = x0 + m, x1 - m
    y_front -= m
    y_back += m
    for side, sign in zip(SIDES, (-1, 1)):
        lo, hi = sorted((sign * x0, sign * x1))
        for o in struts(side):
            pts = airframe_points(o)
            ax0, ax1 = min(p.x for p in pts), max(p.x for p in pts)
            ay0, ay1 = min(p.y for p in pts), max(p.y for p in pts)
            crosses = ax1 > lo and ax0 < hi and ay1 > y_back and ay0 < y_front
            assert not crosses, o.name


def test_exhaust_pipes_take_on_outlets():
    from engines.radial import OUTLET_R, outlet_end
    scene()
    for side in SIDES:
        pipe = bpy.data.objects[f'exhaust_pipe_{side}']
        assert pipe.name in bpy.data.collections['engine airframe'].all_objects
        end = outlet_end(side)
        pts = airframe_points(pipe)
        mouth = [p for p in pts if p.y > MOUNT_Y[side] - 0.002]
        assert mouth, side
        assert max(p.y for p in pts) <= MOUNT_Y[side] + 0.002, side
        # Its flange's face in the mount face, round the bore, which is the stub's less the wall,
        # and wider than the stub, which lands on it.
        rs = [(Vector((p.x, p.z)) - Vector((end.x, end.z))).length for p in mouth]
        assert abs(min(rs) - (OUTLET_R - nacelle.EXHAUST_WALL)) <= 0.002, (side, min(rs))
        assert max(rs) >= OUTLET_R + 0.01, (side, max(rs))
        # It runs aft, clear of its nacelle's fairing.
        assert min(p.y for p in pts) < MOUNT_Y[side] - 1.0, side
        assert check.clear([pipe], [bpy.data.objects[f'nacelle_{side}']], 0.02) == [], side
        # #31's staining under the wing starts behind the pipe's end (test_engines.py checks it).


def first_hit(start, direction, distance=5.0):
    """The first thing the scene shows along a ray from start (level airframe coordinates): its
    object's name and the point hit, in the level airframe's frame; or None. What does not render,
    glass and the drawing's clear stand-ins are seen through, as nacelle.sight() sees through them."""
    sc = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.objects['attitude'].matrix_world
    a, d = m @ Vector(start), (m.to_3x3() @ Vector(direction)).normalized()
    left = distance
    while left > 1e-4:
        hit, loc, _, idx, ob, _ = sc.ray_cast(deps, a, d, distance=left)
        if not hit:
            return None
        mat = None
        if 0 <= idx < len(ob.data.polygons) and ob.material_slots:
            slot = ob.material_slots[min(ob.data.polygons[idx].material_index, len(ob.material_slots) - 1)]
            mat = slot.material.name.split(' (')[0] if slot.material else None
        if not (ob.original.hide_render or mat in ('glass', 'skin glass', 'drawn')):
            return ob.original.name, m.inverted() @ loc
        step = (loc - a).length + 1e-4
        left -= step
        a = a + d * step
    return None


def test_firewall_closes_front():
    """Seen from ahead through the fairing's open front (the engine not yet hung), every ray meets
    the nacelle's own parts no deeper than its firewall, never the cabin or the wing beyond; and
    between the mount's tubes it is the firewall it meets."""
    scene()
    for side in SIDES:
        x, _, z = ENGINES[side]
        y0 = MOUNT_Y[side]
        wall = y0 - nacelle.FIREWALL_BACK - 0.01
        on_wall = 0
        for r in (0.10, 0.30, 0.40):
            for k in range(24):
                a = 2 * math.pi * (k + 0.5) / 24
                start = Vector((x + r * math.sin(a), y0 + 0.5, z + r * math.cos(a)))
                hit = first_hit(start, (0, -1, 0))
                assert hit is not None, (side, r, k)
                name, p = hit
                assert p.y >= wall, (side, r, k, name, round(p.y, 3))
                assert not name.startswith(('wing', 'fuselage', 'cabin')), (side, r, k, name)
                on_wall += name == f'nacelle_{side}_firewall'
        assert on_wall >= 24, (side, on_wall)


def test_fairing_lip_rolled():
    """The fairing's front edge is rolled over a wire onto a front frame, not a bare sheet's edge:
    rays from ahead up to 9 mm inside the fairing's outer radius at the front meet the rolled lip
    within 15 mm of the mount face."""
    scene()
    for side in SIDES:
        x, _, z = ENGINES[side]
        y0 = MOUNT_Y[side]
        for d in (0.002, 0.005, 0.008):
            r = nacelle.FRONT_R - d
            for k in range(24):
                a = 2 * math.pi * (k + 0.25) / 24
                hit = first_hit(Vector((x + r * math.sin(a), y0 + 0.3, z + r * math.cos(a))), (0, -1, 0))
                assert hit is not None, (side, d, k)
                name, p = hit
                assert name.startswith(f'nacelle_{side}') and p.y >= y0 - 0.015, (side, d, k, name, round(p.y, 3))


def pipe_ray(o, start, direction):
    """The first face of o (evaluated, in the level airframe's frame) along a ray: the distance to
    it, its material's name and whether it faces the ray; or None."""
    tree = BVHTree.FromPolygons(airframe_points(o), check._evaluated(o)[1])
    loc, normal, idx, dist = tree.ray_cast(Vector(start), Vector(direction).normalized())
    if loc is None:
        return None
    mat = o.material_slots[o.data.polygons[idx].material_index].material.name.split(' (')[0]
    return dist, mat, normal.dot(Vector(direction)) < 0


def test_exhaust_pipe_has_bore():
    """Each exhaust pipe is a tube with a wall, not a solid rod: looking down its bore from either
    open end a ray meets its sooted inside, deep in, not a cap at the mouth; and its wall is at
    least 1.5 mm thick."""
    from engines.radial import OUTLET_R
    scene()
    for side in SIDES:
        pipe = bpy.data.objects[f'exhaust_pipe_{side}']
        pts = nacelle.exhaust_path(side)
        for end, inward in ((pts[-1], (pts[-2] - pts[-1]).normalized()), (pts[0], (pts[1] - pts[0]).normalized())):
            # From 5 cm outside the mouth, 0.3 of the radius off the axis, down the bore.
            off = inward.cross(Vector((1, 0, 0))).normalized() * (0.3 * OUTLET_R)
            hit = pipe_ray(pipe, end - inward * 0.05 + off, inward)
            assert hit is not None, side
            dist, mat, facing = hit
            assert dist > 0.12, (side, round(dist, 3), mat)
            assert mat == 'exhaust soot' and facing, (side, mat, facing)
        # The wall's thickness 0.15 m in from the open end: out from the axis to the inside, and on
        # to the outside.
        a = pts[-1] + (pts[-2] - pts[-1]).normalized() * 0.15
        out = (pts[-2] - pts[-1]).normalized().cross(Vector((0, 0, 1))).normalized()
        inner = pipe_ray(pipe, a, out)
        assert inner is not None, side
        outer = pipe_ray(pipe, a + out * (inner[0] + 1e-4), out)
        assert outer is not None, side
        assert outer[0] >= 0.0015 - 1e-4, (side, outer[0])
        assert abs(inner[0] + outer[0] - OUTLET_R) < 0.003, (side, inner[0], outer[0])


def test_engine_path_clear():
    scene()
    for name, (x, _, z) in ENGINES.items():
        reach = WASP_R + 0.15  # the ring cowl and more
        for o in bpy.data.collections['engine airframe'].all_objects:
            if o.type != 'MESH':
                continue
            hit = [p for p in airframe_points(o)
                   if p.y > MOUNT_Y[name] + 0.001 and abs(p.x - x) < reach and p.z > z - reach]
            assert not hit, (name, o.name, hit[0])


def test_slide_clears_wing():
    """The look of each engine's way in, which Robert accepted: where it turns to move aft
    (aircraft.slide(), SLIDE_AHEAD ahead of its place at E), every part of it and its propeller
    is ahead of the wing's leading edge over the span it covers, by SLIDE_MARGIN, so it is seen to
    come down in front of the wing and then move back onto its mount. Its cowling's halves are left
    out: they come straight down onto their place, not ahead of it. Not a clearance: parts may pass
    through the airframe on the way in (Robert, 2026-12-09)."""
    s = scene()
    aircraft.go_to(s.sc, s.stop_frame['engines'])
    try:
        to_airframe = bpy.data.objects['attitude'].matrix_world.inverted()
        for name, unit in s.engines.items():
            pts = []
            for o in unit.parts:
                if o.type != 'MESH' or o.name.startswith(f'engine_{name}_cowl_'):
                    continue
                m = to_airframe @ o.matrix_world
                n = len(o.data.vertices)
                co = np.empty(3 * n)
                o.data.vertices.foreach_get('co', co)
                co = co.reshape(n, 3) @ np.array(m.to_3x3()).T + np.array(m.translation)
                pts.append(co)
            pts = np.concatenate(pts)
            x0, x1 = pts[:, 0].min(), pts[:, 0].max()
            le = max(aircraft.wing_at(x)[0] for x in np.linspace(x0, x1, 41))
            aft = pts[:, 1].min() + aircraft.SLIDE_AHEAD[name]
            assert aft >= le + SLIDE_MARGIN, (name, round(float(aft), 4), round(le, 4))
    finally:
        aircraft.go_to(s.sc, s.stop_frame['skin'])


def test_gear_joints():
    scene()
    joints = nacelle.joints()
    assert set(joints) == set(SIDES)
    for side in SIDES:
        assert set(joints[side]) == {'leg', 'shock'}, joints[side]
        fittings = bpy.data.objects[f'nacelle_{side}_gear_fittings']
        tree = BVHTree.FromPolygons(airframe_points(fittings), check._evaluated(fittings)[1])
        under = min(p.z for p in airframe_points(bpy.data.objects[f'nacelle_{side}']))
        for key, p in joints[side].items():
            p = Vector(p)
            assert abs(p.x - ENGINES[side][0]) < 0.01, (side, key)
            assert p.z < ENGINES[side][2] - 0.3, (side, key)  # on the underside
            assert p.z > under - 0.15, (side, key)
            near = tree.find_nearest(p)[3]
            assert near is not None and near <= 0.01, (side, key, near)


def test_checks():
    s = scene()
    assert nacelle.checks() == []
    aircraft.go_to(s.sc, s.stop_frame['engines'])  # with the engines hung, round the nose's mount
    try:
        assert nacelle.checks() == []
    finally:
        aircraft.go_to(s.sc, s.stop_frame['skin'])


run([test_struts_joined, test_mounts_wait, test_gauges_face_windscreen, test_pilots_see_gauges,
     test_luggage_bay_clear, test_exhaust_pipes_take_on_outlets, test_firewall_closes_front, test_fairing_lip_rolled,
     test_exhaust_pipe_has_bore, test_engine_path_clear, test_slide_clears_wing,
     test_gear_joints, test_checks])
