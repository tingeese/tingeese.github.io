"""What the places share (#33): shapes built from points and edge vectors, and the materials of
real building stuff (concrete, asphalt, brick, timber, painted steel, glass, corrugated sheet, grass), each
a simulation of the material, made from procedural textures. Nothing is drawn by hand.

Units are metres, in the world's frame: the aircraft stands at the origin, nose to +Y (north), the
span along X, Z up. Every place is built round it.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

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


def field(name, x0, y0, x1, y1, coll, mat, half=3000.0, z=-0.02, lap=0.1):
    """A flat field at z, half metres each way from the origin, open under the pavement laid on it
    from (x0, y0) to (x1, y1) but for lap metres inside its edges: the pavement's relief goes down
    past z (asphalt()), and the field would show through its ruts."""
    xs = (-half, x0 + lap, x1 - lap, half)
    ys = (-half, y0 + lap, y1 - lap, half)
    bm = bmesh.new()
    v = [[bm.verts.new((x, y, z)) for x in xs] for y in ys]
    for j in range(3):
        for i in range(3):
            if (i, j) != (1, 1):
                bm.faces.new((v[j][i], v[j][i + 1], v[j + 1][i + 1], v[j + 1][i]))
    return _object(name, bm, coll, mat)


def unbury(pieces):
    """Takes out the faces of pieces (a wall()'s boxes) that lie against another piece, cutting each
    piece at the others' edges first. Displaced (adaptive()), two such faces draw apart and open a
    slit between the pieces; without them the pieces' outer faces meet and move as one."""
    boxes = [[[f(v.co[a] for v in o.data.vertices) for a in range(3)] for f in (min, max)] for o in pieces]
    for o in pieces:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        others = [b for p, b in zip(pieces, boxes) if p is not o]
        for a in range(3):
            across = Vector([float(i == a) for i in range(3)])
            lo, hi = min(v.co[a] for v in bm.verts), max(v.co[a] for v in bm.verts)
            for at in sorted({round(b[a], 5) for box in others for b in box}):
                if lo + 1e-4 < at < hi - 1e-4:
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                           plane_co=across * at, plane_no=across)
        bm.normal_update()
        buried = []
        for f in bm.faces:
            p = f.calc_center_median() + f.normal * 1e-3  # just off the face: in another piece?
            if any(all(box[0][i] < p[i] < box[1][i] for i in range(3)) for box in others):
                buried.append(f)
        bmesh.ops.delete(bm, geom=buried, context='FACES')
        bm.to_mesh(o.data)
        bm.free()


ADAPTIVE_TILE = 1.0  # metres: the faces adaptive() cuts a surface into, which each subdivide to the level cap
DICED_AT = 1280  # pixels: the widest frame whose relief is cut to faces of adaptive()'s dicing (dice())


def adaptive(obj, dicing=1.0, max_level=8):
    """Gives obj's material real relief (Nodes.displace()) where the camera is close: a simple
    subdivision, which keeps its shape, done by Cycles at render time to faces dicing pixels
    across. Only for surfaces a resting camera is close to.

    max_level caps how often a face may be halved, which caps the memory. It is the scene's setting
    (Blender has none by object), counted from the mesh's own faces: a whole runway as one face
    would stop at pieces 5 m long. So obj is first cut into faces of ADAPTIVE_TILE, without changing
    its shape; level 8 of those is 4 mm. dicing is for a frame up to DICED_AT wide: dice() sets
    it for the frame's width, here and whenever the width changes. Returns the modifier."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    spans = [(min(v.co[a] for v in bm.verts), max(v.co[a] for v in bm.verts)) for a in range(3)]
    for a in sorted(range(3), key=lambda a: spans[a][0] - spans[a][1]):  # the longest first: fewer faces to cut
        lo, hi = spans[a]
        n = math.ceil((hi - lo) / ADAPTIVE_TILE - 1e-6)
        across = Vector([float(i == a) for i in range(3)])
        for k in range(1, n):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                                   plane_co=across * (lo + (hi - lo) * k / n), plane_no=across)
    bm.to_mesh(obj.data)
    bm.free()
    m = obj.modifiers.new('relief', 'SUBSURF')
    m.subdivision_type = 'SIMPLE'
    m.levels = 0  # the viewport's; Cycles dices for itself
    m.use_adaptive_subdivision = True
    m.adaptive_space = 'PIXEL'
    obj['dicing'] = dicing
    m.adaptive_pixel_size = dicing * dicing_scale(bpy.context.scene)
    bpy.context.scene.cycles.max_subdivisions = max_level
    return m


def dicing_scale(scene):
    """How much coarser than its own dicing a surface's relief is cut at the scene's frame width: not
    at all up to DICED_AT, and in proportion beyond it."""
    return max(1.0, scene.render.resolution_x / DICED_AT)


def dice(scene):
    """Sets the dicing of every surface with relief (adaptive()) for the scene's frame width, to be
    called when the width changes. The dicing is in pixels, so a frame twice as wide would ask for
    four times the faces: at 2560 px the apron, so cut, was left out of the render with no error, and
    the build needed more memory than the machine had (#35). A frame wider than DICED_AT is cut to
    the faces a frame that wide has instead: at 2560 px, two pixels across."""
    k = dicing_scale(scene)
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF' and m.use_adaptive_subdivision:
                m.adaptive_pixel_size = o.get('dicing', 1.0) * k


def tube(name, a, b, radius, coll, mat, segments=12):
    """A round bar or a cylinder from a to b, smooth round its side."""
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=(b - a).length)
    turn = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ turn, verts=bm.verts)
    for f in bm.faces:
        f.smooth = len(f.verts) == 4
    return _object(name, bm, coll, mat)


def pipe(name, pts, radius, coll, mat, segments=8):
    """A round pipe, hose or rope through pts, its bends filled with balls: one object."""
    pts = [Vector(p) for p in pts]
    out = [tube(name, a, b, radius, coll, mat, segments) for a, b in zip(pts, pts[1:])]
    out += [sphere(name, p, radius, coll, mat) for p in pts[1:-1]]
    return join(name, out)


def ring(name, centre, axis, radius, thick, coll, mat, segments=32, sides=8):
    """A ring of round section (a tyre, a wheel's rim, a coil of hose) about axis."""
    turn = Vector(axis).to_track_quat('Z', 'Y').to_matrix()
    bm = bmesh.new()
    rows = []
    for i in range(segments):
        t = 2 * math.pi * i / segments
        out = Vector((math.cos(t), math.sin(t), 0))
        rows.append([bm.verts.new(Vector(centre) + turn @ (out * (radius + thick * math.cos(u)) + Vector((0, 0, thick * math.sin(u)))))
                     for u in (2 * math.pi * j / sides for j in range(sides))])
    for i in range(segments):
        for j in range(sides):
            a, b = rows[i], rows[(i + 1) % segments]
            bm.faces.new((a[j], b[j], b[(j + 1) % sides], a[(j + 1) % sides])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _object(name, bm, coll, mat)


def moved(objs, at, turn=0.0):
    """Moves objs, built round the origin, to at, turned about Z by turn radians: in their meshes, so
    their coordinates stay the world's, which the materials read. Returns objs."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(turn, 4, 'Z')
    for o in objs:
        o.data.transform(m)
    return objs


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
    # A second UV map counting the panes, 0..cols across and 0..rows up, for glass() to tell one
    # pane from the next and where in its pane a point is.
    panes = glass.data.uv_layers.new(name='panes')
    for d, t in zip(panes.data, ((0, 0), (cols, 0), (cols, rows), (0, rows))):
        d.uv = t
    glass.data.uv_layers.active = glass.data.uv_layers['UVMap']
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

    def mark(self, name, sock):
        """Names sock's node, for the tests to find it and read its value. Returns sock."""
        sock.node.name = sock.node.label = name
        return sock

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
        """fac mapped from lo..hi (numbers or sockets) to 0..1, clamped."""
        node = self.nt.nodes.new('ShaderNodeMapRange')
        self.link(fac, node.inputs['Value'])
        self._val(node.inputs['From Min'], lo)
        self._val(node.inputs['From Max'], hi)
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

    def edges(self, radius, width=0.2):
        """1 on convex edges, where a bevel of radius metres turns the normal away from the face's
        (by width, as 1 - cos, or more: the larger width, the more gradually it fades in from the
        face, up to 0.29 at a right-angled edge)."""
        bevel = self.new('ShaderNodeBevel')
        bevel.samples = 8
        bevel.inputs['Radius'].default_value = radius
        dot = self.new('ShaderNodeVectorMath')
        dot.operation = 'DOT_PRODUCT'
        self.link(bevel.outputs['Normal'], dot.inputs[0])
        self.link(self.new('ShaderNodeNewGeometry').outputs['Normal'], dot.inputs[1])
        return self.ramp(self.math('SUBTRACT', 1.0, dot.outputs['Value']), 0.0, width)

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


def concrete(name, rgb=(0.62, 0.61, 0.58), stains=0.35, joints=None, walks=(), oiled=()):
    """Poured concrete of the late 1920s, built up in layers (#81): each slab (or each object, without
    joints) its own tone, mottled within; aggregate at three sizes and air-void pits; a steel-trowel
    finish, dusty where feet seldom go; hairline cracks; oil, soaked in and in drips; dirt along the
    floor's edges, at the walls; damp in low spots; and on standing faces, efflorescence and splashed
    dirt low down. Relief (joints, chips, cracks, pits, aggregate and the finish) is one height,
    displaced and bumped (DISPLACE). It is the buildings' concrete: the pavement outside is asphalt().

    joints (along x, along y, width) cuts it into slabs with tarred joints of that width, their
    arrises chipped, as are the object's own edges.

    walks [((x, y), (x, y), width)] are the ways people take across a floor (#82): the dust gone, the
    surface darkened by boots, scuffed along the way. oiled [(x, y, radius, strength)] are places
    where oil has dripped and been trodden in. Both are dull: seen along the floor against the windows, as
    D sees them, a polished stain shines as bright as the concrete round it and is lost."""
    n = Nodes(name)
    p = n.coords('Object')  # world metres: the joints and heights are measured in it
    x, y, z = n._xyz(p)
    base = lin(rgb)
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
    # in drifts (dirt worked into the surface), clouded where it cured unevenly
    # (±6 %), and the sand's speckle.
    mottle = n.fbm(sp, (0.12, 0.5, 2.2), (1.0, 0.6, 0.35))
    sand = n.noise(sp, 300.0, 2.0, 0.5)
    lum = n.math('ADD', 1.0, n.math('MULTIPLY', n.math('SUBTRACT', r_tone, 0.5), 0.16))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', n.ramp(mottle, 0.3, 0.7), 0.5), 0.16))
    grime = n.ramp(n.fbm(vadd(sp, (3.7, 8.1, 0.0)), (0.25, 1.0, 4.0), (1.0, 0.5, 0.3)), 0.5, 0.72)
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', grime, 0.1))
    cloud = n.ramp(n.noise(vadd(sp, (1.9, 6.4, 0.0)), 3.0, 5.0, 0.62), 0.38, 0.66)
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', cloud, 0.5), 0.12))
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', sand, 0.5), 0.14))

    # Aggregate at three sizes: the sand's speckle (above), grit of a few millimetres, and coarse
    # stones (6 to 20 mm) where the paste has worn off them,
    # each its own shade. Air-void pits, about 3 mm, in a few cells.
    grit = n.noise(vadd(sp, (2.2, 9.6, 0.0)), 90.0, 2.0, 0.5)
    lum = n.math('ADD', lum, n.math('MULTIPLY', n.math('SUBTRACT', grit, 0.5), 0.1))
    stones = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(sp, vscale(n.noise(sp, 25.0, 2.0, 0.5), 0.35)), stones.inputs['Vector'])
    stones.inputs['Scale'].default_value = 40.0
    stone_tone, stone_size, _ = n._xyz(stones.outputs['Color'])
    radius = n.math('ADD', 0.12, n.math('MULTIPLY', stone_size, 0.3))  # 3 to 10 mm, each its own (cells of 25 mm)
    stone = clamp01(n.math('DIVIDE', n.math('SUBTRACT', radius, stones.outputs['Distance']), 0.06))
    worn = n.ramp(n.noise(sp, 1.5, 3.0, 0.6), 0.62, 0.8)
    exposed = n.math('MULTIPLY', stone, n.math('ADD', 0.08, n.math('MULTIPLY', worn, 0.55)))
    lum = n.math('ADD', lum, n.math('MULTIPLY', exposed, n.math('MULTIPLY', n.math('SUBTRACT', stone_tone, 0.45), 0.4)))
    voids = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(sp, (11.3, 4.7, 2.9)), voids.inputs['Vector'])
    voids.inputs['Scale'].default_value = 70.0
    pit = n.math('MULTIPLY', n.ramp(voids.outputs['Distance'], 0.12, 0.06),
                 n.ramp(n._xyz(voids.outputs['Color'])[0], 0.12, 0.08))
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', pit, 0.35))

    # The finish: a steel trowel's overlapping arcs, burnished smoother and a shade darker.
    # Each small cell holds two arcs about its centre, about 20 and 14 cm out; its neighbours cut
    # them short, so they read as the ends of sweeps, not as rings.
    swirl = n.new('ShaderNodeTexVoronoi')
    swirl.voronoi_dimensions = '2D'
    n.link(vadd(sp, vscale(n.noise(sp, 1.5, 2.0, 0.5), 0.15)), swirl.inputs['Vector'])
    swirl.inputs['Scale'].default_value = 2.2
    dist_c = swirl.outputs['Distance']
    arcs = n.math('MAXIMUM',
                  n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', dist_c, 0.44)), 0.03, 0.0),
                  n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', dist_c, 0.31)), 0.02, 0.0), 0.6))
    burnish = n.math('MULTIPLY', arcs, n.ramp(n.noise(sp, 1.6, 3.0, 0.55), 0.42, 0.7))
    finish = n.math('MULTIPLY', n.math('SUBTRACT', burnish, 0.5), 0.3)
    lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', burnish, 0.015))
    # Dust settled where feet seldom go: paler and drier.
    dust = n.ramp(n.fbm(vadd(sp, (7.7, 1.3, 0.0)), (0.35, 1.4, 6.0), (1.0, 0.5, 0.35)), 0.52, 0.7)
    lum = n.math('ADD', lum, n.math('MULTIPLY', dust, 0.1))
    burnish = n.math('MULTIPLY', burnish, n.math('SUBTRACT', 1.0, dust))

    # Hairline cracks across the slabs, wandering, some lengths open and dirty.
    crack = None
    if joints:
        cracks = n.new('ShaderNodeTexVoronoi')
        cracks.feature = 'DISTANCE_TO_EDGE'
        cracks.voronoi_dimensions = '2D'  # in 3D the floor slices cell walls at a slant, blurring them
        wander = vadd(vscale(n.noise(sp, 0.6, 2.0, 0.5), 0.25), vscale(n.noise(sp, 8.0, 2.0, 0.5), 0.012))
        n.link(vadd(sp, wander), cracks.inputs['Vector'])
        cracks.inputs['Scale'].default_value = 0.22
        crack = n.math('MULTIPLY', n.ramp(cracks.outputs['Distance'], 0.0016, 0.0005),  # 2 to 7 mm, with the dirt in them
                       n.ramp(n.noise(sp, 0.9, 2.0, 0.5), 0.64, 0.7))
        lum = n.math('SUBTRACT', lum, n.math('MULTIPLY', crack, 0.5))

    colour = vscale(base, lum)
    warm = tuple(c * k for c, k in zip(base, (1.04, 1.0, 0.93)))
    colour = n.mix(n.math('MULTIPLY', r_hue, 0.35), colour, vscale(warm, lum))
    rough = n.math('ADD', 0.68, n.math('MULTIPLY', n.math('SUBTRACT', mottle, 0.5), 0.12))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', burnish, 0.18))

    # Stains: oil soaked in over years, in broad soft patches, and drips, sparse, each with a halo.
    soak = n.ramp(n.noise(vadd(n.coords('Object', 0.11), (5.1, 2.3, 0.0)), 1.0, 6.0, 0.65), 0.58, 0.8)
    colour = n.mix(n.math('MULTIPLY', soak, 0.55 * stains), colour, tuple(c * 0.42 for c in warm))
    drops = n.new('ShaderNodeTexVoronoi')
    n.link(vadd(p, vscale(n.noise(p, 3.0, 2.0, 0.5), 0.4)), drops.inputs['Vector'])
    drops.inputs['Scale'].default_value = 0.9
    drop_pick, drop_size, _ = n._xyz(drops.outputs['Color'])
    reach = n.math('ADD', 0.05, n.math('MULTIPLY', drop_size, 0.22))  # 6 to 30 cm in radius
    drip = n.math('MULTIPLY', clamp01(n.math('DIVIDE', n.math('SUBTRACT', reach, drops.outputs['Distance']), reach)),
                  n.ramp(drop_pick, 0.3 * stains + 0.02, 0.3 * stains))
    drip = n.math('POWER', drip, 0.6)
    colour = n.mix(n.math('MULTIPLY', drip, 0.8), colour, (0.035, 0.031, 0.026))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', n.math('MAXIMUM', drip, n.math('MULTIPLY', soak, stains)), 0.3))

    dull = 0.0
    if walks:
        ragged = n.math('MULTIPLY', n.math('SUBTRACT', n.fbm(p, (0.6, 2.5, 11.0), (1.0, 0.6, 0.35)), 0.5), 1.3)
        walked = 0.0
        for (ax, ay), (bx, by), width in walks:
            long = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / long, (by - ay) / long
            dx, dy = n.math('SUBTRACT', x, ax), n.math('SUBTRACT', y, ay)
            s = n.math('ADD', n.math('MULTIPLY', dx, ux), n.math('MULTIPLY', dy, uy))
            over = n.math('SUBTRACT', s, n.math('MINIMUM', n.math('MAXIMUM', s, 0.0), long))  # past either end
            off = n.math('SUBTRACT', n.math('MULTIPLY', dy, ux), n.math('MULTIPLY', dx, uy))
            d = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', off, off), n.math('MULTIPLY', over, over)))
            walked = n.math('MAXIMUM', walked, n.ramp(n.math('ADD', n.math('DIVIDE', d, width / 2), ragged), 1.25, 0.35))
        n.mark('walked', walked)
        scuff = n.ramp(n.noise(vadd(p, (4.4, 8.8, 0.0)), 7.0, 5.0, 0.7), 0.45, 0.7)
        worn_to = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', walked, n.math('ADD', 0.34, n.math('MULTIPLY', scuff, 0.2))))
        colour = vscale(colour, worn_to)
        dull = n.math('MULTIPLY', walked, 0.6)
    if oiled:
        spilt = 0.0
        for cx, cy, r, strength in oiled:
            dx, dy = n.math('SUBTRACT', x, cx), n.math('SUBTRACT', y, cy)
            d = n.math('DIVIDE', n.math('SQRT', n.math('ADD', n.math('MULTIPLY', dx, dx), n.math('MULTIPLY', dy, dy))), r)
            d = n.math('ADD', d, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(vadd(p, (cx, cy, 2.0)), 2.2 / r, 5.0, 0.65), 0.5), 1.3))
            spots = n.math('MULTIPLY', n.ramp(d, 1.5, 0.7), n.ramp(n.noise(vadd(p, (cy, cx, 5.0)), 16.0, 3.0, 0.6), 0.56, 0.63))
            spilt = n.math('MAXIMUM', spilt, n.math('MULTIPLY', n.math('MAXIMUM', n.ramp(d, 1.0, 0.45), n.math('MULTIPLY', spots, 0.8)), strength))
        n.mark('oiled', spilt)
        colour = n.mix(n.math('MULTIPLY', spilt, 0.85), colour, (0.035, 0.031, 0.026))
        dull = n.math('MAXIMUM', dull, spilt)

    # Dirt along the floor's edges, at the walls, from the object's own bounds: within 2.5 % of its
    # length and width of a side.
    if joints:
        gx, gy, _ = n._xyz(n.new('ShaderNodeTexCoord').outputs['Generated'])
        edge = n.math('MINIMUM', n.math('MINIMUM', gx, n.math('SUBTRACT', 1.0, gx)),
                      n.math('MINIMUM', gy, n.math('SUBTRACT', 1.0, gy)))
        near = n.math('MULTIPLY', n.ramp(edge, 0.025, 0.0),
                      n.math('MULTIPLY', up, n.ramp(n.noise(p, 0.7, 4.0, 0.6), 0.3, 0.6)))
        colour = n.mix(n.math('MULTIPLY', near, 0.5), colour, tuple(c * k for c, k in zip(base, (0.55, 0.5, 0.42))))

    # Standing faces (plinths, column bases): efflorescence low down, from rising damp, and dirt
    # splashed up from the floor.
    stand = n.math('SUBTRACT', 1.0, up)
    salt = n.math('MULTIPLY', n.math('MULTIPLY', stand, n.ramp(z, 0.6, 0.05)),
                  n.ramp(n.noise(sp, 5.0, 5.0, 0.65), 0.5, 0.72))
    colour = n.mix(n.math('MULTIPLY', salt, 0.55), colour, lin((0.86, 0.85, 0.81)))
    splash = n.math('MULTIPLY', stand, n.ramp(z, 0.15, 0.0))
    colour = n.mix(n.math('MULTIPLY', splash, 0.4), colour, tuple(c * 0.5 for c in warm))

    # Joints: tar, weathered grey in places, a little below the surface; their arrises chipped by
    # noise along their length, as are the object's own edges (the Bevel node, through edges()).
    chip = n.math('MULTIPLY', n.edges(0.012), n.ramp(n.noise(sp, 9.0, 3.0, 0.6), 0.45, 0.6))
    joint = None
    if joints:
        def to_line(v, step):
            f = n.math('DIVIDE', v, step)
            return n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', f, n.math('ROUND', f))), step)
        dist = n.math('MINIMUM', to_line(x, jx), to_line(y, jy))
        joint = n.ramp(dist, jw / 2 + 0.0015, jw / 2 - 0.0015)
        reach = n.math('ADD', jw / 2, n.math('MULTIPLY', n.ramp(n.noise(sp, 6.0, 4.0, 0.65), 0.5, 0.78), 0.025))
        arris = clamp01(n.math('DIVIDE', n.math('SUBTRACT', reach, dist), 0.004))
        chip = n.math('MAXIMUM', chip, n.math('SUBTRACT', arris, joint))
        tar = n.mix(n.ramp(n.noise(sp, 4.0, 3.0, 0.6), 0.4, 0.75), (0.028, 0.026, 0.024),
                    tuple(c * 0.4 for c in base))
        # Tar smeared past the joint when it was poured in, worn to a ragged band, and dirt along it.
        band = n.math('ADD', jw / 2 + 0.005, n.math('MULTIPLY', n.ramp(n.noise(sp, 3.0, 4.0, 0.6), 0.4, 0.7), 0.02))
        smear = n.math('MULTIPLY', clamp01(n.math('DIVIDE', n.math('SUBTRACT', band, dist), 0.006)),
                       n.ramp(n.noise(sp, 20.0, 3.0, 0.6), 0.35, 0.55))
        along = n.ramp(dist, 0.12, jw / 2)
        colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', along, 0.12)))
        colour = n.mix(n.math('MULTIPLY', smear, 0.6), colour, tar)
        colour = n.mix(n.math('MULTIPLY', chip, 0.45), colour, tuple(c * 0.55 for c in warm))
        colour = n.mix(joint, colour, tar)
        rough = n.math('ADD', rough, n.math('MULTIPLY', joint, -0.25))
    else:
        colour = n.mix(n.math('MULTIPLY', chip, 0.4), colour, tuple(c * 0.6 for c in warm))

    # Damp patches in the low spots, which are the settlement in the height below, so they agree.
    level = 0.72
    low = n.noise(p, 0.09, 3.0, 0.5)
    damp = n.math('MULTIPLY', n.ramp(low, level - 0.08, level), up)
    colour = vscale(colour, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', damp, 0.3)))
    rough = n.math('SUBTRACT', rough, n.math('MULTIPLY', damp, 0.25))

    # The height, about 0.5 (the surface), in units of DISPLACE metres; the joints and chips well
    # below. Settlement (the low spots) is a gentle dish.
    h = n.math('ADD', 0.5, n.math('MULTIPLY', exposed, 0.12))
    h = n.math('ADD', h, n.math('MULTIPLY', finish, 0.1))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', sand, 0.5), 0.1))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', grit, 0.5), 0.08))
    h = n.math('SUBTRACT', h, n.math('MULTIPLY', pit, 0.6))
    h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', 0.5, low), 0.6))
    if joints:
        h = n.math('ADD', h, n.math('MULTIPLY', n.math('SUBTRACT', r_tone, 0.5), 0.25))  # slabs settled unevenly
        h = n.math('SUBTRACT', h, n.math('MULTIPLY', crack, 0.8))
        h = n.math('SUBTRACT', h, n.math('MULTIPLY', joint, 1.4))
    h = n.math('SUBTRACT', h, n.math('MULTIPLY', chip, 1.2))
    n.displace(h, DISPLACE)

    bsdf = n.principled(colour, clamp01(rough))
    if walks or oiled:
        n.link(n.math('SUBTRACT', 0.5, n.math('MULTIPLY', dull, 0.4)), bsdf.inputs['Specular IOR Level'])
    return n.finish(bsdf)


DISPLACE = 0.004  # concrete's relief, metres per unit of its height


ASPHALT_DEPTH = 0.03  # metres from the asphalt's top to the floor of its deepest ruts: the Displacement node's Scale
ASPHALT_LANE = 3.3  # the width of the strips the asphalt was laid in, along Y, metres


def contacts():
    """Where the tyres of the aircraft at rest touch the ground, (x, y): the main wheels' and the
    tailwheel's."""
    from engines import layout  # it imports aircraft, which imports this package: read at call time
    x, y = layout.WHEELS
    tail_y, tail_z, _ = aircraft.TAILWHEEL  # in the level airframe, which is pitched about the main wheels' axle
    back, up = tail_y - aircraft.WHEEL_Y, tail_z - aircraft.WHEEL_R
    return [(-x, y), (x, y),
            (0.0, aircraft.WHEEL_Y + back * math.cos(aircraft.PITCH) - up * math.sin(aircraft.PITCH))]


def asphalt(name, rgb=(0.17, 0.17, 0.16), tracks=None, aged=False, bays=None, oiled=(), spilt=()):
    """Tar and asphalt pavement of the late 1920s, heavily worn (#81; Robert, 2026-12-09: the apron
    and the runway are cracked and patched asphalt, and wear is detail), built up in layers: the
    binder (rgb, the oxidised mastic between the stones, as sRGB) weathered grey-brown and dusty,
    laid in strips along Y, each its own tone; the aggregate showing through where traffic and
    weather have worn the binder off; patches, cut square and filled, or poured in blobs, some fresh
    (near black and a little glossy), some old; block cracking across the whole, alligator cracking
    where it is weakest (in the wheel tracks and in fatigued drifts), cracks along the strips' seams
    and across the runway, many sealed with tar in ragged bands, the wide open ones near the edges
    grown with weeds; oil, soaked in and in drips; tyre marks, faded; standing water in the low
    spots and the ruts; and the edges crumbled into the grass. The object's own size (its
    'dimensions', read by an Attribute node) finds the edges in metres.

    tracks (half spacing, half width) wears two tracks along Y either side of x = 0, where wheels
    run: rutted, the stones polished, streaked with tyre rubber, alligator-cracked, with oil
    dripped along the middle. Without them (the apron) the tyres have left arcs where aircraft
    turned.

    aged (the runway, #84) is the same pavement some winters older: its cracks wander and fork as
    broken ground does, not in drawn lines, fewer of them sealed and the seals worn grey; more of it
    alligatored; more patches, and trenches cut along it and filled; rubber smeared along the middle
    where wheels touch down, and more oil; and more weeds, where growth.py stands real ones.

    bays (across X, along Y) lays it in bays that size, about x = 0 and y = 0, the joints between them
    sealed with tar (#83). oiled and spilt are places [(x, y, radius, strength)] where engines have
    dripped oil and where fuel has been spilt, which takes the binder off and leaves a pale edge.

    Relief is one height, at most 1 at the top surface and displaced downwards only from there
    (midlevel 1, ASPHALT_DEPTH metres per unit), so nothing rises above z = 0, where the runway's
    address is painted 3 mm above. It comes up to the top under the tyres of the aircraft at rest
    (contacts()), but not along the takeoff's roll, where they run about 14 mm above the
    worn tracks, under a pixel from the camera 36 m up."""
    n = Nodes(name)
    n.m['kind'] = 'asphalt'
    M, vadd, vscale, clamp01, ramp = n.math, n.vadd, n.vscale, n.clamp01, n.ramp
    # World metres, flat: the colour is read on the displaced surface and the relief before it is
    # displaced, so the height is left out for the two to agree.
    x, y, _ = n._xyz(n.coords('Object'))
    p = n._combine(x, y, 0.0)
    binder = lin(rgb)

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    def lerp(t, a, b):
        """a to b by t, as floats (sockets or numbers)."""
        return add(a, mul(t, sub(b, a)))

    def noise_at(vec, s, off, detail=3.0, rough=0.55):
        return n.noise(vadd(vec, off), s, detail, rough)

    def warp(vec, s, amount, off=(0.0, 0.0, 0.0)):
        """vec moved by up to ±amount/2 metres in each axis, by noise of scale s."""
        nz = n.new('ShaderNodeTexNoise')
        n.link(vadd(vec, off), nz.inputs['Vector'])
        nz.inputs['Scale'].default_value = s
        nz.inputs['Detail'].default_value = 2.0
        return vadd(vec, vscale(vadd(nz.outputs['Color'], (-0.5, -0.5, -0.5)), amount))

    def voronoi(vec, s, feature='F1'):
        v = n.new('ShaderNodeTexVoronoi')
        v.voronoi_dimensions = '2D'  # the pavement is flat: in 3D its cells' walls would blur
        v.feature = feature
        n.link(vec, v.inputs['Vector'])
        v.inputs['Scale'].default_value = s
        return v

    def band(dist, width, soft):
        """1 within width (socket or number) of a line dist metres off, falling to 0 over soft."""
        return clamp01(M('DIVIDE', sub(width, dist), soft))

    # The edges, in metres from the object's sides, made ragged where they crumble.
    gx, gy, _ = n._xyz(n.new('ShaderNodeTexCoord').outputs['Generated'])
    dims = n.new('ShaderNodeAttribute')
    dims.attribute_type = 'OBJECT'
    dims.attribute_name = 'dimensions'
    dx, dy, _ = n._xyz(dims.outputs['Vector'])
    edge_m = M('MINIMUM', mul(M('MINIMUM', gx, sub(1.0, gx)), dx), mul(M('MINIMUM', gy, sub(1.0, gy)), dy))
    ragged = add(edge_m, add(mul(sub(noise_at(p, 0.7, (4.1, 0.3, 0.0), 4.0, 0.6), 0.5), 2.2),
                             mul(sub(noise_at(p, 6.0, (2.0, 7.0, 0.0), 3.0, 0.6), 0.5), 0.4)))
    n.mark('ragged', ragged)
    near_edge = ramp(edge_m, 4.0, 0.6)  # the outer few metres, cracked and weedy

    # The strips it was laid in, along Y, each its own tone and wear; their seams, and the day's
    # joints across each strip where the laying stopped, wandering a few centimetres either way.
    def wander(off):
        return add(mul(sub(noise_at(p, 0.35, off, 2.0, 0.5), 0.5), 0.12),
                   mul(sub(noise_at(p, 3.0, off, 2.0, 0.5), 0.5), 0.02))

    def stray(off):
        """How far an aged crack strays from the joint it follows: up to about 0.2 m either way."""
        return add(mul(sub(noise_at(p, 0.8, off, 3.0, 0.6), 0.5), 0.7), mul(sub(noise_at(p, 5.0, off, 3.0, 0.65), 0.5), 0.16))

    strip_u = M('DIVIDE', add(add(x, 0.4), wander((7.0, 7.0, 0.0))), ASPHALT_LANE)
    s_tone, s_wear, s_seed, _ = n.white(n._combine(M('FLOOR', strip_u), 0.0, 17.0))
    seam_d = n.mark('seam', mul(sub(0.5, M('ABSOLUTE', sub(M('FRACT', strip_u), 0.5))), ASPHALT_LANE))
    day_u = M('DIVIDE', add(add(y, wander((3.0, 12.0, 0.0))), mul(s_seed, 40.0)), 37.0)
    day_d = mul(sub(0.5, M('ABSOLUTE', sub(M('FRACT', day_u), 0.5))), 37.0)

    # Wear: where the binder has gone from the stones, in drifts at three sizes, by strip, and
    # more along the wheel tracks.
    wear = ramp(n.fbm(vadd(p, (8.3, 1.7, 0.0)), (0.06, 0.3, 1.4), (1.0, 0.6, 0.35)), 0.4, 0.62)
    wear = clamp01(add(wear, mul(sub(s_wear, 0.5), 0.35)))
    lane = None
    if tracks:
        off, half = tracks
        td = M('ABSOLUTE', sub(M('ABSOLUTE', x), off))
        lane = ramp(td, half * 1.2, half * 0.25)
        wear = clamp01(add(wear, mul(lane, 0.45)))
    exposure = add(0.06, mul(wear, 0.5))

    # The binder: oxidised grey-brown on top, paler and dustier in drifts, darker by strip.
    ox = ramp(n.fbm(vadd(p, (3.3, 9.1, 0.0)), (0.04, 0.22, 1.1), (1.0, 0.55, 0.3)), 0.38, 0.62)
    lum = add(1.0, mul(ox, 1.3))
    lum = mul(lum, add(0.88, mul(s_tone, 0.24)))
    mottle = n.fbm(vadd(p, (5.5, 2.2, 0.0)), (0.5, 2.0, 8.0), (1.0, 0.6, 0.4))
    lum = mul(lum, add(0.75, mul(ramp(mottle, 0.3, 0.7), 0.5)))
    warm = tuple(c * k for c, k in zip(binder, (1.18, 1.0, 0.78)))
    binder_col = vscale(warm, lum)
    rough = add(0.86, mul(ox, 0.06))

    # Patches, cut square and filled: in cells of two grids, a few cells each with one rectangle,
    # its sides a little ragged (cut by hand); each fresh or old by its own number.
    def square_patches(cw, ch, shift, density, seed):
        u = M('DIVIDE', add(x, shift[0]), cw)
        v = M('DIVIDE', add(y, shift[1]), ch)
        r_w, r_h, r_c, r_pick = n.white(n._combine(M('FLOOR', u), M('FLOOR', v), seed))
        w = add(0.3, mul(r_w, 0.55))
        h = add(0.3, mul(r_h, 0.55))
        cu = add(0.5, mul(sub(r_c, 0.5), sub(1.0, w)))
        cv = add(0.5, mul(sub(M('FRACT', mul(r_c, 7.13)), 0.5), sub(1.0, h)))
        in_u = sub(mul(w, cw * 0.5), mul(M('ABSOLUTE', sub(M('FRACT', u), cu)), cw))
        in_v = sub(mul(h, ch * 0.5), mul(M('ABSOLUTE', sub(M('FRACT', v), cv)), ch))
        d = add(M('MINIMUM', in_u, in_v), mul(sub(noise_at(p, 7.0, (seed, 0.0, 0.0), 4.0, 0.65), 0.5), 0.09))
        pick = ramp(r_pick, density + 0.001, density)
        return mul(clamp01(M('DIVIDE', d, 0.004)), pick), d, pick, M('FRACT', mul(r_pick, 13.7))

    sq1, sq1_d, sq1_pick, sq1_age = square_patches(5.3, 3.7, (0.0, 0.0), 0.10 if aged else 0.05, 3.0)
    sq2, sq2_d, sq2_pick, sq2_age = square_patches(2.3, 1.7, (0.7, 1.1), 0.06 if aged else 0.025, 5.0)
    square = M('MAXIMUM', sq1, sq2)
    sq_age = lerp(sq2, sq1_age, sq2_age)
    if aged:  # trenches, cut along the runway and filled
        sq3, _, _, sq3_age = square_patches(1.3, 17.0, (0.2, 6.0), 0.05, 11.0)
        square, sq_age = M('MAXIMUM', square, sq3), lerp(sq3, sq_age, sq3_age)
    fresh_sq = mul(square, ramp(sq_age, 0.55, 0.6))
    # The cut seam round each patch, where the old and the new part.
    seam_sq = M('MAXIMUM', mul(band(M('ABSOLUTE', sq1_d), 0.004, 0.003), sq1_pick),
                mul(band(M('ABSOLUTE', sq2_d), 0.003, 0.003), sq2_pick))
    # Patches poured in blobs from a bucket: tar, near black, dusted with grit in places, with a
    # thin stained halo where it ran.
    blob_n = M('MAXIMUM', n.noise(warp(p, 0.8, 0.6, (1.0, 2.0, 0.0)), 0.22, 3.0, 0.55),
               sub(n.noise(warp(p, 3.0, 0.15, (5.0, 1.0, 0.0)), 1.1, 3.0, 0.55), 0.03))
    blob = ramp(blob_n, 0.695, 0.705)
    halo = sub(ramp(blob_n, 0.66, 0.695), blob)
    patch = M('MAXIMUM', square, blob)
    fresh = M('MAXIMUM', fresh_sq, blob)

    # In the patches, the binder is the patch's: fresh, near black; old, a different grey.
    old_col = vscale(binder, add(1.3, mul(sq_age, 0.8)))
    binder_col = n.mix(mul(square, 0.9), binder_col, old_col)
    binder_col = n.mix(fresh, binder_col, vscale(binder, add(0.5, mul(ramp(noise_at(p, 1.2, (2.0, 6.0, 0.0)), 0.3, 0.7), 0.35))))
    binder_col = n.mix(mul(halo, 0.5), binder_col, tuple(c * 0.8 for c in binder))
    exposure = lerp(square, exposure, add(0.15, mul(sq_age, 0.25)))
    exposure = lerp(fresh, exposure, add(0.03, mul(ramp(noise_at(p, 2.0, (4.0, 0.0, 0.0)), 0.4, 0.7), 0.12)))
    rough = lerp(fresh, rough, add(0.58, mul(noise_at(p, 3.0, (2.0, 2.0, 0.0)), 0.2)))

    # The aggregate: stones of about 17 mm and 6 mm, each its own shade, grey and buff, where the
    # binder is worn off them; and the sand's speckle.
    stones = voronoi(warp(warp(p, 20.0, 0.01), 150.0, 0.006, (1.0, 0.0, 0.0)), 55.0)  # irregular, as crushed
    st_tone, st_size, st_buff = n._xyz(stones.outputs['Color'])
    stone = clamp01(M('DIVIDE', sub(add(0.12, mul(st_size, 0.3)), stones.outputs['Distance']), 0.1))
    grit = voronoi(warp(p, 400.0, 0.003, (3.0, 1.0, 0.0)), 140.0)
    _, gr_size, _ = n._xyz(grit.outputs['Color'])
    small = clamp01(M('DIVIDE', sub(add(0.1, mul(gr_size, 0.3)), grit.outputs['Distance']), 0.12))
    # Each stone more or less bared of its coat, by its own number and the wear.
    bared = clamp01(mul(add(mul(exposure, 1.2), sub(st_tone, 0.8)), 1.5))
    agg = M('MAXIMUM', mul(stone, bared), mul(small, mul(exposure, 0.9)))
    grey = vscale(lin((0.34, 0.33, 0.31)), add(0.5, mul(st_tone, 0.7)))
    buff = vscale(lin((0.40, 0.36, 0.30)), add(0.55, mul(st_tone, 0.5)))
    stone_col = n.mix(ramp(st_buff, 0.65, 0.7), grey, buff)
    if lane is not None:  # polished by the wheels: smoother and a shade paler
        stone_col = vscale(stone_col, add(1.0, mul(lane, 0.12)))
    # The coat left in patches on the bared stones.
    stone_col = n.mix(mul(ramp(noise_at(p, 250.0, (2.0, 8.0, 0.0), 2.0, 0.5), 0.42, 0.62), 0.7), stone_col, binder_col)
    colour = n.mix(agg, binder_col, stone_col)
    tint = n.new('ShaderNodeVectorMath')  # oxidised asphalt's brown, against the sky's blue
    tint.operation = 'MULTIPLY'
    n.link(colour, tint.inputs[0])
    tint.inputs[1].default_value = (1.08, 1.0, 0.88)
    colour = tint.outputs[0]
    sand = noise_at(p, 350.0, (0.0, 0.0, 0.0), 2.0, 0.5)
    colour = vscale(colour, add(1.0, mul(sub(sand, 0.5), 0.5)))
    dust = mul(fresh, ramp(noise_at(p, 40.0, (6.0, 3.0, 0.0), 3.0, 0.6), 0.6, 0.75))  # grit thrown on fresh tar
    colour = n.mix(mul(dust, 0.7), colour, lin((0.45, 0.43, 0.40)))
    rough = sub(rough, mul(agg, 0.04))

    # Cracks. Block cracking across the whole (cells about 3 m), cracks along the strips' seams,
    # at the day's joints and across the pavement every 9 to 14 m, all wandering, each length
    # there or not by noise; wide here and narrow there (2 to 13 mm). Alligator cracking (cells
    # about 22 cm) where the pavement is fatigued: the wheel tracks, drifts, the outer metres.
    # The patches are newer than all of them, so none crosses a patch but its own seam.
    width = add(0.002, mul(ramp(noise_at(p, 0.6, (1.0, 5.0, 0.0), 3.0, 0.6), 0.35, 0.8), 0.011))
    if aged:
        block_p = warp(warp(warp(p, 0.4, 1.8, (2.0, 0.0, 0.0)), 1.7, 0.5, (5.0, 4.0, 0.0)), 7.0, 0.12, (0.0, 4.0, 0.0))
    else:
        block_p = warp(warp(p, 0.45, 0.6, (2.0, 0.0, 0.0)), 6.0, 0.025, (0.0, 4.0, 0.0))
    block = voronoi(block_p, 0.32, 'DISTANCE_TO_EDGE')
    if aged:  # opened by the frost: up to 35 mm, their edges broken away
        width = add(mul(width, 2.2), mul(ramp(noise_at(p, 9.0, (2.0, 6.0, 0.0), 3.0, 0.65), 0.5, 0.75), 0.012))
    block_d = add(M('DIVIDE', block.outputs['Distance'], 0.32),
                  mul(ramp(noise_at(p, 0.45, (9.0, 2.0, 0.0)), 0.47, 0.37), 1.0))
    crack_d = seam_d
    if aged:
        crack_u = add(strip_u, M('DIVIDE', stray((4.0, 2.0, 0.0)), ASPHALT_LANE))
        crack_d = mul(sub(0.5, M('ABSOLUTE', sub(M('FRACT', crack_u), 0.5))), ASPHALT_LANE)
    seam_c = add(crack_d, mul(ramp(noise_at(p, 0.3, (1.0, 8.0, 0.0)), 0.5, 0.38), 1.0))
    day_c = add(day_d, mul(ramp(noise_at(p, 0.5, (6.0, 2.0, 0.0)), 0.45, 0.35), 1.0))
    t_y = add(y, mul(sub(noise_at(p, 0.12, (2.0, 2.0, 5.0)), 0.5), 6.0))
    if aged:
        t_y = add(t_y, stray((8.0, 5.0, 0.0)))
    t_u = M('DIVIDE', t_y, 11.5)
    t_pick = n.white(n._combine(M('FLOOR', add(t_u, 0.5)), 3.0, 9.0))[3]
    trans_d = mul(M('ABSOLUTE', sub(t_u, M('ROUND', t_u))), 11.5)
    trans_c = add(trans_d, add(mul(ramp(t_pick, 0.5, 0.45), 1.0),
                               mul(ramp(noise_at(p, 0.4, (3.0, 6.0, 0.0)), 0.42, 0.32), 1.0)))
    edge_crack = add(M('ABSOLUTE', sub(ragged, 0.9)), mul(ramp(noise_at(p, 0.5, (5.0, 5.0, 1.0)), 0.45, 0.35), 1.0))
    big_d = M('MINIMUM', M('MINIMUM', block_d, seam_c), M('MINIMUM', M('MINIMUM', day_c, trans_c), edge_crack))
    allig_p = warp(warp(p, 2.5, 0.08, (4.0, 4.0, 0.0)), 25.0, 0.006)
    allig = voronoi(allig_p, 4.5, 'DISTANCE_TO_EDGE')
    allig_d = M('DIVIDE', allig.outputs['Distance'], 4.5)
    allig_cells = voronoi(allig_p, 4.5)
    a_tone, a_tilt, _ = n._xyz(allig_cells.outputs['Color'])
    worst = (0.49, 0.58) if aged else (0.54, 0.6)
    zone = M('MAXIMUM', ramp(noise_at(p, 0.1, (7.0, 3.0, 0.0), 3.0, 0.6), *worst), mul(near_edge, 0.8))
    if lane is not None:
        zone = M('MAXIMUM', zone, mul(lane, ramp(noise_at(p, 0.25, (1.0, 1.0, 2.0)), 0.38, 0.5)))
    zone = mul(zone, sub(1.0, patch))
    open_big = mul(band(big_d, width, 0.002), sub(1.0, patch))
    open_a = mul(mul(band(allig_d, mul(width, 0.4 if aged else 0.35), 0.0015), zone), ramp(noise_at(p, 5.0, (8.0, 8.0, 0.0)), 0.3, 0.42))

    # Sealed with tar in many places, in ragged bands 3 to 8 cm wide that fill the crack; worn
    # thin and grey where the wheels run.
    sealed = (0.48, 0.55) if aged else (0.42, 0.52)
    seal_zone = mul(ramp(noise_at(p, 0.15, (2.0, 9.0, 0.0), 2.0, 0.5), *sealed), sub(1.0, patch))
    seal_w = add(0.02, mul(ramp(noise_at(p, 2.5, (8.0, 1.0, 0.0), 3.0, 0.6), 0.3, 0.75), 0.045))
    seal = mul(band(M('MINIMUM', big_d, add(M('ABSOLUTE', sq1_d), sub(1.0, sq1_pick))), seal_w, 0.006), seal_zone)
    seal = mul(seal, ramp(noise_at(p, 12.0, (1.0, 3.0, 0.0), 3.0, 0.6), 0.25, 0.35))  # broken where it flaked
    if bays:
        # The joints between the bays, half a bay off the middle, straighter than a crack and poured wider.
        def joint(v, size, off):
            at = M('DIVIDE', add(v, mul(sub(noise_at(p, 1.5, off, 2.0, 0.5), 0.5), 0.03)), size)
            return mul(sub(0.5, M('ABSOLUTE', sub(M('FRACT', at), 0.5))), size)

        bay_d = M('MINIMUM', joint(add(x, bays[0] / 2), bays[0], (3.0, 1.0, 4.0)),
                  joint(add(y, bays[1] / 2), bays[1], (1.0, 6.0, 4.0)))
        seal = n.mark('joints', M('MAXIMUM', seal, band(bay_d, mul(seal_w, 0.9), 0.006)))
    seal_col = n.mix(ramp(noise_at(p, 2.0, (3.0, 3.0, 0.0)), 0.45, 0.8), tuple(c * 0.35 for c in binder),
                     tuple(c * 0.7 for c in binder))
    if aged:  # dusted and worn to the pavement's own grey in places
        seal_col = n.mix(mul(ramp(noise_at(p, 0.9, (5.0, 7.0, 0.0), 4.0, 0.6), 0.4, 0.7), 0.6), seal_col, binder_col)
    if lane is not None:
        seal_col = n.mix(mul(lane, 0.5), seal_col, tuple(c * 1.5 for c in binder))
    seal_c = M('MAXIMUM', mul(seam_sq, sub(1.0, seal_zone)), mul(open_big, sub(1.0, seal_zone)))
    opened = M('MAXIMUM', seal_c, open_a)

    # The alligator's cells, each a shade of its own and tilted a little.
    colour = vscale(colour, add(1.0, mul(mul(sub(a_tone, 0.5), 0.12), zone)))

    # Tyres: on the runway, rubber in streaks along the tracks, faded and broken; on the apron,
    # arcs where aircraft turned on a wheel, and scuffs.
    if tracks:
        runs = n._combine(mul(x, 3.0), mul(y, 0.05), 0.0)
        rubber = mul(lane, ramp(n.noise(runs, 3.0, 4.0, 0.6), 0.42, 0.7))
        rubber = mul(rubber, ramp(noise_at(p, 0.03, (9.0, 9.0, 0.0), 2.0, 0.5), 0.3, 0.6))
        if aged:  # single marks a tyre wide, where wheels touched down off the tracks
            marks = n._combine(mul(add(x, mul(noise_at(p, 0.03, (3.0, 1.0, 0.0), 1.0), 4.0)), 2.2), mul(y, 0.035), 4.0)
            marks = ramp(n.noise(marks, 2.0, 3.0, 0.5), 0.58, 0.7)
            marks = mul(marks, ramp(M('ABSOLUTE', x), 7.5, 2.5))
            rubber = clamp01(add(mul(rubber, 1.3), mul(marks, 0.9)))
    else:
        turns = voronoi(warp(p, 0.05, 6.0, (1.0, 2.0, 3.0)), 0.04)
        dist_t = M('DIVIDE', turns.outputs['Distance'], 0.04)
        r0 = add(6.0, mul(n._xyz(turns.outputs['Color'])[0], 6.0))
        arc = M('MAXIMUM', band(M('ABSOLUTE', sub(dist_t, r0)), 0.09, 0.05),
                band(M('ABSOLUTE', sub(dist_t, add(r0, 2.6))), 0.09, 0.05))
        rubber = mul(arc, ramp(noise_at(p, 0.15, (4.0, 1.0, 0.0), 3.0, 0.6), 0.45, 0.65))
        rubber = M('MAXIMUM', rubber, mul(ramp(n.noise(n._combine(mul(x, 0.6), mul(y, 0.6), 0.0), 4.0, 4.0, 0.6), 0.72, 0.8), 0.6))
    colour = n.mix(mul(rubber, 0.5), colour, tuple(c * 0.35 for c in binder))
    rough = sub(rough, mul(rubber, 0.08))

    # Oil: soaked in over years, in broad patches where aircraft stood, and in drips with their
    # halos; on the runway along the middle only, where the engine runs.
    soak = ramp(noise_at(vscale(p, 0.1), 1.0, (5.1, 2.3, 0.0), 6.0, 0.65), 0.6, 0.8)
    drops = voronoi(warp(p, 3.0, 0.4), 0.9)
    drop_pick, drop_size, _ = n._xyz(drops.outputs['Color'])
    reach = add(0.05, mul(drop_size, 0.25))
    drip = mul(clamp01(M('DIVIDE', sub(reach, M('DIVIDE', drops.outputs['Distance'], 0.9)), reach)),
               ramp(drop_pick, *((0.34, 0.3) if aged else (0.16, 0.12))))
    drip = M('POWER', drip, 0.6)
    if tracks:
        drip = mul(drip, ramp(M('ABSOLUTE', x), 3.5, 1.0))
        soak = mul(soak, ramp(M('ABSOLUTE', x), 6.0, 1.5))
    oil = M('MAXIMUM', mul(soak, 0.45), mul(drip, 0.85))

    def spot(at, off):
        """1 at a place (x, y, radius, strength)'s middle, 0 at its ragged edge."""
        cx, cy, r, _ = at
        ddx, ddy = sub(x, cx), sub(y, cy)
        d = M('DIVIDE', M('SQRT', add(mul(ddx, ddx), mul(ddy, ddy))), r)
        return sub(1.0, add(d, mul(sub(noise_at(p, 2.2 / r, off, 5.0, 0.65), 0.5), 1.3)))

    for at in oiled:  # a dark middle, spattered out to its edge
        s = spot(at, (at[0], 4.0, 2.0))
        spatter = mul(ramp(s, -0.25, 0.3), ramp(noise_at(p, 14.0, (at[0], 1.0, 7.0), 3.0, 0.6), 0.55, 0.62))
        oil = M('MAXIMUM', oil, mul(M('MAXIMUM', ramp(s, 0.05, 0.5), mul(spatter, 0.8)), at[3]))
        colour = vscale(colour, sub(1.0, mul(ramp(s, 0.0, 0.6), 0.5 * at[3])))  # years of it, soaked in
    if oiled:
        n.mark('oil', oil)
    colour = n.mix(oil, colour, tuple(c * 0.3 for c in binder))
    rough = sub(rough, mul(oil, 0.35))
    for at in spilt:
        s = spot(at, (at[0], 9.0, 5.0))
        colour = vscale(colour, sub(1.0, mul(ramp(s, 0.0, 0.2), 0.3 * at[3])))
        colour = n.mix(mul(band(M('ABSOLUTE', s), 0.02, 0.06), 0.35 * at[3]), colour, lin((0.46, 0.44, 0.40)))

    # Seals and open cracks over all: tar, and the cracks' dark depths, with dirt in them.
    colour = n.mix(seal, colour, seal_col)
    rough = lerp(seal, rough, 0.68)
    colour = n.mix(mul(opened, 0.85), colour, tuple(c * 0.35 for c in warm))
    rough = lerp(opened, rough, 0.95)

    # Weeds and grass in the wide open cracks, most in the outer metres, in tufts.
    weedy = mul(mul(band(big_d, mul(width, 1.5 if aged else 3.0), 0.01), ramp(width, *((0.010, 0.022) if aged else (0.006, 0.011)))),
                sub(1.0, seal_zone))
    weedy = mul(weedy, add(0.4 if aged else 0.15, near_edge))
    tuft = ramp(noise_at(p, 7.0, (2.0, 4.0, 0.0), 4.0, 0.65), 0.45, 0.58)
    weed = n.mark('weed', clamp01(mul(weedy, mul(tuft, 1.5))))
    weed_col = n.mix(ramp(noise_at(p, 25.0, (1.0, 1.0, 0.0), 3.0, 0.6), 0.3, 0.75), lin((0.20, 0.28, 0.09)),
                     lin((0.43, 0.42, 0.20)))
    colour = n.mix(weed, colour, weed_col)
    rough = lerp(weed, rough, 0.8)

    # The edges crumbled away into the grass: broken asphalt, the stony base under it, and the
    # grass growing in over it at the very edge.
    broken = ramp(ragged, 0.32, 0.22)
    base_col = vscale(lin((0.33, 0.29, 0.23)), add(0.6, mul(add(stone, small), 0.5)))
    colour = n.mix(broken, colour, base_col)
    grass_in = mul(ramp(ragged, 0.12, 0.0), ramp(noise_at(p, 9.0, (6.0, 6.0, 0.0), 4.0, 0.6), 0.35, 0.45))
    colour = n.mix(grass_in, colour, n.mix(ramp(noise_at(p, 3.0, (4.0, 4.0, 0.0)), 0.3, 0.7),
                                           lin((0.24, 0.32, 0.13)), lin((0.42, 0.44, 0.20))))
    rough = lerp(M('MAXIMUM', broken, grass_in), rough, 0.92)
    chip = mul(n.edges(0.02), ramp(noise_at(p, 9.0, (0.0, 3.0, 0.0), 3.0, 0.6), 0.4, 0.6))  # the slab's own arris
    colour = n.mix(mul(chip, 0.6), colour, base_col)

    # Ruts in the wheel tracks, deepest at their middles and varying along them.
    rut = 0.0
    if lane is not None:
        along = add(0.4, mul(ramp(n.noise(n._combine(mul(x, 0.3), mul(y, 0.04), 0.0), 2.0, 3.0, 0.55), 0.3, 0.7), 0.6))
        rut = mul(M('POWER', ramp(td, half * 1.3, 0.0), 1.6), along)

    # Water, standing in the low spots and the deepest ruts, with damp round it.
    level = 0.64
    low = n.mark('low', n.noise(p, 0.08, 3.0, 0.5))
    damp = mul(ramp(low, level - 0.08, level), n.facing_up())
    wet = n.pools(p, 0.08, level)
    if lane is not None:
        rut_wet = mul(ramp(rut, 0.78, 0.86), ramp(noise_at(p, 0.12, (3.0, 7.0, 0.0), 2.0, 0.5), 0.56, 0.6))
        wet = M('MAXIMUM', wet, rut_wet)
        damp = M('MAXIMUM', damp, ramp(rut, 0.55, 0.7))
    # Where the aircraft stands, the ground comes up to the top under each tyre, level across the
    # tyre's contact and easing back into the relief over half a metre, so the tyres stand on it.
    stand = 0.0
    for cx, cy in contacts():
        dx_t, dy_t = sub(x, cx), sub(y, cy)
        pad = ramp(M('SQRT', add(mul(dx_t, dx_t), mul(dy_t, dy_t))), 0.65, 0.13)
        pad.node.interpolation_type = 'SMOOTHSTEP'
        stand = M('MAXIMUM', stand, pad)
    wet = mul(wet, mul(sub(1.0, broken), sub(1.0, stand)))
    colour = vscale(colour, sub(1.0, mul(damp, 0.3)))
    rough = sub(rough, mul(damp, 0.25))
    colour = vscale(colour, sub(1.0, mul(wet, 0.3)))

    # The height: at most 1 (the top) and lower from there, in units of ASPHALT_DEPTH metres.
    h = add(0.76, add(mul(stone, mul(sub(1.0, fresh), 0.1)), mul(small, 0.05)))  # stones stand proud, coated or not
    h = add(h, mul(sub(sand, 0.5), 0.02))
    h = add(h, mul(mul(sub(a_tilt, 0.5), 0.08), zone))
    h = add(h, mul(sub(0.5, low), 0.6))  # the settlement that holds the water
    h = add(h, mul(square, sub(mul(sq_age, 0.12), 0.04)))  # fresh patches proud, old ones sunk
    h = add(h, mul(blob, 0.08))
    h = sub(h, mul(rut, 0.6))
    h = lerp(seal, h, add(h, 0.03))
    h = sub(h, mul(opened, 0.35))
    h = sub(h, mul(broken, 0.5))
    h = sub(h, mul(chip, 0.4))
    h = lerp(mul(weed, 0.8), h, add(h, 0.25))
    # Standing water is flat: the settlement and the ruts without their texture (0.78, the dry
    # ground's middle), filled to the height of its edge.
    still = add(0.78, mul(sub(0.5, M('MINIMUM', low, level)), 0.6))
    if lane is not None:
        still = sub(still, mul(M('MINIMUM', rut, 0.78), 0.6))
    h = lerp(wet, h, still)
    h = lerp(stand, h, 1.0)
    n.displace(clamp01(h), ASPHALT_DEPTH, midlevel=1.0)

    bsdf = n.principled(colour, clamp01(rough))
    n.link(wet, bsdf.inputs['Coat Weight'])
    bsdf.inputs['Coat Roughness'].default_value = 0.03
    bsdf.inputs['Coat IOR'].default_value = 1.33
    return n.finish(bsdf)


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

    # The brick's tone: each its own (±18 %) and a fire-flash across its length where it stood in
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


TIMBER_BOARD = 0.16  # the width of the boards drawn on a single piece of boarding (a roof slope, a bench top), metres


def timber(name, rgb=(0.42, 0.29, 0.17), grain='X', painted=None):
    """Sawn and planed softwood of the late 1920s, years in a working shop (#81), built up in layers.
    The wood is a solid texture, so a piece shows the right figure on every face and no stretched
    grain: growth rings round an axis along the grain, each board's own ring width and angle to
    them (straight-grained to flat-sawn arches), warped by noise, latewood darker and standing
    proud (raised grain), fibres, knots with the rings swirling round them, checks along the
    grain, and end grain darker. Each board has its own tone and hue: boards built as separate
    pieces (the doors) by Random Per Island; a single piece of boarding (a roof slope, a bench
    top, a crate's side) is cut into boards TIMBER_BOARD wide along the grain, with V-joints.
    Over it, dirt in the crevices, handling grime and polish on the arrises at hand height, dust
    and oil on the tops.

    painted (sRGB) gives it a coat of oil paint: brushed along the grain, the grain telegraphing
    through, a board here and there repainted; worn through to an undercoat and the wood at the
    arrises (the Bevel node, through edges()) and where the doors are pushed, near their sides at
    hand height; cracked and flaking along the grain, most low down; pooled in the joints; the
    knots' resin bleeding through; grime in drifts, dust on the ledges and, under the roof, water
    stains.

    grain names the axis the grain runs along ('X', 'Y' or 'Z'). A piece much shorter along it
    than along another axis (a bench's leg, a tool's handle) takes its own longest axis instead,
    from its size (its 'dimensions', read by an Attribute node). The relief is bumped."""
    n = Nodes(name)
    M, vadd, vscale, clamp01, ramp = n.math, n.vadd, n.vscale, n.clamp01, n.ramp
    p = n.coords('Object')  # metres; world metres for the places' unrotated objects
    _, _, z = n._xyz(p)
    base = lin(rgb)

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    def vec(op, a, b=None):
        """Vector Math: returns its vector and its value outputs."""
        vm = n.new('ShaderNodeVectorMath')
        vm.operation = op
        n._val(vm.inputs[0], a)
        if b is not None:
            n._val(vm.inputs[1], b)
        return vm.outputs[0], vm.outputs[1]

    def dot(a, b):
        return vec('DOT_PRODUCT', a, b)[1]

    def voronoi(v, scale, feature='F1', dims='3D'):
        vo = n.new('ShaderNodeTexVoronoi')
        vo.voronoi_dimensions = dims
        vo.feature = feature
        n.link(v, vo.inputs['Vector'])
        vo.inputs['Scale'].default_value = scale
        return vo

    # The face's normal in the object's frame, and the piece's size.
    tn = n.new('ShaderNodeVectorTransform')
    tn.vector_type, tn.convert_from, tn.convert_to = 'NORMAL', 'WORLD', 'OBJECT'
    n.link(n.new('ShaderNodeNewGeometry').outputs['True Normal'], tn.inputs['Vector'])
    nrm = vec('NORMALIZE', tn.outputs['Vector'])[0]
    attr = n.new('ShaderNodeAttribute')
    attr.attribute_type, attr.attribute_name = 'OBJECT', 'dimensions'
    size = attr.outputs['Vector']
    dx, dy, dz = n._xyz(size)

    # The grain's axis: grain, or the piece's longest axis where it is less than half as long along grain.
    g0 = {'X': (1.0, 0.0, 0.0), 'Y': (0.0, 1.0, 0.0), 'Z': (0.0, 0.0, 1.0)}[grain]
    longest = M('MAXIMUM', dx, M('MAXIMUM', dy, dz))
    flip = M('LESS_THAN', dot(size, g0), mul(longest, 0.5))
    ex = mul(M('GREATER_THAN', dx, sub(dy, 1e-5)), M('GREATER_THAN', dx, sub(dz, 1e-5)))
    ey = mul(sub(1.0, ex), M('GREATER_THAN', dy, sub(dz, 1e-5)))
    axis = n._combine(ex, ey, sub(1.0, add(ex, ey)))
    g = vadd(g0, vscale(vadd(axis, tuple(-c for c in g0)), flip))
    gz = n._xyz(g)[2]
    along = dot(p, g)
    upright = M('GREATER_THAN', M('ABSOLUTE', gz), 0.5)

    def stretched(k):
        """The position with its component along the grain shrunk to k: noise of it runs along the grain."""
        return vadd(p, vscale(g, mul(along, k - 1.0)))

    # Across the grain in the face: the boards' width runs this way (on an end face, up, or along
    # X for upright grain).
    cross, _ = vec('CROSS_PRODUCT', g, nrm)
    on_face = M('GREATER_THAN', vec('LENGTH', cross)[1], 0.5)
    fallback = vadd((0.0, 0.0, 1.0), vscale((1.0, 0.0, -1.0), gz))
    across = vadd(vscale(vec('NORMALIZE', cross)[0], on_face), vscale(fallback, sub(1.0, on_face)))
    s = dot(p, across)
    end_grain = sub(1.0, on_face)

    # Boards drawn on a single piece of boarding: horizontal grain, wide across it.
    wide = dot(size, vec('ABSOLUTE', across)[0])
    boards = mul(sub(1.0, upright), M('GREATER_THAN', wide, 0.45))
    u = M('DIVIDE', s, TIMBER_BOARD)
    fu = M('FRACT', u)
    seam_d = mul(M('MINIMUM', fu, sub(1.0, fu)), TIMBER_BOARD)
    seam = mul(boards, ramp(seam_d, 0.003, 0.0006))  # a V-joint about 5 mm wide
    k = mul(M('FLOOR', u), boards)

    # Per board: tone, hue, the rings' angle, ring width, a pick for repainting, knots' seed.
    island = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    obj = n.new('ShaderNodeObjectInfo').outputs['Random']
    cell = n._combine(k, mul(island, 97.0), mul(obj, 61.0))
    r_tone, r_hue, r_ang, r_pick = n.white(cell)
    r_ring, r_late, r_seed, _ = n.white(vadd(cell, (0.5, 3.0, 7.0)))
    seed = vscale(n._combine(r_tone, r_ring, r_seed), 53.0)

    # The growth rings, as the face cuts them: x across the board from where its pith lies (off
    # its middle, 8 to 33 cm behind the face), each board sawn at its own angle to the rings, most
    # flat-sawn (arches, the rings' distance growing as x squared), some rift- or quarter-sawn
    # (straight stripes, growing as x); 2.5 to 7 mm apart, warped along the grain at three sizes,
    # so the arches peak and wander.
    # On a board built as a piece of its own, x swings to and fro across the same width instead of
    # starting again at each board drawn, so the rings never break within it.
    swing = M('SINE', add(mul(u, math.pi), mul(r_seed, 2 * math.pi)))
    x = mul(add(mul(boards, sub(fu, 0.5)), mul(sub(1.0, boards), mul(swing, 0.5))), TIMBER_BOARD)
    x = add(x, mul(sub(r_seed, 0.5), 0.1))
    pith = add(0.08, mul(r_late, 0.25))
    phi = mul(ramp(r_ang, 0.55, 1.0), math.pi / 2)  # 0 flat-sawn to 90° quarter-sawn
    radial = add(mul(M('COSINE', phi), M('DIVIDE', mul(x, x), mul(pith, 2.0))), mul(M('SINE', phi), x))
    ring_w = add(0.0025, mul(r_ring, 0.0045))
    warp = n.fbm(vadd(stretched(0.25), seed), (3.0, 9.0, 25.0), (1.0, 0.45, 0.2))
    radial = add(radial, mul(sub(warp, 0.5), 0.025))

    # Knots: branches through the board, a few per square metre, 12 to 44 mm across, each with
    # the rings swirling round it.
    kv = voronoi(vadd(n._combine(mul(along, 0.6), s, 0.0), seed), 2.2, dims='2D')
    k_pick, k_size, _ = n._xyz(kv.outputs['Color'])
    k_rad = mul(add(0.006, mul(k_size, 0.016)), 2.2)  # in the Voronoi's units
    is_knot = ramp(k_pick, 0.42, 0.38)
    k_dist = kv.outputs['Distance']
    knot = mul(ramp(k_dist, k_rad, mul(k_rad, 0.8)), is_knot)
    k_bark = mul(ramp(M('ABSOLUTE', sub(k_dist, mul(k_rad, 0.9))), mul(k_rad, 0.18), 0.0), is_knot)
    halo = mul(ramp(k_dist, mul(k_rad, 3.5), k_rad), is_knot)
    radial = add(radial, mul(mul(halo, halo), 0.012))

    rings = n.mark('rings', M('DIVIDE', radial, ring_w))
    ring = M('FRACT', rings)
    rr_w, rr_d, _, _ = n.white(n._combine(M('FLOOR', rings), mul(r_seed, 31.0), 5.0))  # each year its own
    late = ramp(ring, add(0.42, mul(rr_w, 0.4)), 0.94)  # the latewood: dark and hard, ending sharply
    late = mul(late, add(0.5, mul(rr_d, 0.5)))
    fibre = n.noise(vadd(stretched(0.03), seed), 260.0, 2.0, 0.5)
    pores = n.noise(vadd(stretched(0.08), seed), 900.0, 1.0, 0.5)

    # Checks: splits along the grain, a fraction of a millimetre wide, in some lengths.
    cv = voronoi(vadd(n._combine(mul(along, 0.03), s, 0.0), seed), 18.0, 'DISTANCE_TO_EDGE', '2D')
    check = mul(ramp(cv.outputs['Distance'], 0.012, 0.003),
                ramp(n.noise(vadd(stretched(0.2), seed), 3.0, 2.0, 0.5), 0.58, 0.66))

    # The wood's colour: earlywood pale, latewood darker and redder; fibres and pores; each board
    # its own tone (±18 %) and between heartwood (redder, darker) and sapwood (paler, yellower).
    early = tuple(c * f for c, f in zip(base, (1.12, 1.10, 1.05)))
    latew = tuple(c * f for c, f in zip(base, (0.68, 0.58, 0.48)))
    wood = n.mix(mul(late, 0.85), early, latew)
    lum = add(1.0, mul(sub(r_tone, 0.5), 0.36))
    lum = add(lum, mul(sub(fibre, 0.5), 0.22))
    lum = sub(lum, mul(ramp(pores, 0.6, 0.75), 0.08))
    wood = vscale(wood, lum)
    heart = vscale(wood, n._combine(1.0, 0.86, 0.74))
    sap = vscale(wood, n._combine(1.06, 1.06, 0.98))
    wood = n.mix(r_hue, heart, sap)
    knot_col = vscale(lin((0.32, 0.18, 0.08)), add(0.75, mul(ring, 0.4)))
    wood = n.mix(knot, wood, knot_col)
    wood = n.mix(mul(k_bark, 0.8), wood, lin((0.06, 0.04, 0.03)))
    wood = vscale(wood, sub(1.0, add(mul(check, 0.6), mul(end_grain, 0.4))))
    wood = vscale(wood, sub(1.0, mul(seam, 0.55)))

    # Years in the shop: a film of grime in drifts, dirt in the crevices.
    drift = ramp(n.fbm(vadd(p, (4.4, 1.7, 8.2)), (0.6, 2.2, 8.0), (1.0, 0.5, 0.3)), 0.42, 0.7)
    crevice = n.cavity(0.04)
    up = n.facing_up()
    hands_z = mul(ramp(z, 0.5, 0.85), ramp(z, 1.9, 1.4))  # hand height, about the benches' tops and the doors' middles
    edge = n.edges(0.008)

    if not painted:
        rough = add(0.84, mul(sub(fibre, 0.5), 0.1))
        rough = sub(rough, mul(late, 0.06))
        rough = add(rough, mul(end_grain, 0.1))
        # Handled: the arrises darkened and polished by hands, most at hand height; grime on the
        # tops in drifts; oil spots and rings on them; dust where nothing moves.
        handled = mul(edge, add(0.35, mul(hands_z, 0.65)))
        handled = mul(handled, ramp(n.noise(vadd(p, seed), 6.0, 3.0, 0.6), 0.3, 0.55))
        colour = vscale(wood, sub(1.0, mul(drift, 0.3)))
        colour = n.mix(mul(handled, 0.65), colour, vscale(vscale(base, 0.38), n._combine(1.0, 0.92, 0.85)))
        oil_v = voronoi(vadd(p, seed), 3.0)
        o_pick, o_size, _ = n._xyz(oil_v.outputs['Color'])
        oil = mul(mul(ramp(oil_v.outputs['Distance'], add(0.1, mul(o_size, 0.25)), 0.05), ramp(o_pick, 0.3, 0.22)), up)
        oil = M('MAXIMUM', oil, mul(mul(ramp(M('ABSOLUTE', sub(oil_v.outputs['Distance'], mul(o_size, 0.3))), 0.015, 0.004),
                                        ramp(o_pick, 0.5, 0.44)), up))  # a ring where a can stood
        colour = n.mix(mul(oil, 0.6), colour, vscale(base, 0.3))
        # A working top: darkened with oil and handling in broad patches; scratched every way (the
        # contours of noise stretched along two directions), the scratches pale where fresh and
        # dark where dirt has filled them; dented by hammers.
        top = mul(up, hands_z)
        soaked = mul(top, ramp(n.fbm(vadd(p, seed), (1.5, 5.0), (1.0, 0.5)), 0.4, 0.7))
        colour = vscale(colour, sub(1.0, mul(soaked, 0.4)))
        px, py, pz = n._xyz(p)
        scratch = None
        for (cx, cy), sd in (((0.94, 0.34), 1.0), ((-0.5, 0.87), 2.0)):
            along_s = add(mul(px, cx), mul(py, cy))
            across_s = sub(mul(py, cx), mul(px, cy))
            line = n.noise(n._combine(mul(along_s, 0.04), across_s, add(pz, sd)), 30.0, 2.0, 0.5)
            line = ramp(M('ABSOLUTE', sub(line, 0.5)), 0.006, 0.0)
            scratch = line if scratch is None else M('MAXIMUM', scratch, line)
        scratch = mul(mul(scratch, top), ramp(n.noise(vadd(p, (1.0, 2.0, 3.0)), 4.0, 3.0, 0.6), 0.4, 0.6))
        fresh = ramp(n.noise(vadd(p, (8.0, 8.0, 1.0)), 12.0, 2.0, 0.5), 0.5, 0.55)
        colour = n.mix(mul(scratch, 0.6), colour, n.mix(fresh, vscale(base, 0.35), vscale(base, 1.2)))
        dv = voronoi(vadd(p, (3.0, 7.0, 1.0)), 30.0)
        dent = mul(mul(ramp(dv.outputs['Distance'], 0.25, 0.1), ramp(n._xyz(dv.outputs['Color'])[0], 0.2, 0.15)), top)
        colour = vscale(colour, sub(1.0, mul(dent, 0.3)))
        dust = mul(mul(up, ramp(n.noise(vadd(p, (2.1, 9.3, 0.4)), 1.5, 4.0, 0.6), 0.45, 0.7)), sub(1.0, hands_z))
        colour = n.mix(mul(dust, 0.35), colour, lin((0.52, 0.49, 0.44)))
        colour = n.mix(mul(crevice, 0.6), colour, vscale(base, 0.22))
        rough = sub(rough, add(add(mul(handled, 0.3), mul(oil, 0.3)), mul(soaked, 0.15)))
        rough = add(rough, mul(dust, 0.1))
        h = add(mul(late, 0.5), mul(fibre, 0.2))
        h = add(h, mul(knot, 0.15))
        h = sub(h, mul(check, 0.8))
        h = sub(h, mul(seam, 2.0))
        h = sub(h, mul(handled, mul(late, 0.3)))  # worn smooth where handled
        h = sub(h, add(mul(scratch, 0.5), mul(dent, 0.6)))
        normal = n.bump(h, 1.0, 0.0012)
        bsdf = n.principled(colour, clamp01(rough), normal)
        bsdf.inputs['Specular IOR Level'].default_value = 0.25  # bare, dry wood: a dull sheen
        return n.finish(bsdf)

    # Painted. The coat: brushed along the grain, mottled, a board here and there repainted in a
    # slightly different mix.
    paint = lin(painted)
    brush = n.noise(vadd(stretched(0.04), seed), 45.0, 3.0, 0.6)
    film = n.fbm(vadd(p, (7.1, 3.3, 0.9)), (0.8, 3.0), (1.0, 0.5))
    plum = add(1.0, mul(sub(brush, 0.5), 0.08))
    plum = add(plum, mul(sub(film, 0.5), 0.1))
    plum = add(plum, mul(sub(late, 0.5), 0.04))  # the grain telegraphing through the paint
    repaint = ramp(r_pick, 0.1, 0.07)
    coat = n.mix(repaint, paint, tuple(c * f for c, f in zip(paint, (1.07, 1.05, 0.98))))
    coat = vscale(coat, plum)
    # The knots' resin bleeding through, yellow-brown.
    bleed = mul(ramp(k_dist, mul(k_rad, 2.4), mul(k_rad, 0.8)), is_knot)
    coat = n.mix(mul(bleed, 0.4), coat, vscale(lin((0.55, 0.40, 0.18)), add(0.45, mul(paint[1], 0.8))))

    # Where it wears. Hands: near the sides of a door (both leaves' meeting and outer stiles, where
    # sliding doors are pushed), at hand height, on its upright faces. The object's own bounds find
    # its sides, across its wider horizontal axis.
    gx, gy, _ = n._xyz(n.new('ShaderNodeTexCoord').outputs['Generated'])
    wider = M('GREATER_THAN', dx, dy)
    gh = add(mul(gx, wider), mul(gy, sub(1.0, wider)))
    span = M('MAXIMUM', dx, dy)
    side_m = mul(M('MINIMUM', gh, sub(1.0, gh)), span)
    standing = sub(1.0, M('ABSOLUTE', n._xyz(nrm)[2]))
    push = mul(mul(ramp(side_m, 1.3, 0.25), hands_z), standing)
    push = mul(push, upright)  # the doors' boards stand: their grain is upright
    low = mul(ramp(z, 0.5, 0.0), standing)  # damp and boots at the foot

    pooled = clamp01(add(mul(seam, 1.5), mul(crevice, 1.2)))  # thick paint in the joints, which holds
    wear_n = n.noise(vadd(p, seed), 14.0, 5.0, 0.65)
    rubbed = mul(push, ramp(n.noise(vadd(stretched(0.3), seed), 9.0, 5.0, 0.7), 0.5, 0.68))  # in patches, not a disc
    abrade = clamp01(add(mul(edge, add(0.7, mul(wear_n, 1.0))), mul(rubbed, 0.95)))
    abrade = mul(abrade, sub(1.0, pooled))
    to_under = ramp(abrade, 0.42, 0.52)
    to_wood = ramp(abrade, 0.62, 0.74)

    down = ramp(n._xyz(nrm)[2], -0.3, -0.8)  # the roof boards' undersides
    # Water stains under the roof: blots (0.24 to 0.84 m) where it leaked, with a brown tide line.
    lv = voronoi(vadd(p, (13.0, 5.0, 2.0)), 0.5)
    l_pick, l_size, _ = n._xyz(lv.outputs['Color'])
    l_rad = add(0.12, mul(l_size, 0.3))
    l_d = add(lv.outputs['Distance'], mul(sub(n.noise(p, 3.0, 4.0, 0.6), 0.5), 0.12))
    leak = mul(ramp(l_pick, 0.3, 0.25), down)
    stain = mul(leak, add(mul(ramp(l_d, l_rad, sub(l_rad, 0.05)), 0.3),
                          mul(ramp(M('ABSOLUTE', sub(l_d, l_rad)), 0.025, 0.0), 0.7)))
    inside = mul(leak, ramp(l_d, l_rad, sub(l_rad, 0.1)))

    # Cracking and flaking along the grain: in patches stretched along it, more low down, where
    # hands go and where the roof leaked; the coat cracked into
    # long scales, some of which have lifted off.
    fz = ramp(n.fbm(vadd(stretched(0.2), seed), (2.5, 8.0), (1.0, 0.5)), 0.46, 0.64)
    fz = mul(fz, sub(1.0, mul(down, 0.2)))
    fz = clamp01(add(add(add(fz, mul(low, 0.6)), mul(rubbed, 0.3)), mul(inside, 0.8)))
    fz = mul(fz, sub(1.0, pooled))
    rag = n.noise(vadd(stretched(0.15), seed), 30.0, 6.0, 0.7)
    lift = add(mul(fz, 0.75), sub(rag, 0.5))  # ragged scales along the grain, islands of paint left in them
    flake = clamp01(mul(sub(lift, 0.5), 16.0))
    rim = clamp01(sub(clamp01(mul(sub(lift, 0.43), 16.0)), flake))  # the undercoat showing round each scale
    # Where the topcoat alone has lifted, the undercoat shows; elsewhere the wood.
    layer = ramp(n.noise(vadd(stretched(0.3), (9.0, 4.0, 2.0)), 6.0, 3.0, 0.6), 0.45, 0.55)
    layer = mul(layer, sub(1.0, mul(down, 0.85)))  # under the roof the damp lifts both coats
    scv = vadd(n._combine(mul(along, 0.15), s, 0.0), vscale(n.noise(vadd(p, seed), 40.0, 3.0, 0.6), 0.012))
    sc_e = voronoi(vadd(scv, seed), 70.0, 'DISTANCE_TO_EDGE', '2D')
    pcrack = mul(ramp(sc_e.outputs['Distance'], 0.03, 0.008), ramp(fz, 0.15, 0.5))
    bare = M('MAXIMUM', to_wood, mul(flake, sub(1.0, layer)))
    to_under = M('MAXIMUM', to_under, M('MAXIMUM', rim, mul(flake, layer)))

    # The wood under the paint: weathered grey, darkened with grease where hands go.
    grey = n.mix(0.7, vscale(wood, 0.8), vscale(lin((0.36, 0.34, 0.31)), lum))
    exposed = n.mix(clamp01(mul(push, 1.2)), grey, vscale(base, 0.3))
    # The old coat under it: pale cream under a dark coat, an older buff under a light one.
    under = lin((0.70, 0.66, 0.57)) if sum(painted) < 1.8 else lin((0.60, 0.52, 0.38))
    colour = n.mix(to_under, coat, under)
    colour = vscale(colour, sub(1.0, mul(pcrack, 0.45)))
    colour = n.mix(bare, colour, exposed)
    # Grime: in drifts, thicker on down faces (smoke under the roof); pooled paint deeper in the
    # joints, with the dirt; dust on the ledges; hand grime on the coat where it is pushed.
    colour = vscale(colour, sub(1.0, mul(drift, add(0.18, mul(down, 0.12)))))
    colour = n.mix(mul(pooled, 0.45), colour, vscale(coat, 0.45))
    smudge = mul(push, ramp(n.noise(vadd(p, (5.0, 1.0, 3.0)), 4.0, 4.0, 0.6), 0.35, 0.65))
    colour = n.mix(mul(smudge, 0.5), colour, vscale(vscale(paint, 0.35), n._combine(1.0, 0.92, 0.8)))
    colour = n.mix(mul(low, 0.35), colour, lin((0.30, 0.28, 0.25)))
    dust = mul(up, ramp(n.noise(vadd(p, (2.1, 9.3, 0.4)), 1.5, 4.0, 0.6), 0.3, 0.6))
    colour = n.mix(mul(dust, 0.5), colour, lin((0.56, 0.54, 0.50)))
    colour = n.mix(mul(stain, 0.55), colour, vscale(lin((0.50, 0.37, 0.20)), add(0.4, mul(paint[1], 0.6))))

    r = add(0.5, mul(sub(brush, 0.5), 0.1))
    r = add(r, mul(film, 0.08))
    r = sub(r, mul(pooled, 0.12))
    r = add(r, mul(to_under, 0.12))
    r = add(r, mul(bare, 0.22))
    r = sub(r, mul(push, 0.2))
    r = add(r, mul(add(drift, dust), 0.08))

    # The height: the wood's raised grain under the coat; the coat itself standing on it, with its
    # brushmarks; its cracks, the scales' edges and the bare wood below; the joints.
    hw = add(mul(late, 0.5), mul(fibre, 0.15))
    hw = sub(hw, mul(check, 0.6))
    h = add(mul(hw, 0.6), mul(sub(1.0, bare), 0.3))
    h = add(h, mul(sub(1.0, M('MAXIMUM', bare, mul(flake, layer))), 0.3))  # the undercoat a step below the topcoat
    h = add(h, mul(brush, mul(sub(1.0, bare), 0.15)))
    h = sub(h, mul(pcrack, 0.5))
    h = sub(h, mul(seam, 2.0))
    normal = n.bump(h, 1.0, 0.0012)
    return n.finish(n.principled(colour, clamp01(r), normal))


PAINT_EDGE = 0.02  # m: the Bevel radius that finds the arrises chipped; the chips reach a third of it in, so a 0.035 m sash bar keeps its middle
PAINT_DUST = (0.42, 0.39, 0.35)  # sRGB: the shop's dust on the paint


def paint(name, rgb, rough=0.5, metallic=0.0, wear=0.0, under=(0.35, 0.33, 0.30)):
    """A painted surface of the late 1920s, lead and oil paint or stoved enamel, years in a working
    shop (#81), built up in layers.

    The coat: its film thicker and thinner in patches, so its tone and gloss vary; each piece (an
    object, or an island of a joined one) its own mix and age; orange peel in the film, and on the
    brushed coats (rough above 0.3) brush marks, which show in the sheen. Grime in drifts over all.

    wear above 0 wears it: chips at the arrises (the Bevel node, through edges()) and knocks on the
    faces, through under (the primer: red oxide on steel, grey on the toolboxes) to the metal, the
    more the higher wear; at hand height (about the benches) the arrises are rubbed to bright metal
    and the coat smudged and polished by hands. Elsewhere the bare metal has rusted, the rust
    blooming under the paint round each chip, raising it, and running down the standing faces
    below (streaks()). Dust lies on the faces that look up, and grime in the crevices (the AO node,
    through cavity()).

    metallic is the coat's own (aluminium paint, galvanising, bare iron). Unpainted bare metal
    (metallic 0.5 or more, wear 0: the iron and the sheet aluminium) keeps its tone mottling and
    smudges, with no orange peel. A matte surface with no wear (rough 0.85 or more: the trees'
    leaves) is not a paint, and keeps a plain tone variation. The relief is bumped."""
    n = Nodes(name)
    M, ramp, clamp01, vadd, vscale = n.math, n.ramp, n.clamp01, n.vadd, n.vscale

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    base = lin(rgb)
    if rough >= 0.85 and not metallic and not wear:
        var = n.noise(n.coords('Object', 1.5), 1.0, 4, 0.5)
        colour = n.mix(mul(var, 0.3), base, tuple(c * 0.8 for c in base))
        r = add(rough, mul(sub(var, 0.5), 0.15))
        return n.finish(n.principled(colour, r))

    p = n.coords('Object')  # metres; world metres for the places' unrotated objects
    _, _, z = n._xyz(p)
    _, _, nz = n._xyz(n.new('ShaderNodeNewGeometry').outputs['Normal'])
    standing = sub(1.0, M('ABSOLUTE', nz))

    # Each piece its own: a seed for every texture, its tone, its hue (some yellowed with age).
    island = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    obj = n.new('ShaderNodeObjectInfo').outputs['Random']
    r_tone, r_hue, r_seed, _ = n.white(n._combine(mul(island, 97.0), mul(obj, 61.0), 0.0))
    pp = vadd(p, vscale(n._combine(r_tone, r_hue, r_seed), 41.0))

    bare_metal = metallic >= 0.5 and not wear
    film = n.fbm(pp, (0.6, 2.5, 10.0), (1.0, 0.55, 0.3))  # the film's thickness, in patches
    drift = ramp(n.fbm(vadd(pp, (4.4, 1.7, 8.2)), (0.5, 2.0, 7.0), (1.0, 0.5, 0.3)), 0.42, 0.72)
    lum = add(1.0, mul(sub(r_tone, 0.5), 0.2))
    lum = add(lum, mul(sub(film, 0.5), 0.3 if bare_metal else 0.22))
    coat = n.mix(mul(r_hue, 0.6), base, tuple(c * f for c, f in zip(base, (1.05, 1.01, 0.90))))
    coat = vscale(coat, lum)
    coat = vscale(coat, sub(1.0, mul(drift, 0.22)))
    r = add(rough, mul(sub(film, 0.5), 0.18))
    r = add(r, mul(drift, 0.1))

    if bare_metal:
        # Bare iron and aluminium: smudged by hands and oily rags, in patches glossier and darker.
        smudge = ramp(n.fbm(vadd(pp, (2.0, 5.0, 1.0)), (3.0, 12.0), (1.0, 0.5)), 0.5, 0.7)
        coat = vscale(coat, sub(1.0, mul(smudge, 0.15)))
        r = sub(r, mul(smudge, 0.12))
        return n.finish(n.principled(coat, clamp01(r), metallic=metallic))

    # The film's surface: orange peel; brush marks on the brushed coats, along the face's x (box
    # mapped), which on the members runs mostly along them.
    peel = n.noise(pp, 420.0, 2.0, 0.5)
    brushed = min(max((rough - 0.3) / 0.25, 0.0), 1.0)
    if brushed:
        brush = n.box(lambda v: n.noise(n._combine(mul(n._xyz(v)[0], 0.04), n._xyz(v)[1], r_seed), 1.0, 3.0, 0.6),
                      140.0, 0.15)
        r = add(r, mul(sub(brush, 0.5), 0.16 * brushed))
        coat = vscale(coat, add(1.0, mul(sub(brush, 0.5), 0.05 * brushed)))
        h = add(mul(peel, 0.25), mul(brush, 0.5 * brushed))
    else:
        h = mul(peel, 0.35)

    metal_k = metallic
    if wear:
        up = n.facing_up()
        crevice = ramp(n.cavity(0.06), 0.1, 0.6)
        edge = n.edges(PAINT_EDGE, 0.3)
        hands = mul(ramp(z, 0.75, 0.95), ramp(z, 1.6, 1.3))

        def faces(q, detail):
            """Where the coat fails on the faces at q: knocks (about 10 cm apart) and patches
            where the wear clusters (about 40 cm), the more the higher wear."""
            knock = n.noise(vadd(q, (3.0, 1.0, 7.0)), 9.0, detail, 0.7)
            cluster = n.noise(q, 2.5, min(detail, 4.0), 0.6)
            return add(mul(ramp(knock, 0.62 - 0.06 * wear, 0.66 - 0.06 * wear), 0.6),
                       mul(ramp(cluster, 0.5 - 0.1 * wear, 0.66 - 0.1 * wear), 0.42))

        # Where the coat fails, a: along the arrises in ragged lengths (gate), and on the faces;
        # ragged at every edge (jag). a above 0.45 shows the primer, above 0.7 the metal.
        gate = ramp(n.noise(vadd(pp, (7.0, 2.0, 5.0)), 7.0, 4.0, 0.6), 0.52 - 0.15 * wear, 0.6 - 0.15 * wear)
        rag = n.noise(pp, 22.0, 8.0, 0.72)
        jag = ramp(rag, 0.32, 0.68)
        a = mul(mul(edge, mul(add(0.2, mul(gate, 0.8)), jag)), 1.6 + 0.8 * wear)
        a = add(a, mul(faces(pp, 8.0), add(0.6, mul(jag, 0.8))))
        a = mul(a, sub(1.0, mul(crevice, 0.6)))  # paint pooled in the corners holds
        to_primer = ramp(a, 0.45, 0.48)
        to_metal = ramp(a, 0.7, 0.73)

        # Hands: the arrises at hand height rubbed back to bright metal, the coat round them
        # smudged dark and polished.
        rub = mul(mul(mul(hands, to_metal), clamp01(mul(edge, 3.0))), min(1.0, wear * 1.6))
        smudge = mul(hands, ramp(n.noise(vadd(pp, (5.0, 1.0, 3.0)), 5.0, 4.0, 0.6), 0.4, 0.65))
        # Rust on the metal left bare, but where hands keep it bright; blooming under the coat
        # round the chips (a brown halo, the paint lifted); running down the standing faces from
        # the chips above (the same failures, sampled higher up, in streaks()' runs).
        rust = mul(to_metal, sub(1.0, rub))
        bloom = mul(sub(ramp(a, 0.33, 0.47), to_primer), min(1.0, 0.4 + wear))
        above = None
        for dz, w in ((0.03, 0.6), (0.09, 0.35), (0.2, 0.2)):
            term = mul(ramp(faces(vadd(pp, (0.0, 0.0, dz)), 3.0), 0.4, 0.6), w)
            above = term if above is None else add(above, term)
        runs = n.streaks(p, add(z, 0.1), 1000.0)  # its top always 0.1 m above: its runs alone
        drip = mul(mul(clamp01(above), runs), mul(standing, min(1.0, 0.3 + wear)))
        drip = mul(drip, sub(1.0, to_metal))

        # The colours: the primer (under), the steel, polished where rubbed, the rust.
        primer = vscale(lin(under), add(0.9, mul(film, 0.2)))
        rn = n.noise(pp, 60.0, 4.0, 0.6)
        rust_col = n.mix(ramp(rn, 0.35, 0.65), lin((0.40, 0.18, 0.07)), lin((0.18, 0.08, 0.04)))
        rust_col = n.mix(mul(ramp(rn, 0.62, 0.75), 0.8), rust_col, lin((0.56, 0.29, 0.10)))
        stain_col = lin((0.42, 0.21, 0.08))  # rust carried in water: thin, orange
        steel_col = vscale(lin((0.40, 0.40, 0.41)), add(0.85, mul(rag, 0.3)))
        bright = lin((0.62, 0.62, 0.63))
        colour = n.mix(to_primer, coat, primer)
        colour = n.mix(to_metal, colour, steel_col)
        colour = n.mix(mul(rust, min(1.0, 0.55 + wear)), colour, rust_col)
        colour = n.mix(rub, colour, bright)
        colour = n.mix(mul(bloom, 0.6), colour, stain_col)
        colour = n.mix(mul(drip, 0.65), colour, stain_col)
        colour = n.mix(mul(smudge, 0.4), colour, vscale(coat, 0.45))
        dust = mul(mul(up, ramp(n.noise(vadd(pp, (2.1, 9.3, 0.4)), 1.8, 4.0, 0.6), 0.25, 0.55)),
                   sub(1.0, mul(hands, 0.3)))
        colour = n.mix(mul(dust, 0.7), colour, lin(PAINT_DUST))
        colour = n.mix(mul(crevice, 0.55), colour, vscale(coat, 0.3))
        low = mul(ramp(z, 0.35, 0.0), standing)  # floor splash and boots at the foot
        colour = n.mix(mul(low, 0.4), colour, lin((0.24, 0.22, 0.20)))

        bare = clamp01(add(to_metal, rub))
        r = add(r, mul(to_primer, 0.18))
        r = add(r, mul(rust, 0.4))
        r = sub(r, mul(rub, 0.35))
        r = sub(r, mul(smudge, 0.15))
        r = add(r, mul(add(dust, mul(crevice, 0.5)), 0.35))
        r = add(r, mul(bloom, 0.2))
        r = add(r, mul(low, 0.15))
        metal_k = add(mul(metallic, sub(1.0, to_primer)), mul(to_metal, sub(1.0, rust)))
        metal_k = mul(metal_k, sub(1.0, mul(dust, 0.8)))

        # The height: the coat on the primer a step above the metal; rust pitted, its bloom raised.
        h = add(mul(h, sub(1.0, to_primer)), add(mul(sub(1.0, to_primer), 0.4), mul(sub(1.0, to_metal), 0.3)))
        h = add(h, mul(bloom, 0.35))
        h = sub(h, mul(mul(rust, ramp(rn, 0.5, 0.2)), 0.3))
        h = sub(h, mul(bare, 0.1))
    else:
        # Untouched: dust on the tops alone.
        dust = mul(n.facing_up(), ramp(n.noise(vadd(pp, (2.1, 9.3, 0.4)), 1.8, 4.0, 0.6), 0.35, 0.65))
        coat = n.mix(mul(dust, 0.45), coat, lin(PAINT_DUST))
        r = add(r, mul(dust, 0.2))
        colour = coat

    b = n.principled(colour, clamp01(r), n.bump(h, 1.0, 0.0005))
    n._val(b.inputs['Metallic'], metal_k)
    n._val(b.inputs['Specular IOR Level'], sub(0.5, mul(dust, 0.3)))  # dust is matte
    return n.finish(b)


def steel(name, rgb=(0.20, 0.21, 0.22), rough=0.55, rust=0.15):
    """Painted structural steel: the paint on red-oxide primer, chipped at the arrises through to
    the steel, rusting there and running down, dusty on top (paint(), its wear 0.25 more than
    rust: decades up in the roof)."""
    return paint(name, rgb, rough, wear=min(1.0, 0.25 + rust), under=(0.30, 0.16, 0.08))


CORRUGATED_SHEET = (0.76, 2.44)  # m: a sheet's cover width across the corrugation, and its length along it on a wall (8 ft)
CORRUGATED_ROOF_SHEET = 4.25  # m: a roof sheet's length down the arch, from purlin to purlin (hangar.py's 16 bays)
CORRUGATED_DEPTH = 0.019  # m, crest to trough of a 3-inch corrugation: the Displacement node's Scale
CORRUGATED_EAVES = 8.3  # m: the top of the hangar's side walls, under the gutters (hangar.SPRING + 0.3)


def corrugated(name, rgb, axis='Z', pitch=0.076, rough=0.5, rust=0.2, swizzle=None, renewed=0.07, bled=None,
               sign=None):
    """Galvanised corrugated iron, painted, of the late 1920s, years out in the weather (#81).

    The corrugation is one height, a sine of pitch across the sheet, its ridges running along axis
    ('Z' up a wall; 'X' down a roof's arch from the crown at X 0), CORRUGATED_DEPTH deep: displaced
    where the surface is subdivided and bumped everywhere else (displace()). On it, the sheets:
    CORRUGATED_SHEET wide, each laid a little off its neighbours, each its own paint (a few
    replaced, fresher), lapped over the course below every sheet length (on the roof at the
    purlins), the lap a shadowed line with its cut edge rusting, and fixed by rows of bolts (in the
    troughs on a wall, on the crests on a roof), each with a rust halo that runs down the sheet
    (streaks()). The paint chalks and fades, most where it faces the sun (surroundings.TO_SUN) and
    on the crests; a north face stays damp, greener and dirtier. Dirt collects in the troughs and
    runs down from the laps; the paint fails in patches to the dull zinc and then to rust, the more
    the higher rust, and the rust runs down below it. On the side walls ('yz') wet runs come down
    from the gutters; at the foot of a wall, splash-back from the ground, dark and wet.

    renewed is the share of sheets replaced since. bled (spacing, top, length) runs rust down a wall
    from the steel behind or on it (#83): from the height top, every spacing metres about 0, over length
    metres.

    sign (image, x, top, width, height) is signwriter's paint on a wall that faces north (+Y), from the
    image of that name the faces script draws (#34): x its middle, top its top edge's height. It is paint
    over the sheets' own, on the outer face, so it chalks, dirties, rusts and fails with them. A build
    needs the image (npm run faces)."""
    from surroundings import TO_SUN  # the package imports this module: read at call time

    n = Nodes(name)
    M, ramp, clamp01, vadd, vscale = n.math, n.ramp, n.clamp01, n.vadd, n.vscale

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    def dot(v, w):
        d = n.new('ShaderNodeVectorMath')
        d.operation = 'DOT_PRODUCT'
        n._val(d.inputs[0], v)
        n._val(d.inputs[1], w)
        return d.outputs['Value']

    p = n.coords('Object')  # world metres: the places' objects are unrotated
    px, _, z = n._xyz(p)
    tx, ty, tz = n._xyz(n.coords('Object', 1.0, swizzle))
    across, along = (tx, ty) if axis in ('Z', 'Y') else (ty, tx)
    wall = axis == 'Z'
    if wall:
        # Up the wall; each wall its own seed, from its place along its normal in steps of 7 m (not
        # the place itself, which the displacement moves).
        u, length, seed = along, CORRUGATED_SHEET[1], M('ROUND', M('DIVIDE', tz, 7.0))
    else:  # a roof: uphill is toward the crown, at 0; each side its own
        u, length, seed = mul(M('ABSOLUTE', along), -1.0), CORRUGATED_ROOF_SHEET, M('SIGN', along)
    normal = n.new('ShaderNodeNewGeometry').outputs['Normal']  # toward the viewer, on either face
    standing = sub(1.0, M('ABSOLUTE', n._xyz(normal)[2]))

    # The corrugation: 0 in the troughs, 1 on the crests.
    hc = add(0.5, mul(M('SINE', mul(across, 2 * math.pi / pitch)), 0.5))
    trough = ramp(hc, 0.5, 0.05)

    # The sheets: courses up the wall (j), sheets across (i), each course laid a little off.
    j = M('FLOOR', M('DIVIDE', u, length))
    d = sub(u, mul(j, length))  # metres up from this sheet's lower edge
    jx, _, _, _ = n.white(n._combine(j, seed, 3.1))
    wobble = mul(sub(n.noise(n._combine(mul(u, 0.3), seed, 0.0), 1.0, 2.0, 0.5), 0.5), 0.04)
    ia = M('DIVIDE', add(across, add(mul(sub(jx, 0.5), 0.06), wobble)), CORRUGATED_SHEET[0])
    i = M('FLOOR', ia)
    r_tone, r_hue, r_rust, r_new = n.white(n._combine(i, j, seed))
    fresh = ramp(r_new, 1.0 - renewed, 1.005 - renewed)  # a sheet replaced since: its paint newer
    worst = mul(ramp(r_rust, 0.8, 0.95), sub(1.0, fresh))  # a sheet rusting worse than the rest
    pp = vadd(p, vscale(n._combine(seed, mul(seed, 0.7), 0.0), 13.0))
    sv = n._combine(across, seed, u)  # for streaks(): across, the wall's seed, and up (the height)

    # The laps: each sheet's lower edge over the course below, a shadow just under it.
    lap_shadow = ramp(d, length - 0.014, length - 0.002)
    lap_edge = ramp(d, 0.035, 0.0)  # the cut edge, where the rust starts
    # The fixings: rows through the lap and at the mid rail, every second corrugation, in the
    # troughs on a wall and on the crests on a roof.
    phase = pitch * (0.75 if wall else 0.25)
    # Across from the nearest column of fixings, which are in the middles of cells of two pitches.
    fa = n.mark('from fixing', sub(M('FLOORED_MODULO', sub(across, phase), 2 * pitch), pitch))
    rows = (0.06, length / 2)
    fd = M('MINIMUM', M('ABSOLUTE', sub(d, rows[0])), M('ABSOLUTE', sub(d, rows[1])))
    fdist = M('SQRT', add(mul(fa, fa), mul(fd, fd)))
    head = ramp(fdist, 0.009, 0.006)
    halo = mul(ramp(fdist, 0.04, 0.008), ramp(n.noise(pp, 6.0, 2.0, 0.5), 0.35, 0.6))
    column = ramp(M('ABSOLUTE', fa), 0.04, 0.01)  # a fixing's run spreads down its trough (or off its crest)
    row_above = add(rows[0], add(mul(M('GREATER_THAN', d, rows[0]), rows[1] - rows[0]),
                                 mul(M('GREATER_THAN', d, rows[1]), length + rows[0] - rows[1])))
    fix_top = add(mul(j, length), row_above)
    # Each fixing its own: whether it runs at all (the more the higher rust), and how far.
    k = n.mark('fixing', M('FLOOR', M('DIVIDE', sub(across, phase), 2 * pitch)))
    f_runs, f_len, _, _ = n.white(n._combine(k, fix_top, add(seed, 0.5)))
    fix_runs = mul(ramp(n.streaks(n._combine(mul(across, 0.4), seed, u), fix_top, 1000.0), 0.0, 0.45), column)
    fix_runs = mul(fix_runs, ramp(f_runs, 0.62 - 0.6 * rust, 0.64 - 0.6 * rust))
    fix_runs = mul(fix_runs, M('POWER', ramp(sub(fix_top, u), add(0.2, mul(f_len, 1.6)), 0.0), 0.6))

    # The paint: each sheet's own tone and age; chalked and faded toward the sun and on the crests;
    # a north face damp and greener; drifts of grime over the whole.
    base = lin(rgb)
    coat = n.mix(mul(r_hue, 0.7), base, tuple(c * f for c, f in zip(base, (1.06, 1.02, 0.9))))
    coat = vscale(coat, add(add(1.0, mul(sub(r_tone, 0.5), 0.4)), mul(fresh, -0.15)))
    if sign:
        # Read from the north, where +X is to the left: u runs toward -X.
        image, sx, top, sw, sh = sign
        img = n.new('ShaderNodeTexImage')
        img.image = bpy.data.images.load(faces_image(image, 'the sign'), check_existing=True)
        img.extension, img.interpolation = 'CLIP', 'Cubic'
        n.link(n._combine(sub(0.5, M('DIVIDE', sub(px, sx), sw)), M('DIVIDE', sub(z, top - sh), sh), 0.0),
               img.inputs['Vector'])
        outer = M('GREATER_THAN', n._xyz(normal)[1], 0.0)
        coat = n.mix(n.mark('sign', mul(img.outputs['Alpha'], outer)), coat, img.outputs['Color'])
    patch = ramp(n.fbm(pp, (0.25, 0.9, 3.5), (1.0, 0.6, 0.3)), 0.38, 0.62)
    sun = clamp01(dot(normal, tuple(TO_SUN)))
    chalk = mul(mul(add(0.3, mul(sun, 0.7)), add(0.5, mul(patch, 0.8))), add(0.75, mul(hc, 0.4)))
    chalk = clamp01(mul(mul(chalk, add(0.7, mul(r_hue, 0.6))), sub(1.0, mul(fresh, 0.8))))
    coat = n.mix(mul(chalk, 0.42), coat, lin((0.72, 0.73, 0.71)))
    north = mul(clamp01(dot(normal, (0.0, 1.0, 0.0))), patch)
    coat = n.mix(mul(north, 0.22), coat, lin((0.27, 0.31, 0.24)))
    drift = ramp(n.fbm(vadd(pp, (5.2, 1.3, 7.7)), (0.15, 0.6, 2.4), (1.0, 0.5, 0.25)), 0.4, 0.75)
    colour = vscale(coat, sub(1.0, mul(drift, 0.25)))
    # Weathering down the standing sheets in long runs, lighter and darker, a few metres long.
    vruns = ramp(n.noise(n._combine(across, seed, mul(u, 0.06)), 4.0, 3.0, 0.55), 0.36, 0.64)
    colour = vscale(colour, add(1.0, mul(mul(sub(vruns, 0.5), 0.32), standing)))

    # Dirt: in the troughs, thicker in vertical runs; washed down from each lap in wide runs.
    tr_runs = n.noise(n._combine(mul(across, 4.0), seed, mul(u, 0.15)), 3.0, 3.0, 0.6)
    dirt = mul(trough, add(0.25, mul(ramp(tr_runs, 0.4, 0.7), 0.75)))
    dirt = mul(dirt, add(0.4, mul(standing, 0.6)))
    # (streaks() stretches its runs 20 times along its z: z given at a quarter scale stretches these 80
    # times, a few metres long and 20 cm wide)
    grime = n.streaks(n._combine(mul(across, 0.12), seed, mul(u, 0.25)), mul(add(j, 1.0), length * 0.25), 0.45)
    grime = ramp(grime, 0.12, 0.6)
    low = ramp(z, 3.0, 0.3) if wall else 0.0  # the foot of a wall dirtier
    colour = n.mix(mul(dirt, 0.6), colour, lin((0.20, 0.19, 0.17)))
    colour = n.mix(mul(grime, 0.65), colour, vscale(colour, 0.45))
    if wall:
        colour = n.mix(mul(low, 0.3), colour, vscale(colour, 0.7))

    # The paint failing: in patches, worse on the worst sheets, at the laps' cut edges and low on a
    # wall; first to the dull zinc, then to rust.
    fail = n.fbm(vadd(pp, (2.0, 8.0, 3.0)), (1.2, 5.0, 18.0), (1.0, 0.7, 0.55))
    a = add(fail, mul(worst, 0.06))
    a = add(a, mul(mul(lap_edge, ramp(n.noise(pp, 4.0, 3.0, 0.6), 0.35, 0.6)), 0.3))
    a = add(a, mul(ramp(z, 1.2, 0.0), 0.12 if wall else 0.0))
    a = add(a, mul(halo, 0.25))
    a = sub(a, mul(fresh, 0.3))
    t = 0.63 - 0.25 * rust
    to_zinc = ramp(a, t, t + 0.02)
    to_rust = ramp(a, t + 0.07, t + 0.09)
    rn = n.noise(pp, 50.0, 4.0, 0.6)
    zinc = vscale(lin((0.48, 0.49, 0.48)), add(0.85, mul(rn, 0.3)))  # weathered zinc: dull grey
    rust_col = n.mix(ramp(rn, 0.35, 0.65), lin((0.38, 0.21, 0.10)), lin((0.19, 0.10, 0.05)))
    colour = n.mix(to_zinc, colour, zinc)
    colour = n.mix(mul(to_rust, 0.9), colour, rust_col)
    colour = n.mix(mul(halo, 0.45), colour, lin((0.36, 0.20, 0.10)))
    colour = n.mix(mul(head, 0.6), colour, lin((0.22, 0.13, 0.08)))

    # Rust carried down: from the fixings, from the laps' cut edges, from the rusting patches above.
    lap_runs = n.streaks(sv, mul(add(j, 1.0), length), 0.35 + 0.6 * rust)
    above = None
    # (sampled higher up a wall; on a roof, whose uphill is not Z, where it is)
    for dz, w in ((0.1, 0.6), (0.3, 0.45), (0.7, 0.3), (1.2, 0.2)) if wall else ((0.0, 0.8),):
        q = vadd(pp, (0.0, 0.0, dz))
        term = mul(ramp(n.fbm(vadd(q, (2.0, 8.0, 3.0)), (1.2, 5.0), (1.0, 0.7)), t - 0.03, t + 0.05), w)
        above = term if above is None else add(above, term)
    runs = n.streaks(sv, add(u, 0.1), 1000.0)  # its top always 0.1 m above: its runs alone
    stain = add(mul(fix_runs, 1.2), mul(lap_runs, 0.8))
    stain = add(stain, mul(mul(clamp01(above), runs), 0.7))
    stain = mul(clamp01(stain), mul(min(1.0, 0.45 + rust), sub(1.0, to_rust)))
    if bled:
        # Each joint's own: how wide it bleeds and how far down. Runs about 10 cm wide, which E can see.
        spacing, top, reach = bled
        at = M('ROUND', M('DIVIDE', across, spacing))
        b_wide, b_long, _, _ = n.white(n._combine(at, seed, 8.8))
        off = M('ABSOLUTE', sub(across, mul(at, spacing)))
        spread = ramp(off, add(0.45, mul(b_wide, 0.8)), 0.12)
        streak = ramp(n.noise(n._combine(across, seed, mul(u, 0.05)), 7.0, 3.0, 0.6), 0.36, 0.58)
        fall = ramp(sub(top, u), mul(add(0.4, mul(b_long, 0.6)), reach), 0.0)
        bleed = mul(mul(spread, add(0.25, mul(streak, 0.75))), mul(M('POWER', fall, 0.7), M('LESS_THAN', u, top)))
        stain = M('MAXIMUM', stain, n.mark('bled', clamp01(mul(bleed, 1.3))))
    colour = n.mix(mul(stain, 0.7), colour, lin((0.36, 0.21, 0.11)))

    # Water: wet runs down from the gutters (the side walls); splash-back at the foot of a wall.
    wet = 0.0
    if swizzle == 'yz':
        wet = n.streaks(n._combine(mul(across, 0.15), seed, mul(z, 0.25)), CORRUGATED_EAVES * 0.25, 4.0 * 0.25)
        colour = n.mix(mul(wet, 0.5), colour, vscale(colour, 0.45))
    splash = mul(ramp(z, 0.9, 0.05), mul(standing, ramp(n.noise(pp, 3.0, 4.0, 0.6), 0.3, 0.6)))
    colour = n.mix(mul(splash, 0.55), colour, lin((0.22, 0.19, 0.15)))
    colour = n.mix(mul(lap_shadow, 0.55), colour, vscale(colour, 0.35))

    r = add(rough + 0.2, mul(chalk, 0.25))  # aged paint: dull, the more where it has chalked
    r = add(r, mul(add(dirt, drift), 0.12))
    r = add(r, mul(to_zinc, 0.1))
    r = add(r, mul(to_rust, 0.3))
    r = sub(r, mul(add(wet, mul(splash, 0.5)), 0.3))
    metal = mul(mul(to_zinc, sub(1.0, to_rust)), 0.6)

    # The height: the corrugation; the bolt heads proud of it; a notch at each lap's edge. The paint
    # standing above the zinc and the rust pitted are a finer bump.
    h = add(mul(hc, 0.9), mul(head, 0.12))
    h = sub(h, mul(ramp(d, 0.004, 0.0), 0.15))
    n.displace(h, CORRUGATED_DEPTH)
    fine = add(mul(sub(1.0, to_zinc), 0.4), mul(to_rust, mul(ramp(rn, 0.5, 0.2), -0.3)))
    fine = add(fine, mul(n.noise(pp, 300.0, 2.0, 0.5), 0.15))
    b = n.principled(colour, clamp01(r), n.bump(fine, 1.0, 0.0005))
    n._val(b.inputs['Metallic'], metal)
    # Chalked paint is matte: little sheen, so the bright sky and apron do not veil the sheet's tone.
    n._val(b.inputs['Specular IOR Level'], add(sub(0.3, mul(chalk, 0.2)), mul(fresh, 0.15)))
    return n.finish(b)


GLASS_DUST = (0.55, 0.52, 0.46)  # sRGB: the dust that settles on the glass
GLASS_GRIME = (0.30, 0.27, 0.23)  # sRGB: the grime that collects in a pane's corners and along its foot
GLASS_LIMEWASH = (0.86, 0.86, 0.83)  # sRGB: the wash brushed on a pane to keep the sun off a bench


def glass(name, dirt=0.25, tint=(0.88, 0.92, 0.90)):
    """Thin window glass of the 1920s, years in a sash (#81). One sheet per window: it lets the
    light through, sun and shadow included, as a Transparent BSDF mixed with a Glossy one by
    Fresnel (the plan, Glass keeps its transparent and glossy mix), and the dirt is a Diffuse and
    Translucent mix over that, so it stays thin enough for the sun to come through.

    The panes are told apart by the 'panes' UV map sash() gives the glass (0..cols, 0..rows) and
    the window by its object's random number. Each pane is its own sheet of drawn glass: its own
    faint green, and its own waviness, a gentle ripple along the draw that wobbles its reflections.
    A few were replaced since, clearer, flatter and cleaner; a few are cracked from a point, their
    shards each tilted a little so the reflection breaks at the cracks, and the cracks dark with
    dirt; one in a great many is limewashed. On every pane: a film of dust, thicker in drifts;
    grime collected along its foot and in its corners against the bars, with a tide line where
    the rain stands; runs of dried rain down from the bar above; and the spots of dried drops. The
    higher dirt, the dirtier. Glass with no 'panes' map (the hangar's skylights) is one pane,
    with the dust, the runs and the spots but no corners."""
    n = Nodes(name)
    M, ramp, clamp01, vadd, vscale = n.math, n.ramp, n.clamp01, n.vadd, n.vscale
    D = dirt / 0.3  # the workshop's glass is the measure

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    def voronoi(vec, scale, feature='F1'):
        v = n.new('ShaderNodeTexVoronoi')
        v.feature = feature
        n.link(vec, v.inputs['Vector'])
        v.inputs['Scale'].default_value = scale
        return v

    p = n.coords('Object')  # world metres: the places' objects are unrotated
    x, y, z = n._xyz(p)
    uvp = n.new('ShaderNodeUVMap')
    uvp.uv_map = 'panes'
    pu, pv, _ = n._xyz(uvp.outputs['UV'])
    has = ramp(add(pu, pv), 0.0, 0.01)  # 0 where there is no 'panes' map
    i, j = M('FLOOR', pu), M('FLOOR', pv)
    a, b = sub(pu, i), sub(pv, j)  # across and up the pane, 0..1
    win = mul(n.new('ShaderNodeObjectInfo').outputs['Random'], 977.0)
    r_tone, r_green, r_wave, r_new = n.white(n._combine(i, j, win))
    r_crack, r_cx, r_cy, r_wash = n.white(n._combine(i, j, add(win, 17.3)))
    r_dirt, r_runs, _, _ = n.white(n._combine(i, j, add(win, 41.9)))
    replaced = ramp(r_new, 0.92, 0.921)
    kept = sub(1.0, replaced)
    cracked = mul(mul(ramp(r_crack, 0.95, 0.951), kept), has)
    washed = mul(mul(ramp(r_wash, 0.988, 0.989), kept), has)
    pane = n._combine(mul(r_tone, 31.0), mul(r_green, 17.0), mul(r_wave, 23.0))  # an offset of its own
    pp = vadd(p, pane)

    # Waviness: drawn glass ripples along the draw (across the pane), each pane its own, and a
    # replaced pane flatter. The ripple is a height in metres for the Bump node.
    h = n._combine(mul(x, 0.22), mul(y, 0.22), z)
    wave = n.noise(vadd(h, pane), 5.0, 3.0, 0.45)
    wave = mul(sub(wave, 0.5), add(0.35, mul(r_wave, 0.65)))
    wave = mul(wave, sub(1.0, mul(replaced, 0.75)))
    # Cracks: from a point in the pane, a few cracks radiating to its edges with a few across, in
    # polar coordinates about the point (cells long along the radius), each shard tilted a little.
    hx, hy = add(0.2, mul(r_cx, 0.6)), add(0.2, mul(r_cy, 0.6))
    dx, dy = sub(a, hx), sub(b, hy)
    r = M('MAXIMUM', M('SQRT', add(mul(dx, dx), mul(dy, dy))), 0.03)
    polar = n._combine(mul(M('ARCTAN2', dy, dx), 0.3), mul(r, 0.6), mul(r_cx, 40.0))
    warp = vadd(polar, vscale(n._combine(sub(n.noise(polar, 4.0, 2.0, 0.5), 0.5),
                                         sub(n.noise(vadd(polar, (5.2, 1.3, 0.0)), 4.0, 2.0, 0.5), 0.5), 0.0),
                              0.12))
    shards = voronoi(warp, 3.5)
    lines = mul(voronoi(warp, 3.5, 'DISTANCE_TO_EDGE').outputs['Distance'], M('DIVIDE', r, 0.3))  # in the pane
    reach = ramp(r, 1.0, 0.25)
    crack = mul(mul(ramp(lines, 0.005, 0.0012), reach), cracked)
    # Each shard a plane of its own slope, through its middle, fading to none at its cracks.
    sx, sy, _ = n._xyz(shards.outputs['Color'])
    ox, oy, _ = n._xyz(n.vadd(n._combine(a, b, 0.0), vscale(n._combine(hx, hy, 0.0), -1.0)))
    tilt = add(mul(sub(sx, 0.5), ox), mul(sub(sy, 0.5), oy))
    tilt = mul(mul(tilt, ramp(lines, 0.001, 0.006)), mul(reach, cracked))
    height = add(mul(wave, 0.0006), mul(tilt, 0.006))
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 1.0
    bump.inputs['Distance'].default_value = 1.0
    n.link(height, bump.inputs['Height'])
    normal = bump.outputs['Normal']

    # The dirt, as factors of the Diffuse mix (0 clean, 1 opaque).
    dust = ramp(n.fbm(pp, (0.7, 2.6, 11.0), (1.0, 0.6, 0.35)), 0.36, 0.64)
    fine = n.noise(pp, 60.0, 2.0, 0.6)
    wob = mul(sub(n.noise(pp, 4.0, 3.0, 0.55), 0.5), 0.22)  # the grime's edge, wandering
    foot = M('POWER', ramp(add(b, wob), 0.3, 0.0), 1.6)
    tide = mul(ramp(M('ABSOLUTE', sub(add(b, mul(wob, 0.4)), 0.07)), 0.03, 0.008),
               ramp(n.noise(pp, 9.0, 3.0, 0.5), 0.42, 0.6))
    ea = M('MINIMUM', a, sub(1.0, a))
    eb = M('MINIMUM', b, sub(1.0, b))
    corner = mul(ramp(add(ea, mul(wob, 0.3)), 0.22, 0.0), ramp(add(eb, mul(wob, 0.3)), 0.22, 0.0))
    corner = M('POWER', corner, 0.7)
    corner = mul(corner, add(1.0, mul(ramp(b, 0.5, 0.0), 0.6)))  # the lower corners the worse
    rim = ramp(M('MINIMUM', ea, eb), 0.03, 0.0)  # against the bars and the putty
    grime = mul(clamp01(add(add(mul(foot, 0.75), mul(corner, 1.1)), add(mul(rim, 0.4), mul(tide, 0.35)))), has)
    # Rain runs down from the bar above, each its own length, dried to a pale mineral trace.
    # On glass with no panes, which lies along the roof's arch, they run the whole way down it, along X.
    rx = mul(x, add(0.05, mul(has, 0.95)))
    stretched = n._combine(rx, y, mul(z, 0.05))
    runs = ramp(n.noise(vadd(stretched, pane), 40.0, 3.0, 0.5), 0.52, 0.72)
    runs = mul(runs, ramp(n.noise(n._combine(mul(rx, 3.0), mul(y, 3.0), mul(r_runs, 9.0)), 2.0, 2.0, 0.5),
                          0.48, 0.62))
    reach_down = add(0.25, mul(n.noise(n._combine(mul(x, 9.0), mul(y, 9.0), mul(r_tone, 7.0)), 1.0, 2.0, 0.5), 1.1))
    fall = mul(sub(1.0, b), has)  # how far down from the pane's top
    runs = n.mark('runs', mul(runs, ramp(sub(fall, reach_down), 0.0, -0.25)))
    spots = voronoi(pp, 140.0)
    spots = mul(ramp(spots.outputs['Distance'], 0.32, 0.12), ramp(n.noise(pp, 3.0, 2.0, 0.5), 0.45, 0.65))
    film = add(add(mul(dust, 0.16), mul(fine, 0.08)), add(mul(runs, 0.22), mul(spots, 0.14)))
    fac = mul(add(film, mul(grime, 0.55)), mul(D, sub(1.0, mul(replaced, 0.7))))
    fac = mul(fac, add(0.6, mul(r_dirt, 0.8)))  # some panes cleaned more lately than others
    fac = M('MINIMUM', fac, 0.72)  # dirt, never so thick the sun is lost
    fac = M('MAXIMUM', fac, mul(crack, 0.85))
    wash = mul(washed, add(0.62, mul(ramp(n.noise(n._combine(x, y, mul(z, 0.3)), 18.0, 3.0, 0.6), 0.3, 0.7), 0.25)))
    fac = M('MAXIMUM', fac, wash)

    colour = n.mix(clamp01(mul(grime, 1.4)), lin(GLASS_DUST), lin(GLASS_GRIME))
    colour = n.mix(crack, colour, lin((0.12, 0.11, 0.10)))
    colour = n.mix(ramp(wash, 0.3, 0.6), colour, lin(GLASS_LIMEWASH))
    colour = vscale(colour, add(0.9, mul(dust, 0.2)))

    # The glass: each pane's own faint green, a replaced pane clearer.
    t = lin(tint)
    green = n.mix(r_green, t, (t[0] * 0.95, t[1] * 1.0, t[2] * 0.96))
    green = vscale(green, sub(1.0, mul(r_tone, 0.05)))
    clearer = n.mix(replaced, green, tuple(0.5 * c + 0.5 * 0.96 for c in t))
    lw = n.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.12
    n.link(normal, lw.inputs['Normal'])
    clear = n.new('ShaderNodeBsdfTransparent')
    n.link(clearer, clear.inputs['Color'])
    gloss = n.new('ShaderNodeBsdfGlossy')
    n._val(gloss.inputs['Roughness'], add(0.03, mul(clamp01(mul(fac, 1.5)), 0.12)))
    n.link(normal, gloss.inputs['Normal'])
    mix = n.new('ShaderNodeMixShader')
    n.link(lw.outputs['Fresnel'], mix.inputs['Fac'])
    n.link(clear.outputs[0], mix.inputs[1])
    n.link(gloss.outputs[0], mix.inputs[2])
    # The dirt: lit from the side it is seen from, and glowing a little with the light behind it.
    diffuse = n.new('ShaderNodeBsdfDiffuse')
    n.link(colour, diffuse.inputs['Color'])
    translucent = n.new('ShaderNodeBsdfTranslucent')
    n.link(colour, translucent.inputs['Color'])
    film_bsdf = n.new('ShaderNodeMixShader')
    film_bsdf.inputs['Fac'].default_value = 0.4
    n.link(diffuse.outputs[0], film_bsdf.inputs[1])
    n.link(translucent.outputs[0], film_bsdf.inputs[2])
    dirty = n.new('ShaderNodeMixShader')
    n.link(fac, dirty.inputs['Fac'])
    n.link(mix.outputs[0], dirty.inputs[1])
    n.link(film_bsdf.outputs[0], dirty.inputs[2])
    return n.finish(dirty)


GRASS_RUNWAY = (15.0, -200.0, 1200.0)  # runway.py's asphalt: half its width, and its ends along Y (the tests check they agree)
GRASS_SWATHE = 5.5  # m: the width of one pass of the gang mowers, which leave the stripes along Y
# The tracks worn across the field to the runway's edges, where aircraft turn on and off: the
# point on the edge where each joins (x, y) and its bearing out into the field (degrees from +X).
GRASS_TRACKS = (((-15.0, 26.0), 160.0), ((15.0, -9.0), -25.0))
GRASS_LANE_X = 41.0  # a cart track round the field, along Y, on the east side
GRASS_BLADE = 130.0  # the blades' Voronoi scale: tufts of blades about 8 mm across, seen end on


def grass(name):
    """A mown airfield of the late 1920s, kept by gang mowers and grazed by nothing but aircraft
    (#81; Robert, 2026-12-09: as photo-real as the cameras allow, and wear is detail). Seen at F
    from 45 to 50 m, so the variation from 1 to 20 m is what counts; it is built up in layers:

    colour at four sizes, from drifts of greener and yellower across the field (hundreds of
    metres), through patches (metres) and clumps (a hand's width to a metre) to the blades'
    speckle; the low ground lusher, where the water stands; drought-dry patches; clover in darker
    clumps, and a few thistles and molehills; the mowers' stripes along Y, a swathe light and the
    next dark, faint and wandering; along the runway's edges a scruffy unmown margin, gone to seed,
    and a verge worn thin and down to the earth in places, worst where aircraft turn on and off at
    the ends of the tracks worn across the field to it; and a cart track round the field. Relief is
    bump only (the field is eight faces round the pavement, never subdivided): the blades, the clumps and a gentle
    undulation of the ground.

    The runway's edges and the tracks are in the world's frame (GRASS_RUNWAY, GRASS_TRACKS), so the
    apron's field, the same plane under another name, has the same verges where the two places
    cross-fade."""
    n = Nodes(name)
    n.m['kind'] = 'grass'
    M, vadd, vscale, clamp01, ramp = n.math, n.vadd, n.vscale, n.clamp01, n.ramp
    p = n.coords('Object')  # world metres: the runway's edges and the tracks are placed in it
    x, y, _ = n._xyz(p)

    def add(a, b):
        return M('ADD', a, b)

    def sub(a, b):
        return M('SUBTRACT', a, b)

    def mul(a, b):
        return M('MULTIPLY', a, b)

    def lerp(t, a, b):
        return add(a, mul(t, sub(b, a)))

    def noise_at(vec, s, off, detail=3.0, rough=0.55):
        return n.noise(vadd(vec, off), s, detail, rough)

    def centred(sock, k):
        """sock (0..1, centred on 0.5) as ±k/2."""
        return mul(sub(sock, 0.5), k)

    def warp(vec, s, amount, off=(0.0, 0.0, 0.0)):
        """vec moved by up to ±amount/2 metres in each axis, by noise of scale s."""
        nz = n.new('ShaderNodeTexNoise')
        n.link(vadd(vec, off), nz.inputs['Vector'])
        nz.inputs['Scale'].default_value = s
        nz.inputs['Detail'].default_value = 2.0
        return vadd(vec, vscale(vadd(nz.outputs['Color'], (-0.5, -0.5, -0.5)), amount))

    def spots(vec, s, share, r_lo, r_hi, ragged, off, soft=0.05):
        """Round spots in a share of the cells of a Voronoi grid of scale s (cells 1/s metres
        across), each of radius r_lo..r_hi metres, their edges broken by ragged metres of noise
        and fading over soft metres: 1 inside, 0 outside. Returns that and the spot's own random
        number."""
        v = n.new('ShaderNodeTexVoronoi')
        v.voronoi_dimensions = '2D'
        n.link(vadd(vec, off), v.inputs['Vector'])
        v.inputs['Scale'].default_value = s
        pick, size, own = n._xyz(v.outputs['Color'])
        dist = M('DIVIDE', v.outputs['Distance'], s)  # in metres
        dist = add(dist, centred(noise_at(vec, 2.0 / ragged if ragged else 1.0, off, 3.0, 0.6), ragged))
        r = add(r_lo, mul(size, r_hi - r_lo))
        inside = ramp(sub(dist, r), soft, -soft)
        return mul(inside, ramp(pick, share + 0.01, share)), own

    # The ground's undulation: a few centimetres over metres, and tens over tens of metres.
    swell = n.fbm(vadd(p, (3.1, 7.7, 0.0)), (0.03, 0.09, 0.35), (1.0, 0.5, 0.25))
    low = ramp(swell, 0.5, 0.36)  # the hollows, where water stands after rain: lusher

    # Colour, from greener (0) to yellower (1), at the field's and the patches' sizes.
    field = n.fbm(vadd(p, (11.0, 2.0, 0.0)), (0.0025, 0.007, 0.018), (1.0, 0.6, 0.4))
    patch = n.fbm(warp(p, 0.04, 8.0, (5.0, 1.0, 0.0)), (0.06, 0.15, 0.4), (1.0, 0.7, 0.45))
    yellow = add(0.5, add(centred(field, 1.6), centred(patch, 1.1)))
    yellow = clamp01(sub(yellow, mul(low, 0.3)))
    colour = n.mix(ramp(yellow, 0.15, 0.55), lin((0.22, 0.31, 0.11)), lin((0.31, 0.37, 0.14)))
    colour = n.mix(ramp(yellow, 0.5, 0.95), colour, lin((0.43, 0.43, 0.20)))
    # Drought patches, where the soil is thin: the grass browned and straw-coloured.
    dry = mul(ramp(n.fbm(warp(p, 0.08, 4.0, (9.0, 3.0, 0.0)), (0.05, 0.13, 0.5), (1.0, 0.6, 0.35)), 0.6, 0.72),
              sub(1.0, low))
    colour = n.mix(mul(dry, 0.7), colour, lin((0.52, 0.48, 0.29)))

    # Clumps and blades: the light and shade of tufts a hand to a metre across, and the speckle
    # of single blades, light tips and dark gaps.
    clump = n.fbm(vadd(p, (1.3, 4.4, 0.0)), (0.9, 2.6, 7.0), (1.0, 0.7, 0.5))
    blade = noise_at(p, 60.0, (0.0, 2.0, 0.0), 2.0, 0.6)
    tip = noise_at(p, 140.0, (4.0, 0.0, 0.0), 1.0, 0.5)
    lum = add(0.84, mul(ramp(clump, 0.3, 0.7), 0.3))
    lum = mul(lum, add(0.88, mul(ramp(blade, 0.3, 0.7), 0.24)))
    lum = mul(lum, add(0.86, mul(ramp(n.fbm(vadd(p, (6.0, 6.0, 0.0)), (0.12, 0.3), (1.0, 0.6)), 0.3, 0.7), 0.28)))
    # Single blades seen end on: each a few millimetres across, its own tone, dark gaps between.
    bl = n.new('ShaderNodeTexVoronoi')
    bl.voronoi_dimensions = '2D'
    n.link(warp(p, 25.0, 0.012, (3.0, 3.0, 0.0)), bl.inputs['Vector'])
    bl.inputs['Scale'].default_value = GRASS_BLADE
    bl_tone, _, _ = n._xyz(bl.outputs['Color'])
    gap = n.mark('gap', ramp(bl.outputs['Distance'], 0.25, 0.75))  # the distance is in cells, not metres
    shade = n.mark('blade shade', sub(0.558, mul(M('POWER', gap, 2.0), 0.31)))  # 0.48 on average
    lum = mul(lum, mul(add(0.8, add(mul(bl_tone, 0.3), mul(blade, 0.2))), shade))
    seed_head = ramp(tip, 0.66, 0.74)  # pale tips of blades the mower missed
    colour = n.mix(mul(seed_head, 0.35), colour, lin((0.58, 0.55, 0.38)))

    # The mowers' stripes along Y: one swathe brushed away from the camera (lighter, a little
    # yellower), the next towards it (darker), each its own strength, the lines wandering.
    sx = add(x, centred(noise_at(p, 0.02, (1.0, 9.0, 0.0), 2.0, 0.5), 3.0))
    sx = add(sx, centred(noise_at(p, 0.4, (7.0, 3.0, 0.0), 2.0, 0.5), 0.5))
    u = M('DIVIDE', sx, GRASS_SWATHE)
    _, _, _, s_own = n.white(n._combine(M('FLOOR', u), 0.0, 41.0))
    way = ramp(M('SINE', mul(u, math.pi)), -0.25, 0.25)  # 1 on the light swathes, 0 on the dark
    stripe = mul(sub(way, 0.5), add(0.03, mul(s_own, 0.035)))

    # The runway's edges: metres out from the asphalt, ragged, alongside it and fading past its ends.
    half, y0, y1 = GRASS_RUNWAY
    out = sub(M('ABSOLUTE', x), half)
    along = mul(ramp(y, y0 - 40.0, y0), ramp(y, y1 + 40.0, y1))
    along = mul(along, ramp(out, -2.0, -0.5))  # none under the asphalt, where no one sees it (but a swatch would)
    rag = add(out, add(centred(noise_at(p, 0.35, (2.0, 5.0, 0.0), 3.0, 0.6), 1.4),
                       centred(noise_at(p, 3.0, (8.0, 1.0, 0.0), 3.0, 0.6), 0.5)))
    # Left long where the mowers stay clear of the edge: from a hand's width to over 2 m, as the
    # driver kept his line, and patchy in its thickness.
    reach = add(0.5, mul(ramp(n.noise(n._combine(mul(y, 0.04), mul(x, 0.002), 5.0), 1.0, 3.0, 0.6),
                              0.3, 0.7), 2.0))
    margin = mul(ramp(rag, reach, 0.3), along)
    margin = n.mark('margin', mul(margin, add(0.55, mul(ramp(noise_at(p, 0.25, (6.0, 1.0, 0.0), 3.0, 0.6), 0.3, 0.6), 0.45))))
    clusters = ramp(n.noise(n._combine(mul(y, 0.025), mul(x, 0.005), 3.0), 1.0, 3.0, 0.55), 0.4, 0.7)
    verge = mul(mul(ramp(rag, 6.0, 0.5), along), add(0.15, mul(clusters, 0.55)))

    # The tracks worn out across the field, each joining the edge where aircraft turn on and off:
    # two wheel tracks 5.6 m apart and the tail skid's scrape between, wandering, and a fan of
    # wear where they turn on to the asphalt.
    worn = verge
    trodden = 0.0  # the grass flattened and yellowed along the tracks, even where it is not worn through
    for (jx, jy), bearing in GRASS_TRACKS:
        a = math.radians(bearing)
        dx, dy = sub(x, jx), sub(y, jy)
        ahead = add(mul(dx, math.cos(a)), mul(dy, math.sin(a)))  # metres along the track from the join
        side = sub(mul(dy, math.cos(a)), mul(dx, math.sin(a)))
        side = add(side, centred(noise_at(p, 0.012, (jx, jy, 1.0), 2.0, 0.5), 30.0))
        side = add(side, centred(noise_at(p, 0.15, (jy, jx, 2.0), 2.0, 0.5), 1.0))
        wheels = ramp(M('ABSOLUTE', sub(M('ABSOLUTE', side), 2.8)), 1.7, 0.3)
        skid = mul(ramp(M('ABSOLUTE', side), 0.8, 0.1), 0.35)
        patchy = add(0.55, mul(ramp(n.noise(n._combine(mul(ahead, 0.08), mul(side, 0.3), jy), 1.0, 3.0,
                                            0.6), 0.3, 0.7), 0.45))
        track = mul(mul(M('MAXIMUM', wheels, skid), patchy), ramp(ahead, -1.0, 2.0))
        # The fan, spread along the edge, where aircraft swing round on to the asphalt.
        fy = mul(dy, 0.4)
        fan = mul(ramp(M('SQRT', add(mul(dx, dx), mul(fy, fy))), 14.0, 2.0), 0.85)
        worn = M('MAXIMUM', worn, M('MAXIMUM', mul(track, 0.5), fan))
        trodden = M('MAXIMUM', trodden, track)
    lane = ramp(M('ABSOLUTE', sub(M('ABSOLUTE', sub(add(x, centred(noise_at(p, 0.01, (4.0, 4.0, 4.0)), 24.0)),
                                                   GRASS_LANE_X)), 0.75)), 0.45, 0.1)
    worn = M('MAXIMUM', worn, mul(lane, 0.5))
    trodden = M('MAXIMUM', trodden, lane)
    # Worn thin, then down to the earth where it is worst, broken up by the clumps.
    breakup = add(worn, centred(add(mul(clump, 0.5), mul(noise_at(p, 0.6, (6.0, 6.0, 0.0), 4.0, 0.6), 0.5)), 1.1))
    breakup = add(breakup, centred(blade, 0.3))  # crisp at the blades' size, not smoky
    thin = ramp(breakup, 0.4, 0.62)
    bare = n.mark('bare', ramp(breakup, 0.7, 0.85))

    # Clover in darker, bluer clumps, most in the lusher ground; thistles; molehills.
    # Clover spreads in colonies: its clumps gathered where a broad noise allows, most in the lusher ground.
    clover, _ = spots(warp(p, 0.6, 1.2, (2.0, 2.0, 0.0)), 0.5, 0.4, 0.2, 0.9, 0.5, (1.0, 7.0, 0.0), 0.25)
    colony = ramp(noise_at(p, 0.06, (7.0, 2.0, 0.0), 3.0, 0.55), 0.4, 0.58)
    clover = mul(clover, mul(colony, add(0.3, mul(sub(1.0, yellow), 0.7))))
    thistle, _ = spots(p, 0.2, 0.1, 0.15, 0.35, 0.15, (5.0, 3.0, 0.0), 0.06)
    mole, mole_own = spots(p, 0.05, 0.08, 0.22, 0.38, 0.08, (9.0, 1.0, 0.0), 0.1)
    spill, _ = spots(p, 0.05, 0.08, 0.5, 0.75, 0.25, (9.0, 1.0, 0.0), 0.2)  # the soil kicked out round it
    mole = mul(mole, sub(1.0, margin))
    spill = mul(spill, sub(1.0, margin))

    colour = n.mix(mul(clover, 0.6), colour, lin((0.19, 0.28, 0.12)))
    colour = n.mix(mul(thistle, 0.9), colour, lin((0.29, 0.33, 0.24)))
    colour = vscale(colour, mul(lum, add(1.0, mul(stripe, sub(1.0, add(margin, thin))))))
    colour = n.mix(mul(clamp01(stripe), 1.2), colour, lin((0.42, 0.44, 0.22)))  # the light swathes catch it paler

    colour = n.mix(mul(trodden, 0.4), colour, lin((0.38, 0.40, 0.20)))
    # Worn: thinned and yellowed, then the earth, dry and pale on top, darker where it is damp.
    colour = n.mix(mul(thin, 0.65), colour, lin((0.46, 0.44, 0.26)))
    earth = n.mix(ramp(noise_at(p, 1.5, (4.0, 9.0, 0.0), 4.0, 0.6), 0.35, 0.7), lin((0.31, 0.27, 0.20)),
                  lin((0.45, 0.41, 0.31)))
    earth = vscale(earth, add(0.85, mul(ramp(noise_at(p, 30.0, (2.0, 2.0, 0.0), 2.0, 0.6), 0.3, 0.7), 0.3)))  # grit
    earth = vscale(earth, sub(1.0, mul(low, 0.25)))
    colour = n.mix(bare, colour, earth)
    # The unmown margin: long grass in tussocks, dark between, pale with seed heads on top.
    tuss = add(noise_at(p, 3.5, (3.0, 8.0, 0.0), 4.0, 0.65), add(centred(bl_tone, 0.25), centred(blade, 0.2)))
    tuss = ramp(tuss, 0.35, 0.65)  # grainy at the blades' size
    long_col = n.mix(tuss, lin((0.17, 0.23, 0.09)), lin((0.50, 0.47, 0.29)))
    long_col = n.mix(mul(seed_head, 0.6), long_col, lin((0.64, 0.60, 0.44)))
    colour = n.mix(mul(margin, add(0.55, mul(tuss, 0.4))), colour, long_col)  # bare earth shows between the tussocks
    colour = n.mix(mul(spill, 0.3), colour, earth)
    colour = n.mark('ground colour', n.mix(mole, colour, vscale(lin((0.30, 0.25, 0.18)), add(0.8, mul(mole_own, 0.3)))))

    rough = add(0.82, mul(margin, 0.1))
    rough = lerp(bare, rough, 0.95)
    rough = sub(rough, mul(clover, 0.12))  # the clover's leaves are smoother, a little glossy

    # Relief: the undulation, then the clumps, tussocks, molehills and blades.
    ground = n.bump(swell, 1.0, 0.35)
    h = add(mul(clump, 0.5), mul(blade, 0.35))
    h = add(h, mul(tip, 0.15))
    h = sub(h, mul(gap, 0.1))
    h = mul(h, sub(1.0, mul(bare, 0.7)))
    h = add(h, mul(margin, mul(tuss, 1.0)))
    h = add(h, mul(thistle, 0.6))
    h = add(h, mul(mole, 2.0))
    fine = n.new('ShaderNodeBump')
    fine.inputs['Strength'].default_value = 0.45
    fine.inputs['Distance'].default_value = 0.03
    n.link(h, fine.inputs['Height'])
    n.link(ground, fine.inputs['Normal'])

    bsdf = n.principled(colour, clamp01(rough), fine.outputs['Normal'])
    bsdf.inputs['Specular IOR Level'].default_value = 0.35  # leaves scatter more than they reflect
    return n.finish(bsdf)


def plate(name):
    """The entry of the lettering called name in instruments.json: its width and height in metres and
    its wording."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'flight_deck', 'instruments.json')) as fh:
        return next(p for p in json.load(fh)['placards'] if p['id'] == name)


def faces_image(image, what):
    """The path of the image of that name the faces script draws, or an error if it is not drawn."""
    import flight_deck
    path = os.path.join(os.path.normpath(os.environ.get('PANEL_FACES') or flight_deck.FACES), f'{image}.png')
    if not os.path.exists(path):
        raise RuntimeError(f'no {path}: draw {what} first (npm run faces)')
    return path


def lettering(name, image, wear=0.4):
    """Signwriter's paint (#82) from the image scripts/instrument-faces.mjs draws, over the UVs: opaque where
    its alpha is, clear elsewhere, chalked, dirtied and flaked, the more the higher wear.
    A full build needs the image (npm run faces)."""
    n = Nodes(name)
    img = n.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(faces_image(image, 'the lettering'), check_existing=True)
    img.extension, img.interpolation = 'CLIP', 'Cubic'
    n.link(n.new('ShaderNodeTexCoord').outputs['UV'], img.inputs['Vector'])
    p = n.coords('Object')
    flake = n.ramp(n.noise(p, 9.0, 8.0, 0.7), 0.28 + 0.14 * wear, 0.32 + 0.14 * wear)
    x, y, z = n._xyz(p)
    runs = n.ramp(n.noise(n._combine(x, y, n.math('MULTIPLY', z, 0.06)), 7.0, 3.0, 0.55), 0.4, 0.7)
    thin = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', runs, 0.5 * wear))
    cover = n.math('MULTIPLY', img.outputs['Alpha'], n.math('MULTIPLY', flake, thin))
    grime = n.math('MULTIPLY', n.ramp(n.noise(p, 1.7, 5.0, 0.6), 0.35, 0.75), 0.6 * wear)
    colour = n.mix(grime, img.outputs['Color'], lin((0.42, 0.39, 0.33)))
    mix = n.new('ShaderNodeMixShader')
    n.link(cover, mix.inputs['Fac'])
    n.link(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
    n.link(n.principled(colour, 0.6).outputs[0], mix.inputs[2])
    return n.finish(mix)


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
