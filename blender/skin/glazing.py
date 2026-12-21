"""The glazing (#31): the cabin windows' panes and pressed frames. The glass itself, which the
flight deck's windscreen and roof panes share, is materials.glass().

Each cabin window (common.cabin_windows()) is a rounded rectangle cut in the skin by the fuselage
(fuselage.py). Round it (Claude's call):
- A pressed frame, 'skin window frames': a flat ring of FRAME_T sheet, FRAME_W across, lying on the
  corrugation's crests (common.DEPTH out from the smooth wall), so the troughs pass under its
  edges as they would under a plate riveted on. A lip turned in at its inner edge, LIP in from the
  skin's cut edge, runs down to the pane: it hides the cut edge and holds the pane. Riveted through
  the ring every aircraft.RIVET_PITCH, RIVET_ROW out from the opening.
- A pane, 'skin window panes', PANE thick (a solidify), its outer face PANE_IN inside the wall (so
  its middle is set in by PANE_IN + PANE / 2), reaching PANE_OVER past the opening behind the skin.
Both follow the fuselage's flat side (aircraft.wall_x()), offset along its normal.

The panes carry the point attribute THICK (1), which tells the glass they have two faces and so
refract (materials.glass()); a pane of a single face, as the flight deck's are, passes rays on
unbent.

Units are metres, in the level airframe's frame (aircraft.py).
"""

import math

import bmesh
import bpy
from mathutils import Vector

import aircraft
from .common import DEPTH

FRAME_W = 0.035  # the frame's flat ring, across
FRAME_T = 0.0012  # its sheet's thickness: the ring's middle on the crests
LIP = 0.002  # the lip's outer face, in from the skin's cut edge
PANE = 0.004  # the pane's thickness
PANE_IN = 0.002  # its outer face, inside the smooth wall (the skin's sheet is 0.8 mm)
PANE_OVER = 0.012  # how far it reaches past the opening, behind the skin
RIVET_ROW = FRAME_W / 2 - LIP - FRAME_T  # the rivets, out from the opening: along the ring's middle
THICK = 'glass_thick'  # the attribute that marks a pane of two faces

ARC = 8  # steps round each corner
STEP = 0.05  # at most this long along a straight side, so the frame follows the wall


def outline(w):
    """The window's rounded rectangle, anticlockwise seen from +x (in y, z), as (point, outward
    direction) pairs: grown by g, a point is point + direction * g, on the rounded rectangle with
    its corners' radius r + g."""
    y0, y1, z0, z1, r = w.y0, w.y1, w.z0, w.z1, w.r
    corners = ((y1 - r, z0 + r, -90), (y1 - r, z1 - r, 0), (y0 + r, z1 - r, 90), (y0 + r, z0 + r, 180))
    out = []
    for k, (cy, cz, start) in enumerate(corners):
        for i in range(ARC + 1):
            a = math.radians(start + 90 * i / ARC)
            d = Vector((math.cos(a), math.sin(a)))
            out.append((Vector((cy, cz)) + d * r, d))
        # The straight side on to the next corner.
        ny, nz, _ = corners[(k + 1) % 4]
        a = math.radians(start + 90)
        d = Vector((math.cos(a), math.sin(a)))
        p0, p1 = Vector((cy, cz)) + d * r, Vector((ny, nz)) + d * r
        n = max(1, math.ceil((p1 - p0).length / STEP))
        out += [(p0.lerp(p1, i / n), d) for i in range(1, n)]
    return out


def on_wall(side, yz, out):
    """The point on side's wall at (y, z), out metres along the wall's outward normal there, and
    the normal."""
    y, z = yz

    def p(y, z):
        return Vector((side * aircraft.wall_x(y, z), y, z))
    h = 0.01
    n = (p(y + h, z) - p(y - h, z)).cross(p(y, z + h) - p(y, z - h)).normalized()
    if n.x * side < 0:
        n = -n
    return p(y, z) + n * out, n


def frame_profile():
    """The frame's section, a closed loop of (across, out): across, out from the opening's edge in
    the wall's plane; out, along its normal from the smooth wall. The ring lies on the crests, its
    middle at DEPTH; the lip runs down inside the opening to the pane's outer face."""
    top, bottom = DEPTH + FRAME_T / 2, DEPTH - FRAME_T / 2
    lip_out, lip_in = -LIP, -LIP - FRAME_T
    edge = lip_in + FRAME_W  # the ring's outer edge
    return [(lip_in, -PANE_IN), (lip_out, -PANE_IN), (lip_out, bottom), (edge, bottom), (edge, top),
            (lip_in, top)]


def frame_mesh(windows):
    """The frames: frame_profile() swept round each window's outline, each a closed shell."""
    bm = bmesh.new()
    prof = frame_profile()
    for w in windows:
        rings = [[bm.verts.new(on_wall(w.side, p + d * a, o)[0]) for a, o in prof] for p, d in outline(w)]
        n, m = len(rings), len(prof)
        for i in range(n):
            a, b = rings[i], rings[(i + 1) % n]
            for j in range(m):
                k = (j + 1) % m
                bm.faces.new((a[j], a[k], b[k], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('skin window frames')
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()  # round the corners, sharp at the section's folds
    me.set_sharp_from_angle(angle=math.radians(30))
    return me


def pane_mesh(windows):
    """The panes' outer faces, each a fan from the window's middle to its outline grown by
    PANE_OVER, PANE_IN inside the wall and facing out, marked THICK. Their thickness is a solidify,
    inwards (build())."""
    bm = bmesh.new()
    for w in windows:
        mid = bm.verts.new(on_wall(w.side, ((w.y0 + w.y1) / 2, (w.z0 + w.z1) / 2), -PANE_IN)[0])
        ring = [bm.verts.new(on_wall(w.side, p + d * PANE_OVER, -PANE_IN)[0]) for p, d in outline(w)]
        for i in range(len(ring)):
            f = bm.faces.new((mid, ring[i], ring[(i + 1) % len(ring)]))
            f.normal_update()
            if f.normal.x * w.side < 0:
                f.normal_flip()
    me = bpy.data.meshes.new('skin window panes')
    bm.to_mesh(me)
    bm.free()
    me.attributes.new(THICK, 'FLOAT', 'POINT').data.foreach_set('value', [1.0] * len(me.vertices))
    return me


def rivets(skin, windows):
    """The frames' rivets, every aircraft.RIVET_PITCH or a little less round each, RIVET_ROW out
    from the opening, on the ring's outer face, into the body's (skin.body_fast, #108)."""
    for w in windows:
        pts = [p + d * RIVET_ROW for p, d in outline(w)]
        seg = [(pts[(i + 1) % len(pts)] - pts[i]).length for i in range(len(pts))]
        length = sum(seg)
        count = math.ceil(length / aircraft.RIVET_PITCH)
        acc, i = 0.0, 0
        for c in range(count):
            want = length * c / count
            while acc + seg[i] < want:
                acc += seg[i]
                i += 1
            yz = pts[i].lerp(pts[(i + 1) % len(pts)], (want - acc) / max(seg[i], 1e-9))
            p, n = on_wall(w.side, yz, DEPTH + FRAME_T / 2)
            skin.body_fast.rivet(p, n, aircraft.SMALL_RIVET)


def build(skin):
    """The cabin windows' frames and panes, 'skin window frames' and 'skin window panes', with the
    frames' rivets: the body's, built at C (#108). Returns their objects."""
    from .common import cabin_windows
    windows = cabin_windows()
    frames = bpy.data.objects.new('skin window frames', frame_mesh(windows))
    frames.data.materials.append(skin.mats['window_frame'])
    panes = bpy.data.objects.new('skin window panes', pane_mesh(windows))
    panes.data.materials.append(skin.mats['glass'])
    solid = panes.modifiers.new('pane', 'SOLIDIFY')
    solid.thickness, solid.offset = PANE, -1.0  # inwards: the panes face out
    rivets(skin, windows)
    return [skin.add(frames, body=True), skin.add(panes, body=True)]
