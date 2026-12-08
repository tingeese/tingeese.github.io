"""The three engines (#32): nine-cylinder Pratt & Whitney Wasp radials, the nose engine bare and
the wing engines in their ring cowls, with their exhaust collectors and pipes, in the engines
group: each slides down onto its mount at E.

For now its placeholder, the blockout's shapes (placeholders.radial()): each engine a cylinder
ahead of its mount face, the nose engine's at full size, drawn by a stand-in of the same shape.
"""

from . import placeholders


def build(eng):
    return placeholders.radial(eng)


def checks():
    return []
