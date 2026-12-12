"""The runway (#33), at F and the takeoff: an asphalt runway of the late 1920s, cracked, patched and
rutted along the wheel tracks (common.asphalt(); Robert, 2026-12-09, #81), in a mown grass field,
with grass, weeds and rubble as geometry along its edges (growth.py, #84), marker boards, and the
tree line at the edge of the field (treeline.py). GET IN TOUCH! and, under it, the address are painted across it 150 m down
(aircraft.MESSAGE_Y), where the takeoff comes to rest.
"""

import math
import os
import random

import bpy
from mathutils import Vector

import aircraft
from . import common, growth
from .treeline import trees  # the apron has the same ones, by this name

WIDTH = 30.0  # the runway's width
START, END = -200.0, 1200.0  # its ends along Y: behind camera F, and past the climb-out
TRACKS = (2.8, 1.1)  # the main wheels' tracks: half their spacing, and half the worn width
MARKER_OUT, MARKER_STEP, MARKER_Y = 1.9, 30.0, 10.0  # the marker boards: metres out from the edge, apart, and one's y

# The address, painted across the runway (Robert, 2026-12-09), with GET IN TOUCH! above it (Robert,
# 2026-12-11, #100): the two lines are one image (scripts/instrument-faces.mjs, 'address' in
# instruments.json), laid flat with its middle at MESSAGE_Y and its top line the further down the
# runway, which is above from the camera. It is stretched along the runway by 1/sin of the angle
# down to it from the takeoff's resting camera (aircraft.stops_shots(), 22 m short of it and 30 m
# up), so its letters read in their own proportions from there.
REST_ANGLE = math.atan2(30.0, 22.0)
STRETCH = 1 / math.sin(REST_ANGLE)

# The space the camera may be in while the runway is shown: anywhere above the field.
INSIDE = (Vector((-1500.0, -1500.0, 0.3)), Vector((1500.0, 2000.0, 600.0)))


def address_plate():
    """The entry in instruments.json of the address and the words above it: their wording, and the
    width and height in metres of the two lines together, in their own proportions."""
    return common.plate('address')


def address_image():
    """The colour image of the address and the words above it, with its alpha, from the faces folder
    (flight_deck.FACES, or PANEL_FACES). A full build needs it."""
    import flight_deck
    path = os.path.join(os.path.normpath(os.environ.get('PANEL_FACES') or flight_deck.FACES), 'address.png')
    if not os.path.exists(path):
        raise RuntimeError(f'no {path}: draw the runway address first (npm run faces)')
    return bpy.data.images.load(path, check_existing=True)


def paint_material():
    """White runway paint from the address's image: opaque where its alpha is, clear elsewhere,
    worn thin along the wheel tracks and flaked here and there, so the asphalt shows through."""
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


def markers(coll):
    """Boards along both edges, as fields of the late 1920s marked theirs: two whitewashed planks
    leant together on the grass, weathered, with no words on them (Robert, 2026-12-10). They are
    MARKER_STEP apart, and stand so that none is level with the address."""
    white = common.timber('marker boards', (0.46, 0.40, 0.32), grain='Y', painted=(0.66, 0.65, 0.60))
    rng = random.Random(84)
    length, foot, height, thick = 2.4, 0.22, 0.24, 0.025
    out = []
    for side in (-1, 1):
        for k in range(math.ceil((growth.Y[0] - MARKER_Y) / MARKER_STEP), math.floor((growth.Y[1] - MARKER_Y) / MARKER_STEP) + 1):
            x = side * (WIDTH / 2 + MARKER_OUT + rng.uniform(-0.15, 0.15))
            y = MARKER_Y + k * MARKER_STEP + rng.uniform(-0.3, 0.3)
            skew = rng.uniform(-0.025, 0.025)
            along = Vector((-math.sin(skew), math.cos(skew), 0.0))
            across = Vector((along.y, -along.x, 0.0))
            planks = []
            for lean in (-1, 1):
                a = Vector((x, y, -0.04)) - along * (length / 2) + across * (lean * foot)
                up = Vector((0, 0, height + 0.04)) - across * (lean * foot)
                planks.append(common.sheet('marker plank', a, along * length, up, thick, coll, white))
            out.append(common.join('field marker', planks))
    return out


def build(place):
    rng = random.Random(33)
    c = place.coll
    ground = common.grass('airfield grass')
    common.field('ground', -WIDTH / 2, START, WIDTH / 2, END, c, ground)
    length = END - START
    asphalt = common.asphalt('runway asphalt', (0.17, 0.17, 0.16), tracks=TRACKS, aged=True)
    common.adaptive(aircraft.box('runway asphalt', (WIDTH, length, 0.25), (0, (START + END) / 2, -0.125), c, asphalt))
    plate = address_plate()
    w, h = plate['w'], plate['h'] * STRETCH
    y = aircraft.MESSAGE_Y
    common.quad('message', [(-w / 2, y - h / 2, 0.003), (w / 2, y - h / 2, 0.003), (w / 2, y + h / 2, 0.003),
                            (-w / 2, y + h / 2, 0.003)], c, paint_material())
    growth.build(c, ground, asphalt, WIDTH / 2, ((-WIDTH / 2, START, -0.25), (WIDTH, length, 0.25)),
                 (-w / 2, y - h / 2, w / 2, y + h / 2), common.contacts(), TRACKS)
    markers(c)
    trees(c, rng)
