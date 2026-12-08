"""The main landing gear (#32): the legs, shock struts, axles, wheels, tyres and brakes, airframe,
built at D in the skin group. The tailwheel stays the blockout's, in aircraft.py.

For now its placeholder, the blockout's shapes (placeholders.gear()): a wheel under each wing
engine, standing on the ground, and a leg up from it.
"""

import bpy

from . import check, placeholders


def build(eng):
    return placeholders.gear(eng)


def checks():
    """The tyres stand on the ground."""
    return [f'{n} is off the ground' for n in check.grounded([bpy.data.objects[f'wheel_{side}'] for side in ('left', 'right')])]
