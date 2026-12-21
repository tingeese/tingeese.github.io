"""Tests of the propellers' spin and motion blur (#32, spin.py): the turn a frame, the loops that
close, the spin-up and its per-engine offsets, the blur on the blades and hubs alone, the blades
shown before the shutter opens, and the three engines turning alike but out of step.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_spin.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402

import aircraft  # noqa: E402
from engines import spin  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []
APART = math.radians(40)  # the least the three propellers stand apart at E, by the half turn


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def move():
    """The move from D to E's first and last frames, from the built scene."""
    m = next(m for m in scene().moves if m['name'] == 'skin-engines')
    return m['first'], m['last']


def angle(unit, f):
    """The propeller's turn about Y at frame f, from its keys."""
    fc = aircraft.fcurves(unit.prop).find('rotation_euler', index=1)
    return fc.evaluate(f)


def test_step():
    a = spin.loop_angles(0, 24)
    for i in range(23):
        assert abs(a[i + 1] - a[i] - math.radians(172.5)) < 1e-9, i
    h = spin.SHUTTER / 2
    for i in range(24):
        assert abs(a[i + h] - a[i] - spin.STEP * h) < 1e-9, i
        assert abs(a[i] - a[i - h] - spin.STEP * h) < 1e-9, i


def test_loop_closes():
    for name, a0 in spin.STARTS.items():
        r = (spin.loop_angles(a0, 24)[23] + spin.STEP - a0) % math.pi
        assert min(r, math.pi - r) < 1e-9, name


def test_spin_up():
    first, last = move()
    for offset in (0, 6):
        begin = spin.spin_up_start(first, last, offset)
        assert first <= begin < last, (offset, begin)
        prev = 0.0
        for f in range(first - 5, last + 30):
            s = spin.speed(f, first, last, offset)
            if f <= begin:
                assert s == 0.0, (offset, f, s)
            if f >= last:
                assert s == 1.0, (offset, f, s)
            assert s >= prev, (offset, f, s, prev)
            prev = s
    # A nonzero offset starts the spin-up that many frames later, and still reaches idle by E.
    assert spin.spin_up_start(first, last, 6) == spin.spin_up_start(first, last, 0) + 6
    mid = spin.spin_up_start(first, last, 0) + 3
    assert spin.speed(mid, first, last, 6) == 0.0 < spin.speed(mid, first, last, 0)
    assert spin.speed(last, first, last, 6) == 1.0
    try:
        spin.spin_up_start(first, last, last - first)
    except AssertionError:
        pass
    else:
        raise AssertionError('an offset that misses idle by E must fail')


def test_only_blades_blur():
    s = scene()
    want = {o for u in s.engines.values() for o in (u.blades, u.hub)}
    assert len(want) == 6
    blurred = {o for o in bpy.data.objects if o.cycles.use_motion_blur}
    assert blurred == want, sorted(o.name for o in blurred ^ want)
    assert all(o.cycles.motion_steps == 7 for o in want)
    assert s.cam.cycles.use_motion_blur is False
    assert s.sc.render.use_motion_blur
    assert abs(s.sc.render.motion_blur_shutter - 0.20) < 1e-6
    assert s.sc.render.motion_blur_position == 'CENTER'


def test_visible_before_shutter():
    s = scene()
    for name, unit in s.engines.items():
        for o in (unit.blades, unit.hub):
            fc = aircraft.fcurves(o).find('hide_render')
            shown = [k.co.x for k in fc.keyframe_points if k.co.y == 0]
            assert shown, (name, o.name)
            for x in shown:
                assert abs(x % 1 - 0.5) < 1e-6, (name, o.name, x)


def test_same_turn():
    s = scene()
    units = [s.engines[n] for n in ('nose', 'left', 'right')]
    frames = [s.stop_frame['engines']] + [f for lp in s.loops for f in range(lp['first'], lp['last'] + 1)]
    h = spin.SHUTTER / 2
    keys = [f + d for f in frames for d in (-h, 0, h)]
    base = [angle(u, keys[0]) - angle(units[0], keys[0]) for u in units]
    for f in keys:
        for u, b in zip(units, base):
            assert abs(angle(u, f) - angle(units[0], f) - b) < 1e-4, (u.eng.name, f)
    # Each from its own angle.
    assert len({round(b, 6) for b in base}) == 3


def test_loop_follows_the_still():
    s = scene()
    for lp in s.loops:
        still = s.stop_frame[lp['stop']]
        for u in s.engines.values():
            assert abs(angle(u, lp['first']) - angle(u, still)) < 1e-4, (lp['stop'], u.eng.name)


def test_only_the_turn_blurs():
    """Through every shutter while the blades are shown, each hub (on the propeller's axis, so the
    turn does not move it) stays where it is at the frame: the takeoff, the jump back for the
    return, the slide and the loops' shake all happen between shutters."""
    s = scene()
    sc, h = s.sc, spin.SHUTTER / 2
    first = move()[0]
    hubs = [u.hub for u in s.engines.values()]
    worst = (0.0, None)

    def at(f):
        sc.frame_set(math.floor(f), subframe=f - math.floor(f))
        return [o.matrix_world.translation.copy() for o in hubs]

    for f in range(first, sc.frame_end + 1):
        mid = at(f)
        for d in (-h, h):
            for o, a, b in zip(hubs, at(f + d), mid):
                if (a - b).length > worst[0]:
                    worst = ((a - b).length, (o.name, f, d))
    assert worst[0] < 1e-5, worst
    # The aircraft does move in the takeoff, between shutters.
    takeoff = next(m for m in s.moves if m['name'] == 'takeoff')
    assert (at(takeoff['last'])[0] - at(takeoff['first'])[0]).length > 50


def test_out_of_step():
    """The three propellers are not in step (spin.STARTS): at E each two stand at least APART apart,
    as a two-blade propeller looks the same every half turn, and so through E's loop and F's, which
    keep the differences E has (test_same_turn()). The nose propeller's angle is set for C (#109),
    so it is the wing propellers' that keep them apart."""
    s = scene()
    f = s.stop_frame['engines']
    turned = {name: angle(u, f) for name, u in s.engines.items()}
    names = sorted(turned)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = (turned[a] - turned[b]) % math.pi
            assert min(d, math.pi - d) >= APART, (a, b, math.degrees(min(d, math.pi - d)))


run([test_step, test_loop_closes, test_spin_up, test_only_blades_blur, test_visible_before_shutter,
     test_same_turn, test_loop_follows_the_still, test_only_the_turn_blurs, test_out_of_step])
