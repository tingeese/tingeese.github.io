"""The apron (#80), at E: the aircraft stands on an asphalt apron in front of the hangar, the
hangar's open doors behind it (Robert, 2026-12-09, #78). Engines are not run in a hangar, and they
start at E. The aircraft does not move: the hangar (hangar.py) stands south of it, its open north
end facing the tail across the apron, and camera E, in front of the aircraft looking aft, sees the
aircraft against the open doors and the hangar's dark inside.

The place is the apron, cracked and patched asphalt (common.asphalt(); Robert, 2026-12-09, #81),
from the hangar's doors out past the aircraft's nose, the mown field round it, the same low tree
line as the runway's at the field's edge (so the horizon holds as the apron gives way to the
runway on the move from E to F), and the hangar, inside and out. Its detail (#83) is the ground
equipment and the drain (ground_equipment.py, which also says where the asphalt is oiled), and the
grass along its edges and the hangar's foot (verge.py). The chocks at the main wheels stand on it at E
but are the aircraft's stand (stand.py, #117), which comes with the gear at D.

check.py holds the camera to INSIDE while the apron is shown: above the field, and either clear of
the hangar's shell or inside the hangar.
"""

import random

from mathutils import Vector

import aircraft
from . import common, ground_equipment, hangar, runway, verge

HALF_W = 45.0  # the apron's half width, across X: wider than the hangar
Y_FAR = 64.0  # its north edge, well past the aircraft's nose and camera E

FIELD = (Vector((-1500.0, -1500.0, 0.3)), Vector((1500.0, 2000.0, 600.0)))


def in_shell(p):
    """Whether p is within the hangar's outside, with a margin: its walls, roof and doors."""
    return (abs(p.x) < hangar.HALF_W + 1.0 and hangar.Y0 - 1.0 < p.y < hangar.Y1 + 2.0
            and p.z < hangar.arch(min(abs(p.x), hangar.HALF_W)) + 1.0)


def INSIDE(p):
    """Whether p is in the space the camera may be in: above the field, and either clear of the
    hangar or inside it."""
    if not all(FIELD[0][i] < p[i] < FIELD[1][i] for i in range(3)):
        return False
    return not in_shell(p) or hangar.INSIDE(p)


def verge_lines():
    """Where the grass grows up (verge.tufts()), each line with the grass on its left: along the apron's
    three open edges, along the hangar's side walls, and from its corners to the apron's."""
    w, y0, y1 = HALF_W + 0.05, hangar.Y1 + 0.5, Y_FAR + 0.05
    foot = hangar.HALF_W + 0.3
    return [((w, y1), (w, y0), 0.7), ((-w, y0), (-w, y1), 0.7), ((-w, y1), (w, y1), 0.7),
            ((foot, hangar.Y1 - 0.3), (foot, hangar.Y0), 0.8), ((-foot, hangar.Y0), (-foot, hangar.Y1 - 0.3), 0.8),
            ((w, y0 - 0.05), (foot + 0.4, y0 - 0.05), -0.5), ((-foot - 0.4, y0 - 0.05), (-w, y0 - 0.05), -0.5)]


def build(place):
    c = place.coll
    y0 = hangar.Y1 + 0.5  # from the hangar's floor, which runs out under the doors
    common.field('apron field', -HALF_W, y0, HALF_W, Y_FAR, c, common.grass('apron grass'))
    # Its top is 1 mm below the ground the tyres stand on, so it and the runway's, at 0, don't
    # coincide where the two cross-fade.
    common.adaptive(aircraft.box('apron asphalt', (2 * HALF_W, Y_FAR - y0, 0.2), (0, (y0 + Y_FAR) / 2, -0.101), c,
                                 common.asphalt('apron asphalt', (0.18, 0.175, 0.165),
                                                **ground_equipment.WEAR)))
    hangar.build(place)
    runway.trees(c, random.Random(33), 'apron tree line')
    ground_equipment.build(place)
    verge.tufts('apron verge', verge_lines(), c, verge.blades('apron verge grass'), random.Random(83))
