"""Tests of the engines package's plumbing in aircraft.py (#32): its collections and build groups,
the lines layer, the engines' stand-ins, the nose propeller's drawn blade seen through the
windscreen at C (#109), the nose engine's size, the propeller discs' retirement,
the checks (check.py), building one part with the others as placeholders, and the parts together
in the scene: each engine clear of the airframe once landed (it may pass through it on the way), its
cowling coming down open and shutting, its landing frame and offset, E's subject
for the safe box, the exhaust staining behind the outlets and where the exhausts end (exhausts()).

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
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from skin.testing import run  # noqa: E402

SCENES = {}
THROUGH_WINDSCREEN = 0.5  # metres of the nose propeller's upper blade seen through the windscreen at C
# The least the nose propeller's upper blade stands from level in the frame at C, so that it crosses
# the workshop's girders and diagonal braces seen through the pane, not along a brace (#109)
STEEP = math.radians(55)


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


def drawn_in_view(layer, obj, cam):
    """The lines layer's view of obj's long edges (its blades' edges, for a propeller's stand-in)
    from cam, as Freestyle would draw them, by ray-casting: for each point on them every centimetre
    of radius from obj's own axis (its local y), whether it is in frame and nothing the layer holds
    lies between it and the camera. Returns {(blade, through the glazing): {radius in cm: (x, y)}},
    blade +1 or -1 along obj's local x, the point's place in a 1440 by 1000 frame, and through the
    glazing True where the ray passes a pane of the flight deck's glazing, whether or not the layer
    holds it."""
    dg = layer.depsgraph
    dg.update()
    eye = cam.matrix_world.translation.copy()

    def mesh(o):
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        out = ([ev.matrix_world @ v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons],
               [tuple(e.vertices) for e in me.edges])
        ev.to_mesh_clear()
        return out

    def held(lc):
        if lc.exclude:
            return []
        return [*lc.collection.objects, *(o for c in lc.children for o in held(c))]
    pts, _, edges = mesh(obj)
    lo = Vector([min(min(p[i] for p in pts), eye[i]) - 0.2 for i in range(3)])
    hi = Vector([max(max(p[i] for p in pts), eye[i]) + 0.2 for i in range(3)])
    verts, faces = [], []
    for o in set(held(layer.layer_collection)):
        if o.type != 'MESH' or o.hide_render or o == obj:
            continue
        box = [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.evaluated_get(dg).bound_box]
        if any(max(p[i] for p in box) < lo[i] or min(p[i] for p in box) > hi[i] for i in range(3)):
            continue
        v, f, _ = mesh(o)
        faces += [tuple(len(verts) + i for i in face) for face in f]
        verts += v
    tree = BVHTree.FromPolygons(verts, faces)
    panes = BVHTree.FromPolygons(*mesh(bpy.data.objects['flight deck glazing'])[:2])
    local = obj.evaluated_get(dg).matrix_world.inverted()
    sc = bpy.context.scene
    seen = {}
    for a, b in edges:
        if (pts[a] - pts[b]).length < 0.1:  # across a blade, not along it
            continue
        for i in range(101):
            p = pts[a].lerp(pts[b], i / 100)
            q = local @ p
            uv = world_to_camera_view(sc, cam, p)
            if not (0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0):
                continue
            ray = p - eye
            if tree.ray_cast(eye, ray.normalized(), ray.length - 0.01)[0] is not None:
                continue
            glazed = panes.ray_cast(eye, ray.normalized(), ray.length)[0] is not None
            at = (round(uv.x * aircraft.FRAME[0]), round((1 - uv.y) * aircraft.FRAME[1]))
            seen.setdefault((1 if q.x > 0 else -1, glazed), {})[round(math.hypot(q.x, q.z) * 100)] = at
    return seen


def test_nose_propeller_through_the_windscreen():
    """At C the nose propeller's drawn upper blade is seen through a pane of the windscreen (#109),
    clear of the centre post and the compass: its rest angle (spin.STARTS) stands it across the
    port pane, and the glass, left out of the lines layer, hides no lines. Ray-cast from camera C
    against what the lines layer holds. The blade stands steeply in the frame (STEEP): at 45 degrees
    its edges lay along one of the workshop's diagonal braces behind the pane and read as the
    brace's own."""
    s = scene()
    aircraft.go_to(s.sc, s.stop_frame['systems'])
    try:
        blades = bpy.data.objects['drawn prop_nose_blades']
        seen = drawn_in_view(s.sc.view_layers['lines'], blades, s.cam)
        glazed = {k: v for k, v in seen.items() if k[1]}
        assert (-1, True) in glazed, sorted(seen)  # the port blade, which stands up
        radii = sorted(glazed[(-1, True)])
        assert len(radii) >= THROUGH_WINDSCREEN * 100, (len(radii), radii[0], radii[-1])
        assert radii[-1] >= 140, radii[-1]  # out to the tip, or nearly
        m = blades.matrix_world
        hub, out = (world_to_camera_view(s.sc, s.cam, m @ Vector(p)) for p in ((0, 0, 0), (-1, 0, 0)))
        rise = math.atan2(abs(out.y - hub.y) * aircraft.FRAME[1], abs(out.x - hub.x) * aircraft.FRAME[0])
        assert rise >= STEEP, math.degrees(rise)
    finally:
        aircraft.go_to(s.sc, 1)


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


# Engine parts may pass through the airframe as they come down: the scene does not simulate an
# engine install (Robert, 2026-12-09). What matters is where they land: from the landing frame on,
# each engine's parts, and at E its cowling's halves, shut, clear LANDED_GAP of what is round them:
# the wing and its fairing (their drawing's stand-ins, 14 mm outside the corrugated skin), the
# nacelles' struts and braces, the nose deck (the flight deck's finished skin and its drawing);
# for the nose engine everything in the bay (the firewall, its mount, the oil tank, the lines,
# leads and rods); for each wing engine everything at its nacelle's front (its mount, the fairing,
# its lip, the firewall, the frames, the lines, rods and leads and the exhaust pipe). But for where
# they are meant to meet, within MEET of each other: the supercharger section's flange on its mount
# (test_lands_on_mount), a wing engine's outlet stub on its exhaust pipe's flange, a wing cowling's
# halves on the nacelle's lip and fairing, and the nose's on the fuselage's skin at the firewall.
LANDED_GAP = 0.005
MEET = 0.005
SLIDE_PAST = ['wing', 'wing fairing', 'flight deck skin', 'fuselage forward']
NOSE_PAST = ['nose_firewall', 'mount_nose', 'nose_oil_tank', 'nose_lines', 'nose_leads', 'nose_controls']
WING_PAST = ['mount_{}', 'nacelle_{}', 'nacelle_{}_lip', 'nacelle_{}_firewall', 'nacelle_{}_frames', 'nacelle_{}_lines',
             'nacelle_{}_controls', 'nacelle_{}_leads', 'exhaust_pipe_{}']


def bolted(name):
    """The pairs (engine part, airframe part) bolted together once the engine named lands: the
    crankcase's flange on the mount's lugs, and a wing engine's exhaust stub in its pipe's flange.
    Only these may touch or cross."""
    out = {(f'engine_{name}_crankcase', f'mount_{name}')}
    if name != 'nose':
        out.add((f'engine_{name}_exhaust_ring', f'exhaust_pipe_{name}'))
    return out


def seats(name):
    """The pairs (cowling half, airframe part) where the engine named's cowling closes onto the
    airframe once it lands: a wing cowl half onto its nacelle and its lip, a nose half onto the
    skin at the firewall. They come within LANDED_GAP but must never cross."""
    out = set()
    for side in ('port', 'starboard'):
        half = f'engine_{name}_cowl_{side}'
        if name == 'nose':
            out |= {(half, 'flight deck skin'), (half, 'fuselage forward')}
        else:
            out |= {(half, f'nacelle_{name}_lip'), (half, f'nacelle_{name}')}
    return out


def meets(name):
    """The pairs (engine part, airframe part) that are meant to meet once the engine named lands."""
    return bolted(name) | seats(name)


def test_landed_clear():
    """From the landing frame on, nothing of an engine passes through the airframe, its cowling's
    halves included as they swing shut: at every frame from its landing frame to E, and at every
    third frame of both engine loops, everything clears LANDED_GAP but for what is meant to meet;
    of that, the cowling's halves never cross what they close onto (only the bolted pairs may);
    and at E what is meant to meet meets, within MEET."""
    from engines import check
    s = scene()
    obj = bpy.data.objects
    struts = [o for o in obj if o.name.startswith(('nacelle_left_strut_', 'nacelle_right_strut_'))
              or o.name in ('nacelle_left_brace', 'nacelle_right_brace')]
    assert len(struts) == 10, [o.name for o in struts]
    loops = [f for lp in s.loops for f in range(lp['first'], lp['last'] + 1, 3)]
    assert loops
    hits, crossed, apart = [], [], []
    for name, unit in s.engines.items():
        own = NOSE_PAST if name == 'nose' else [n.format(name) for n in WING_PAST]
        past = [obj[n] for n in SLIDE_PAST + own] + struts
        meet, seat = meets(name), seats(name)
        parts = [o for o in unit.parts if o.type == 'MESH']
        for f in list(range(slide_frames(s, name)[-1], s.stop_frame['engines'] + 1)) + loops:
            s.sc.frame_set(f)
            # Only what is there at the frame: a hidden object's world matrix is not updated.
            here = [p for p in past if not p.hide_render]
            close = check.clear(parts, here, LANDED_GAP)
            hits += [(f, a, b) for a, b in close if (a, b) not in meet]
            crossed += [(f, a, b) for a, b in sorted(seat) if not obj[b].hide_render
                        and check.overlap(obj[a], obj[b])]
        s.sc.frame_set(s.stop_frame['engines'])
        for a, b in meet:
            if obj[b].hide_render:
                continue
            d = check.distance(obj[a], obj[b])
            if d > MEET:
                apart.append((a, b, round(d, 4)))
    assert not hits, hits
    assert not crossed, crossed
    assert not apart, apart
    # Each engine still comes down ahead of its mount and then aft onto it (its look, which Robert
    # accepted), and each accessory section is among what was tested.
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    for name, unit in s.engines.items():
        path = [aircraft.slide(f, de['first'], de['last'], aircraft.SLIDE_OFFSETS[name], aircraft.SLIDE_AHEAD[name])
                for f in slide_frames(s, name)]
        assert any(a > 0 and h == 0.0 for a, h in path[:-1]), name
        assert f'engine_{name}_accessories' in [o.name for o in unit.parts], name


def test_cowls_come_down_open_and_shut():
    """Each cowling comes down straight onto its place, arriving as its engine lands, its halves
    swung open by 60 degrees or more like gull-wing doors; they swing shut over at least 8 frames,
    shut before the move's last frame, so E's still shows them shut, meeting along the bottom seam
    within a few millimetres. Its offset moves it with its engine."""
    from engines import check
    s = scene()
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    obj = bpy.data.objects
    for name, unit in s.engines.items():
        assert unit.cowl is not None and len(unit.hinges) == 2, name
        land = slide_frames(s, name)[-1]
        s.sc.frame_set(s.stop_frame['engines'])
        home = unit.cowl.matrix_world.translation.copy()
        s.sc.frame_set(land - 3)
        assert (unit.cowl.matrix_world.translation - home).length > 0.05, name  # still coming down
        s.sc.frame_set(land)
        ahead = bpy.data.objects['attitude'].matrix_world.to_3x3() @ Vector((0, aircraft.COWL_SEAT[name], 0))
        assert (unit.cowl.matrix_world.translation - home - ahead).length < 1e-6, name
        for hinge, side in unit.hinges:
            assert abs(hinge.rotation_axis_angle[0]) >= math.radians(60), (name, side)
            assert hinge.rotation_axis_angle[0] * side < 0, (name, side)  # swung up and outwards
        shut = next(f for f in range(land, de['last'] + 2)
                    if (s.sc.frame_set(f) or True) and all(abs(h.rotation_axis_angle[0]) < 1e-6 for h, _ in unit.hinges))
        assert shut - land >= 8, (name, shut - land)
        assert shut <= de['last'], (name, shut, de['last'])
        s.sc.frame_set(s.stop_frame['engines'])
        port, star = obj[f'engine_{name}_cowl_port'], obj[f'engine_{name}_cowl_starboard']
        assert check.distance(port, star) <= 0.003, name
        # the bottom seam: each of the port half's points along it has the starboard half's within
        # 3 mm (the sheet's points, in the level airframe's frame)
        from engines.layout import ENGINES
        x, _, z = ENGINES[name]
        a_pts, b_pts = ([to_airframe(q) for q in check._evaluated(o)[0]] for o in (port, star))
        seam = [q for q in a_pts if abs(q.x - x) < 0.0015 and q.z < z - 0.2]
        assert seam, name
        assert max(min((q - r).length for r in b_pts if abs(r.x - x) < 0.01) for q in seam) <= 0.003, name
    s.sc.frame_set(s.stop_frame['engines'])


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
    # With no ahead (the cowlings') straight down; with ahead (every engine's) down ahead of its
    # mount, then straight aft.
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


def test_cowl_offset_cap():
    """The cowling caps each engine's offset: it must be shut by the move from D to E's last frame,
    and the nose's seated too (COWL_SEAT_FRAMES counts only where COWL_SEAT does). At the cap the
    scene builds; one frame past it, the build fails with the cowling's message."""
    from engines import spin
    s = scene()
    de = next(m for m in s.moves if m['name'] == 'skin-engines')
    caps = {}
    for name in s.engines:
        assert aircraft.SLIDE_OFFSETS[name] == 0, name
        seat = aircraft.COWL_SEAT_FRAMES if aircraft.COWL_SEAT[name] > 0 else 0
        caps[name] = de['last'] - aircraft.COWL_CLOSE - seat - slide_frames(s, name)[-1]
    # With today's timing (the plan's #32 record): 3 for the nose, 5 for the wing engines.
    assert caps == {'nose': 3, 'left': 5, 'right': 5}, caps
    saved = dict(aircraft.SLIDE_OFFSETS), dict(spin.OFFSETS)
    try:
        SCENES.clear()
        aircraft.SLIDE_OFFSETS.update(caps)
        spin.OFFSETS.update(caps)
        aircraft.build_scene(320, 1, need_faces=False)
        for name in ('nose', 'left'):
            SCENES.clear()
            aircraft.SLIDE_OFFSETS.update(saved[0])
            spin.OFFSETS.update(saved[1])
            aircraft.SLIDE_OFFSETS[name] = spin.OFFSETS[name] = caps[name] + 1
            try:
                aircraft.build_scene(320, 1, need_faces=False)
            except AssertionError as e:
                assert f"the {name} engine's cowling would not be shut by E" in str(e), e
            else:
                raise AssertionError(f'the {name} engine one frame past its cap must fail')
    finally:
        aircraft.SLIDE_OFFSETS.update(saved[0])
        spin.OFFSETS.update(saved[1])
        SCENES.clear()


def test_subjects():
    """E's subject for the safe box is the three engines and the discs their blades sweep: not the
    nacelles or the gear, which are the skin's."""
    s = scene()
    s.sc.frame_set(s.stop_frame['engines'])
    label, pts = s.subjects['engines']
    want = []
    for unit in s.engines.values():
        want += aircraft.points([o for o in unit.parts if o.type == 'MESH' and o not in (unit.blades, unit.hub)])
    assert len(pts) == len(want) + 3 * 32, (len(pts), len(want))
    assert all((a - b).length < 1e-6 for a, b in zip(pts, want))
    # Each disc is the propeller's radius round its hub, across its axis, with its points evenly round
    # it. Where on the circle they start depends on how far the propeller has turned, so it isn't checked.
    discs = pts[len(want):]
    for i, unit in enumerate(s.engines.values()):
        disc = discs[32 * i:32 * (i + 1)]
        hub = unit.prop.matrix_world.translation
        axis = unit.prop.matrix_world.to_3x3() @ Vector((0, 1, 0))
        for p, after in zip(disc, disc[1:] + disc[:1]):
            assert abs((p - hub).length - aircraft.PROP_R) < 1e-6
            assert abs((p - hub).dot(axis)) < 1e-6
            assert abs((after - p).length - 2 * aircraft.PROP_R * math.sin(math.pi / 32)) < 1e-5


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


def test_exhausts():
    """engines.exhausts() (#115) gives each engine's exhaust ends as the built pipes have them at E:
    one under each wing engine's nacelle, at its pipe's open end, and the nose engine's two side
    outlets, all pointing aft, where #31's staining starts."""
    from engines import exhausts
    from skin import materials
    s = scene()
    obj = bpy.data.objects
    s.sc.frame_set(s.stop_frame['engines'])
    ends = exhausts()
    assert sorted(ends) == ['left', 'nose', 'right'], sorted(ends)
    assert [len(ends[n]) for n in ('left', 'nose', 'right')] == [1, 2, 1]
    for name, pipes in ends.items():
        built = airframe_points(obj[f'exhaust_pipe_{name}' if name != 'nose' else 'engine_nose_exhaust_ring'])
        for end, direction in pipes:
            assert abs(direction.length - 1) < 1e-6 and direction.y < -0.9, (name, direction)
            # The open end's rim: the built points within a pipe's radius of the end, a little ahead.
            rim = [p for p in built if (p - end).length < 0.07 and (p - end).dot(direction) > -0.03]
            assert rim, (name, end)
            centre = sum(rim, Vector()) / len(rim)
            assert (centre - end).length < 0.03, (name, end, centre)
            assert not [p for p in built if (p - end).dot(direction) > 0.005 and (p - end).length < 0.2], name
            if name == 'nose':
                assert abs(end.y - materials.SOOT_AHEAD[1]) < 0.03, end
            else:
                assert abs(end.y - materials.SOOT_AHEAD[0]) < 0.03 and abs(abs(end.x) - materials.SOOT_X) < 0.03, end
    assert sorted(round(e.x, 2) for e, _ in ends['nose']) == sorted(-round(e.x, 2) for e, _ in ends['nose'])


def test_cowl_meets_the_firewall():
    """The nose's cowling ends on the fuselage's outline at the firewall, shut at E: its two halves'
    rear edges pass through every corner of the section there (radial.cowl_loops())."""
    from engines.layout import FIREWALL_Y
    s = scene()
    s.sc.frame_set(s.stop_frame['engines'])
    rear = []
    for side in ('port', 'starboard'):
        cowl = bpy.data.objects[f'engine_nose_cowl_{side}']
        m = bpy.data.objects['attitude'].matrix_world.inverted() @ cowl.matrix_world
        rear += [p for p in (m @ v.co for v in cowl.data.vertices) if abs(p.y - FIREWALL_Y) < 1e-4]
    assert rear
    for x, z in aircraft.fuselage_section(FIREWALL_Y)[0]:
        near = min(math.hypot(p.x - x, p.z - z) for p in rear)
        assert near < 1e-4, (x, z, near)


run([test_groups, test_no_disc, test_detail_left_out, test_standins, test_nose_propeller_through_the_windscreen,
     test_nose_full_size, test_checks,
     test_one_part_with_the_others_as_placeholders, test_landed_clear, test_cowls_come_down_open_and_shut,
     test_landing_frame, test_lands_on_mount, test_slide_offset, test_cowl_offset_cap,
     test_subjects, test_staining_behind_outlets, test_exhausts, test_cowl_meets_the_firewall])
