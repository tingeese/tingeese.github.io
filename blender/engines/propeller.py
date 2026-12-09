"""The two-blade wooden propellers and their hubs (#32), in the engines group, each turning on its
engine's thrust line.

Each is a laminated wooden fixed-pitch propeller of the period (Robert, 2026-12-09: wood, with the
grain showing, in place of the Hamilton Standard metal type; the details are Claude's calls): one
piece glued up from planks stacked along the thrust line and carved, two blades of airfoil
section, a flat face behind and a cambered back in front, thicker at the root and broader than the
metal blade, widest a little past halfway out (WIDEST) and rounding to the tip, twisted from about
38 degrees near the root to 12 at the tip, growing out of a round boss, through which the hub is
bolted, in a concave fillet either side (root_width()). Its laminations show as contour lines over the faces where the carving cuts them, and a
brass sheath runs along each blade's leading edge and round its tip, held by rows of small screws
(materials.propeller(), which reads where each point is from the mesh's 'span' and 'edge'
attributes: SHEATH_FROM, SHEATH_TIP, sheath_width()). The tips are not painted: the period's wooden
propellers were varnished, the bright brass marking the tips. There are no maker's marks. The hub
is steel: a flange plate behind the boss and a face plate in front, six bolts through both and
the boss, with their heads behind and nuts in front, and the retaining nut on the shaft's nose.

The blades (with the boss, all of the wood, carved as one piece) are one mesh and the hub another, children of
Unit.prop (an empty on the thrust line at the hub's centre, which the spin turns about its Y axis,
spin.py), which spin.key() marks to blur. Along prop's X axis (the blades), Y is ahead along the
thrust line and Z across the chord: a blade turns towards its leading edge (-Z at +X, as spin.STEP
turns it). Each is drawn until the engines land by a stand-in, two straight blades at rest and a
plain barrel (Claude's call).
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from . import check, spin
from .layout import ENGINES, MOUNT_Y, PROP_R

# The wooden boss the blades grow from, round the thrust line: its radius and half its thickness
# along the thrust line, 0.15 m thick, as a wooden propeller's hub is. It is not a part of its own:
# the blades' sections start at the hub's axis as slices of it (its outline across, root_width()),
# so the two blades and the boss are one carved piece; each blade's sides leave the boss's round
# edge in a concave fillet of radius FILLET into the root, a block ROOT_BLOCK = (half across, half
# thick), which blends into the airfoil from ROOT_END to AIRFOIL_FROM (metres).
BOSS_R, BOSS_T = 0.15, 0.075
ROOT = 0.10  # x: where the stand-in's blade starts
ROOT_BLOCK = (0.100, BOSS_T)
FILLET = 0.05
FILLET_C = math.sqrt((BOSS_R + FILLET) ** 2 - (ROOT_BLOCK[0] + FILLET) ** 2)  # x of the fillet's centre: it ends there
FILLET_T = FILLET_C * BOSS_R / (BOSS_R + FILLET)  # x where it leaves the boss's edge, tangent to it
SQUARE = 10.0  # the root's section is a superellipse this square, its corners rounded as the boss's edges
ROOT_END, AIRFOIL_FROM = 0.15, 0.42
WIDEST = 0.55  # where the chord is widest, as a share of the radius
CHORD = (0.190, 0.255, 0.190)  # at AIRFOIL_FROM, at its widest, and at the start of the tip's rounding
TIP_FROM = 0.90  # the tip's rounding begins, as a share of the radius
THICK = (0.30, 0.075)  # thickness over chord at AIRFOIL_FROM and at the tip
PITCH_AT = (0.28, 38.0)  # the twist: 38 degrees at 0.28 of the radius, the pitch of a constant-pitch screw
LE_TO_AXIS = 0.40  # the pitch axis, a share of the chord back from the leading edge
SECTION_POINTS = 48  # points round each section
LOWER = 0.12  # the flat face's share of the section's thickness: nearly flat, the back cambered
# The blade's stations, metres out, close together near the root's blend and the tip.
STATIONS = ([x / PROP_R for x in [BOSS_R * math.sin(0.5 * math.pi * k / 8) * FILLET_T / BOSS_R for k in range(8)]
              + [FILLET_T + (FILLET_C - FILLET_T) * k / 6 for k in range(7)]
              + [ROOT_END, 0.17, 0.20, 0.24, 0.28, 0.33, 0.38, AIRFOIL_FROM, 0.48, 0.56, 0.65, 0.75, 0.85, 0.95,
                 1.05, 1.15, 1.25]]
            + [TIP_FROM + (1 - TIP_FROM - 0.0003) * math.sin(math.pi / 2 * k / 12) for k in range(13)] + [1.0])
# The brass sheath (materials.propeller()): along the leading edge from SHEATH_FROM of the radius,
# sheath_width() back from it over each face, and over the whole tip from SHEATH_TIP; its screws
# SCREW_PITCH apart, SCREW_IN inside its edge.
SHEATH_FROM, SHEATH_TIP = 0.45, 0.88
SHEATH_W = (0.020, 0.032)  # at SHEATH_FROM and at SHEATH_TIP, metres back from the leading edge
SCREW_PITCH, SCREW_IN, SCREW_R = 0.030, 0.008, 0.0022

# The hub, metres, in the propeller's frame (Y ahead of the hub's centre, PROP_AHEAD ahead of the
# mount face).
PLATE = (0.115, 0.012)  # the flange plate behind the boss and the face plate in front: radius, thickness
BOLTS = (6, 0.085, 0.008)  # the bolts through the plates and the boss: how many, on what radius, their radius
BOLT_HEAD = (0.014, 0.010)  # a bolt's head and its nut: radius over the corners, thickness
BARREL = (0.050, 0.100)  # the hub's barrel ahead of the face plate: radius, its front
NUT = (0.045, 0.100, 0.135)  # the retaining nut: radius over its corners, from y, to y (the shaft's nose is at 0.10)
BEHIND_COVER = 0.01  # the hub stays this far ahead of the engine's front cover (checks())

HUB_STANDIN_R = BOSS_R


def smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def chord(r):
    """The blade's chord at radius share r, from AIRFOIL_FROM out: widening to WIDEST, tapering, and
    then rounding to the tip in a quarter ellipse."""
    r0 = AIRFOIL_FROM / PROP_R
    if r < WIDEST:
        c = CHORD[0] + (CHORD[1] - CHORD[0]) * math.sin(0.5 * math.pi * min(1.0, max(0.0, (r - r0) / (WIDEST - r0))))
    else:
        c = CHORD[1] + (CHORD[2] - CHORD[1]) * smoothstep((r - WIDEST) / (TIP_FROM - WIDEST))
    if r > TIP_FROM:
        c = CHORD[2] * math.sqrt(max(0.0, 1 - ((r - TIP_FROM) / (1 - TIP_FROM)) ** 2))
    return c


def twist(r):
    """The blade's angle to the plane of the turn, radians: a constant-pitch screw's, 38 degrees
    at 0.28 of the radius and about 12 at the tip."""
    return math.atan(PITCH_AT[0] * math.tan(math.radians(PITCH_AT[1])) / r)


def thickness(r):
    """The blade's greatest thickness at radius share r, metres: THICK[0] of the chord at
    AIRFOIL_FROM, thinning fast and then slowly to THICK[1] at the tip, as a wooden blade's does."""
    r0 = AIRFOIL_FROM / PROP_R
    t = max(0.0, (1 - r) / (1 - r0))
    return chord(r) * (THICK[1] + (THICK[0] - THICK[1]) * t ** 3)


def profile(c):
    """A section's thickness at c of its chord (0 at the leading edge, 1 at the trailing), as a
    share of its greatest: a NACA 4-digit's, with a rounded nose."""
    def yt(x):
        return 0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4
    return yt(c) / PROFILE_MAX + 0.012 * c


PROFILE_MAX = max(0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4
                  for x in (i / 200 for i in range(201)))


def sheath_width(span):
    """How far back from the leading edge the sheath reaches over each face at span metres out
    (from SHEATH_FROM; all of the tip from SHEATH_TIP)."""
    t = (span / PROP_R - SHEATH_FROM) / (SHEATH_TIP - SHEATH_FROM)
    return SHEATH_W[0] + (SHEATH_W[1] - SHEATH_W[0]) * min(1.0, max(0.0, t))


def sheathed(span, edge):
    """Whether the point span metres out and edge metres back from the leading edge (round the
    section) is under the brass sheath: the material's own test (materials.propeller())."""
    r = span / PROP_R
    return r >= SHEATH_TIP or (r >= SHEATH_FROM and edge <= sheath_width(span))


def root_width(x):
    """Half the root's width across, x metres out: the boss's round edge to FILLET_T, the fillet's
    concave arc to FILLET_C, and the root block's from there."""
    hw = ROOT_BLOCK[0]
    if x <= FILLET_T:
        return math.sqrt(max(0.0, BOSS_R ** 2 - x ** 2))
    if x < FILLET_C:
        return hw + FILLET - math.sqrt(max(0.0, FILLET ** 2 - (FILLET_C - x) ** 2))
    return hw


def section(x):
    """The blade's section x metres out as SECTION_POINTS points, each (across the chord, along the
    thickness, metres back from the leading edge round the section): round from the trailing edge
    over the cambered back to the leading edge and back under the flat face, twisted; the root's
    rounded block, untwisted, blended into the airfoil from ROOT_END to AIRFOIL_FROM."""
    r = x / PROP_R
    w = smoothstep((x - ROOT_END) / (AIRFOIL_FROM - ROOT_END))
    rr = max(r, AIRFOIL_FROM / PROP_R)
    ch, th = chord(rr), thickness(rr)
    b = twist(max(r, 0.01))  # the root's block, untwisted, is all there is at the axis
    cb, sb = math.cos(b), math.sin(b)
    hw, ht = root_width(x), ROOT_BLOCK[1]
    e = 2 / SQUARE
    out = []
    for i in range(SECTION_POINTS):
        phi = 2 * math.pi * i / SECTION_POINTS
        c = 0.5 * (1 + math.cos(phi))
        p = profile(c) * th
        t = (p * (1 - LOWER) if math.sin(phi) >= 0 else -p * LOWER) - th * (0.5 - LOWER)  # about the middle
        u = (c - LE_TO_AXIS) * ch
        # twisted: the chord from the leading edge back along (-sin b, cos b) in (y, z), the
        # cambered back's side ahead along (cos b, sin b)
        a = (-sb * u + cb * t, cb * u + sb * t)  # (y, z)
        # the boss's slice or the root block: a superellipse, across from its leading edge (c 0)
        # at -z, its faces flat along y
        si, co = math.sin(phi), math.cos(phi)
        bz = hw * math.copysign(abs(co) ** e, co)
        by = ht * math.copysign(abs(si) ** e, si)
        y = (1 - w) * by + w * a[0]
        z = (1 - w) * bz + w * a[1]
        out.append((y, z, c * ((1 - w) * 2 * hw + w * ch)))
    return out


def blade(bm, span, edge):
    """One blade, along +X, added to bm: rings of points at STATIONS, from the hub's axis, and a fan
    at the tip, closed at the root, each point given its 'span' and 'edge' (the bmesh float layers
    span and edge)."""
    rings = []
    for r in STATIONS[:-1]:
        x = r * PROP_R
        ring = []
        for y, z, e in section(x):
            v = bm.verts.new((x, y, z))
            v[span], v[edge] = x, e
            ring.append(v)
        rings.append(ring)
    mid = sum((v.co for v in rings[-1]), Vector()) / SECTION_POINTS
    tip = bm.verts.new((PROP_R, mid.y, mid.z))
    tip[span], tip[edge] = PROP_R, 0.0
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
    """The hub, as one mesh: the flange plate behind the boss and the face plate in front, the six
    bolts through them, each with its head behind, its nut and washer in front and its end
    showing, the barrel ahead of the face plate, and the retaining nut on the shaft's nose."""
    bm = bmesh.new()
    pr, pt = PLATE
    solid(bm, (0, -BOSS_T - pt, 0), (0, -BOSS_T, 0), pr, segs=48)
    solid(bm, (0, BOSS_T, 0), (0, BOSS_T + pt, 0), pr, segs=48)
    solid(bm, (0, BOSS_T + pt - 0.001, 0), (0, BARREL[1], 0), BARREL[0], segs=32)
    solid(bm, (0, NUT[1], 0), (0, NUT[2], 0), NUT[0], segs=6)
    solid(bm, (0, NUT[2] - 0.001, 0), (0, NUT[2] + 0.006, 0), NUT[0] * 0.55, segs=16)  # the shaft's end
    n, ring, br = BOLTS
    hr, ht = BOLT_HEAD
    back, front = -BOSS_T - pt, BOSS_T + pt
    for k in range(n):
        a = math.radians(360 * k / n)
        x, z = ring * math.cos(a), ring * math.sin(a)
        solid(bm, (x, back - ht, z), (x, back + 0.001, z), hr, segs=6)  # the head
        solid(bm, (x, front - 0.001, z), (x, front + 0.003, z), hr * 1.15, segs=16)  # the washer
        solid(bm, (x, front + 0.003, z), (x, front + 0.003 + ht, z), hr, segs=6)  # the nut
        solid(bm, (x, front + ht, z), (x, front + ht + 0.009, z), br, segs=10)  # the bolt's end
    return bm


def smooth(mesh):
    for p in mesh.polygons:
        p.use_smooth = True


def blades_mesh():
    """The wood: both blades and the boss between them, one mesh, with the 'span' and 'edge' attributes the
    material reads for the sheath."""
    bm = bmesh.new()
    span = bm.verts.layers.float.new('span')
    edge = bm.verts.layers.float.new('edge')
    blade(bm, span, edge)
    turned_copy(bm)  # the second blade, its points' attributes with it
    # The two blades meet in the hub's axis, in the boss's middle slice: one solid there.
    caps = [f for f in bm.faces if all(abs(v.co.x) < 1e-7 for v in f.verts)]
    bmesh.ops.delete(bm, geom=caps, context='FACES_ONLY')
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 1e-7], dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('prop blades')
    bm.to_mesh(me)
    bm.free()
    smooth(me)
    me.set_sharp_from_angle(angle=math.radians(40))
    return me


def standin_blades():
    """The blades' stand-in: two straight blades at rest, each a flat tapered plate in the plane of
    the turn, 0.024 m thick, with the leading edge at -Z on the +X blade."""
    bm = bmesh.new()
    rings = []
    for x, c in ((ROOT, 2 * ROOT_BLOCK[0]), (WIDEST * PROP_R, CHORD[1]), (TIP_FROM * PROP_R, CHORD[2]),
                 (PROP_R, 0.03)):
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
    """The hub's stand-in: a plain barrel, the boss's size, from the flange plate to the nut."""
    bm = bmesh.new()
    solid(bm, (0, -BOSS_T - PLATE[1], 0), (0, NUT[2], 0), HUB_STANDIN_R, segs=24)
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
        aircraft.bevelled(unit.hub, 0.009)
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
