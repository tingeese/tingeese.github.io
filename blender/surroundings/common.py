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

    def vadd(self, a, b):
        """The sum of two vectors (sockets or tuples)."""
        vm = self.new('ShaderNodeVectorMath')
        vm.operation = 'ADD'
        self._val(vm.inputs[0], a)
        self._val(vm.inputs[1], b)
        return vm.outputs[0]

    def vscale(self, v, k):
        """A vector (socket or tuple) times k (socket or number)."""
        vm = self.new('ShaderNodeVectorMath')
        vm.operation = 'SCALE'
        self._val(vm.inputs[0], v)
        self._val(vm.inputs['Scale'], k)
        return vm.outputs[0]

    def clamp01(self, v):
        return self.ramp(v, 0.0, 1.0)

    def white(self, vec):
        """Three random numbers in 0..1, the same for every point that gives the same vec (such as a
        cell's index), as the X, Y and Z sockets of White Noise's colour, and its value."""
        w = self.new('ShaderNodeTexWhiteNoise')
        w.noise_dimensions = '3D'
        self.link(vec, w.inputs['Vector'])
        return (*self._xyz(w.outputs['Color']), w.outputs['Value'])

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
    """Poured concrete of the late 1920s, built up in layers (#81): each slab (or each object, without
    joints) its own tone, mottled within; aggregate at three sizes and air-void pits; a steel-trowel
    finish on floors inside, dusty where feet seldom go, and a weathered belt finish on pavement
    outside; hairline cracks; oil, soaked in and in drips, and tyre rubber; dirt along the floor's
    edges, at the walls; damp and standing water in low spots; and on standing faces,
    efflorescence and splashed dirt low down. Relief (joints, chips, cracks, pits, aggregate and
    the finish) is one height, displaced and bumped (DISPLACE).

    joints (along x, along y, width) cuts it into slabs with tarred joints of that width, their
    arrises chipped, as are the object's own edges; slabs 7 m or more across are taken for
    pavement poured outside (the apron and the runway), narrower ones for a floor inside. tracks
    (half spacing, half width) wears two tracks along Y either side of x = 0, where wheels run,
    dark with tyre rubber, with oil dripped along the middle. scale scales the textures' sizes."""
    n = Nodes(name)
    pw = n.coords('Object')  # world metres: the joints, tracks and heights are measured in it
    x, y, z = n._xyz(pw)
    p = n.coords('Object', scale) if scale != 1.0 else pw
    base = lin(rgb)
    outside = bool(tracks) or bool(joints and joints[0] >= 7.0)
    up = n.facing_up()

    vadd, vscale, clamp01 = n.vadd, n.vscale, n.clamp01

    # Per slab (per object without joints): three random numbers, for tone, hue and a seed that
    # moves every texture, so each slab's pattern is its own and breaks at the joints, as poured.
    if joints:
        jx, jy, jw = joints
        cell = n._combine(n.math('FLOOR', n.math('DIVIDE', x, jx)), n.math('FLOOR', n.math('DIVIDE', y, jy)), 0.0)
        white = n.new('ShaderNodeTexWhiteNoise')
        white.noise_dimensions = '3D'
        n.link(cell, white.inputs['Vector'])
        r_tone, r_hue, _ = n._xyz(white.outputs['Color'])
        seed = white.outputs['Color']
    else:
        info = n.new('ShaderNodeObjectInfo').outputs['Random']
        r_tone = info
        r_hue = n.math('FRACT', n.math('MULTIPLY', info, 7.31))
        seed = n._combine(info, r_hue, 0.0)
    sp = vadd(p, vscale(seed, 173.0))  # the seeded position

    # Tone: slab to slab (±8 %), mottled within the slab at three sizes (±8 %), weathered darker
    # in drifts (dirt worked into the surface, more outside), clouded where it cured unevenly
    # (±6 %), and the sand's speckle.
    mottle = n.fbm(sp, (0.12 * scale, 0.5 * scale, 2.2 * scale), (1.0, 0.6, 0.35))
    sand = n.noise(sp, 300.0 * scale, 2.0, 0.5)
    lum = n.math('ADD', 1.0, n.math('MULTIPLY', n.math('SUBTRACT', r_tone, 0.5), 0.16))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', n.ramp(mottle, 0.3, 0.7), 0.5), 0.16))
    grime = n.ramp(n.fbm(vadd(sp, (3.7, 8.1, 0.0)), (0.25 * scale, 1.0 * scale, 4.0 * scale), (1.0, 0.5, 0.3)), 0.5, 0.72)
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', grime, 0.16 if outside else 0.1))
    cloud = n.ramp(n.noise(vadd(sp, (1.9, 6.4, 0.0)), 3.0 * scale, 5.0, 0.62), 0.38, 0.66)
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', cloud, 0.5), 0.12))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', sand, 0.5), 0.14))

    # Aggregate at three sizes: the sand's speckle (above), grit of a few millimetres, and coarse
    # stones (6 to 20 mm) where the paste has worn off them, more outside and in the wheel tracks,
    # each stone its own shade. Air-void pits, about 3 mm, in a few cells.
    grit = n.noise(vadd(sp, (2.2, 9.6, 0.0)), 90.0 * scale, 2.0, 0.5)
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', grit, 0.5), 0.1))
    stones = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(sp, vscale(n.noise(sp, 25.0 * scale, 2.0, 0.5), 0.35)), stones.inputs['Vector'])
    stones.inputs['Scale'].default_value = 40.0 * scale
    stone_tone, stone_size, _ = n._xyz(stones.outputs['Color'])
    radius = n.math('ADD', 0.12, n.math('MULTIPLY', stone_size, 0.3))  # 3 to 10 mm, each its own (cells of 25 mm)
    stone = clamp01(n.math('DIVIDE', n.math('SUBTRACT', radius, stones.outputs['Distance']), 0.06))
    worn = n.ramp(n.noise(sp, 1.5 * scale, 3.0, 0.6), 0.45 if outside else 0.62, 0.7 if outside else 0.8)
    exposed = n.math('MULTIPLY', stone, n.math('ADD', 0.35 if outside else 0.08, n.math('MULTIPLY', worn, 0.55)))
    lum = n.math('ADD', lum, n.math('MULTIPLY', exposed, n.math('MULTIPLY', n.math('SUBTRACT', stone_tone, 0.45), 0.4)))
    voids = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(sp, (11.3, 4.7, 2.9)), voids.inputs['Vector'])
    voids.inputs['Scale'].default_value = 70.0 * scale
    pit = n.math('MULTIPLY', n.ramp(voids.outputs['Distance'], 0.12, 0.06),
                 n.ramp(n._xyz(voids.outputs['Color'])[0], 0.12, 0.08))
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', pit, 0.35))

    # The finish. Inside: a steel trowel's overlapping arcs, burnished smoother and a shade darker.
    # Outside: a belt dragged across the pour (along X), its fine ridges weathered down.
    if outside:
        across = n._combine(n.math('MULTIPLY', x, 0.03 * scale), n.math('MULTIPLY', y, scale), n.math('MULTIPLY', z, scale))
        finish = n.math('SUBTRACT', n.noise(across, 45.0, 3.0, 0.6), 0.5)
        burnish = 0.0
    else:
        # Each small cell holds two arcs about its centre, about 20 and 14 cm out; its neighbours cut
        # them short, so they read as the ends of sweeps, not as rings.
        swirl = n.new('ShaderNodeTexVoronoi')
        swirl.voronoi_dimensions = '2D'
        n.link(vadd(sp, vscale(n.noise(sp, 1.5 * scale, 2.0, 0.5), 0.15)), swirl.inputs['Vector'])
        swirl.inputs['Scale'].default_value = 2.2 * scale
        dist_c = swirl.outputs['Distance']
        arcs = n.math('MAXIMUM',
                      n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', dist_c, 0.44)), 0.03, 0.0),
                      n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', dist_c, 0.31)), 0.02, 0.0), 0.6))
        burnish = n.math('MULTIPLY', arcs, n.ramp(n.noise(sp, 1.6 * scale, 3.0, 0.55), 0.42, 0.7))
        finish = n.math('MULTIPLY', n.math('SUBTRACT', burnish, 0.5), 0.3)
        lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', burnish, 0.015))
        # Dust settled where feet seldom go: paler and drier.
        dust = n.ramp(n.fbm(vadd(sp, (7.7, 1.3, 0.0)), (0.35 * scale, 1.4 * scale, 6.0 * scale), (1.0, 0.5, 0.35)), 0.52, 0.7)
        lum = n.math('ADD', lum, n.math('MULTIPLY', dust, 0.1))
        burnish = n.math('MULTIPLY', burnish, n.math('SUBTRACT', 1.0, dust))

    # Hairline cracks across the slabs, wandering, some lengths open and dirty.
    crack = None
    if joints:
        cracks = n.new('ShaderNodeTexVoronoi')
        cracks.feature = 'DISTANCE_TO_EDGE'
        cracks.voronoi_dimensions = '2D'  # in 3D the floor slices cell walls at a slant, blurring them
        wander = vadd(vscale(n.noise(sp, 0.6 * scale, 2.0, 0.5), 0.25), vscale(n.noise(sp, 8.0 * scale, 2.0, 0.5), 0.012))
        n.link(vadd(sp, wander), cracks.inputs['Vector'])
        cracks.inputs['Scale'].default_value = 0.22 * scale
        crack = n.math('MULTIPLY', n.ramp(cracks.outputs['Distance'], 0.0016, 0.0005),  # 2 to 7 mm, with the dirt in them
                       n.ramp(n.noise(sp, 0.9 * scale, 2.0, 0.5), 0.6 if outside else 0.64, 0.68 if outside else 0.7))
        lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', crack, 0.5))

    colour = vscale(base, lum)
    warm = tuple(c * k for c, k in zip(base, (1.04, 1.0, 0.93)))
    colour = n.mix(n.math('MULTIPLY', r_hue, 0.35), colour, vscale(warm, lum))
    rough = n.math('ADD', 0.86 if outside else 0.68, n.math('MULTIPLY', n.math('SUBTRACT', mottle, 0.5), 0.12))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', burnish, 0.18))

    # Stains: oil soaked in over years, in broad soft patches, and drips, sparse, each with a halo.
    soak = n.ramp(n.noise(vadd(n.coords('Object', 0.11 * scale), (5.1, 2.3, 0.0)), 1.0, 6.0, 0.65), 0.58, 0.8)
    colour = n.mix(n.math('MULTIPLY', soak, 0.55 * stains), colour, tuple(c * 0.42 for c in warm))
    drops = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(n.coords('Object', scale), (vscale(n.noise(pw, 3.0, 2.0, 0.5), 0.4))), drops.inputs['Vector'])
    drops.inputs['Scale'].default_value = 0.9
    drop_pick, drop_size, _ = n._xyz(drops.outputs['Color'])
    reach = n.math('ADD', 0.05, n.math('MULTIPLY', drop_size, 0.22))  # 6 to 30 cm in radius
    drip = n.math('MULTIPLY', clamp01(n.math('DIVIDE', n.math('SUBTRACT', reach, drops.outputs['Distance']), reach)),
                  n.ramp(drop_pick, 0.3 * stains + 0.02, 0.3 * stains))
    drip = n.math('POWER', drip, 0.6)
    if tracks:  # on the runway, oil drips only where the aircraft run: along the middle
        drip = n.math('MULTIPLY', drip, n.ramp(n.math('ABSOLUTE', x), 3.5, 1.0))
    colour = n.mix(n.math('MULTIPLY', drip, 0.8), colour, (0.035, 0.031, 0.026))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', n.math('MAXIMUM', drip, n.math('MULTIPLY', soak, stains)), 0.3))

    if tracks:
        off, half = tracks
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('ABSOLUTE', x), off))
        lane = n.ramp(d, half, half * 0.3)
        runs = n._combine(n.math('MULTIPLY', x, 4.0), n.math('MULTIPLY', y, 0.08), 0.0)
        rubber = n.math('MULTIPLY', lane, n.ramp(n.noise(runs, 3.0, 4.0, 0.6), 0.35, 0.7))
        colour = n.mix(n.math('MULTIPLY', rubber, 0.3), colour, tuple(c * 0.3 for c in base))
        rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', rubber, 0.12))
        exposed = n.math('MAXIMUM', exposed, n.math('MULTIPLY', stone, lane))

    # Dirt along the floor's edges (the walls inside, the grass outside), from the object's own
    # bounds: within 2.5 % of its length and width of a side.
    if joints:
        gx, gy, _ = n._xyz(n.new('ShaderNodeTexCoord').outputs['Generated'])
        edge = n.math('MINIMUM', n.math('MINIMUM', gx, n.math('SUBTRACT', 1.0, gx)),
                      n.math('MINIMUM', gy, n.math('SUBTRACT', 1.0, gy)))
        near = n.math('MULTIPLY', n.ramp(edge, 0.025, 0.0),
                      n.math('MULTIPLY', up, n.ramp(n.noise(pw, 0.7, 4.0, 0.6), 0.3, 0.6)))
        colour = n.mix(n.math('MULTIPLY', near, 0.5), colour, tuple(c * k for c, k in zip(base, (0.55, 0.5, 0.42))))

    # Standing faces (plinths, column bases): efflorescence low down, from rising damp, and dirt
    # splashed up from the floor.
    stand = n.math('SUBTRACT', 1.0, up)
    salt = n.math('MULTIPLY', n.math('MULTIPLY', stand, n.ramp(z, 0.6, 0.05)),
                  n.ramp(n.noise(sp, 5.0 * scale, 5.0, 0.65), 0.5, 0.72))
    colour = n.mix(n.math('MULTIPLY', salt, 0.55), colour, lin((0.86, 0.85, 0.81)))
    splash = n.math('MULTIPLY', stand, n.ramp(z, 0.15, 0.0))
    colour = n.mix(n.math('MULTIPLY', splash, 0.4), colour, tuple(c * 0.5 for c in warm))

    # Joints: tar, weathered grey in places, a little below the surface; their arrises chipped by
    # noise along their length, as are the object's own edges (the Bevel node, through edges()).
    chip = n.math('MULTIPLY', n.edges(0.012), n.ramp(n.noise(sp, 9.0 * scale, 3.0, 0.6), 0.45, 0.6))
    joint = None
    if joints:
        def to_line(v, step):
            f = n.math('DIVIDE', v, step)
            return n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', f, n.math('ROUND', f))), step)
        dist = n.math('MINIMUM', to_line(x, jx), to_line(y, jy))
        joint = n.ramp(dist, jw / 2 + 0.0015, jw / 2 - 0.0015)
        reach = n.math('ADD', jw / 2, n.math('MULTIPLY', n.ramp(n.noise(sp, 6.0 * scale, 4.0, 0.65), 0.5, 0.78),
                                             0.045 if outside else 0.025))
        arris = clamp01(n.math('DIVIDE', n.math('SUBTRACT', reach, dist), 0.004))
        chip = n.math('MAXIMUM', chip, n.math('SUBTRACT', arris, joint))
        tar = n.mix(n.ramp(n.noise(sp, 4.0 * scale, 3.0, 0.6), 0.4, 0.75), (0.028, 0.026, 0.024),
                    tuple(c * 0.4 for c in base))
        # Tar smeared past the joint when it was poured in, worn to a ragged band, and dirt along it.
        band = n.math('ADD', jw / 2 + 0.005, n.math('MULTIPLY', n.ramp(n.noise(sp, 3.0 * scale, 4.0, 0.6), 0.4, 0.7),
                                                   0.05 if outside else 0.02))
        smear = n.math('MULTIPLY', clamp01(n.math('DIVIDE', n.math('SUBTRACT', band, dist), 0.006)),
                       n.ramp(n.noise(sp, 20.0 * scale, 3.0, 0.6), 0.35, 0.55))
        along = n.ramp(dist, 0.25 if outside else 0.12, jw / 2)
        colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', along, 0.12)))
        colour = n.mix(n.math('MULTIPLY', smear, 0.6), colour, tar)
        colour = n.mix(n.math('MULTIPLY', chip, 0.45), colour, tuple(c * 0.55 for c in warm))
        colour = n.mix(joint, colour, tar)
        rough = n.math('ADD', rough, n.math('MULTIPLY', joint, -0.25))
    else:
        colour = n.mix(n.math('MULTIPLY', chip, 0.4), colour, tuple(c * 0.6 for c in warm))

    # Water: standing in the low spots outside, smooth and dark, with damp round it; inside, damp
    # patches only. The low spots are the settlement in the height below, so they agree.
    w_scale, level = 0.09 / scale, 0.64 if outside else 0.72
    low = n.noise(pw, w_scale, 3.0, 0.5)
    damp = n.math('MULTIPLY', n.ramp(low, level - 0.08, level), up)
    colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', damp, 0.3)))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', damp, 0.25))
    wet = n.pools(pw, w_scale, level) if outside else None
    if wet is not None:
        colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', wet, 0.35)))

    # The height, about 0.5 (the surface), in units of DISPLACE metres; the joints and chips well
    # below. Settlement (the low spots) is a gentle dish; standing water is flat.
    h = n.math('ADD', 0.5, n.math('MULTIPLY', exposed, 0.12))
    h = n.math('ADD', h, n.math('MULTIPLY', finish, 0.3 if outside else 0.1))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', sand, 0.5), 0.1))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', grit, 0.5), 0.08))
    h = n.math('SUBTRACT', h, n.math('MULTIPLY', pit, 0.6))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', 0.5, low), 0.6))
    if joints:
        h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', r_tone, 0.5), 0.25))  # slabs settled unevenly
        h = n.math('SUBTRACT', h, n.math('MULTIPLY', crack, 0.8))
        h = n.math('SUBTRACT', h, n.math('MULTIPLY', joint, 1.4))
    h = n.math('SUBTRACT', h, n.math('MULTIPLY', chip, 1.2))
    if wet is not None:
        flat = 0.5 + (0.5 - level) * 0.6
        h = n.math('ADD', h, n.math('MULTIPLY', wet, n.math('SUBTRACT', flat, h)))
    n.displace(h, DISPLACE)

    bsdf = n.principled(colour, clamp01(rough))
    if wet is not None:
        n.link(wet, bsdf.inputs['Coat Weight'])
        bsdf.inputs['Coat Roughness'].default_value = 0.03
        bsdf.inputs['Coat IOR'].default_value = 1.33
    return n.finish(bsdf)


DISPLACE = 0.004  # concrete's relief, metres per unit of its height


# Where the brick stains, from the workshop's walls (workshop.py; the tests check they agree): water
# runs down from the windows' sills, centred every bay along the wall (BRICK_WINDOW, a window's
# centre along the wall's own axis, for each swizzle), and from the valley gutters at the eaves.
BRICK_SILL = 1.1
BRICK_TOP = 6.0
BRICK_BAY = 4.4
BRICK_WINDOW = {'yz': 1.8, 'xz': 0.0}
BRICK = (0.225, 0.075)  # the brick's module, along and up: 215 × 65 mm and a 10 mm joint
MORTAR_DEPTH = 0.006  # metres from the brick's face to the mortar's: the Displacement node's Scale


def brick(name, swizzle, rgb=(0.50, 0.24, 0.17)):
    """Common brick of the 1920s in stretcher bond, 215 × 65 mm with 10 mm of lime mortar, inside a
    working shop (#81), built up in layers. The bond is computed, not the Brick Texture node's, so
    each brick has its index: from it, its own tone, hue, size and a fire-flash across it, and a few
    over-burnt (clinker, dark and glossier) and a few with their faces spalled; within the brick a
    mottle, sand and dark iron specks. Its arrises are rounded and here and there chipped, as are
    the wall's own (the window reveals, through edges()). The courses are laid by hand, a little
    off true. The mortar is recessed MORTAR_DEPTH, sandy, and weathered: eroded deeper and darker in
    the lowest courses. Over it all: soot and grime darkening upward, water stains running down
    from the windows' sills and from the eaves (streaks()), efflorescence low on the wall, and
    damp and dirt at its foot. Relief is one height (1 the brick's face, 0 the mortar's), pushed in
    MORTAR_DEPTH metres, displaced and bumped (displace()).

    swizzle names the wall's plane ('xz' or 'yz', Nodes.coords()). The bricks run along the wall's
    axis plus its depth, so on the reveals, which face along the wall, they run across them."""
    n = Nodes(name)
    vadd, vscale, clamp01 = n.vadd, n.vscale, n.clamp01
    pw = n.coords('Object')  # world metres, for heights and streaks
    s, z, d = n._xyz(n.coords('Object', 1.0, swizzle))  # along the wall, up, and through it
    base = lin(rgb)
    bw, bh = BRICK

    # The bond. Courses a little off level and perpends a little off plumb, as laid by hand.
    u = n.math('ADD', n.math('ADD', s, d), n.math('MULTIPLY', n.math('SUBTRACT', n.noise(pw, 0.7, 2.0, 0.5), 0.5), 0.012))
    v = n.math('ADD', z, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(pw, 0.35, 2.0, 0.5), 0.5), 0.008))
    row = n.math('FLOOR', n.math('DIVIDE', v, bh))
    shift = n.math('MULTIPLY', n.math('FLOORED_MODULO', row, 2.0), 0.5)  # stretcher bond: half a brick
    cu = n.math('ADD', n.math('DIVIDE', u, bw), shift)
    col = n.math('FLOOR', cu)
    fu = n.math('FRACT', cu)
    fv = n.math('FRACT', n.math('DIVIDE', v, bh))
    cell = n._combine(col, row, 0.0)
    r_tone, r_hue, r_size, r_pick = n.white(cell)
    r_flash, r_spall, r_len, _ = n.white(vadd(cell, (0.0, 0.0, 7.0)))
    sp = vadd(pw, vscale(n._combine(r_tone, r_hue, r_size), 37.0))  # a position seeded per brick

    # Distance from the point to the brick's edge in metres, positive on the brick: each brick's
    # length and height its own (±2 and ±1.5 mm), so the joints vary from 6 to 14 mm.
    du = n.math('MULTIPLY', n.math('MINIMUM', fu, n.math('SUBTRACT', 1.0, fu)), bw)
    dv = n.math('MULTIPLY', n.math('MINIMUM', fv, n.math('SUBTRACT', 1.0, fv)), bh)
    du = n.math('SUBTRACT', du, n.math('ADD', 0.005, n.math('MULTIPLY', n.math('SUBTRACT', r_len, 0.5), 0.004)))
    dv = n.math('SUBTRACT', dv, n.math('ADD', 0.005, n.math('MULTIPLY', n.math('SUBTRACT', r_size, 0.5), 0.003)))
    e = n.math('MINIMUM', du, dv)
    e = n.math('ADD', e, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(sp, 60.0, 3.0, 0.6), 0.5), 0.003))  # not ruler-straight
    # Chipped arrises: the edge eaten back up to 8 mm in ragged bites, more on some bricks.
    bites = n.ramp(n.noise(sp, 45.0, 3.0, 0.6), 0.55, 0.75)
    chip = n.math('MULTIPLY', n.math('MULTIPLY', bites, n.ramp(r_pick, 0.35, 0.95)), 0.008)
    body = n.ramp(e, -0.0004, 0.0006)  # on the brick, its broken edge included
    face = n.ramp(n.math('SUBTRACT', e, chip), 0.0, 0.0025)  # on its face, rounded at the arris
    broken = clamp01(n.math('SUBTRACT', n.ramp(e, 0.0, 0.0025), face))  # where it was chipped

    # The brick's tone: each its own (±12 %) and a fire-flash across its length where it stood in
    # the kiln; mottled within, with sand and dark iron specks.
    lum = n.math('ADD', 1.0, n.math('MULTIPLY', n.math('SUBTRACT', r_tone, 0.5), 0.36))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('MULTIPLY', n.math('SUBTRACT', fu, 0.5),
                                                       n.math('SUBTRACT', r_flash, 0.5)), 0.3))
    mottle = n.fbm(sp, (12.0, 40.0, 110.0), (1.0, 0.6, 0.4))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', n.ramp(mottle, 0.32, 0.68), 0.5), 0.3))
    # Dark fire marks, in blotches across some bricks, where they touched others in the kiln.
    marks = n.math('MULTIPLY', n.ramp(n.noise(sp, 18.0, 3.0, 0.6), 0.55, 0.7), n.ramp(r_flash, 0.4, 0.9))
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', marks, 0.25))
    sand = n.noise(pw, 400.0, 2.0, 0.5)
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', sand, 0.5), 0.16))
    specks = n.new('ShaderNodeTexVoronoi')
    n.link(pw, specks.inputs['Vector'])
    specks.inputs['Scale'].default_value = 120.0
    iron = n.math('MULTIPLY', n.ramp(specks.outputs['Distance'], 0.18, 0.08),
                  n.ramp(n._xyz(specks.outputs['Color'])[0], 0.25, 0.15))
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', iron, 0.45))
    # Wire-cut: the faces dragged in fine ridges along the brick, more on some than others.
    drag = n.noise(n._combine(n.math('MULTIPLY', u, 0.08), n.math('MULTIPLY', v, 1.0), d), 220.0, 3.0, 0.6)
    drag = n.math('MULTIPLY', n.math('SUBTRACT', drag, 0.5), n.ramp(r_size, 0.2, 0.8))
    lum = n.math('ADD', lum, n.math('MULTIPLY', drag, 0.18))
    holes = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(pw, (3.3, 1.1, 5.7)), holes.inputs['Vector'])
    holes.inputs['Scale'].default_value = 60.0
    pit = n.math('MULTIPLY', n.ramp(holes.outputs['Distance'], 0.14, 0.06),
                 n.ramp(n._xyz(holes.outputs['Color'])[1], 0.3, 0.2))  # air pockets, 1 to 3 mm
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', pit, 0.35))

    # Hue: from orange through the base red to a purplish brown, brick by brick.
    orange = tuple(c * k for c, k in zip(base, (1.12, 1.0, 0.82)))
    purple = tuple(c * k for c, k in zip(base, (0.82, 0.7, 0.8)))
    tint = n.mix(n.ramp(r_hue, 0.5, 1.0), n.mix(n.ramp(r_hue, 0.0, 0.5), orange, base), purple)
    colour = vscale(tint, lum)
    # Over-burnt bricks, about one in forty: brown-purple to near black, darkest at one end, which
    # stood nearest the fire, with a sheen of glaze.
    clinker = n.ramp(r_pick, 0.03, 0.024)
    towards = n.math('ADD', 0.35, n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', fu, r_flash)), 0.9))
    burnt = n.mix(clamp01(n.math('ADD', n.math('SUBTRACT', 1.0, towards), n.math('MULTIPLY', mottle, 0.5))),
                  tuple(c * k for c, k in zip(base, (0.55, 0.42, 0.5))), lin((0.13, 0.08, 0.085)))
    burnt = vscale(burnt, n.math('ADD', 0.7, n.math('MULTIPLY', mottle, 0.6)))
    colour = n.mix(n.math('MULTIPLY', clinker, n.math('ADD', 0.45, n.math('MULTIPLY', r_tone, 0.5))), colour, burnt)
    # Spalled faces, about one in thirty: a part of the face flaked off, rougher and fresher.
    flake = n.math('MULTIPLY', n.ramp(r_spall, 0.035, 0.025), n.ramp(n.noise(sp, 9.0, 4.0, 0.6), 0.45, 0.55))
    fresh = tuple(c * k for c, k in zip(base, (1.25, 1.12, 0.95)))
    colour = n.mix(n.math('MULTIPLY', n.math('MAXIMUM', flake, broken), 0.7), colour, vscale(fresh, lum))
    rough = n.math('SUBTRACT', n.math('ADD', 0.84, n.math('MULTIPLY', n.math('SUBTRACT', mottle, 0.5), 0.1)),
                   n.math('MULTIPLY', clinker, 0.3))

    # The mortar: lime and sand, pale, gritty; eroded deeper and darker with damp and dirt in the
    # lowest courses, and in places where it was poorly struck.
    m_grit = n.noise(pw, 300.0, 2.0, 0.5)
    low = n.ramp(z, 0.9, 0.0)
    eroded = n.math('MAXIMUM', n.math('MULTIPLY', low, n.ramp(n.noise(pw, 6.0, 3.0, 0.6), 0.3, 0.6)),
                    n.ramp(n.noise(pw, 2.5, 3.0, 0.6), 0.62, 0.75))
    m_lum = n.math('ADD', 1.0, n.math('MULTIPLY', n.math('SUBTRACT', m_grit, 0.5), 0.45))
    m_lum = n.math('ADD', m_lum, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(pw, 25.0, 3.0, 0.6), 0.5), 0.3))
    m_lum = n.math('SUBTRACT', m_lum, n.math('MULTIPLY', n.math('ADD', low, eroded), 0.22))
    lumps = n.new('ShaderNodeTexVoronoi')  # unslaked lime, white, and dark grit, a few millimetres
    n.link(vadd(pw, (8.8, 0.4, 2.2)), lumps.inputs['Vector'])
    lumps.inputs['Scale'].default_value = 140.0
    lump_pick = n._xyz(lumps.outputs['Color'])[2]
    lump = n.ramp(lumps.outputs['Distance'], 0.22, 0.12)
    m_lum = n.math('ADD', m_lum, n.math('MULTIPLY', lump, n.math('SUBTRACT', n.ramp(lump_pick, 0.3, 0.7), 0.6)))
    # Shade in the joint, which displacement alone casts only where it really displaces: the
    # mortar darker next to the bricks, most under the brick above, which hangs over it.
    near = n.ramp(e, -0.004, 0.0)
    overhang = n.ramp(fv, 0.07, 0.0)  # the bed joint's upper half, at the foot of the course above
    shade = n.math('ADD', n.math('MULTIPLY', near, 0.25), n.math('MULTIPLY', overhang, 0.2))
    m_lum = n.math('MULTIPLY', m_lum, n.math('SUBTRACT', 1.0, shade))
    mortar = vscale(lin((0.62, 0.58, 0.51)), m_lum)
    colour = n.mix(body, mortar, colour)
    rough = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', 1.0, body), 0.08))

    # The wall's own arrises (the window reveals, the pilasters' corners) knocked about.
    knock = n.math('MULTIPLY', n.edges(0.02), n.ramp(n.noise(pw, 7.0, 3.0, 0.6), 0.45, 0.6))
    colour = n.mix(n.math('MULTIPLY', knock, 0.5), colour, vscale(fresh, 0.8))

    # Soot and grime: thicker upward, where the stoves' and forge's smoke hangs, in drifts; and a
    # film of grime everywhere, darker on the mortar, which holds it.
    drift = n.fbm(vadd(pw, (4.1, 7.3, 0.0)), (0.4, 1.5, 5.0), (1.0, 0.5, 0.3))
    high = n.math('POWER', n.ramp(z, 0.8, BRICK_TOP + 2.6), 1.5)  # up to the gables' peaks
    soot = n.math('MULTIPLY', high, n.ramp(drift, 0.3, 0.65))
    soot = n.math('ADD', n.math('MULTIPLY', soot, 0.5), n.math('MULTIPLY', high, 0.25))
    soot = n.math('ADD', soot, n.math('MULTIPLY', n.math('SUBTRACT', 1.0, body), n.math('ADD', 0.15, n.math('MULTIPLY', high, 0.2))))
    # Water: runs below each window's sill (the condensation off the steel sash), and from the
    # valley gutters at the eaves, carrying the grime down in dark runs.
    off = n.math('SUBTRACT', s, BRICK_WINDOW[swizzle])
    to_centre = n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', off, BRICK_BAY)), 0.5)),
                       BRICK_BAY)  # from the bay's middle to the point, 0 to BAY / 2: windows sit at BAY / 2
    beneath = n.ramp(to_centre, BRICK_BAY / 2 - 1.5, BRICK_BAY / 2 - 1.2)
    px, py, pz = n._xyz(pw)
    wide = n._combine(n.math('MULTIPLY', px, 0.4), n.math('MULTIPLY', py, 0.4), pz)  # runs 5 to 10 cm wide
    runs = n.math('ADD', n.math('MULTIPLY', n.streaks(wide, BRICK_SILL, 0.9), beneath),
                  n.math('MULTIPLY', n.streaks(wide, BRICK_TOP, 2.2), 0.6))
    runs = n.math('MULTIPLY', n.ramp(runs, 0.15, 0.55), n.ramp(n.noise(pw, 1.2, 2.0, 0.5), 0.35, 0.55))  # here and there
    soot = n.math('ADD', soot, n.math('MULTIPLY', runs, 0.4))
    grime = tuple(c * k for c, k in zip(base, (0.18, 0.17, 0.17)))
    colour = n.mix(clamp01(soot), colour, grime)
    # Efflorescence: salts left by rising damp, white bloom low on the wall, heaviest on the mortar
    # and the bricks' edges; and splashed dirt and damp at the foot.
    # Up to a ragged tide line, crusty: in patches, broken by the crystals' grain.
    bloom = n.ramp(n.fbm(vadd(pw, (9.2, 2.6, 0.0)), (1.2, 4.0, 15.0), (1.0, 0.6, 0.4)), 0.5, 0.62)
    bloom = n.math('MULTIPLY', bloom, n.ramp(n.noise(pw, 45.0, 4.0, 0.55), 0.3, 0.62))
    tide = n.math('ADD', z, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(pw, 2.0, 3.0, 0.6), 0.5), 0.5))
    salt = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(tide, 0.85, 0.6), bloom),
                  n.math('ADD', 0.4, n.math('MULTIPLY', n.math('SUBTRACT', 1.0, face), 0.6)))
    colour = n.mix(n.math('MULTIPLY', salt, 0.6), colour, lin((0.84, 0.83, 0.79)))
    foot = n.math('MULTIPLY', n.ramp(z, 0.3, 0.0), n.ramp(n.noise(pw, 3.0, 3.0, 0.6), 0.3, 0.6))
    colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', foot, 0.35)))
    rough = n.math('ADD', rough, n.math('MULTIPLY', salt, 0.06))

    # The height: 1 the brick's face, its texture and spalls below it; the broken arrises at 0.45;
    # the mortar about 0.15, gritty, eroded to 0 low down.
    hb = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', n.math('SUBTRACT', 1.0, mottle), 0.08))
    hb = n.math('SUBTRACT', hb, n.math('MULTIPLY', sand, 0.05))
    hb = n.math('SUBTRACT', hb, n.math('MULTIPLY', flake, 0.4))
    hb = n.math('SUBTRACT', hb, n.math('MULTIPLY', iron, 0.1))
    hb = n.math('SUBTRACT', hb, n.math('MULTIPLY', pit, 0.3))
    hb = n.math('ADD', hb, n.math('MULTIPLY', drag, 0.1))
    h_brick = n.math('ADD', 0.45, n.math('MULTIPLY', face, n.math('SUBTRACT', hb, 0.45)))
    h_mortar = n.math('ADD', 0.1, n.math('MULTIPLY', m_grit, 0.08))
    h_mortar = n.math('ADD', h_mortar, n.math('MULTIPLY', lump, 0.08))
    h_mortar = n.math('SUBTRACT', h_mortar, n.math('MULTIPLY', eroded, 0.1))
    h = n.math('ADD', h_mortar, n.math('MULTIPLY', body, n.math('SUBTRACT', h_brick, h_mortar)))
    h = n.math('SUBTRACT', h, n.math('MULTIPLY', knock, 0.6))
    n.displace(clamp01(h), MORTAR_DEPTH, midlevel=1.0)  # pushed in only: the face stays on the wall's plane

    return n.finish(n.principled(colour, clamp01(rough)))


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
