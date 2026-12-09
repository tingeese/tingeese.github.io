"""Tests of the engines package's plumbing in aircraft.py (#32): its collections and build groups,
the lines layer, the engines' stand-ins, the nose engine's size, the propeller discs' retirement,
the checks (check.py) and building one part with the others as placeholders.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_engines.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402

import aircraft  # noqa: E402
from skin.testing import run  # noqa: E402

SCENES = {}


def scene(mode='composite'):
    """The scene, built once for each lines mode."""
    if mode not in SCENES:
        SCENES.clear()  # building a scene resets Blender's data: the old one is gone
        SCENES[mode] = aircraft.build_scene(320, 1, mode, need_faces=False)
    return SCENES[mode]


def find(lc, name):
    if lc.name == name:
        return lc
    return next((hit for c in lc.children if (hit := find(c, name))), None)


def units():
    """The engines' units, by name, from the built scene."""
    return scene().engines


def test_groups():
    scene()
    coll = bpy.data.collections
    skin, engines = set(coll['skin'].all_objects), set(coll['engines'].all_objects)
    airframe, detail = list(coll['engine airframe'].all_objects), list(coll['engine detail'].all_objects)
    assert airframe and detail
    for o in airframe:
        assert o in skin, o.name
    for o in detail:
        assert o in engines, o.name
    package = set(airframe) | set(detail) | set(coll['engine stand-ins'].all_objects) \
        | set(coll['engine fasteners'].all_objects)
    stray = [o.name for o in bpy.data.objects
             if o.name.startswith(('engine_', 'nacelle_', 'gear_', 'prop_')) and o not in package]
    assert not stray, stray


def test_no_disc():
    scene()
    assert 'propeller disc' not in bpy.data.materials
    assert not hasattr(aircraft, 'disc_material')
    assert not [o.name for o in bpy.data.objects if 'disc' in o.name]


def test_detail_left_out():
    for mode in ('composite', 'single'):
        layer = scene(mode).sc.view_layers['lines']
        assert find(layer.layer_collection, 'engine detail').exclude, mode
        assert find(layer.layer_collection, 'engine fasteners').exclude == (mode == 'composite'), mode


def test_standins():
    s = scene()
    assert set(s.engines) == {'nose', 'left', 'right'}
    drawn = set(bpy.data.collections['engines lines'].objects)
    for name, unit in s.engines.items():
        assert unit.standins, name
        for o in unit.standins:
            assert o in drawn, o.name
            assert o.name in bpy.data.collections['engine stand-ins'].objects, o.name
            assert [slot.material.name for slot in o.material_slots] == ['drawn'], o.name


def test_nose_full_size():
    from engines.layout import WASP_R
    from engines.radial import reach
    s = scene()
    cylinders = [o for o in s.engines['nose'].parts if o.get('wasp') == 'cylinder']
    assert cylinders
    across = 2 * max(reach(o) for o in cylinders)
    assert abs(across - 2 * WASP_R) <= 0.03, across


def test_checks():
    from engines import check, gear
    s = scene()
    aircraft.go_to(s.sc, s.stop_frame['engines'])
    obj = bpy.data.objects
    tyre, other, rim = obj['gear_left_tyre'], obj['gear_right_tyre'], obj['gear_left_wheel']
    assert sorted(gear.tyres(), key=lambda o: o.name) == [tyre, other]
    assert check.grounded([tyre, other]) == []
    assert check.joined(tyre, rim)
    assert not check.joined(tyre, other)
    assert check.clear([tyre], [rim], 0.01) == [('gear_left_tyre', 'gear_left_wheel')]
    assert check.clear([tyre], [other], 0.01) == []
    tyre.location.z += 0.05  # off the ground
    bpy.context.view_layer.update()
    try:
        assert check.grounded([tyre]) == ['gear_left_tyre']
    finally:
        tyre.location.z -= 0.05
        bpy.context.view_layer.update()


def test_one_part_with_the_others_as_placeholders():
    from engines import PARTS
    scene()  # the full build: no placeholders
    assert not [o.name for o in bpy.data.objects if 'placeholder' in o]
    SCENES.clear()
    s = aircraft.build_scene(320, 1, need_faces=False, engine_parts=('gear',))
    obj = bpy.data.objects
    marked = {o.name: o['placeholder'] for o in obj if 'placeholder' in o}
    for name in ('gear_left_tyre', 'gear_right_tyre', 'gear_left_shock', 'gear_right_shock'):  # the gear, built by its module
        assert name in obj and name not in marked, name
    assert set(marked.values()) == set(PARTS) - {'gear', 'nose'}  # the nose's placeholder makes nothing
    for name in ('mount_nose', 'nacelle_left', 'engine_nose_cylinders', 'prop_left_blades'):
        assert name in marked, name
    # The scene is whole: three engines, each with its propeller and stand-ins.
    assert set(s.engines) == {'nose', 'left', 'right'}
    assert all(u.prop and u.standins for u in s.engines.values())


run([test_groups, test_no_disc, test_detail_left_out, test_standins, test_nose_full_size, test_checks,
     test_one_part_with_the_others_as_placeholders])
