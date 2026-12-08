"""Tests of the glazing (#31): the cabin windows' panes and pressed frames (glazing.py) and the
skin's glass (materials.glass()).

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_glazing.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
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
from skin import check, common, glazing, materials  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once, with the whole skin."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
        aircraft.go_to(SCENE[0].sc, SCENE[0].stop_frame['skin'])
    return SCENE[0]


def evaluated(name):
    """The object's mesh as it renders, its modifiers applied, in the level airframe's frame (the
    attitude empty's, which the skin hangs from)."""
    o = bpy.data.objects[name]
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    me.transform(o.matrix_basis)
    return me


def islands(me):
    """The mesh's connected pieces, as lists of vertex positions."""
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, piece = [v], []
        seen.add(v.index)
        while stack:
            u = stack.pop()
            piece.append(u.co.copy())
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        out.append(piece)
    bm.free()
    return out


def piece_of(pieces, w):
    """The piece whose middle lies at window w's middle (within 0.01 m along y and z), on its side."""
    yc, zc = (w.y0 + w.y1) / 2, (w.z0 + w.z1) / 2
    hits = []
    for piece in pieces:
        mid = sum(piece, Vector()) / len(piece)
        if mid.x * w.side > 0 and abs(mid.y - yc) < 0.01 and abs(mid.z - zc) < 0.01:
            hits.append(piece)
    return hits


def test_one_pane_per_window_set_in_behind_the_wall():
    scene()
    windows = common.cabin_windows()
    me = evaluated('skin window panes')
    pieces = islands(me)
    assert len(pieces) == len(windows), (len(pieces), len(windows))
    for w in windows:
        hits = piece_of(pieces, w)
        assert len(hits) == 1, (w, len(hits))
        yc, zc = (w.y0 + w.y1) / 2, (w.z0 + w.z1) / 2
        # The pane's middle: the points through its middle, on both its faces.
        mid = [p for p in hits[0] if abs(p.y - yc) < 0.01 and abs(p.z - zc) < 0.01]
        assert mid, w
        centre = sum(mid, Vector()) / len(mid)
        inset = aircraft.wall_x(centre.y, centre.z) - w.side * centre.x
        assert abs(inset - 0.004) <= 0.002, (w, inset)
        xs = [w.side * p.x for p in mid]
        assert abs(max(xs) - min(xs) - glazing.PANE) < 0.0005, (w, max(xs) - min(xs))  # 4 mm thick
    bpy.data.meshes.remove(me)


def test_panes_are_marked_thick():
    scene()
    me = evaluated('skin window panes')
    attr = me.attributes.get(glazing.THICK)
    assert attr is not None and attr.domain == 'POINT'
    assert all(d.value == 1.0 for d in attr.data)
    bpy.data.meshes.remove(me)


def test_one_frame_per_window_riveted():
    scene()
    windows = common.cabin_windows()
    me = evaluated('skin window frames')
    pieces = islands(me)
    assert len(pieces) == len(windows), (len(pieces), len(windows))
    for w in windows:
        assert len(piece_of(pieces, w)) == 1, w
    bpy.data.meshes.remove(me)
    to_airframe = scene().att.matrix_world.inverted()
    heads = [to_airframe @ p for o in bpy.data.collections['skin fasteners'].all_objects if o.type == 'MESH'
             for p in check._heads(o)[0]]
    for w in windows:
        g = glazing.RIVET_ROW
        perimeter = 2 * (w.y1 - w.y0 + w.z1 - w.z0) - (8 - 2 * math.pi) * (w.r + g) + 8 * g
        near = [p for p in heads if p.x * w.side > 0 and w.y0 - g - 0.01 < p.y < w.y1 + g + 0.01
                and w.z0 - g - 0.01 < p.z < w.z1 + g + 0.01]
        assert len(near) >= perimeter / 0.045 - 1, (w, len(near), perimeter / 0.045)


def test_frames_and_rivets_inside_the_standins():
    scene()
    coll = bpy.data.collections
    objs = [bpy.data.objects['skin window frames'], bpy.data.objects['skin window panes']]
    rivets = [o for o in coll['skin fasteners'].all_objects if o.type == 'MESH']
    assert check.covered(objs + rivets, list(coll['skin stand-ins'].objects)) == []


def test_glass_is_real():
    scene()
    m = materials.make()['glass']
    nodes = m.node_tree.nodes
    bsdfs = [n for n in nodes if n.type in ('BSDF_PRINCIPLED', 'BSDF_GLASS')]
    assert bsdfs
    bsdf = bsdfs[0]
    if bsdf.type == 'BSDF_PRINCIPLED':
        assert bsdf.inputs['Transmission Weight'].default_value >= 0.9
    # Thick panes refract at the glass's IOR; thin ones (a single face) pass rays straight on.
    ior = bsdf.inputs['IOR']
    assert ior.is_linked
    src = ior.links[0].from_node
    assert src.type == 'MAP_RANGE' and abs(src.inputs['To Max'].default_value - 1.52) < 1e-6
    attr = src.inputs['Value'].links[0].from_node
    assert attr.type == 'ATTRIBUTE' and attr.attribute_name == glazing.THICK
    # Both faces render: no backface switch to clear.
    assert not [n for n in nodes if n.type == 'NEW_GEOMETRY']
    # The flight deck's panes use a copy of it.
    deck = bpy.data.objects['flight deck glazing'].data.materials[0]
    assert deck.name.startswith('skin glass')


run([test_one_pane_per_window_set_in_behind_the_wall, test_panes_are_marked_thick,
     test_one_frame_per_window_riveted, test_frames_and_rivets_inside_the_standins, test_glass_is_real])
