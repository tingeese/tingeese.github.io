"""Tests of the Wasp radials (#32, blender/engines/radial.py): nine cylinders 40 degrees apart, the
size over the cylinder heads, the ring cowls on the wing engines and the nose engine's accessory
cowling, the accessory section behind each mount face and its clearances, the nose engine's open
side outlets, the stand-ins, and no lettering on the engines.

    blender -b --factory-startup --python-exit-code 1 --python blender/engines/test_radial.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import aircraft  # noqa: E402
from engines import radial  # noqa: E402
from engines.layout import ENGINES, FIREWALL_Y, MOUNT_Y, WASP_R  # noqa: E402
from skin.testing import run  # noqa: E402

SCENE = []


def scene():
    """The scene, built once, at E, where the engines are at rest on their mounts."""
    if not SCENE:
        s = aircraft.build_scene(320, 1, need_faces=False)
        aircraft.go_to(s.sc, s.stop_frame['engines'])
        SCENE.append(s)
    return SCENE[0]


def cylinders(unit):
    return [o for o in unit.parts if o.get('wasp') == 'cylinder']


def to_engine(o, unit):
    """o's matrix in its engine's frame (the engine's empty: origin on the thrust line at the mount
    face, axes the airframe's)."""
    m = Matrix()
    while o is not None and o is not unit.eng:
        m = o.matrix_basis @ m
        o = o.parent
    return m


def to_airframe(o):
    """o's matrix in the level airframe's frame (the attitude empty's)."""
    return bpy.data.objects['attitude'].matrix_world.inverted() @ o.matrix_world


def test_nine_cylinders():
    for name, unit in scene().engines.items():
        cyls = cylinders(unit)
        assert len(cyls) == 9, (name, len(cyls))
        assert len({o.data for o in cyls}) == 1, 'the nine share one mesh'
        # The shared mesh is the top cylinder's, upright: its barrel centred on its own z axis.
        barrel = [v.co for v in cyls[0].data.vertices if v.co.z < 0.44 and math.hypot(v.co.x, v.co.y - 0.42) < 0.12]
        assert barrel and abs(sum(p.x for p in barrel) / len(barrel)) < 1e-3, 'the barrel on the axis'
        angles = []
        for o in cyls:
            m = to_engine(o, unit)
            assert m.translation.length < 1e-6, o.name
            angles.append(math.degrees(math.atan2(m.col[2].x, m.col[2].z)))
        for k, a in zip(range(-4, 5), sorted(angles)):
            assert abs(a - 40 * k) < 0.5, (name, angles)


def test_size():
    for name, unit in scene().engines.items():
        far = 0.0
        for o in cylinders(unit):
            m = to_engine(o, unit)
            far = max(far, max(math.hypot(p.x, p.z) for p in (m @ v.co for v in o.data.vertices)))
        assert abs(2 * far - 2 * WASP_R) <= 0.03, (name, 2 * far)


def test_cowls():
    obj = bpy.data.objects
    for name, unit in scene().engines.items():
        names = {o.name for o in unit.parts}
        ring = f'engine_{name}_ring_cowl'
        assert radial.cowled(name) == (name != 'nose'), name
        assert (ring in names) == radial.cowled(name), name
        assert {f'engine_{name}_cowl_port', f'engine_{name}_cowl_starboard'} <= names, name
        if radial.cowled(name):
            # Round the cylinder heads: inside it clear of every cylinder, its leading edge ahead of
            # the heads (all past the barrels' tops).
            m = to_engine(obj[ring], unit)
            pts = [m @ v.co for v in obj[ring].data.vertices]
            heads = [to_engine(o, unit) @ v.co for o in cylinders(unit) for v in o.data.vertices]
            assert min(math.hypot(p.x, p.z) for p in pts) > max(math.hypot(p.x, p.z) for p in heads), name
            front = [to_engine(o, unit) @ v.co for o in cylinders(unit) for v in o.data.vertices if v.co.z > 0.445]
            assert max(p.y for p in pts) > max(p.y for p in front), name
            chord = max(p.y for p in pts) - min(p.y for p in pts)
            assert 0.25 <= chord <= 0.30, chord
    for side in ('port', 'starboard'):
        o = obj[f'engine_nose_cowl_{side}']
        m = to_airframe(o)
        back = min((m @ v.co).y for v in o.data.vertices)
        assert abs(back - FIREWALL_Y) <= 0.01, back
    # Each wing engine's cowling runs from just behind its ring cowl to its nacelle's lip at the
    # mount face, round the outside.
    from engines import nacelle
    for name in ('left', 'right'):
        for side in ('port', 'starboard'):
            o = obj[f'engine_{name}_cowl_{side}']
            pts = [to_airframe(o) @ v.co for v in o.data.vertices]
            assert abs(min(p.y for p in pts) - MOUNT_Y[name]) < 0.01, name
            x, _, z = ENGINES[name]
            rear = [p for p in pts if p.y < MOUNT_Y[name] + 0.005]
            assert all(abs(math.hypot(p.x - x, p.z - z) - nacelle.FRONT_R) < 0.01 for p in rear), name


def test_wing_outlets_end_at_the_mount_face():
    # The engines slide down from above, so nothing of a wing engine's exhaust reaches aft of its
    # mount face, where the nacelle's exhaust pipe (nacelle.exhaust()) takes it on from radial.outlet_end().
    scene()
    for name in ('left', 'right'):
        o = bpy.data.objects[f'engine_{name}_exhaust_ring']
        m = to_airframe(o)
        pts = [m @ v.co for v in o.data.vertices]
        aft = min(pts, key=lambda p: p.y)
        assert aft.y >= MOUNT_Y[name] - 1e-3, (name, aft.y)
        end = radial.outlet_end(name)
        assert abs(end.y - MOUNT_Y[name]) < 1e-6, end
        assert min((p - end).length for p in pts if abs(p.y - end.y) < 1e-3) <= radial.OUTLET_R + 1e-3, name


def test_nose_outlets_are_open():
    """The nose engine's two side outlets are open pipes, as the wing engines' are (#115): looking
    in at either's end a ray meets its sooted inside, deep in, not a cap at the mouth; and the
    wall is at least 1.5 mm thick there."""
    from engines import check
    scene()
    o = bpy.data.objects['engine_nose_exhaust_ring']
    verts, faces = check._evaluated(o)
    att = bpy.data.objects['attitude'].matrix_world.inverted()
    tree = BVHTree.FromPolygons([att @ p for p in verts], faces)

    def ray(start, direction):
        loc, normal, idx, dist = tree.ray_cast(start, direction)
        if loc is None:
            return None
        mat = o.material_slots[o.data.polygons[idx].material_index].material.name.split(' (')[0]
        return dist, mat, normal.dot(direction) < 0

    x, _, z = ENGINES['nose']
    origin = Vector((x, MOUNT_Y['nose'], z))
    for pts in radial.outlets('nose'):
        end, before = origin + Vector(pts[-1]), origin + Vector(pts[-2])
        inward = (before - end).normalized()
        off = inward.cross(Vector((0, 0, 1))).normalized() * (0.3 * radial.OUTLET_R)
        hit = ray(end - inward * 0.05 + off, inward)
        assert hit is not None, end
        dist, mat, facing = hit
        assert dist > 0.12 and mat == 'exhaust soot' and facing, (end, round(dist, 3), mat, facing)
        a = end + inward * 0.1
        out = inward.cross(Vector((0, 0, 1))).normalized()
        inner = ray(a, out)
        assert inner is not None and inner[1] == 'exhaust soot', end
        outer = ray(a + out * (inner[0] + 1e-4), out)
        assert outer is not None and outer[0] >= radial.EXHAUST_WALL - 5e-4, (end, outer)


def test_standins():
    for name, unit in scene().engines.items():
        drawn = {o.name for o in unit.standins}
        want = [f'drawn engine_{name}_cylinder_{k}' for k in range(9)]
        want += [f'drawn engine_{name}_crankcase', f'drawn engine_{name}_exhaust_ring',
                 f'drawn engine_{name}_accessories']
        if radial.cowled(name):
            want.append(f'drawn engine_{name}_ring_cowl')
        missing = [n for n in want if n not in drawn]
        assert not missing, missing
        for o in unit.standins:
            assert len(o.data.edges) <= 200, (o.name, len(o.data.edges))


def test_seats_on_lugs():
    """Landed, each engine's supercharger section seats on every one of its mount's eight lugs: its
    flange, flat in the mount face, lies on each lug's front face over all of it that the ring's
    tube leaves bare (from nacelle.LUG_IN to the flange's edge, within 2 mm of the tube's inner
    edge), within a millimetre; and a flange bolt goes through each lug."""
    from engines import check, nacelle
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    s = scene()
    att = bpy.data.objects['attitude'].matrix_world
    assert radial.MOUNT_FLANGE >= nacelle.RING_R - nacelle.TUBE_R - 0.002
    assert radial.MOUNT_FLANGE < nacelle.RING_R - nacelle.TUBE_R
    br, b0 = radial.MOUNT_BOLTS
    assert nacelle.LUG_IN + 0.009 <= br <= radial.MOUNT_FLANGE - 0.009  # each nut's on its lug's span
    for name, unit in s.engines.items():
        pts, faces = check._evaluated(bpy.data.objects[f'engine_{name}_crankcase'])
        tree = BVHTree.FromPolygons(pts, faces)
        x, _, z = ENGINES[name]
        worst = 0.0
        for k in range(8):
            a = math.pi * k / 4 + math.pi / 8  # as nacelle.mount() puts the lugs
            assert abs((a - b0 - k * math.pi / 4)) < 1e-9
            out = Vector((math.sin(a), 0, math.cos(a)))
            across = Vector((0, 1, 0)).cross(out)
            for i in range(6):
                r = nacelle.LUG_IN + (radial.MOUNT_FLANGE - nacelle.LUG_IN) * i / 5
                for j in (-0.45, 0.0, 0.45):
                    q = Vector((x, MOUNT_Y[name], z)) + out * r + across * (j * nacelle.LUG_W)
                    worst = max(worst, tree.find_nearest(att @ q)[3])
        assert worst <= 0.001, (name, worst)


def test_accessory_section():
    """Each engine's accessory section is behind its mount face, inside the mount's cage, at a real
    Wasp's size: from the mount face back towards the firewall, its case 0.44 m across or more
    and all of it within ACC_R of the thrust line; it fills the cage's depth to within 3 cm of the
    nose's firewall (whose bay is the shallowest); and it carries two magnetos, the starter, the
    generator, the fuel and oil pumps and the carburettor (their places are radial's, so check what
    was built reaches each)."""
    from engines import nacelle
    from engines.nose import FIREWALL_FRONT
    scene()
    obj = bpy.data.objects
    for name, unit in scene().engines.items():
        o = obj[f'engine_{name}_accessories']
        assert o in unit.parts and o.parent is unit.eng, name
        m = to_engine(o, unit)
        pts = [m @ v.co for v in o.data.vertices]
        assert max(p.y for p in pts) <= 1e-6, (name, max(p.y for p in pts))  # behind the mount face
        far = max(math.hypot(p.x, p.z) for p in pts)
        assert far <= radial.ACC_R + 1e-4, (name, far)
        assert 2 * max(r for r, _ in radial.ACC_CASE) >= 0.44
        back = min(p.y for p in pts)
        firewall = (FIREWALL_FRONT if name == 'nose' else MOUNT_Y[name] - nacelle.FIREWALL_BACK) - MOUNT_Y[name]
        assert back > firewall + radial.ACC_CLEAR, (name, back, firewall)
        if name == 'nose':
            assert back - firewall < 0.03, (back, firewall)
        # Something of it at each accessory's place.
        places = [radial.MAGNETO, (-radial.MAGNETO[0], *radial.MAGNETO[1:]), radial.STARTER, radial.GENERATOR,
                  radial.FUEL_PUMP, radial.OIL_PUMP]
        for angle, dist, r, end in places:
            x, z = dist * math.sin(angle), dist * math.cos(angle)
            assert any(math.hypot(p.x - x, p.z - z) <= r + 1e-4 and p.y <= end + 0.02 for p in pts), (name, angle)
        half, (z0, z1), (y0, y1) = radial.CARB
        assert any(abs(p.x) <= half and z0 - 1e-4 <= p.z <= z0 + 0.01 and y0 <= p.y <= y1 for p in pts), name


def test_accessory_clearances():
    """Landed, each accessory section clears its mount (tubes, lugs and ring), its firewall and what
    passes through it, the wing nacelle's front and its cowling, shut, by ACC_CLEAR, measured
    surface to surface; and the radials' checks pass."""
    scene()
    for name in ('nose', 'left', 'right'):
        near = radial.accessory_clearances(name)
        assert set(near) == set(radial.around_accessories(name)), (name, sorted(near))
        print(f'  {name}: ' + ', '.join(f'{k} {d * 100:.1f} cm' for k, d in sorted(near.items(), key=lambda kv: kv[1])))
        close = {k: round(d, 4) for k, d in near.items() if d < radial.ACC_CLEAR}
        assert not close, (name, close)
    assert radial.checks() == [], radial.checks()


def test_no_lettering():
    scene()
    detail = list(bpy.data.collections['engine detail'].all_objects)
    assert not [o.name for o in detail if o.type == 'FONT']
    images = set()
    for o in detail:
        for slot in o.material_slots:
            if slot.material and slot.material.node_tree:
                if any(n.type == 'TEX_IMAGE' for n in slot.material.node_tree.nodes):
                    images.add(slot.material.name)
    assert not images, images


run([test_nine_cylinders, test_size, test_cowls, test_wing_outlets_end_at_the_mount_face, test_nose_outlets_are_open,
     test_standins,
     test_seats_on_lugs, test_accessory_section, test_accessory_clearances, test_no_lettering])
