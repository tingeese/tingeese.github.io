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
    run([test_helpers_build, test_displace_sets_both, test_every_material_has_a_swatch])
