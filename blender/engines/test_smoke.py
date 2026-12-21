"""Tests of the smoke as the engines start (#116, blender/engines/smoke.py): a short puff from each
exhaust's end on the move from D to E, between its engine's spin-up's start and E, gone by E's
still; outside the aircraft's collection and every line computation, never motion blurred, and the
build failing if an engine's spin-up offset leaves its smoke too few frames.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_smoke.py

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
from engines import exhausts, smoke, spin  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def puffs():
    scene()
    return [o for o in bpy.data.collections['effects'].objects if 'smoke' in o]


def by_engine():
    out = {}
    for o in puffs():
        out.setdefault(o['smoke'], []).append(o)
    return out


def de():
    return next(m for m in scene().moves if m['name'] == 'skin-engines')


def value(o, name, f):
    """The material's value node name at frame f, from its keys."""
    nt = o.data.materials[0].node_tree
    fc = aircraft.fcurves(nt).find(f'nodes["{name}"].outputs[0].default_value')
    return fc.evaluate(f) if fc else nt.nodes[name].outputs[0].default_value


def hidden(o, f):
    return aircraft.fcurves(o).find('hide_render').evaluate(f) > 0.5


def shown(o):
    s = scene()
    return [f for f in range(1, s.sc.frame_end + 1) if not hidden(o, f)]


def test_one_puff_set_per_exhaust():
    """smoke.PUFFS puffs at each of engines.exhausts()'s ends, each engine's named for it."""
    got = by_engine()
    ends = exhausts()
    assert sorted(got) == sorted(ends)
    for name, objs in got.items():
        assert len(objs) == len(ends[name]) * len(smoke.PUFFS), (name, [o.name for o in objs])


def test_each_starts_at_its_exhaust():
    """Each puff's middle is within 3 cm of its exhaust's end, in the attitude's frame, on its first
    shown frame, and goes aft from there."""
    s = scene()
    att = bpy.data.objects['attitude']
    ends = exhausts()
    for o in puffs():
        end, _ = ends[o['smoke']][o['end']]
        frames = shown(o)
        s.sc.frame_set(frames[0])
        at = att.matrix_world.inverted() @ o.matrix_world.translation
        assert (at - end).length < 0.03, (o.name, at, end)
        s.sc.frame_set(frames[-1])
        later = att.matrix_world.inverted() @ o.matrix_world.translation
        assert later.y < end.y - 1.0, (o.name, later, end)
    s.sc.frame_set(1)


def test_shown_only_as_the_engine_starts():
    """Hidden until its engine's spin-up starts, and from E's still on: E, its loop, every later
    move, F's loop and the takeoff; shown on every frame between."""
    s = scene()
    m = de()
    e = s.stop_frame['engines']
    assert e == m['last'] + 1
    for name, objs in by_engine().items():
        start = spin.spin_up_start(m['first'], m['last'], spin.OFFSETS[name])
        for o in objs:
            frames = shown(o)
            assert frames, o.name
            assert frames[0] > start and frames[-1] < e, (o.name, frames[0], frames[-1], start)
            assert frames == list(range(frames[0], frames[-1] + 1)), o.name
            assert all(hidden(o, f) for f in range(e, s.sc.frame_end + 1)), o.name
            for lp in s.loops:
                assert all(hidden(o, f) for f in range(lp['first'], lp['last'] + 1)), (o.name, lp['stop'])


def test_amount_nothing_at_the_ends():
    """The amount is 0 on a puff's first and last shown frames, so it neither appears nor goes in
    a step, and more than 0 between."""
    for o in puffs():
        frames = shown(o)
        assert value(o, 'amount', frames[0]) == 0, (o.name, frames[0])
        assert value(o, 'amount', frames[-1]) == 0, (o.name, frames[-1])
        assert max(value(o, 'amount', f) for f in frames) > 0.5, o.name


def test_enough_frames():
    """Each engine's smoke is shown for at least smoke.FRAMES frames with today's offsets, its first
    puffs for all of them."""
    m = de()
    for name, objs in by_engine().items():
        lo, hi = smoke.window(m['first'], m['last'], spin.OFFSETS[name])
        assert hi - lo + 1 >= smoke.FRAMES, (name, lo, hi)
        assert max(len(shown(o)) for o in objs) >= smoke.FRAMES, name


def test_too_late_an_offset_fails():
    """A spin-up offset that leaves the smoke fewer than smoke.FRAMES frames before E fails, in
    smoke.window() and so in the build's keys (smoke.key()); the largest that does not passes."""
    m = de()
    most = smoke.most_offset(m['first'], m['last'])
    smoke.window(m['first'], m['last'], most)
    try:
        smoke.window(m['first'], m['last'], most + 1)
    except AssertionError as e:
        assert 'smoke' in str(e), e
    else:
        raise AssertionError(f'an offset of {most + 1} frames passed')
    s = scene()
    was = dict(spin.OFFSETS)
    try:
        spin.OFFSETS['right'] = most + 1
        smoke.key(by_engine(), s.sc, m)
    except AssertionError:
        pass
    else:
        raise AssertionError('smoke.key() took an offset that leaves too few frames')
    finally:
        spin.OFFSETS.clear()
        spin.OFFSETS.update(was)


def test_outside_the_aircraft_and_the_lines():
    """In 'effects', with the haze: not under 'aircraft' (the aircraft's extent), not one of an
    engine's parts (E's subject), left out of the lines layer, never shown while anything is
    drawn, and named so the groups' tests do not take it for a part."""
    s = scene()
    assert not set(puffs()) & set(bpy.data.collections['aircraft'].all_objects)
    parts = {o for u in s.engines.values() for o in u.parts}
    assert not set(puffs()) & parts
    assert s.sc.view_layers['lines'].layer_collection.children['effects'].exclude
    for o in puffs():
        assert not o.name.startswith(('engine_', 'nacelle_', 'gear_', 'prop_')), o.name
        assert shown(o)[0] >= s.sc['lines_until'], (o.name, shown(o)[0], s.sc['lines_until'])


def test_a_volume_and_not_blurred():
    """Each puff is a volume with no surface, and is not motion blurred: only the blades and hubs
    are (spin.flags())."""
    for o in puffs():
        out = next(n for n in o.data.materials[0].node_tree.nodes if n.bl_idname == 'ShaderNodeOutputMaterial')
        assert out.inputs['Volume'].is_linked and not out.inputs['Surface'].is_linked, o.name
        assert not o.cycles.use_motion_blur, o.name
    blurred = {o.name for o in bpy.data.objects if o.cycles.use_motion_blur}
    want = {o.name for u in scene().engines.values() for o in (u.blades, u.hub)}
    assert blurred == want, blurred ^ want


def test_camera_clear():
    """The camera is never in or near a puff while it is shown."""
    s = scene()
    assert not smoke.camera_inside(s.cam, by_engine(), range(1, s.sc.frame_end + 1))


run([test_one_puff_set_per_exhaust, test_each_starts_at_its_exhaust, test_shown_only_as_the_engine_starts,
     test_amount_nothing_at_the_ends, test_enough_frames, test_too_late_an_offset_fails,
     test_outside_the_aircraft_and_the_lines, test_a_volume_and_not_blurred, test_camera_clear])
