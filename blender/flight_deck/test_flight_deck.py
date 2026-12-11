"""Tests of the flight deck (#30) where it meets the airframe (issue #100): the windscreen's centre
post in the drawn fuselage (aircraft.fuselage_mesh()), whole and split.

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

import aircraft  # noqa: E402
from skin import common  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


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


run([test_centre_post_is_drawn_whole_and_split, test_centre_post_is_in_the_forward_drawing])
