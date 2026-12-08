"""The main landing gear (#32): the legs, shock struts, axles, wheels, tyres and brakes, airframe,
built at D in the skin group. The tailwheel stays the blockout's, in aircraft.py.

For now the blockout's shapes: a wheel under each wing engine, standing on the ground, and a leg up
from it, each drawn by its own edges.
"""

import bpy

import aircraft
from . import check
from .layout import TYRE_W, WHEEL_R, WHEELS


def build(eng):
    out = []
    x, y = WHEELS
    for side, name in ((-1, 'left'), (1, 'right')):
        wheel = aircraft.cylinder(f'wheel_{name}', WHEEL_R, TYRE_W, eng.airframe, eng.mats['tyre'], axis='X')
        wheel.location = (side * x, y, WHEEL_R)
        leg = aircraft.box(f'gear_{name}', (0.12, 0.12, 1.9), (side * x, y + 0.3, WHEEL_R + 0.95), eng.airframe,
                           eng.mats['dark'])
        out += [eng.add(o, 'airframe', drawn=True) for o in (wheel, leg)]
    return out


def checks():
    """The tyres stand on the ground."""
    return [f'{n} is off the ground' for n in check.grounded([bpy.data.objects[f'wheel_{side}'] for side in ('left', 'right')])]
