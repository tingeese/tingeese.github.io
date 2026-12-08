"""The nose as an open engine bay (#32): the firewall, the nose engine's mount on it and what the
real bay carries, airframe, built at D, with the nose deck cut back to where the real one ends.

For now its placeholder (placeholders.nose()): the blockout has no bay, so nothing is built until
its task. The nose engine's mount is built with the others, by the nacelle (nacelle.py).
"""

from . import placeholders


def build(eng):
    return placeholders.nose(eng)


def checks():
    return []
