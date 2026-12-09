"""Tests of the propellers (#32, blender/engines/propeller.py): the tips at the radius, two alike
blades, the turn about the thrust line, the tips clear of the ground at every turn, the hub clear
of the engine's front cover, one blades object and one hub a unit and their stand-ins.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_propeller.py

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
from mathutils.kdtree import KDTree  # noqa: E402

import aircraft  # noqa: E402
from engines import check, propeller  # noqa: E402
from engines.layout import ENGINES, MOUNT_Y, PROP_R  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once, at E, where the engines are landed."""
    if not SCENE:
        s = aircraft.build_scene(320, 1, need_faces=False)
        aircraft.go_to(s.sc, s.stop_frame['engines'])
        SCENE.append(s)
    return SCENE[0]


def attitude():
    return bpy.data.objects['attitude'].matrix_world


def turned_by(unit, angle):
    """Unit's propeller's world matrix with it turned angle about its Y axis, whatever its keys
    have it at: the engine's world matrix (landed at E) and the propeller's offset from it."""
    base = unit.eng.matrix_world @ Matrix.Translation(unit.prop.location)
    return base @ Matrix.Rotation(angle, 4, 'Y')


def test_radius():
    for name, unit in scene().engines.items():
        reach = max(math.hypot(v.co.x, v.co.z) for v in unit.blades.data.vertices)
        assert abs(reach - PROP_R) <= 0.01, (name, reach)
        assert min(v.co.y for v in unit.hub.data.vertices) > -0.15 and max(v.co.y for v in unit.hub.data.vertices) < 0.15


def test_two_blades():
    for name, unit in scene().engines.items():
        for o in (unit.blades, unit.hub):
            pts = [v.co for v in o.data.vertices]
            tree = KDTree(len(pts))
            for i, p in enumerate(pts):
                tree.insert(p, i)
            tree.balance()
            for p in pts:
                _, _, d = tree.find(Vector((-p.x, p.y, -p.z)))  # half a turn about Y
                assert d <= 0.001, (o.name, d)


def test_blade_shape():
    """Widest about a third of the way out, a chord of 0.20 to 0.24 m, narrowing to the tip; twisted
    38 degrees near the root to 12 to 15 at the tip."""
    rs = [i / 200 for i in range(1, 200)]
    widest = max(rs, key=propeller.chord)
    assert 0.30 <= widest <= 0.37, widest
    assert 0.20 <= propeller.chord(widest) <= 0.24
    assert propeller.chord(0.95) < propeller.chord(widest) and propeller.chord(0.999) < 0.05
    assert 35 <= math.degrees(propeller.twist(0.28)) <= 40
    assert 12 <= math.degrees(propeller.twist(1.0)) <= 15


def test_turns_about_thrust_line():
    s = scene()
    for name, unit in s.engines.items():
        hub = attitude() @ Vector(ENGINES[name])
        m = unit.prop.matrix_world
        assert (m.translation - hub).length <= 0.001, name
        axis = m.to_3x3() @ Vector((0, 1, 0))
        thrust = attitude().to_3x3() @ Vector((0, 1, 0))
        assert axis.angle(thrust) < 1e-4, name
        assert abs(unit.prop.location.y - (ENGINES[name][1] - MOUNT_Y[name])) < 1e-6
        assert unit.blades.parent is unit.prop and unit.hub.parent is unit.prop


def test_clear_of_ground():
    for name, unit in scene().engines.items():
        tips = [v.co for v in unit.blades.data.vertices if math.hypot(v.co.x, v.co.z) > PROP_R - 0.02]
        assert tips
        for k in range(36):
            m = turned_by(unit, math.radians(10 * k))
            low = min((m @ p).z for p in tips)
            assert low >= 0.20, (name, k * 10, low)


def test_hub_clear_of_cover():
    for name, unit in scene().engines.items():
        cover = bpy.data.objects[f'engine_{name}_cover']
        assert check.distance(unit.hub, cover) >= propeller.BEHIND_COVER, name
        assert propeller.checks() == []


def test_one_blades_one_hub():
    s = scene()
    for name, unit in s.engines.items():
        assert [o.name for o in unit.prop.children] == [f'prop_{name}_blades', f'prop_{name}_hub'], name
        assert unit.blades.data.users == 1 and unit.hub.data.users == 1
        assert unit.blades.get('motion_blur') and unit.hub.get('motion_blur')  # marked by spin.key()


def test_standins():
    """Two straight blades at rest, level, and a plain barrel, each drawn by its own stand-in."""
    for name, unit in scene().engines.items():
        stand = {o.name: o for o in unit.standins}
        blades = stand[f'drawn prop_{name}_blades']
        assert f'drawn prop_{name}_hub' in stand
        pts = [v.co for v in blades.data.vertices]
        assert abs(max(p.x for p in pts) - PROP_R) <= 0.01 and abs(min(p.x for p in pts) + PROP_R) <= 0.01
        assert max(p.y for p in pts) - min(p.y for p in pts) < 0.05  # flat, in the plane of the turn
        assert len(pts) <= 32
        assert [slot.material.name for slot in blades.material_slots] == ['drawn']


def test_standin_blades_match():
    """The stand-in's blades point where the blades do at the frame the engine lands, before the
    propeller turns (spin.STARTS)."""
    s = scene()
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    try:
        for name, unit in s.engines.items():
            land = math.ceil(aircraft.landing(de['first'], de['last'], aircraft.SLIDE_OFFSETS[name]))
            s.sc.frame_set(land)
            blades = unit.blades
            stand = {o.name: o for o in unit.standins}[f'drawn prop_{name}_blades']
            axis = unit.prop.matrix_world.to_3x3() @ Vector((0, 1, 0))

            def in_plane(v):
                return (v - axis * v.dot(axis)).normalized()
            centre = unit.prop.matrix_world.translation
            tips = [blades.matrix_world @ v.co for v in blades.data.vertices
                    if v.co.x > 0 and math.hypot(v.co.x, v.co.z) > PROP_R - 0.02]
            real = in_plane(sum(tips, Vector()) / len(tips) - centre)
            tip = max((v.co for v in stand.data.vertices if v.co.x > 0), key=lambda c: c.x)
            drawn = in_plane((stand.matrix_world @ tip) - centre)
            assert real.angle(drawn) < 0.06, (name, real.angle(drawn))
            level = in_plane(unit.eng.matrix_world.to_3x3() @ Vector((1, 0, 0)))
            assert real.angle(level) > 0.1, name  # the blades start off level, as spin.STARTS says
    finally:
        aircraft.go_to(s.sc, s.stop_frame['engines'])


def test_no_markings():
    """No lettering: the blades and hub carry no text and no image."""
    for unit in scene().engines.values():
        for o in (unit.blades, unit.hub):
            assert not [n for m in o.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE']


run([test_radius, test_two_blades, test_blade_shape, test_turns_about_thrust_line, test_clear_of_ground,
     test_hub_clear_of_cover, test_one_blades_one_hub, test_standins, test_standin_blades_match, test_no_markings])
