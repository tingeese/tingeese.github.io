"""Tests of the surroundings' materials (#81): the shared wear and relief helpers on Nodes, and the
swatches that show each material (swatches.py).

    blender -b --factory-startup --python-exit-code 1 --python blender/surroundings/test_materials.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402

from surroundings import common  # noqa: E402
from skin.testing import run  # noqa: E402


def test_helpers_build():
    n = common.Nodes('t')
    vec = n.coords('Object')
    results = {
        'fbm': n.fbm(vec, (1.0, 4.0, 16.0), (1.0, 0.5, 0.25)),
        'box': n.box(lambda v: n.noise(v, 3.0), 2.0),
        'edges': n.edges(0.02),
        'cavity': n.cavity(0.1),
        'facing_up': n.facing_up(),
        'streaks': n.streaks(vec, 4.0, 2.0),
        'pools': n.pools(vec, 0.5, 0.6),
    }
    for name, sock in results.items():
        assert isinstance(sock, bpy.types.NodeSocket), name


def test_displace_sets_both():
    n = common.Nodes('d')
    n.displace(n.noise(n.coords('Object'), 5.0), 0.05)
    assert n.m.displacement_method == 'BOTH'
    assert n.out.inputs['Displacement'].is_linked


def _concrete_calls():
    """Every call the places make to common.concrete(), copied from their modules."""
    from surroundings import runway
    return [
        common.concrete('workshop floor', (0.55, 0.54, 0.51), stains=0.55, joints=(4.4, 4.4, 0.012)),
        common.concrete('workshop plinth', (0.6, 0.59, 0.56), stains=0.1),
        common.concrete('hangar plinth', (0.6, 0.59, 0.56), stains=0.2),
        common.concrete('hangar floor', (0.58, 0.57, 0.54), stains=0.6, joints=(6.0, 6.0, 0.015)),
        common.concrete('apron concrete', (0.64, 0.63, 0.59), stains=0.45, joints=(7.5, 7.5, 0.02)),
        common.concrete('runway concrete', (0.66, 0.65, 0.61), scale=1.0, stains=0.25,
                        joints=runway.SLAB, tracks=runway.TRACKS),
    ]


def test_concrete_builds_as_called():
    for m in _concrete_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_concrete_relief_and_chipped_joints():
    for m in _concrete_calls():
        assert m.displacement_method == 'BOTH', m.name
        assert m.node_tree.nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        disp = [nd for nd in m.node_tree.nodes if nd.type == 'DISPLACEMENT']
        assert disp and abs(disp[0].inputs['Scale'].default_value - 0.004) < 1e-6, m.name
        if 'floor' in m.name or 'apron' in m.name or 'runway' in m.name:  # the calls with joints
            assert any(nd.type == 'BEVEL' for nd in m.node_tree.nodes), f'{m.name}: no Bevel node'


def _brick_calls():
    """Every call the places make to common.brick(), copied from their modules."""
    return [
        common.brick('workshop brick', 'yz'),
        common.brick('workshop brick across', 'xz'),
    ]


def test_brick_builds_as_called():
    for m in _brick_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_brick_mortar_recessed():
    for m in _brick_calls():
        assert m.displacement_method == 'BOTH', m.name
        assert m.node_tree.nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        disp = [nd for nd in m.node_tree.nodes if nd.type == 'DISPLACEMENT']
        assert disp and disp[0].inputs['Scale'].default_value >= 0.004, m.name


def test_brick_openings_match_the_workshop():
    """The brick stains under the workshop's windows and from its eaves, so it keeps their places."""
    from surroundings import workshop
    assert common.BRICK_SILL == workshop.SILL
    assert common.BRICK_TOP == workshop.EAVE
    assert common.BRICK_BAY == workshop.BAY
    assert abs((workshop.window_y(0) - common.BRICK_WINDOW['yz']) % workshop.BAY) < 1e-9
    assert abs((-17.6 - common.BRICK_WINDOW['xz']) % workshop.BAY) < 1e-9  # the south wall's first window


def test_every_material_has_a_swatch():
    from surroundings import swatches
    kinds = ('concrete', 'brick', 'timber', 'paint', 'steel', 'corrugated', 'glass', 'grass')
    # Each make() is matched by the names its code calls: common.steel(...) names 'steel'.
    seen = set()
    for entry in swatches.SWATCHES:
        names = set(entry['make'].__code__.co_names)
        seen |= {k for k in kinds if k in names}
        m = entry['make']()
        assert isinstance(m, bpy.types.Material), entry['name']
    missing = [k for k in kinds if k not in seen]
    assert not missing, f'no swatch calls {", ".join(missing)}'


if __name__ == '__main__':
    run([test_helpers_build, test_displace_sets_both, test_concrete_builds_as_called,
         test_concrete_relief_and_chipped_joints, test_brick_builds_as_called, test_brick_mortar_recessed,
         test_brick_openings_match_the_workshop, test_every_material_has_a_swatch])
