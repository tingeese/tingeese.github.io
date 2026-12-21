"""The edge of the airfield (#84): a hedge with trees in it and a wood behind, all the way round, hazed
by the distance. It is in view for the first ten frames of the move from E to F, past the hangar,
while the apron is shown; the runway has the same one, so the horizon holds as the one gives way to
the other.

It fades into the haze, not by turning clear as the places' other materials do: half clear, its leaves
took a frame of the cross-fade from 68 s to about 350 s at 960 px.

It is instances of a few trees and lengths of hedge (scatter.instances()), each a trunk under a crown
of leaf-sized scraps gathered in boughs, which is as much as shows 350 m off and more.
"""

import math

import bpy
import numpy as np

from . import common, scatter

CENTRE, RADII = (0.0, 500.0), (620.0, 860.0)  # the hedge's ellipse, round the runway and the hangar
HAZE = 2600.0  # metres over which the air takes about two thirds of a colour


def crown(name, rng, width, height, foot, boughs, leaves):
    """A tree a crown width wide and height high, its leaves starting at foot, on a trunk (foot 0: a
    hedge, none): boughs, each a ball of leaves scraps of leaf on its outside."""
    verts, faces = [], []
    mid, deep = (height + foot) / 2, (height - foot) / 2
    for _ in range(boughs):
        d = rng.normal(size=3)
        d *= rng.uniform(0.35, 0.8) / np.linalg.norm(d)
        c = np.array([d[0] * width / 2, d[1] * width / 2, mid + d[2] * deep])
        r = min(width / 2, deep) * rng.uniform(0.3, 0.55)
        nrm = rng.normal(size=(leaves, 3))
        nrm /= np.linalg.norm(nrm, axis=1)[:, None]
        for q in nrm:
            at = c + q * r * rng.uniform(0.75, 1.08)
            a = np.cross(q + rng.normal(0, 0.5, 3), (0.3, 0.2, 1.0))
            a /= np.linalg.norm(a)
            b = np.cross(q, a)
            s = rng.uniform(0.3, 0.6)
            k = len(verts)
            verts += [tuple(at - a * s), tuple(at - b * s * 0.7), tuple(at + a * s), tuple(at + b * s * 0.7)]
            faces.append((k, k + 1, k + 2, k + 3))
    if foot:
        k, r = len(verts), height * 0.018
        for z in (-0.5, mid):
            verts += [(r * math.cos(i * math.pi / 3), r * math.sin(i * math.pi / 3), z) for i in range(6)]
        faces += [(k + i, k + (i + 1) % 6, k + 6 + (i + 1) % 6, k + 6 + i) for i in range(6)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    return me


def foliage(name):
    """Leaves in the instance's tone, each a little different, going to the sky's pale blue with their
    distance from the camera, and all the way to it as the place fades out ('shown')."""
    n = common.Nodes(name)
    a = n.new('ShaderNodeAttribute')
    a.attribute_type, a.attribute_name = 'INSTANCER', 'tone'
    own = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    bsdf = n.principled(n.vscale(a.outputs['Vector'], n.math('ADD', 0.65, n.math('MULTIPLY', own, 0.7))), 0.75)
    far = n.new('ShaderNodeCameraData').outputs['View Distance']
    air = n.new('ShaderNodeEmission')
    air.inputs['Color'].default_value = (*common.lin((0.66, 0.73, 0.80)), 1)
    mix = n.new('ShaderNodeMixShader')
    shown = n.new('ShaderNodeValue').outputs[0]
    shown.default_value = 1.0
    n.mark('shown', shown)
    clear_air = n.math('EXPONENT', n.math('DIVIDE', far, -HAZE))
    n.link(n.math('SUBTRACT', 1.0, n.math('MULTIPLY', clear_air, shown)), mix.inputs['Fac'])
    n.link(bsdf.outputs[0], mix.inputs[1])
    n.link(air.outputs[0], mix.inputs[2])
    return n.finish(mix)


def trees(coll, rng, name='tree line'):
    """Adds the tree line to coll, as one object, name, with a material of the same name. rng is a
    random.Random: the same seed gives the same trees, for the apron's and the runway's to agree."""
    r = np.random.default_rng(rng.randrange(2 ** 32))
    protos = [crown(f'{name} hedge {i}', r, 6.5, 2.8, 0.0, 26, 130) for i in range(3)]
    protos += [crown(f'{name} tree {i}', r, w, h, foot, 44, 170)
               for i, (w, h, foot) in enumerate(((11, 14, 2.5), (9, 16, 3), (13, 13, 2), (7, 11, 2), (10, 18, 4)))]
    around = math.pi * (3 * sum(RADII) - math.sqrt((3 * RADII[0] + RADII[1]) * (RADII[0] + 3 * RADII[1])))
    swell = [(k, r.uniform(0, 2 * math.pi), r.uniform(0.5, 1.0)) for k in (2, 3, 5, 9, 14, 23)]

    def wave(a, first):
        """A slow wander round the ring, about -1 to 1."""
        return sum(w * np.sin(k * a + ph + first) for k, ph, w in swell) / 2.5

    rows = []  # x, y, size, kind
    # The hedge, unbroken but for a few gates.
    a = np.arange(0, around, 2.4) / around * 2 * math.pi
    a = a[np.sin(a * 41 + 1.0) > -0.985]
    rows.append((a, 1.0 + r.normal(0, 0.003, len(a)), r.uniform(0.7, 1.35, len(a)), r.integers(0, 3, len(a))))
    # Trees grown up in it, in runs, and the wood behind, deep here and thin there.
    for count, depth, spread, want in ((600, 1.01, 0.008, -0.2), (3600, 1.08, 0.06, -0.6)):
        a = r.uniform(0, 2 * math.pi, count)
        a = a[wave(a, depth * 9) > want + r.normal(0, 0.35, count)]
        rows.append((a, depth + np.abs(r.normal(0, spread, len(a))), r.uniform(0.6, 1.25, len(a)) * (1 + 0.15 * wave(a, 2.0)),
                     r.integers(3, len(protos), len(a))))
    a, out, size, kind = (np.concatenate(c) for c in zip(*rows))
    x, y = CENTRE[0] + RADII[0] * out * np.sin(a), CENTRE[1] + RADII[1] * out * np.cos(a)
    n = len(a)
    green, olive = np.array(common.lin((0.20, 0.27, 0.12))), np.array(common.lin((0.34, 0.36, 0.17)))
    t = r.uniform(size=(n, 1))
    turns = np.column_stack([np.zeros(n), np.zeros(n), r.uniform(0, 2 * math.pi, n)])
    return [scatter.instances(name, protos, np.column_stack([x, y, np.zeros(n) - 0.1]), turns, size, kind, coll,
                              foliage(name), green * (1 - t) + olive * t)]
