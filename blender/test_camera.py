"""Tests of the camera's path as aircraft.py bakes it into the scene (#104): the move from C to D,
out of the flight deck through its port side window and on to D without going forward of it,
turning a little each frame; the return, the other move of the `path` kind, as it was; and the
near clip plane, which cuts nothing rendered of the aircraft as the camera passes close to it and is
nearer than usual only on the push in; camera A, which looks along the airframe's own vertical,
the propellers edge-on, and the sheet's numbers at A and B, which measure the model and are the
tracked blender/sheet.json (#111); the cameras at A, B and F, which the propellers' rest
angles do not move (#109); and the depth of field (#118): none at A and B, through the cut after B
or from F on, focused on the panel at C, the mark at D and the engines at E, coming and going
without a step, and held through E's loop; and the lens's softness at E with it, under the lines.

    blender -b --factory-startup --python-exit-code 1 --python blender/test_camera.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin/testing.run()). They read the camera's keys, so they build the scene once (the last, twice)
and render nothing.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # blender/, where aircraft.py is

from mathutils import Quaternion, Vector  # noqa: E402

import aircraft  # noqa: E402
from skin.testing import run  # noqa: E402

TURN = 6.0  # degrees the view may turn in a frame on the way from C to D
STEP_INSIDE = 0.18  # metres the camera may move in a frame while it is in the flight deck
WINDOW_MARGIN = 0.12  # metres the camera keeps from the side window's frames as it leaves
# Depth of field (#118), in pixels at a 1280 px frame: the subject's nearest and farthest points
# blur by no more than SHARP_PX at C, D and E, and a point at infinity by at least SOFT_PX; from one
# frame to the next the blur at infinity changes by no more than STEP_PX, and the focus distance by
# no more than STEP_FOCUS of itself.
SHARP_PX = 1.0
SOFT_PX = 3.0
STEP_PX = 0.8
STEP_FOCUS = 0.25
# The lens's softness (aircraft.SOFTNESS), in pixels at a 2560 px frame: from one frame to the next
# it changes by no more than SOFT_STEP_PX.
SOFT_STEP_PX = 0.15

SCENE = []


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def keys(owner, path, n, frames):
    """owner's keyed values of path, n numbers each, at each of the frames."""
    fcs = {fc.array_index: fc for fc in aircraft.fcurves(owner) if fc.data_path == path}
    return {f: [fcs[i].evaluate(f) for i in range(n)] for f in frames}


def baked(name):
    """The camera on every frame of a move, still to still: [(eye, rotation, lens)], the eye in the
    world."""
    s = scene()
    m = next(m for m in s.moves if m['name'] == name)
    frames = range(m['first'] - 1, m['last'] + 2)
    eyes = keys(s.cam, 'location', 3, frames)
    turns = keys(s.cam, 'rotation_quaternion', 4, frames)
    lenses = keys(s.cam.data, 'lens', 1, frames)
    return [(Vector(eyes[f]), Quaternion(turns[f]), lenses[f][0]) for f in frames]


def level(p):
    """A point of the world in the level airframe's frame."""
    return scene().att.matrix_world.inverted() @ p


def forward(rot):
    return rot @ Vector((0, 0, -1))


def test_c_to_d_never_goes_forward_and_back():
    """The camera's place along the fuselage only ever moves forward, and never forward of D
    (Robert, issue #100: it pulled forward and then back, round an engine that is not there yet)."""
    ys = [level(eye).y for eye, _, _ in baked('systems-skin')]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        assert b >= a - 1e-6, f'frame {i + 1} of the move: y goes back from {a:.3f} to {b:.3f}'
    assert max(ys) <= ys[-1] + 1e-6, f'y reaches {max(ys):.3f}, forward of D at {ys[-1]:.3f}'


def test_c_to_d_turns_a_little_each_frame():
    """No frame of the move turns the view more than TURN degrees: the turn from C's heading to
    D's is spread over the move (it was up to 13.7 degrees in a frame)."""
    shots = baked('systems-skin')
    turns = [math.degrees(forward(a).angle(forward(b))) for (_, a, _), (_, b, _) in zip(shots, shots[1:])]
    worst = max(turns)
    assert worst <= TURN, f'frame {turns.index(worst) + 1} of the move turns {worst:.1f} degrees'
    # And it is one turn, with the horizon level: the heading never swings back.
    headings = [math.atan2(forward(rot).x, forward(rot).y) for _, rot, _ in shots]
    for i, (a, b) in enumerate(zip(headings, headings[1:])):
        assert b >= a - 1e-6, f'frame {i + 1} of the move: the heading swings back'
    for i, (_, rot, _) in enumerate(shots):
        assert abs((rot @ Vector((1, 0, 0))).z) < 1e-5, f'frame {i} of the move: the horizon is not level'


def test_c_to_d_starts_slowly():
    """The camera is slow while it is in the flight deck, where everything is near the lens, and
    makes up the distance outside (it left at 0.24 m a frame)."""
    eyes = [level(eye) for eye, _, _ in baked('systems-skin')]
    steps = [(b - a).length for a, b in zip(eyes, eyes[1:])]
    for i, (p, step) in enumerate(zip(eyes[1:], steps), start=1):
        if abs(p.x) < aircraft.wall_x(p.y, p.z):
            assert step <= STEP_INSIDE, f'frame {i} of the move: {step:.3f} m in the flight deck'
    # From rest and to rest: the first and last steps are the smallest but their neighbours'.
    assert steps[0] < steps[1] < steps[2] and steps[-1] < steps[-2] < steps[-3], steps


def test_c_to_d_leaves_through_the_side_window():
    """Where the path crosses the port wall, it is in the aft side window, clear of its frames."""
    eyes = [level(eye) for eye, _, _ in baked('systems-skin')]
    out = next(i for i, p in enumerate(eyes) if abs(p.x) >= aircraft.wall_x(p.y, p.z))
    a, b = eyes[out - 1], eyes[out]
    da, db = aircraft.wall_x(a.y, a.z) - abs(a.x), aircraft.wall_x(b.y, b.z) - abs(b.x)
    at = a.lerp(b, da / (da - db))
    assert at.x < 0, 'the camera leaves by the port side'
    aft, sill, head = aircraft.SIDE_WINDOW
    assert aft + WINDOW_MARGIN < at.y < aircraft.SIDE_POST_Y - WINDOW_MARGIN, at.y
    assert sill + WINDOW_MARGIN < at.z < head - WINDOW_MARGIN, at.z


def test_the_return_is_as_it_was():
    """The return from the address to F, the other `path` move, is the plain curve it was before
    the move from C to D got a pace and a turn of its own (#104): the place on the curve through
    its control point, the target and the lens all at smooth(t), looking at the target."""
    s = scene()
    a, b = s.shots['contact'], s.shots['complete']
    ctrl = Vector((0, aircraft.MESSAGE_Y * 0.4, 34.0))
    shots = baked('return')
    n = len(shots) - 1
    for i, (eye, rot, lens) in enumerate(shots):
        e = aircraft.smooth(i / n)
        pos = a.pos * (1 - e) ** 2 + ctrl * 2 * (1 - e) * e + b.pos * e * e
        want = aircraft.look(pos, a.target.lerp(b.target, e))
        assert (eye - pos).length < 1e-4, (i, tuple(eye), tuple(pos))
        assert forward(rot).angle(forward(want)) < 1e-5, i
        assert abs((rot @ Vector((1, 0, 0))).z) < 1e-5, i
        assert abs(lens - aircraft.loglerp(a.lens, b.lens, e)) < 1e-3, (i, lens)


def test_the_near_clip_cuts_nothing_built():
    """On the moves into C and out of it, where the camera passes close to the structure, nothing
    rendered of the aircraft in view is nearer the lens than the near clip plane: on the push in the
    plane cut the sill longeron and a brace open, and their insides rendered as a black wedge
    (#104). Rays through a grid of the frame, as long as the clip plane is deep, against each part
    near enough to reach; a part they meet is a failure if it renders at that frame."""
    s = scene()
    import bpy
    from mathutils.bvhtree import BVHTree
    drawn = set(bpy.data.collections['skin stand-ins'].all_objects)
    drawn |= set(bpy.data.collections['engine stand-ins'].all_objects)
    parts = [o for o in bpy.data.collections['aircraft'].all_objects
             if o.type == 'MESH' and o not in drawn and len(o.data.polygons)]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    trees = {}
    cut = []
    for name in ('structure-systems', 'systems-skin'):
        m = next(m for m in s.moves if m['name'] == name)
        frames = range(m['first'], m['last'] + 1)
        eyes = keys(s.cam, 'location', 3, frames)
        turns = keys(s.cam, 'rotation_quaternion', 4, frames)
        lenses = keys(s.cam.data, 'lens', 1, frames)
        clips = keys(s.cam.data, 'clip_start', 1, frames)
        for f in frames:
            eye, rot, clip = Vector(eyes[f]), Quaternion(turns[f]).to_matrix(), clips[f][0]
            tx = aircraft.SENSOR / 2 / lenses[f][0]
            ty = tx / aircraft.ASPECT
            reach = clip * math.sqrt(1 + tx * tx + ty * ty)  # to the plane at the frame's corners
            for o in parts:
                inv = o.matrix_world.inverted()
                if o.name not in trees:
                    trees[o.name] = BVHTree.FromObject(o, depsgraph)
                tree = trees[o.name]
                local = inv @ eye
                if tree.find_nearest(local, reach)[0] is None:
                    continue
                n = 24
                for j in range(n):
                    for i in range(n):
                        x, y = ((i + 0.5) / n * 2 - 1) * tx, ((j + 0.5) / n * 2 - 1) * ty
                        ray = rot @ Vector((x, y, -1))  # to the clip plane at depth 1
                        hit = tree.ray_cast(local, inv.to_3x3() @ ray.normalized(), clip * ray.length)[0]
                        if hit is not None:
                            cut.append((f, o))
                            break
                    else:
                        continue
                    break
    shown = []
    for f, o in cut:
        s.sc.frame_set(f)
        if not o.hide_render and o.visible_get():
            shown.append((f, o.name))
    assert not shown, f'the near clip cuts, at (frame, part): {shown}'


def test_the_nearer_clip_is_only_on_the_push_in():
    """The near clip plane is nearer than three hundredths of the distance to what the camera looks
    at only on the push in, where it cut the structure open (#104): every other frame, stills, moves
    and loops, keeps the clip it had. The distance is read back from the far clip plane, which is
    1200 m beyond it."""
    s = scene()
    push = next(m for m in s.moves if m['name'] == 'structure-systems')
    inside = range(push['first'], push['last'] + 1)
    frames = range(1, s.sc.frame_end + 1)
    near = keys(s.cam.data, 'clip_start', 1, frames)
    far = keys(s.cam.data, 'clip_end', 1, frames)
    nearer = []
    for f in frames:
        s.sc.frame_set(f)
        if s.cam.data.type != 'PERSP':
            continue
        dist = far[f][0] - 1200.0
        if dist > 200:
            continue
        usual = min(0.03 * dist, 0.5)
        if f in inside:
            assert near[f][0] <= usual + 1e-6, (f, near[f][0], usual)
        elif abs(near[f][0] - usual) > 1e-5:
            nearer.append((f, round(near[f][0], 4), round(usual, 4)))
    assert not nearer, f'the near clip changed outside the push in, at (frame, clip, was): {nearer}'


def fit():
    """The mesh objects the cameras at A, B and F are fitted to (build_scene()): the aircraft, its
    smooth skins' stand-ins in place of the corrugated skin, less the propellers' blades."""
    import bpy
    s = scene()
    skip = set(bpy.data.collections['corrugated skin'].all_objects)
    skip |= set(bpy.data.collections['skin fasteners'].all_objects)
    skip |= {u.blades for u in s.engines.values()}
    objs = [o for o in bpy.data.collections['aircraft'].all_objects if o.type == 'MESH' and o not in skip]
    return objs + list(bpy.data.collections['skin stand-ins'].objects)


def test_a_looks_along_the_airframes_vertical():
    """Camera A looks straight down the airframe's own vertical, not gravity's, nose up (Robert,
    issue #100, #111): the aircraft sits about 11 degrees nose-up on its tailwheel, so A's view
    is tipped that far aft of straight down, and the camera at A's frame is that shot."""
    s = scene()
    turn = s.att.matrix_world.to_3x3().normalized()
    a = s.shots['drawing']
    assert a.forward.angle(-(turn @ Vector((0, 0, 1)))) < 1e-6, tuple(a.forward)
    assert (a.rot @ Vector((0, 1, 0))).angle(turn @ Vector((0, 1, 0))) < 1e-6
    assert abs(math.degrees(a.forward.angle(Vector((0, 0, -1)))) - math.degrees(aircraft.PITCH)) < 1e-4
    eye = keys(s.cam, 'location', 3, [1])[1]
    rot = Quaternion(keys(s.cam, 'rotation_quaternion', 4, [1])[1])
    assert (Vector(eye) - a.pos).length < 1e-4 and forward(rot).angle(a.forward) < 1e-6


def test_the_propellers_are_edge_on_at_a():
    """Every propeller's axis is square to A's view, so each is seen edge-on, as a line across the
    nacelle, and its blades' rest angle shows no front face."""
    s = scene()
    a = s.shots['drawing']
    for name, unit in s.engines.items():
        if unit.prop is None:
            continue
        axis = unit.prop.matrix_world.to_3x3() @ Vector((0, 1, 0))
        assert abs(axis.normalized().dot(a.forward)) < 1e-6, (name, axis.normalized().dot(a.forward))


def test_the_sheet_is_the_models():
    """The sheet's numbers (#111) measure the model: at A the span and the length along the
    airframe, at B the length over the ground and the height from the ground to the top, each at
    the frame's scale (1440 units across the camera's width); B's ground line is where the
    wheels stand; and the tracked blender/sheet.json is what this build makes, so a change to the
    model that moves a line must carry the file, and with it the page (scripts/sheet.test.mjs)."""
    import json
    s = scene()
    numbers = s.sheet
    to_level = s.att.matrix_world.inverted()
    pts = aircraft.points(fit())
    level_pts = [to_level @ p for p in pts]
    span = max(p.x for p in level_pts) - min(p.x for p in level_pts)
    length = max(p.y for p in level_pts) - min(p.y for p in level_pts)
    a, b = numbers['drawing'], numbers['structure']
    assert abs(a['span']['drawn'] - span) < 0.002, (a['span'], span)
    assert abs(a['length']['drawn'] - length) < 0.002, (a['length'], length)
    assert abs(a['scale'] - aircraft.FRAME[0] / s.shots['drawing'].ortho) < 1e-3
    # A's span is 62.5% of the frame, centred.
    assert abs(a['span']['from']['at'][0] - 270) <= 0.1 and abs(a['span']['to']['at'][0] - 1170) <= 0.1, a['span']
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    assert abs(b['length']['drawn'] - (max(ys) - min(ys))) < 0.002, b['length']
    assert abs(b['height']['drawn'] - max(zs)) < 0.002, (b['height'], max(zs))
    # B's ground, z = 0, through the camera: the wheels stand on it, within a hundredth of a metre.
    # The render's height is a whole number of pixels, so its frame is not quite 1.44:1 (320 by 222
    # here): the sheet's numbers are for the exact frame, the page's, a few tenths of a unit off.
    from bpy_extras.object_utils import world_to_camera_view
    s.sc.frame_set(s.stop_frame['structure'])
    ground = (1 - world_to_camera_view(s.sc, s.cam, Vector((0, 0, 0))).y) * aircraft.FRAME[1]
    assert abs(b['ground'] - ground) <= 0.5, (b['ground'], ground)
    assert abs(b['lowest']['at'][1] - b['ground']) <= 0.01 * b['scale'], b['lowest']
    with open(aircraft.SHEET) as fh:
        tracked = json.load(fh)
    tracked.pop('about')
    assert tracked == json.loads(json.dumps(numbers)), \
        'blender/sheet.json is not what the model makes: run a full build (npm run blockout -- --no-render)'


def test_the_blades_move_no_framing():
    """The cameras at A, B and F are fitted to the aircraft without its propellers' blades (#109),
    so turning every propeller's rest angle (spin.STARTS) moves none of them: a wing propeller's
    upper tip was the top of B's fit, and the nose propeller's lower tip can be the foremost point.
    Builds the scene again, so it runs last."""
    from engines import spin
    before = scene().shots
    saved = dict(spin.STARTS)
    try:
        spin.STARTS.update({name: a + 1.2 for name, a in saved.items()})
        after = aircraft.build_scene(320, 1, need_faces=False).shots
    finally:
        spin.STARTS.update(saved)
        SCENE.clear()
    # The hubs turn with the blades and stay in the fit: their nuts' corners move the box by a few
    # microns, far under a hundredth of a pixel, so the shots agree to a tenth of a millimetre.
    for stop in ('drawing', 'structure', 'complete'):
        a, b = before[stop], after[stop]
        assert (a.pos - b.pos).length < 1e-4 and (a.target - b.target).length < 1e-4, stop
        assert a.rot.rotation_difference(b.rot).angle < 1e-5, stop
        for x, y in ((a.ortho, b.ortho), (a.lens, b.lens)):
            assert (x is None) == (y is None) and (x is None or abs(x - y) < 1e-5 * x), (stop, x, y)


# --- Depth of field (#118) -------------------------------------------------------------------------


def dof(frames):
    """The camera's depth of field at each of the frames: (on, focus distance in metres, f-number,
    lens in mm)."""
    s = scene()
    on = keys(s.cam.data, 'dof.use_dof', 1, frames)
    dist = keys(s.cam.data, 'dof.focus_distance', 1, frames)
    stop = keys(s.cam.data, 'dof.aperture_fstop', 1, frames)
    lens = keys(s.cam.data, 'lens', 1, frames)
    return {f: (on[f][0] > 0.5, dist[f][0], stop[f][0], lens[f][0]) for f in frames}


def blur(state, d):
    """The circle a point d metres deep blurs to, as pixels of a 1280 px frame: 0 with no depth of
    field. d None is a point at infinity."""
    on, s, n, lens = state
    if not on:
        return 0.0
    f = lens / 1000
    spread = 1.0 if d is None else abs(d - s) / d
    return (f / n) * f / (s - f) * spread * 1000 / aircraft.SENSOR * 1280


def route_end():
    s = scene()
    return max(m['last'] for m in s.moves) + 1


def test_no_depth_of_field_at_a_b_the_cut_or_from_f():
    """Depth of field is off, not merely slight, on every frame from A through the first 60% of the
    push in, so the cut to perspective after B renders as it did, and on every frame from F on:
    the move's second half, F, the takeoff, the address, the return and F's loop."""
    s = scene()
    push = next(m for m in s.moves if m['name'] == 'structure-systems')
    ef = next(m for m in s.moves if m['name'] == 'engines-complete')
    upto = push['first'] + int(0.6 * (push['last'] - push['first'] + 2))
    off = list(range(1, upto + 1)) + list(range(ef['first'] + (ef['last'] - ef['first'] + 2) // 2, route_end() + 1))
    f_loop = next(lp for lp in s.loops if lp['stop'] == 'complete')
    off += list(range(f_loop['first'], f_loop['last'] + 1))
    on = [f for f, st in dof(off).items() if st[0]]
    assert not on, f'depth of field at frames {on}'


def test_depth_of_field_at_c_d_e_on_the_subject():
    """At C, D and E the subject, measured from the scene (the panel, the mark on the nose, the
    three engines with their propellers), is sharp at both its nearest and farthest points, and a
    point at infinity is plainly soft."""
    import bpy
    s = scene()
    subjects = {
        'systems': [bpy.data.objects['panel']],
        'skin': [bpy.data.objects['nose mark']],
        'engines': [o for u in s.engines.values() for o in u.parts if o.type == 'MESH'],
    }
    for stop, objs in subjects.items():
        f = s.stop_frame[stop]
        s.sc.frame_set(f)
        eye = s.cam.matrix_world.translation
        ahead = s.cam.matrix_world.to_3x3() @ Vector((0, 0, -1))
        depths = [(o.matrix_world @ v.co - eye).dot(ahead) for o in objs for v in o.data.vertices]
        near, far = min(depths), max(depths)
        state = dof([f])[f]
        assert state[0], f'no depth of field at {stop}'
        assert near - 0.03 <= state[1] <= far + 0.03, (stop, state[1], near, far)
        worst = max(blur(state, near), blur(state, far))
        assert worst <= SHARP_PX, f'{stop}: the subject blurs by {worst:.2f} px'
        assert blur(state, None) >= SOFT_PX, f'{stop}: the background blurs by only {blur(state, None):.2f} px'


def test_depth_of_field_comes_and_goes_without_a_step():
    """From one frame of the route to the next the blur at infinity changes by STEP_PX at most, so
    the depth of field comes up late in the push in, changes from stop to stop and goes on the way
    to F with no pop, forwards or backwards; and while it is on the focus distance changes by no
    more than STEP_FOCUS of itself."""
    states = dof(range(1, route_end() + 1))
    for f in range(1, route_end()):
        a, b = states[f], states[f + 1]
        step = abs(blur(b, None) - blur(a, None))
        assert step <= STEP_PX, f'frames {f} to {f + 1}: the blur at infinity steps {step:.2f} px'
        if a[0] and b[0]:
            pull = abs(math.log(b[1] / a[1]))
            assert pull <= STEP_FOCUS, f'frames {f} to {f + 1}: the focus moves {pull:.2f} of itself'


def test_the_loops_hold_their_stops_depth_of_field():
    """Each loop's frames have their stop's depth of field exactly, so E's loop starts on E's still
    and its last frame leads into its first; F's has none."""
    s = scene()
    for lp in s.loops:
        still = dof([s.stop_frame[lp['stop']]])[s.stop_frame[lp['stop']]]
        for f, state in dof(range(lp['first'], lp['last'] + 1)).items():
            assert state[0] == still[0], (lp['stop'], f)
            if still[0]:
                assert abs(state[1] - still[1]) < 1e-6 and abs(state[2] - still[2]) < 1e-6, (lp['stop'], f, state, still)


def test_depth_of_field_only_where_both_lines_modes_lay_the_lines_over():
    """Every frame with depth of field is one where both lines modes draw the lines on the lines
    layer and lay them over the render (sc['layered_from'], go_to()), so the lines stay sharp and
    the two modes agree: before it, single mode draws them in the scene's own layer."""
    s = scene()
    on = [f for f, st in dof(range(1, route_end() + 1)).items() if st[0]]
    assert on and min(on) >= s.sc['layered_from'], (min(on), s.sc['layered_from'])


def softness(frames):
    """The lens's softness at each of the frames, in pixels of a 2560 px frame."""
    shares = scene().sc['softness']
    return {f: shares[f] * 2560 for f in frames}


def test_the_lens_is_soft_at_e_alone():
    """At E, and through E's loop, the render is softened by 1.5 px of a 2560 px frame (Robert,
    2026-12-14); at A, B, C, D and F, and in F's loop, not at all."""
    s = scene()
    for stop, f in s.stop_frame.items():
        want = 1.5 if stop == 'engines' else 0.0
        assert abs(softness([f])[f] - want) < 1e-9, (stop, softness([f])[f])
    for lp in s.loops:
        want = 1.5 if lp['stop'] == 'engines' else 0.0
        for f, px in softness(range(lp['first'], lp['last'] + 1)).items():
            assert abs(px - want) < 1e-9, (lp['stop'], f, px)


def test_the_lens_softens_only_with_depth_of_field_and_without_a_step():
    """The softness is there only on frames with depth of field, so only where both lines modes lay
    the lines over the render (the lines stay sharp); and from one frame of the route to the next
    it changes by SOFT_STEP_PX at most, coming on the move from D to E and going on the way to F."""
    frames = range(1, route_end() + 1)
    px, states = softness(frames), dof(frames)
    soft = [f for f in frames if px[f] > 0]
    assert soft, 'no softness anywhere'
    assert all(states[f][0] for f in soft), [f for f in soft if not states[f][0]]
    for f in range(1, route_end()):
        step = abs(px[f + 1] - px[f])
        assert step <= SOFT_STEP_PX, f'frames {f} to {f + 1}: the softness steps {step:.3f} px'


def test_go_to_sets_the_blur_under_the_lines():
    """go_to() sets the compositor's blur, which lies between the render and the lines laid over
    it, to E's softness at the frame's width (a Gaussian of 1.5 px at 2560 px, 0.75 px at 1280
    px), and mutes it at a stop without any."""
    s = scene()
    nt = aircraft.compositor(s.sc)
    soft, over = nt.nodes['softness'], nt.nodes['lines over']
    assert soft.outputs['Image'].links[0].to_node == over, 'the blur is not under the lines'
    assert soft.inputs['Type'].default_value == 'Gaussian'
    width = s.sc.render.resolution_x
    try:
        for w, spread in ((2560, 1.5), (1280, 0.75)):
            s.sc.render.resolution_x = w
            aircraft.go_to(s.sc, s.stop_frame['engines'])
            assert not soft.mute
            size = soft.inputs['Size'].default_value[0]
            assert abs(size - aircraft.soft_size(spread)) < 1e-6, (w, size)
        aircraft.go_to(s.sc, s.stop_frame['skin'])
        assert soft.mute, 'the blur is on at D'
    finally:
        s.sc.render.resolution_x = width


def test_soft_size_reads_the_blur_backwards():
    """soft_size() gives the Blur node's Size for a spread: a third of the Size from 2 up, the
    measured table below it, rising with the spread, and 0 for none."""
    assert aircraft.soft_size(0) == 0
    assert abs(aircraft.soft_size(1.5) - 4.5) < 1e-9
    for size, spread in aircraft.BLUR_SPREAD[1:]:
        assert abs(aircraft.soft_size(spread) - size) < 1e-9, (size, spread)
    sizes = [aircraft.soft_size(g / 100) for g in range(1, 200)]
    assert all(b > a for a, b in zip(sizes, sizes[1:]))


run([test_c_to_d_never_goes_forward_and_back, test_c_to_d_turns_a_little_each_frame,
     test_c_to_d_starts_slowly, test_c_to_d_leaves_through_the_side_window,
     test_the_return_is_as_it_was, test_the_near_clip_cuts_nothing_built,
     test_the_nearer_clip_is_only_on_the_push_in, test_a_looks_along_the_airframes_vertical,
     test_the_propellers_are_edge_on_at_a, test_the_sheet_is_the_models,
     test_no_depth_of_field_at_a_b_the_cut_or_from_f,
     test_depth_of_field_at_c_d_e_on_the_subject, test_depth_of_field_comes_and_goes_without_a_step,
     test_the_loops_hold_their_stops_depth_of_field, test_depth_of_field_only_where_both_lines_modes_lay_the_lines_over,
     test_the_lens_is_soft_at_e_alone,
     test_the_lens_softens_only_with_depth_of_field_and_without_a_step,
     test_go_to_sets_the_blur_under_the_lines, test_soft_size_reads_the_blur_backwards,
     test_the_blades_move_no_framing])
