"""Tests of the surroundings (#33, #80), built on their own without the aircraft, and of their fades.

    blender -b --factory-startup --python-exit-code 1 --python blender/surroundings/test_surroundings.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()). The camera path is checked against the surroundings on every full build of
aircraft.py (check.camera_clear()), not here.
"""

import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
import surroundings  # noqa: E402
from surroundings import apron, check, common, hangar, runway, workshop  # noqa: E402
from skin.testing import run  # noqa: E402

PLACES = {}


def built():
    if not PLACES:
        aircraft.reset(320, 1)
        PLACES.update(surroundings.build())
        bpy.context.view_layer.update()  # the turned objects' matrices, which check.bounds() reads
    return PLACES


def test_every_place_builds():
    """The three places and the aircraft's stand (#117), which has no space the camera must be in."""
    places = built()
    assert set(places) == set(surroundings.PARTS) | {surroundings.STAND}
    for name, place in places.items():
        assert place.objects, name
        assert (place.inside is None) == (name == surroundings.STAND), name


def test_every_material_fades():
    """Every material of a place has its 'shown' node, so the whole place fades."""
    for name, place in built().items():
        for o in place.objects:
            if o.type != 'MESH':
                continue
            for slot in o.material_slots:
                assert 'shown' in slot.material.node_tree.nodes, f'{name}: {o.name} {slot.material.name}'


def test_no_material_shared_between_places():
    seen = {}
    for name, place in built().items():
        for o in place.objects:
            for slot in getattr(o, 'material_slots', []):
                assert seen.setdefault(slot.material.name, name) == name, slot.material.name


def test_the_address():
    """The painted message, GET IN TOUCH! above the address (Robert, 2026-12-11, #100), is 150 m
    down the runway, across it, its image loaded, stretched so it reads in its own proportions from
    the takeoff's resting camera, the words above the address further down the runway, and all of
    it inside the safe box from there."""
    built()
    msg = bpy.data.objects['message']
    lo, hi = check.bounds(msg)
    plate = runway.address_plate()
    assert plate['text'] == 'GET IN TOUCH!\nHELLO@TINGEESE.DEV'
    assert math.isclose(hi.x - lo.x, plate['w'], abs_tol=1e-4)
    assert math.isclose((hi.y - lo.y) * math.sin(runway.REST_ANGLE), plate['h'], abs_tol=1e-4)
    assert math.isclose((lo.y + hi.y) / 2, aircraft.MESSAGE_Y, abs_tol=1e-4)
    assert hi.x - lo.x < runway.WIDTH - 2.0, 'a margin of asphalt either side'
    assert 0 < lo.z < 0.01, 'just above the asphalt'
    images = [n.image for n in msg.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']
    assert images and images[0].size[0] == 4096
    assert math.isclose(images[0].size[0] / images[0].size[1], plate['w'] / plate['h'], rel_tol=2e-3)
    # The image's top line is the far one: from the camera, behind the aircraft, that is above.
    uv = msg.data.uv_layers[0].data
    for loop in msg.data.loops:
        far = msg.data.vertices[loop.vertex_index].co.y > aircraft.MESSAGE_Y
        assert uv[loop.index].uv.y == (1.0 if far else 0.0)
    # From the resting camera every corner is inside the safe box, as the build's report checks.
    shot = aircraft.stops_shots(aircraft.Matrix.Identity(4), [Vector((-12, -11, 0)), Vector((12, 5, 4.5))])[0]['contact']
    k = shot.lens / (aircraft.SENSOR / 2)
    for corner in msg.data.vertices:
        v = shot.rot.inverted() @ (msg.matrix_world @ corner.co - shot.pos)
        x, y = v.x / -v.z * k, v.y / -v.z * k * aircraft.ASPECT
        assert abs(x) < aircraft.SAFE[0] and abs(y) < aircraft.SAFE[1], (x, y)


def _points(name):
    """The points of a scattered object (scatter.instances()), (n, 3), and their sizes."""
    me = bpy.data.objects[name].data
    co, size = np.empty(len(me.vertices) * 3, dtype=np.float32), np.empty(len(me.vertices), dtype=np.float32)
    me.vertices.foreach_get('co', co)
    me.attributes['size'].data.foreach_get('value', size)
    return co.reshape(-1, 3), size


def test_the_growth_stands_where_it_should():
    """The runway's grass, weeds and rubble (#84) cover the ground in view at F and the address; the
    mown grass is off the asphalt, and nothing is on the paint, and no weed is where wheels run."""
    built()
    half = runway.WIDTH / 2
    for name in ('mown grass', 'long grass', 'crack weeds', 'edge rubble'):
        p, size = _points(name)
        assert len(p) > 1000, (name, len(p))
        assert size.min() > 0, name
        for y0, y1 in ((-15, 17), (137, 170)):  # the ground in view at F, and over the address
            assert ((p[:, 1] > y0) & (p[:, 1] < y1)).sum() > 50, (name, y0)
    assert np.abs(_points('mown grass')[0][:, 0]).min() > half - 0.1
    lo, hi = check.bounds(bpy.data.objects['message'])
    for name in ('crack weeds', 'edge rubble', 'long grass'):
        p = _points(name)[0]
        on = (p[:, 0] > lo.x) & (p[:, 0] < hi.x) & (p[:, 1] > lo.y) & (p[:, 1] < hi.y)
        assert not on.any(), f'{name}: {on.sum()} on the address'
    x = _points('crack weeds')[0][:, 0]
    for wheel, _ in common.contacts():  # all along the takeoff, not only at rest
        assert np.abs(x - wheel).min() > 0.35, wheel


def test_the_growth_is_instanced():
    """Every point of the growth and the tree line carries an instance, of its own size."""
    built()
    bpy.context.view_layer.update()
    count = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance:
            count[i.parent.original.name] = count.get(i.parent.original.name, 0) + 1
    for name in ('mown grass', 'long grass', 'crack weeds', 'edge rubble', 'tree line', 'apron tree line'):
        assert count.get(name) == len(bpy.data.objects[name].data.vertices), (name, count.get(name))


def test_the_tree_line():
    """The tree line is round the field, the same at the apron and the runway, where the camera sees
    it: beyond the hangar and the runway's ends, and nearer than the camera's far clip (1200 m) to the
    south, where the move from E to F looks."""
    built()
    a, b = _points('apron tree line')[0], _points('tree line')[0]
    assert a.shape == b.shape and np.allclose(a, b)
    nodes = bpy.data.materials['apron tree line'].node_tree.nodes  # it fades into the haze: no half-clear leaves
    assert 'shown' in nodes and not any(nd.type == 'BSDF_TRANSPARENT' for nd in nodes)
    assert b[:, 1].min() < runway.START - 50 and b[:, 1].max() > runway.END + 50
    far = np.hypot(b[:, 0], b[:, 1] - 18.0)
    assert far.min() > 250
    south = b[:, 1] < -100
    assert south.sum() > 300 and far[south].max() < 1150, far[south].max()


def test_the_markers():
    """The kerbs stand in the grass along both edges, clear of the wings, in view at F and by the
    address but not level with it."""
    built()
    at = [check.bounds(o) for o in bpy.data.objects if o.name.startswith('field marker')]
    assert len(at) >= 10
    plate = [check.bounds(bpy.data.objects['message'])]
    for lo, hi in at:
        assert min(abs(lo.x), abs(hi.x)) > runway.WIDTH / 2 + 0.5
        assert -0.1 < lo.z < 0 < hi.z < 0.5
        assert hi.y < plate[0][0].y - 1 or lo.y > plate[0][1].y + 1
    for y0, y1 in ((-15, 17), (137, 170)):
        assert {lo.x > 0 for lo, hi in at if y0 < lo.y and hi.y < y1} == {True, False}


def _along(o):
    """The points of a kerb in its own frame, (n, 3): along it from its middle, across it, and up."""
    pts = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    xy = pts[:, :2] - pts[:, :2].mean(axis=0)
    w, v = np.linalg.eigh(np.cov(xy.T))
    return np.column_stack([xy @ v[:, 1], xy @ v[:, 0], pts[:, 2]])


def test_the_markers_are_closed_and_round():
    """Each kerb (#100) is one solid: every edge of its mesh joins two faces and every face looks
    out from its middle, so it has no open end from any side. Its ends are rounded: seen from
    above, and from the side, it comes to nothing over its last half width."""
    built()
    kerbs = [o for o in bpy.data.objects if o.name.startswith('field marker')]
    assert len(kerbs) >= 10
    for o in kerbs:
        me = o.data
        count = {}
        for f in me.polygons:
            for key in f.edge_keys:
                count[key] = count.get(key, 0) + 1
        assert len(count) == len(me.edges) and set(count.values()) == {2}, (o.name, sorted(set(count.values())))
        centre = sum((o.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices)
        for f in me.polygons:
            assert (o.matrix_world @ f.center - centre).dot(f.normal) > -1e-6, (o.name, 'a face looks inwards')
        pts = _along(o)
        half, wide, high = np.abs(pts[:, 0]).max(), np.ptp(pts[:, 1]), pts[:, 2].max()
        assert half > 2 * wide and wide > high, (o.name, half, wide, high)
        middle = np.abs(pts[:, 0]) < half - wide / 2 + 1e-4  # between the rounded ends
        assert middle.any() and np.ptp(pts[middle, 1]) > 0.99 * wide
        for reach, share in ((0.05, 0.45), (0.25, 0.7)):  # of a half width from the tip: how wide and high it may be there
            tip = np.abs(pts[:, 0]) > half - reach * wide / 2
            for end in (pts[:, 0] < 0, pts[:, 0] > 0):
                assert (tip & end).any()
                assert np.ptp(pts[tip & end, 1]) < share * wide, (o.name, reach, np.ptp(pts[tip & end, 1]))
                assert pts[tip & end, 2].max() < share * high, (o.name, reach, pts[tip & end, 2].max())


def test_no_grass_stands_through_a_marker():
    """The long grass grows round the kerbs, not up through them (#100): no tussock is rooted under
    one. The kerbs lie where the leant boards did."""
    built()
    p = _points('long grass')[0]
    places = runway.marker_places()
    length, width, _ = runway.KERB
    kerbs = [o for o in bpy.data.objects if o.name.startswith('field marker')]
    assert len(places) == len(kerbs)
    for x, y, turn in places:
        assert any((sum(check.bounds(o), Vector()).xy / 2 - Vector((x, y))).length < 0.01 for o in kerbs), (x, y)
        dx, dy = p[:, 0] - x, p[:, 1] - y
        along, across = dy * math.cos(turn) - dx * math.sin(turn), dx * math.cos(turn) + dy * math.sin(turn)
        under = (np.abs(along) < length / 2 - 0.02) & (np.abs(across) < width / 2 - 0.02)
        assert not under.any(), f'the kerb at {x:.1f}, {y:.1f}: {under.sum()} tussocks under it'
    # As placed for the boards (Robert, 2026-12-10): the first of each side.
    assert [tuple(round(v, 2) for v in at[:2]) for at in (places[0], places[len(places) // 2])] == [(-16.97, -19.75), (16.99, -20.21)]


def test_columns_clear_of_the_wing():
    """The workshop's columns stand outside the wing's tips and inside the walls."""
    assert 11.9 + 2.0 < workshop.COLUMN_X < workshop.HALF_W - 2.0


def test_the_aircraft_fits():
    """The span (23.72 m) and the length (15.32 m) fit inside the workshop and the hangar, and the
    hangar's doorway, with room to walk round, though at E the aircraft stands outside it."""
    for mod in (workshop, hangar):
        assert 2 * mod.HALF_W > 23.72 + 10, mod.__name__
        assert mod.Y1 - mod.Y0 > 15.32 + 10, mod.__name__
    assert 2 * (hangar.HALF_W - hangar.DOOR_STACK) > 23.72 + 4


def test_inside():
    assert check.inside(workshop.INSIDE, Vector((-9.0, 3.4, 2.6)))  # camera D
    assert not check.inside(workshop.INSIDE, Vector((-9.0, 3.4, 8.0)))  # above the girders
    assert check.inside(apron.INSIDE, Vector((0.0, 18.9, 2.55)))  # camera E
    assert check.inside(apron.INSIDE, Vector((-20.0, -2.0, 18.0)))  # climbing from E to F, beside the aircraft
    assert not check.inside(apron.INSIDE, Vector((0.0, 18.9, 0.1)))  # in the apron
    y = (hangar.Y0 + hangar.Y1) / 2
    assert check.inside(apron.INSIDE, Vector((0.0, y, 5.0)))  # in the hangar
    assert not check.inside(apron.INSIDE, Vector((0.0, y, 17.5)))  # in its roof
    assert not check.inside(apron.INSIDE, Vector((33.9, y, 9.0)))  # by the springing
    assert not check.inside(apron.INSIDE, Vector((hangar.HALF_W, y, 4.0)))  # in a side wall
    assert check.inside(apron.INSIDE, Vector((0.0, y, hangar.CROWN + 2.0)))  # over the roof
    assert not check.inside(apron.INSIDE, Vector((0.0, hangar.Y1, hangar.DOOR_TOP + 1.0)))  # in the door girder
    assert check.inside(runway.INSIDE, Vector((0.0, -26.0, 36.0)))  # camera F


def test_the_hangar_is_behind_the_aircraft():
    """At E the aircraft stands on the apron, clear of the hangar (#80): the hangar's open north end
    faces the tail across the apron, which runs from the doors out past camera E, and the hangar's
    shadow ends short of the tail."""
    tail = -11.0  # the tail's aft end, measured from a full build of aircraft.py (-10.96)
    assert hangar.Y1 < tail - 15.0, 'room behind the tail'
    assert apron.Y_FAR > 18.9 + 20.0, 'apron under camera E and well beyond'
    assert apron.HALF_W > hangar.HALF_W
    # The shadow of the gable's crown, cast north by the sun.
    s = surroundings.TO_SUN
    reach = hangar.CROWN * -s.y / s.z
    assert hangar.Y1 + reach < tail, f"the hangar's shadow reaches {hangar.Y1 + reach:.1f}"


def test_clear_of_aircraft():
    """A thing may stand under the wing, inside the aircraft's overall box (#82), but not meet a part,
    stand wholly inside one, or be in a propeller's disc."""
    from types import SimpleNamespace
    coll = aircraft.collection('clearance test')
    made = []

    def box(name, size, at):
        made.append(aircraft.box(name, size, at, coll, None))
        return made[-1]

    parts = [check.solid(box('wing', (20, 3, 0.4), (0, 0, 3))), check.solid(box('fuselage', (2, 12, 2), (0, 0, 2))),
             check.disc('propeller', [Vector((5 + math.cos(a), 2, 1.5 + math.sin(a)))
                                      for a in (math.tau * i / 32 for i in range(32))])]

    coming = [check.solid(box('engine coming down', (1, 1, 6), (-7, 4, 4.5)))]

    def problems(size, at):
        o = box('trestle', size, at)
        bpy.context.view_layer.update()
        return check.clear_of_aircraft({'workshop': SimpleNamespace(objects=[o])}, parts, coming)

    try:
        assert problems((1, 1, 1), (7, 0, 0.5)) == []  # under the wing
        assert len(problems((1, 1, 3.5), (7, 0, 1.75))) == 1  # up into it
        assert len(problems((0.2, 0.2, 0.2), (0, 0, 2))) == 1  # wholly inside the fuselage
        assert len(problems((0.1, 0.5, 1.2), (5, 2, 0.6))) == 1  # in the propeller's disc
        assert len(problems((1, 1, 2), (-7, 4, 1))) == 1  # in an engine's way down
        assert problems((4, 0.1, 0.1), (-7, 4, 6)) == []  # the roof, which the engines come down through
        assert problems((3, 3, 0.005), (0, 0, 0.0025)) == []  # flat on the floor
    finally:
        for o in made:
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(coll)


EYE_E, LENS_E = Vector((0.0, 18.52, 2.89)), 43.4  # camera E, as swatches.EYES has it


def e_view(p):
    """Where camera E sees p, as a share of the frame's half width from its middle."""
    return (p.x - EYE_E.x) / (EYE_E.y - p.y) * LENS_E / (aircraft.SENSOR / 2)


def named(place, prefix):
    found = [o for o in built()[place].objects if o.type == 'MESH' and o.name.startswith(prefix)]
    assert found, prefix
    return found


EYE_D = Vector((-9.0, 2.96, 2.84))  # camera D, as aircraft.stops_shots() places it


def shop(prefix):
    return named('workshop', prefix)


def test_the_chocks_meet_the_tyres():
    """A chock ahead of and behind each main wheel (#83), close to its tyre and not in it, its feet
    sunk below the ground's top, each face carried on straight down (#117)."""
    from engines import layout
    from surroundings import stand
    x, y = layout.WHEELS
    chocks = named('stand', 'wheel chock')
    assert len(chocks) == 4, len(chocks)
    sides = set()
    for o in chocks:
        pts = [o.matrix_world @ v.co for v in o.data.vertices]
        side, end = math.copysign(1, pts[0].x), math.copysign(1, pts[0].y - y)
        sides.add((side, end))
        assert math.isclose(min(p.z for p in pts), -stand.SUNK, abs_tol=1e-6)
        assert min(p.x * side for p in pts) < x < max(p.x * side for p in pts)
        # The wedge's face is flat, so sample it between its corners, above the ground.
        gaps = []
        for e in o.data.edges:
            a, b = (pts[i] for i in e.vertices)
            for k in range(11):
                q = a.lerp(b, k / 10)
                if q.z >= 0:
                    gaps.append(math.hypot(q.y - y, q.z - aircraft.WHEEL_R) - aircraft.WHEEL_R)
                else:
                    assert math.hypot(q.y - y, q.z - aircraft.WHEEL_R) > aircraft.WHEEL_R
        assert 0 < min(gaps) < 0.03, min(gaps)
        # At the ground's top the chock is the wedge it was: its foot 0.215 m and 0.53 m from under the axle.
        crossing = [(pts[i], pts[j]) for i, j in (e.vertices for e in o.data.edges)]
        top = [abs(a.lerp(b, -a.z / (b.z - a.z)).y - y) for a, b in crossing if (a.z < 0) != (b.z < 0)]
        assert len(top) == 4 and all(min(abs(t - 0.215), abs(t - 0.53)) < 1e-5 for t in top), top
    assert len(sides) == 4, sides


def test_the_chocks_stand_in_either_floor():
    """The chocks stand at D on the workshop's floor and at E on the apron (#117): their feet are below
    the lowest either floor's relief reaches (the asphalt's top is 1 mm under 0 and its relief goes
    down from there), and nothing standing on either floor stands where they do."""
    lowest = -0.001 - common.ASPHALT_DEPTH
    for o in named('stand', 'wheel chock'):
        assert check.bounds(o)[0].z <= min(-common.DISPLACE / 2, lowest) + 1e-6, o.name
    for o in named('stand', 'chock rope'):
        assert check.bounds(o)[0].z < 0.01, o.name  # it lies on the ground
    ours = [check.bounds(o) for o in built()['stand'].objects if o.type == 'MESH']
    for name in ('workshop', 'apron'):
        for o in built()[name].objects:
            if o.type != 'MESH' or not o.data.polygons:
                continue
            lo, hi = check.bounds(o)
            if max(hi - lo) > check.LARGE or hi.z <= 0.01:
                continue  # the floor, a wall, or what lies flat on the floor
            for a, b in ours:
                if any(lo[i] > b[i] + 0.05 or hi[i] < a[i] - 0.05 for i in range(3)):
                    continue
                # Their boxes meet: a scattered thing's box covers the floor, so look at its points.
                pts = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
                o.data.vertices.foreach_get('co', pts)
                pts = pts.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
                near = np.all((pts > np.array(a) - 0.05) & (pts < np.array(b) + 0.05), axis=1)
                assert not near.any(), f'{o.name} ({name}) at the chocks: {pts[near][:3]}'


AT_THE_WHEELS = ('wheel chock', 'chock rope')  # the names, by their start, of what stands at the wheels


def test_only_chocks_at_the_aircraft():
    """Nothing of the places stands within the aircraft's overall box, and the stand is only the chocks
    and their ropes, clear of the tyres by the build's own check, which a thing standing in a tyre fails."""
    from engines import layout
    places = built()
    place = places['stand']
    assert all(o.name.startswith(AT_THE_WHEELS) for o in place.objects), [o.name for o in place.objects]
    box = aircraft.box('overall box', (23.8, 15.96, 4.5), (0, -2.98, 2.25), place.coll, None)
    wheels = []
    x, y = layout.WHEELS
    for side in (-1, 1):
        wheels.append(common.tube('tyre', (side * x - 0.1, y, aircraft.WHEEL_R), (side * x + 0.1, y, aircraft.WHEEL_R), aircraft.WHEEL_R,
                                  place.coll, None, segments=96))
    made = [box, *wheels]
    bpy.context.view_layer.update()
    whole, tyres = check.solid(box), [check.solid(o) for o in wheels]
    for o in made:
        bpy.data.objects.remove(o)
    assert check.clear_of_aircraft({'stand': place}, tyres) == []
    near = check.clear_of_aircraft({'apron': places['apron']}, [whole])
    assert near == [], near
    stray = aircraft.box('stray', (0.1, 0.1, 0.1), (x, y, aircraft.WHEEL_R), place.coll, None)
    try:
        bpy.context.view_layer.update()
        assert len(check.clear_of_aircraft({'stand': place}, tyres)) == 1
    finally:
        bpy.data.objects.remove(stray)


def test_the_equipment_stands_in_view():
    """The bowser and the drums to one side and the steps and carts to the other, behind the wing,
    in E's frame and outboard of the wing engines in it (their cowls reach 0.58 of the half width)."""
    for prefix, side in (('fuel bowser', -1), ('oil drum', -1), ('steps', 1), ('extinguisher cart', 1), ('oil cart', 1)):
        for o in named('apron', prefix):
            lo, hi = check.bounds(o)
            assert hi.y < -11.0, f'{o.name} under the wing'
            for x in (lo.x, hi.x):
                for y in (lo.y, hi.y):
                    assert 0.575 < side * e_view(Vector((x, y, 0))) < 1.0, (o.name, e_view(Vector((x, y, 0))))


# Camera E's turn, and the propellers' hubs at E, as a full build of aircraft.py has them (the
# airframe's attitude lifts them): the discs they sweep are PROP_R about them, across Y.
TURN_E = (1.5508, 0.0, math.pi)
HUBS_E = ((-3.1, 2.667, 2.27), (0.0, 4.561, 2.486), (3.1, 2.667, 2.27))


def e_frame(p):
    """Where camera E sees p, (across, up) as shares of the frame's half width from its middle, and
    how far ahead of the camera p is."""
    from mathutils import Euler
    q = Euler(TURN_E).to_matrix().transposed() @ (Vector(p) - EYE_E)
    k = LENS_E / (aircraft.SENSOR / 2)
    return Vector((q.x / -q.z * k, q.y / -q.z * k)), -q.z


def disc_gaps(o):
    """How far from each propeller's disc camera E sees o's nearest point, in the disc's radii from
    its middle: under 1, o is seen through the blades' blur."""
    from mathutils import Euler
    k = LENS_E / (aircraft.SENSOR / 2)
    turn = np.array(Euler(TURN_E).to_matrix())
    pts = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    q = (pts - np.array(EYE_E)) @ turn  # in the camera's frame, as e_frame() has it
    seen = q[:, :2] / -q[:, 2:] * k
    gaps = []
    for hub in HUBS_E:
        centre, depth = e_frame(hub)
        gaps.append((np.linalg.norm(seen - np.array(centre), axis=1) / (aircraft.PROP_R / depth * k)).min())
    return gaps, seen


def test_the_equipment_stands_clear_of_the_discs():
    """No piece of the apron's equipment is seen through a propeller's disc from E (#100): each
    stands in the frame's margin outboard of the discs, where the blades' blur does not make a ghost
    of it in the loop."""
    for prefix in ('fuel bowser', 'oil drum', 'steps', 'extinguisher cart', 'oil cart'):
        for o in named('apron', prefix):
            gaps, _ = disc_gaps(o)
            assert min(gaps) > 1.04, (o.name, gaps)


def test_the_hangar_work_rises_out_of_its_band():
    """From E the hangar's work does not read as one row under the wing (#100; Robert, 2026-12-11):
    its feet all fall on about one line at that distance, so the pieces differ in height instead.
    Each staging stands clear of the propellers' discs and inside the safe box's width in E's frame,
    its uprights seen from the floor to above the wing, one each side; and the stores stand stacked
    up to the wing's edge, above the benches and the trestles."""
    sides = []
    for o in named('apron', 'work staging'):
        if o.name.split('.')[0] != 'work staging':
            continue
        gaps, seen = disc_gaps(o)
        assert min(gaps) > 1.0, (o.name, gaps)
        assert np.abs(seen[:, 0]).max() < aircraft.SAFE[0], (o.name, np.abs(seen[:, 0]).max())
        sides.append(np.sign(seen[:, 0].mean()))
    assert sorted(sides) == [-1, 1], sides
    stores, = named('apron', 'work stores')
    tops = {p: max(check.bounds(o)[1].z for o in named('apron', p)) for p in ('work bench', 'work spar')}
    top = check.bounds(stores)[1].z
    assert top > 1.6 and top > max(tops.values()) + 0.4, (top, tops)


def test_clear_ahead_of_the_propellers():
    """Nothing stands on the apron from the wing forward: the engines run at E. The chocks are the
    stand's (#117)."""
    for o in built()['apron'].objects:
        if o.type != 'MESH':
            continue
        lo, hi = check.bounds(o)
        if max(hi - lo) > check.LARGE or hi.z < 0.01:
            continue
        assert hi.y < -11.0 or lo.y > apron.Y_FAR or abs(lo.x) > apron.HALF_W, o.name


def test_the_hangar_is_at_work():
    """The work inside is in the hangar's front 35 m, inside its walls, where E can see it."""
    objs = [o for o in built()['apron'].objects if o.name.startswith('work ')]
    assert len(objs) >= 8, len(objs)
    for o in objs:
        lo, hi = check.bounds(o)
        assert hangar.Y1 - 35.0 < lo.y and hi.y < hangar.Y1 - 0.5, o.name
        assert abs(lo.x) < hangar.HALF_W - 1 and abs(hi.x) < hangar.HALF_W - 1, o.name
        assert lo.z > -0.001 and hi.z < hangar.arch(max(abs(lo.x), abs(hi.x)), hangar.RIB_DEPTH + 0.3), o.name
    assert max(check.bounds(o)[1].z for o in objs) > 6.0, 'nothing stands above the wing in the view'


def test_the_lamp_the_camera_comes_up_under_is_unseen():
    """On the move from D to E the camera comes up under one pendant lamp, 7 m off, over the port
    engine, which is in the frame only while the workshop fades (#100; Robert, 2026-12-11): the camera
    does not see its rod, shade or bulb, and nothing else about them changes, so they still cast
    their shadows and shine in the metal, and its light is as strong as every other lamp's. Every
    other lamp is seen."""
    place = built()['workshop']
    here = Vector((-3.75, 4.0))
    for prefix in ('lamp rod', 'lamp shade', 'lamp bulb'):
        unseen = []
        for o in shop(prefix):
            lo, hi = check.bounds(o)
            if ((lo + hi).xy / 2 - here).length < 0.01:
                unseen.append(o)
                assert not o.visible_camera, o.name
                assert o.visible_shadow and o.visible_diffuse and o.visible_glossy and o.visible_transmission, o.name
                assert not o.hide_render, o.name
            else:
                assert o.visible_camera, o.name
        assert len(unseen) == 1, (prefix, len(unseen))
    lights = [(o, watts) for o, watts in place.lamps if o.name.startswith('workshop lamp')]
    assert len(lights) == workshop.TEETH * len(workshop.LAMP_X), len(lights)
    assert {watts for _, watts in lights} == {60.0}
    assert sum((o.location.xy - here).length < 0.01 for o, _ in lights) == 1


def test_the_end_walls_meet_the_roof():
    """No sky shows between the hangar's end walls and its roof (#100): the cladding of both ends
    runs up through the roof sheet, by more than the sheet's corrugation can move it (the relief is
    displaced at the mesh's corners, common.Nodes.displace()), and no ray from camera E, or from the
    apron about it, that passes the south wall's top reaches the sky."""
    objs = {o.name: o for o in built()['apron'].objects}
    roof = BVHTree.FromPolygons(*_faces([objs['hangar roof'], objs['hangar skylights']]))
    for name, y, foot in (('hangar south wall', hangar.Y0, 0.0), ('hangar north gable', hangar.Y1, hangar.DOOR_TOP + hangar.DOOR_GIRDER)):
        wall = BVHTree.FromPolygons(*_faces([objs[name]]))
        for i in range(-3395, 3396, 5):
            x = i / 100
            sheet = roof.ray_cast(Vector((x, y, 0.0)), Vector((0, 0, 1)))[0].z
            if sheet < foot + 0.2:
                continue  # the gable's cladding starts at the door girder's top, which stands above the eaves
            for above, there in ((common.CORRUGATED_DEPTH / 2 + 0.005, True), (0.1, False)):  # through it, and not far
                hit = wall.ray_cast(Vector((x, y - 1.0, sheet + above)), Vector((0, 1, 0)), 2.0)[0]
                assert (hit is not None) == there, (name, x, sheet, above)
    shell = BVHTree.FromPolygons(*_faces([o for n, o in objs.items() if n.startswith(('hangar roof', 'hangar skylights', 'hangar rib',
                                                                                     'hangar south wall', 'hangar end framing'))]))
    eyes = [EYE_E] + [Vector((x, y, z)) for x in (-12.0, 12.0) for y in (30.0, 5.0) for z in (1.6, 6.0)]
    leaks = 0
    for eye in eyes:
        for i in range(-3390, 3391, 10):
            x = i / 100 + 0.0037  # off the cladding's seams: a ray aimed at an edge can slip between the tree's faces
            for k in range(-10, 90, 4):  # millimetres above the arch: the sheet is hangar.ROOF_LIFT above it
                target = Vector((x, hangar.Y0 - 0.05, hangar.arch(x) + k / 1000))
                leaks += shell.ray_cast(eye, (target - eye).normalized(), 500.0)[0] is None
    assert leaks == 0, f'{leaks} rays reach the sky'


def _faces(objs):
    """The world points and the faces of objs together, for a BVH tree."""
    verts, faces = [], []
    for o in objs:
        n = len(verts)
        verts += [o.matrix_world @ v.co for v in o.data.vertices]
        faces += [tuple(n + i for i in f.vertices) for f in o.data.polygons]
    return verts, faces


def _heading(o):
    """The way a long object lies, seen from above: the angle of its points' long axis from X, in
    degrees, 0 to 180."""
    xy = np.array([(o.matrix_world @ v.co).xy for v in o.data.vertices])
    w, v = np.linalg.eigh(np.cov((xy - xy.mean(axis=0)).T))
    return math.degrees(math.atan2(v[1, 1], v[0, 1])) % 180


def _apart(a, b, period):
    """How far two angles are apart, in degrees, counting every period degrees as the same."""
    d = (a - b) % period
    return min(d, period - d)


def test_nothing_stands_in_a_row():
    """The equipment on the apron and the work in the hangar stand as they were left, not in two rows
    square to the camera (#100; Robert, 2026-12-11). No piece stands square to the doors, by 10
    degrees or more, and no two on the apron, or in the hangar, are parallel or square to each other,
    by 4 degrees or more; the pieces on each side of the apron stand over 5 m or more of its depth,
    and the work in the hangar over 12 m. Each long piece lies as its table says."""
    from surroundings import ground_equipment as ge, hangar_work
    apron_pieces = {'fuel bowser tank': ge.BOWSER, 'steps': ge.STEPS, 'extinguisher cart frame': ge.EXTINGUISHER,
                    'oil cart': ge.OIL_CART}
    work = [(make.__name__, (x, hangar_work.Y - inside), turn) for make, (x, inside), turn, *_ in hangar_work.PLACES]
    for turns in ([turn for _, turn in apron_pieces.values()], [turn for _, _, turn in work]):
        for i, a in enumerate(turns):
            assert _apart(a, 0.0, 90.0) >= 10.0, f'{a} is square to the doors'
            for b in turns[i + 1:]:
                assert _apart(a, b, 90.0) >= 4.0, f'{a} and {b} are parallel or square'
    for side in (-1, 1):
        ys = [y for (x, y), _ in [*apron_pieces.values(), *ge.DRUMS] if x * side > 0]
        assert len(ys) >= 3 and max(ys) - min(ys) >= 5.0, (side, ys)
    ys = [y for _, (_, y), _ in work]
    assert max(ys) - min(ys) >= 12.0, ys
    # The long pieces, each found by where it stands.
    for name, (at, turn) in apron_pieces.items():
        if name != 'extinguisher cart frame':  # as deep as it is wide
            o, = [o for o in named('apron', name) if o.name == name]
            assert _apart(_heading(o), turn, 180.0) < 3.0, (name, _heading(o), turn)
    lies = {'bench': 'work bench', 'gantry': 'work gantry', 'trestles': 'work spar', 'staging': 'work staging decks'}
    for kind, at, turn in work:
        if kind in lies:
            objs = [o for o in named('apron', lies[kind]) if o.name.split('.')[0] == lies[kind]]
            o = min(objs, key=lambda o: (sum(check.bounds(o), Vector()).xy / 2 - Vector(at)).length)
            assert (sum(check.bounds(o), Vector()).xy / 2 - Vector(at)).length < 1.0, (kind, at)
            assert _apart(_heading(o), turn, 180.0) < 3.0, (kind, at, _heading(o), turn)


def test_the_stains_lie_with_their_pieces():
    """The apron's oil is under the oil cart and its spilt fuel at the bowser's pump (#83), wherever
    they stand (#100)."""
    from surroundings import ground_equipment as ge

    def near(places, prefix, reach):
        lo, hi = check.bounds(named('apron', prefix)[0])
        mid = (lo + hi).xy / 2
        return any((Vector((x, y)) - mid).length < reach for x, y, _, _ in places)

    assert near(ge.WEAR['oiled'], 'oil cart', 0.8)
    assert near(ge.WEAR['spilt'], 'fuel bowser pump', 1.5)


def test_the_stores_battens_lie_on_their_crates():
    """Each crate of the stores has its two battens round it, turned as it is (#100): they are joined
    as boxes of eight points each, a crate and then its battens."""
    from surroundings import hangar_work
    crates = len(hangar_work.CRATES)
    o, = named('apron', 'work stores')
    pts = np.array([(o.matrix_world @ v.co) for v in o.data.vertices])
    assert len(pts) == crates * 3 * 8, len(pts)
    boxes = pts.reshape(crates * 3, 8, 3)

    def turn(box):
        """The angle of the box's longer level edge, 0 to 180 degrees."""
        level = sorted((b - box[0] for b in box[1:] if abs(b[2] - box[0][2]) < 1e-6), key=np.linalg.norm)
        e = level[1]  # of the three other corners at its height: an edge, the longer edge, the diagonal
        return math.degrees(math.atan2(e[1], e[0])) % 180

    turns = set()
    for crate, *battens in boxes.reshape(crates, 3, 8, 3):
        for b in battens:
            assert np.linalg.norm(b.mean(axis=0)[:2] - crate.mean(axis=0)[:2]) < 1e-4
            assert _apart(turn(b), turn(crate), 180.0) < 0.01, (turn(b), turn(crate))
        turns.add(round(turn(crate)))
    assert len(turns) >= 3, turns  # the crates are not all turned alike


def test_the_verge():
    """Grass along the apron's edges and the hangar's foot, none of it on the apron or in the hangar."""
    o, = named('apron', 'apron verge')
    assert len(o.data.polygons) < 150_000, len(o.data.polygons)
    roots = [v.co for v in o.data.vertices if v.co.z < 0.0]
    assert roots
    for p in roots:
        on_apron = abs(p.x) < apron.HALF_W - 0.6 and hangar.Y1 + 1.2 < p.y < apron.Y_FAR - 0.6
        in_hangar = abs(p.x) < hangar.HALF_W + 0.1 and hangar.Y0 < p.y < hangar.Y1
        assert not on_apron and not in_hangar, tuple(p)


def test_the_shop_is_at_work():
    """The work stands where D sees the floor (#82): the near things low, under the fuselage in the
    frame, and the tall ones beyond the nose. All of it stands on the floor."""
    for prefix in ('shop toolbox', 'shop rivet crate', 'shop drip tray', 'shop oil can'):
        for o in shop(prefix):
            lo, hi = check.bounds(o)
            assert -4.0 < lo.x and hi.x < 0.5 and -4.0 < lo.y and hi.y < 1.5, (o.name, lo, hi)
            assert -0.001 <= lo.z and hi.z < 0.75, (o.name, lo.z, hi.z)
    for prefix in ('shop trestle', 'shop stand'):
        for o in shop(prefix):
            lo, hi = check.bounds(o)
            assert lo.x > 1.6 and lo.y > 3.8, (o.name, lo)  # clear of the nose's propeller, and left of the nose in the frame
            assert lo.z >= -0.001, o.name


def test_every_belt_drives_something():
    """Each belt runs from a pulley on a line shaft down to a grinder's, and ends at it."""
    feet = [check.bounds(o) for o in shop('shop grinder pulley')]
    for o in shop('shop belt'):
        pts = sorted((o.matrix_world @ v.co for v in o.data.vertices), key=lambda p: p.z)
        assert pts[-1].z > 4.0, (o.name, pts[-1].z)
        end = sum(pts[:4], Vector()) / 4
        assert any(all(a[i] - 0.02 < end[i] < b[i] + 0.02 for i in range(3)) for a, b in feet), (o.name, end)


def test_the_shop_lettering():
    """Each piece of lettering has its own image, is its own size, and reads from camera D: its
    first letter on the left, its top up."""
    for name, plate in (('shop rivet crate lettering', 'rivet_crate'), ('shop tool stores sign', 'tool_stores'),
                        ('shop notices heading', 'shop_notices'), ('shop chalk station', 'chalk_station')):
        o, = shop(name)
        image, = [n.image for n in o.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']
        assert os.path.basename(image.filepath) == f'{plate}.png', image.filepath
        entry = common.plate(plate)
        assert math.isclose(o.data.polygons[0].area, entry['w'] * entry['h'], rel_tol=0.01), name
        at = {tuple(round(c) for c in l.uv): o.matrix_world @ o.data.vertices[o.data.loops[i].vertex_index].co
              for i, l in enumerate(o.data.uv_layers.active.data)}
        look = (at[0, 0] + at[1, 1]) / 2 - EYE_D
        right = look.cross(Vector((0, 0, 1)))
        up = right.cross(look)
        assert (at[1, 0] - at[0, 0]).dot(right) > 0, f'{name} reads backwards'
        assert (at[0, 1] - at[0, 0]).dot(up) > 0, f'{name} is upside down'


def test_the_mark_on_the_gable():
    """The mark (#34) is paint in the north gable's cladding and nowhere else on the hangar. The
    name's baseline is an arc about the roof's own centre, so it runs parallel to the roof; and its
    paint, read from its mask, lies on the gable: under the roof's edge by SIGN_CLEAR at every
    point along it, and above SIGN_FOOT, clear of the lamps over the doors."""
    objs = {o.name: o for o in built()['apron'].objects}
    mat = objs['hangar north gable'].active_material
    image, = [n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE']
    assert os.path.basename(image.filepath) == 'mark_hangar.png', image.filepath
    assert 'sign' in mat.node_tree.nodes
    for name in ('hangar south wall', 'hangar girder cladding'):
        assert not [n for n in objs[name].active_material.node_tree.nodes if n.type == 'TEX_IMAGE'], name
    x, top, w, h = hangar.sign_box()
    entry = common.plate('mark_hangar')
    assert x == 0.0 and (w, h) == (entry['w'], entry['h'])
    baseline = top - entry['baseline']  # at the crown
    assert math.isclose(hangar.RADIUS - entry['radius'], hangar.CROWN - baseline, abs_tol=1e-6), 'parallel to the roof'
    mask = bpy.data.images.load(common.faces_image('mark_hangar-paint', 'the mark'), check_existing=True)
    mw, mh = mask.size
    paint = np.array(mask.pixels[:]).reshape(mh, mw, 4)[:, :, 0] > 0.5  # rows from the foot up
    cols = np.flatnonzero(paint.any(axis=0))
    assert cols[-1] - cols[0] > 0.9 * mw, 'the mark fills its image from side to side'
    for j in cols[::8]:
        rows = np.flatnonzero(paint[:, j])
        xw = x + (0.5 - (j + 0.5) / mw) * w  # read from the north, the image's left is toward +X
        low, high = (top - h + (i + 0.5) / mh * h for i in (rows[0], rows[-1]))
        assert high < hangar.arch(xw) - hangar.SIGN_CLEAR, (xw, high, hangar.arch(xw))
        assert low > hangar.SIGN_FOOT, (xw, low)


def test_fades():
    """A place's 'shown' rises from 0 to 1 over its fade in, holds, and falls back over its fade out;
    one fading out and the next fading in add up to 1 at every frame of the cross-fade."""
    a, b = (10, 21, 40, 51), (40, 51, 80, 91)
    vals = [surroundings.shown_at(a, f) for f in range(1, 100)]
    assert vals[:9] == [0.0] * 9 and vals[-1] == 0.0
    assert all(0 < surroundings.shown_at(a, f) < 1 for f in range(10, 22))
    assert all(surroundings.shown_at(a, f) == 1.0 for f in range(22, 40))
    for f in range(40, 52):
        assert math.isclose(surroundings.shown_at(a, f) + surroundings.shown_at(b, f), 1.0, abs_tol=1e-9)
    assert surroundings.shown_at((5, 9, None, None), 500) == 1.0
    # A window may be the share shown at each frame, as the stand's is (#117).
    assert surroundings.shown_at({3: 0.25, 4: 1.0}, 3) == 0.25 and surroundings.shown_at({3: 0.25}, 9) == 0.0


def test_a_held_place():
    """The stand (#117) follows its plan, the gear's, and then goes with the place it is held in."""
    plan = {f: min(1.0, max(0.0, (f - 10) / 10)) for f in range(1, 100)}
    apron = (40, 51, 80, 91)
    held = surroundings.held(plan, apron)
    assert all(held[f] == plan[f] for f in range(1, 80))
    assert all(held[f] == surroundings.shown_at(apron, f) for f in range(80, 100))
    assert all(held[f] == 1.0 for f in range(20, 80)), 'whole through the apron\'s fade in'


def _seen(shown, px=48, samples=1):
    """What a camera sees of a white, glowing sheet with a place's fade (surroundings.fade()) at shown, against
    black: the pixels' values, px by px, at samples a pixel, not denoised."""
    sc = aircraft.reset(px, samples)
    mat = bpy.data.materials.new('sheet')
    nt = mat.node_tree
    nt.nodes.clear()
    glow = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(glow.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    surroundings.fade(mat).default_value = shown
    common.quad('sheet', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], sc.collection, mat)
    sc.world = bpy.data.worlds.new('black')
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    data = bpy.data.cameras.new('seen')
    data.type, data.ortho_scale = 'ORTHO', 1.0
    cam = bpy.data.objects.new('seen', data)
    cam.location = (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.cycles.device, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = 'CPU', False, False
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.use_freestyle = sc.render.use_compositing = False
    sc.view_settings.view_transform, sc.view_settings.exposure = 'Raw', 0.0
    settings = sc.render.image_settings
    settings.media_type = 'IMAGE'
    settings.file_format, settings.color_depth = 'OPEN_EXR', '32'
    with tempfile.TemporaryDirectory() as tmp:
        sc.render.filepath = os.path.join(tmp, 'seen.exr')
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath, check_existing=False)
        img.colorspace_settings.name = 'Non-Color'
        a = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
    return a.reshape(px, px, -1)[..., 0]


def test_a_fade_is_all_or_nothing_at_each_hit():
    """While a place is part shown, each ray that meets one of its surfaces finds it there or not there,
    never part clear (#89): at one sample a pixel, every pixel is the surface or what is behind it, and
    the share that are the surface is 'shown'. Over many samples that is the same picture as a part-clear
    surface. Shown whole it is all there, and not shown, all clear."""
    for shown in (0.3, 0.67):
        once = _seen(shown)
        assert np.all((once < 0.01) | (once > 0.99)), f'part-clear pixels at {shown}'
        assert abs(once.mean() - shown) < 0.04, (shown, once.mean())  # 2304 pixels: within four standard errors
        many = _seen(shown, px=16, samples=256)
        assert np.all(np.abs(many - shown) < 0.15), (shown, many.min(), many.max())
    assert np.all(_seen(1.0) > 0.99)
    assert np.all(_seen(0.0) < 0.01)


def test_the_sun():
    """The sun is 38 degrees up, from the south-west quarter, so on the runway the aircraft's shadow
    falls ahead of it (+Y) and to its right (+X)."""
    s = surroundings.TO_SUN
    assert math.isclose(s.length, 1.0, abs_tol=1e-6)  # mathutils is single precision
    assert math.isclose(math.degrees(math.asin(s.z)), 38.0, abs_tol=1e-4)
    assert s.x < 0 and s.y < 0
    shine = surroundings.sun_rotation().to_quaternion() @ Vector((0, 0, -1))
    assert (shine + s).length < 1e-5


def test_the_sky():
    """The sky is Blender's multiple-scattering one, without its own sun disc, at the sun lamp's elevation."""
    aircraft.reset(320, 1)
    surroundings.sky(bpy.context.scene.world)
    texes = [n for n in bpy.context.scene.world.node_tree.nodes if n.bl_idname == 'ShaderNodeTexSky']
    assert len(texes) == 1
    tex = texes[0]
    assert tex.sky_type == 'MULTIPLE_SCATTERING', tex.sky_type
    assert tex.sun_disc is False
    assert math.isclose(tex.sun_elevation, surroundings.SUN_ELEVATION, abs_tol=1e-6)  # single precision


def test_the_stand_comes_with_the_gear():
    """In the whole scene the chocks (#117) are shown exactly as the main gear is built, on its build
    group's schedule over the move into D; whole from D through the move from D to E, as the workshop
    gives way to the apron under them, and at E and in its loop; and gone with the apron, before the
    takeoff and in F's loop. They are rendered only while shown, set no exposure of their own, and
    are in no line computation."""
    PLACES.clear()  # the scene's build resets Blender's data
    s = aircraft.build_scene(320, 1, need_faces=False)
    sc = s.sc
    from engines import gear
    tyre = gear.tyres()[0].material_slots[0].material
    built = tyre.node_tree.nodes['built'].outputs[0]
    stand = bpy.data.materials['stand chocks'].node_tree.nodes['shown'].outputs[0]
    rope = bpy.data.materials['stand rope'].node_tree.nodes['shown'].outputs[0]
    chock = bpy.data.objects['wheel chock']
    fr = {m['name']: m for m in s.moves}

    def at(f):
        sc.frame_set(f)
        return built.default_value, stand.default_value, rope.default_value, not chock.hide_render

    cd, de, ef, to = fr['systems-skin'], fr['skin-engines'], fr['engines-complete'], fr['takeoff']
    seen = [f for f in range(1, s.stop_frame['skin'] + 1) if at(f)[1] > 0]
    assert seen and cd['first'] < seen[0] < s.stop_frame['skin'], seen[:1]
    for f in range(1, s.stop_frame['engines'] + 1):
        g, c, r, shown = at(f)
        assert math.isclose(c, g, abs_tol=1e-5) and c == r, (f, g, c)
        assert shown == (c > 0), f
    for f in range(s.stop_frame['skin'], s.stop_frame['engines'] + 1):
        assert at(f)[1] == 1.0, f
    assert any(0 < at(f)[1] < 1 for f in range(ef['first'], ef['last'] + 1)), 'it goes on the move from E to F'
    for f in range(to['first'], to['last'] + 1):
        assert at(f)[1:] == (0.0, 0.0, False), f
    loops = {lp['stop']: lp['first'] for lp in s.loops}
    assert at(loops['engines'])[1:] == (1.0, 1.0, True)
    assert at(loops['complete'])[1:] == (0.0, 0.0, False)
    # The film's exposure is the apron's alone at E and in its loop.
    for f in (s.stop_frame['engines'], loops['engines']):
        sc.frame_set(f)
        assert math.isclose(sc.view_settings.exposure, surroundings.EXPOSURE['apron'], abs_tol=1e-6), f
    # Under 'surroundings', which the lines layer leaves out.
    assert chock.users_collection[0] in set(bpy.data.collections['surroundings'].children_recursive)
    assert sc.view_layers['lines'].layer_collection.children['surroundings'].exclude


if __name__ == '__main__':
    run([test_every_place_builds, test_every_material_fades, test_no_material_shared_between_places,
         test_the_address, test_the_growth_stands_where_it_should, test_the_growth_is_instanced,
         test_the_tree_line, test_the_markers, test_the_markers_are_closed_and_round, test_no_grass_stands_through_a_marker,
         test_columns_clear_of_the_wing, test_the_aircraft_fits, test_inside,
         test_the_hangar_is_behind_the_aircraft, test_clear_of_aircraft, test_the_chocks_meet_the_tyres,
         test_the_chocks_stand_in_either_floor,
         test_only_chocks_at_the_aircraft, test_the_equipment_stands_in_view, test_the_equipment_stands_clear_of_the_discs,
         test_the_hangar_work_rises_out_of_its_band,
         test_clear_ahead_of_the_propellers,
         test_the_hangar_is_at_work, test_nothing_stands_in_a_row, test_the_stains_lie_with_their_pieces,
         test_the_stores_battens_lie_on_their_crates, test_the_lamp_the_camera_comes_up_under_is_unseen, test_the_end_walls_meet_the_roof,
         test_the_verge, test_the_shop_is_at_work, test_every_belt_drives_something,
         test_the_shop_lettering, test_the_mark_on_the_gable, test_fades, test_a_fade_is_all_or_nothing_at_each_hit,
         test_a_held_place, test_the_sun, test_the_sky,
         # Last: it builds the whole scene, which clears the places built above.
         test_the_stand_comes_with_the_gear])
