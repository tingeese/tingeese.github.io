"""The wing engines' nacelles, their struts and the engine gauges on them, and all three engine
mounts (#32), airframe, built at D in the skin group.

For now its placeholder, the blockout's shapes (placeholders.nacelle()): a box for each wing
engine's nacelle and each mount an empty at its engine's mount face, which its task details.
"""

from . import placeholders


def build(eng):
    return placeholders.nacelle(eng)


def checks():
    return []
