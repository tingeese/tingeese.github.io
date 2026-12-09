"""Tests of the engines package's plumbing in aircraft.py (#32): its collections and build groups,
the lines layer, the engines' stand-ins, the nose engine's size, the propeller discs' retirement,
the checks (check.py), building one part with the others as placeholders, and the parts together
in the scene: each engine's slide clear of the airframe onto its mount, its offset, E's subject
for the safe box and the exhaust staining behind the outlets.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_engines.py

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
from skin.testing import run  # noqa: E402

SCENES = {}


def scene(mode='composite'):
    """The scene, built once for each lines mode."""
    if mode not in SCENES:
        SCENES.clear()  # building a scene resets Blender's data: the old one is gone
        SCENES[mode] = aircraft.build_scene(320, 1, mode, need_faces=False)
    return SCENES[mode]


def to_airframe(p):
    """A world point in the level airframe's frame."""
    return bpy.data.objects['attitude'].matrix_world.inverted() @ p


def airframe_points(o):
    """o's evaluated vertices in the level airframe's frame, at the current frame."""
    from engines import check
    return [to_airframe(p) for p in check._evaluated(o)[0]]


def slide_frames(s, name):
    """The route frames of the engine named's slide, from the move from D to E's first to the frame
    it lands on."""
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    land = math.ceil(aircraft.landing(de['first'], de['last'], aircraft.SLIDE_OFFSETS[name]))
    return range(de['first'], land + 1)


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
    # The gear, built by its module:
    for name in ('gear_left_tyre', 'gear_right_tyre', 'gear_left_shock', 'gear_right_shock'):
        assert name in obj and name not in marked, name
    # the nose's placeholder makes nothing
    assert set(marked.values()) == set(PARTS) - {'gear', 'nose'}
    for name in ('mount_nose', 'nacelle_left', 'engine_nose_cylinders', 'prop_left_blades'):
        assert name in marked, name
    # The scene is whole: three engines, each with its propeller and stand-ins.
    assert set(s.engines) == {'nose', 'left', 'right'}
    assert all(u.prop and u.standins for u in s.engines.values())


# What each engine passes on its way down, which it must clear by SLIDE_GAP at every frame of its
# slide before it lands (where it meets its mount, and the nose's accessory cowling the skin's
# end: test_lands_on_mount): the wing and its fairing (their drawing's stand-ins, 14 mm outside the
# corrugated skin), the nacelles' struts and braces, and the nose deck (the flight deck's finished
# skin and its drawing); for the nose engine, whose accessory cowling closes round the bay and
# whose side outlets reach aft past the firewall, everything in the bay: the firewall, its mount,
# the oil tank, the lines, the leads and the controls; and for each wing engine, whose accessory
# section reaches into its nacelle, everything at the nacelle's front: its mount, the fairing, its
# lip, the firewall, the frames, the lines, rods and leads through the firewall and the exhaust
# pipe its outlet lands on. Each engine comes down ahead of its mount and moves aft onto it
# (aircraft.slide()), so nothing passes through anything. Moving aft,
# the cowling sleeves over the firewall's edge and the oil tank, which it clears by 1.4 to 1.5 cm
# once landed (nacelle.checks() asks 5 mm), so in that last part of the slide, and only against
# them, it is asked SLEEVE_GAP, its real clearance there.
SLIDE_GAP = 0.02
SLEEVE_GAP = 0.01
SLIDE_PAST = ['wing', 'wing fairing', 'flight deck skin', 'fuselage forward']
NOSE_PAST = ['nose_firewall', 'mount_nose', 'nose_oil_tank', 'nose_lines', 'nose_leads', 'nose_controls']
WING_PAST = ['mount_{}', 'nacelle_{}', 'nacelle_{}_lip', 'nacelle_{}_firewall', 'nacelle_{}_frames', 'nacelle_{}_lines',
             'nacelle_{}_controls', 'nacelle_{}_leads', 'exhaust_pipe_{}']
SLEEVED = {('engine_nose_accessory_cowl', 'nose_firewall'), ('engine_nose_accessory_cowl', 'nose_oil_tank')}


def test_slide_clear():
    from engines import check
    s = scene()
    obj = bpy.data.objects
    struts = [o for o in obj if o.name.startswith(('nacelle_left_strut_', 'nacelle_right_strut_'))
              or o.name in ('nacelle_left_brace', 'nacelle_right_brace')]
    assert len(struts) == 10, [o.name for o in struts]
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    hits = []
    for name, unit in s.engines.items():
        parts = [o for o in unit.parts if o.type == 'MESH']
        own = NOSE_PAST if name == 'nose' else [n.format(name) for n in WING_PAST]
        past = [obj[n] for n in SLIDE_PAST + own] + struts
        # Up to the frame before the landing frame. The last frame tested passes the mount's
        # fittings by only about 4 mm, and only because SLIDE * 40 (the move's 40 frames) is a
        # whole number, so the engine lands on a frame: a landing between frames would fail
        # here, loudly.
        for f in slide_frames(s, name)[:-1]:
            s.sc.frame_set(f)
            # Only what is there at the frame: the nose deck's drawing ('fuselage forward') is
            # hidden once the finished skin is built at C, and a hidden object's world matrix is
            # not updated, so it would be measured where it was when hidden. (It passed by luck
            # while the aircraft crept forwards on its way to F; Claude, 2026-12-09.)
            here = [p for p in past if not p.hide_render]
            ahead, above = aircraft.slide(f, de['first'], de['last'], aircraft.SLIDE_OFFSETS[name],
                                          aircraft.SLIDE_AHEAD[name])
            sleeving = ahead > 0 and above == 0.0
            close = check.clear(parts, here, SLIDE_GAP)
            if sleeving:
                close = [p for p in close if p not in SLEEVED] + [
                    p for p in check.clear([obj[a] for a, _ in SLEEVED], [obj[b] for _, b in SLEEVED], SLEEVE_GAP)
                    if p in SLEEVED]
            hits += [(f, a, b) for a, b in close]
    assert not hits, hits
    # Each engine came down ahead of its mount and then aft onto it.
    for name in s.engines:
        path = [aircraft.slide(f, de['first'], de['last'], aircraft.SLIDE_OFFSETS[name], aircraft.SLIDE_AHEAD[name])
                for f in slide_frames(s, name)]
        assert any(a > 0 and h == 0.0 for a, h in path[:-1]), name
    # What reaches farthest aft is among what was tested: the nose's side outlets and each
    # engine's accessory section.
    for name, unit in s.engines.items():
        names = [o.name for o in unit.parts]
        assert f'engine_{name}_accessories' in names, name
    assert 'engine_nose_exhaust_ring' in [o.name for o in s.engines['nose'].parts]


# The frame each engine lands on: unchanged by its way in (Claude, 2026-12-09), so the spin-up
# starts there (spin.SPIN_UP). With the move from D to E's frames, from the blockout's timeline.
LANDS_AFTER = 23  # frames after the move's first: frame 133 of 110 to 148


def test_landing_frame():
    """Each engine lands where its propeller's spin-up starts, on the frame it landed on when the
    wing engines came straight down (the way in changes the path, not the timing), and is still
    off its mount the frame before."""
    from engines import spin
    s = scene()
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    for name, unit in s.engines.items():
        land = slide_frames(s, name)[-1]
        assert land == math.ceil(aircraft.landing(de['first'], de['last'], aircraft.SLIDE_OFFSETS[name]))
        assert land == math.ceil(spin.spin_up_start(de['first'], de['last'], spin.OFFSETS[name])), name
        assert land - de['first'] == LANDS_AFTER, (name, land - de['first'])
        s.sc.frame_set(s.stop_frame['engines'])
        rest = unit.eng.matrix_world.translation.copy()
        s.sc.frame_set(land)
        assert (unit.eng.matrix_world.translation - rest).length < 1e-6, name
        s.sc.frame_set(land - 1)
        assert (unit.eng.matrix_world.translation - rest).length > 0.02, name
    s.sc.frame_set(s.stop_frame['engines'])


def test_lands_on_mount():
    s = scene()
    obj = bpy.data.objects
    for name, unit in s.engines.items():
        s.sc.frame_set(slide_frames(s, name)[-1])
        mount = airframe_points(obj[f'mount_{name}'])
        face_y = max(p.y for p in mount)
        face = [p for p in mount if p.y > face_y - 0.001]
        centre = (sum(p.x for p in face) / len(face), sum(p.z for p in face) / len(face))
        origin = to_airframe(unit.eng.matrix_world.translation)
        back = min(p.y for p in airframe_points(obj[f'engine_{name}_crankcase']))
        for what, a, b in (('y', origin.y, face_y), ('x', origin.x, centre[0]), ('z', origin.z, centre[1]),
                           ('crankcase', back, face_y)):
            assert abs(a - b) <= 0.002, (name, what, a, b)
        # And it stays there.
        s.sc.frame_set(s.stop_frame['engines'])
        assert (to_airframe(unit.eng.matrix_world.translation) - origin).length < 1e-6, name


def test_slide_offset():
    """A per-engine offset (Robert, 2026-12-08) moves that engine's slide later by as many frames,
    and must land it before its propeller's spin-up starts."""
    from engines import spin
    first, last = 110, 148
    land = aircraft.landing(first, last)
    assert aircraft.landing(first, last, 3) == land + 3
    assert land <= spin.spin_up_start(first, last)
    for ahead in (0.0, 0.6):
        for f in range(first - 1, last + 2):
            assert aircraft.slide(f, first, last, 3, ahead) == aircraft.slide(f - 3, first, last, 0, ahead), (ahead, f)
        assert aircraft.slide(first - 1, first, last, 0, ahead) == (ahead, aircraft.SLIDE_DROP)
        assert aircraft.slide(math.ceil(land), first, last, 0, ahead) == (0.0, 0.0)
    # The wing engines straight down; the nose engine down ahead of its mount, then straight aft.
    path = [aircraft.slide(f, first, last, 0, 0.6) for f in range(first - 1, math.ceil(land) + 1)]
    assert all(a == 0.0 for a, _ in (aircraft.slide(f, first, last) for f in range(first - 1, last + 2)))
    assert all(a == 0.6 or h == 0.0 for a, h in path), path
    assert any(0.0 < a < 0.6 for a, _ in path)
    # In the scene: the port engine 3 frames behind, its spin-up with it.
    saved = dict(aircraft.SLIDE_OFFSETS), dict(spin.OFFSETS)
    try:
        aircraft.SLIDE_OFFSETS['left'] = spin.OFFSETS['left'] = 3
        SCENES.clear()
        s = aircraft.build_scene(320, 1, need_faces=False)
        nose, left = s.engines['nose'].eng, s.engines['left'].eng
        land = slide_frames(s, 'nose')[-1]
        assert slide_frames(s, 'left')[-1] == land + 3

        def place(eng, f):
            s.sc.frame_set(f)
            return eng.location.copy()

        rest = place(left, s.stop_frame['engines'])
        assert (place(left, land) - rest).length > 0.05  # still on its way: ahead of its mount
        assert (place(left, land + 3) - rest).length < 1e-6
        assert (place(nose, land) - place(nose, s.stop_frame['engines'])).length < 1e-6
        # A slide that lands after its spin-up starts fails the build.
        SCENES.clear()
        aircraft.SLIDE_OFFSETS['left'] = 4
        try:
            aircraft.build_scene(320, 1, need_faces=False)
        except AssertionError as e:
            assert 'would land after its propeller starts to turn' in str(e), e
        else:
            raise AssertionError('a slide landing after its spin-up starts must fail')
    finally:
        aircraft.SLIDE_OFFSETS.update(saved[0])
        spin.OFFSETS.update(saved[1])
        SCENES.clear()


def test_subjects():
    """E's subject for the safe box is the three engines and the discs their blades sweep: not the
    nacelles or the gear, which are the skin's."""
    s = scene()
    label, pts = s.subjects['engines']
    want = []
    for unit in s.engines.values():
        want += aircraft.points([o for o in unit.parts if o.type == 'MESH' and o not in (unit.blades, unit.hub)])
    discs = [p for unit in s.engines.values() for p in aircraft.prop_disc(unit.prop)]
    assert len(discs) == 3 * 32
    assert len(pts) == len(want) + len(discs), (len(pts), len(want), len(discs))
    assert all((a - b).length < 1e-6 for a, b in zip(pts, want + discs))
    # Each disc is the propeller's radius round its hub, across its axis.
    for unit in s.engines.values():
        hub = unit.prop.matrix_world.translation
        axis = unit.prop.matrix_world.to_3x3() @ Vector((0, 1, 0))
        for p in aircraft.prop_disc(unit.prop):
            assert abs((p - hub).length - aircraft.PROP_R) < 1e-6
            assert abs((p - hub).dot(axis)) < 1e-6


def test_staining_behind_outlets():
    """#31's exhaust staining starts where the exhausts end: behind the ends of the nose engine's
    side outlets and of the wing engines' pipes, and on the wing under the pipes."""
    from skin import materials
    s = scene()
    obj = bpy.data.objects
    s.sc.frame_set(s.stop_frame['engines'])
    nose = airframe_points(obj['engine_nose_exhaust_ring'])
    assert abs(min(p.y for p in nose) - materials.SOOT_AHEAD[1]) < 0.03, min(p.y for p in nose)
    for name in ('left', 'right'):
        pipe = airframe_points(obj[f'exhaust_pipe_{name}'])
        end = min(pipe, key=lambda p: p.y)
        assert abs(end.y - materials.SOOT_AHEAD[0]) < 0.03, (name, end.y)
        assert abs(abs(end.x) - materials.SOOT_X) < 0.03, (name, end.x)


def test_cowl_meets_the_firewall():
    """The nose's accessory cowling ends on the fuselage's outline at the firewall: its rear loop
    passes through every corner of the section there (radial.accessory_cowl())."""
    from engines.layout import FIREWALL_Y
    s = scene()
    s.sc.frame_set(s.stop_frame['engines'])
    cowl = bpy.data.objects['engine_nose_accessory_cowl']
    m = bpy.data.objects['attitude'].matrix_world.inverted() @ cowl.matrix_world
    rear = [m @ v.co for v in cowl.data.vertices]
    rear = [p for p in rear if abs(p.y - FIREWALL_Y) < 1e-4]
    assert rear
    for x, z in aircraft.fuselage_section(FIREWALL_Y)[0]:
        near = min(math.hypot(p.x - x, p.z - z) for p in rear)
        assert near < 1e-4, (x, z, near)


run([test_groups, test_no_disc, test_detail_left_out, test_standins, test_nose_full_size, test_checks,
     test_one_part_with_the_others_as_placeholders, test_slide_clear, test_landing_frame, test_lands_on_mount, test_slide_offset,
     test_subjects, test_staining_behind_outlets, test_cowl_meets_the_firewall])
