"""The two-blade metal propellers and their hubs (#32), in the engines group, each turning on its
engine's thrust line.

For now the blockout's shapes: a flat bar for the blades and a cylinder for the hub, on an empty
that turns (Unit.prop), at the engine's hub centre (layout.ENGINES), each drawn by a stand-in of
the same shape with the blades level.
"""

import bpy

import aircraft
from .layout import ENGINES, MOUNT_Y, PROP_R


def build(eng):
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


def checks():
    return []
