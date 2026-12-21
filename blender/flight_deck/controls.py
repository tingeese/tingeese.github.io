"""The control columns, their cross tube and the control wheels (#30).

From the photograph of NC8407 and the 1929 Ford book of instruction:

- Each column is a black tube rising from a bearing on the floor, with a clamp band partway up and
  its top inside the wheel's drum. The two columns swing fore and aft about the cross tube, which
  joins their bearings; the elevator horns hang from the cross tube between them, and the
  elevator cables are shackled to their ends. The aileron cables run up inside the columns and
  leave at their feet.
- Each wheel is a black round-section rim on three flat spokes at 12, 4 and 8 o'clock, widening
  where they meet a plain, polished, domed hub (the restoration's Ford badge is left off). Behind
  the hub, a flange with four bolts, then a short drum on the shaft that the column's top carries.

Objects: 'column left' and 'column right' (tube, clamp band and bearing), 'column cross tube' (the
tube and its elevator horns), 'wheel left' and 'wheel right' (rim, spokes and hub). Left is port,
at -x. The bolts go through deck.fast.

CABLE_EXITS, for the cables (Task 10), in the level airframe's frame, as {name: {'left': point,
'right': point}}:

- 'aileron left column' and 'aileron right column': where the aileron cable pair leaves each
  column's foot, one point each side of the tube's axis, just below the pivot between the bearing's
  cheeks, where the cables come out of the tube's lower end and turn down to the floor. 'left' is
  the port side of the tube and 'right' the starboard.
- 'elevator horns': the end of the port ('left') and starboard ('right') elevator horn, under the
  cross tube, where the elevator cable is shackled.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from aircraft import BOLT, mesh_object

from .layout import COLUMN_FOOT, FLOOR_Z, WHEEL_C, WHEEL_D

# Materials by slot, in each object's order.
BLACK, STEEL, RUBBER, POLISHED = range(4)

COLUMN_R = 0.022  # the tube's radius
PIVOT_Z = FLOOR_Z + 0.115  # the cross tube's axis, and the columns' swing, above the floor
CROSS_R = 0.016
CROSS_HALF = COLUMN_FOOT[0] + 0.07  # the cross tube reaches a little past each bearing
HORN_X = 0.20  # the elevator horns' places, each side of the centreline: keep clear of layout.PEDESTAL's half-width (0.13)
HORN_DROP = 0.092

RIM_MINOR = 0.0145  # the rim's section: a round leather-bound tube, 29 mm across
RIM_MAJOR = WHEEL_D / 2 - RIM_MINOR
PLANE = WHEEL_C.y + 0.014  # the rim's and spokes' plane: just ahead of the hub's flange
SPOKE_T = 0.010
HUB_R = 0.052
FLANGE_R = 0.066
DRUM_R = 0.036

# Where the cables leave, for each side's column: (x, y, z) of the column's foot at the pivot.
CABLE_EXITS = {}


class Mesh:
    """A bmesh with a material slot for each face, made into an object by finish()."""

    def __init__(self):
        self.bm = bmesh.new()

    def revolve(self, profile, centre, axis, mat, closed=False, sharp=math.radians(35), segments=48):
        """Surface of revolution: profile is (radius, distance along axis) pairs, spun about the
        line through centre along axis. Corners of the profile sharper than `sharp` stay creased.
        Open ends that reach radius 0 close on the axis."""
        bm = self.bm
        a = Vector(axis).normalized()
        e1 = a.orthogonal().normalized()
        e2 = a.cross(e1)
        c = Vector(centre)
        rings = []
        for r, t in profile:
            if r < 1e-9:  # on the axis: one vertex
                rings.append([bm.verts.new(c + a * t)] * segments)
                continue
            ring = [bm.verts.new(c + a * t + (e1 * math.cos(2 * math.pi * i / segments)
                                              + e2 * math.sin(2 * math.pi * i / segments)) * r)
                    for i in range(segments)]
            rings.append(ring)
        n = len(rings)
        for k in range(n if closed else n - 1):
            r0, r1 = rings[k], rings[(k + 1) % n]
            for i in range(segments):
                j = (i + 1) % segments
                quad = [r0[i], r0[j], r1[j], r1[i]]
                quad = [v for k2, v in enumerate(quad) if v is not quad[k2 - 1]]  # a ring on the axis is a point
                if len(quad) < 3:
                    continue
                f = bm.faces.new(quad)
                f.material_index = mat
                f.smooth = True
        # crease the profile's sharp corners
        for k in range(n):
            if not closed and k in (0, n - 1):
                continue
            p, q, s = (Vector(profile[(k + d) % n]) for d in (-1, 0, 1))
            u, w = q - p, s - q
            if u.length and w.length and u.angle(w) > sharp:
                for i in range(segments):
                    for e in rings[k][i].link_edges:
                        if e.other_vert(rings[k][i]) in (rings[k][(i + 1) % segments], rings[k][i - 1]):
                            e.smooth = False

    def tube(self, a, b, r, mat, segments=24):
        a, b = Vector(a), Vector(b)
        d = b - a
        self.revolve([(r, 0), (r, d.length)], a, d, mat, segments=segments)
        self.cap(a, d, r, mat, segments, False)
        self.cap(b, d, r, mat, segments, True)

    def cap(self, centre, axis, r, mat, segments, forward):
        """A flat disc closing a tube's end, facing along axis if forward, else against it."""
        bm = self.bm
        a = Vector(axis).normalized()
        e1 = a.orthogonal().normalized()
        e2 = a.cross(e1)
        ring = [bm.verts.new(Vector(centre) + (e1 * math.cos(2 * math.pi * i / segments)
                                               + e2 * math.sin(2 * math.pi * i / segments)) * r)
                for i in range(segments)]
        f = bm.faces.new(ring if forward else ring[::-1])
        f.material_index = mat

    def prism(self, outline, plane, mat):
        """outline: (x, z) points in the plane y = plane[0] .. plane[1], extruded between."""
        bm = self.bm
        y0, y1 = plane
        front = [bm.verts.new((x, y0, z)) for x, z in outline]
        back = [bm.verts.new((x, y1, z)) for x, z in outline]
        for loop in (front[::-1], back):
            bm.faces.new(loop).material_index = mat
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((front[i], front[j], back[j], back[i])).material_index = mat

    def finish(self, name, coll, mats, parent):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        o = mesh_object(name, me, coll, None, parent)
        for m in mats:
            me.materials.append(m)
        return o


def column(side, name, deck):
    """One column: the tube from the bearing's pivot to inside the wheel's drum, the clamp band and
    the bearing's two cheeks and foot. side is -1 for port."""
    x, y = COLUMN_FOOT
    foot = Vector((side * x, y, PIVOT_Z))
    top = Vector((side * WHEEL_C.x, WHEEL_C.y + 0.050, WHEEL_C.z - 0.012))
    m = Mesh()
    m.tube(foot, top, COLUMN_R, BLACK)
    d = (top - foot).normalized()
    # the foot: a rounded boss where the tube meets the cross tube's axis
    m.revolve([(0.0, -0.03), (COLUMN_R + 0.006, -0.03), (COLUMN_R + 0.006, 0.0), (COLUMN_R, 0.015)], foot, d, BLACK)
    # the clamp band, a little over a third of the way up, as in the photograph's hose clamps
    band = foot + d * 0.38 * (top - foot).length
    m.revolve([(COLUMN_R, -0.012), (COLUMN_R + 0.004, -0.012), (COLUMN_R + 0.004, 0.012), (COLUMN_R, 0.012)],
              band, d, STEEL, segments=24)
    # the bearing: two cheeks either side of the boss, on a foot plate on the floor
    for dx in (-0.034, 0.034):
        x0, x1 = foot.x + dx - 0.007, foot.x + dx + 0.007
        m.prism([(x0, FLOOR_Z + 0.004), (x1, FLOOR_Z + 0.004), (x1, PIVOT_Z + 0.022), (x0, PIVOT_Z + 0.022)],
                (y - 0.032, y + 0.032), STEEL)
    m.prism([(foot.x - 0.05, FLOOR_Z), (foot.x + 0.05, FLOOR_Z), (foot.x + 0.05, FLOOR_Z + 0.008),
             (foot.x - 0.05, FLOOR_Z + 0.008)], (y - 0.05, y + 0.05), STEEL)
    o = m.finish(name, deck.coll, [deck.mats['black_paint'], deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    return deck.add(o)


def cross_tube(deck):
    """The tube joining the two bearings, with an elevator horn hanging from it each side of the
    pedestal: a flat plate on a boss, drilled at its end for the cable's shackle."""
    y = COLUMN_FOOT[1]
    m = Mesh()
    m.tube((-CROSS_HALF, y, PIVOT_Z), (CROSS_HALF, y, PIVOT_Z), CROSS_R, STEEL)
    ends = {}
    for side, key in ((-1, 'left'), (1, 'right')):
        x = side * HORN_X
        m.revolve([(CROSS_R + 0.007, -0.012), (CROSS_R + 0.007, 0.012)], (x, y, PIVOT_Z), (1, 0, 0), STEEL, segments=24)
        bottom = PIVOT_Z - HORN_DROP
        m.prism([(x - 0.014, PIVOT_Z - 0.01), (x + 0.014, PIVOT_Z - 0.01), (x + 0.010, bottom),
                 (x + 0.004, bottom - 0.008), (x - 0.004, bottom - 0.008), (x - 0.010, bottom)],
                (y - 0.006, y + 0.006), STEEL)
        ends[key] = Vector((x, y, bottom - 0.004))
    o = m.finish('column cross tube', deck.coll, [deck.mats['steel']], deck.parent)
    o.data.shade_smooth()
    CABLE_EXITS['elevator horns'] = ends
    return deck.add(o)


def wheel(side, name, deck):
    """One wheel, facing aft (toward -y): the rim, the three spokes and the hub's dome, flange
    and drum, with four bolts behind the dome."""
    cx, cy, cz = side * WHEEL_C.x, WHEEL_C.y, WHEEL_C.z
    m = Mesh()
    # the rim: a torus in the plane y = PLANE
    section = [(RIM_MAJOR + RIM_MINOR * math.cos(2 * math.pi * i / 20), RIM_MINOR * math.sin(2 * math.pi * i / 20))
               for i in range(20)]
    m.revolve(section, (cx, PLANE, cz), (0, 1, 0), RUBBER, closed=True, sharp=math.pi, segments=72)
    # the spokes: flat, flaring toward the hub
    ro = RIM_MAJOR - RIM_MINOR * 0.4  # well into the rim
    half = [(0.030, 0.030), (0.050, 0.021), (0.080, 0.0135), (0.130, 0.0095), (ro, 0.0085)]
    outline = [(r, w) for r, w in half] + [(r, -w) for r, w in reversed(half)]
    for deg in (90, 210, 330):
        t = math.radians(deg)
        c, s = math.cos(t), math.sin(t)
        pts = [(cx + r * c - w * s, cz + r * s + w * c) for r, w in outline]
        m.prism(pts, (PLANE - SPOKE_T / 2, PLANE + SPOKE_T / 2), BLACK)
    # the hub: the dome facing aft on a flange, the flange on the drum, the drum on the shaft
    domes = [(0.0, -0.030), (0.020, -0.0285), (0.036, -0.0225), (0.047, -0.0125), (HUB_R, 0.0)]
    m.revolve(domes, (cx, cy, cz), (0, 1, 0), POLISHED, sharp=math.radians(60))
    m.revolve([(HUB_R, 0.0), (FLANGE_R, 0.0), (FLANGE_R, 0.007), (HUB_R, 0.007)], (cx, cy, cz), (0, 1, 0),
              POLISHED, sharp=math.radians(60))
    m.revolve([(0.0, 0.007), (DRUM_R, 0.007), (DRUM_R, 0.058), (DRUM_R - 0.004, 0.062), (0.0, 0.062)],
              (cx, cy, cz), (0, 1, 0), POLISHED, sharp=math.radians(40))
    o = m.finish(name, deck.coll, [deck.mats['black_paint'], deck.mats['steel'], deck.mats['rubber'],
                                   deck.mats['polished']], deck.parent)
    o.data.shade_smooth()
    # four bolts through the flange, heads aft, between the spokes where they can
    for deg in (30, 120, 210, 300):
        t = math.radians(deg)
        head = Vector((cx + 0.0585 * math.cos(t), cy - 0.0005, cz + 0.0585 * math.sin(t)))
        deck.fast.bolt(head, (0, 1, 0), 0.008, BOLT * 0.8)
    return deck.add(o)


def build(deck):
    CABLE_EXITS.clear()
    for side, key in ((-1, 'left'), (1, 'right')):
        column(side, f'column {key}', deck)
        wheel(side, f'wheel {key}', deck)
        x, y = COLUMN_FOOT
        pivot = Vector((side * x, y, PIVOT_Z))
        CABLE_EXITS[f'aileron {key} column'] = {
            'left': pivot + Vector((-0.018, 0.0, -0.045)),
            'right': pivot + Vector((0.018, 0.0, -0.045)),
        }
    cross_tube(deck)
