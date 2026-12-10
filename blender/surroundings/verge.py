"""Grass and weeds as geometry (#83): tufts along lines, such as the apron's edges and the hangar's
foot, where the mowers don't reach. Seen on the moves either side of E, from a few metres to a few tens
of metres off, so a blade is two faces and a tuft about ten blades, all in one mesh.
"""

import math

import bpy
from mathutils import Vector

import aircraft
from . import common


def blades(name):
    """The blades' material: each tuft its own green, some dry, the blades paler to their tips."""
    n = common.Nodes(name)
    island = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    p = n.coords('Object')
    dry = n.ramp(n.math('ADD', n.math('MULTIPLY', n.noise(p, 0.6, 3.0, 0.6), 0.7), n.math('MULTIPLY', island, 0.4)), 0.45, 0.8)
    _, _, z = n._xyz(p)
    colour = n.mix(dry, common.lin((0.23, 0.32, 0.12)), common.lin((0.52, 0.49, 0.27)))
    colour = n.mix(n.math('MULTIPLY', n.ramp(z, 0.0, 0.35), 0.35), colour, common.lin((0.50, 0.53, 0.28)))
    b = n.principled(colour, 0.6)
    through = n.new('ShaderNodeBsdfTranslucent')
    n.link(colour, through.inputs['Color'])
    mix = n.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.3
    n.link(b.outputs[0], mix.inputs[1])
    n.link(through.outputs[0], mix.inputs[2])
    return n.finish(mix)


def tufts(name, lines, coll, mat, rng, per_metre=8.0, z=-0.025):
    """Tufts along lines [(a, b, width)], each (x, y) to (x, y), scattered over width metres to the left of
    the way from a to b, thicker in drifts. Returns the object."""
    verts, faces = [], []
    for a, b, width in lines:
        a, b = Vector((*a, 0)), Vector((*b, 0))
        along = (b - a).normalized()
        left = Vector((-along.y, along.x, 0))
        length = (b - a).length
        phase = rng.uniform(0, 100)
        for _ in range(int(length * per_metre)):
            s = rng.uniform(0, length)
            drift = 0.5 + 0.5 * math.sin(s * 0.9 + phase) * math.sin(s * 0.23 + 2 * phase)
            if rng.random() > 0.35 + 0.65 * drift:
                continue
            root = a + along * s + left * (width * rng.random() ** 1.5)
            tall = rng.uniform(0.07, 0.2) * (0.7 + 0.8 * drift) * (1.7 if rng.random() < 0.06 else 1.0)
            for _ in range(rng.randint(7, 12)):
                t = rng.uniform(0, 2 * math.pi)
                out = Vector((math.cos(t), math.sin(t), 0))
                side = Vector((-out.y, out.x, 0)) * rng.uniform(0.003, 0.007)
                h, lean = tall * rng.uniform(0.6, 1.15), rng.uniform(0.15, 0.7)
                foot = root + out * rng.uniform(0, 0.03) + Vector((0, 0, z))
                mid = foot + Vector((0, 0, h * 0.6)) + out * h * lean * 0.3
                tip = foot + Vector((0, 0, h)) + out * h * lean
                k = len(verts)
                verts += [foot - side, foot + side, mid + side * 0.8, mid - side * 0.8, tip]
                faces += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return aircraft.mesh_object(name, me, coll, mat)
