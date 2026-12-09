"""Tests of the main landing gear (#32, blender/engines/gear.py) and the attitude it sets: each
member's ends meet the nacelle's joints, the fuselage's lower longeron or the axle; the tyres stand
on the ground at rest, and so does the blockout tailwheel once the airframe is pitched up on them;
each wheel is under its wing engine; and the gear's own checks pass.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_gear.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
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
            assert check.joined(member, axle), f'{member.name} does not meet the axle'
        rods = obj[f'gear_{side}_radius_rods']
        assert check.joined(rods, longerons), f'{rods.name} does not meet the lower longeron'
        assert check.joined(rods, axle), f'{rods.name} does not meet the axle'
        for p in gear.longeron_ends(side):
            assert reaches(rods, m @ p), f'{rods.name} does not reach the longeron at {tuple(p)}'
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


run([test_joined, test_grounded, test_tailwheel_on_ground, test_wheels_under_engines, test_checks])
