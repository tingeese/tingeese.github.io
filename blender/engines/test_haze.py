"""Tests of the heat haze (#115, blender/engines/haze.py): a shell behind each engine, round its
exhaust's end, outside the aircraft's collection and every line computation, seen by the camera
alone, hidden until its engine starts to turn, its strength rising with the engine's speed, its
clock looping with the engine loops, and the camera never inside one that is shown.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_haze.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from engines import exhausts, haze, layout, spin  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def shells():
    scene()
    return [o for o in bpy.data.collections['effects'].objects if 'haze' in o]  # the smoke's too (#116)


def by_engine():
    out = {}
    for o in shells():
        out.setdefault(o['haze'], []).append(o)
    return out


def move(s, name):
    return next(m for m in s.moves if m['name'] == name)


def value(o, name, f):
    """The material's value node name at frame f, from its keys."""
    nt = o.data.materials[0].node_tree
    fc = aircraft.fcurves(nt).find(f'nodes["{name}"].outputs[0].default_value')
    return fc.evaluate(f) if fc else nt.nodes[name].outputs[0].default_value


def hidden(o, f):
    return aircraft.fcurves(o).find('hide_render').evaluate(f) > 0.5


def test_round_each_exhaust():
    """A shell at each of haze.sources()'s starts, running straight aft along the attitude's -Y,
    the wing engines' on their thrust lines; and every exhaust's end (engines.exhausts()) inside one
    of its engine's shells, with the engines on their mounts at E."""
    s = scene()
    att = bpy.data.objects['attitude']
    s.sc.frame_set(s.stop_frame['engines'])
    got = by_engine()
    starts = haze.sources()
    assert sorted(got) == sorted(starts) == sorted(exhausts())
    for name, items in starts.items():
        assert len(got[name]) == len(items), name
        for start, label, _ in items:
            o = bpy.data.objects[f'haze {label}']
            assert o in got[name] and o.parent is att, o.name
            m = att.matrix_world.inverted() @ o.matrix_world
            assert (m.translation - start).length < 1e-3, (o.name, m.translation, start)
            assert (m.col[1].xyz.normalized() - Vector((0, 1, 0))).length < 1e-6, o.name
            if name != 'nose':
                x, _, z = layout.ENGINES[name]
                assert abs(start.x - x) < 1e-6 and abs(start.z - z) < 1e-6, (name, start)
        for end, _ in exhausts()[name]:
            assert any(haze.inside(o, att.matrix_world @ end) for o in got[name]), (name, end)


def test_nose_socks_end_under_the_wing():
    """The nose engine's socks end at the wing's trailing edge, so from above, at F, the wing hides
    them and they bend no part of the fuselage's outline."""
    te = aircraft.WING_LE - aircraft.WING_CHORD
    for start, label, sock in haze.sources()['nose']:
        assert start.y - (sock[2] + haze.TAIL) >= te - 0.05, (label, start.y - sock[2] - haze.TAIL, te)


def test_outside_the_aircraft_and_the_lines():
    """In 'effects', a top-level collection: not under 'aircraft' (the aircraft's extent), not one
    of an engine's parts (E's subject), left out of the lines layer; and no shell is ever shown
    while anything is drawn."""
    s = scene()
    coll = bpy.data.collections['effects']
    assert coll.name in s.sc.collection.children
    assert not set(shells()) & set(bpy.data.collections['aircraft'].all_objects)
    parts = {o for u in s.engines.values() for o in u.parts}
    assert not set(shells()) & parts
    assert s.sc.view_layers['lines'].layer_collection.children['effects'].exclude
    for o in shells():
        assert not o.name.startswith(('engine_', 'nacelle_', 'gear_', 'prop_')), o.name
        first = min(f for f in range(1, s.sc.frame_end + 1) if not hidden(o, f))
        assert first >= s.sc['lines_until'], (o.name, first, s.sc['lines_until'])


def test_seen_by_the_camera_alone():
    for o in shells():
        assert o.visible_camera, o.name
        for kind in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'):
            assert not getattr(o, f'visible_{kind}'), (o.name, kind)
        assert not o.cycles.use_motion_blur, o.name


def test_hidden_until_the_engine_turns():
    """Hidden until its engine's spin-up starts, shown from then to the end, loops included; its
    strength the engine's speed, 1 from E on."""
    s = scene()
    de = move(s, 'skin-engines')
    for name, objs in by_engine().items():
        start = spin.spin_up_start(de['first'], de['last'], spin.OFFSETS[name])
        for f in (1, s.stop_frame['skin'], math.floor(start)):
            assert all(hidden(o, f) for o in objs), (name, f)
        for f in range(math.floor(start) + 1, s.sc.frame_end + 1):
            assert not any(hidden(o, f) for o in objs), (name, f)
        for f in range(math.floor(start) + 1, de['last'] + 2):
            want = spin.speed(f, de['first'], de['last'], spin.OFFSETS[name])
            assert abs(value(objs[0], 'strength', f) - want) < 1e-5, (name, f)
        for f in (s.stop_frame['engines'], s.stop_frame['complete'], s.sc.frame_end):
            assert abs(value(objs[0], 'strength', f) - 1) < 1e-6, (name, f)


def test_loops_close():
    """In each loop the clock starts at its still's and rises 1/24 a frame, so the frame after
    the last would be a whole loop on (the noise repeats every 1); strength and view are constant,
    the still's."""
    s = scene()
    for name, objs in by_engine().items():
        o = objs[0]
        for lp in s.loops:
            still = s.stop_frame[lp['stop']]
            n = lp['last'] - lp['first'] + 1
            assert n == haze.LOOP
            c0 = value(o, 'clock', still)
            for i in range(n):
                assert abs(value(o, 'clock', lp['first'] + i) - (c0 + i / n)) < 1e-5, (name, lp['stop'], i)
            for v in ('strength', 'view', 'grain'):
                want = value(o, v, still)
                assert all(abs(value(o, v, f) - want) < 1e-6 for f in range(lp['first'], lp['last'] + 1)), (name, v)
            assert abs(value(o, 'view', still) - haze.VIEWS[lp['stop']]) < 1e-6
            assert abs(value(o, 'grain', still) - haze.GRAIN[lp['stop']]) < 1e-6


def test_move_to_f_holds_e_until_overhead():
    """On the move from E to F the bend and the grain stay E's until the camera is well up
    (haze.RAMP_FROM of the move), so no structure close behind a sock seen from the side is bent,
    and then rise steadily to F's."""
    s = scene()
    ef = move(s, 'engines-complete')
    o = shells()[0]
    last = None
    for f in range(ef['first'], ef['last'] + 1):
        t = (f - ef['first'] + 1) / (ef['last'] - ef['first'] + 2)
        v, g = value(o, 'view', f), value(o, 'grain', f)
        if t <= haze.RAMP_FROM:
            assert abs(v - haze.VIEWS['engines']) < 1e-6 and abs(g - haze.GRAIN['engines']) < 1e-6, (f, t, v, g)
        assert last is None or v >= last - 1e-6, (f, v, last)
        last = v
    for stop in ('engines', 'complete'):
        f = s.stop_frame[stop]
        assert abs(value(o, 'view', f) - haze.VIEWS[stop]) < 1e-6, (stop, value(o, 'view', f))
        assert abs(value(o, 'grain', f) - haze.GRAIN[stop]) < 1e-6, (stop, value(o, 'grain', f))


def test_climb_keeps_the_shimmer():
    """In the takeoff the bend falls as the aircraft climbs, by haze.GROUND / (haze.GROUND +
    height), so the ground, further below, moves by about as much as at F."""
    s = scene()
    root = bpy.data.objects['aircraft']
    z = aircraft.fcurves(root).find('location', index=2)
    to = move(s, 'takeoff')
    o = shells()[0]
    climbed = 0
    for f in range(to['first'], to['last'] + 1):
        h = max(0.0, z.evaluate(f))
        want = haze.VIEWS['complete'] * haze.GROUND / (haze.GROUND + h)
        assert abs(value(o, 'view', f) - want) < 1e-4 * haze.VIEWS['complete'], (f, h, value(o, 'view', f), want)
        climbed += h > 1.0
    assert climbed > 5, climbed


def test_clock_runs_with_the_engine():
    """On the route the clock rises with the engine's speed, 1/24 a frame at idle."""
    s = scene()
    de = move(s, 'skin-engines')
    for name, objs in by_engine().items():
        o = objs[0]
        e = s.stop_frame['engines']
        for f in range(e, s.stop_frame['contact']):
            assert abs(value(o, 'clock', f + 1) - value(o, 'clock', f) - 1 / haze.LOOP) < 1e-5, (name, f)
        start = spin.spin_up_start(de['first'], de['last'], spin.OFFSETS[name])
        first = math.floor(start) + 1
        assert 0 <= value(o, 'clock', first) < 0.01, (name, value(o, 'clock', first))


def test_camera_outside():
    """The camera is never inside a shell while it is shown, on any frame."""
    s = scene()
    bad = haze.camera_inside(s.cam, bpy.data.objects['aircraft'], by_engine(), range(1, s.sc.frame_end + 1))
    assert not bad, bad[:10]


def test_inside():
    """haze.inside() against the sock's own shape: the axis is inside along its length, a point
    past its radius is not."""
    s = scene()
    s.sc.frame_set(s.stop_frame['engines'])
    for o in shells():
        sock = haze.sock_of(o)
        m = o.matrix_world
        for back in (0.1, sock[2] / 2, sock[2]):
            assert haze.inside(o, m @ Vector((0, -back, 0))), (o.name, back)
            r = haze.radius(back, sock)
            assert not haze.inside(o, m @ Vector((r + 0.05, -back, 0))), (o.name, back)
        assert not haze.inside(o, m @ Vector((0, sock[3] + 0.05, 0))), o.name


run([test_round_each_exhaust, test_nose_socks_end_under_the_wing, test_outside_the_aircraft_and_the_lines, test_seen_by_the_camera_alone,
     test_hidden_until_the_engine_turns, test_loops_close, test_move_to_f_holds_e_until_overhead,
     test_climb_keeps_the_shimmer, test_clock_runs_with_the_engine, test_camera_outside,
     test_inside])
