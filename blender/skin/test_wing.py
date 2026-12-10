"""Tests of the wing's and the tail's corrugated skin (#31, blender/skin/wing.py): their size, the
drawing's stand-ins round them, the structure inside them, and the corrugation's depth.

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_wing.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from skin import check, wing  # noqa: E402
from skin.testing import run  # noqa: E402

NAMES = ('skin wing', 'skin tailplane', 'skin elevator_left', 'skin elevator_right', 'skin fin', 'skin rudder')
SCENE = []


def scene():
    """The scene with the wing's and the tail's skin, and the fuselage's round the tail's and the
    wing's fittings inside it, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, 'composite', need_faces=False, skin_parts=['fuselage', 'wing']))
    return SCENE[0]


def skins():
    scene()
    return [bpy.data.objects[n] for n in NAMES]


def test_built_with_the_skin_metal():
    for o in skins():
        assert o.name in bpy.data.collections['corrugated skin'].objects, o.name
        assert [m.name for m in o.data.materials] == ['skin metal'], o.name
        assert any(m.type == 'SOLIDIFY' for m in o.modifiers), o.name


def test_size():
    total = sum(len(o.data.vertices) for o in skins())
    assert total < 500_000, total


def test_inside_the_standins():
    scene()
    rivets = [o for o in bpy.data.collections['skin fasteners'].all_objects if o.type == 'MESH']
    assert rivets, 'the spars have their rows of rivets'
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    bad = check.covered(skins() + rivets, standins)
    assert bad == [], bad


def test_structure_inside():
    scene()
    structure = [o for o in bpy.data.collections['structure'].all_objects
                 if o.type == 'MESH' and o.name.startswith(('wing_', 'tail_'))]
    assert len(structure) > 10
    skins_now = list(bpy.data.collections['corrugated skin'].all_objects)
    bad = check.clearance(skins_now, structure)
    assert bad == [], bad


def test_corrugation_depth():
    """Crest to trough across the wing's upper surface at half chord, at x 7.0: DEPTH, give or
    take a millimetre. Measured by rays down onto the skin (in the level airframe's frame, the
    mesh's own), less the smooth surface's own slope."""
    scene()
    me = bpy.data.objects['skin wing'].data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    heights = []
    for k in range(-40, 41):  # 80 mm: two ridges
        x = 7.0 + k * 0.001
        p = aircraft.wing_point(x, 0.5, 'upper')
        hit, _, _, _ = tree.ray_cast(Vector((x, p.y, p.z + 0.5)), Vector((0, 0, -1)))
        assert hit is not None, x
        heights.append(hit.z - p.z)
    depth = max(heights) - min(heights)
    assert 0.009 <= depth <= 0.011, depth
    assert min(heights) > -0.0005, 'the troughs lie on the smooth surface, the crests outside it'


def loft_point(x, share, surface):
    """A point on today's smooth wing, as its loft has it: straight between its sections."""
    xs = aircraft.wing_stations()
    i = max(j for j in range(len(xs) - 1) if xs[j] <= x) if x < xs[-1] else len(xs) - 2
    t = (x - xs[i]) / (xs[i + 1] - xs[i])
    return aircraft.wing_point(xs[i], share, surface).lerp(aircraft.wing_point(xs[i + 1], share, surface), t)


def test_leading_edge_and_tips_smooth():
    """The wing's sheet ahead of 10% of the chord, and within 0.05 m of its tips, is smooth: on
    today's surface, which the corrugation elsewhere stands out from. Tested at the loft's chord
    shares, where both surfaces have their lines."""
    scene()
    me = bpy.data.objects['skin wing'].data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    half = aircraft.SPAN / 2

    def off(x, share, surface):
        return tree.find_nearest(loft_point(x, share, surface))[3]
    for surface in ('upper', 'lower'):
        for x in [7.0 + k * 0.005 for k in range(16)]:
            for share in aircraft.CHORD_SAMPLES[1:4]:  # up to 8.4% of the chord
                assert off(x, share, surface) < 0.0005, (surface, x, share)
        for sign in (-1, 1):
            for share in aircraft.CHORD_SAMPLES[6:11:2]:  # 31%, 50% and 69%
                for dx in (0.0, 0.02, 0.04):
                    assert off(sign * (half - dx), share, surface) < 0.0005, (surface, sign, share, dx)
    # and away from them it is corrugated: a crest within every ridge's width
    assert max(off(7.0 + k * 0.005, 0.5, 'upper') for k in range(8)) > 0.008


def test_the_fairing_closes_the_wing_root():
    """The wing-root fairing is smooth sheet in the skin metal, with its rivets and its stand-in
    in the drawing. Since #76 the flight deck's roof climbs to the wing's leading edge and runs
    just inside its underside aft of it, so there is no wedge between them for the fairing to
    close, as there was: the wing's fittings on the fuselage are under the roof, and from each a
    ray out to either side or up meets the skin."""
    s = scene()
    f = bpy.data.objects['skin wing fairing']
    assert f.name in bpy.data.collections['corrugated skin'].objects
    assert [m.name for m in f.data.materials] == ['skin metal']
    assert any(m.type == 'SOLIDIFY' for m in f.modifiers)
    standin = bpy.data.objects['wing fairing']
    assert standin.name in bpy.data.collections['skin stand-ins'].objects
    assert check.covered([f], [standin]) == []
    deps = bpy.context.evaluated_depsgraph_get()
    m = s.att.matrix_world
    inv = m.inverted()

    def tree(objs):
        pts, faces = [], []
        for o in objs:
            me = o.evaluated_get(deps).to_mesh()
            faces += [tuple(i + len(pts) for i in p.vertices) for p in me.polygons]
            pts += [inv @ (o.matrix_world @ v.co) for v in me.vertices]
            o.evaluated_get(deps).to_mesh_clear()
        return BVHTree.FromPolygons(pts, faces)
    skins_now = [o for o in bpy.data.collections['corrugated skin'].all_objects if o.type == 'MESH']
    deck = [o for o in bpy.data.collections['flight deck corrugated'].objects if o.type == 'MESH']
    closed = tree(skins_now + deck)
    fittings = bpy.data.objects['wing_fuselage_fittings'].data.vertices
    ahead = [v.co for v in fittings if v.co.y > 1.62]  # the fittings ahead of the cabin roof, under the flight deck's
    assert ahead
    for p in ahead:
        for d in (Vector((-1, 0, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))):
            assert closed.ray_cast(p, d)[0] is not None, (tuple(p), tuple(d))
    # No wedge: under the wing the roof's middle is within 2 cm of the wing's underside.
    for y in (aircraft.WING_LE - 0.02, 2.0, 1.92):
        under = wing._wing_under(0.0, y)
        assert 0 < under - aircraft.roof_z(0.0, y) < 0.02, (y, under, aircraft.roof_z(0.0, y))


run([test_built_with_the_skin_metal, test_size, test_inside_the_standins, test_structure_inside,
     test_corrugation_depth, test_leading_edge_and_tips_smooth, test_the_fairing_closes_the_wing_root])
