"""The smoke as the engines start (#116; plan, "Smoke as the engines start (#116)").

A radial engine coughs out a puff of oil smoke as it catches. Here each exhaust's end
(engines.exhausts()) puffs twice (PUFFS) in the frames between its engine's spin-up's start and E:
a puff appears at the pipe's end, swells and is carried aft, outboard and a little up, faster as the
propeller's slipstream grows with the engine's speed (spin.speed()), and thins to nothing by the
move's last frame. E's still is the first frame of E's loop and must be clean, so every puff is
hidden from E on, and the still, the loops and every later frame pay nothing for it.

Each puff is a small closed mesh with a volume and no surface: its density is a keyed amount,
times a soft falloff from the mesh's middle whose edge a drifting noise breaks up, so it billows,
in the mesh's own space, so the noise's features grow with the puff. Not a baked fluid: nothing to
cache, the same on every machine.

The puffs are in the haze's collection, 'effects', outside 'aircraft' (whose meshes are the
aircraft's extent) and left out of the lines layer, hung from the attitude empty, and shown only
after the lines are gone. Their timing comes from spin.py, so the per-engine offsets still only set
numbers; an offset that leaves an engine's smoke fewer than FRAMES frames before E fails the build
(window()). They are not motion blurred: only the blades and hubs are (spin.flags()).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from . import spin

# Frames an engine's smoke must have at least, from the frame after its spin-up starts to the
# move's last frame: fewer and the puffs flash rather than billow (Claude's call). With the spin-up offsets at 0
# there are 15 (134 to 148). This caps spin.OFFSETS (most_offset()).
FRAMES = 10
# The puffs from each exhaust's end: (frames after the engine's first smoke frame it starts, its
# share of the size and the amount). The second is the engine catching again (Claude's call).
PUFFS = ((0, 1.0), (3, 0.6))
PEAK = 2  # frames from a puff's first, where it is nothing, to its densest
# A puff's radius at its first frame and at the move's last, metres, by the kind of exhaust: a
# wing engine's single pipe and the nose engine's two outlets, which share its smoke. It is a
# radius, not a width: a wing engine's puff ends some 4 m across, a nose outlet's some 2.6 m.
# E looks at the engines from ahead, with the wing pipes' ends behind their cowlings: a first try
# at half these sizes (and two thirds of DENSITY) was hidden behind the engines from frame 138 on;
# at these the smoke billows out past the cowlings and reads (Claude's call, from frames of the
# move).
SIZE = {'wing': (0.2, 2.0), 'nose': (0.15, 1.3)}
GROW = 3.5  # frames: the puff reaches about two thirds of its last size in this many
# Metres a frame the smoke moves: the exhaust's own push, and the slipstream's at idle, times the
# engine's speed (a slipstream at idle of about 8 m/s).
GAS = 0.08
WASH = 0.3
# The way the smoke goes, besides along its pipe (in the airframe's frame): aft, carried by the
# slipstream, outboard of the pipe, so it spreads out beside the engine as E sees it, and a little
# up, being hot.
AFT, OUT, DOWN, ALONG = 1.0, 0.5, -0.15, 0.2
# Its density at its densest, per metre, for a puff of radius REF metres, thinning as the puff
# swells by (REF / radius) ** THIN, as the same smoke fills more air; and its colour, the pale
# blue-grey of a cold radial's oil smoke.
DENSITY = 14.0
REF = 0.3
THIN = 0.8
COLOUR = (0.78, 0.80, 0.84)
MESH = 1.4  # the mesh's radius, in the puff's radii: the noise reaches out past the falloff's edge
CLEAR = 0.5  # metres the camera keeps clear of a shown puff's mesh (camera_inside())


def window(first, last, offset=0):
    """The first and last frames an engine's smoke is shown, on the move from D to E whose first
    and last frames are first and last, its spin-up offset frames later than the others': from the
    frame after its spin-up starts to the move's last frame. Fails if that is fewer than FRAMES."""
    lo = math.floor(spin.spin_up_start(first, last, offset)) + 1
    assert last - lo + 1 >= FRAMES, \
        f'a spin-up offset of {offset} frames leaves the engine\'s smoke {last - lo + 1} frames before E, ' \
        f'fewer than {FRAMES}'
    return lo, last


def most_offset(first, last):
    """The largest spin-up offset that leaves an engine's smoke FRAMES frames."""
    offset = 0
    while True:
        try:
            window(first, last, offset + 1)
        except AssertionError:
            return offset
        offset += 1


def kind(name):
    return 'nose' if name == 'nose' else 'wing'


def drift(end, direction):
    """The unit vector a puff from the pipe's end at end, its gas leaving along direction, is
    carried along, in the airframe's frame."""
    out = Vector((math.copysign(1.0, end.x), 0, 0))
    return (Vector((0, -AFT, -DOWN)) + OUT * out + ALONG * direction).normalized()


def track(f0, hi, size, first, last, offset):
    """The puff that starts at f0 and is shown to hi: {frame: (distance from the pipe's end along
    its drift, radius, amount, thinning)}, its size share size and its engine's spin-up offset
    frames (the move from D to E's first and last frames first and last)."""
    out, dist = {}, 0.0
    r0, r1 = size
    for f in range(f0, hi + 1):
        if f > f0:
            dist += GAS + WASH * spin.speed(f, first, last, offset)
        age = f - f0
        r = r0 + (r1 - r0) * (1 - math.exp(-age / GROW)) / (1 - math.exp(-(hi - f0) / GROW))
        up = aircraft.smooth(age / PEAK)
        down = 1 - aircraft.smooth((f - f0 - PEAK) / max(1, hi - f0 - PEAK))
        out[f] = (dist, r, up * down, (REF / r) ** THIN)
    return out


def sphere(name):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=MESH)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def material(name, share):
    """A puff's volume: DENSITY times the keyed value nodes 'amount' and 'thin' times a soft
    falloff from the middle (in the mesh's space, where the puff's radius is 1), whose edge a 4D
    noise moves in and out, the noise churning through its fourth dimension with 'churn'."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    n = aircraft.Nodes(nt)

    def value(label, v):
        node = n.new('ShaderNodeValue')
        node.name = node.label = label
        node.outputs[0].default_value = v
        return node.outputs[0]

    amount, thin, churn = value('amount', 0.0), value('thin', 1.0), value('churn', 0.0)
    p = n.new('ShaderNodeTexCoord').outputs['Object']
    seed = n.math('MULTIPLY', n.new('ShaderNodeObjectInfo').outputs['Random'], 50.0)
    lump = n.new('ShaderNodeTexNoise', ((0, p), (1, n.math('ADD', churn, seed)), (2, 1.6), (3, 3.0), (4, 0.55)),
                 noise_dimensions='4D').outputs[0]
    length = n.new('ShaderNodeVectorMath', ((0, p),), operation='LENGTH').outputs['Value']
    edge = n.math('ADD', length, n.math('MULTIPLY', n.math('SUBTRACT', lump, 0.5), 0.9))
    fall = n.math('SUBTRACT', 1.0, n.ramp(edge, 0.25, 0.95))
    density = n.math('MULTIPLY', n.math('MULTIPLY', amount, thin), n.math('MULTIPLY', fall, DENSITY * share))
    vol = n.new('ShaderNodeVolumeScatter', ((0, (*COLOUR, 1.0)),))
    n.put(vol.inputs['Density'], density)
    n.put(n.new('ShaderNodeOutputMaterial').inputs['Volume'], vol.outputs[0])
    return mat


def build(parent, sc):
    """The puffs, PUFFS at each of engines.exhausts()'s ends, hung from parent (the attitude empty),
    in 'effects' (made by the haze, haze.build(), which leaves it out of the lines layer). Each is
    marked with its engine's name ('smoke'), its end's index ('end') and its puff's ('puff').
    Returns {engine name: [puffs]}."""
    from . import exhausts
    coll = bpy.data.collections['effects']
    out = {}
    for name, ends in exhausts().items():
        out[name] = []
        for k, (end, _) in enumerate(ends):
            side = '' if len(ends) == 1 else (' port' if end.x < 0 else ' starboard')
            for i, (_, share) in enumerate(PUFFS):
                label = f'smoke {name}{side} {i + 1}'
                o = bpy.data.objects.new(label, sphere(label))
                coll.objects.link(o)
                o.parent = parent
                o.matrix_basis = Matrix.Translation(end)
                o.data.materials.append(material(label, share))
                o['smoke'], o['end'], o['puff'] = name, k, i
                out[name].append(o)
    return out


def key(puffs, sc, de):
    """Keys each puff (build()) on the move from D to E (de): hidden until its start, then where it
    is, its size and its material's amount, thinning and churn on every frame to the move's last,
    and hidden from E's still on. Fails, before keying anything, if an engine's spin-up offset
    leaves its smoke too few frames (window())."""
    from . import exhausts
    first, last = de['first'], de['last']
    windows = {name: window(first, last, spin.OFFSETS[name]) for name in puffs}
    ends = exhausts()
    for name, objs in puffs.items():
        lo, hi = windows[name]
        offset = spin.OFFSETS[name]
        for o in objs:
            end, direction = ends[name][o['end']]
            delay, share = PUFFS[o['puff']]
            r0, r1 = SIZE[kind(name)]
            f0 = lo + delay
            way = drift(end, direction)
            aircraft.key_visible([o], 1, False)
            aircraft.key_visible([o], f0, True)
            aircraft.key_visible([o], hi + 1, False)
            nodes = o.data.materials[0].node_tree.nodes
            for f, (dist, r, amount, thin) in track(f0, hi, (r0 * share, r1 * share), first, last, offset).items():
                o.matrix_basis = Matrix.Translation(end + way * dist) @ Matrix.Scale(r, 4)
                o.keyframe_insert('location', frame=f)
                o.keyframe_insert('scale', frame=f)
                for label, v in (('amount', amount), ('thin', thin), ('churn', 0.12 * (f - f0))):
                    out = nodes[label].outputs[0]
                    out.default_value = v
                    out.keyframe_insert('default_value', frame=f)


def camera_inside(cam, puffs, frames):
    """The frames, of those given, on which the camera is within CLEAR of a puff's mesh while it is
    shown, as strings. Sets each frame where a puff is shown; leaves the scene at the frame it was."""
    sc = bpy.context.scene
    now = sc.frame_current
    objs = [o for os_ in puffs.values() for o in os_]
    out = []
    for f in frames:
        seen = [o for o in objs if aircraft.fcurves(o).find('hide_render').evaluate(f) < 0.5]
        if not seen:
            continue
        sc.frame_set(f)
        eye = cam.matrix_world.translation
        for o in seen:
            reach = MESH * max(o.matrix_world.to_scale()) + CLEAR
            if (o.matrix_world.translation - eye).length < reach:
                out.append(f'frame {f}: the camera is within {CLEAR} m of {o.name}')
    sc.frame_set(now)
    return out
