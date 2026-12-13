"""Tests of the wing's and the tail's corrugated skin (#31, blender/skin/wing.py): their size, the
drawing's stand-ins round them, the structure inside them, and the corrugation's depth; and of the
ailerons (#106): surfaces of their own in the wing's trailing edge, the gap round them, the cove
the fixed wing ends in, and the structure cut back to it.

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_wing.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from skin import check, wing  # noqa: E402
from skin.testing import run  # noqa: E402

NAMES = ('skin wing', 'skin aileron_left', 'skin aileron_right',
         'skin tailplane', 'skin elevator_left', 'skin elevator_right', 'skin fin', 'skin rudder')
AILERONS = (('aileron_left', -1), ('aileron_right', 1))
OWN = ('wing_aileron_frames', 'wing_aileron_hinges')  # the structure that is the ailerons' own
SCENE = []


def scene():
    """The scene with the wing's and the tail's skin, and the fuselage's round the tail's and the
    wing's fittings inside it, built once."""
    if not SCENE:
        SCENE.append(aircraft.build_scene(320, 1, 'composite', need_faces=False, skin_parts=['fuselage', 'wing']))
    return SCENE[0]


def skins():
    scene()
    return [bpy.data.objects[n] for n in NAMES]


def test_built_with_the_skin_metal():
    for o in skins():
        assert o.name in bpy.data.collections['corrugated skin'].objects, o.name
        assert [m.name for m in o.data.materials] == ['skin metal'], o.name
        assert any(m.type == 'SOLIDIFY' for m in o.modifiers), o.name


def test_size():
    total = sum(len(o.data.vertices) for o in skins())
    assert total < 500_000, total


def test_inside_the_standins():
    scene()
    rivets = [o for o in bpy.data.collections['skin fasteners'].all_objects if o.type == 'MESH']
    assert rivets, 'the spars have their rows of rivets'
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    bad = check.covered(skins() + rivets, standins)
    assert bad == [], bad


def test_structure_inside():
    scene()
    structure = [o for o in bpy.data.collections['structure'].all_objects
                 if o.type == 'MESH' and o.name.startswith(('wing_', 'tail_'))]
    assert len(structure) > 10
    skins_now = list(bpy.data.collections['corrugated skin'].all_objects)
    bad = check.clearance(skins_now, structure)
    assert bad == [], bad


def test_corrugation_depth():
    """Crest to trough across the wing's upper surface at half chord, at x 7.0: DEPTH, give or
    take a millimetre. Measured by rays down onto the skin (in the level airframe's frame, the
    mesh's own), less the smooth surface's own slope."""
    scene()
    me = bpy.data.objects['skin wing'].data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    heights = []
    for k in range(-40, 41):  # 80 mm: two ridges
        x = 7.0 + k * 0.001
        p = aircraft.wing_point(x, 0.5, 'upper')
        hit, _, _, _ = tree.ray_cast(Vector((x, p.y, p.z + 0.5)), Vector((0, 0, -1)))
        assert hit is not None, x
        heights.append(hit.z - p.z)
    depth = max(heights) - min(heights)
    assert 0.009 <= depth <= 0.011, depth
    assert min(heights) > -0.0005, 'the troughs lie on the smooth surface, the crests outside it'


def loft_point(x, share, surface):
    """A point on today's smooth wing, as its loft has it: straight between its sections."""
    xs = aircraft.wing_stations()
    i = max(j for j in range(len(xs) - 1) if xs[j] <= x) if x < xs[-1] else len(xs) - 2
    t = (x - xs[i]) / (xs[i + 1] - xs[i])
    return aircraft.wing_point(xs[i], share, surface).lerp(aircraft.wing_point(xs[i + 1], share, surface), t)


def test_leading_edge_and_tips_smooth():
    """The wing's sheet ahead of 10% of the chord, and within 0.05 m of its tips, is smooth: on
    today's surface, which the corrugation elsewhere stands out from. Tested at the loft's chord
    shares, where both surfaces have their lines."""
    scene()
    me = bpy.data.objects['skin wing'].data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    half = aircraft.SPAN / 2

    def off(x, share, surface):
        return tree.find_nearest(loft_point(x, share, surface))[3]
    for surface in ('upper', 'lower'):
        for x in [7.0 + k * 0.005 for k in range(16)]:
            for share in aircraft.CHORD_SAMPLES[1:4]:  # up to 8.4% of the chord
                assert off(x, share, surface) < 0.0005, (surface, x, share)
        for sign in (-1, 1):
            for share in aircraft.CHORD_SAMPLES[6:11:2]:  # 31%, 50% and 69%
                for dx in (0.0, 0.02, 0.04):
                    assert off(sign * (half - dx), share, surface) < 0.0005, (surface, sign, share, dx)
    # and away from them it is corrugated: a crest within every ridge's width
    assert max(off(7.0 + k * 0.005, 0.5, 'upper') for k in range(8)) > 0.008


def tree_of(*names):
    """The skins of these names as one tree, in the level airframe's frame (their meshes' own),
    without their sheet's thickness."""
    scene()
    pts, faces = [], []
    for name in names:
        me = bpy.data.objects[name].data
        faces += [tuple(i + len(pts) for i in p.vertices) for p in me.polygons]
        pts += [v.co.copy() for v in me.vertices]
    return BVHTree.FromPolygons(pts, faces)


DOWN = Vector((0, 0, -1))


def test_the_ailerons_are_surfaces_of_their_own():
    """Each aileron (#106) is a skin of its own with a stand-in in the skin's lines, so A, B and
    the moves draw it: in the outer panel's trailing edge, inboard of the tip's rounding, hinged
    behind the rear spar, with the wing's trailing edge for its own."""
    scene()
    lo, hi = aircraft.aileron_span()
    assert aircraft.CENTRE < lo < hi < aircraft.SPAN / 2 - aircraft.TIP_ROUND, (lo, hi)
    assert 4.5 < hi - lo < 6.0, hi - lo
    assert aircraft.SPARS[-1] < aircraft.AILERON_CUT < 0.87, aircraft.AILERON_CUT
    for end in aircraft.AILERON:  # the notch's end walls stand in troughs, so their edges are flat
        assert abs(end / wing.PITCH - round(end / wing.PITCH)) < 1e-6, end
    standins = bpy.data.collections['skin stand-ins']
    for name, sign in AILERONS:
        o = bpy.data.objects[f'skin {name}']
        assert len(o.data.vertices) < 50_000, (name, len(o.data.vertices))
        xs = [v.co.x * sign for v in o.data.vertices]
        assert abs(min(xs) - lo) < 0.002 and abs(max(xs) - hi) < 0.002, (name, min(xs), max(xs))
        s = bpy.data.objects[name]
        assert s.name in standins.objects, name
        assert 'skin lines' in {c.name for c in s.users_collection}, name
        assert [m.name for m in s.data.materials] == ['drawn'], name
        tree = tree_of(o.name)
        for x in (lo + 0.5, (lo + hi) / 2, hi - 0.5):
            edge = aircraft.wing_point(sign * x, 1.0, 'upper')
            assert tree.find_nearest(edge)[3] < 0.001, (name, x)
            # about 15% of the chord, less the gap
            chord = aircraft.wing_at(x)[1]
            nose = max(v.co.y for v in o.data.vertices if abs(v.co.x - sign * x) < 0.006)
            assert 0.12 * chord < nose - edge.y < 0.16 * chord, (name, x, nose - edge.y, chord)


def test_a_ray_down_through_the_gap_meets_no_skin():
    """Between each aileron and the wing there is a real gap, AILERON_GAP wide: along the cove,
    ahead of the aileron's nose, and at each of its ends. A ray down through it meets no skin; a
    ray down either side of it meets the wing, or the aileron."""
    tree = tree_of('skin wing', 'skin aileron_left', 'skin aileron_right')
    one = {name: tree_of(f'skin {name}') for name, _ in AILERONS}
    wing = tree_of('skin wing')
    gap = aircraft.AILERON_GAP
    lo, hi = aircraft.aileron_span()

    def down(t, x, y, z):
        return t.ray_cast(Vector((x, y, z + 0.5)), DOWN)[0]
    for name, sign in AILERONS:
        for k in range(21):
            x = sign * (lo + 0.05 + (hi - lo - 0.1) * k / 20)
            cut = aircraft.wing_point(x, aircraft.AILERON_CUT, 'upper')
            assert down(tree, x, cut.y - gap / 2, cut.z) is None, (name, x)
            assert down(wing, x, cut.y + 0.01, cut.z) is not None, (name, x)
            assert down(one[name], x, cut.y - gap - 0.02, cut.z) is not None, (name, x)
            assert down(wing, x, cut.y - gap - 0.02, cut.z) is None, (name, x)
        for end, inward in ((lo, 1), (hi, -1)):  # its ends, inside the notch's end walls
            for share in (0.90, 0.95):
                p = aircraft.wing_point(sign * end, share, 'upper')
                assert down(tree, sign * (end - inward * gap / 2), p.y, p.z) is None, (name, end, share)
                assert down(one[name], sign * (end + inward * 0.01), p.y, p.z) is not None, (name, end, share)
                assert down(wing, sign * (end - inward * (gap + 0.02)), p.y, p.z) is not None, (name, end, share)


def test_the_wing_ends_at_the_cove():
    """Ahead of each aileron the fixed wing ends in a wall, at AILERON_CUT of the chord, with
    smooth sheet along its edge; the corrugation runs on over the rear spar ahead of it."""
    wing = tree_of('skin wing')
    cut = aircraft.AILERON_CUT

    def off(x, share):
        return wing.find_nearest(aircraft.wing_point(x, share, 'upper'))[3]
    for _, sign in AILERONS:
        xs = [sign * (7.0 + k * 0.005) for k in range(16)]
        for x in xs:
            assert off(x, cut - 0.002) < 0.0005, x  # smooth at the cove's edge
            # the wall: from the gap, looking forward at its middle
            mid = aircraft.wing_point(x, cut, 0.5)
            hit = wing.ray_cast(mid - Vector((0, 0.015, 0)), Vector((0, 1, 0)))[0]
            assert hit is not None and abs(hit.y - mid.y) < 0.001, (x, hit)
            # nothing of the fixed wing behind it
            for share in (0.90, 0.97):
                p = aircraft.wing_point(x, share, 'upper')
                assert wing.ray_cast(p + Vector((0, 0, 0.5)), DOWN)[0] is None, (x, share)
        assert max(off(x, aircraft.SPARS[-1]) for x in xs[:8]) > 0.008, 'corrugated over the rear spar'
        # and away from the ailerons the wing runs to its trailing edge, as before
        for x in (sign * 3.0, sign * (aircraft.SPAN / 2 - aircraft.TIP_ROUND - 0.01)):
            p = aircraft.wing_point(x, 0.95, 'upper')
            assert wing.ray_cast(p + Vector((0, 0, 0.5)), DOWN)[0] is not None, x


def test_the_coves_hidden_edges_are_not_drawn():
    """The cove's lower edges, along its wall and across the notch's ends, lie under its upper
    edges: at A, a plan, they drew a dashed line a fraction of a pixel off the solid hinge line,
    which read as a doubled, ragged line (#106's review). They are marked for Freestyle, so no line
    set draws them, as the tailplane's sharp trailing edge has no lower edge to draw; and nothing
    else of the wing is marked. The stand-in, a copy of the wing's mesh, has the same marks."""
    scene()
    coll = bpy.data.collections.new('test wing marks')
    me = aircraft.wing_mesh(coll, None, None).data
    cut, samples = aircraft.AILERON_CUT, aircraft.CHORD_SAMPLES
    stations = aircraft.wing_stations()
    want = set()  # pairs of points, each a rounded tuple
    for a, b in zip(stations, stations[1:]):  # along the wall, between notched stations
        if aircraft.aileron_notch(a) == 1.0 and aircraft.aileron_notch(b) == 1.0:
            want.add(frozenset(key(aircraft.wing_point(x, cut, 'lower')) for x in (a, b)))
    for x in stations:  # across each end, at the notch's last whole section
        if abs(x) in aircraft.AILERON:
            line = [aircraft.wing_point(x, s, 'lower') for s in samples if cut <= s < 1]
            line.append(aircraft.wing_point(x, 1.0, 'upper'))  # the trailing edge's point
            want |= {frozenset((key(p), key(q))) for p, q in zip(line, line[1:])}
    assert len(want) > 20, len(want)
    marks = me.attributes.get('freestyle_edge')
    assert marks is not None, 'the wing has no Freestyle marks'
    got = {frozenset(key(me.vertices[i].co) for i in e.vertices)
           for e, m in zip(me.edges, marks.data) if m.value}
    assert got == want, (len(got - want), len(want - got))
    standin = bpy.data.objects['wing'].data.attributes.get('freestyle_edge')
    assert standin is not None and sum(m.value for m in standin.data) == len(want)


def key(p):
    """A point, rounded to a hundredth of a millimetre, to compare as a key."""
    return tuple(round(c, 5) for c in p)


def test_the_structure_stops_at_the_cove():
    """Nothing of the wing's structure crosses the cove: where the wing is cut back for an
    aileron its ribs end at the rear spar and it has no trailing-edge member. (clearance() would
    not see a rib's tail there: its end would be inside the aileron.)"""
    scene()
    a, b = aircraft.AILERON
    structure = [o for o in bpy.data.collections['structure'].all_objects
                 if o.type == 'MESH' and o.name.startswith('wing_') and o.name not in OWN]
    assert len(structure) > 10
    for o in structure:
        for v in o.data.vertices:
            if a < abs(v.co.x) < b:
                cove = aircraft.wing_point(v.co.x, aircraft.AILERON_CUT, 'upper').y
                assert v.co.y > cove + 0.01, (o.name, tuple(v.co))
    # Outside the ailerons' span the trailing-edge member and the ribs' tails are still there.
    edges = bpy.data.objects['wing_edges'].data.vertices
    for x in (3.0, -3.0):
        y = aircraft.wing_point(x, 0.90, 0.5).y
        assert any(abs(v.co.x - x) < 0.5 and abs(v.co.y - y) < 0.05 for v in edges), x


def test_the_ailerons_frames_are_inside_them():
    """Each aileron has a frame of flat strips inside its skin, with a rib at each of the wing's
    rib stations: every vertex between its skin's faces, clear of the sheet."""
    scene()
    lo, hi = aircraft.aileron_span()
    frames = bpy.data.objects['wing_aileron_frames']
    deps = bpy.context.evaluated_depsgraph_get()
    me = frames.evaluated_get(deps).to_mesh()  # with its rounded edges
    pts = [v.co.copy() for v in me.vertices]
    frames.evaluated_get(deps).to_mesh_clear()
    assert len(pts) > 100
    for name, sign in AILERONS:
        tree = tree_of(f'skin {name}')
        mine = [p for p in pts if p.x * sign > 0]
        assert mine, name
        assert min(p.x * sign for p in mine) > lo and max(p.x * sign for p in mine) < hi, name
        assert max(p.x * sign for p in mine) - min(p.x * sign for p in mine) > hi - lo - 0.2, 'a frame all along it'
        for p in mine:
            loc, normal, _, dist = tree.find_nearest(p)
            assert (p - loc).dot(normal) < -0.002, (name, tuple(p), dist)  # inside, clear of the sheet
            for d in (DOWN, -DOWN):
                assert tree.ray_cast(p, d)[0] is not None, (name, tuple(p))


def test_the_ailerons_hang_on_hinges():
    """Three hinge lugs to each aileron, each across the gap from the wing into the aileron's
    nose, so nothing floats: structure built to be outside the skin (check.EXEMPT)."""
    scene()
    assert 'wing_aileron_hinges' in check.EXEMPT
    lo, hi = aircraft.aileron_span()
    gap = aircraft.AILERON_GAP
    pts = [v.co for v in bpy.data.objects['wing_aileron_hinges'].data.vertices]
    for _, sign in AILERONS:
        mine = [p for p in pts if p.x * sign > 0]
        stations = sorted({round(p.x * sign, 1) for p in mine})
        assert len(stations) == 3 and lo < stations[0] and stations[-1] < hi, stations
        assert stations[-1] - stations[0] > 0.5 * (hi - lo), stations
        for s in stations:
            lug = [p for p in mine if abs(p.x * sign - s) < 0.06]
            cove = aircraft.wing_point(sign * s, aircraft.AILERON_CUT, 0.5).y
            assert max(p.y for p in lug) > cove + 0.02, (s, 'reaches into the wing')
            assert min(p.y for p in lug) < cove - gap - 0.02, (s, 'reaches into the aileron')


def test_the_fairing_closes_the_wing_root():
    """The wing-root fairing is smooth sheet in the skin metal, with its rivets and its stand-in
    in the drawing. Since #76 the flight deck's roof climbs to the wing's leading edge and runs
    just inside its underside aft of it, so there is no wedge between them for the fairing to
    close, as there was: the wing's fittings on the fuselage are under the roof, and from each a
    ray out to either side or up meets the skin."""
    s = scene()
    f = bpy.data.objects['skin wing fairing']
    assert f.name in bpy.data.collections['corrugated skin'].objects
    assert [m.name for m in f.data.materials] == ['skin metal']
    assert any(m.type == 'SOLIDIFY' for m in f.modifiers)
    standin = bpy.data.objects['wing fairing']
    assert standin.name in bpy.data.collections['skin stand-ins'].objects
    assert check.covered([f], [standin]) == []
    deps = bpy.context.evaluated_depsgraph_get()
    m = s.att.matrix_world
    inv = m.inverted()

    def tree(objs):
        pts, faces = [], []
        for o in objs:
            me = o.evaluated_get(deps).to_mesh()
            faces += [tuple(i + len(pts) for i in p.vertices) for p in me.polygons]
            pts += [inv @ (o.matrix_world @ v.co) for v in me.vertices]
            o.evaluated_get(deps).to_mesh_clear()
        return BVHTree.FromPolygons(pts, faces)
    skins_now = [o for o in bpy.data.collections['corrugated skin'].all_objects if o.type == 'MESH']
    deck = [o for o in bpy.data.collections['flight deck corrugated'].objects if o.type == 'MESH']
    closed = tree(skins_now + deck)
    fittings = bpy.data.objects['wing_fuselage_fittings'].data.vertices
    ahead = [v.co for v in fittings if v.co.y > 1.62]  # the fittings ahead of the cabin roof, under the flight deck's
    assert ahead
    for p in ahead:
        for d in (Vector((-1, 0, 0)), Vector((1, 0, 0)), Vector((0, 0, 1))):
            assert closed.ray_cast(p, d)[0] is not None, (tuple(p), tuple(d))
    # No wedge: under the wing the roof's middle is within 2 cm of the wing's underside.
    for y in (aircraft.WING_LE - 0.02, 2.0, 1.92):
        under = wing._wing_under(0.0, y)
        assert 0 < under - aircraft.roof_z(0.0, y) < 0.02, (y, under, aircraft.roof_z(0.0, y))


def test_one_source_of_rib_stations():
    """The wing's rib stations come from one place, aircraft.wing_rib_xs() (#113), and are where
    the ribs were: one at each end of the panels' straight part, where the tips start to round off,
    and every SPAR_BAY or so between, one on the centreline. The structure's ribs, the cables'
    fairleads in them and the nacelles' frames take them from it, as the skin's rows do."""
    xs = aircraft.wing_rib_xs()
    end = aircraft.SPAN / 2 - aircraft.TIP_ROUND
    n = max(2, round(2 * end / aircraft.SPAR_BAY))
    assert xs == [-end + 2 * end * i / n for i in range(n + 1)], xs  # as wing_structure() spaced them
    assert len(xs) == 25 and abs(xs[12]) < 1e-9, xs
    from engines import nacelle
    assert nacelle.wing_xs() == xs
    for f in aircraft.cable_route_points()['rib_fairleads']:
        assert min(abs(f.x - x) for x in xs) < 1e-5, tuple(f)
    scene()
    caps = [v.co.x for v in bpy.data.objects['wing_rib_caps'].data.vertices]
    for x in xs:
        assert any(abs(c - x) < 0.03 for c in caps), x
    assert all(min(abs(c - x) for x in xs) < 0.05 for c in caps)


def wing_rivets():
    """The skin's rivets, in the level airframe's frame."""
    s = scene()
    r = bpy.data.objects['skin_rivets']
    inv = s.att.matrix_world.inverted()
    return [inv @ (r.matrix_world @ v.co) for v in r.data.vertices]


def off_line(p, line):
    """How far p is from a polyline."""
    best = float('inf')
    for a, b in zip(line, line[1:]):
        d = b - a
        t = min(max((p - a).dot(d) / d.length_squared, 0.0), 1.0)
        best = min(best, (a + d * t - p).length)
    return best


def faces_of(pts, x):
    """The wing's and the ailerons' rivets at span x, by face, as (chord share, point), in order
    of share; those on the leading edge's line in both."""
    y_le, chord, _, _ = aircraft.wing_at(x)
    out = {'upper': [], 'lower': []}
    sections = {f: [loft_point(x, s, f) for s in aircraft.CHORD_SAMPLES] for f in out}
    for p in pts:
        if abs(p.x - x) < 0.001:
            share = (y_le - p.y) / chord
            if not -0.01 < share < 1.01:  # not the wing's: the tail's, or the fuselage's
                continue
            if share < 1e-4:  # on the leading edge's line, which is both faces'
                out['upper'].append((share, p))
                out['lower'].append((share, p))
                continue
            # On the loft's facets, which round the nose cut well inside the curve: the face
            # whose section, as the loft has it, the rivet is on.
            out[min(sections, key=lambda f: off_line(p, sections[f]))].append((share, p))
    return {k: sorted(v, key=lambda t: t[0]) for k, v in out.items()}


def test_rows_along_the_ribs():
    """A row of rivets along every rib (#113), as over every spar, in the trough nearest it, where
    the sheet lies on the rib's cap: on both faces, from the front spar back to where the rib ends,
    every RIVET_PITCH or so; and a closer row round the smooth leading edge, along the nose rib.
    Ahead of an aileron the rib ends at the rear spar, and so does its row: none crosses the cove.
    Between the ribs, the spars' rows alone."""
    pts = wing_rivets()
    spars, pitch = aircraft.SPARS, aircraft.RIVET_PITCH
    assert wing.NOSE_PITCH < pitch
    xs = aircraft.wing_rib_xs()
    for x in xs:
        u = round(x / wing.PITCH) * wing.PITCH
        assert abs(u - x) <= wing.PITCH / 2 + 1e-9, (x, u)
        notched = aircraft.aileron_notch(u) > 0
        back = spars[-1] if notched else wing.RIB_END
        chord = aircraft.wing_at(u)[1]
        for face, row in faces_of(pts, u).items():
            main = [p for s, p in row if spars[0] - 0.005 <= s <= back + 0.005]
            gaps = [(b - a).length for a, b in zip(main, main[1:])]
            assert len(main) >= 0.9 * (back - spars[0]) * chord / pitch, (x, face, len(main))
            assert max(gaps) < 1.5 * pitch, (x, face, max(gaps))
            nose = [p for s, p in row if s < spars[0] - 0.005]
            gaps = [(b - a).length for a, b in zip(nose, nose[1:])]
            assert len(nose) >= 4 and max(gaps) < 1.5 * wing.NOSE_PITCH, (x, face, len(nose), gaps)
            assert not [s for s, _ in row if back + 0.01 < s < aircraft.AILERON_CUT + 0.02], (x, face)
            if not notched:
                assert not [s for s, _ in row if s > back + 0.01], (x, face)
    # Between the ribs, the spars' rows alone.
    bay = xs[1] - xs[0]
    for x in (xs[13] + bay / 2, xs[19] + bay / 2, -xs[16] - bay / 2):
        u = round(x / wing.PITCH) * wing.PITCH
        for face, row in faces_of(pts, u).items():
            shares = [s for s, _ in row]
            assert shares and all(min(abs(s - t) for t in spars) < 0.005 for s in shares), (x, face, shares)


def test_rows_along_the_ailerons_ribs():
    """Each aileron's sheet is riveted along its own ribs, at the wing's rib stations (#113), on
    both faces, along its frame from its nose's to its trailing edge's strip."""
    pts = wing_rivets()
    lo, hi = aircraft.aileron_span()
    front, back = aircraft.AILERON_FRAME
    for _, sign in AILERONS:
        ribs = [x for x in aircraft.wing_rib_xs() if lo + front + 0.1 < x < hi - front - 0.1]
        assert len(ribs) >= 4, ribs
        for x in ribs:
            u = sign * round(x / wing.PITCH) * wing.PITCH
            c = aircraft.aileron_chord(x)
            for face, row in faces_of(pts, u).items():
                mine = [p for s, p in row if s > aircraft.AILERON_CUT]
                assert len(mine) >= 0.9 * (c - front - back) / aircraft.RIVET_PITCH, (u, face, len(mine))


run([test_built_with_the_skin_metal, test_size, test_inside_the_standins, test_structure_inside,
     test_corrugation_depth, test_leading_edge_and_tips_smooth,
     test_the_ailerons_are_surfaces_of_their_own, test_a_ray_down_through_the_gap_meets_no_skin,
     test_the_wing_ends_at_the_cove, test_the_coves_hidden_edges_are_not_drawn,
     test_the_structure_stops_at_the_cove,
     test_the_ailerons_frames_are_inside_them, test_the_ailerons_hang_on_hinges,
     test_the_fairing_closes_the_wing_root, test_one_source_of_rib_stations, test_rows_along_the_ribs,
     test_rows_along_the_ailerons_ribs])
