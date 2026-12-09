"""The two-blade metal propellers and their hubs (#32), in the engines group, each turning on its
engine's thrust line.

Each is a ground-adjustable propeller of the Hamilton Standard type the Trimotor flew: two
polished aluminium blades of airfoil section, a flat face behind and a cambered back in front,
each widest about a third of the way out and tapering to a rounded tip, twisted from about 38
degrees at the root to 12 at the tip, and ending in a round shank that the hub's clamp ring grips.
The tips are painted, yellow with a narrow red band inboard of it, as N9637's are (Claude's call);
there are no maker's marks. The hub is steel: a barrel on the shaft with a boss and a split clamp
ring, with its bolts, for each blade, a ring of bolt heads on its face and the retaining nut on the
shaft's nose.

The blades are one mesh and the hub another, children of Unit.prop (an empty on the thrust line at
the hub's centre, which the spin turns about its Y axis, spin.py), which spin.key() marks to blur.
Along prop's X axis (the blades), Y is ahead along the thrust line and Z across the chord: a blade
turns towards its leading edge (-Z at +X, as spin.STEP turns it). Each is drawn until the engines
land by a stand-in, two straight blades at rest and a plain barrel (Claude's call).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from . import check, spin
from .layout import ENGINES, MOUNT_Y, PROP_R

# The blade, along +X from the hub's axis, as radius shares of PROP_R.
SHANK_R = 0.040  # the round shank's radius, metres
SHANK_END, AIRFOIL_FROM = 0.26, 0.40  # x, metres: the shank is round to the first and an airfoil from the second
ROOT = 0.10  # x: the root, inside the hub's boss
WIDEST = 1 / 3  # where the chord is widest, as a share of the radius
CHORD = (0.160, 0.225, 0.150)  # at SHANK_END's radius, at its widest, and at the start of the tip's rounding
TIP_FROM = 0.93  # the tip's rounding begins, as a share of the radius
PITCH_AT = (0.28, 38.0)  # the twist: 38 degrees at 0.28 of the radius, the pitch of a constant-pitch screw
LE_TO_AXIS = 0.40  # the pitch axis, a share of the chord back from the leading edge
SECTION_POINTS = 40  # points round each section
LOWER = 0.12  # the flat face's share of the section's thickness: nearly flat, the back cambered
# The blade's stations: radius shares, close together near the tip.
STATIONS = ([x / PROP_R for x in (ROOT, 0.18, SHANK_END, 0.30, 0.34, 0.38, AIRFOIL_FROM, 0.46, 0.55, 0.65, 0.75,
                                  0.85, 0.95, 1.05, 1.15, 1.23)]
            + [TIP_FROM + (1 - TIP_FROM - 0.0003) * math.sin(math.pi / 2 * k / 9) for k in range(10)] + [1.0])

# The hub, metres, in the propeller's frame (Y ahead of the hub's centre, 0.85 ahead of the mount face).
BARREL = (0.092, -0.12, 0.06)  # radius, its back and its front
FLANGE = (0.105, 0.02)  # the flange on its back: radius, thickness
BOSS_R, BOSS_END = 0.064, 0.15  # each blade's boss, out to x
CLAMP = (0.074, 0.135, 0.205)  # each clamp ring: radius, from x, to x
NUT = (0.052, 0.06, 0.105)  # the retaining nut: radius over its corners, from y, to y (the shaft's nose is at 0.10)
BOLT_R = 0.0095  # a bolt head's radius over its corners
FACE_BOLTS = (6, 0.074)  # on the barrel's face: how many, and on what radius
BEHIND_COVER = 0.01  # the hub stays this far ahead of the engine's front cover (checks())

HUB_STANDIN_R = BARREL[0]


def smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def chord(r):
    """The blade's chord at radius share r: narrow at the shank, widest at WIDEST, tapering and
    then rounding to the tip in a quarter ellipse."""
    r0 = SHANK_END / PROP_R
    if r < WIDEST:
        c = CHORD[0] + (CHORD[1] - CHORD[0]) * smoothstep((r - r0) / (WIDEST - r0))
    else:
        c = CHORD[1] + (CHORD[2] - CHORD[1]) * (r - WIDEST) / (TIP_FROM - WIDEST)
    if r > TIP_FROM:
        c = CHORD[2] * math.sqrt(max(0.0, 1 - ((r - TIP_FROM) / (1 - TIP_FROM)) ** 2))
    return c


def twist(r):
    """The blade's angle to the plane of the turn, radians: a constant-pitch screw's, 38 degrees
    at 0.28 of the radius and about 12 at the tip."""
    return math.atan(PITCH_AT[0] * math.tan(math.radians(PITCH_AT[1])) / r)


def thickness(r):
    """The blade's greatest thickness at radius share r, metres: 16 down to 8 per cent of the chord."""
    return chord(r) * (0.16 - 0.08 * r)


def profile(c):
    """A section's thickness at c of its chord (0 at the leading edge, 1 at the trailing), as a
    share of its greatest: a NACA 4-digit's, with a rounded nose."""
    def yt(x):
        return 0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4
    return yt(c) / PROFILE_MAX + 0.012 * c


PROFILE_MAX = max(0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4
                  for x in (i / 200 for i in range(201)))


def section(r):
    """The blade's section at radius share r as SECTION_POINTS points (across the chord, along the
    thickness), round from the trailing edge over the cambered back to the leading edge and back
    under the flat face: the shank's circle at the root, blended into the airfoil from SHANK_END
    to AIRFOIL_FROM."""
    x = r * PROP_R
    w = smoothstep((x - SHANK_END) / (AIRFOIL_FROM - SHANK_END))
    ch, th = chord(r), thickness(r)
    out = []
    for i in range(SECTION_POINTS):
        phi = 2 * math.pi * i / SECTION_POINTS
        c = 0.5 * (1 + math.cos(phi))
        p = profile(c) * th
        t = (p * (1 - LOWER) if math.sin(phi) >= 0 else -p * LOWER) - th * (0.5 - LOWER)  # about the middle
        a = ((c - LE_TO_AXIS) * ch, t)
        circle = (SHANK_R * math.cos(phi), SHANK_R * math.sin(phi))
        out.append(((1 - w) * circle[0] + w * a[0], (1 - w) * circle[1] + w * a[1]))
    return out


def blade(bm):
    """One blade, along +X, added to bm: rings of points at STATIONS, twisted about the X axis, and
    a fan at the tip, closed at the root."""
    rings = []
    for r in STATIONS[:-1]:
        b = twist(r)
        e_c = Vector((0, -math.sin(b), math.cos(b)))  # the chord, from the leading edge back
        n = Vector((0, math.cos(b), math.sin(b)))  # the cambered back's side, ahead
        rings.append([bm.verts.new(Vector((r * PROP_R, 0, 0)) + e_c * cx + n * t) for cx, t in section(r)])
    tip = bm.verts.new((PROP_R, 0, 0))
    for a, b in zip(rings, rings[1:]):
        for j in range(SECTION_POINTS):
            bm.faces.new((a[j], b[j], b[(j + 1) % SECTION_POINTS], a[(j + 1) % SECTION_POINTS]))
    for j in range(SECTION_POINTS):
        bm.faces.new((rings[-1][j], tip, rings[-1][(j + 1) % SECTION_POINTS]))
    bm.faces.new(rings[0][::-1])


def turned_copy(bm):
    """Adds a copy of everything in bm turned half a turn about the Y axis: the second of two blades."""
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    made = bmesh.ops.duplicate(bm, geom=geom)['geom']
    bmesh.ops.rotate(bm, verts=[g for g in made if isinstance(g, bmesh.types.BMVert)], cent=(0, 0, 0),
                     matrix=Matrix.Rotation(math.pi, 3, 'Y'))


def solid(bm, a, b, r, segs=32, r2=None):
    """A closed cylinder (or cone, to radius r2) from point a to point b, radius r."""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    m = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r if r2 is None else r2,
                          depth=d.length, matrix=m)


def hub_mesh():
    """The hub, as one mesh: the barrel and its flange, the ring of bolts on its face, the nut, and a
    boss, clamp ring (with its lugs and their bolts) for each blade."""
    bm = bmesh.new()
    solid(bm, (0, BARREL[1], 0), (0, BARREL[2], 0), BARREL[0])
    solid(bm, (0, BARREL[1], 0), (0, BARREL[1] + FLANGE[1], 0), FLANGE[0])
    solid(bm, (0, BARREL[2] - 0.001, 0), (0, NUT[1] + 0.001, 0), NUT[0] * 0.92)
    solid(bm, (0, NUT[1], 0), (0, NUT[2], 0), NUT[0], segs=6)
    n, ring = FACE_BOLTS
    for k in range(n):
        a = math.radians(30 + 360 * k / n)
        x, z = ring * math.cos(a), ring * math.sin(a)
        solid(bm, (x, BARREL[2] - 0.001, z), (x, BARREL[2] + 0.009, z), BOLT_R, segs=6)
    # One blade's boss and clamp ring, then the same turned half a turn.
    arm = bmesh.new()
    solid(arm, (0, 0, 0), (BOSS_END, 0, 0), BOSS_R)
    solid(arm, (CLAMP[1], 0, 0), (CLAMP[2], 0, 0), CLAMP[0])
    mid = (CLAMP[1] + CLAMP[2]) / 2
    for side in (-1, 1):  # the split's two lugs, ahead of and behind the ring, each with a bolt through
        y = side * (CLAMP[0] + 0.006)
        bmesh.ops.create_cube(arm, size=1.0, matrix=Matrix.Translation((mid, y, 0)) @ Matrix.Diagonal((0.05, 0.024, 0.06, 1)))
        solid(arm, (mid, y, -0.04), (mid, y, 0.04), 0.005)
        for z in (-1, 1):
            solid(arm, (mid, y, z * 0.03), (mid, y, z * 0.04), BOLT_R, segs=6)
    turned_copy(arm)
    mesh = bpy.data.meshes.new('prop hub')
    arm.to_mesh(mesh)
    arm.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)
    return bm


def smooth(mesh):
    for p in mesh.polygons:
        p.use_smooth = True


def blades_mesh():
    bm = bmesh.new()
    blade(bm)
    turned_copy(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('prop blades')
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    return me


def standin_blades():
    """The blades' stand-in: two straight blades at rest, each a flat tapered plate in the plane of
    the turn, 0.024 m thick, with the leading edge at -Z on the +X blade."""
    bm = bmesh.new()
    rings = []
    for x, c in ((ROOT, 0.16), (0.46, 0.225), (1.27, 0.15), (PROP_R, 0.03)):
        le, te = -c * LE_TO_AXIS, c * (1 - LE_TO_AXIS)
        rings.append([bm.verts.new((x, y, z)) for y, z in ((0.012, le), (0.012, te), (-0.012, te), (-0.012, le))])
    for a, b in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    turned_copy(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('prop blades stand-in')
    bm.to_mesh(me)
    bm.free()
    return me


def standin_hub():
    """The hub's stand-in: a plain barrel."""
    bm = bmesh.new()
    solid(bm, (0, BARREL[1], 0), (0, NUT[2], 0), HUB_STANDIN_R, segs=24)
    me = bpy.data.meshes.new('prop hub stand-in')
    bm.to_mesh(me)
    bm.free()
    return me


def build(eng):
    """Each engine's propeller: the turning empty at its hub's centre on the thrust line, its blades
    and its hub, each drawn by a stand-in."""
    out = []
    blades_data = blades_mesh()
    for name, unit in eng.units.items():
        prop = bpy.data.objects.new(f'prop_{name}', None)
        prop.parent = unit.eng
        prop.location = (0, ENGINES[name][1] - MOUNT_Y[name], 0)
        eng.add(prop, 'engine')
        unit.prop = prop
        prop.rotation_euler[1] = spin.STARTS[name]  # the blades' starting angle, which the stand-ins copy
        unit.blades = aircraft.mesh_object(f'prop_{name}_blades', blades_data.copy(), eng.detail, eng.mats['propeller'], prop)
        hub = hub_mesh()
        hub_data = bpy.data.meshes.new(f'prop_{name}_hub')
        hub.to_mesh(hub_data)
        hub.free()
        unit.hub = aircraft.mesh_object(f'prop_{name}_hub', hub_data, eng.detail, eng.mats['steel'], prop)
        aircraft.bevelled(unit.hub, 0.012)
        for o, mesh in ((unit.blades, standin_blades()), (unit.hub, standin_hub())):
            mesh.materials.append(eng.mats['drawn'])  # the slot standin() sets clear
            eng.add(o, 'engine')
            eng.standin(o, unit, mesh)
        unit.parts += [prop, unit.blades, unit.hub]
        out += [prop, unit.blades, unit.hub]
    bpy.data.meshes.remove(blades_data)
    return out


def checks():
    """The hub is clear of its engine's front cover (when the radial is built) and the blades' tips
    are at the radius. Returns the failures."""
    bad = []
    for name in ('nose', 'left', 'right'):
        hub, cover = bpy.data.objects[f'prop_{name}_hub'], bpy.data.objects.get(f'engine_{name}_cover')
        if cover and check.distance(hub, cover) < BEHIND_COVER:  # a placeholder radial has none
            bad.append(f'{name}: hub within {BEHIND_COVER} m of the cover')
        blades = bpy.data.objects[f'prop_{name}_blades']
        reach = max(math.hypot(v.co.x, v.co.z) for v in blades.data.vertices)
        if abs(reach - PROP_R) > 0.01:
            bad.append(f'{name}: tips at {reach:.3f} m')
    return bad
