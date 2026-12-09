"""Tests of the nose's open engine bay (#32, blender/engines/nose.py): the bay open ahead of the
firewall at D, the nose deck and the flight deck's finished skin ending at the firewall, the nose
deck's sheet smooth, and the bay's own checks with the nose engine landed.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_nose.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from engines import check, nose  # noqa: E402
from engines.layout import FIREWALL_Y  # noqa: E402
from skin import fuselage  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def first_hit(origin, d, reach):
    """The name of the first object a ray from origin along d (the level airframe's frame) meets
    within reach, past the engines (which wait above their mounts at D) and the drawing's stand-ins
    (clear faces, never rendered); None if none."""
    s = scene()
    coll = bpy.data.collections
    skip = set(coll['engines'].all_objects) | set(coll['engine stand-ins'].all_objects) \
        | set(coll['skin stand-ins'].all_objects)
    deps = bpy.context.evaluated_depsgraph_get()
    m = s.att.matrix_world
    start, d = m @ origin, (m.to_3x3() @ d).normalized()
    left = reach
    while left > 1e-4:
        hit, loc, _, _, ob, _ = s.sc.ray_cast(deps, start, d, distance=left)
        if not hit:
            return None
        o = ob.original
        if o not in skip and not o.hide_render:
            return o.name
        step = (loc - start).length + 1e-4
        left -= step
        start = start + d * step
    return None


def bay(name):
    """Whether the object named is the bay's: its own parts, the nose engine's mount on the
    firewall, or their fasteners."""
    return (name.startswith('nose_') or name == 'mount_nose'
            or name in bpy.data.collections['engine fasteners'].all_objects)


def test_bay_open():
    s = scene()
    aircraft.go_to(s.sc, s.stop_frame['skin'])
    ring, _ = aircraft.inset_ring(FIREWALL_Y, 0.0)
    zs = [p.z for p in ring]
    c = Vector((0.0, FIREWALL_Y, (min(zs) + max(zs)) / 2))
    for off in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
        p = c + Vector((off[0], 1.0, off[1]))
        name = first_hit(p, Vector((0, -1, 0)), 1.2)
        assert name is not None and bay(name), (off, name)


def deck_faces(bm):
    """The nose deck's faces in bm, the flight deck's sheet (forward_mesh()): ahead of the
    windscreen's foot, over the sides' heads (aircraft.cockpit_section())."""
    sill = aircraft.WINDSCREEN_SILL[0]
    out = []
    for f in bm.faces:
        if min(v.co.y for v in f.verts) < sill - 0.002:  # the sheet lies a millimetre in
            continue
        c = f.calc_center_median()
        if c.z > aircraft.cockpit_section(c.y)[0][2] - aircraft.INSIDE_DRAWN - 1e-4:
            out.append(f)
    return out


def test_deck_ends():
    s = scene()
    inv = s.att.matrix_world.inverted()
    objs = [o for o in bpy.data.collections['flight deck corrugated'].all_objects if o.type == 'MESH']
    assert objs
    for o in objs:
        far = max((inv @ p).y for p in check._evaluated(o)[0])
        assert far <= FIREWALL_Y + 0.005, (o.name, far)
    me = fuselage.forward_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    deck = deck_faces(bm)
    assert deck
    far = max(v.co.y for f in deck for v in f.verts)
    bm.free()
    bpy.data.meshes.remove(me)
    assert far <= FIREWALL_Y + 0.005, far


def test_deck_smooth():
    me = fuselage.forward_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    deck = set(deck_faces(bm))
    assert len(deck) > 10, len(deck)
    worst = 0.0
    for e in bm.edges:
        faces = [f for f in e.link_faces if f in deck]
        if len(faces) == 2:
            worst = max(worst, math.degrees(faces[0].normal.angle(faces[1].normal, 0.0)))
    bm.free()
    bpy.data.meshes.remove(me)
    assert worst < 8.0, worst


def test_checks():
    s = scene()
    for stop in ('skin', 'engines'):  # the bay waiting at D, and the nose engine landed in it at E
        aircraft.go_to(s.sc, s.stop_frame[stop])
        assert nose.checks() == [], (stop, nose.checks())


run([test_bay_open, test_deck_ends, test_deck_smooth, test_checks])
