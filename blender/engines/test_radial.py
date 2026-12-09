"""Tests of the Wasp radials (#32, blender/engines/radial.py): nine cylinders 40 degrees apart, the
size over the cylinder heads, the ring cowls on the wing engines and the nose engine's accessory
cowling, the accessory section behind each mount face and its clearances, the stand-ins, and no
lettering on the engines.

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
from mathutils import Matrix  # noqa: E402

import aircraft  # noqa: E402
from engines import radial  # noqa: E402
from engines.layout import FIREWALL_Y, MOUNT_Y, WASP_R  # noqa: E402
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
        ring, accessory = f'engine_{name}_ring_cowl', f'engine_{name}_accessory_cowl'
        assert radial.cowled(name) == (name != 'nose'), name
        assert (ring in names) == radial.cowled(name), name
        assert (accessory in names) == (not radial.cowled(name)), name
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
    o = obj['engine_nose_accessory_cowl']
    m = to_airframe(o)
    back = min((m @ v.co).y for v in o.data.vertices)
    assert abs(back - FIREWALL_Y) <= 0.01, back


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


def test_accessory_section():
    """Each engine's accessory section is behind its mount face, inside the mount's cage: from the
    mount face back towards the firewall, within ACC_R of the thrust line, inside the mount's lugs
    and ring, which it passes through as the engine is hung; it fills most of the cage's depth,
    to within 6 cm of the nose's firewall (whose bay is the shallowest); and it carries two
    magnetos, the starter, the generator, the fuel and oil pumps and the carburettor (their
    places are radial's, so check what was built reaches each)."""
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
        assert far + radial.ACC_CLEAR <= nacelle.LUG_IN + 1e-6  # through the lugs on the way in
        assert far + radial.ACC_CLEAR <= nacelle.RING_R - nacelle.TUBE_R  # and the ring
        back = min(p.y for p in pts)
        firewall = (FIREWALL_FRONT if name == 'nose' else MOUNT_Y[name] - nacelle.FIREWALL_BACK) - MOUNT_Y[name]
        assert back > firewall + radial.ACC_CLEAR, (name, back, firewall)
        if name == 'nose':
            assert back - firewall < 0.06, (back, firewall)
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
    passes through it, and the nose's accessory cowling or the wing nacelle's front by ACC_CLEAR,
    measured surface to surface; and the radials' checks pass."""
    scene()
    for name in ('nose', 'left', 'right'):
        near = radial.accessory_clearances(name)
        assert set(near) == set(radial.around_accessories(name)), (name, sorted(near))
        close = {k: round(d, 4) for k, d in near.items() if d < radial.ACC_CLEAR}
        assert not close, (name, close)
        print(f'  {name}: ' + ', '.join(f'{k} {d * 100:.1f} cm' for k, d in sorted(near.items(), key=lambda kv: kv[1])))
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


run([test_nine_cylinders, test_size, test_cowls, test_wing_outlets_end_at_the_mount_face, test_standins,
     test_accessory_section, test_accessory_clearances, test_no_lettering])
