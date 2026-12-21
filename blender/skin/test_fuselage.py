"""Tests of the fuselage's skin (#31, skin/fuselage.py): the corrugated skin aft of the flight
deck's bulkhead, its cabin windows' openings, the cabin door, the seams' rivets, and the flight
deck's finished skin forward of the bulkhead (forward_mesh()).

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_fuselage.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()). The scene is built once, with every part of the skin, so the structure has its
skins round it (the tail's inside the tail's).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from skin import check, common, fuselage  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene with the fuselage's skin only, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, need_faces=False))
    return SCENE[0]


def tree(me):
    """A BVH tree of the mesh me, in its own coordinates: the level airframe's, for the skin."""
    return BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


def skins():
    return [o for o in bpy.data.collections['corrugated skin'].all_objects if o.type == 'MESH']


def outward(t, side, y, z, reach=0.2):
    """Where a ray out through the side wall (side -1 port, 1 starboard) at (y, z) meets tree t,
    from 5 cm inside the wall, or None."""
    x = side * (aircraft.wall_x(y, z) - 0.05)
    hit, _, _, _ = t.ray_cast(Vector((x, y, z)), Vector((side, 0, 0)), reach)
    return hit


def test_skin_is_corrugated_and_not_too_heavy():
    scene()
    me = bpy.data.objects['skin fuselage'].data
    assert 50_000 < len(me.vertices) < 600_000, len(me.vertices)
    t = tree(me)
    # Up the port wall in the cabin, the skin stands out from the smooth wall by 0 to DEPTH.
    y = 0.3
    outs = []
    for k in range(80):
        z = 1.5 + k * 0.002
        hit = outward(t, -1, y, z)
        assert hit is not None, z
        outs.append(-hit.x - aircraft.wall_x(y, z))
    assert min(outs) > -1e-4 and max(outs) < common.DEPTH + 1e-4, (min(outs), max(outs))
    assert max(outs) - min(outs) > 0.9 * common.DEPTH, (min(outs), max(outs))


def test_cabin_windows_are_cut():
    scene()
    t = tree(bpy.data.objects['skin fuselage'].data)
    for w in common.cabin_windows():
        y, z = (w.y0 + w.y1) / 2, (w.z0 + w.z1) / 2
        assert outward(t, w.side, y, z) is None, w
        # The opening is the window's outline: just outside it, the skin is there, and just
        # inside it, not.
        for d, there in ((0.0025, True), (-0.0025, False)):
            for at in ((y, w.z0 - d), (y, w.z1 + d), (w.y0 - d, z), (w.y1 + d, z)):
                assert (outward(t, w.side, *at) is not None) == there, (w, d, at)
        # The corners are rounded: inside the square corner, outside the rounded one, is skin.
        assert outward(t, w.side, w.y0 + 0.008, w.z0 + 0.008) is not None, w
        assert outward(t, w.side, w.y0 + w.r, w.z0 + 0.008) is None, w


def test_aft_skin_is_there():
    scene()
    t = tree(bpy.data.objects['skin fuselage'].data)
    for side in (-1, 1):
        assert outward(t, side, -6.5, 2.4) is not None


def test_cabin_door():
    scene()
    t = tree(bpy.data.objects['skin fuselage'].data)
    door = bpy.data.objects['skin cabin door']
    td = tree(door.data)
    yc, r, z0, z1, _ = aircraft.door_shape(0.0)
    zm = (z0 + z1) / 2
    assert outward(t, 1, yc, zm) is None, 'the door is cut out of the starboard side'
    assert outward(td, 1, yc, zm) is not None, 'the door fills it'
    assert outward(t, -1, yc, zm) is not None, 'the port side has no door'
    # A gap between the door and the side, across its straight sides.
    for y in (yc - r + 0.0015, yc + r - 0.0015):
        assert outward(t, 1, y, zm) is None and outward(td, 1, y, zm) is None, y
    assert outward(t, 1, yc + r + 0.01, zm) is not None
    assert [m.name for m in door.data.materials] == ['skin metal']
    fittings = bpy.data.objects['skin cabin door fittings']
    assert len(fittings.data.polygons) >= 18, 'two hinge plates and a handle'


def test_materials():
    scene()
    assert [m.name for m in bpy.data.objects['skin fuselage'].data.materials] == ['skin metal']
    sheet = bpy.data.objects['flight deck skin']
    assert [m.name for m in sheet.data.materials] == ['skin deck metal (flight deck skin)']


def test_structure_is_inside_the_skin_and_the_skin_inside_its_stand_ins():
    scene()
    objs = skins()
    rivets = [o for o in bpy.data.collections['skin fasteners'].all_objects if o.type == 'MESH']
    assert rivets, 'the seams have rivets'
    assert check.clearance(objs) == []
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    assert check.covered(objs + rivets, standins) == []


def test_seams_are_riveted():
    """The seams' rivets are the body's, built with it at C (#108)."""
    s = scene()
    rivets = bpy.data.objects['skin_body_rivets']
    inv = s.att.matrix_world.inverted()
    pts = [inv @ (rivets.matrix_world @ v.co) for v in rivets.data.vertices]
    from flight_deck.layout import BULKHEAD_Y
    for y in [y for y in aircraft.frame_ys() if y < BULKHEAD_Y]:  # a ring at every heavy frame aft
        ring = [p for p in pts if abs(p.y - y) < 0.004]
        assert len(ring) > 20, (y, len(ring))
    # Where the cabin's sheets lap over the flight deck's, just aft of the bulkhead.
    lap = [p for p in pts if abs(p.y - (BULKHEAD_Y - fuselage.LAP)) < 0.004]
    assert len(lap) > 40, len(lap)
    # Along the floor's corners, between the frames.
    corner = [p for p in pts if -1.0 < p.y < -0.2 and abs(p.z - 1.25) < 0.01 and p.x < 0]
    assert len(corner) > 10, len(corner)
    for w in common.cabin_windows():  # none in the openings
        assert not [p for p in pts if w.y0 < p.y < w.y1 and w.z0 < p.z < w.z1 and p.x * w.side > 0], w


def deck_sheet():
    """forward_mesh() as an object hung where the flight deck's skin is, with its sheet."""
    s = scene()
    o = bpy.data.objects.new('forward test', fuselage.forward_mesh())
    bpy.context.scene.collection.objects.link(o)
    o.parent = s.att
    mod = o.modifiers.new('sheet', 'SOLIDIFY')
    mod.thickness = aircraft.SKIN_THICK
    mod.offset = -1.0
    bpy.context.view_layer.update()
    return o


def deck_pierces(me):
    """For the flight deck's sheet me (without its bulkheads), each structure object's worst
    vertex forward of the bulkhead outside the sheet's inner face, in metres: {name: depth}. The
    sheet's bulkheads face along the fuselage, so check.clearance() cannot test it; this does,
    against the sheet alone. A vertex whose nearest point of the sheet is on an opening's edge is
    beside the opening, not through the sheet, and the wing's structure is outside by design."""
    import bmesh
    from mathutils.geometry import intersect_point_line
    from flight_deck.layout import BULKHEAD_Y
    s = scene()
    inv = s.att.matrix_world.inverted()
    t = tree(me)
    bm = bmesh.new()
    bm.from_mesh(me)
    edges = BVHTree.FromPolygons([v.co for v in bm.verts],
                                 [(e.verts[0].index, e.verts[1].index, e.verts[0].index)
                                  for e in bm.edges if e.is_boundary])
    bm.free()
    fasteners = set(bpy.data.collections['fasteners'].all_objects)
    out = {}
    for o in bpy.data.collections['structure'].all_objects:
        if (o.type != 'MESH' or o in fasteners or check._is_fastener(o) or o.name.startswith('wing_')
                or o.name in check.KNOWN):
            continue
        for p in check._evaluated(o)[0]:
            p = inv @ p
            if p.y < BULKHEAD_Y + 0.005:
                continue
            loc, n, _, _ = t.find_nearest(p, check.REACH)
            if loc is None:
                continue
            past = (p - loc).dot(n) + aircraft.SKIN_THICK
            if past > 1e-4:
                e, _, _, d = edges.find_nearest(loc, 1e-4)
                if e is None and past > out.get(o.name, 0.0):
                    out[o.name] = past
    return out


def test_flight_deck_structure_is_inside_its_corrugated_sheet():
    import bmesh
    corrugated = deck_pierces(fuselage.forward_mesh())
    # #30's smooth sheet, a millimetre inside the drawn skin, as it was before #31.
    me = aircraft.fuselage_mesh('forward')
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    for v in bm.verts:
        v.co -= v.normal * aircraft.INSIDE_DRAWN
    bm.to_mesh(me)
    bm.free()
    smooth = deck_pierces(me)
    print('flight deck pierces, corrugated:', {k: round(1000 * v, 1) for k, v in corrugated.items()},
          'smooth (#30):', {k: round(1000 * v, 1) for k, v in smooth.items()})
    # The corrugation only grows outwards: nothing pierces it that did not pierce #30's sheet.
    for name, depth in corrugated.items():
        assert depth <= smooth.get(name, 0.0) + 1e-4, (name, depth, smooth.get(name))
    o = deck_sheet()
    try:
        s_ = scene()
        bad = uncovered(o, bpy.data.objects["fuselage forward"])
        assert not bad, [tuple(round(c, 3) for c in s_.att.matrix_world.inverted() @ p) for p in bad]
    finally:
        bpy.data.objects.remove(o)


def uncovered(o, standin):
    """The points of o outside the stand-in: check.covered()'s test, point by point, with one more
    way in. At the corner posts, where the wall's head meets the nose deck's strip, the stand-in's
    points are pushed out along normals averaged over faces facing several ways, and the sheet's
    points there have normals tilted up the strip, so neither of covered()'s rays finds the
    stand-in; a ray straight out of the side wall (along the airframe's x) does, about 15 mm out."""
    pts, faces = check._evaluated(standin)
    st = BVHTree.FromPolygons(pts, faces)
    m = o.matrix_world
    inv = m.inverted()

    def behind(p, d):
        hit, n, _, _ = st.ray_cast(p, d, check.REACH)
        return hit is not None and n.dot(d) > 0
    out = []
    for p, d in zip(*check._evaluated(o, normals=True)):
        loc, n, _, _ = st.find_nearest(p, check.REACH)
        if loc is not None and ((p - loc).dot(n) <= 0 or behind(p, d)):
            continue
        side = (m.to_3x3() @ Vector((1 if (inv @ p).x > 0 else -1, 0, 0))).normalized()
        if not behind(p, side):
            out.append(p)
    return out


def test_no_cracks():
    """The sheets meet: the skin's only open edges are its openings, the cut at the bulkhead and
    the open end at the nose, on the firewall (#32)."""
    import bmesh
    from flight_deck.layout import BULKHEAD_Y
    windows = common.cabin_windows()
    yc, r, z0, z1, _ = aircraft.door_shape(0.0)
    ro = aircraft.ROOF_OPEN
    for me, part in ((bpy.data.objects['skin fuselage'].data, 'aft'), (fuselage.forward_mesh(), 'forward')):
        bm = bmesh.new()
        bm.from_mesh(me)
        odd = []
        for e in bm.edges:
            if not e.is_boundary:
                continue
            c = (e.verts[0].co + e.verts[1].co) / 2
            if abs(c.y - BULKHEAD_Y) < 0.002 or (c.z > 3.0 and ro[0] - 0.13 < c.y < ro[1] + 0.1):
                continue
            if part == 'forward' and abs(c.y - aircraft.FIRST_FRAME) < 0.002:
                continue  # the open end at the nose
            if part == 'aft':
                if any(w.y0 - 0.002 < c.y < w.y1 + 0.002 and w.z0 - 0.002 < c.z < w.z1 + 0.002
                       and c.x * w.side > 0 for w in windows):
                    continue
                if c.x > 0 and abs(c.y - yc) < r + 0.002 and z0 - r - 0.002 < c.z < z1 + r + 0.002:
                    continue
            elif c.z > aircraft.SIDE_WINDOW[1] - 0.03 and c.y > aircraft.SIDE_WINDOW[0] - 0.01:
                continue  # the flight deck's glazing
            odd.append(c)
        bm.free()
        assert not odd, (part, len(odd), odd[:5])


def test_flight_deck_sheet_is_corrugated_only_under_the_side_windows():
    from flight_deck.layout import BULKHEAD_Y
    o = deck_sheet()
    try:
        t = tree(o.data)
        drawn = tree(aircraft.fuselage_mesh('forward'))

        def out(origin, d):
            """How far the sheet is out of the drawn skin along the ray."""
            a, _, _, _ = t.ray_cast(origin, d, 2.0)
            b, _, _, _ = drawn.ray_cast(origin, d, 2.0)
            assert a is not None and b is not None, origin
            return (a - b).dot(d)

        # Under the side windows: ridges.
        outs = [out(Vector((0.0, 2.2, 1.6 + k * 0.002)), Vector((-1, 0, 0))) for k in range(40)]
        assert max(outs) - min(outs) > 0.8 * common.DEPTH, outs
        # The nose deck ahead of the windscreen, back from the firewall (#32), and the flight deck's
        # roof: smooth, a millimetre in.
        for p in (Vector((0.0, 3.6, 1.9)), Vector((0.1, 3.66, 1.9)), Vector((0.0, 2.3, 2.5))):
            assert abs(out(p, Vector((0, 0, 1))) + aircraft.INSIDE_DRAWN) < 3e-4, p
        # Round the windscreen: smooth within 6 cm of its foot.
        # Measured at one of the skin's rings, a station (#76): between rings the nose's sides
        # narrow and lean, the drawn skin's faces there are twisted quads, and the finely cut
        # sheet lies up to a millimetre off their two triangles. Below the top of the side, where
        # the nose deck meets it under the pane's foot.
        y = 3.30
        assert y in [s[0] for s in aircraft.FUSELAGE]
        p = Vector((0.0, y, aircraft.cockpit_section(y)[0][2] - 0.02))
        assert abs(out(p, Vector((-1, 0, 0))) + aircraft.INSIDE_DRAWN) < 3e-4
        assert BULKHEAD_Y < 2.2
    finally:
        bpy.data.objects.remove(o)


def test_flight_deck_sheet_rivets_fade_in_with_it():
    """The flight deck's sheet's rivets are the flight deck's fasteners, not the skin's: built over
    the push in on its schedule, as the sheet is (#30), and left out of the composite lines layer
    as the flight deck's own fasteners are."""
    from flight_deck.layout import BULKHEAD_Y
    s = scene()
    inv = s.att.matrix_world.inverted()
    want = [p for p, _, _ in fuselage.deck_rivets().kinds['rivets']]
    assert len(want) > 100, len(want)
    assert all(p.y > BULKHEAD_Y for p in want)

    def places(o):
        return [inv @ (o.matrix_world @ v.co) for v in o.data.vertices]
    from mathutils.kdtree import KDTree
    skin_pts = places(bpy.data.objects['skin_rivets']) + places(bpy.data.objects['skin_body_rivets'])
    skin_kd = KDTree(len(skin_pts))
    for k, p in enumerate(skin_pts):
        skin_kd.insert(p, k)
    skin_kd.balance()
    # None of them is among the skin's fasteners (the wing's rivets are forward of the bulkhead
    # too, over the flight deck, but none is on its sheet).
    assert not [p for p in want if skin_kd.find(p)[2] < 1e-4], 'none of the skin fasteners is on the sheet'
    deck = [o for o in bpy.data.collections['flight deck fasteners'].all_objects if o.name.endswith('_rivets')]
    pts = [(o, p) for o in deck for p in places(o)]
    kd = KDTree(len(pts))
    for k, (_, p) in enumerate(pts):
        kd.insert(p, k)
    kd.balance()
    holders = set()
    for p in want:
        _, k, d = kd.find(p)
        assert d < 1e-4, (p, d)
        holders.add(pts[k][0])
    sheet = bpy.data.objects['flight deck skin']
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    sheet_built = sheet.material_slots[0].material.node_tree.nodes['built'].outputs[0]
    for f in (bc['last'] - 2, (bc['first'] + 3 * bc['last']) // 4):
        s.sc.frame_set(f)
        assert 0 < sheet_built.default_value and not sheet.hide_render, f
        for o in holders:
            assert not o.hide_render, (o.name, f)
            for slot in o.material_slots:
                built = slot.material.node_tree.nodes['built'].outputs[0].default_value
                assert abs(built - sheet_built.default_value) < 1e-6, (o.name, f, built, sheet_built.default_value)
    layer = s.sc.view_layers['lines']

    def find(lc, name):
        if lc.name == name:
            return lc
        return next((hit for c in lc.children if (hit := find(c, name))), None)
    assert find(layer.layer_collection, 'flight deck fasteners').exclude


def test_sharp_bends_shade_as_bends():
    """The skin is smooth-shaded but for its sharp bends (fuselage.CREASE), such as the nose deck's
    fold into the windscreen's surround, which shade as bends; the corrugation stays smooth."""
    import bmesh
    me = fuselage.forward_mesh()
    assert all(p.use_smooth for p in me.polygons)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    sharp = [e for e in bm.edges if not e.smooth]
    assert sharp, 'the nose deck has bends'
    for e in bm.edges:
        if len(e.link_faces) == 2:
            bend = e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0)
            assert e.smooth == (bend <= fuselage.CREASE), (tuple(e.verts[0].co), bend)
    bm.free()
    bpy.data.meshes.remove(me)
    scene()
    skin = bpy.data.objects['flight deck skin'].data
    assert all(p.use_smooth for p in skin.polygons)
    assert any(e.use_edge_sharp for e in skin.edges), 'the flight deck sheet keeps its bends'


run([test_skin_is_corrugated_and_not_too_heavy, test_cabin_windows_are_cut, test_aft_skin_is_there,
     test_cabin_door, test_materials, test_structure_is_inside_the_skin_and_the_skin_inside_its_stand_ins,
     test_seams_are_riveted, test_flight_deck_structure_is_inside_its_corrugated_sheet, test_no_cracks, test_flight_deck_sheet_rivets_fade_in_with_it,
     test_flight_deck_sheet_is_corrugated_only_under_the_side_windows, test_sharp_bends_shade_as_bends])
