"""The two-blade metal propellers and their hubs (#32), in the engines group, each turning on its
engine's thrust line.

For now its placeholder, the blockout's shapes (placeholders.propeller()): a flat bar for the
blades and a cylinder for the hub, on an empty that turns (Unit.prop), each drawn by a stand-in.
"""

from . import placeholders


def build(eng):
    return placeholders.propeller(eng)


def checks():
    return []
