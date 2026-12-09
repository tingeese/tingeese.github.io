"""What the places share (#33): shapes built from points and edge vectors, and the materials of
real building stuff (concrete, brick, timber, painted steel, glass, corrugated sheet, grass), each
a simulation of the material, made from procedural textures. Nothing is drawn by hand.

Units are metres, in the world's frame: the aircraft stands at the origin, nose to +Y (north), the
span along X, Z up. Every place is built round it.
"""

import math

import bmesh
import bpy
from mathutils import Vector

import aircraft


# --- Shapes ----------------------------------------------------------------------------------------


def _object(name, bm, coll, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return aircraft.mesh_object(name, me, coll, mat)


def sheet(name, origin, u, v, thick, coll, mat):
    """A box with one corner at origin and edges u, v and thick along u × v's normal (outwards on
    the side the right hand gives), so a wall or a slab is placed by its face."""
    o, u, v = Vector(origin), Vector(u), Vector(v)
    n = u.cross(v).normalized() * thick
    bm = bmesh.new()
    corners = [o, o + u, o + u + v, o + v]
    bottom = [bm.verts.new(p) for p in corners]
    top = [bm.verts.new(p + n) for p in corners]
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, coll, mat)


def beam(name, a, b, w, d, coll, mat, up=Vector((0, 0, 1))):
    """A member of w by d section from a to b, d along the side nearest up."""
    a, b = Vector(a), Vector(b)
    axis = (b - a).normalized()
    side = axis.cross(up)
    if side.length < 1e-6:
        side = axis.cross(Vector((1, 0, 0)))
    side.normalize()
    lift = side.cross(axis).normalized()
    o = a - side * (w / 2) - lift * (d / 2)
    return _beam(name, o, b - a, side * w, lift * d, coll, mat)


def _beam(name, o, u, v, n, coll, mat):
    bm = bmesh.new()
    corners = [o, o + u, o + u + v, o + v]
    bottom = [bm.verts.new(p) for p in corners]
    top = [bm.verts.new(p + n) for p in corners]
    bm.faces.new(list(reversed(bottom)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((bottom[i], bottom[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, coll, mat)


def cylinder(name, centre, radius, height, coll, mat, segments=24):
    """An upright cylinder standing on centre."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.translate(bm, vec=Vector(centre) + Vector((0, 0, height / 2)), verts=bm.verts)
    return _object(name, bm, coll, mat)


def cone(name, apex, r_top, r_bottom, height, coll, mat, segments=24, open_bottom=True):
    """An upright cone or frustum hanging from apex, open below (a lamp's shade)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=not open_bottom, segments=segments, radius1=r_bottom, radius2=r_top,
                          depth=height)
    bmesh.ops.translate(bm, vec=Vector(apex) - Vector((0, 0, height / 2)), verts=bm.verts)
    return _object(name, bm, coll, mat)


def sphere(name, centre, radius, coll, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=radius)
    bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
    return _object(name, bm, coll, mat)


def quad(name, corners, coll, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """One face through four corners, with UVs, for decals and panes."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(Vector(p)) for p in corners])
    layer = bm.loops.layers.uv.new('UVMap')
    for loop, t in zip(f.loops, uv):
        loop[layer].uv = t
    return _object(name, bm, coll, mat)


def join(name, objs):
    """Joins objs into one object called name, to keep the outliner and the scene light."""
    if len(objs) == 1:
        objs[0].name = objs[0].data.name = name
        return objs[0]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name
    return objs[0]


def sash(name, x0, z0, w, h, cols, rows, plane, at, coll, frame_mat, glass_mat, bar=0.035, depth=0.06):
    """A steel-sash window: a frame and glazing bars in a grid of cols × rows panes, with one sheet
    of glass behind them. plane 'x' puts it in a wall facing along X at x = at, running along Y from
    x0 (so 'x0' is a y); plane 'y' in a wall facing along Y at y = at, running along X."""
    def p(s, z, off=0.0):
        return Vector((at + off, s, z)) if plane == 'x' else Vector((s, at + off, z))
    along = Vector((0, 1, 0)) if plane == 'x' else Vector((1, 0, 0))
    out = []
    for i in range(cols + 1):
        s = x0 + w * i / cols
        out.append(beam(f'{name} bar', p(s, z0), p(s, z0 + h), bar * (2 if i in (0, cols) else 1), depth, coll,
                        frame_mat, up=along))
    for j in range(rows + 1):
        z = z0 + h * j / rows
        out.append(beam(f'{name} bar', p(x0, z), p(x0 + w, z), depth, bar * (2 if j in (0, rows) else 1), coll,
                        frame_mat))
    bars = join(f'{name} frame', out)
    glass = quad(f'{name} glass', [p(x0, z0), p(x0 + w, z0), p(x0 + w, z0 + h), p(x0, z0 + h)], coll, glass_mat)
    return [bars, glass]


# --- Materials -------------------------------------------------------------------------------------


class Nodes:
    """A material's node tree, with short ways to add and link nodes."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.nt = self.m.node_tree
        self.nt.nodes.clear()
        self.out = self.new('ShaderNodeOutputMaterial')

    def new(self, kind):
        return self.nt.nodes.new(kind)

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=0.0, c=None):
        node = self.nt.nodes.new('ShaderNodeMath')
        node.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, node.inputs[i])
            else:
                node.inputs[i].default_value = v
        return node.outputs[0]

    def mix(self, fac, a, b):
        node = self.nt.nodes.new('ShaderNodeMix')
        node.data_type = 'RGBA'
        for sock, v in (('Factor', fac), ('A', a), ('B', b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, node.inputs[sock])
            else:
                node.inputs[sock].default_value = v if sock == 'Factor' else (*v, 1)
        return node.outputs['Result']

    def coords(self, mode='Object', scale=1.0, swizzle=None):
        """The texture coordinates, scaled, with axes chosen: swizzle 'xz' puts X and Z in the
        texture's x and y (a wall facing Y), 'yz' Y and Z (a wall facing X)."""
        tc = self.new('ShaderNodeTexCoord').outputs[mode]
        if swizzle:
            sep = self.new('ShaderNodeSeparateXYZ')
            self.link(tc, sep.inputs[0])
            comb = self.new('ShaderNodeCombineXYZ')
            a, b = swizzle
            self.link(sep.outputs[a.upper()], comb.inputs['X'])
            self.link(sep.outputs[b.upper()], comb.inputs['Y'])
            other = ({'X', 'Y', 'Z'} - {a.upper(), b.upper()}).pop()
            self.link(sep.outputs[other], comb.inputs['Z'])
            tc = comb.outputs[0]
        if scale != 1.0:
            vm = self.new('ShaderNodeVectorMath')
            vm.operation = 'SCALE'
            self.link(tc, vm.inputs[0])
            vm.inputs['Scale'].default_value = scale
            tc = vm.outputs[0]
        return tc

    def noise(self, vec, scale, detail=4.0, rough=0.5):
        n = self.new('ShaderNodeTexNoise')
        self.link(vec, n.inputs['Vector'])
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough
        return n.outputs['Fac']

    def ramp(self, fac, lo, hi):
        """fac mapped from lo..hi to 0..1, clamped."""
        node = self.nt.nodes.new('ShaderNodeMapRange')
        self.link(fac, node.inputs['Value'])
        node.inputs['From Min'].default_value = lo
        node.inputs['From Max'].default_value = hi
        node.clamp = True
        return node.outputs['Result']

    def bump(self, height, strength, distance=0.01):
        b = self.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = strength
        b.inputs['Distance'].default_value = distance
        self.link(height, b.inputs['Height'])
        return b.outputs['Normal']

    def _val(self, sock, v):
        """Sets or links one input socket from a plain value or an output socket."""
        if isinstance(v, bpy.types.NodeSocket):
            self.link(v, sock)
        else:
            sock.default_value = v

    def _xyz(self, vec):
        """vec split into its X, Y and Z output sockets."""
        sep = self.new('ShaderNodeSeparateXYZ')
        self.link(vec, sep.inputs[0])
        return sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']

    def _combine(self, x, y, z):
        comb = self.new('ShaderNodeCombineXYZ')
        for name, v in (('X', x), ('Y', y), ('Z', z)):
            self._val(comb.inputs[name], v)
        return comb.outputs[0]

    def fbm(self, vec, scales, weights):
        """Noise summed at several scales, each by its weight, divided by the weights' total, so
        the result stays in 0..1."""
        total = sum(weights)
        acc = None
        for scale, w in zip(scales, weights):
            term = self.math('MULTIPLY', self.noise(vec, scale, 2.0, 0.5), w / total)
            acc = term if acc is None else self.math('ADD', acc, term)
        return acc

    def box(self, make, scale, blend=0.2):
        """Box (triplanar) mapping: make(vec) -> float socket is called for the object-space
        position, scaled, projected on YZ, XZ and XY, and the three are blended by the geometry
        normal's components, each raised to 1/blend (the smaller blend, the sharper the seams)."""
        x, y, z = self._xyz(self.coords('Object', scale))
        nx, ny, nz = self._xyz(self.new('ShaderNodeNewGeometry').outputs['Normal'])
        weights = [self.math('POWER', self.math('ABSOLUTE', c), 1.0 / blend) for c in (nx, ny, nz)]
        total = self.math('ADD', self.math('ADD', weights[0], weights[1]), weights[2])
        total = self.math('MAXIMUM', total, 1e-6)
        out = None
        for proj, w in zip((self._combine(y, z, 0.0), self._combine(x, z, 0.0), self._combine(x, y, 0.0)), weights):
            term = self.math('MULTIPLY', make(proj), self.math('DIVIDE', w, total))
            out = term if out is None else self.math('ADD', out, term)
        return out

    def edges(self, radius):
        """1 on convex edges, where a bevel of radius metres turns the normal away from the face's."""
        bevel = self.new('ShaderNodeBevel')
        bevel.samples = 8
        bevel.inputs['Radius'].default_value = radius
        dot = self.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        self.link(bevel.outputs['Normal'], dot.inputs[0])
        self.link(self.new('ShaderNodeNewGeometry').outputs['Normal'], dot.inputs[1])
        return self.ramp(self.math('SUBTRACT', 1.0, dot.outputs['Value']), 0.0, 0.2)

    def cavity(self, distance):
        """1 in crevices and corners, where ambient occlusion within distance metres is dark."""
        ao = self.new('ShaderNodeAmbientOcclusion')
        ao.samples = 8
        ao.only_local = True
        ao.inputs['Distance'].default_value = distance
        return self.math('SUBTRACT', 1.0, ao.outputs['AO'])

    def facing_up(self):
        """1 on faces that look up, 0 on those that stand or hang, from the geometry normal's Z."""
        _, _, z = self._xyz(self.new('ShaderNodeNewGeometry').outputs['Normal'])
        return self.ramp(z, 0.0, 1.0)

    def streaks(self, vec, top, length):
        """Vertical runs of water or rust: noise stretched twenty times along Z, strongest just
        below the height top and fading out over length metres. Z is read from vec, so vec must be
        world height: the places' objects are built in world coordinates with identity transforms,
        so Nodes.coords('Object') is."""
        x, y, z = self._xyz(vec)
        stretched = self._combine(x, y, self.math('MULTIPLY', z, 0.05))
        runs = self.ramp(self.noise(stretched, 40.0, 3.0, 0.5), 0.4, 0.7)
        below = self.math('SUBTRACT', top, z)
        mask = self.math('MULTIPLY', self.ramp(below, 0.0, 0.05),
                         self.math('SUBTRACT', 1.0, self.ramp(below, 0.0, length)))
        return self.math('MULTIPLY', runs, mask)

    def pools(self, vec, scale, level):
        """Standing water: low-frequency noise above level, on up-facing faces only."""
        shallow = self.ramp(self.noise(vec, scale, 3.0, 0.5), level, level + 0.05)
        return self.math('MULTIPLY', shallow, self.facing_up())

    def displace(self, height, scale, midlevel=0.5):
        """Real relief: height pushes the surface by scale metres about midlevel, as bump and
        displacement together (Cycles' 'BOTH')."""
        d = self.new('ShaderNodeDisplacement')
        d.inputs['Midlevel'].default_value = midlevel
        d.inputs['Scale'].default_value = scale
        self.link(height, d.inputs['Height'])
        self.link(d.outputs['Displacement'], self.out.inputs['Displacement'])
        self.m.displacement_method = 'BOTH'

    def principled(self, colour, rough, normal=None, metallic=0.0):
        b = self.new('ShaderNodeBsdfPrincipled')
        for sock, v in (('Base Color', colour), ('Roughness', rough)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, b.inputs[sock])
            else:
                b.inputs[sock].default_value = (*v, 1) if sock == 'Base Color' else v
        b.inputs['Metallic'].default_value = metallic
        if normal is not None:
            self.link(normal, b.inputs['Normal'])
        return b

    def finish(self, shader):
        self.link(shader.outputs[0], self.out.inputs['Surface'])
        self.m.diffuse_color = (0.5, 0.5, 0.5, 1)
        return self.m


def lin(rgb):
    """An sRGB colour (0 to 1) as linear, as Blender's colours are."""
    return aircraft.srgb(rgb)


def concrete(name, rgb=(0.62, 0.61, 0.58), scale=1.0, stains=0.35, joints=None, tracks=None):
    """Poured concrete: blotched and speckled, rougher where worn, with darker oil stains. joints
    (along x, along y, width) cuts it into slabs with tarred joints, each slab a slightly different
    tone; tracks (half spacing, half width) darkens two worn tracks along Y either side of x = 0,
    where wheels run."""
    n = Nodes(name)
    p = n.coords('Object')
    base = lin(rgb)
    blotch = n.noise(p, 0.35 * scale, 6, 0.6)
    speck = n.noise(p, 40.0 * scale, 2, 0.5)
    colour = n.mix(n.ramp(blotch, 0.3, 0.7), tuple(c * 0.86 for c in base), tuple(min(1.0, c * 1.08) for c in base))
    colour = n.mix(n.math('MULTIPLY', n.ramp(speck, 0.45, 0.75), 0.25), colour, tuple(c * 0.7 for c in base))
    stain = n.ramp(n.noise(n.coords('Object', 0.11 * scale), 1.0, 8, 0.65), 0.62, 0.78)
    colour = n.mix(n.math('MULTIPLY', stain, stains), colour, (0.05, 0.045, 0.04))
    rough = n.math('ADD', 0.78, n.math('MULTIPLY', n.math('SUBTRACT', speck, 0.5), 0.2))
    height = n.math('MULTIPLY', speck, 0.3)
    if tracks:
        sep = n.new('ShaderNodeSeparateXYZ')
        n.link(p, sep.inputs[0])
        off, half = tracks
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('ABSOLUTE', sep.outputs['X']), off))
        streak = n.noise(n.coords('Object', 1.0), 1.0, 3, 0.5)
        worn = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.ramp(d, half * 0.3, half)),
                      n.ramp(streak, 0.35, 0.65))
        colour = n.mix(n.math('MULTIPLY', worn, 0.35), colour, (0.06, 0.06, 0.06))
        rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', worn, 0.15))
    if joints:
        jx, jy, jw = joints
        brick = n.new('ShaderNodeTexBrick')
        sep = n.new('ShaderNodeSeparateXYZ')
        n.link(p, sep.inputs[0])
        comb = n.new('ShaderNodeCombineXYZ')
        n.link(sep.outputs['X'], comb.inputs['X'])
        n.link(sep.outputs['Y'], comb.inputs['Y'])
        n.link(comb.outputs[0], brick.inputs['Vector'])
        brick.offset, brick.squash = 0.0, 1.0
        brick.inputs['Scale'].default_value = 1.0
        brick.inputs['Brick Width'].default_value = jx
        brick.inputs['Row Height'].default_value = jy
        brick.inputs['Mortar Size'].default_value = jw
        brick.inputs['Mortar Smooth'].default_value = 0.2
        brick.inputs['Color1'].default_value = (0.0, 0.0, 0.0, 1)
        brick.inputs['Color2'].default_value = (1.0, 1.0, 1.0, 1)
        brick.inputs['Mortar'].default_value = (0, 0, 0, 1)
        tone = n.new('ShaderNodeSeparateColor')
        n.link(brick.outputs['Color'], tone.inputs[0])
        # Each slab a little lighter or darker; the joints sealed with tar, dark but weathered, and
        # thin, so at a distance they read as a change in the surface, not as a drawn line.
        colour = n.mix(n.math('MULTIPLY', tone.outputs['Red'], 0.22), colour, tuple(c * 0.84 for c in base))
        colour = n.mix(n.math('MULTIPLY', brick.outputs['Fac'], 0.75), colour, tuple(c * 0.35 for c in base))
        height = n.math('SUBTRACT', height, n.math('MULTIPLY', brick.outputs['Fac'], 0.6))
    return n.finish(n.principled(colour, rough, n.bump(height, 0.25, 0.004)))


def brick(name, swizzle, rgb=(0.50, 0.24, 0.17)):
    """Common brick in stretcher bond, 215 × 65 mm with 10 mm of lime mortar, each brick its own
    tone; swizzle names the wall's plane ('xz' or 'yz', Nodes.coords())."""
    n = Nodes(name)
    p = n.coords('Object', 1.0, swizzle)
    b = n.new('ShaderNodeTexBrick')
    n.link(p, b.inputs['Vector'])
    b.offset, b.squash = 0.5, 1.0
    b.inputs['Scale'].default_value = 1.0
    b.inputs['Brick Width'].default_value = 0.225
    b.inputs['Row Height'].default_value = 0.075
    b.inputs['Mortar Size'].default_value = 0.010
    b.inputs['Mortar Smooth'].default_value = 0.3
    b.inputs['Bias'].default_value = 0.0
    base = lin(rgb)
    b.inputs['Color1'].default_value = (*base, 1)
    b.inputs['Color2'].default_value = (*(c * 0.72 for c in base), 1)
    b.inputs['Mortar'].default_value = (*lin((0.62, 0.60, 0.55)), 1)
    grime = n.noise(n.coords('Object', 0.6), 1.0, 5, 0.6)
    colour = n.mix(n.math('MULTIPLY', n.ramp(grime, 0.4, 0.8), 0.45), b.outputs['Color'], (0.06, 0.05, 0.04))
    speck = n.noise(p, 60.0, 2)
    height = n.math('ADD', n.math('SUBTRACT', 1.0, b.outputs['Fac']), n.math('MULTIPLY', speck, 0.15))
    return n.finish(n.principled(colour, 0.85, n.bump(height, 0.5, 0.006)))


def timber(name, rgb=(0.42, 0.29, 0.17), grain='X', painted=None):
    """Sawn timber, its grain along the axis named, darkened by handling; painted gives it a coat
    of that colour, worn through to the wood here and there."""
    n = Nodes(name)
    p = n.coords('Object')
    wave = n.new('ShaderNodeTexWave')
    n.link(p, wave.inputs['Vector'])
    wave.wave_type, wave.bands_direction = 'BANDS', grain
    wave.inputs['Scale'].default_value = 3.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 3.0
    base = lin(rgb)
    colour = n.mix(n.ramp(wave.outputs['Fac'], 0.2, 0.9), tuple(c * 0.75 for c in base), base)
    grime = n.noise(n.coords('Object', 0.8), 1.0, 5, 0.6)
    colour = n.mix(n.math('MULTIPLY', n.ramp(grime, 0.45, 0.8), 0.4), colour, tuple(c * 0.4 for c in base))
    rough = 0.7
    if painted:
        worn = n.ramp(n.noise(n.coords('Object', 3.0), 1.0, 6, 0.7), 0.66, 0.72)
        colour = n.mix(worn, lin(painted), colour)
        rough = n.math('ADD', 0.55, n.math('MULTIPLY', worn, 0.2))
    return n.finish(n.principled(colour, rough, n.bump(wave.outputs['Fac'], 0.15, 0.002)))


def paint(name, rgb, rough=0.5, metallic=0.0, wear=0.0, under=(0.35, 0.33, 0.30)):
    """A painted surface, its tone varying a little, chipped through to under where wear is above 0."""
    n = Nodes(name)
    base = lin(rgb)
    var = n.noise(n.coords('Object', 1.5), 1.0, 4, 0.5)
    colour = n.mix(n.math('MULTIPLY', var, 0.3), base, tuple(c * 0.8 for c in base))
    r = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', var, 0.5), 0.15))
    if wear:
        chip = n.ramp(n.noise(n.coords('Object', 6.0), 1.0, 8, 0.7), 0.72 - 0.1 * wear, 0.74 - 0.1 * wear)
        colour = n.mix(chip, colour, lin(under))
        r = n.math('ADD', r, n.math('MULTIPLY', chip, 0.2))
    return n.finish(n.principled(colour, r, metallic=metallic))


def steel(name, rgb=(0.20, 0.21, 0.22), rough=0.55, rust=0.15):
    """Painted structural steel, dusty on top and spotted with rust where the paint has gone."""
    return paint(name, rgb, rough, wear=rust, under=(0.30, 0.16, 0.08))


def corrugated(name, rgb, axis='Z', pitch=0.076, rough=0.5, rust=0.2, swizzle=None):
    """Corrugated sheet steel, painted: the corrugation as a bump, its ridges running along axis
    (its waves across the other wall axis), streaked with weather and rust."""
    n = Nodes(name)
    p = n.coords('Object', 1.0, swizzle)
    sep = n.new('ShaderNodeSeparateXYZ')
    n.link(p, sep.inputs[0])
    across = sep.outputs['X'] if axis in ('Z', 'Y') else sep.outputs['Y']
    ridge = n.math('SINE', n.math('MULTIPLY', across, 2 * math.pi / pitch))
    base = lin(rgb)
    streak = n.noise(n.coords('Object', 1.0), 1.0, 5, 0.6)
    colour = n.mix(n.math('MULTIPLY', n.ramp(streak, 0.35, 0.8), 0.4), base, tuple(c * 0.7 for c in base))
    rustm = n.ramp(n.noise(n.coords('Object', 4.0), 1.0, 8, 0.7), 0.75 - 0.15 * rust, 0.78 - 0.15 * rust)
    colour = n.mix(rustm, colour, lin((0.32, 0.17, 0.08)))
    shade = n.ramp(ridge, -1.0, 1.0)
    colour = n.mix(n.math('MULTIPLY', shade, 0.12), colour, tuple(c * 0.8 for c in base))
    return n.finish(n.principled(colour, rough, n.bump(ridge, 0.6, 0.015), metallic=0.2))


def glass(name, dirt=0.25, tint=(0.88, 0.92, 0.90)):
    """Thin window glass, as one sheet: it lets the light through, sun and shadow included, with
    the reflection a pane gives at a grazing angle, and dust and grime by the edges."""
    n = Nodes(name)
    lw = n.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.12
    clear = n.new('ShaderNodeBsdfTransparent')
    clear.inputs['Color'].default_value = (*lin(tint), 1)
    gloss = n.new('ShaderNodeBsdfGlossy')
    gloss.inputs['Roughness'].default_value = 0.04
    mix = n.new('ShaderNodeMixShader')
    n.link(lw.outputs['Fresnel'], mix.inputs['Fac'])
    n.link(clear.outputs[0], mix.inputs[1])
    n.link(gloss.outputs[0], mix.inputs[2])
    grime = n.ramp(n.noise(n.coords('UV', 1.0), 3.0, 6, 0.6), 0.5, 0.9)
    dust = n.new('ShaderNodeBsdfDiffuse')
    dust.inputs['Color'].default_value = (*lin((0.55, 0.52, 0.46)), 1)
    dirty = n.new('ShaderNodeMixShader')
    n.link(n.math('MULTIPLY', grime, dirt), dirty.inputs['Fac'])
    n.link(mix.outputs[0], dirty.inputs[1])
    n.link(dust.outputs[0], dirty.inputs[2])
    return n.finish(dirty)


def grass(name, scale=1.0):
    """A mown airfield: grass in patches of greener and drier, with a fine speckle, mown in broad
    stripes along the runway."""
    n = Nodes(name)
    p = n.coords('Object')
    patch = n.noise(n.coords('Object', 0.02 * scale), 1.0, 6, 0.6)
    fine = n.noise(p, 30.0 * scale, 3, 0.6)
    colour = n.mix(n.ramp(patch, 0.3, 0.75), lin((0.24, 0.32, 0.13)), lin((0.42, 0.44, 0.20)))
    colour = n.mix(n.math('MULTIPLY', n.ramp(fine, 0.3, 0.8), 0.5), colour, lin((0.16, 0.22, 0.09)))
    sep = n.new('ShaderNodeSeparateXYZ')
    n.link(p, sep.inputs[0])
    stripe = n.math('SINE', n.math('MULTIPLY', sep.outputs['X'], 2 * math.pi / 12.0))
    colour = n.mix(n.math('MULTIPLY', n.ramp(stripe, -0.2, 0.2), 0.10), colour, lin((0.50, 0.52, 0.30)))
    return n.finish(n.principled(colour, 0.9, n.bump(fine, 0.4, 0.02)))


def lamp_glow(name, watts=40.0, rgb=(1.0, 0.82, 0.58)):
    """An incandescent bulb, seen lit."""
    n = Nodes(name)
    e = n.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*rgb, 1)
    e.inputs['Strength'].default_value = watts
    return n.finish(e)


def point_lamp(name, at, watts, coll, radius=0.06, rgb=(1.0, 0.80, 0.55)):
    """A bulb's light: a small sphere light, warm."""
    light = bpy.data.lights.new(name, 'POINT')
    light.energy = watts
    light.shadow_soft_size = radius
    light.color = rgb
    o = bpy.data.objects.new(name, light)
    o.location = at
    coll.objects.link(o)
    return o


def area_lamp(name, at, size, watts, coll, aim=Vector((0, 0, -1)), portal=False):
    """A soft rectangular light at at, facing aim; as a portal it lights nothing itself but shows
    Cycles where the sky comes in, at a window or an open door."""
    light = bpy.data.lights.new(name, 'AREA')
    light.shape = 'RECTANGLE'
    light.size, light.size_y = size
    light.energy = watts
    if portal:
        light.cycles.is_portal = True
    o = bpy.data.objects.new(name, light)
    o.location = at
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(aim).to_track_quat('-Z', 'Y')
    coll.objects.link(o)
    return o


def wall(name, plane, at, out, s0, s1, top, coll, mat, openings=(), sill=1.0, head=4.0, thick=0.35, z0=0.0):
    """A wall in the plane x = at (plane 'x', running along Y from s0 to s1) or y = at (plane 'y',
    running along X), from z0 to top, thick outwards (out: +1 or -1, the side away from the room),
    with window openings [(s_start, s_end)] from sill to head. Returns its pieces."""
    def piece(n, a, b, z_lo, z_hi):
        c = at + out * thick / 2
        if plane == 'x':
            return aircraft.box(n, (thick, b - a, z_hi - z_lo), (c, (a + b) / 2, (z_lo + z_hi) / 2), coll, mat)
        return aircraft.box(n, (b - a, thick, z_hi - z_lo), ((a + b) / 2, c, (z_lo + z_hi) / 2), coll, mat)
    if not openings:
        return [piece(name, s0, s1, z0, top)]
    out_pieces = [piece(f'{name} base', s0, s1, z0, sill), piece(f'{name} head', s0, s1, head, top)]
    edges = [s0] + [v for o in sorted(openings) for v in o] + [s1]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a > 1e-3:
            out_pieces.append(piece(f'{name} pier', a, b, sill, head))
    return out_pieces


def prism(name, tri, plane, at, thick, coll, mat):
    """A triangle of wall [(s, z) × 3] in the plane x = at ('x', s along Y) or y = at ('y'),
    thick along the plane's axis from at."""
    bm = bmesh.new()
    def p(s, z, d):
        return Vector((at + d, s, z)) if plane == 'x' else Vector((s, at + d, z))
    a = [bm.verts.new(p(s, z, 0.0)) for s, z in tri]
    b = [bm.verts.new(p(s, z, thick)) for s, z in tri]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((a[i], b[i], b[j], a[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, coll, mat)
