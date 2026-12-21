"""Tests of the flight deck (#30) where it meets the airframe (issue #100): the windscreen's centre
post in the drawn fuselage (aircraft.fuselage_mesh()), whole and split; the frames that end at the
open side windows (aircraft.fuselage_structure()), which stop under the sill ledges and at the head
rails; the sill longerons, under the ledges' tops; and the ledges themselves, which carry nothing.
And the light on the instruments at C (#110, aircraft.panel_light()): unseen, lighting the flight
deck alone, and on only from the push in until the move into D.

    blender -b --factory-startup --python-exit-code 1 --python blender/flight_deck/test_flight_deck.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()). The scene is built once, whole: as for any full build, draw the faces first
(npm run faces), for the surroundings' lettering.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from skin import common  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []
REACH = 0.004  # metres: how near a frame's end must come to the ledge or the rail it stops at


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def level(o):
    """o's evaluated vertices (with its modifiers) in the level airframe's frame, and its faces."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    m = bpy.data.objects['attitude'].matrix_world.inverted() @ ev.matrix_world
    pts = [m @ v.co for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return pts, faces


def beside_windows(p):
    """Whether the point is along the side windows' openings, between their aft end and the corner posts."""
    return aircraft.SIDE_WINDOW[0] < p.y < aircraft.POSTS[0]


def opening():
    """The side windows' openings as built: (the sill ledges' underside, their top, the head
    rails' foot), heights in the level airframe's frame."""
    scene()
    ledge, _ = level(bpy.data.objects['flight deck sill ledges'])
    under, top = min(p.z for p in ledge), max(p.z for p in ledge)
    # The head rails' foot along the openings, clear of their ends, where the rails turn down
    # into the windows' aft posts.
    rails, _ = level(bpy.data.objects['flight deck window frames'])
    foot = min(p.z for p in rails if aircraft.SIDE_WINDOW[0] + 0.1 < p.y < aircraft.POSTS[0] - 0.1
               and p.z > aircraft.SIDE_WINDOW[2] - 0.02)
    assert abs(top - aircraft.SIDE_WINDOW[1]) < 1e-4 and abs(top - under - aircraft.LEDGE[0]) < 1e-4, (under, top)
    assert abs(foot - aircraft.SIDE_WINDOW[2]) < 1e-4, foot
    return under, top, foot


def stations():
    """The frames that end at the side windows, by object: each one's places along the fuselage."""
    ys = aircraft.frame_ys()
    n = aircraft.LIGHT_FRAMES + 1
    light = [a + (b - a) * k / n for a, b in zip(ys, ys[1:]) for k in range(1, n)]
    out = {'fuselage_deck_frames': ys, 'fuselage_light_frames': light}
    return {name: [y for y in places if aircraft.SIDE_WINDOW[0] < y < aircraft.POSTS[0]] for name, places in out.items()}


def creases(bm, near):
    """The edges of bm from the centre post's foot to its head, each end within `near` of its place."""
    ends = [aircraft.windscreen_line(k)(0) for k in ('foot', 'head')]
    return [e for e in bm.edges
            if any(all((v.co - p).length < near for v, p in zip(vs, ends)) for vs in (e.verts[:], e.verts[:][::-1]))]


def post(part):
    """The drawn centre post in aircraft.fuselage_mesh(part): (the crease's edge or None, the
    faces on it, the mesh's bmesh, the Freestyle marks' layer or None)."""
    me = aircraft.fuselage_mesh(part)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bm.normal_update()
    crease = creases(bm, 1e-4)
    assert len(crease) <= 1, len(crease)
    marks = bm.edges.layers.bool.get('freestyle_edge')
    return (crease[0] if crease else None), (list(crease[0].link_faces) if crease else []), bm, marks


def test_centre_post_is_drawn_whole_and_split():
    """The windscreen's centre post is a strip of the drawn fuselage down the panes' crease, a
    flange of the outside angle's width along each pane (Robert, 2026-12-11, issue #100): without
    it the crease is an edge with no faces, which Freestyle does not draw, and the two panes'
    openings are one."""
    normal, _ = aircraft.windscreen_inwards()
    width = aircraft.CENTRE_ANGLE[0]
    foot, head = aircraft.windscreen_line('foot'), aircraft.windscreen_line('head')
    for part in ('all', 'forward'):
        crease, faces, bm, marks = post(part)
        assert crease is not None, f'{part}: no edge down the centre post'
        assert len(faces) == 2, (part, len(faces))
        assert not [e for e in bm.edges if not e.link_faces], f'{part}: an edge with no faces is never drawn'
        assert sorted(round(f.calc_center_median().x / abs(f.calc_center_median().x)) for f in faces) == [-1, 1]
        for f in faces:
            side = 1 if f.calc_center_median().x > 0 else -1
            pane = Vector((side * normal.x, normal.y, normal.z))
            # In its pane, which is a few millimetres off flat, and facing out.
            assert f.normal.dot(pane) < -0.999, (part, tuple(f.normal))
            assert len(f.verts) == 4
            outer = [v.co for v in f.verts if v not in crease.verts]
            for line in (foot, head):
                along = (line(1) - line(0)).normalized()
                along.x *= side
                corner = Vector((0, line(0).y, line(0).z)) + along * width
                assert min((p - corner).length for p in outer) < 1e-4, (part, side, tuple(corner))
            for e in f.edges:
                drawn = not (marks and e[marks])
                short = e is not crease and any(v in crease.verts for v in e.verts)
                # Its ends lie along the nose deck's and the header's own borders: marked, so
                # those lines are not drawn twice. The crease and the strip's long edges are drawn.
                assert drawn != short, (part, [tuple(v.co) for v in e.verts], drawn)
                if e is not crease and not short:
                    assert len(e.link_faces) == 1  # a border
        # Sharper than the lines' crease angle, so the crease itself is drawn too.
        assert faces[0].normal.angle(faces[1].normal) > math.pi - math.radians(140)
        bm.free()
    crease, _, bm, _ = post('aft')
    assert crease is None
    bm.free()


def test_centre_post_is_in_the_forward_drawing():
    """In the scene the post is part of the drawn fuselage's forward piece, so it is drawn at A
    and B and fades out over the push in as the finished post fades in behind it."""
    scene()
    o = bpy.data.objects['fuselage forward']
    assert o.name in bpy.data.collections['flight deck skin lines'].objects
    bm = bmesh.new()
    bm.from_mesh(o.data)
    crease = creases(bm, 2 * common.STANDIN_OUT)  # the stand-in's points are pushed out from the skin's
    assert len(crease) == 1 and len(crease[0].link_faces) == 2, [len(e.link_faces) for e in crease]
    bm.free()


def test_frames_stop_under_the_sill_ledges_and_at_the_head_rails():
    """A frame that ends at an open side window stops just under the sill ledge and at the head
    rail's foot, on both sides: none of it is in the opening or in the ledge (Robert, 2026-12-11,
    issue #100: the frames poked up into the sills)."""
    under, top, foot = opening()
    for name, places in stations().items():
        assert places, name
        pts, _ = level(bpy.data.objects[name])
        pts = [p for p in pts if beside_windows(p)]
        inside = [p for p in pts if under - 1e-4 < p.z < foot - 1e-4]
        assert not inside, (name, len(inside), max(p.z for p in inside) - top, min(p.z for p in inside) - foot)
        for y in places:
            for side in (-1, 1):
                here = [p for p in pts if abs(p.y - y) < 0.04 and p.x * side > 0.4]
                below = max(p.z for p in here if p.z < under)
                above = min(p.z for p in here if p.z > foot - 1e-4)
                assert under - below < REACH, (name, y, side, under - below)
                assert above - foot < REACH, (name, y, side, above - foot)


def test_nothing_of_the_structure_shows_in_the_side_windows():
    """Nothing of the structure, its fasteners included, stands above the sill ledges' tops in the
    side windows' openings: the sill longerons, their plates and clips are under the tops."""
    under, top, foot = opening()
    clear = 0.001
    for o in bpy.data.collections['structure'].all_objects:
        if o.type != 'MESH':
            continue
        pts, _ = level(o)
        inside = [p for p in pts if beside_windows(p) and top - clear < p.z < foot - 1e-4]
        assert not inside, (o.name, len(inside), max(p.z for p in inside) - top)


def test_sill_ledges_carry_nothing():
    """The sill ledges are bare along the open side windows: the pen that lay on the port one is
    gone (Robert, 2026-12-11, issue #100), and nothing else of the flight deck is left on them."""
    under, top, foot = opening()
    assert 'pen' not in bpy.data.objects
    pts, faces = level(bpy.data.objects['flight deck sill ledges'])
    ledge = BVHTree.FromPolygons(pts, faces)
    down = Vector((0, 0, -1))
    for o in bpy.data.collections['systems'].all_objects:
        if o.type != 'MESH' or not o.data.polygons:
            continue  # the fasteners are points
        pts, _ = level(o)
        on = [p for p in pts if beside_windows(p) and top < p.z < top + 0.05
              and ledge.ray_cast(p, down, 0.06)[0] is not None]
        assert not on, (o.name, len(on))


def keyed(owner, path, frame):
    """The value of owner's animation at frame, on the curve whose data path ends in path. Read
    from the curve, so the scene stays at the frame it is on."""
    ad = owner.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            for curve in (bag.fcurves if bag else ()):
                if curve.data_path.endswith(path):
                    return curve.evaluate(frame)
    raise KeyError(f'{owner.name}: no curve for {path}')


def panel_light():
    scene()
    return bpy.data.objects['panel light']


def test_panel_light_is_unseen_and_aimed_at_the_panel():
    """The light on the instruments at C (#110) is an area light just above and behind camera C,
    hung from the attitude so it stays with the aircraft, and aimed at the panel. It is hidden
    from the camera and from glossy rays, so no lamp is mirrored in the instruments' glass, the
    bezels or the hubs, which all face it."""
    o = panel_light()
    assert o.type == 'LIGHT' and o.data.type == 'AREA', (o.type, o.data.type)
    assert o.parent is bpy.data.objects['attitude']
    assert not o.visible_camera and not o.visible_glossy
    assert o.visible_diffuse  # it lights by diffuse light alone
    from flight_deck.layout import EYE_C, PANEL_UV, PANEL_W, PANEL_Y
    pos = o.matrix_local.translation
    assert pos.y < EYE_C.y and pos.z > EYE_C.z, tuple(pos)
    assert (pos - EYE_C).length < 0.3, tuple(pos)  # by the eye, so every shadow falls behind its caster
    # Its axis (its local -Z) passes within a few centimetres of the board's middle.
    axis = o.matrix_local.to_quaternion() @ Vector((0, 0, -1))
    t = (PANEL_Y - pos.y) / axis.y
    hit = pos + axis * t
    assert (hit - PANEL_UV(0, 0.5)).length < 0.05, tuple(hit)
    # Its beam takes in the panel, across, and little more.
    half = math.atan2(PANEL_W / 2, PANEL_Y - pos.y)
    assert half < o.data.spread / 2 < half + math.radians(20), (math.degrees(o.data.spread), math.degrees(half))


def test_panel_light_lights_only_the_flight_decks_parts():
    """It lights the flight deck's parts (the systems group) and nothing else: not the flight deck's
    skin and glazing, whose roof and walls it would light as a lamp does, the structure, the body,
    the wing, the engines and propellers seen through the windscreen, or the workshop. Nor the
    panel's pale grey sheet round the board, which it would light to a box brighter than the
    daylit frames beside it."""
    o = panel_light()
    receivers = o.light_linking.receiver_collection
    assert receivers is not None
    lit = set(receivers.all_objects)
    deck = set(bpy.data.collections['systems'].all_objects)
    sheet = bpy.data.objects['panel sheet']
    assert lit == deck - {sheet}, (sorted(x.name for x in lit - deck)[:10], sorted(x.name for x in deck - lit)[:10])
    for name in ('panel', 'panel lower board', 'panel hood', 'panel cheeks', 'pedestal', 'throttles'):
        assert bpy.data.objects[name] in lit, name
    for name in ('flight deck skin', 'structure', 'corrugated skin', 'engine detail', 'skin stand-ins'):
        assert not lit & set(bpy.data.collections[name].all_objects), name
    assert not [x for x in lit if x.name.startswith('workshop')]


def test_panel_light_is_on_at_c_and_off_by_d():
    """It comes up with the flight deck as it is built over the push in, so A and B do not change;
    is at its full strength at C; and goes with the structure's lights as the wing is built over
    the move into D, so it is off at D and on every frame after it, the loops included."""
    s = scene()
    light = panel_light().data
    energy = lambda f: keyed(light, 'energy', f)  # noqa: E731
    stop = s.stop_frame
    for f in range(1, stop['structure'] + 1):
        assert energy(f) == 0.0, (f, energy(f))
    assert abs(energy(stop['systems']) - aircraft.PANEL_LIGHT_WATTS) < 1e-6, energy(stop['systems'])
    for f in range(stop['skin'], s.sc.frame_end + 1):
        assert energy(f) == 0.0, (f, energy(f))
    # The structure's key light, whose schedule it follows out, is off by D too.
    key = bpy.data.lights['structure key']
    assert keyed(key, 'energy', stop['skin']) == 0.0
    cd = next(m for m in s.moves if m['name'] == 'systems-skin')
    for f in range(cd['first'], cd['last'] + 1):  # never above its strength at C
        assert -1e-6 <= energy(f) <= aircraft.PANEL_LIGHT_WATTS + 1e-6, (f, energy(f))


run([test_centre_post_is_drawn_whole_and_split, test_centre_post_is_in_the_forward_drawing,
     test_frames_stop_under_the_sill_ledges_and_at_the_head_rails,
     test_nothing_of_the_structure_shows_in_the_side_windows, test_sill_ledges_carry_nothing,
     test_panel_light_is_unseen_and_aimed_at_the_panel, test_panel_light_lights_only_the_flight_decks_parts,
     test_panel_light_is_on_at_c_and_off_by_d])
