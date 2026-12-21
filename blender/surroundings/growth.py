"""What grows and lies along the runway (#84), as geometry: the mown grass of the field near its
edges, the long grass of the unmown margin, weeds in its cracks, and the stones and broken asphalt
along its crumbled edges.

The cameras at F and the takeoff are 35 to 60 m off, where a blade of grass is far narrower than a
pixel, so what counts is the clumps: their light and shade and their ragged outline over the asphalt.
Each is an instance of one of a few prototypes (scatter.instances()). Where they stand and their
colour are read from the ground's own materials (scatter.sample()), so they thicken where the painted
grass is long, stop where it is worn to the earth, and thin out to it further off, with no line
between the two. They cover only the ground seen from F, along the takeoff and on the return.
"""

import math

import bpy
import numpy as np

from . import common, scatter

Y = (-45.0, 185.0)  # along the runway: what is in view from F's arrival to the rest over the address, and a margin
FULL, NONE = 4.0, 15.0  # metres out from the asphalt: the mown grass thins from the first to nothing at the second
CLEAR = 0.6  # metres round the painted address kept clear of weeds and stones


# --- Prototypes ------------------------------------------------------------------------------------


def _mesh(name, verts, faces, up):
    """A mesh with a number for each vertex, 'up': 0 at a blade's foot and 1 at its tip."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.attributes.new('up', 'FLOAT', 'POINT').data.foreach_set('value', up)
    return me


def tuft(name, rng, count, radius, height, width, lean, heads=0.0):
    """A clump of count blades standing within radius of the origin, each height (lo, hi) long and
    width wide at its foot, bending outwards by lean. A share, heads, are stems with a seed head."""
    verts, faces, up = [], [], []
    for _ in range(count):
        a, r = rng.uniform(0, 2 * math.pi), radius * math.sqrt(rng.uniform())
        foot = np.array([r * math.cos(a), r * math.sin(a), -0.01])
        b = a + rng.normal(0, 0.9)  # the way it leans: mostly outwards
        out = np.array([math.cos(b), math.sin(b), 0.0])
        c = rng.uniform(0, 2 * math.pi)
        side = np.array([math.cos(c), math.sin(c), 0.0])
        h = rng.uniform(*height)
        bend = lean * rng.uniform(0.3, 1.4)
        stem = rng.uniform() < heads
        if stem:
            h, bend = h * 1.35, bend * 0.5
            shape = ((0.0, 0.25), (0.7, 0.2), (0.82, 1.1), (1.0, 0.15))
        else:
            shape = ((0.0, 1.0), (0.4, 0.9), (0.75, 0.6), (1.0, 0.05))
        base = len(verts)
        for t, w in shape:
            mid = foot + out * (h * bend * t * t) + np.array([0, 0, h * t * (1 - 0.35 * bend * t)])
            verts += [tuple(mid - side * width * w / 2), tuple(mid + side * width * w / 2)]
            up += [2.0 if stem and t > 0.8 else t] * 2  # 2 marks a seed head
        faces += [(base + i, base + i + 1, base + i + 3, base + i + 2) for i in (0, 2, 4)]
    return _mesh(name, verts, faces, up)


def stone(name, rng):
    """A broken lump about a unit across, flattened, its faces flat."""
    import bmesh
    bm = bmesh.new()
    for _ in range(14):
        v = rng.normal(size=3)
        v /= np.linalg.norm(v)
        bm.verts.new(v * (0.5, 0.4, 0.28) * rng.uniform(0.75, 1.0))
    hull = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({g for g in hull['geom_interior'] + hull['geom_unused']
                                    if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# --- Materials -------------------------------------------------------------------------------------


def _tone(n):
    """The instance's own colour, from scatter.instances()."""
    a = n.new('ShaderNodeAttribute')
    a.attribute_type, a.attribute_name = 'INSTANCER', 'tone'
    return a.outputs['Vector']


def blades(name):
    """Grass: the instance's tone, darker at the foot and paler at the tip, the seed heads straw; the
    sun shining through the blades as well as off them."""
    n = common.Nodes(name)
    a = n.new('ShaderNodeAttribute')
    a.attribute_name = 'up'
    up = a.outputs['Fac']
    own = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    lum = n.math('MULTIPLY', n.math('ADD', 0.55, n.math('MULTIPLY', n.clamp01(up), 0.75)),
                 n.math('ADD', 0.75, n.math('MULTIPLY', own, 0.5)))
    colour = n.vscale(_tone(n), lum)
    colour = n.mix(n.ramp(up, 1.2, 1.8), colour, common.lin((0.62, 0.57, 0.40)))
    bsdf = n.principled(colour, 0.6)
    bsdf.inputs['Specular IOR Level'].default_value = 0.3
    through = n.new('ShaderNodeBsdfTranslucent')
    n.link(colour, through.inputs['Color'])
    mix = n.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.4
    n.link(bsdf.outputs[0], mix.inputs[1])
    n.link(through.outputs[0], mix.inputs[2])
    return n.finish(mix)


def rubble(name):
    """Broken asphalt and the stones of its base: the instance's tone, mottled."""
    n = common.Nodes(name)
    mottle = n.noise(n.coords('Object'), 6.0, 3.0, 0.6)
    return n.finish(n.principled(n.vscale(_tone(n), n.math('ADD', 0.6, n.math('MULTIPLY', mottle, 0.8))), 0.9))


# --- Where they go ---------------------------------------------------------------------------------


def _spread(rng, x0, x1, per_m2):
    """Random points, (n, 2), over x0..x1 and Y, per_m2 to the square metre."""
    n = int((x1 - x0) * (Y[1] - Y[0]) * per_m2)
    return np.column_stack([rng.uniform(x0, x1, n), rng.uniform(*Y, n)])


def _turns(rng, n, tip=0.0):
    return np.column_stack([rng.normal(0, 1, n) * tip, rng.normal(0, 1, n) * tip, rng.uniform(0, 2 * math.pi, n)])


def build(coll, ground, asphalt, half, box, address, contacts, tracks, kerbs=()):
    """Adds the growth to coll. ground and asphalt are the field's and the runway's materials, half the
    runway's half width, box its asphalt's corner and size (scatter.sample()), address the painted
    address's (x0, y0, x1, y1), which is kept clear, contacts where the tyres at rest touch,
    tracks runway.TRACKS, where the wheels run, and kerbs the solid kerbs in the margin, each (x, y,
    its turn about Z from lying along Y, length, width), which the long grass grows round and not
    up through. Returns the objects."""
    rng = np.random.default_rng(84)
    out = []
    grass = blades('runway grass blades')
    luma = np.array([0.2126, 0.7152, 0.0722])

    def off_paint(p):
        x0, y0, x1, y1 = address
        return (p[:, 0] < x0 - CLEAR) | (p[:, 0] > x1 + CLEAR) | (p[:, 1] < y0 - CLEAR) | (p[:, 1] > y1 + CLEAR)

    def off_wheels(p):
        # check.clear_of_aircraft() does not see instances: the main wheels' path and the tailwheel's
        # are kept clear here, all along the takeoff.
        rolled = np.abs(np.abs(p[:, 0]) - tracks[0]) < 0.6
        for x, _ in contacts:
            rolled |= np.abs(p[:, 0] - x) < 0.4
        return ~rolled

    def off_kerbs(p):
        off = np.ones(len(p), dtype=bool)
        for x, y, turn, length, width in kerbs:
            dx, dy = p[:, 0] - x, p[:, 1] - y
            along = dy * math.cos(turn) - dx * math.sin(turn)
            across = dx * math.cos(turn) + dy * math.sin(turn)
            off &= (np.abs(along) > length / 2) | (np.abs(across) > width / 2)
        return off

    def tones(colour, n, gain):
        """The ground's colour at each, evened towards its own hue (the painted shade of single
        blades is the geometry's to give) and lifted by gain for the light the clump loses inside."""
        lum = (colour @ luma)[:, None]
        mean = lum.mean()
        return colour / np.maximum(lum, 1e-4) * (mean * 0.55 + lum * 0.45) * gain * rng.uniform(0.85, 1.15, (n, 1))

    # The field's grass, either side: mown, and thinning away from the runway.
    both = np.vstack([_spread(rng, -half - NONE, -half + 0.05, 18.0), _spread(rng, half - 0.05, half + NONE, 18.0)])
    at = scatter.sample(ground, ['margin', 'bare', 'ground colour'], both)
    away = np.abs(both[:, 0]) - half
    keep = rng.uniform(size=len(both)) < np.clip((NONE - away) / (NONE - FULL), 0, 1) * (1 - at['bare'])
    p, c = both[keep], at['ground colour'][keep]
    protos = [tuft(f'mown {i}', rng, 190, 0.26, (0.03, 0.08), 0.008, 0.7) for i in range(4)]
    n = len(p)
    out.append(scatter.instances('mown grass', protos, np.column_stack([p, np.full(n, -0.02)]), _turns(rng, n),
                                 rng.uniform(0.75, 1.3, n), rng.integers(0, len(protos), n), coll, grass, tones(c, n, 1.9)))

    # The margin's long grass, in tussocks, over the crumbled edge of the asphalt as well.
    both = np.vstack([_spread(rng, -half - 4.0, -half - 0.02, 22.0), _spread(rng, half + 0.02, half + 4.0, 22.0)])
    at = scatter.sample(ground, ['margin', 'bare', 'ground colour'], both)
    keep = rng.uniform(size=len(both)) < at['margin'] * (1 - 0.8 * at['bare'])
    p, c, m = both[keep], at['ground colour'][keep], at['margin'][keep]
    on = np.vstack([_spread(rng, -half, -half + 2.0, 40.0), _spread(rng, half - 2.0, half, 40.0)])
    ragged = scatter.sample(asphalt, ['ragged'], on, box)['ragged']
    on = on[rng.uniform(size=len(on)) < np.clip((0.22 - ragged) / 0.3, 0, 1)]
    beside = on.copy()  # its colour: the margin's, a metre out from the edge
    beside[:, 0] = np.sign(on[:, 0]) * (half + 0.8)
    c = np.vstack([c, scatter.sample(ground, ['ground colour'], beside)['ground colour']])
    z = np.concatenate([np.full(len(p), -0.02), np.full(len(on), -0.02)])
    size = np.concatenate([0.45 + 0.6 * m, rng.uniform(0.35, 0.75, len(on))])
    p = np.vstack([p, on])
    n = len(p)
    protos = [tuft(f'long {i}', rng, 90, 0.13, (0.14, 0.38), 0.008, 0.8, heads=0.14) for i in range(5)]
    turns, size, which, tone = _turns(rng, n), size * rng.uniform(0.7, 1.35, n), rng.integers(0, len(protos), n), tones(c, n, 1.7)
    # The tussocks rooted under a kerb go last, once every random number is drawn, so the rest of
    # the growth is the same with or without the kerbs.
    keep = off_kerbs(p)
    out.append(scatter.instances('long grass', protos, np.column_stack([p, z])[keep], turns[keep], size[keep], which[keep], coll,
                                 grass, tone[keep]))

    # Weeds in the cracks the asphalt's material grows them in, clear of the wheels and the paint.
    p = _spread(rng, -half + 0.3, half - 0.3, 260.0)
    p = p[off_paint(p) & off_wheels(p)]
    p = p[rng.uniform(size=len(p)) < scatter.sample(asphalt, ['weed'], p, box)['weed'] * 0.8]
    n = len(p)
    protos = [tuft(f'weed {i}', rng, 26, 0.035, (0.04, 0.13), 0.012, 1.1, heads=0.08) for i in range(4)]
    green, straw = np.array(common.lin((0.30, 0.38, 0.14))), np.array(common.lin((0.50, 0.48, 0.25)))
    t = rng.uniform(size=(n, 1)) ** 2
    out.append(scatter.instances('crack weeds', protos, np.column_stack([p, np.full(n, -0.012)]), _turns(rng, n),
                                 rng.uniform(0.5, 1.5, n), rng.integers(0, len(protos), n), coll, grass,
                                 green * (1 - t) + straw * t))

    # The edge's rubble: thickest where it is crumbling, a few lumps kicked further in.
    p = np.vstack([_spread(rng, -half - 0.6, -half + 3.5, 60.0), _spread(rng, half - 3.5, half + 0.6, 60.0)])
    p = p[off_paint(p)]
    ragged = scatter.sample(asphalt, ['ragged'], p, box)['ragged']
    p = p[rng.uniform(size=len(p)) < 0.8 * np.exp(-((ragged - 0.25) / 0.3) ** 2) + 0.02 * (ragged > 0)]
    n = len(p)
    size = 0.025 + 0.14 * rng.uniform(size=n) ** 4
    dark, pale = np.array(common.lin((0.22, 0.21, 0.20))), np.array(common.lin((0.38, 0.35, 0.30)))
    t = rng.uniform(size=(n, 1))
    protos = [stone(f'lump {i}', rng) for i in range(6)]
    out.append(scatter.instances('edge rubble', protos, np.column_stack([p, size * 0.1 - 0.012]), _turns(rng, n, 0.2), size,
                                 rng.integers(0, len(protos), n), coll, rubble('runway rubble'), dark * (1 - t) + pale * t))
    return out
