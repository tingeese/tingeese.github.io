"""The engines' layout (#32): where the engines, their mounts, the nose's bay and the main wheels go,
in the level airframe's frame (metres; nose +Y, span X, up Z), so the parts built in parallel fit
together.

Set for now to the blockout's places (aircraft.build_aircraft() before #32), but the nose engine,
which is full size (Robert, 2026-12-08) at the blockout's centre height; the parts' tasks fit them
to the photographs of 5-ATs (plan, "Where things sit"). ENGINE_X, PROP_R and WHEEL_R stay in
aircraft.py, which the luggage bays, the cameras and the attitude use, and are imported from it here.
"""

from aircraft import ENGINE_X, FIRST_FRAME, PROP_R, WHEEL_R  # noqa: F401 (imported for the parts)

WASP_R = 0.655  # the Wasp's radius over its cylinder heads: about 1.31 m across
PROP_AHEAD = 0.85  # each propeller's hub ahead of its engine's mount face, along y (the blockout's)
DEPTH = 0.6  # the blockout engine's depth along y, from its mount face

# Each engine's mount face, along y: the back of the blockout's engine, where #31's exhaust
# staining starts (skin.materials.SOOT_AHEAD).
MOUNT_Y = {'nose': 4.35 - DEPTH / 2, 'left': 3.5 - DEPTH / 2, 'right': 3.5 - DEPTH / 2}

# Each engine's propeller hub centre, on its thrust line: the nose engine's at the blockout's
# centre height (1.95), the wing engines' under the wing at ENGINE_X.
ENGINES = {
    'nose': (0.0, MOUNT_Y['nose'] + PROP_AHEAD, 1.95),
    'left': (-ENGINE_X, MOUNT_Y['left'] + PROP_AHEAD, 2.30),
    'right': (ENGINE_X, MOUNT_Y['right'] + PROP_AHEAD, 2.30),
}
# The wing engines' radius in the blockout, which their placeholders keep until they are detailed.
BLOCKOUT_R = 0.66

# The nose bay's firewall: the foremost fuselage frame, behind the nose engine's mount.
FIREWALL_Y = FIRST_FRAME

# The main wheels' centres, (x, y), one each side at ±x: under the wing engines, at y 0, where the
# attitude pivots (aircraft.PITCH), so the tyres stand on z 0.
WHEELS = (abs(ENGINES['left'][0]), 0.0)
TYRE_W = 0.3  # the tyres' width
