"""The runway (#33), at F and the takeoff: a concrete runway of the late 1920s, cast in slabs with
tarred joints, worn dark along the wheel tracks, in a mown grass field, with a low tree line at
the edge of the field for the move from E to F, the only time the horizon is in view. The address
is painted across it 150 m down (aircraft.MESSAGE_Y), where the takeoff comes to rest.

Ford Airport in Dearborn had concrete runways from 1928 (Robert chose the era, 2026-12-09).
"""

import math
import os
import random

import bpy
from mathutils import Vector

import aircraft
from . import common

WIDTH = 30.0  # the runway's width
START, END = -200.0, 1200.0  # its ends along Y: behind camera F, and past the climb-out
SLAB = (7.5, 6.0, 0.025)  # the slabs, across and along, and the joints' width
TRACKS = (2.8, 1.1)  # the main wheels' tracks: half their spacing, and half the worn width

# The address, painted across the runway (Robert, 2026-12-09): its image (scripts/instrument-faces.mjs,
# 'address' in instruments.json) is laid flat, stretched along the runway by 1/sin of the angle
# down to it from the takeoff's resting camera (aircraft.stops_shots(), 22 m short of it and 30 m
# up), so its letters read in their own proportions from there.
REST_ANGLE = math.atan2(30.0, 22.0)
STRETCH = 1 / math.sin(REST_ANGLE)

# The space the camera may be in while the runway is shown: anywhere above the field.
INSIDE = (Vector((-1500.0, -1500.0, 0.3)), Vector((1500.0, 2000.0, 600.0)))


def address_plate():
    """The address's entry in instruments.json: its width and height in metres, in its own
    proportions."""
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'flight_deck', 'instruments.json')) as fh:
        return next(p for p in json.load(fh)['placards'] if p['id'] == 'address')


def address_image():
    """The address's colour image, with its alpha, from the faces folder (flight_deck.FACES, or
    PANEL_FACES). A full build needs it."""
    import flight_deck
    path = os.path.join(os.path.normpath(os.environ.get('PANEL_FACES') or flight_deck.FACES), 'address.png')
    if not os.path.exists(path):
        raise RuntimeError(f'no {path}: draw the runway address first (npm run faces)')
    return bpy.data.images.load(path, check_existing=True)


def paint_material():
    """White runway paint from the address's image: opaque where its alpha is, clear elsewhere,
    worn thin along the wheel tracks and flaked here and there, so the concrete shows through."""
    n = common.Nodes('runway paint')
    img = n.new('ShaderNodeTexImage')
    img.image = address_image()
    img.extension = 'CLIP'
    img.interpolation = 'Cubic'
    n.link(n.new('ShaderNodeTexCoord').outputs['UV'], img.inputs['Vector'])
    p = n.coords('Object')
    sep = n.new('ShaderNodeSeparateXYZ')
    n.link(p, sep.inputs[0])
    off, half = TRACKS
    d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('ABSOLUTE', sep.outputs['X']), off))
    track = n.math('SUBTRACT', 1.0, n.ramp(d, half * 0.2, half))
    flake = n.ramp(n.noise(n.coords('Object', 2.5), 1.0, 8, 0.7), 0.24, 0.32)  # small chips only
    worn = n.math('MULTIPLY', track, n.ramp(n.noise(n.coords('Object', 9.0), 1.0, 6, 0.6), 0.3, 0.7))
    cover = n.math('MULTIPLY', img.outputs['Alpha'], n.math('MULTIPLY', flake, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', worn, 0.5))))
    grime = n.noise(n.coords('Object', 0.5), 1.0, 5, 0.6)
    colour = n.mix(n.math('MULTIPLY', n.ramp(grime, 0.4, 0.8), 0.25), common.lin((0.88, 0.87, 0.83)), common.lin((0.60, 0.58, 0.54)))
    bsdf = n.principled(colour, 0.55)
    clear = n.new('ShaderNodeBsdfTransparent')
    mix = n.new('ShaderNodeMixShader')
    n.link(cover, mix.inputs['Fac'])
    n.link(clear.outputs[0], mix.inputs[1])
    n.link(bsdf.outputs[0], mix.inputs[2])
    return n.finish(mix)


def trees(coll, rng, name='tree line'):
    """A low tree line round the field, 800 to 1100 m out: canopies as rough ellipsoids, dark,
    seen only small and far off on the move from E to F. The apron has the same one, from the same
    rng's seed, under its own material, name."""
    leaf = common.paint(name, (0.13, 0.18, 0.09), rough=0.9)
    objs = []
    for i in range(320):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(800, 1100)
        c = Vector((r * math.sin(a), 300 + r * math.cos(a), 0))
        h = rng.uniform(9, 20)
        w = rng.uniform(8, 18)
        o = common.sphere('tree', c + Vector((0, 0, h * 0.55)), 1.0, coll, leaf)
        o.scale = (w, w * rng.uniform(0.7, 1.2), h * 0.6)
        objs.append(o)
    return objs


def build(place):
    rng = random.Random(33)
    c = place.coll
    common.quad('ground', [(-3000, -3000, -0.02), (3000, -3000, -0.02), (3000, 3000, -0.02), (-3000, 3000, -0.02)],
                c, common.grass('airfield grass'))
    length = END - START
    aircraft.box('runway concrete', (WIDTH, length, 0.25), (0, (START + END) / 2, -0.125), c,
                 common.concrete('runway concrete', (0.66, 0.65, 0.61), scale=1.0, stains=0.25,
                                 joints=SLAB, tracks=TRACKS))
    plate = address_plate()
    w, h = plate['w'], plate['h'] * STRETCH
    y = aircraft.MESSAGE_Y
    common.quad('message', [(-w / 2, y - h / 2, 0.003), (w / 2, y - h / 2, 0.003), (w / 2, y + h / 2, 0.003),
                            (-w / 2, y + h / 2, 0.003)], c, paint_material())
    trees(c, rng)
