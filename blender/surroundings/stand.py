"""The aircraft's stand (#117): timber chocks ahead of and behind each main wheel, each pair roped
together outboard. They stood on the apron at E (#83) and came with it; Robert asked for them from D
(2026-12-11, #100), so they are a place of their own, the aircraft's and not the floor's. They come
with the main gear on the move into D, on its build group's schedule (aircraft.build_scene()),
stand whole on the workshop's floor at D and on the apron at E while the one gives way to the
other under them, and go with the apron on the move from E to F, before the aircraft rolls.

The aircraft stands at the origin in every place, so the chocks do too. Their feet are sunk into
the ground (SUNK), the wedges' faces carried on straight down, so they stand on the workshop's
concrete and on the apron's asphalt alike: either floor's relief reaches below 0, where the tyres
stand, the asphalt's by up to common.ASPHALT_DEPTH, and a foot at 0 would float on it.

A place for the camera to keep out of (check.camera_clear()) and for the aircraft to be clear of
(check.clear_of_aircraft()), like the others, but with no space of its own that the camera must be
in: INSIDE is None.
"""

import bmesh

from . import common

INSIDE = None
# Metres the chocks' feet go below 0, where the tyres stand: the apron's top is 1 mm below it
# (apron.build()), and its relief goes ASPHALT_DEPTH lower.
SUNK = 0.001 + common.ASPHALT_DEPTH
# The wedge, as (distance from under the axle, height) at the ground's top: its face just clear of
# the tyre, its back steeper. Below the top each face runs on straight to SUNK.
WEDGE = ((0.215, 0.0), (0.40, 0.185), (0.48, 0.185), (0.53, 0.0))


def materials():
    return {
        'chock': common.timber('stand chocks', (0.33, 0.28, 0.22), grain='X'),
        'rope': common.paint('stand rope', (0.52, 0.43, 0.29), rough=0.9),
    }


def wedge():
    """WEDGE with its feet sunk to SUNK along its faces' own slopes."""
    (d0, _), (d1, z1), (d2, z2), (d3, _) = WEDGE
    return ((d0 - SUNK * (d1 - d0) / z1, -SUNK), (d1, z1), (d2, z2), (d3 + SUNK * (d3 - d2) / z2, -SUNK))


def chocks(c, m):
    """Timber chocks ahead of and behind each main wheel, each pair roped together outboard."""
    from engines import layout  # it imports aircraft, which imports this package: read at call time
    x, y = layout.WHEELS
    half = layout.TYRE_W / 2 + 0.09
    out = []
    for side in (-1, 1):
        for end in (-1, 1):
            bm = bmesh.new()
            rows = [[bm.verts.new((side * x + dx, y + end * d, z)) for d, z in wedge()] for dx in (-half, half)]
            bm.faces.new(rows[0])
            bm.faces.new(list(reversed(rows[1])))
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((rows[0][i], rows[1][i], rows[1][j], rows[0][j]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            out.append(common._object('wheel chock', bm, c, m['chock']))
        rx = side * (x + half)
        rope = [(rx - side * 0.02, y + 0.45, 0.10), (rx + side * 0.05, y + 0.45, 0.04), (rx + side * 0.13, y + 0.3, 0.012),
                (rx + side * 0.07, y + 0.05, 0.012), (rx + side * 0.15, y - 0.2, 0.012), (rx + side * 0.06, y - 0.42, 0.03),
                (rx - side * 0.02, y - 0.45, 0.10)]
        out.append(common.pipe('chock rope', rope, 0.011, c, m['rope'], 6))
    return out


def build(place):
    chocks(place.coll, materials())
