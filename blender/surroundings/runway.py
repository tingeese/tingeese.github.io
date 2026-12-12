"""The runway (#33), at F and the takeoff: an asphalt runway of the late 1920s, cracked, patched and
rutted along the wheel tracks (common.asphalt(); Robert, 2026-12-09, #81), in a mown grass field,
with grass, weeds and rubble as geometry along its edges (growth.py, #84), whitewashed kerbs to
mark them, and the tree line at the edge of the field (treeline.py). GET IN TOUCH! and, under it,
the address are painted across it 150 m down (aircraft.MESSAGE_Y), where the takeoff comes to rest.
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

import aircraft
from . import common, growth
from .treeline import trees  # the apron has the same ones, by this name

WIDTH = 30.0  # the runway's width
START, END = -200.0, 1200.0  # its ends along Y: behind camera F, and past the climb-out
TRACKS = (2.8, 1.1)  # the main wheels' tracks: half their spacing, and half the worn width
MARKER_OUT, MARKER_STEP, MARKER_Y = 1.9, 30.0, 10.0  # the kerbs that mark the edges: metres out from the edge, apart, and one's y
KERB = (2.4, 0.44, 0.24)  # each one's length, width and height above the ground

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


def kerb(name, coll, mat, sunk=0.04, around=10, rounding=5):
    """A kerb of KERB's size lying along Y on the origin, sunk into the ground by sunk: one closed
    solid, its top an arch from side to side, a little flatter than round, and each end closed by a
    quarter dome, so it is round from above and from the side."""
    length, width, height = KERB
    half, r, tall = length / 2, width / 2, height + sunk
    # Each section: (its place along Y, its share of the full section's size).
    turn = [math.pi / 2 * i / rounding for i in range(1, rounding + 1)]
    sections = [(-half + r * (1 - math.cos(t)), math.sin(t)) for t in turn]
    sections += [(-y, k) for y, k in reversed(sections)]
    bm = bmesh.new()
    rows = []
    for y, k in sections:
        row = []
        for j in range(around + 1):
            a = math.pi * j / around
            # A superellipse of power 2.5: the sides stand a little more upright than an ellipse's.
            x, z = (math.copysign(abs(f(a)) ** 0.8, f(a)) for f in (math.cos, math.sin))
            row.append(bm.verts.new((r * k * x, y, tall * k * z - sunk)))
        rows.append(row)
    for p, q in zip(rows, rows[1:]):
        for j in range(around):
            bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
        bm.faces.new((p[0], q[0], q[-1], p[-1]))  # the underside
    for row, y in ((rows[0], -half), (list(reversed(rows[-1])), half)):  # the two tips
        tip = bm.verts.new((0.0, y, -sunk))
        for j in range(around):
            bm.faces.new((tip, row[j + 1], row[j]))
        bm.faces.new((tip, row[0], row[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = common._object(name, bm, coll, mat)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=math.radians(50.0))  # its foot, where the underside meets the arch
    return o


def marker_places():
    """Where the kerbs lie: (x, y, the turn about Z in radians) of each. They are MARKER_STEP apart
    along both edges, as far as the growth goes, and none is level with the address."""
    rng = random.Random(84)
    out = []
    for side in (-1, 1):
        for k in range(math.ceil((growth.Y[0] - MARKER_Y) / MARKER_STEP), math.floor((growth.Y[1] - MARKER_Y) / MARKER_STEP) + 1):
            x = side * (WIDTH / 2 + MARKER_OUT + rng.uniform(-0.15, 0.15))
            y = MARKER_Y + k * MARKER_STEP + rng.uniform(-0.3, 0.3)
            out.append((x, y, rng.uniform(-0.075, 0.075)))  # laid by eye, a few degrees off the edge's line
    return out


def whitewash(name):
    """The kerbs' finish (#100): lime whitewash on concrete, years in the open. The coat lies thicker
    and thinner, brushed on over older coats, and is worn through to the grey concrete in patches,
    most on the top, where the rain and the sun reach it; rain has run grey streaks down the sides,
    and dirt has drifted into it; lichen spots the top; and low down, where the grass keeps it damp,
    it is splashed with soil and green with algae, to a ragged line. Matte, as lime is; the coat's
    edges and the concrete's grain are bumped."""
    n = common.Nodes(name)
    M, ramp, mix, lin = n.math, n.ramp, n.mix, common.lin
    p = n.coords('Object')  # world metres: each kerb is moved in its mesh (common.moved())
    _, _, z = n._xyz(p)
    seed = n.new('ShaderNodeObjectInfo').outputs['Random']
    sp = n.vadd(p, n.vscale(n._combine(seed, M('FRACT', M('MULTIPLY', seed, 7.31)), 0.0), 173.0))  # each kerb its own
    up = n.facing_up()

    # The concrete under the coat, mottled.
    grey = mix(n.fbm(sp, (1.5, 7.0), (1.0, 0.5)), lin((0.40, 0.39, 0.36)), lin((0.56, 0.55, 0.51)))
    # The coat: how thick it lies, at three sizes; where it is thinner than the weather has taken
    # (more on the top), the concrete shows, through a thin edge.
    coat = n.fbm(n.vadd(sp, (4.1, 2.7, 0.0)), (2.5, 9.0, 34.0), (1.0, 0.6, 0.35))
    worn = M('ADD', 0.40, M('MULTIPLY', up, 0.10))
    cover = ramp(coat, worn, M('ADD', worn, 0.07))
    lime = mix(n.fbm(sp, (0.8, 3.0), (1.0, 0.5)), lin((0.80, 0.79, 0.74)), lin((0.68, 0.67, 0.61)))
    colour = mix(cover, grey, lime)
    # Grey runs down the sides from the top, and dirt drifted over all.
    runs = M('MULTIPLY', n.streaks(p, KERB[2] - 0.01, 0.22), M('SUBTRACT', 1.0, up))
    colour = mix(M('MULTIPLY', runs, 0.45), colour, lin((0.36, 0.35, 0.32)))
    drift = ramp(n.fbm(n.vadd(sp, (8.3, 1.2, 0.0)), (0.7, 2.6), (1.0, 0.5)), 0.48, 0.72)
    colour = n.vscale(colour, M('SUBTRACT', 1.0, M('MULTIPLY', drift, 0.22)))
    # Lichen on the top: small dark spots, a few pale ones.
    spots = M('MULTIPLY', ramp(n.noise(n.vadd(sp, (2.3, 5.9, 0.0)), 22.0, 2.0, 0.5), 0.66, 0.70), up)
    colour = mix(M('MULTIPLY', spots, 0.7), colour, lin((0.27, 0.28, 0.22)))
    # The foot: soil splashed up and algae where it stays damp, to a ragged line 4 to 13 cm up.
    line = M('ADD', 0.04, M('MULTIPLY', n.noise(sp, 3.0, 3.0, 0.6), 0.12))
    foot = M('MULTIPLY', ramp(z, line, M('SUBTRACT', line, 0.06)), M('SUBTRACT', 1.0, M('MULTIPLY', up, 0.5)))
    mud = mix(ramp(n.noise(n.vadd(sp, (6.6, 3.3, 0.0)), 5.0, 3.0, 0.5), 0.4, 0.6), lin((0.24, 0.20, 0.13)), lin((0.22, 0.27, 0.12)))
    colour = mix(M('MULTIPLY', foot, 0.85), colour, mud)
    rough = M('ADD', 0.86, M('MULTIPLY', cover, 0.08))
    height = M('ADD', M('MULTIPLY', cover, 0.5), M('MULTIPLY', n.noise(sp, 70.0, 2.0, 0.5), 0.5))
    return n.finish(n.principled(colour, rough, n.bump(height, 0.25, 0.002)))


def markers(coll):
    """Kerbs along both edges, as fields of the late 1920s marked theirs: short lengths of concrete
    laid in the grass, rounded at both ends and whitewashed, weathered (whitewash()), with no words on
    them (Robert, 2026-12-11, #100; before that they were pairs of leant boards, whose open ends showed)."""
    white = whitewash('marker whitewash')
    return [common.moved([kerb('field marker', coll, white)], (x, y, 0.0), turn)[0] for x, y, turn in marker_places()]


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
                 (-w / 2, y - h / 2, w / 2, y + h / 2), common.contacts(), TRACKS,
                 [(*at, *KERB[:2]) for at in marker_places()])
    markers(c)
    trees(c, rng)
