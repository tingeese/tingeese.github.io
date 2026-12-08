"""Tests of the skin's shared module (common.py) and of its plumbing in aircraft.py (#31): the
corrugation's profile, the corrugating helper, the cabin windows, and in the built scene the
corrugated skin's collections, the lines layer and when the skin is seen.

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_skin.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from skin import common  # noqa: E402
from skin.testing import run  # noqa: E402


def flat_grid(n=11, m=41):
    """A flat 1 m x 1 m sheet at z 0: n lines along y, each of m points across x, so its normal
    (across x along) is +z."""
    return [[Vector((j / (m - 1), i / (n - 1), 0.0)) for j in range(m)] for i in range(n)]


def test_profile():
    assert common.profile(0) == 0
    assert abs(common.profile(0.5) - 1) < 1e-9
    for k in range(100):
        assert 0 <= common.profile(k / 37.3) <= 1


def test_corrugate_flat():
    out = common.corrugate(flat_grid(), closed=False)
    assert len({len(line) for line in out}) == 1, 'every line has the same number of points'
    for line in out:
        for p in line:
            assert -1e-12 <= p.z <= common.DEPTH + 1e-9, p
        for a, b in zip(line, line[1:]):  # apart across the sheet, before the push out
            assert (b - a).xy.length <= common.PITCH / 8 + 1e-6
    zs = [p.z for line in out for p in line]
    assert max(zs) > 0.99 * common.DEPTH, 'the crests reach the full depth'


def test_corrugate_smooth_where_depth_is_zero():
    out = common.corrugate(flat_grid(), closed=False, depth_at=lambda p: 0)
    assert all(p.z == 0 for line in out for p in line)


def test_cabin_windows():
    from flight_deck.layout import BULKHEAD_Y
    windows = common.cabin_windows()
    port = [w for w in windows if w.side == -1]
    starboard = [w for w in windows if w.side == 1]
    assert port and len(port) + len(starboard) == len(windows)
    # The door's bay is aft of the window bays (DOOR[1] < y), so both sides have one to each bay.
    assert len(port) == len(starboard)
    for w in windows:
        assert aircraft.DOOR[1] < w.y0 < w.y1 < BULKHEAD_Y, w
        assert w.z0 < w.z1, w
        assert w.r == 0.06
    for side in (port, starboard):
        side = sorted(side, key=lambda w: w.y0)
        for a, b in zip(side, side[1:]):
            assert a.y1 < b.y0, (a, b)
    # Each window lies between the sill and head points less the margin, all along its length.
    for w in windows:
        for y in (w.y0, w.y1):
            _, sill, head = aircraft.cabin_section(y)[0]
            assert sill + 0.03 - 1e-9 <= w.z0 and w.z1 <= head - 0.03 + 1e-9, w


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


def test_corrugated_skin_is_in_no_drawing():
    scene()
    objs = list(bpy.data.collections['corrugated skin'].all_objects)
    assert {'skin fuselage', 'skin wing', 'skin tailplane', 'skin fin',
            'skin elevator_left', 'skin elevator_right', 'skin rudder'} <= {o.name for o in objs}
    for o in objs:
        assert not [c.name for c in o.users_collection if c.name.endswith(' lines')], o.name


def test_standins_are_drawn():
    scene()
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    assert {'fuselage', 'fuselage forward', 'wing', 'tailplane', 'fin', 'elevator_left',
            'elevator_right', 'rudder'} <= {o.name for o in standins}
    for o in standins:
        assert {c.name for c in o.users_collection} & {'skin lines', 'flight deck skin lines'}, o.name
        assert [m.name for m in o.data.materials] == ['drawn'], o.name


def test_lines_layer_leaves_out_the_corrugated_skin():
    sc = scene().sc
    layer = sc.view_layers['lines']
    for name in ('corrugated skin', 'skin fasteners', 'fasteners'):
        assert find(layer.layer_collection, name).exclude, name
    # The flight deck's finished skin lies inside its stand-in, so it stays in the drawing's view.
    assert not find(layer.layer_collection, 'flight deck corrugated').exclude
    assert not find(sc.view_layers[0].layer_collection, 'corrugated skin').exclude


def test_skin_is_seen_from_the_move_into_d():
    s = scene()
    first = next(m for m in s.moves if m['name'] == 'systems-skin')['first']
    o = bpy.data.objects['skin fuselage']
    s.sc.frame_set(first - 1)
    assert o.hide_render
    s.sc.frame_set(first)
    assert not o.hide_render


def test_standins_cover_the_skin():
    from skin import check
    scene()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    assert check.covered(skins, standins) == []
    fin = bpy.data.objects['skin fin']
    fin.location.x += 0.03  # out past its stand-in's side
    bpy.context.view_layer.update()
    try:
        assert check.covered([fin], standins) == ['skin fin']
    finally:
        fin.location.x -= 0.03
        bpy.context.view_layer.update()


def test_structure_is_inside_the_skin():
    from skin import check
    scene()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    assert check.clearance(skins) == []
    # The lists name only what pierces today's skins: an entry fixed is taken off.
    assert set(check.pierces(skins)) == set(check.EXEMPT + check.KNOWN)


def test_a_member_poking_through_the_skin_is_found():
    from skin import check
    scene()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    frames = bpy.data.objects['fuselage_frames']  # their outer faces SKIN_GAP inside the skin
    try:
        for out, found in ((aircraft.SKIN_GAP - 0.004, False), (aircraft.SKIN_GAP + 0.005, True)):
            frames.location.x = -out  # out through the port side
            bpy.context.view_layer.update()
            depth = check.pierces(skins, [frames]).get('fuselage_frames')
            assert (depth is not None) == found, (out, depth)
            if found:
                assert 0.004 < depth < 0.008, depth  # 5 mm past the skin, and its sheet
    finally:
        frames.location.x = 0.0
        bpy.context.view_layer.update()


def test_single_mode_uses_the_lines_layer_only_once_the_corrugated_skin_is_seen():
    s = scene('single')
    sc = s.sc
    main, lines = sc.view_layers[0], sc.view_layers['lines']
    assert not find(lines.layer_collection, 'fasteners').exclude, 'single draws over the fasteners'
    ab = next(m for m in s.moves if m['name'] == 'drawing-structure')
    aircraft.go_to(sc, (ab['first'] + ab['last']) // 2)
    assert sc.render.use_freestyle and main.use and main.use_freestyle and not lines.use
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    aircraft.go_to(sc, bc['last'] - 2)  # the flight deck's skin fading in: still one pass
    assert main.use_freestyle and not lines.use
    cd = next(m for m in s.moves if m['name'] == 'systems-skin')
    aircraft.go_to(sc, cd['last'] - 2)
    assert sc.render.use_freestyle and main.use and not main.use_freestyle and lines.use
    assert not sc.node_tree.nodes['lines over'].mute


run([test_profile, test_corrugate_flat, test_corrugate_smooth_where_depth_is_zero, test_cabin_windows,
     test_corrugated_skin_is_in_no_drawing, test_standins_are_drawn,
     test_lines_layer_leaves_out_the_corrugated_skin, test_skin_is_seen_from_the_move_into_d,
     test_standins_cover_the_skin, test_structure_is_inside_the_skin,
     test_a_member_poking_through_the_skin_is_found,
     test_single_mode_uses_the_lines_layer_only_once_the_corrugated_skin_is_seen])
