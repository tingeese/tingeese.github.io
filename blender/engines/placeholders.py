"""The engines' placeholders (#32): the blockout's shapes for each part, one function per part,
named as the part. engines.build() builds a part's placeholder in place of the part when the
part is not asked for, so a part can be built and previewed with the others as these (preview.py);
each part's module builds its placeholder too until its task details it.
"""

import bpy

import aircraft
from . import Unit
from .layout import BLOCKOUT_R, DEPTH, ENGINES, MOUNT_Y, PROP_R, TYRE_W, WASP_R, WHEEL_R, WHEELS


def nacelle(eng):
    """Each mount an empty at its engine's mount face, and a box for each wing engine's nacelle,
    drawn by its own edges."""
    out = []
    for name, (x, _, z) in ENGINES.items():
        mount = bpy.data.objects.new(f'mount_{name}', None)
        mount.location = (x, MOUNT_Y[name], z)
        eng.mounts[name] = eng.add(mount, 'airframe')
        out.append(mount)
    for name in ('left', 'right'):
        x, _, z = ENGINES[name]
        centre = (x, MOUNT_Y[name] + DEPTH / 2 - 1.5, z)  # the blockout's, back from the engine's middle
        out.append(eng.add(aircraft.box(f'nacelle_{name}', (0.9, 2.6, 0.9), centre, eng.airframe, eng.mats['metal']),
                           'airframe', drawn=True))
    return out


def nose(eng):
    """Nothing: the blockout has no bay. The nose engine's mount is the nacelle's."""
    return []


def gear(eng):
    """A wheel under each wing engine, standing on the ground, and a leg up from it, each drawn by
    its own edges."""
    out = []
    x, y = WHEELS
    for side, name in ((-1, 'left'), (1, 'right')):
        wheel = aircraft.cylinder(f'wheel_{name}', WHEEL_R, TYRE_W, eng.airframe, eng.mats['tyre'], axis='X')
        wheel.location = (side * x, y, WHEEL_R)
        wheel['tyre'] = True  # as the gear's tyres are (gear.tyres())
        leg = aircraft.box(f'gear_{name}', (0.12, 0.12, 1.9), (side * x, y + 0.3, WHEEL_R + 0.95), eng.airframe,
                           eng.mats['dark'])
        out += [eng.add(o, 'airframe', drawn=True) for o in (wheel, leg)]
    return out


def radial(eng):
    """Each engine an empty at its mount face, which slides, and a cylinder ahead of it, the nose
    engine's at full size (WASP_R, Robert, 2026-12-08), drawn by a stand-in of the same shape."""
    out = []
    for name, (x, _, z) in ENGINES.items():
        e = bpy.data.objects.new(f'engine_{name}', None)
        e.location = (x, MOUNT_Y[name], z)
        eng.add(e, 'engine')
        unit = eng.units[name] = Unit(e)
        r = WASP_R if name == 'nose' else BLOCKOUT_R
        body = aircraft.cylinder(f'engine_{name}_cylinders', r, DEPTH, eng.detail, eng.mats['dark'], e)
        body.location = (0, DEPTH / 2, 0)
        unit.parts.append(eng.add(body, 'engine'))
        eng.standin(body, unit)
        out += [e, body]
    return out


def propeller(eng):
    """A flat bar for the blades and a cylinder for the hub, on an empty that turns (Unit.prop) at
    the engine's hub centre, each drawn by a stand-in of the same shape with the blades level."""
    out = []
    for name, unit in eng.units.items():
        prop = bpy.data.objects.new(f'prop_{name}', None)
        prop.parent = unit.eng
        prop.location = (0, ENGINES[name][1] - MOUNT_Y[name], 0)
        eng.add(prop, 'engine')
        unit.prop = prop
        unit.blades = aircraft.box(f'prop_{name}_blades', (2 * PROP_R, 0.06, 0.22), (0, 0, 0), eng.detail,
                                   eng.mats['blade'], prop)
        unit.hub = aircraft.cylinder(f'prop_{name}_hub', 0.18, 0.3, eng.detail, eng.mats['metal'], prop)
        for o in (unit.blades, unit.hub):
            eng.add(o, 'engine')
            eng.standin(o, unit)
        unit.parts += [prop, unit.blades, unit.hub]
        out += [prop, unit.blades, unit.hub]
    return out
