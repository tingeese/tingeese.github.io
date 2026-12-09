"""Tests of the propellers (#32, blender/engines/propeller.py): the tips at the radius, 3.0 m
across, two alike blades of the wooden propeller's shape, the wood's procedural material and its
brass sheath, the turn about the thrust line, the tips clear of the ground at every turn and of the
airframe, the hub clear of the engine's front cover, one blades object and one hub a unit and their
stand-ins.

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
    """A wooden blade: broader than the metal one (whose chord was 0.20 to 0.24 m, widest a third
    out), widest a little past halfway, 0.24 to 0.27 m there, narrowing to the tip; thick at the
    root (a quarter of the chord or more where the airfoil starts, against the metal blade's 16%);
    twisted 38 degrees near the root to 12 to 15 at the tip."""
    rs = [i / 200 for i in range(60, 200)]
    widest = max(rs, key=propeller.chord)
    assert 0.48 <= widest <= 0.62, widest
    assert 0.24 <= propeller.chord(widest) <= 0.27
    assert propeller.chord(0.95) < propeller.chord(widest) and propeller.chord(0.999) < 0.05
    r0 = propeller.AIRFOIL_FROM / PROP_R
    assert propeller.thickness(r0) >= 0.25 * propeller.chord(r0)
    assert propeller.thickness(0.9) <= 0.09 * propeller.chord(0.9)
    assert 35 <= math.degrees(propeller.twist(0.28)) <= 40
    assert 12 <= math.degrees(propeller.twist(1.0)) <= 15


def test_diameter():
    """3.0 m across (PROP_R, measured on N9637's photograph, Claude, 2026-12-09), the wooden
    propeller's, not the metal one's 2.74; and the wing propellers' discs clear the nose
    propeller's across."""
    assert abs(2 * PROP_R - 3.0) < 1e-9
    nose, left = ENGINES['nose'], ENGINES['left']
    across = abs(left[0] - nose[0]) - 2 * PROP_R
    assert across > 0.05, across
    print(f'  the wing propellers\' discs clear the nose propeller\'s by {across:.2f} m across, '
          f'{nose[1] - left[1]:.2f} m apart along y')


def test_wood():
    """The blades are wood: their material is procedural, the laminations a stripe along the
    thrust line (the object's y, in planks of materials.LAMINATION), with a clear coat, and no
    image anywhere; the brass sheath is in the same material, read from the mesh's 'span' and
    'edge' attributes, along the leading edge and over the tip."""
    from engines import materials
    for unit in scene().engines.values():
        mats = [m for m in unit.blades.data.materials]
        assert [m.name for m in mats] == ['propeller wood'], [m.name for m in mats]
        nodes = mats[0].node_tree.nodes
        assert not [nd for nd in nodes if nd.type == 'TEX_IMAGE']
        kinds = {nd.type for nd in nodes}
        assert {'TEX_NOISE', 'TEX_WHITE_NOISE', 'TEX_COORD', 'ATTRIBUTE', 'BUMP'} <= kinds, kinds
        assert any(nd.type == 'MATH' and nd.operation == 'FLOOR' for nd in nodes)  # the planks
        assert any(nd.type == 'MATH' and nd.operation == 'DIVIDE' and abs(nd.inputs[1].default_value
                                                                       - materials.LAMINATION) < 1e-9 for nd in nodes)
        assert {nd.attribute_name for nd in nodes if nd.type == 'ATTRIBUTE'} >= {'span', 'edge'}
        bsdf = nodes['Principled BSDF']
        assert bsdf.inputs['Coat Weight'].is_linked  # the varnish, off where the brass is
        names = {a.name for a in unit.blades.data.attributes}
        assert {'span', 'edge'} <= names, names


def test_sheath():
    """The sheath covers every point of the tip from SHEATH_TIP out and a strip along the leading
    edge from SHEATH_FROM, on both faces, and nothing of the wood inboard of SHEATH_FROM or back
    from the leading edge; its screws' row stays on it."""
    me = scene().engines['left'].blades.data
    span = [d.value for d in me.attributes['span'].data]
    edge = [d.value for d in me.attributes['edge'].data]
    under = [propeller.sheathed(s_, e) for s_, e in zip(span, edge)]
    tip = [u for u, s_ in zip(under, span) if s_ >= propeller.SHEATH_TIP * PROP_R]
    assert tip and all(tip)
    assert not any(u for u, s_ in zip(under, span) if s_ < propeller.SHEATH_FROM * PROP_R)
    mid = [(e, u) for u, s_, e in zip(under, span, edge) if abs(s_ / PROP_R - 0.7) < 0.03]
    assert any(u for _, u in mid) and not all(u for _, u in mid)  # the strip, and wood behind it
    assert all(u == (e <= propeller.sheath_width(0.7 * PROP_R)) for e, u in mid if abs(e - 0.03) > 0.004)
    assert propeller.SCREW_IN + propeller.SCREW_R < propeller.SHEATH_W[0]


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
        lowest = min(min((turned_by(unit, math.radians(10 * k)) @ p).z for p in tips) for k in range(36))
        assert lowest >= 0.20, (name, lowest)
        print(f'  {name}: the tips pass {lowest:.2f} m over the ground at their lowest')


def test_clear_of_airframe():
    """The disc each propeller sweeps (its blades' thickness either side of the plane of the turn)
    clears the fuselage, the wing and its fairing, the nacelles, their struts and the gear by
    0.25 m or more at E."""
    from engines import check as chk
    from mathutils.bvhtree import BVHTree
    s = scene()
    obj = bpy.data.objects
    others = [o for o in obj if o.type == 'MESH' and not o.hide_render and (
        o.name in ('skin fuselage', 'skin wing', 'skin wing fairing', 'flight deck skin')
        or o.name.startswith(('nacelle_', 'gear_')))]
    assert {'skin fuselage', 'skin wing', 'flight deck skin'} <= {o.name for o in others}
    trees = []
    for o in others:
        pts, faces = chk._evaluated(o)
        if faces:
            trees.append((o.name, BVHTree.FromPolygons(pts, faces)))
    for name, unit in s.engines.items():
        m = unit.prop.matrix_world
        disc = [m @ Vector((r * math.cos(a), t, r * math.sin(a)))
                for r in [0.2 + 0.05 * i for i in range(int((PROP_R - 0.2) / 0.05) + 1)] + [PROP_R]
                for a in (math.radians(5 * k) for k in range(72)) for t in (-0.04, 0.0, 0.04)]
        near = {}
        for oname, tree in trees:
            ds = [hit[3] for hit in (tree.find_nearest(p) for p in disc) if hit[0] is not None]
            near[oname] = min(ds)
        worst = min(near, key=near.get)
        print(f'  {name}: nearest {worst} {near[worst]:.2f} m; the fuselage\'s skin {near["skin fuselage"]:.2f} m, '
              f'the nose\'s {near["flight deck skin"]:.2f} m, the wing\'s {near["skin wing"]:.2f} m')
        assert near[worst] >= 0.25, (name, worst, near[worst])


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


run([test_radius, test_two_blades, test_blade_shape, test_diameter, test_wood, test_sheath,
     test_turns_about_thrust_line, test_clear_of_ground, test_clear_of_airframe,
     test_hub_clear_of_cover, test_one_blades_one_hub, test_standins, test_standin_blades_match, test_no_markings])
