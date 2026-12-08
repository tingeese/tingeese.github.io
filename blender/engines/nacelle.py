"""The wing engines' nacelles, their struts and the engine gauges on them, and all three engine
mounts (#32), airframe, built at D in the skin group.

For now the blockout's shapes: a box for each wing engine's nacelle, drawn by its own edges, and
each mount an empty at its engine's mount face (layout.MOUNT_Y), which its task details.
"""

import bpy

import aircraft
from .layout import DEPTH, ENGINES, MOUNT_Y


def build(eng):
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


def checks():
    return []
