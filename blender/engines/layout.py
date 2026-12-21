"""The engines' layout (#32): where the engines, their mounts, the nose's bay and the main wheels
go, in the level airframe's frame (metres; nose +Y, span X, up Z), so the parts built in parallel
fit together.

Most places are the blockout's (aircraft.build_aircraft() before #32). The nose engine's mount, its
centre height and PROP_AHEAD are set here: the nose engine is full size (Robert, 2026-12-08) at the
blockout's centre height, and the wing engines are fitted to the photographs of 5-ATs (plan, "Where
things sit"; Claude, 2026-12-08): NC9645's side view and the City of Reno's three-quarter view put
their mount faces about under the wing's leading edge, the heads some 0.3 m below the wing, the
front struts nearly upright. ENGINE_X, PROP_R, WHEEL_R and WHEEL_Y stay in aircraft.py, which the
luggage bays, the cameras and the attitude use, and are imported from it here.
"""

# Imported for the parts to take from here:
from aircraft import ENGINE_X, FIRST_FRAME, PROP_R, WHEEL_R, WHEEL_Y  # noqa: F401

WASP_R = 0.655  # the Wasp's radius over its cylinder heads: about 1.31 m across
PROP_AHEAD = 0.85  # each propeller's hub ahead of its engine's mount face, along y (the blockout's)
DEPTH = 0.6  # the blockout engine's depth along y, from its mount face

# Each engine's mount face, along y: the nose engine's the back of the blockout's; the wing engines'
# WING_MOUNT_Y, 0.05 m ahead of the wing's leading edge (aircraft.WING_LE, 2.10), 1.05 m aft of the
# blockout's (Claude, 2026-12-08), so the engine, which comes down ahead of it and then moves aft
# onto it at E (aircraft.slide()), passes clear of the wing.
WING_MOUNT_Y = 2.15
MOUNT_Y = {'nose': 4.35 - DEPTH / 2, 'left': WING_MOUNT_Y, 'right': WING_MOUNT_Y}

# Each engine's propeller hub centre, on its thrust line: the nose engine's at the blockout's centre
# height (1.95), the wing engines' under the wing at ENGINE_X, WING_Z high: 0.2 m lower than the
# blockout's (Claude, 2026-12-08), the cylinder heads about 0.3 m under the wing as in the
# photographs.
WING_Z = 2.10
ENGINES = {
    'nose': (0.0, MOUNT_Y['nose'] + PROP_AHEAD, 1.95),
    'left': (-ENGINE_X, MOUNT_Y['left'] + PROP_AHEAD, WING_Z),
    'right': (ENGINE_X, MOUNT_Y['right'] + PROP_AHEAD, WING_Z),
}
# The wing engines' radius in the blockout, which their placeholders keep until they are detailed.
BLOCKOUT_R = 0.66

# The nose bay's firewall: the foremost fuselage frame, behind the nose engine's mount.
FIREWALL_Y = FIRST_FRAME

# The main wheels' centres, (x, y), one each side at ±x, WHEEL_R high, so the tyres stand on z 0:
# under the wing engines, a little outboard of the shock struts, which come down beside them
# (N9637's front view), and at WHEEL_Y, about under the mount faces (NC9645's side view), where the
# attitude pivots (aircraft.PITCH).
WHEELS = (abs(ENGINES['left'][0]) + 0.12, WHEEL_Y)
TYRE_W = 0.21  # the tyres' width: 36 x 8 in
