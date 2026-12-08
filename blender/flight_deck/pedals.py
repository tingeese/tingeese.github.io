"""The rudder pedals, their cross tubes and the tube framework under the panel (#30).

From the photograph of NC8407 (lower middle) and the 1929 Ford book of instruction:

- Each pedal is a flat bare-aluminium plate drilled with five large round lightening holes in a
  dice pattern, set in a tubular steel stirrup. Two arms carry the stirrup back to a clamp on a
  cross tube.
- Two cross tubes run across the aircraft low on the engine bulkhead, in bearings on little
  brackets. One carries both pilots' left pedals and the other both right pedals, and a pair of
  spur gears on the centreline links them, so a push on one pedal brings the other back. The tube
  carrying the left pedals stops short of the starboard side and the other short of the port side,
  so each has its rudder horn clear of the other tube.
- Behind the cross tubes stands the framework of the photograph: a ladder of plain steel tubes
  across the whole width, with rounded corners and clamps at the joints.

Objects: 'pedal <name>' (plate), 'pedal stirrup <name>' (tubes, arms and clamps), 'pedal tube
left' and 'pedal tube right' (the cross tubes with their collars and horns), 'pedal gears',
'pedal bearings' and 'panel frame tubes'. Pedals are named by x: 'port outer', 'port inner',
'starboard inner' and 'starboard outer'. Left and right are the pilot's. The bolts go through
deck.fast. Nothing is built inside the pedestal's footprint (layout.PEDESTAL): the gears are on
the centreline, but ahead of its front face.

CABLE_EXITS, for the cables (Task 10), in the level airframe's frame: {'rudder': {'left': point,
'right': point}}, the end of each rudder horn, where the rudder cable is shackled, in the plate's
hole. 'left' hangs from the tube carrying the left pedals, on the port side, and 'right' from the
other, on the starboard side. build() fills it, after clearing it.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from aircraft import BOLT, mesh_object

from .controls import Mesh
from .layout import FLOOR_Z, PEDALS, PEDESTAL

STEEL, POLISHED, GREY = range(3)

# The cross tubes, on the bulkhead: both at this y; the left-pedal tube is the lower.
TUBE_Y = PEDESTAL[0] + 0.07
TUBE_R = 0.0155
TUBE_Z = {'left': FLOOR_Z + 0.10, 'right': FLOOR_Z + 0.20}
TUBE_X = {'left': (-0.55, 0.30), 'right': (-0.30, 0.55)}  # each tube's ends
HORN_X = {'left': -0.37, 'right': 0.37}
HORN_END_Z = FLOOR_Z + 0.025
BEARING_Y = TUBE_Y + 0.052  # the bracket plates' faces, on the bulkhead
GEAR_R = 0.05  # pitch radius: the tubes are twice this apart
GEAR_TEETH = 28
GEAR_W = 0.022

# A pedal.
PLATE_W, PLATE_H, PLATE_T = 0.115, 0.20, 0.003
HOLE_R = 0.0185
STIRRUP_R = 0.0075
TILT = math.radians(-12)  # the top of the plate leans away from the pilot
ARM_R = 0.0085

# The framework behind the cross tubes.
FRAME_Y = TUBE_Y + 0.085
FRAME_R = 0.0125
FRAME_X = 0.60
FRAME_BOTTOM = FLOOR_Z + 0.085
FRAME_TOP = FLOOR_Z + 0.40
FRAME_MID = FLOOR_Z + 0.24

CABLE_EXITS = {}


def sweep(m, pts, r, mat, closed=False, segments=14):
    """A round tube along the polyline pts: rings perpendicular to the path (corners are rounded
    by the caller), carried along by the smallest turn so the surface does not twist. Open ends are capped."""
    bm = m.bm
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tang = []
    for i in range(n):
        if closed:
            d = (pts[(i + 1) % n] - pts[i - 1])
        elif i == 0:
            d = pts[1] - pts[0]
        elif i == n - 1:
            d = pts[-1] - pts[-2]
        else:
            d = pts[i + 1] - pts[i - 1]
        tang.append(d.normalized())
    up = tang[0].orthogonal().normalized()
    rings = []
    for i in range(n):
        if i:
            up = tang[i - 1].rotation_difference(tang[i]) @ up
            up = (up - tang[i] * up.dot(tang[i])).normalized()
        side = tang[i].cross(up)
        ring = [bm.verts.new(pts[i] + (up * math.cos(2 * math.pi * k / segments)
                                       + side * math.sin(2 * math.pi * k / segments)) * r) for k in range(segments)]
        rings.append(ring)
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(segments):
            j = (k + 1) % segments
            f = bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
            f.material_index = mat
            f.smooth = True
    if not closed:
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            f = bm.faces.new(ring[::-1] if rev else ring)
            f.material_index = mat


def rounded_rect(cx, cz, hw, hh, rad, y, steps=6):
    """A closed rounded rectangle in the plane y, as points."""
    pts = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx, ccz = cx + sx * (hw - rad), cz + sz * (hh - rad)
        for k in range(steps + 1):
            a = math.radians(a0 + 90 * k / steps)
            pts.append(Vector((ccx + rad * math.cos(a), y, ccz + rad * math.sin(a))))
    return pts


def collar(m, centre, axis, r, width, mat):
    m.revolve([(r - 0.002, -width / 2), (r, -width / 2), (r, width / 2), (r - 0.002, width / 2)], centre, axis, mat,
              segments=20)


def gear(m, centre_y, centre_z, x0, mat, phase=0.0):
    """A spur gear on an axis along x: the outline of its teeth in the y-z plane, extruded GEAR_W."""
    bm = m.bm
    n = GEAR_TEETH
    outline = []
    for i in range(n):
        for frac, rad in ((0.0, GEAR_R - 0.0045), (0.3, GEAR_R + 0.0045), (0.55, GEAR_R + 0.0045), (0.8, GEAR_R - 0.0045)):
            a = 2 * math.pi * (i + frac) / n + phase
            outline.append((centre_y + rad * math.cos(a), centre_z + rad * math.sin(a)))
    faces = []
    for x in (x0, x0 + GEAR_W):
        faces.append([bm.verts.new((x, y, z)) for y, z in outline])
    f0, f1 = faces
    bm.faces.new(f0[::-1]).material_index = mat
    bm.faces.new(f1).material_index = mat
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((f0[i], f0[j], f1[j], f1[i])).material_index = mat


def plate_object(name, deck, matrix):
    """The pedal plate: a rounded rectangle with five round holes in a dice pattern, in the plane
    y = 0 facing aft, moved by matrix."""
    bm = bmesh.new()
    outline = rounded_rect(0.0, 0.0, PLATE_W / 2, PLATE_H / 2, 0.012, 0.0, steps=4)
    loops = [outline]
    holes = ((-0.03, -0.058), (0.03, -0.058), (-0.03, 0.058), (0.03, 0.058), (0.0, 0.0))
    for dx, dz in holes:
        loops.append([Vector((dx + HOLE_R * math.cos(2 * math.pi * k / 24), 0.0,
                              dz + HOLE_R * math.sin(2 * math.pi * k / 24))) for k in range(24)])
    edges = []
    for loop in loops:
        vs = [bm.verts.new(p) for p in loop]
        edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    res = bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True)
    faces = [f for f in res['geom'] if isinstance(f, bmesh.types.BMFace)]
    # the fill covers the holes too: take out the triangles inside them
    inside = [f for f in faces if any((f.calc_center_median().x - dx) ** 2 + (f.calc_center_median().z - dz) ** 2
                                      < HOLE_R ** 2 for dx, dz in holes)]
    bmesh.ops.delete(bm, geom=inside, context='FACES_ONLY')
    faces = [f for f in faces if f.is_valid]
    bmesh.ops.solidify(bm, geom=faces, thickness=PLATE_T)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.transform(matrix)
    o = mesh_object(name, me, deck.coll, deck.mats['polished'], deck.parent)
    me.update()
    return deck.add(o)


def pedal(deck, name, x, tube):
    """One pedal at x: plate, stirrup and the two arms back to the clamps on its cross tube."""
    _pairs, y, z = PEDALS
    matrix = Matrix.Translation((x, y, z)) @ Matrix.Rotation(TILT, 4, 'X')
    plate_object(f'pedal {name}', deck, matrix)

    m = Mesh()
    hw, hh = PLATE_W / 2 + STIRRUP_R, PLATE_H / 2 + STIRRUP_R
    frame = [matrix @ p for p in rounded_rect(0.0, 0.0, hw, hh, 0.02, PLATE_T / 2, steps=5)]
    sweep(m, frame, STIRRUP_R, STEEL, closed=True, segments=12)
    # two straps across the back of the plate, riveted in a real one: here the frame holds the plate
    tz = TUBE_Z[tube]
    for side in (-1, 1):
        start = matrix @ Vector((side * hw, PLATE_T / 2, 0.0))
        arm_x = x + side * hw
        tube_pt = Vector((arm_x, TUBE_Y, tz))
        mid = Vector((arm_x, tube_pt.y - 0.045, (start.z + tz) / 2 + (0.012 if tube == 'left' else -0.012)))
        sweep(m, [start, start + (mid - start) * 0.5, mid, tube_pt], ARM_R, STEEL, segments=12)
        collar(m, Vector((arm_x, TUBE_Y, tz)), (1, 0, 0), TUBE_R + 0.011, 0.024, STEEL)
        deck.fast.bolt(Vector((arm_x, TUBE_Y - 0.003, tz + TUBE_R + 0.011)), (0, 0, -1), 0.03, BOLT * 0.8)
    # a bolt at each stirrup corner holds the plate
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = matrix @ Vector((sx * (PLATE_W / 2 - 0.012), -STIRRUP_R, sz * (PLATE_H / 2 - 0.012)))
            deck.fast.bolt(p, matrix.to_3x3() @ Vector((0, 1, 0)), 0.012, BOLT * 0.7)
    o = m.finish(f'pedal stirrup {name}', deck.coll, [deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    return deck.add(o)


def cross_tubes(deck):
    """The two cross tubes, the collars that keep them in their bearings, the gears and the horns."""
    ends = {}
    for key in ('left', 'right'):
        x0, x1 = TUBE_X[key]
        z = TUBE_Z[key]
        m = Mesh()
        m.tube((x0, TUBE_Y, z), (x1, TUBE_Y, z), TUBE_R, STEEL)
        # a collar at the outer end only: the inner end is held by its pedal's arm collar
        for x in ((x0 + 0.045,) if key == 'left' else (x1 - 0.045,)):
            collar(m, Vector((x, TUBE_Y, z)), (1, 0, 0), TUBE_R + 0.005, 0.012, STEEL)
        hx = HORN_X[key]
        # the horn: a flat plate on a boss, reaching nearly to the floor, drilled at its end
        m.revolve([(TUBE_R + 0.008, -0.013), (TUBE_R + 0.008, 0.013)], (hx, TUBE_Y, z), (1, 0, 0), STEEL, segments=20)
        bottom = HORN_END_Z
        eye = bottom + 0.014  # the hole's centre
        m.prism([(hx - 0.013, z - 0.01), (hx + 0.013, z - 0.01), (hx + 0.010, eye), (hx - 0.010, eye)],
                (TUBE_Y - 0.006, TUBE_Y + 0.006), STEEL)
        # the eye: a ring with a 6 mm hole, round the horn's end
        m.revolve([(0.006, -0.006), (0.014, -0.006), (0.014, 0.006), (0.006, 0.006)], (hx, TUBE_Y, eye), (0, 1, 0),
                  STEEL, closed=True, sharp=math.pi, segments=24)
        ends[key] = Vector((hx, TUBE_Y, eye))
        o = m.finish(f'pedal tube {key}', deck.coll, [deck.mats['steel']], deck.parent)
        o.data.shade_smooth()
        deck.add(o)
    CABLE_EXITS['rudder'] = ends

    # the gears, on the centreline between the two tubes' ends overlap: each on its own tube
    m = Mesh()
    gx = -GEAR_W / 2
    # the lower gear has a tooth pointing straight up, the upper a gap straight down: they mesh
    pitch = 2 * math.pi / GEAR_TEETH
    gear(m, TUBE_Y, TUBE_Z['left'], gx, STEEL, phase=math.pi / 2 - 0.425 * pitch)
    gear(m, TUBE_Y, TUBE_Z['right'], gx, STEEL, phase=-math.pi / 2 - 1.05 * pitch)
    for key in ('left', 'right'):
        collar(m, Vector((0, TUBE_Y, TUBE_Z[key])), (1, 0, 0), TUBE_R + 0.007, GEAR_W + 0.012, STEEL)
    o = m.finish('pedal gears', deck.coll, [deck.mats['steel']], deck.parent)
    deck.add(o)


def bearings(deck):
    """Each tube's two bearings: a block on a steel plate bolted to the bulkhead."""
    m = Mesh()
    for key in ('left', 'right'):
        z = TUBE_Z[key]
        for x in TUBE_X[key]:
            sx = -1 if x < 0 else 1
            xb = x - sx * 0.002
            # the plate on the bulkhead, and the block round the tube
            m.prism([(xb - 0.032, z - 0.045), (xb + 0.032, z - 0.045), (xb + 0.032, z + 0.045), (xb - 0.032, z + 0.045)],
                    (BEARING_Y - 0.006, BEARING_Y), STEEL)
            m.revolve([(TUBE_R + 0.001, -0.016), (TUBE_R + 0.011, -0.016), (TUBE_R + 0.011, 0.016), (TUBE_R + 0.001, 0.016)],
                      (xb, TUBE_Y, z), (1, 0, 0), STEEL, segments=20)
            m.prism([(xb - 0.02, z - 0.012), (xb + 0.02, z - 0.012), (xb + 0.02, z + 0.012), (xb - 0.02, z + 0.012)],
                    (TUBE_Y + 0.008, BEARING_Y - 0.006), STEEL)
            for dx, dz in ((-0.02, -0.03), (0.02, -0.03), (-0.02, 0.03), (0.02, 0.03)):
                deck.fast.bolt(Vector((xb + dx, BEARING_Y - 0.006 - 0.0, z + dz)), (0, 1, 0), 0.01, BOLT * 0.7)
    o = m.finish('pedal bearings', deck.coll, [deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    deck.add(o)


def frame_tubes(deck):
    """The framework: two rails across the width with rounded corners at the ends, and uprights
    between them with a clamp where each meets a rail."""
    m = Mesh()
    r = FRAME_R
    # the outer ladder: one closed loop, rounded corners
    loop = rounded_rect(0.0, (FRAME_BOTTOM + FRAME_TOP) / 2, FRAME_X, (FRAME_TOP - FRAME_BOTTOM) / 2, 0.05, FRAME_Y, steps=6)
    sweep(m, loop, r, STEEL, closed=True, segments=14)
    # a middle rail, as the photograph's, joining the uprights
    sweep(m, [(-FRAME_X, FRAME_Y, FRAME_MID), (FRAME_X, FRAME_Y, FRAME_MID)], r * 0.8, STEEL, segments=12)
    ups = (-0.40, -0.17, 0.17, 0.40)  # clear of the pedestal and the pedal arms' lines
    for x in ups:
        sweep(m, [(x, FRAME_Y, FRAME_BOTTOM), (x, FRAME_Y, FRAME_TOP)], r * 0.8, STEEL, segments=12)
        for z in (FRAME_BOTTOM, FRAME_MID, FRAME_TOP):
            collar(m, Vector((x, FRAME_Y, z)), (0, 0, 1), r * 0.8 + 0.006, 0.02, STEEL)
    o = m.finish('panel frame tubes', deck.coll, [deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    deck.add(o)


def build(deck):
    CABLE_EXITS.clear()
    (port, starboard), _y, _z = PEDALS
    # the left pedals (each pilot's) are on the lower tube, the right pedals on the upper
    names = {port[0]: ('port outer', 'left'), port[1]: ('port inner', 'right'),
             starboard[0]: ('starboard inner', 'left'), starboard[1]: ('starboard outer', 'right')}
    for x, (name, tube) in names.items():
        pedal(deck, name, x, tube)
    cross_tubes(deck)
    bearings(deck)
    frame_tubes(deck)
