"""The aircraft model, its surroundings and the camera path, built and rendered by script.

Blockout (issue #26): every part is a simple shape at the published size of the Ford Trimotor
5-AT-B, named so later issues can replace it, and the camera flies the whole route from A to the
takeoff and back. The design is in design/implementation-plan.md, "Blockout model and camera path".

Drawn and real (issue #28): a part not yet built at a stop renders as white lines, drawn by
Freestyle, and a built part as material; each part is in the build group (BUILD) of the stop where
it is built. The design is in the plan's "Drawn and real".

Run it with `npm run blockout`, or directly:

    blender -b --factory-startup --python blender/aircraft.py -- [options]

Options (after the `--`):
    --out DIR       where to write (default renders/blockout, git-ignored)
    --width N       still width in pixels; the height follows the 1.44:1 frame (default 1280)
    --samples N     Cycles samples per pixel, denoised (default 64)
    --stops a,b     render only these stops (default: every stop)
    --no-render     build and write timeline.json without rendering
    --save          also save aircraft.blend in the output folder, for scrubbing in Blender
    --frames        also render every move's frames, and the stills again, as WebP into
                    OUT/frames/ with a manifest.json the page's frame player reads (issue #27):
                    serve them with `npm run serve -- --frames renders/blockout/frames`
    --move-width N  move-frame width in pixels with --frames (default 960, the small move tier)
    --moves a,b     with --frames, render only these moves, by name (default: every move)
    --loops a,b     with --frames, render only these stops' engine loops (default: both, E and F);
                    loop frames are rendered at --width, the still tier (issue #61). To render
                    the loops alone: --frames --stops "" --moves ""

Units are metres. The nose points +Y, the span is along X, and Z is up. Nothing here is drawn by
hand: the shapes are a model of a real aircraft (CLAUDE.md, Hard limits).
"""

import argparse
import json
import math
import os
import sys

import bpy
import bmesh
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

# --- Frame format (design/implementation-plan.md) -------------------------------------------------

ASPECT = 1.44
SENSOR = 36.0  # horizontal sensor width in mm; the lens and the frame width follow from it
FRAME = (1440, 1000)  # frame coordinates used by the overlays in site/index.html
SAFE = (1.2 / ASPECT, 0.8)  # the 3:2 safe box, as fractions of the frame's width and height

# --- The aircraft: published 5-AT-B sizes and blockout guesses --------------------------------------

LENGTH = 15.32  # 50 ft 3 in
SPAN = 23.72  # 77 ft 10 in
PITCH = math.radians(10)  # nose-up attitude on the tailwheel: a blockout guess
WHEEL_R = 0.55
ENGINE_X = 4.3  # the wing engines' distance from the centreline; the main wheels are beneath them
PROP_R = 1.37

# --- Stops and moves -------------------------------------------------------------------------------

STOPS = ['drawing', 'structure', 'systems', 'skin', 'engines', 'complete', 'contact']
# Frames from one still to the next, at 24 frames a second; the page plays every one (#27).
MOVES = [
    ('drawing', 'structure', 'drawing-structure', 32),
    ('structure', 'systems', 'structure-systems', 40),
    ('systems', 'skin', 'systems-skin', 36),
    ('skin', 'engines', 'skin-engines', 40),
    ('engines', 'complete', 'engines-complete', 40),
    ('complete', 'contact', 'takeoff', 72),
    ('contact', 'complete', 'return', 48),
]
FAR = 10000.0  # metres: where the camera becomes perspective after B (matches orthographic exactly)
ORTHO_DISTANCE = 100.0
MESSAGE_Y = 150.0  # where the address is painted on the runway: far enough to watch the lift-off
ROLL = 240.0  # metres the aircraft rolls and flies in the takeoff, accelerating evenly
PACE = 0.95  # the camera's speed in the takeoff as a share of the aircraft's, at first
LIFT_OFF = 60.0  # metres of roll before the wheels leave the runway, while it is still in view
CLIMB = 0.12  # the climb's gradient once it is established
DUCK = 0.9  # metres the push in from B drops at most, to pass under the wing root
DUCK_PEAK = 0.78  # the push in's eased progress where it is lowest: under the wing's trailing edge
# Engine-running loops (#61): frames played over and over while the page rests at E and F. They
# follow the whole route on the timeline, one block each, so the route's frames are unchanged.
LOOPS = [('engines', 24), ('complete', 24)]
SHAKE = 0.015  # metres the aircraft shakes at most in a loop: a blockout guess
SHAKE_TURN = math.radians(0.04)  # radians the camera shakes at most in a loop
# Spinning propellers are discs (Robert, 2026-12-06): the blades speed up and fade into a
# translucent disc with curved streaks, which turn slowly to suggest the spin. Every disc turns at
# the same rate, and a loop turns the streaks by whole repeats, so it has no jump.
DISC_STREAKS = 4  # streaks round a disc
DISC_SPEED = 2  # streaks passing a point each second
DISC_STEP = 2 * math.pi / DISC_STREAKS * DISC_SPEED / 24  # radians a frame, at 24 frames a second
DISC_SWIRL = 2.2  # how far a streak curves from hub to tip, in radians

# --- Drawn and real (issue #28) ---------------------------------------------------------------------
# A part not yet built is white lines; a built part is rendered material; both are the same model
# (brief, How the scene changes). Each build group is built at its stop: on the way into it the
# material fades in over the move's second half and the lines fade out. The frames and truss are
# built at B (#13) and come with #29; until then the structure group is empty.
BUILD = {'structure': 'structure', 'systems': 'systems', 'skin': 'skin', 'engines': 'engines'}
LINE = (0xdf / 255, 0xe9 / 255, 0xfb / 255)  # the page's --line, as sRGB
PAPER = (0x1c / 255, 0x3f / 255, 0x7d / 255)  # the page's --paper, as sRGB
LINE_PX = 1.4  # visible edges, in pixels at the 1000-pixel frame height, as the dimension lines
HIDDEN_PX = 1.0  # hidden edges, dashed
DASH = (7.0, 5.0)  # a hidden edge's dash and gap, in pixels at the 1000-pixel frame height
HIDDEN_ALPHA = 0.7  # hidden edges against visible ones

# --- Small helpers ---------------------------------------------------------------------------------


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='aircraft.py')
    p.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', 'renders', 'blockout'))
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--samples', type=int, default=64)
    p.add_argument('--stops', default=','.join(STOPS))
    p.add_argument('--no-render', action='store_true')
    p.add_argument('--save', action='store_true')
    p.add_argument('--frames', action='store_true')
    p.add_argument('--move-width', type=int, default=960)
    p.add_argument('--moves', default=','.join(m[2] for m in MOVES))
    p.add_argument('--loops', default=','.join(stop for stop, _ in LOOPS))
    a = p.parse_args(argv)
    a.out = os.path.abspath(a.out)
    a.stops = [s for s in a.stops.split(',') if s]
    unknown = set(a.stops) - set(STOPS)
    if unknown:
        p.error(f'unknown stops: {", ".join(sorted(unknown))}')
    a.moves = [m for m in a.moves.split(',') if m]
    unknown = set(a.moves) - {m[2] for m in MOVES}
    if unknown:
        p.error(f'unknown moves: {", ".join(sorted(unknown))}')
    a.loops = [s for s in a.loops.split(',') if s]
    unknown = set(a.loops) - {stop for stop, _ in LOOPS}
    if unknown:
        p.error(f'unknown loops: {", ".join(sorted(unknown))}')
    return a


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def loglerp(a, b, t):
    return math.exp(lerp(math.log(a), math.log(b), t))


def wobble(f, n, seed):
    """A smooth shake of size up to about 1 at frame f of an n-frame loop. It is a few sines with
    whole numbers of cycles over the loop, so frame n is followed seamlessly by frame 1."""
    total = 0.0
    for k, (cycles, weight) in enumerate(((3, 0.5), (5, 0.3), (8, 0.2))):
        phase = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453 % (2 * math.pi)
        total += weight * math.sin(2 * math.pi * cycles * f / n + phase)
    return total


def look(pos, target, up=Vector((0, 0, 1))):
    """The camera's rotation looking from pos at target, with up as near to up as it can be."""
    f = (target - pos).normalized()
    r = f.cross(up)
    if r.length < 1e-6:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f)
    return Matrix((r, u, -f)).transposed().to_quaternion()


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = 0.6
    return m


def outside_only(m):
    """Render only the outside faces: from inside, the surface is clear and lets light through.

    For the skin, so a built skin seen from inside never closes off the view, and parts that meet
    render no faces inside one another.
    """
    nt = m.node_tree
    out = nt.nodes['Material Output']
    bsdf = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mix.inputs['Fac'])
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[1])
    nt.links.new(clear.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m


def blade_material():
    """The blades: black, with an alpha the spin-up animates as they fade into the disc."""
    m = material('blade', (0.03, 0.03, 0.03))
    return m


def disc_material():
    """A spinning propeller seen as a translucent disc with curved streaks, as the eye and a
    camera see one. Its opacity is the value node 'spin', which the spin-up animates."""
    m = bpy.data.materials.new('propeller disc')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    link = nt.links.new

    def math_node(op, a, b=None, c=None):
        node = n('ShaderNodeMath')
        node.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                link(v, node.inputs[i])
        return node.outputs[0]

    coords = n('ShaderNodeTexCoord')
    xyz = n('ShaderNodeSeparateXYZ')
    link(coords.outputs['Object'], xyz.inputs[0])
    x, z = xyz.outputs['X'], xyz.outputs['Z']
    r = math_node('DIVIDE', math_node('SQRT', math_node('ADD', math_node('MULTIPLY', x, x), math_node('MULTIPLY', z, z))), PROP_R)
    angle = math_node('ARCTAN2', z, x)
    swirl = math_node('ADD', angle, math_node('MULTIPLY', r, DISC_SWIRL))
    wave = math_node('SINE', math_node('MULTIPLY', swirl, DISC_STREAKS))
    streak = math_node('POWER', math_node('MULTIPLY_ADD', wave, 0.5, 0.5), 3.0)
    spin = n('ShaderNodeValue')
    spin.name = spin.label = 'spin'
    spin.outputs[0].default_value = 1.0
    # Denser towards the tips, where the blades are widest in the blockout and move fastest.
    body = math_node('MULTIPLY_ADD', streak, 0.45, 0.2)
    alpha = math_node('MULTIPLY', math_node('MULTIPLY', body, math_node('MULTIPLY_ADD', r, 0.5, 0.5)), spin.outputs[0])

    colour = n('ShaderNodeMix')
    colour.data_type = 'RGBA'
    link(streak, colour.inputs['Factor'])
    colour.inputs['A'].default_value = (0.04, 0.04, 0.04, 1)
    colour.inputs['B'].default_value = (0.55, 0.56, 0.58, 1)
    bsdf = n('ShaderNodeBsdfPrincipled')
    link(colour.outputs['Result'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.5
    clear = n('ShaderNodeBsdfTransparent')
    mix = n('ShaderNodeMixShader')
    link(alpha, mix.inputs['Fac'])
    link(clear.outputs[0], mix.inputs[1])
    link(bsdf.outputs[0], mix.inputs[2])
    out = n('ShaderNodeOutputMaterial')
    link(mix.outputs[0], out.inputs['Surface'])
    return m


def disc(name, radius, coll, mat, parent):
    """A flat disc facing along Y: one face, so it is seen once from either side."""
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=radius)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def mesh_object(name, mesh, coll, mat, parent=None):
    o = bpy.data.objects.new(name, mesh)
    coll.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    o.parent = parent
    return o


def box(name, size, loc, coll, mat, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def cylinder(name, radius, depth, coll, mat, parent=None, axis='Y', segments=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    if axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    elif axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def wing_loft(name, sections, coll, mat, parent=None):
    """A wing lofted through its sections, tip to tip, in one piece with no faces inside it.

    Each section is (x, y centre, chord, z centre, thickness), a rectangle in the YZ plane.
    """
    bm = bmesh.new()
    rings = []
    for x, y, chord, z, thick in sections:
        rings.append([bm.verts.new((x, y + dy * chord / 2, z + dz * thick / 2))
                      for dy, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # outward, for outside_only()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return mesh_object(name, me, coll, mat, parent)


def srgb(c):
    """An sRGB colour in Blender's linear scene colour, so it renders back to the same value."""
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def buildable(groups):
    """Gives each build group's parts materials of their own that fade in from clear: a value
    node 'built' in each, 0 clear and 1 opaque, which main() animates per group. A material shared
    by two groups is copied for the second, so each group fades on its own."""
    owner = {}
    for g, coll in groups.items():
        for o in coll.all_objects:
            if o.type != 'MESH':
                continue
            for slot in o.material_slots:
                m = slot.material
                if m is None:
                    continue
                if owner.setdefault(m.name, g) != g:
                    copy = bpy.data.materials.get(f'{m.name} ({g})') or m.copy()
                    copy.name = f'{m.name} ({g})'
                    owner[copy.name] = g
                    slot.link = 'OBJECT'
                    slot.material = copy
    for name, g in owner.items():
        nt = bpy.data.materials[name].node_tree
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        shader = out.inputs['Surface'].links[0].from_socket
        built = nt.nodes.new('ShaderNodeValue')
        built.name = built.label = 'built'
        built.outputs[0].default_value = 1.0
        clear = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(built.outputs[0], mix.inputs['Fac'])
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(shader, mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return owner


def line_styles(sc, lines):
    """Freestyle line sets for each build group's drawn parts: visible edges solid, hidden edges
    dashed. Unbuilt faces render clear but still hide the lines behind them, so the drawing reads
    as a solid. Returns each group's line styles, whose alpha main() animates."""
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    fs = sc.view_layers[0].freestyle_settings
    fs.mode = 'EDITOR'
    fs.crease_angle = math.radians(140)  # the fuselage's chamfered corners are 135 degrees
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    styles = {}
    for g, coll in lines.items():
        styles[g] = []
        for kind in ('visible', 'hidden'):
            ls = fs.linesets.new(f'{g} {kind}')
            ls.select_by_visibility = True
            ls.visibility = kind.upper()
            ls.select_by_edge_types = True
            ls.select_silhouette = ls.select_border = ls.select_crease = True
            ls.select_by_collection = True
            ls.collection = coll
            ls.show_render = bool(coll.objects)  # the structure group is empty until #29
            if g == 'systems':
                # The flight deck is in none of the general drawings, so it has no hidden edges,
                # and on the push in its lines show through the drawn skin round it: up to two
                # surfaces deep, such as the cabin wall and a seat in front.
                if kind == 'hidden':
                    ls.show_render = False
                else:
                    ls.visibility = 'RANGE'
                    ls.qi_start, ls.qi_end = 0, 2
            style = bpy.data.linestyles.new(f'{g} {kind}')
            style.color = srgb(LINE)
            style.use_dashed_line = kind == 'hidden'
            style.chaining = 'PLAIN'
            ls.linestyle = style
            styles[g].append(style)
    return styles


def line_scale(sc):
    """Line widths and dashes for the render's height: they are set for a 1000-pixel frame."""
    k = sc.render.resolution_y / FRAME[1]
    sc.render.line_thickness = 1.0
    for style in bpy.data.linestyles:
        hidden = style.use_dashed_line
        style.thickness = (HIDDEN_PX if hidden else LINE_PX) * k
        if hidden:
            style.dash1, style.gap1 = (round(v * k) for v in DASH)


# --- The scene -------------------------------------------------------------------------------------


def reset(width, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    sc = bpy.context.scene
    # Cycles, not EEVEE: EEVEE fits its sun shadows round the camera, so the camera 10 km out
    # after B loses them, and the cut from orthographic shows. Cycles renders the two the same.
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.transparent_max_bounces = 32  # rays seen through the skin from inside pass several layers
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = 'GPU'
            print(f'rendering on {gpus[0].name}')
            break
    else:
        print('no GPU found: rendering on the CPU, slowly (CLAUDE.md, GPU work needs a local machine)')
    sc.render.resolution_x = width
    sc.render.resolution_y = round(width / ASPECT / 2) * 2
    sc.render.resolution_percentage = 100
    sc.render.fps = 24
    sc.render.use_motion_blur = False  # the blurred propellers at E are #32's
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    nt = world.node_tree
    light = nt.nodes['Background']
    light.inputs['Color'].default_value = (0.32, 0.34, 0.38, 1)
    light.inputs['Strength'].default_value = 1.0
    # What the camera sees of the world: blueprint blue at A and B, where the scene is all
    # blueprint, so the lines show on it; main() animates the value node 'blueprint' (#28). It
    # lights nothing: other rays see the grey.
    paper = nt.nodes.new('ShaderNodeBackground')
    paper.inputs['Color'].default_value = (*srgb(PAPER), 1)
    path = nt.nodes.new('ShaderNodeLightPath')
    blueprint = nt.nodes.new('ShaderNodeValue')
    blueprint.name = blueprint.label = 'blueprint'
    blueprint.outputs[0].default_value = 1.0
    seen = nt.nodes.new('ShaderNodeMath')
    seen.operation = 'MULTIPLY'
    nt.links.new(path.outputs['Is Camera Ray'], seen.inputs[0])
    nt.links.new(blueprint.outputs[0], seen.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(seen.outputs[0], mix.inputs['Fac'])
    nt.links.new(light.outputs[0], mix.inputs[1])
    nt.links.new(paper.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['World Output'].inputs['Surface'])
    sc.world = world
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(3)
    sun.rotation_euler = (math.radians(35), math.radians(15), math.radians(-30))
    sc.collection.objects.link(sun)
    return sc


def fuselage_mesh():
    """A loft of rounded-box sections, nose to tail, open at the windscreen."""
    # (y, half width, bottom, top), in the aircraft's level frame
    stations = [
        (4.0, 0.60, 1.60, 2.70),
        (3.0, 0.80, 1.45, 3.10),
        (1.8, 0.85, 1.40, 3.35),
        (-2.5, 0.85, 1.40, 3.35),
        (-6.5, 0.55, 1.90, 3.20),
        (-10.2, 0.12, 2.60, 3.10),
    ]
    bm = bmesh.new()
    rings = []
    for y, hw, zb, zt in stations:
        c = min(0.15, hw * 0.5)
        pts = [(-hw, zb + c), (-hw + c, zb), (hw - c, zb), (hw, zb + c),
               (hw, zt - c), (hw - c, zt), (-hw + c, zt), (-hw, zt - c)]
        rings.append([bm.verts.new((x, y, z)) for x, z in pts])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(8):
            k = (j + 1) % 8
            if i == 0 and j == 5:
                continue  # the windscreen: open, so camera C sees out
            bm.faces.new((a[j], a[k], b[k], b[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('fuselage')
    bm.to_mesh(me)
    bm.free()
    return me


def build_aircraft():
    """The aircraft, its parts sorted into build groups (BUILD): each group's collection holds the
    parts built at its stop, and LINES[group] the parts drawn in lines until then."""
    coll = collection('aircraft')
    groups = {g: collection(g, coll) for g in BUILD}
    drawn = collection('lines')
    lines = {g: collection(f'{g} lines', drawn) for g in BUILD}
    metal = outside_only(material('aluminium', (0.62, 0.64, 0.66)))
    dark = material('interior', (0.16, 0.17, 0.18))
    black = material('panel', (0.03, 0.03, 0.03))
    tyre = material('tyre', (0.05, 0.05, 0.05))
    mark = outside_only(material('marking area', (0.30, 0.34, 0.42)))
    blade = blade_material()
    blur = disc_material()
    clear = bpy.data.materials.new('drawn')  # the drawn engines' faces: never seen, only their lines
    clear.use_nodes = True
    clear.node_tree.nodes.remove(clear.node_tree.nodes['Principled BSDF'])
    clear.node_tree.links.new(clear.node_tree.nodes.new('ShaderNodeBsdfTransparent').outputs[0],
                              clear.node_tree.nodes['Material Output'].inputs['Surface'])

    def part(o, group, drawn_too=True):
        """Puts o in its build group, and in that group's lines unless drawn_too is False."""
        if drawn_too:
            lines[group].objects.link(o)
        return o

    root = bpy.data.objects.new('aircraft', None)  # moves only in the takeoff
    coll.objects.link(root)
    att = bpy.data.objects.new('attitude', None)  # sits the level airframe nose-up on its wheels
    coll.objects.link(att)
    att.parent = root
    att.matrix_basis = (Matrix.Translation((0, 0, WHEEL_R)) @ Matrix.Rotation(PITCH, 4, 'X')
                        @ Matrix.Translation((0, 0, -WHEEL_R)))

    skin = groups['skin']
    part(mesh_object('fuselage', fuselage_mesh(), skin, metal, att), 'skin')
    # The wing sits on the cabin roof, its centre section over the flight deck.
    tip = (-0.55, 2.3, 3.40, 0.35)
    part(wing_loft('wing', [(-SPAN / 2, *tip), (0.0, -0.25, 4.3, 3.30, 0.70), (SPAN / 2, *tip)], skin, metal, att), 'skin')
    part(box('tailplane', (9.0, 2.0, 0.18), (0, -9.3, 3.00), skin, metal, att), 'skin')
    part(box('fin', (0.15, 2.0, 2.5), (0, -9.4, 4.35), skin, metal, att), 'skin')

    # Engines, hidden until the move from D to E: an engine object each, holding its parts. They
    # slide down into their drawn outlines, which are the same meshes, in place from A.
    eng_coll = groups['engines']
    engine_parts = {}
    for name, x, y, z in (('nose', 0.0, 4.35, 2.15), ('left', -ENGINE_X, 3.5, 2.30), ('right', ENGINE_X, 3.5, 2.30)):
        eng = bpy.data.objects.new(f'engine_{name}', None)
        eng_coll.objects.link(eng)
        eng.parent = att
        eng.location = (x, y, z)
        parts = [cylinder(f'engine_{name}_cylinders', 0.66, 0.6, eng_coll, dark, eng)]
        if name != 'nose':
            parts.append(box(f'nacelle_{name}', (0.9, 2.6, 0.9), (0, -1.5, 0), eng_coll, metal, eng))
        prop = bpy.data.objects.new(f'prop_{name}', None)
        eng_coll.objects.link(prop)
        prop.parent = eng
        prop.location = (0, 0.55, 0)
        parts.append(box(f'prop_{name}_blades', (2 * PROP_R, 0.06, 0.22), (0, 0, 0), eng_coll, blade, prop))
        parts.append(cylinder(f'prop_{name}_hub', 0.18, 0.3, eng_coll, metal, prop))
        # The drawn engine: the same meshes at the engine's place, blades level, faces clear.
        outline = []
        for o in parts:
            d = bpy.data.objects.new(f'drawn {o.name}', o.data)
            lines['engines'].objects.link(d)
            d.parent = att
            d.matrix_basis = Matrix.Translation((x, y, z)) @ (o.parent.matrix_basis if o.parent is prop else Matrix()) @ o.matrix_basis
            d.material_slots[0].link = 'OBJECT'
            d.material_slots[0].material = clear
            outline.append(d)
        # The disc the blades fade into as they speed up. It turns on its own, slowly.
        spinner = bpy.data.objects.new(f'disc_{name}', None)
        eng_coll.objects.link(spinner)
        spinner.parent = eng
        spinner.location = prop.location
        parts.append(disc(f'prop_{name}_disc', PROP_R, eng_coll, blur, spinner))
        engine_parts[name] = (eng, prop, parts, outline)

    # Landing gear: main wheels under the wing engines, and a tailwheel. Built with the skin, at D
    # (Robert, 2026-12-07).
    for side, name in ((-1, 'left'), (1, 'right')):
        part(cylinder(f'wheel_{name}', WHEEL_R, 0.3, skin, tyre, att, axis='X'), 'skin').location = (side * ENGINE_X, 0, WHEEL_R)
        part(box(f'gear_{name}', (0.12, 0.12, 1.9), (side * ENGINE_X, 0.3, WHEEL_R + 0.95), skin, dark, att), 'skin')
    # The tailwheel touches the ground once the airframe is pitched up.
    tail_y = -9.5
    tail_z = WHEEL_R + (-tail_y * math.sin(PITCH) + 0) / math.cos(PITCH)
    part(cylinder('tailwheel', 0.2, 0.12, skin, tyre, att, axis='X'), 'skin').location = (0, tail_y, tail_z + 0.2)

    # Flight deck: panel, seats and control wheels; camera C looks at the panel.
    sys_coll = groups['systems']
    part(box('panel', (1.4, 0.12, 0.5), (0, 2.95, 2.25), sys_coll, black, att), 'systems')
    part(box('floor', (1.6, 2.0, 0.08), (0, 2.1, 1.55), sys_coll, dark, att), 'systems')
    for side in (-1, 1):
        n = 'left' if side < 0 else 'right'
        part(box(f'seat_{n}', (0.5, 0.5, 0.9), (side * 0.4, 1.7, 1.95), sys_coll, dark, att), 'systems')
        wheel = bpy.data.objects.new(f'control_wheel_{n}', bpy.data.meshes.new(f'control_wheel_{n}'))
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, segments=24, radius=0.17)
        bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
        bm.to_mesh(wheel.data)
        bm.free()
        sys_coll.objects.link(wheel)
        part(wheel, 'systems')
        wheel.parent = att
        wheel.location = (side * 0.4, 2.6, 2.3)
        wheel.data.materials.append(dark)
        wheel.modifiers.new('tube', 'SKIN')
        for v in wheel.data.skin_vertices[0].data:
            v.radius = (0.025, 0.025)

    # Where the "Tin Geese" lettering and the nose art go, on the port side (#31, #34).
    # Each is one face, facing out to port, so it is clear from inside like the skin. They are
    # paint, built with the skin, and not drawn: the drawing shows the airframe, not its markings.
    for name, (y0, y1), (z0, z1), x in (('lettering', (-1.5, 2.9), (1.8, 2.6), -0.87),
                                        ('nose_art', (3.05, 3.85), (1.85, 2.45), -0.74)):
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, y, z)) for y, z in ((y0, z0), (y0, z1), (y1, z1), (y1, z0))])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        mesh_object(name, me, skin, mark, att)

    owners = buildable(groups)
    return coll, root, att, engine_parts, groups, lines, owners


def build_surroundings():
    top = collection('surroundings')
    groups = {}

    def room(name, size, wall, floor_rgb, props):
        c = collection(name, top)
        w, d, h = size
        fm = material(f'{name} floor', floor_rgb)
        wm = material(f'{name} wall', wall)
        objs = [box(f'{name}_floor', (w, d, 0.1), (0, 0, -0.05), c, fm)]
        for i, (sz, loc) in enumerate((((w, 0.3, h), (0, d / 2, h / 2)), ((w, 0.3, h), (0, -d / 2, h / 2)),
                                       ((0.3, d, h), (w / 2, 0, h / 2)), ((0.3, d, h), (-w / 2, 0, h / 2)))):
            objs.append(box(f'{name}_wall_{i}', sz, loc, c, wm))
        pm = material(f'{name} things', (0.45, 0.30, 0.18))
        for i, (sz, loc) in enumerate(props):
            objs.append(box(f'{name}_thing_{i}', sz, loc, c, pm))
        groups[name] = objs

    # No ceilings, so the sun lights them.
    room('workshop', (44, 36, 9), (0.55, 0.50, 0.42), (0.30, 0.29, 0.27), [
        ((3, 1, 1), (-16, 14, 0.5)), ((2, 1.2, 2), (12, 15, 1)), ((1.5, 6, 1), (-20, -4, 0.5)),
        ((4, 1.5, 3), (16, -12, 1.5)), ((1, 1, 2.5), (6, 16, 1.25))])
    room('hangar', (80, 64, 20), (0.42, 0.45, 0.48), (0.36, 0.37, 0.38), [
        ((6, 3, 3), (-30, -24, 1.5)), ((2, 8, 2), (34, 10, 1)), ((4, 4, 4), (25, -26, 2))])

    c = collection('runway', top)
    groups['runway'] = [
        box('ground', (2000, 2000, 0.1), (0, 0, -0.06), c, material('grass', (0.24, 0.30, 0.20))),
        box('runway_strip', (30, 1000, 0.02), (0, 420, 0), c, material('asphalt', (0.12, 0.12, 0.13))),
        # The painted address (#33); a slab marks where it goes.
        box('message', (22, 7, 0.02), (0, MESSAGE_Y, 0.02), c, material('paint', (0.85, 0.85, 0.82))),
    ]
    return groups


# --- Cameras ---------------------------------------------------------------------------------------


class Shot:
    """A camera state: position, rotation, and either an orthographic width or a lens in mm."""

    def __init__(self, pos, rot, ortho=None, lens=None, target=None):
        self.pos, self.rot, self.ortho, self.lens, self.target = Vector(pos), rot, ortho, lens, target

    @classmethod
    def looking(cls, pos, target, up=Vector((0, 0, 1)), **kw):
        return cls(pos, look(Vector(pos), Vector(target), up), target=Vector(target), **kw)

    @property
    def forward(self):
        return self.rot @ Vector((0, 0, -1))

    def width_at_target(self):
        if self.ortho:
            return self.ortho
        return SENSOR * (self.target - self.pos).length / self.lens


def points(objs):
    """Every vertex of the mesh objects, in world coordinates."""
    return [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]


def lens_to_fit(pos, target, width, share):
    """The lens that shows width across share of the frame's width at the target's distance."""
    return SENSOR * (Vector(target) - Vector(pos)).length * share / width


def stops_shots(att_m, aircraft_pts):
    xs = [p.x for p in aircraft_pts]
    ys = [p.y for p in aircraft_pts]
    zs = [p.z for p in aircraft_pts]
    centre = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    span = max(xs) - min(xs)
    length = max(ys) - min(ys)
    L = lambda v: att_m @ Vector(v)  # noqa: E731  the level airframe's frame to the world

    shots = {}
    # A: from above, nose up, span 62.5% of the frame width (site/index.html's dimension lines).
    shots['drawing'] = Shot.looking(centre + Vector((0, 0, ORTHO_DISTANCE)), centre, Vector((0, 1, 0)),
                                    ortho=span / 0.625)
    # B: from the port side, nose left, length two-thirds of the frame width.
    shots['structure'] = Shot.looking(centre + Vector((-ORTHO_DISTANCE, 0, 0)), centre, ortho=length / (2 / 3))
    # C: inside the flight deck on the centreline, facing the panel.
    eye, panel = L((0, 1.45, 2.85)), L((0, 2.95, 2.25))
    shots['systems'] = Shot.looking(eye, panel, lens=lens_to_fit(eye, panel, 1.4, 0.70))
    # D: off the port side, a little forward, facing the forward fuselage.
    target = L((-0.86, 1.5, 2.2))
    pos = L((-9.0, 3.4, 2.6))
    shots['skin'] = Shot.looking(pos, target, lens=lens_to_fit(pos, target, 5.6, 0.70))
    # E: in front, facing aft at the three engines and propeller discs.
    eng_c = L((0, 3.9, 2.25))
    pos = eng_c + Vector((0, 15.0, 0.3))
    shots['engines'] = Shot.looking(pos, eng_c, lens=lens_to_fit(pos, eng_c, 2 * (ENGINE_X + PROP_R), 0.74))
    # F: above and a little behind the tail, looking down the runway.
    pos = Vector((0, -26.0, 36.0))
    shots['complete'] = Shot.looking(pos, centre, lens=lens_to_fit(pos, centre, span, 0.68))
    # Takeoff: looking down on the painted address.
    msg = Vector((0, MESSAGE_Y, 0))
    pos = Vector((0, MESSAGE_Y - 22.0, 30.0))
    shots['contact'] = Shot.looking(pos, msg, lens=lens_to_fit(pos, msg, 22.0, 0.62))
    return shots, centre


def move_shot(kind, a, b, t, ctx):
    """The camera at progress t (0 to 1) of a move from shot a to shot b."""
    e = smooth(t)
    if kind == 'ortho':  # A to B: the camera drops and twists round the aircraft, orthographic
        rot = a.rot.slerp(b.rot, e)
        target = a.target.lerp(b.target, e)
        return Shot(target - (rot @ Vector((0, 0, -1))) * ORTHO_DISTANCE, rot,
                    ortho=loglerp(a.ortho, b.ortho, e), target=target)
    if kind == 'push':  # B to C: perspective from 10 km, paced by the field of view
        rot = a.rot.slerp(b.rot, e)
        target = a.target.lerp(b.target, e)
        w0, w1 = a.width_at_target(), b.width_at_target()
        q0, q1 = w0 / FAR, w1 / (b.target - b.pos).length  # width over distance: the field of view
        width, q = loglerp(w0, w1, e), lerp(q0, q1, e)
        dist = width / q
        pos = target - (rot @ Vector((0, 0, -1))) * dist
        pos.z -= ctx['duck'](e)  # under the wing root and in through the side, then up to C
        return Shot(pos, rot, lens=SENSOR / q, target=target)
    if kind == 'path':  # through a control point, looking at a moving target
        ctrl = ctx['ctrl']
        pos = a.pos * (1 - e) ** 2 + ctrl * 2 * (1 - e) * e + b.pos * e * e
        target = a.target.lerp(b.target, e)
        return Shot.looking(pos, target, lens=loglerp(a.lens, b.lens, e))
    if kind == 'orbit':  # round a vertical axis, rising or falling
        c = ctx['centre']
        da, db = a.pos - c, b.pos - c
        a0 = math.atan2(da.y, da.x)
        a1 = math.atan2(db.y, db.x)
        turn = (a1 - a0) % (2 * math.pi)
        if ctx['sweep'] < 0:
            turn -= 2 * math.pi
        ang = a0 + turn * e
        r = lerp(da.xy.length, db.xy.length, e)
        pos = Vector((c.x + r * math.cos(ang), c.y + r * math.sin(ang), lerp(a.pos.z, b.pos.z, e)))
        return Shot.looking(pos, a.target.lerp(b.target, e), lens=loglerp(a.lens, b.lens, e))
    if kind == 'takeoff':  # follow the roll, losing ground, and come to rest over the address
        # The camera keeps its direction (F's and the address's are nearly the same), so it
        # never pans. It sets off with the aircraft, falls behind as the aircraft speeds away,
        # and eases to rest over the address.
        g = ctx['follow'](t)
        return Shot(a.pos.lerp(b.pos, g), a.rot.slerp(b.rot, g), lens=loglerp(a.lens, b.lens, g),
                    target=a.target.lerp(b.target, g))
    raise ValueError(kind)


# --- Animation -------------------------------------------------------------------------------------


def go_to(sc, frame):
    """Sets the scene to frame for a render: Freestyle only while some part is drawn."""
    sc.frame_set(frame)
    sc.render.use_freestyle = frame < sc.get('lines_until', frame + 1)


def key_visible(objs, frame, visible):
    for o in objs:
        o.hide_render = o.hide_viewport = not visible
        o.keyframe_insert('hide_render', frame=frame)
        o.keyframe_insert('hide_viewport', frame=frame)


def main():
    a = args()
    sc = reset(a.width, a.samples)
    coll, root, att, engines, _, lines, owners = build_aircraft()
    styles = line_styles(sc, lines)
    line_scale(sc)
    groups = build_surroundings()
    bpy.context.view_layer.update()
    att_m = att.matrix_world.copy()

    aircraft_objs = [o for o in coll.all_objects if o.type == 'MESH']
    aircraft_pts = points(aircraft_objs)
    shots, centre = stops_shots(att_m, aircraft_pts)

    # Subjects that must sit inside the safe box at each stop (Frame format's table).
    obj = bpy.data.objects
    eng_objs = [o for o in aircraft_objs if o.name.startswith(('engine_', 'nacelle_', 'prop_'))]
    subjects = {
        'drawing': ('the whole aircraft', aircraft_objs),
        'structure': ('the whole aircraft', aircraft_objs),
        'systems': ('the instrument panel', [obj['panel']]),
        'skin': ('the lettering and the nose art', [obj['lettering'], obj['nose_art']]),
        'engines': ('the three engines and propeller discs', eng_objs),
        'complete': ('the whole aircraft', aircraft_objs),
        'contact': ('the painted address', [obj['message']]),
    }
    subject_pts = {k: (label, points(objs)) for k, (label, objs) in subjects.items()}
    # The propeller discs, whichever way the blades point.
    for name, (eng, prop, parts, outline) in engines.items():
        m = prop.matrix_world
        subject_pts['engines'][1].extend(m @ Vector((PROP_R * math.cos(i * math.pi / 16), 0, PROP_R * math.sin(i * math.pi / 16)))
                                         for i in range(32))

    # Timeline: a still at each stop, the moves between.
    frame = 1
    stop_frame, move_ranges = {}, []
    stop_frame['drawing'] = frame
    for src, dst, name, n in MOVES:
        move_ranges.append({'from': src, 'to': dst, 'name': name, 'first': frame + 1, 'last': frame + n - 1})
        frame += n
        if name == 'return':
            stop_frame['complete (after return)'] = frame
        else:
            stop_frame[dst] = frame
    route_end = frame
    # The loops follow the route: frames route_end + 1 on, one block per loop.
    loop_ranges = []
    for stop, n in LOOPS:
        loop_ranges.append({'stop': stop, 'first': frame + 1, 'last': frame + n})
        frame += n
    sc.frame_start, sc.frame_end = 1, frame
    for stop in STOPS:
        sc.timeline_markers.new(stop, frame=stop_frame[stop])
    for lp in loop_ranges:
        sc.timeline_markers.new(f'{lp["stop"]} loop', frame=lp['first'])

    fr = {m['name']: m for m in move_ranges}

    def progress(name, f):
        m = fr[name]
        return (f - (m['first'] - 1)) / (m['last'] - m['first'] + 2)

    # The aircraft: still everywhere but the takeoff; back at the start of the roll for the return.
    def aircraft_at(t):
        """The aircraft's offset at progress t of the takeoff: a quick start, then lift-off."""
        y = ROLL * t * t
        d = max(0.0, y - LIFT_OFF)
        return Vector((0, y, CLIMB * d * d / (d + 10.0)))  # the climb starts gently

    def follow(t):
        """How far the camera is from F to the address at progress t of the takeoff, 0 to 1.

        The camera's speed is a share of the aircraft's that starts at PACE and falls to nothing
        at the end, PACE (1 - t^n), with n set so it comes to rest over the address. So it keeps
        nearly level with the aircraft at first, loses ground slowly, and the aircraft leaves the
        top of the frame about four-fifths of the way through.
        """
        dist = (shots['contact'].pos - shots['complete'].pos).length
        n = 2 * dist / (PACE * ROLL - dist)  # from the camera's travel: PACE ROLL n / (2 + n)
        return PACE * ROLL * (t * t - 2 * t ** (2 + n) / (2 + n)) / dist

    root.location = (0, 0, 0)
    root.keyframe_insert('location', frame=1)
    for f in range(fr['takeoff']['first'], fr['takeoff']['last'] + 2):
        root.location = aircraft_at(progress('takeoff', f))
        root.keyframe_insert('location', frame=f)
    root.location = (0, 0, 0)
    root.keyframe_insert('location', frame=fr['return']['first'])
    # In the loops the aircraft shakes on its wheels. The key at the route's end holds it still
    # until then.
    root.keyframe_insert('location', frame=route_end)
    for lp in loop_ranges:
        n = lp['last'] - lp['first'] + 1
        for i in range(n):
            root.location = Vector((SHAKE * 0.5 * wobble(i, n, 1), SHAKE * 0.3 * wobble(i, n, 2), SHAKE * wobble(i, n, 3)))
            root.keyframe_insert('location', frame=lp['first'] + i)
    root.location = (0, 0, 0)

    # Engines: hidden until D to E, then they slide down into place and the propellers spin up.
    # The blades speed up and fade into the disc; from then on only the disc shows, at E, at F
    # and in the takeoff.
    de = fr['skin-engines']

    def spin_up(f):
        """The propellers' speed at frame f, 0 to 1: they start after the engines are in place."""
        t = progress('skin-engines', f) if f <= de['last'] else 1.0
        return smooth((t - 0.55) / 0.45) if f >= de['first'] else 0.0

    def disc_fade(f):
        return smooth((spin_up(f) - 0.3) / 0.6)

    def blade_fade(f):
        return 1.0 - smooth((spin_up(f) - 0.4) / 0.5)

    # The fades, shared by the three engines, on the two materials.
    spin_value = bpy.data.materials['propeller disc'].node_tree.nodes['spin'].outputs[0]
    blade_alpha = bpy.data.materials['blade'].node_tree.nodes['Principled BSDF'].inputs['Alpha']
    for f in (1, *range(de['first'], de['last'] + 2)):
        spin_value.default_value = disc_fade(f)
        spin_value.keyframe_insert('default_value', frame=f)
        blade_alpha.default_value = blade_fade(f)
        blade_alpha.keyframe_insert('default_value', frame=f)
    blades_off = next(f for f in range(de['first'], de['last'] + 2) if blade_fade(f) <= 0.0)

    for k, (name, (eng, prop, parts, outline)) in enumerate(engines.items()):
        rest = eng.location.copy()
        spinner = bpy.data.objects[f'disc_{name}']
        blades = [o for o in parts if o.name == f'prop_{name}_blades']
        key_visible(parts, 1, False)
        key_visible(parts, de['first'], True)
        key_visible(blades, blades_off, False)
        angle = 0.0
        turn = k * 2 * math.pi / DISC_STREAKS / 3  # each disc's streaks a little apart, all turning alike
        turned = {}
        for f in range(de['first'], route_end + 1):
            t = progress('skin-engines', f) if f <= de['last'] else 1.0
            eng.location = rest + Vector((0, 0, 5.0 * (1 - smooth(t / 0.6))))
            eng.keyframe_insert('location', frame=f)
            if f <= blades_off:
                angle += math.radians(47) * spin_up(f)
                prop.rotation_euler = (0, angle, 0)
                prop.keyframe_insert('rotation_euler', frame=f)
            turn += DISC_STEP * disc_fade(f)
            turned[f] = turn
            spinner.rotation_euler = (0, turn, 0)
            spinner.keyframe_insert('rotation_euler', frame=f)
        # In a loop the disc goes on from where the stop's still has it, and turns by whole
        # streaks, so its last frame leads into its first.
        for lp in loop_ranges:
            n = lp['last'] - lp['first'] + 1
            start = turned[stop_frame[lp['stop']]]
            for i in range(n):
                spinner.rotation_euler = (0, start + DISC_STEP * i, 0)
                spinner.keyframe_insert('rotation_euler', frame=lp['first'] + i)
        eng.location = rest + Vector((0, 0, 5.0))
        eng.keyframe_insert('location', frame=1)
        eng.location = rest

    # Drawn and real (#28): each group's material fades in over the second half of the move into
    # the stop where it is built, and its lines fade out. The flight deck is left out of the
    # general drawings at A and B (Robert, 2026-12-07): its lines fade in over the first part of
    # the push in, before it is built at C. The engines are built as they slide down, and their
    # drawn outlines fade as they land in them. Hidden edges belong to the general drawings at A
    # and B: they fade out over the first half of the push in, so from C on no dashed line is
    # drawn over the built parts and the scene.
    bc = fr['structure-systems']

    def hidden_share(f):
        if f < bc['first']:
            return 1.0
        if f > bc['last']:
            return 0.0
        return 1 - smooth(progress('structure-systems', f) / 0.5)

    def schedule(group):
        """The group's (built, lines, hidden lines) at each frame of the route, 0 to 1."""
        into = next(m for m in move_ranges if m['to'] == BUILD[group] and m['name'] != 'return')
        out = {}
        for f in range(1, route_end + 1):
            if f < into['first']:
                t = 0.0
            elif f > into['last']:
                t = 1.0
            else:
                t = progress(into['name'], f)
            if group == 'engines':
                built, drawn = smooth(t / 0.3), 1 - smooth((t - 0.4) / 0.2)
            else:
                built = smooth((t - 0.5) / 0.5)
                drawn = 1 - built
            if group == 'systems':
                drawn *= smooth((t - 0.05) / 0.35)
            out[f] = (built, drawn, drawn * hidden_share(f))
        return out

    def key_value(socket, f, v):
        socket.default_value = v
        socket.keyframe_insert('default_value', frame=f)

    def key_alpha(group, f, drawn, hidden):
        for style in styles[group]:
            style.alpha = hidden * HIDDEN_ALPHA if style.use_dashed_line else drawn
            style.keyframe_insert('alpha', frame=f)

    built_sockets = {g: [bpy.data.materials[name].node_tree.nodes['built'].outputs[0]
                         for name, owner in owners.items() if owner == g] for g in BUILD}
    for g in BUILD:
        plan = schedule(g)
        for f, now in plan.items():
            if f > 1 and plan[f - 1] == now and plan.get(f + 1) == now:
                continue  # only the frames where it changes, and either side of them
            for socket in built_sockets[g]:
                key_value(socket, f, now[0])
            key_alpha(g, f, now[1], now[2])
    # The drawn engines go once they are built: they would only add clear layers.
    landed = next(f for f, (_, drawn, _) in schedule('engines').items() if f > de['first'] and drawn <= 0.0)
    for name, (eng, prop, parts, outline) in engines.items():
        key_visible(outline, 1, True)
        key_visible(outline, landed, False)
    # Nothing is drawn from then on, so go_to() turns Freestyle off, saving its time on every
    # later frame (it cannot be animated).
    sc['lines_until'] = landed

    # Surroundings: none at A and B; the workshop late in the push in to C, the hangar halfway from
    # D to E, the runway halfway from E to F.
    bc, ef = fr['structure-systems'], fr['engines-complete']
    workshop_on = bc['first'] + round(0.8 * (bc['last'] - bc['first'] + 2))
    hangar_on = de['first'] + round(0.5 * (de['last'] - de['first'] + 2))
    runway_on = ef['first'] + round(0.5 * (ef['last'] - ef['first'] + 2))
    for name, on, off in (('workshop', workshop_on, hangar_on), ('hangar', hangar_on, runway_on),
                          ('runway', runway_on, None)):
        key_visible(groups[name], 1, False)
        key_visible(groups[name], on, True)
        if off:
            key_visible(groups[name], off, False)
    # The blueprint blue the camera sees gives way to the workshop as it appears (a hard cut, as
    # the surroundings' are in the blockout; #33 fades them).
    blueprint = sc.world.node_tree.nodes['blueprint'].outputs[0]
    key_value(blueprint, 1, 1.0)
    key_value(blueprint, workshop_on - 1, 1.0)
    key_value(blueprint, workshop_on, 0.0)
    # Each loop in its stop's surroundings: the hangar at E, the runway at F.
    for lp in loop_ranges:
        for name in ('hangar', 'runway'):
            key_visible(groups[name], lp['first'], name == {'engines': 'hangar', 'complete': 'runway'}[lp['stop']])

    # The camera: every frame baked from the stops' shots and the moves between them.
    cam_data = bpy.data.cameras.new('camera')
    cam_data.sensor_fit = 'HORIZONTAL'
    cam_data.sensor_width = SENSOR
    cam = bpy.data.objects.new('camera', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_mode = 'QUATERNION'

    kinds = {
        'drawing-structure': ('ortho', {}),
        # The drop rises from nothing far out, is deepest as the camera passes under the wing's
        # trailing edge and through the cabin wall, and is gone again at C's eye.
        'structure-systems': ('push', {'duck': lambda e: DUCK * math.sin(
            math.pi * e ** (math.log(0.5) / math.log(DUCK_PEAK))) ** 2}),
        'systems-skin': ('path', {'ctrl': att_m @ Vector((-4.5, 1.2, 2.6))}),
        'skin-engines': ('orbit', {'centre': att_m @ Vector((0, 3.0, 2.2)), 'sweep': -1}),
        'engines-complete': ('orbit', {'centre': Vector((0, -2.0, 0)), 'sweep': 1}),
        'takeoff': ('takeoff', {'follow': follow}),
        'return': ('path', {'ctrl': Vector((0, MESSAGE_Y * 0.4, 34.0))}),
    }
    by_frame = {}
    for stop in STOPS:
        by_frame[stop_frame[stop]] = shots[stop]
    by_frame[stop_frame['complete (after return)']] = shots['complete']
    for src, dst, name, n in MOVES:
        kind, ctx = kinds[name]
        m = fr[name]
        for f in range(m['first'], m['last'] + 1):
            by_frame[f] = move_shot(kind, shots[src], shots[dst], progress(name, f), ctx)
    # In the loops the camera holds the stop's view and shakes a little about it.
    for lp in loop_ranges:
        s0 = shots[lp['stop']]
        n = lp['last'] - lp['first'] + 1
        for i in range(n):
            turn = Matrix.Rotation(SHAKE_TURN * wobble(i, n, 4), 3, 'X') @ Matrix.Rotation(SHAKE_TURN * wobble(i, n, 5), 3, 'Y')
            by_frame[lp['first'] + i] = Shot(s0.pos, (s0.rot.to_matrix() @ turn).to_quaternion(), ortho=s0.ortho,
                                             lens=s0.lens, target=s0.target)

    prev = None
    for f in range(1, sc.frame_end + 1):
        s = by_frame[f]
        rot = s.rot.copy()
        if prev is not None and rot.dot(prev) < 0:
            rot.negate()
        prev = rot
        cam.location, cam.rotation_quaternion = s.pos, rot
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
        if s.ortho:
            cam_data.type, cam_data.ortho_scale = 'ORTHO', s.ortho
            cam_data.clip_start, cam_data.clip_end = 1.0, ORTHO_DISTANCE * 3
            cam_data.keyframe_insert('ortho_scale', frame=f)
        else:
            dist = (s.target - s.pos).length if s.target is not None else 10.0
            cam_data.type, cam_data.lens = 'PERSP', s.lens
            cam_data.clip_start = max(0.03, dist - 80.0) if dist > 200 else min(0.03 * dist, 0.5)
            cam_data.clip_end = dist + 1200.0
            cam_data.keyframe_insert('lens', frame=f)
        cam_data.keyframe_insert('type', frame=f)
        cam_data.keyframe_insert('clip_start', frame=f)
        cam_data.keyframe_insert('clip_end', frame=f)

    # Check each stop's subject against the safe box, in frame coordinates.
    sx0, sx1 = (1 - SAFE[0]) / 2, (1 + SAFE[0]) / 2
    sy0, sy1 = (1 - SAFE[1]) / 2, (1 + SAFE[1]) / 2
    report = {}
    for stop in STOPS:
        sc.frame_set(stop_frame[stop])
        label, pts = subject_pts[stop]
        uv = [world_to_camera_view(sc, cam, p) for p in pts]
        x0, x1 = min(p.x for p in uv), max(p.x for p in uv)
        y0, y1 = min(p.y for p in uv), max(p.y for p in uv)
        inside = x0 >= sx0 and x1 <= sx1 and y0 >= sy0 and y1 <= sy1 and min(p.z for p in uv) > 0
        report[stop] = {
            'subject': label,
            'box': [round(x0 * FRAME[0]), round((1 - y1) * FRAME[1]), round(x1 * FRAME[0]), round((1 - y0) * FRAME[1])],
            'inside': inside,
        }
        print(f'{stop:10} {label:40} {report[stop]["box"]}  {"inside" if inside else "OUTSIDE"} the safe box')

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'timeline.json'), 'w') as fh:
        json.dump({
            'fps': sc.render.fps,
            'frames': sc.frame_end,
            'frame': FRAME,
            'safe_box': [round(sx0 * FRAME[0]), round(sy0 * FRAME[1]), round(sx1 * FRAME[0]), round(sy1 * FRAME[1])],
            'stops': stop_frame,
            'moves': move_ranges,
            'loops': loop_ranges,
            'subjects': report,
        }, fh, indent=2)

    if not a.no_render:
        stills = os.path.join(a.out, 'stills')
        os.makedirs(stills, exist_ok=True)
        for stop in a.stops:
            go_to(sc, stop_frame[stop])
            sc.render.filepath = os.path.join(stills, f'{stop}.png')
            bpy.ops.render.render(write_still=True)
            print(f'wrote {sc.render.filepath}')

    if a.frames and not a.no_render:
        write_frames(sc, a, stop_frame, fr, loop_ranges)

    if a.save:
        go_to(sc, 1)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(a.out, 'aircraft.blend'))


def write_frames(sc, a, stop_frame, fr, loop_ranges):
    """The stills, every move's frames and the loops, in the layout and manifest the frame player
    reads.

    One tier each: stills and loops at --width, moves at --move-width. A move's frames are the ones between
    its two stills, numbered from 001, and play at 24 frames a second, as rendered (#27 reviews
    them in the page). The format is in design/implementation-plan.md, "Frame player and manifest".
    """
    out = os.path.join(a.out, 'frames')
    settings = sc.render.image_settings
    settings.file_format = 'WEBP'
    settings.color_mode = 'RGB'
    settings.quality = 90

    def size(width):
        sc.render.resolution_x = width
        sc.render.resolution_y = round(width / ASPECT / 2) * 2
        line_scale(sc)

    def render(frame, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        go_to(sc, frame)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'wrote {path}')

    size(a.width)
    for stop in a.stops:
        render(stop_frame[stop], os.path.join(out, 'stills', str(a.width), f'{stop}.webp'))
    size(a.move_width)
    for name in a.moves:
        m = fr[name]
        for i, f in enumerate(range(m['first'], m['last'] + 1), start=1):
            render(f, os.path.join(out, 'moves', str(a.move_width), name, f'{i:03}.webp'))
    size(a.width)
    for lp in loop_ranges:
        if lp['stop'] not in a.loops:
            continue
        for i, f in enumerate(range(lp['first'], lp['last'] + 1), start=1):
            render(f, os.path.join(out, 'loops', str(a.width), lp['stop'], f'{i:03}.webp'))

    manifest = {
        'format': 1,
        'aspect': ASPECT,
        'tiers': {'still': [a.width], 'move': [a.move_width]},
        'stills': {stop: f'stills/{{w}}/{stop}.webp' for stop in STOPS},
        'moves': [{
            'from': src, 'to': dst,
            'frames': n - 1,
            'ms': round(n * 1000 / sc.render.fps),
            'src': f'moves/{{w}}/{name}/{{n}}.webp',
        } for src, dst, name, n in MOVES],
        'loops': [{
            'stop': lp['stop'],
            'frames': lp['last'] - lp['first'] + 1,
            'ms': round((lp['last'] - lp['first'] + 1) * 1000 / sc.render.fps),
            'src': f'loops/{{w}}/{lp["stop"]}/{{n}}.webp',
        } for lp in loop_ranges],
    }
    with open(os.path.join(out, 'manifest.json'), 'w') as fh:
        json.dump(manifest, fh, indent=2)
    print(f'wrote {os.path.join(out, "manifest.json")}')


if __name__ == '__main__':
    main()
