"""The heat haze behind the running engines (#115; plan, "Heat haze (#115)").

Cycles cannot bend a ray inside a volume, so the haze is a closed shell behind each engine: a sock
that runs straight aft, as the slipstream carries the hot air whichever way a pipe points, widening
aft, that bends each camera ray once where it enters it, by a noise that streams aft (sources()). A
wing engine's starts on its thrust line, round the whole engine: its cooling air leaves the ring cowl
hot all round, and its exhaust pipe's end (engines.exhausts()) lies inside it, so from E, which looks
at the engines from ahead, the haze shows round each cowling and not only behind it. The nose
engine's two start at its side outlets, since the fuselage fills the space behind its cowling. Its
back faces are clear, and it is seen by camera rays alone, so it casts no shadow, nothing else sees
it, and a ray that has been bent passes through every other shell. The bend is set on the shell's
front face as a normal: the view direction, tilted sideways by the noise, so a ray meets it square
on where the noise is still and goes straight through. The tilt is scaled by how far the ray travels
through the sock, which is nothing where it grazes the sock's outline, so the shell has no rim, and
most looking along it; by how far along the sock it enters, so the haze is strongest just behind its
start and fading over its last third; by the engine's speed; and by the view (VIEWS), since the
same bend moves a far background more than a near one, and hardly moves what is inside the sock or
just behind it, such as the gear and the wing. The noise is sampled where the ray passes, projected
across the view, so a ray sees one pattern whatever part of the shell it enters by, and its
features are larger from far off (GRAIN).

The noise repeats over each 24-frame loop: two layers, each drifting aft DRIFT and boiling (BOIL)
over half a loop, fading in and out by turns and starting again from a fresh pattern while faded
out, read at a clock that rises 1 every 24 frames. Each engine's clock starts with its spin-up,
rising with its speed (spin.speed()); in a loop it is the stop's still's plus a 24th a frame, as the
blades' turn is (spin.loop_angles()), so a loop's first frame is its still and its last leads into
its first.

The shells are in a collection of their own, 'effects', outside 'aircraft' (whose meshes are the
aircraft's extent, for the cameras, the safe boxes and the surroundings' clearance) and left out
of the lines layer, hung from the attitude empty, so they follow the aircraft in the takeoff. Each
is hidden until its engine starts to turn, after the lines are gone.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from . import spin

# How strong the haze is: the bend, in radians, of a ray the noise tilts most, at E. The hangar
# floor's edge beside the engines, some 30 m behind them, breaks into ripples a few pixels high in
# a 640 px frame that change from frame to frame, which reads in the playing loop; the cowlings,
# struts and wing, inside or just behind the socks, stay straight. Twice this tore the floor's edge
# in the still; half of it was hard to see in the loop. Claude's call, from test loops (#115):
# Robert asked for one reasonable strength, to change in a later issue if it does not have the
# effect he wants.
STRENGTH = 0.02
# The bend at each resting view, as a share of STRENGTH: the background behind the engines is some
# 30 m behind them at E and the camera 16 m from them, while at F the asphalt is two or three metres
# below them and the camera 45 m above, so F needs a far larger bend for a shimmer as plain. What
# shows it at F is the asphalt's cracks and the edge of the fuselage's shadow, which ripple a few
# pixels at 640 px. The noise's features (GRAIN, metres across) are larger at F, some 12 px at
# 640 px, so a ripple stays a ripple: twice this bend, or F's features at E's size, tore the
# shadow's edge into islands in the takeoff, where the climb carries the shadow under a sock (#115).
VIEWS = {'engines': 1.0, 'complete': 50.0}
GRAIN = {'engines': 0.2, 'complete': 0.8}
# On the move from E to F both stay E's until this share of the move, and then ease to F's: lower
# down, from the side, the port wing's sock lies in front of the fuselage, two metres behind it,
# and F's bend tore the fuselage's lower edge (#115). The return keeps F's. In the takeoff the bend
# falls as the aircraft climbs, by GROUND / (GROUND + its height): GROUND is about how far below
# the socks the asphalt is at F, so the ground's shimmer stays about the same as it falls away.
RAMP_FROM = 0.6
GROUND = 2.5
IOR = 1.5  # the front face's index; the bend is the tilt times (1 - 1 / IOR), nearly, for F's bends too
DRIFT = 1.2  # metres each layer of the noise drifts aft over its life, half a loop
BOIL = 0.5  # metres the noise moves through its fourth dimension over a life: it boils, seen from ahead
LOOP = 24  # frames: the clock rises 1 in this many, the loops' length
# Each sock: its radius at its start and at its tail, its length aft of the start, how far its
# rounded nose reaches ahead of the start, and the share of STRENGTH it has. A wing engine's starts
# at its mount face, a little wider than its ring cowl and clear of the wing above, and reaches
# well past the wing's trailing edge, which is what F sees; the nose engine's heat is split between
# its two outlets, and its socks end at the trailing edge, under the wing from above: past it they
# lay beside the fuselage and bent its outline at F's strength (#115).
WING = (0.9, 1.25, 9.0, 0.5, 1.0)
NOSE = (0.35, 0.7, 4.0, 0.3, 0.8)
TAIL = 1.2  # metres the sock's rounded tail reaches past its length
PATH = 0.9  # a path through the sock of 2 PATH metres has the shimmer of 1; it grows as its root, to MOST
MOST = 2.0


def radius(s, sock):
    """The sock's radius at s metres aft of the exhaust's end (negative ahead of it); 0 outside it."""
    r0, r1, length, nose, _ = sock
    if s < -nose or s > length + TAIL:
        return 0.0
    if s < 0:
        return r0 * math.sqrt(max(0.0, 1 - (s / nose) ** 2))
    if s > length:
        return r1 * math.sqrt(max(0.0, 1 - ((s - length) / TAIL) ** 2))
    return r0 + (r1 - r0) * s / length


def profile(sock):
    """(s, r) from the nose's tip to the tail's, excluding both."""
    r0, r1, length, nose, _ = sock
    ss = [-nose * math.cos(math.pi / 2 * i / 8) for i in range(1, 9)]
    ss += [length * i / 48 for i in range(1, 48)]
    ss += [length + TAIL * math.sin(math.pi / 2 * i / 8) for i in range(8)]
    return [(s, radius(s, sock)) for s in ss]


def shell_mesh(name, sock, around=64):
    """The sock round its local Y, its exhaust's end at the origin, running aft along -Y."""
    _, _, length, nose, _ = sock
    bm = bmesh.new()
    tip = bm.verts.new((0, nose, 0))
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / around), -s, r * math.sin(2 * math.pi * k / around)))
              for k in range(around)] for s, r in profile(sock)]
    end = bm.verts.new((0, -(length + TAIL), 0))
    for k in range(around):
        j = (k + 1) % around
        bm.faces.new((tip, rings[0][j], rings[0][k]))
        bm.faces.new((end, rings[-1][k], rings[-1][j]))
    for a, b in zip(rings, rings[1:]):
        for k in range(around):
            j = (k + 1) % around
            bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def sources():
    """Where each engine's shells start, in the level airframe's frame, the engine at rest on its
    mount: {name: [(start, label, sock)]}. Each runs straight aft (the airframe's -Y) from there."""
    from . import exhausts
    from .layout import ENGINES, MOUNT_Y
    out = {}
    for name, ends in exhausts().items():
        if name == 'nose':
            out[name] = [(end.copy(), f'{name} {"port" if end.x < 0 else "starboard"}', NOSE) for end, _ in ends]
        else:
            x, _, z = ENGINES[name]
            out[name] = [(Vector((x, MOUNT_Y[name], z)), name, WING)]
    return out


class Nodes(aircraft.Nodes):
    """aircraft.Nodes with vector maths."""

    def vec(self, op, a, b=None, scale=None):
        node = self.new('ShaderNodeVectorMath', operation=op)
        self.put(node.inputs[0], a)
        if b is not None:
            self.put(node.inputs[1], b)
        if scale is not None:
            self.put(node.inputs['Scale'], scale)
        return node.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH') else 'Vector']

    def split(self, v):
        return self.new('ShaderNodeSeparateXYZ', ((0, v),)).outputs[:3]

    def value(self, name, v):
        node = self.new('ShaderNodeValue')
        node.name = node.label = name
        node.outputs[0].default_value = v
        return node.outputs[0]

    def transform(self, v, a, b):
        return self.new('ShaderNodeVectorTransform', ((0, v),), vector_type='VECTOR', convert_from=a,
                        convert_to=b).outputs[0]


def material(name, sock):
    """The shell's material: its front faces refract by the noise's tilt, its back faces are clear.
    Its value nodes 'clock', 'strength' (the engine's speed), 'view' (VIEWS) and 'grain' (GRAIN) are
    keyed by key()."""
    _, _, length, _, share = sock
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    n = Nodes(nt)
    clock, strength, view = n.value('clock', 0.0), n.value('strength', 0.0), n.value('view', 1.0)
    grain = n.value('grain', GRAIN['engines'])
    geo = n.new('ShaderNodeNewGeometry')
    seen = geo.outputs['Incoming']
    # In the shell's own space, its axis Y: the ray's direction d and where it enters, p.
    d = n.vec('NORMALIZE', n.vec('SCALE', n.transform(seen, 'WORLD', 'OBJECT'), scale=-1.0))
    p = n.new('ShaderNodeTexCoord').outputs['Object']
    px, py, pz = n.split(p)
    dx, dy, dz = n.split(d)
    # The ray's path through the sock, taken as a cylinder of the radius where it enters: twice the
    # entry point's distance from the axis, along the ray, over the ray's share across the axis,
    # squared. Nothing where it grazes the outline; long looking along the sock.
    across = n.math('ABSOLUTE', n.math('ADD', n.math('MULTIPLY', px, dx), n.math('MULTIPLY', pz, dz)))
    square = n.math('MAXIMUM', n.math('ADD', n.math('MULTIPLY', dx, dx), n.math('MULTIPLY', dz, dz)), 1e-4)
    path = n.math('DIVIDE', n.math('MULTIPLY', across, 2.0), square)
    deep = n.math('MINIMUM', n.math('SQRT', n.math('DIVIDE', path, 2 * PATH)), MOST)
    aft = n.math('MULTIPLY', py, -1.0)
    # Strong from just behind its start to two thirds of its length, well past the wing's trailing
    # edge, which is what F sees of a wing engine's, then gone by the tail's end.
    along = n.math('MULTIPLY', n.ramp(aft, -0.3, 0.6),
                   n.math('SUBTRACT', 1.0, n.ramp(aft, 0.65 * length, length + TAIL)))
    # Where the ray passes, across the view (the same for every point of the ray), and the sock's
    # axis across the view, for the drift.
    q = n.vec('SUBTRACT', p, n.vec('SCALE', d, scale=n.vec('DOT_PRODUCT', p, d)))
    ahead = n.vec('SUBTRACT', (0.0, 1.0, 0.0), n.vec('SCALE', d, scale=dy))
    rand = n.math('MULTIPLY', n.new('ShaderNodeObjectInfo').outputs['Random'], 100.0)
    tilt, weights = None, None
    for half, seed in ((0.0, 0.0), (0.5, 40.0)):
        # Twice a loop each layer drifts DRIFT and starts again from another of two patterns, while
        # its weight is 0; the two are half a life apart.
        age = n.math('ADD', n.math('MULTIPLY', clock, 2.0), half)
        life = n.math('FRACT', age)
        weight = n.math('SUBTRACT', 1.0, n.math('ABSOLUTE', n.math('SUBTRACT', n.math('MULTIPLY', life, 2.0), 1.0)))
        pattern = n.math('ADD', n.math('MULTIPLY', n.math('FLOORED_MODULO', n.math('FLOOR', age), 2.0), 17.0),
                         n.math('ADD', rand, seed))
        at = n.vec('ADD', q, n.vec('SCALE', ahead, scale=n.math('MULTIPLY', life, DRIFT)))
        noise = n.new('ShaderNodeTexNoise', ((0, at), (1, n.math('ADD', pattern, n.math('MULTIPLY', life, BOIL))),
                                             (2, n.math('DIVIDE', 1.0, grain)), (3, 2.0), (4, 0.5)),
                     noise_dimensions='4D')
        t = n.vec('SCALE', n.vec('SUBTRACT', noise.outputs['Color'], (0.5, 0.5, 0.5)), scale=weight)
        tilt = t if tilt is None else n.vec('ADD', tilt, t)
        w2 = n.math('MULTIPLY', weight, weight)
        weights = w2 if weights is None else n.math('ADD', weights, w2)
    # Held to the same contrast as the layers cross, never along the sock, and turned across the
    # ray. A tilt along the sock bends a ray seen from above fore and aft, under the wing's trailing
    # edge, which then wavers at F; seen from ahead, at E, the ray runs along the sock and the tilt
    # had nothing along it to lose.
    tilt = n.vec('SCALE', tilt, scale=n.math('DIVIDE', 1.0, n.math('SQRT', n.math('MAXIMUM', weights, 1e-4))))
    tilt = n.vec('MULTIPLY', tilt, (1.0, 0.0, 1.0))
    tilt = n.vec('SUBTRACT', tilt, n.vec('SCALE', d, scale=n.vec('DOT_PRODUCT', tilt, d)))
    amount = n.math('MULTIPLY', n.math('MULTIPLY', along, deep), n.math('MULTIPLY', strength, view))
    amount = n.math('MULTIPLY', amount, share * STRENGTH / (1 - 1 / IOR))
    tilt = n.transform(n.vec('SCALE', tilt, scale=amount), 'OBJECT', 'WORLD')
    bend = n.new('ShaderNodeBsdfRefraction', ((0, (1.0, 1.0, 1.0, 1.0)), (1, 0.0), (2, IOR)))
    n.put(bend.inputs['Normal'], n.vec('NORMALIZE', n.vec('ADD', seen, tilt)))
    mix = n.new('ShaderNodeMixShader', ((0, geo.outputs['Backfacing']), (1, bend.outputs[0])))
    n.put(mix.inputs[2], n.new('ShaderNodeBsdfTransparent').outputs[0])
    n.put(n.new('ShaderNodeOutputMaterial').inputs['Surface'], mix.outputs[0])
    return mat


def build(parent, sc):
    """The shells (sources()), hung from parent (the attitude empty), in the top-level collection
    'effects', which the lines layer leaves out. One material for each engine. Returns {engine
    name: [shells]}."""
    coll = aircraft.collection('effects')
    if 'lines' in sc.view_layers:
        sc.view_layers['lines'].layer_collection.children['effects'].exclude = True
    out = {}
    for name, starts in sources().items():
        mat = material(f'haze {name}', starts[0][2])
        out[name] = []
        for start, label, sock in starts:
            o = bpy.data.objects.new(f'haze {label}', shell_mesh(f'haze {label}', sock))
            coll.objects.link(o)
            o.parent = parent
            o.matrix_basis = Matrix.Translation(start)
            o.data.materials.append(mat)
            o['haze'] = name
            for kind in ('diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'):
                setattr(o, f'visible_{kind}', False)
            out[name].append(o)
    return out


def sock_of(o):
    return NOSE if o['haze'] == 'nose' else WING


def inside(o, point):
    """Whether the world point is inside the shell o as it is now."""
    p = o.matrix_world.inverted() @ point
    return math.hypot(p.x, p.z) < radius(-p.y, sock_of(o))


def clocks(route, de, offset, loops, stills):
    """The engine's clock at each frame: from its spin-up's start, rising 1 in LOOP frames at idle,
    with its speed, on the route's frames (route, the move from D to E de); and in each loop
    (loops, each {'stop', 'first', 'last'}) the stop's still's (stills, by stop) plus 1 / LOOP a
    frame."""
    out, c = {}, 0.0
    for f in route:
        c += spin.speed(f, de['first'], de['last'], offset) / LOOP
        out[f] = c
    for lp in loops:
        start = out[stills[lp['stop']]]
        for i in range(lp['last'] - lp['first'] + 1):
            out[lp['first'] + i] = start + i / LOOP
    return out


def views(route, ef, loops, height):
    """The view's factor (VIEWS) and grain (GRAIN) at each frame, {frame: (view, grain)}: E's until
    RAMP_FROM of the move from E to F (ef), F's after it, eased between, the view falling in the
    takeoff as the aircraft climbs (height(f), metres); each loop its stop's."""
    out = {}
    for f in route:
        t = (f - ef['first'] + 1) / (ef['last'] - ef['first'] + 2)
        k = aircraft.smooth((t - RAMP_FROM) / (1 - RAMP_FROM))
        view = aircraft.lerp(VIEWS['engines'], VIEWS['complete'], k) * GROUND / (GROUND + max(0.0, height(f)))
        out[f] = (view, aircraft.lerp(GRAIN['engines'], GRAIN['complete'], k))
    for lp in loops:
        for f in range(lp['first'], lp['last'] + 1):
            out[f] = (VIEWS[lp['stop']], GRAIN[lp['stop']])
    return out


def key(shells, sc, de, ef, route_end, loops, stills):
    """Keys each engine's shells: hidden until its spin-up starts (spin.spin_up_start()), then its
    strength (its speed), its clock (clocks()) and the view and grain (views()) at every frame
    shown. de and ef are the moves from D to E and from E to F, loops the loops' ranges and stills
    each stop's frame. The aircraft's height is read from the keys of the root the shells hang
    from (through the attitude), which only the takeoff lifts."""
    route = range(de['first'], route_end + 1)
    root = next(iter(shells.values()))[0].parent.parent
    lift = next((fc for fc in aircraft.fcurves(root) if fc.data_path == 'location' and fc.array_index == 2), None)
    view = views(route, ef, loops, lambda f: lift.evaluate(f) if lift else 0.0)
    for name, objs in shells.items():
        offset = spin.OFFSETS[name]
        start = spin.spin_up_start(de['first'], de['last'], offset)
        shown = math.floor(start) + 1
        aircraft.key_visible(objs, 1, False)
        aircraft.key_visible(objs, shown, True)
        nodes = objs[0].data.materials[0].node_tree.nodes
        clock = clocks(route, de, offset, loops, stills)
        for f in range(shown, sc.frame_end + 1):
            speed = spin.speed(f, de['first'], de['last'], offset) if f <= route_end else 1.0
            for socket, v in (('clock', clock[f]), ('strength', speed), ('view', view[f][0]), ('grain', view[f][1])):
                out = nodes[socket].outputs[0]
                out.default_value = v
                out.keyframe_insert('default_value', frame=f)


def camera_inside(cam, root, shells, frames):
    """The frames, of those given, on which the camera is inside a shell that is shown, as strings.
    Read from the keys, not by setting each frame: the camera's baked location and the aircraft's
    (root's), which only moves by location (the takeoff, the loops' shake), carrying the shells."""
    def curves(o, path):
        return {fc.array_index: fc for fc in aircraft.fcurves(o) if fc.data_path == path}

    sc = bpy.context.scene
    sc.frame_set(sc.frame_current)  # the matrices and root's location agree
    cam_at, root_at = curves(cam, 'location'), curves(root, 'location')
    now = root.location.copy()
    out = []
    for f in frames:
        at = Vector([cam_at[i].evaluate(f) for i in range(3)])
        moved = Vector([root_at[i].evaluate(f) if i in root_at else now[i] for i in range(3)]) - now
        for objs in shells.values():
            for o in objs:
                if curves(o, 'hide_render')[0].evaluate(f) < 0.5 and inside(o, at - moved):
                    out.append(f'frame {f}: the camera is inside {o.name}')
    return out
