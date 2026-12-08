"""The three engines (#32): nine-cylinder Pratt & Whitney Wasp radials, the nose engine bare and
the wing engines in their ring cowls, with their exhaust collectors and pipes, in the engines
group: each slides down onto its mount at E.

For now the blockout's shapes: each engine a cylinder ahead of its mount face, the nose engine's
at full size (layout.WASP_R, Robert, 2026-12-08), drawn by a stand-in of the same shape.
"""

import bpy

import aircraft
from . import Unit
from .layout import BLOCKOUT_R, DEPTH, ENGINES, MOUNT_Y, WASP_R


def build(eng):
    out = []
    for name, (x, _, z) in ENGINES.items():
        e = bpy.data.objects.new(f'engine_{name}', None)  # the empty that slides, at the mount face
        e.location = (x, MOUNT_Y[name], z)
        eng.add(e, 'engine')
        unit = eng.units[name] = Unit(e)
        r = WASP_R if name == 'nose' else BLOCKOUT_R
        body = aircraft.cylinder(f'engine_{name}_cylinders', r, DEPTH, eng.detail, eng.mats['dark'], e)
        body.location = (0, DEPTH / 2, 0)
        unit.parts.append(eng.add(body, 'engine'))
        eng.standin(body, unit)
        out += [e, body]
    return out


def checks():
    return []
