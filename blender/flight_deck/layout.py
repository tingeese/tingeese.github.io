"""The flight deck's layout (#30): where its parts go, in the level airframe's frame (metres; nose
+Y, span X, up Z), so the components built in parallel fit together.

Set from the fuselage (aircraft.FUSELAGE, WINDSCREEN_SILL, frame_ys()) and from Robert's reference
photograph of NC8407's cockpit, taken from the centreline just behind the seats with a very wide
lens: camera C (EYE_C, LOOK_C, LENS_C) stands where that camera stood, and each part is placed
where the photograph shows it, by casting the ray through the part's place in the photograph from
camera C and taking the point at the part's distance (the wheels' from their size in it, the
others' from the plane they stand in). Positions in the photograph below are pixels in a
2000 x 1417 copy of it.
"""

from mathutils import Vector

import aircraft
from aircraft import FRAME_STEP, WINDSCREEN_HEAD, WINDSCREEN_SILL, frame_ys

# The floor's top: on the floor beam under the wheels (frame 2.75, its top at 1.492), with the
# plates on it. It is level from the bulkhead to under the panel, where the fuselage's bottom
# rises to meet it at about y 3.45; the cabin floor behind the bulkhead is lower, on its beams'
# tops (1.44), so there is a step down at the bulkhead.
FLOOR_Z = 1.50

# The bulkhead behind the seats: at the light frame a third of the way from frame 1.80 to frame
# 0.85, the first frame behind camera C's eye, so the seats and the eye are forward of it.
BULKHEAD_Y = frame_ys()[2] - FRAME_STEP / 3

# The instrument panel's face: an upright plane facing aft at PANEL_Y, PANEL_W across and PANEL_H
# high from PANEL_Z, its foot. That is the board's outline, x 620 to 1385 and y 640 to 870 in the
# photograph, a raised centre section and the lower shoulders either side within it. The lower
# row of fuel-pressure gauges sits on a lower section below the board, behind the left wheel, at
# v below 0. The panel is a quarter of a metre ahead of the wheels.
PANEL_Y = 2.98
PANEL_Z = 2.11
PANEL_W = 1.23
PANEL_H = 0.38


def PANEL_UV(u, v):  # noqa: N802  a constant's name, as the layout's others
    """A point on the panel's face: u from -1 at its port edge to 1 at its starboard edge, v from 0
    at its foot to 1 at its top."""
    return Vector((u * PANEL_W / 2, PANEL_Y, PANEL_Z + v * PANEL_H))


# The control wheels' centres, (±x, y, z): the starboard wheel's, the port wheel's mirrored. At x
# 755 and 1255, y 870 in the photograph, and 320 pixels across, which puts them 1.02 m ahead of
# the eye.
WHEEL_D = 0.42
WHEEL_C = Vector((0.33, 2.735, 2.19))

# The columns' floor bearings, (±x, y), as WHEEL_C: where the columns meet the floor at the foot
# of the photograph, x 735. The columns lean in a little to the wheels' hubs.
COLUMN_FOOT = (0.36, 2.72)

# The pedestal on the centreline: (y_front, y_back, width, top_z). From the panel's foot back to
# its aft face, which meets the floor at the foot of the photograph; the width is the switch box's,
# x 900 to 1110 in the photograph. Below the switch box the pedestal's body is narrower, about
# 0.10 m, in the photograph.
PEDESTAL = (PANEL_Y, 2.66, 0.26, PANEL_Z)

# The seats, port and starboard: (x, y_front, y_back, cushion_z, back_top_z), x being the seat's
# centre and cushion_z the cushion's top. Low seats: the cushions' front edges are at y 1340 to
# 1360 at the foot of the photograph, x 330 to 840 and 1180 to 1680, so SEAT_W across. Their backs
# are low enough to stay out of camera C's view, which is just behind and above them, and the deck
# is about a metre from the seat backs to the panel.
SEAT_W = 0.48
SEAT = [(-0.39, 2.41, 1.96, 1.83, 2.25), (0.39, 2.41, 1.96, 1.83, 2.25)]

# The rudder pedals: ((x pairs, port and starboard pilot), y, z), each pedal plate's centre. The
# plates are at x 670 to 730 and 825 to 925, y 1070 to 1240 in the photograph, straddling the port
# column, under the panel.
PEDALS = (((-0.48, -0.20), (0.20, 0.48)), 2.91, 1.67)

# The windscreen's sill on the centreline, (y, z): the top of the hood, where the front panes
# start, at y 630 in the photograph, about at the eye's height. The panes rise to the roof at
# WINDSCREEN_HEAD, at y 415 in the photograph. Both are the fuselage's (aircraft.py), which is
# shaped to them; the windscreen's corners are aircraft.WINDSCREEN_V aft of its centre post.
SILL = WINDSCREEN_SILL

# The side windows: (y of the rear post, z of the sill), the fuselage's (aircraft.SIDE_WINDOW).
# Their rear posts are at x 250 and 1750 in the photograph, and their sills at y 890.
SIDE_WINDOW = aircraft.SIDE_WINDOW

# The stabilizer's handwheel, its centre: overhead on the roof's centreline, hung below the roof
# glazing's centre member (aircraft.py), at x 1013, y 268 in the photograph. The photograph's roof
# is higher above the eye than this fuselage's, so the wheel is on the same line of sight but
# nearer; at 0.22 m across it looked half as large again as the photograph's, so it is 0.18 m,
# which matches the photograph's at C, laid over it.
CRANK_C = Vector((0.0, 2.69, 2.92))
CRANK_D = 0.18

# The compass, on the windscreen's centre post, at x 1007, y 485 in the photograph: hung on the
# post's inner face, its centre COMPASS_OFF aft of the post's line through the panes.
COMPASS_OFF = 0.10
COMPASS_C = Vector((0.0, WINDSCREEN_SILL[0] - (WINDSCREEN_SILL[0] - WINDSCREEN_HEAD[0]) * (2.78 - WINDSCREEN_SILL[1])
                    / (WINDSCREEN_HEAD[1] - WINDSCREEN_SILL[1]) - COMPASS_OFF, 2.78))

# The pen, its middle: on the port wall beside the pilot, just under the side window's sill, its
# forward end pushed in behind the window's rear post (SIDE_WINDOW): x 155 to 210, y 975 to 995 in
# the photograph.
PEN = Vector((-0.70, 2.40, 2.20))

# Camera C: on the centreline, just behind and above the seat backs, about where a seated pilot's
# head is, 1.0 m above the floor and 1.0 m behind the wheels, looking a little down at the panel
# (5.6 degrees below the airframe's level, as the photograph's horizon puts it), with the
# photograph's very wide lens: 104 degrees across.
EYE_C = Vector((0.0, 1.74, 2.50))
LOOK_C = Vector((0.0, 2.984, 2.378))
LENS_C = 14.0
