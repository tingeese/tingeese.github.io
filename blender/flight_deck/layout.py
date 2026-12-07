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
from aircraft import (CORNER_Y, CORNER_Z, FRAME_INSET, FRAME_STEP, HEADER_BEAM, HEADER_DEPTH, LEDGE, LEDGE_FRONT,
                      POST, POST_FOOT, POSTS, SKIN_THICK, SPINE as _SPINE, WINDSCREEN_HEAD, WINDSCREEN_SILL, arch_y,
                      frame_ys, roof_z, spine_line, wall_x, windscreen_inwards, windscreen_line)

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

# The windscreen's sill on the centreline, (y, z): the foot of the centre post, where the nose
# deck meets the panes, about at the eye's height. The centre post rises nearly upright to the
# header at WINDSCREEN_HEAD. Both are the fuselage's (aircraft.py), which is shaped to them; the
# panes run back in a deep V from the centre post to the corner posts (CORNER_POST), and outboard
# of them the nose deck runs back along the walls at the panes' foot, over the panel's ends.
SILL = WINDSCREEN_SILL

# The side windows: (y of their forward edge, at the corner posts' aft face, z of their sill).
# Aft of the corner posts they run back out of camera C's view to aircraft.SIDE_WINDOW[0].
SIDE_WINDOW = (POSTS[0], aircraft.SIDE_WINDOW[1])

# The left (port) corner post: its centre line, from its foot below the sill ledge, where the
# photograph's is bolted (x 178, y 612 in a 1280 x 888 copy of the photograph cropped to camera C's
# frame), to the header's underside (x 151, y 240), upright on the wall; and its section, (along
# the fuselage, inwards). The starboard post is its mirror.
CORNER_POST = (Vector((-(wall_x(CORNER_Y, POST_FOOT) - FRAME_INSET - POST[1] / 2), CORNER_Y, POST_FOOT)),
               Vector((-(wall_x(CORNER_Y, CORNER_Z[1]) - FRAME_INSET - POST[1] / 2), CORNER_Y, CORNER_Z[1])),
               POST)

# The header beam, on the centreline: (y of its aft face, z of its underside, its depth up the
# panes). From there it runs out and back in a V along the panes' head to the corner posts' tops
# (CORNER_POST[1]); in the photograph its underside is at y 260 on the centreline and y 244 at the
# corner posts.
_head, (_, _centre_in) = windscreen_line('head')(0), windscreen_inwards()
HEADER = (_head.y + _centre_in.y * (FRAME_INSET + HEADER_BEAM), _head.z + _centre_in.z * FRAME_INSET, HEADER_DEPTH)

# The roof's centre spine: (start, end), its underside on the centreline, from the header's aft
# face aft along the roof to the arch, where the hatch begins; and its width across. The pull ring
# hangs from it just behind the header, and its cable runs aft under it to HATCH_LATCH.
SPINE = (spine_line()[0], spine_line()[2], _SPINE[0])

# Where the pull ring's cable ends: the hatch's latch, under the spine just forward of the arch,
# whose face towards the seats carries the hatch's placards.
_y = arch_y(0) + 0.03
HATCH_LATCH = Vector((0.0, _y, roof_z(0, _y) - FRAME_INSET - _SPINE[1]))

# The sill ledge along each wall: (z of its top, (x, y) of its inboard edge at the left corner
# post). It runs from the side window's aft end forward past the corner post to LEDGE_FRONT, beside
# the panel, LEDGE[1] wide inboard from the wall.
SILL_LEDGE = (aircraft.SIDE_WINDOW[1],
              (-(wall_x(CORNER_Y, aircraft.SIDE_WINDOW[1]) - FRAME_INSET - LEDGE[1]), CORNER_Y))

# What the panel's hood cheeks must meet, on the port side (starboard is the mirror): the wall's
# inner surface along the top of the side, where the nose deck meets it, and along the sill
# ledge's top, from the windscreen's sill aft to the wheels' plane, as points (x, y, z) at the same
# ys; and the sill ledge's front end, the point of its top at the wall's inner surface.
_cheek_ys = (WINDSCREEN_SILL[0], 3.30, 3.15, PANEL_Y, 2.85, WHEEL_C.y)


def _inner(y, z):
    return Vector((-(wall_x(y, z) - aircraft.INSIDE_DRAWN - SKIN_THICK), y, z))


def _top_of_side(y):
    pts, at = aircraft.fuselage_section(y)
    return pts[at['head starboard']][1]


CHEEK = ([_inner(y, _top_of_side(y)) for y in _cheek_ys],
         [_inner(y, aircraft.SIDE_WINDOW[1]) for y in _cheek_ys],
         _inner(LEDGE_FRONT, aircraft.SIDE_WINDOW[1]))

# The stabilizer's handwheel, its centre, where the overhead crank was before Robert's review of
# the stills (2026-12-07): read by overhead.py until it moves the crank to the bulkhead over the
# entrance (plan, "The flight deck (#30)"), which brings a constant of its own.
CRANK_C = Vector((0.0, 2.69, 2.92))
CRANK_D = 0.18

# The compass, on the windscreen's centre post, at x 640, y 298 in the 1280 x 888 copy of the
# photograph: hung on the post's aft face, its centre COMPASS_OFF aft of it, where the housing
# clears the panes closing in on the post.
COMPASS_OFF = 0.08
_z = 2.80
_post = windscreen_line('foot')(0).lerp(windscreen_line('head')(0),
                                       (_z - WINDSCREEN_SILL[1]) / (WINDSCREEN_HEAD[1] - WINDSCREEN_SILL[1]))
COMPASS_C = Vector((0.0, _post.y + _centre_in.y * (FRAME_INSET + POST[1] + COMPASS_OFF), _z))

# The pen, its middle: on the port wall beside the pilot, just under the side window's sill, its
# forward end pushed in behind the side window's forward post, the corner post (SIDE_WINDOW): x 155
# to 210, y 975 to 995 in the photograph.
PEN = Vector((-0.70, 2.40, 2.20))

# Camera C: on the centreline, just behind and above the seat backs, about where a seated pilot's
# head is, 1.0 m above the floor and 1.0 m behind the wheels, looking a little down at the panel
# (5.6 degrees below the airframe's level, as the photograph's horizon puts it), with the
# photograph's very wide lens: 104 degrees across.
EYE_C = Vector((0.0, 1.74, 2.50))
LOOK_C = Vector((0.0, 2.984, 2.378))
LENS_C = 14.0
