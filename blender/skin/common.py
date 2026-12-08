"""What the skin's parts share (#31): the corrugation's size and profile, the helper that corrugates
a lofted surface and makes it a mesh and a sheet, the smooth stand-ins the drawing keeps, and the
cabin windows' places.

The corrugation is real geometry (Robert, 2026-12-08): each skin is resampled densely across its
ridges and coarsely along them, and each point pushed outwards along the surface's normal by the
profile, from nothing at the trough (on today's smooth surface) to DEPTH at the crest. So the skin
only grows outwards, and the structure inside it stays clear. Its pitch and depth are Claude's
starting guesses, to be set against photographs in the stills (plan, "The skin (#31)").

Units are metres, in the level airframe's frame (aircraft.py).
"""

import math
from collections import namedtuple

import bmesh
import bpy

import aircraft

PITCH = 0.040  # from one crest to the next
DEPTH = 0.010  # from trough to crest
SHEET = 0.0008  # the sheet's thickness
HEAD = 0.003  # a skin rivet head's height above the sheet
# The stand-ins lie this far outside today's smooth surface: past the crests and the rivet heads on
# them, so the corrugated skin is inside its stand-in and hides none of the drawing's lines.
STANDIN_OUT = DEPTH + HEAD + 0.001

WINDOW_MARGIN = 0.03  # the cabin windows' clearance from the frames, the sill and the head
WINDOW_R = 0.06  # their corners' radius


def profile(phase):
    """The corrugation's height at phase (in ridges: period 1) as a share of DEPTH: 0 at the
    trough, 1 at the crest, with rounded crests and troughs."""
    return 0.5 - 0.5 * math.cos(2 * math.pi * phase)


def _length(line, closed):
    pts = line + line[:1] if closed else line
    return sum((b - a).length for a, b in zip(pts, pts[1:]))


def _resample(line, closed, n):
    """line's points n equal steps apart along it: n points round a closed line, n + 1 along an
    open one from end to end."""
    pts = line + line[:1] if closed else line
    total = _length(line, closed)
    out, i, start = [], 0, 0.0
    for k in range(n if closed else n + 1):
        s = total * k / n
        while i < len(pts) - 2 and start + (pts[i + 1] - pts[i]).length < s:
            start += (pts[i + 1] - pts[i]).length
            i += 1
        seg = (pts[i + 1] - pts[i]).length
        out.append(pts[i].lerp(pts[i + 1], min(max((s - start) / seg, 0.0), 1.0) if seg else 0.0))
    return out


def corrugate(grid, closed, depth_at=lambda p: 1.0):
    """The corrugated surface through grid, as a grid of the same shape.

    grid[i] is a line of points across the ridges, and i steps along them: at least two lines.
    closed says whether each line goes round (a fuselage's ring) or runs end to end. The surface's
    outward normal is (across the line) x (along the lines, towards higher i), so a caller orders
    its grid to face out.

    Each line is resampled into the same number of equal steps, none longer than PITCH / 8, and
    each point pushed out along the surface's normal (from its neighbours on its line and on the
    lines either side) by DEPTH * depth_at(p) * profile(s / PITCH). s is the point's distance along
    its line, scaled so that the lines' mean length holds a whole number of ridges: so every line
    has the same ridges, which run straight from line to line, and a closed line's last ridge
    meets its first. Where the lines differ in length the pitch differs a little with them, as the
    real sheet's ridges close up where a fuselage narrows. depth_at(p), from 0 to 1, is 0 where
    the sheet is smooth.
    """
    lengths = [_length(line, closed) for line in grid]
    ridges = max(1, round(sum(lengths) / len(lengths) / PITCH))
    n = max(math.ceil(max(lengths) / (PITCH / 8) - 1e-9), 8 * ridges)
    lines = [_resample(line, closed, n) for line in grid]
    m = len(lines[0])
    out = []
    for i, line in enumerate(lines):
        before, after = lines[max(i - 1, 0)], lines[min(i + 1, len(lines) - 1)]
        row = []
        for k, p in enumerate(line):
            if closed:
                across = line[(k + 1) % m] - line[k - 1]
            else:
                across = line[min(k + 1, m - 1)] - line[max(k - 1, 0)]
            normal = across.cross(after[k] - before[k])
            if normal.length > 0:
                normal.normalize()
            row.append(p + normal * (DEPTH * depth_at(p) * profile(ridges * k / n)))
        out.append(row)
    return out


def grid_mesh(name, grid, closed, keep=lambda i, j: True):
    """A mesh of quads between grid's neighbouring lines (as corrugate() gives them), facing as
    corrugate()'s normals do, smooth-shaded: the face between points j and j + 1 of lines i and
    i + 1 only where keep(i, j). Points left with no face are left out. Give its object its
    thickness with sheet()."""
    bm = bmesh.new()
    verts = [[bm.verts.new(p) for p in line] for line in grid]
    m = len(grid[0])
    for i in range(len(grid) - 1):
        a, b = verts[i], verts[i + 1]
        for j in range(m if closed else m - 1):
            if keep(i, j):
                k = (j + 1) % m
                bm.faces.new((a[j], a[k], b[k], b[j]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me


def sheet(obj):
    """Gives obj, a skin whose faces face out, its sheet's thickness inwards, so its inner face
    follows the ridges and the corrugation shows from inside (Claude's call). Returns obj."""
    mod = obj.modifiers.new('sheet', 'SOLIDIFY')
    mod.thickness = SHEET
    mod.offset = -1.0  # inwards: the skin's normals face out
    return obj


def standin(obj, name):
    """The drawing's stand-in for the smooth skin obj: a copy of it named name, every vertex moved
    STANDIN_OUT out along its normal, hung from obj's parent where obj is, and in no collection
    yet. It shares no data with obj. The normals are the mesh's own, as it is shaded (its custom
    normals where it has them, as the fuselage's pieces have the whole skin's at their split), so
    the pieces of a split skin move out together and still meet."""
    me = obj.data.copy()
    me.name = name
    normals = [None] * len(me.vertices)
    for loop, n in zip(me.loops, me.corner_normals):
        v = loop.vertex_index
        normals[v] = n.vector.copy() if normals[v] is None else normals[v] + n.vector
    for v, n in zip(me.vertices, normals):
        if n is not None and n.length > 0:
            v.co += n.normalized() * STANDIN_OUT
    me.update()
    o = bpy.data.objects.new(name, me)
    o.parent = obj.parent
    o.matrix_basis = obj.matrix_basis
    return o


Window = namedtuple('Window', 'side y0 y1 z0 z1 r')


def cabin_windows():
    """The cabin windows: one in each window bay, the bays the structure leaves for them between
    the heavy frames from the door's bay forward to the bulkhead behind the flight deck
    (aircraft.fuselage_structure()), on both sides; port's first, then starboard's, each aft to
    forward. Each is a Window: side -1 port or +1 starboard, its ends along the fuselage (y0 < y1)
    and its foot and head (z0 < z1) WINDOW_MARGIN inside the frames' faces and the sill and head
    points (aircraft.cabin_section()), and its corners' radius r. The starboard door's bay
    (aircraft.DOOR) is aft of them all, so it has the door and no window."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from aircraft
    bays = []
    ys = aircraft.frame_ys()
    for fore, aft in zip(ys, ys[1:]):
        if aft < aircraft.DOOR[1] - 1e-6 or aft >= BULKHEAD_Y:
            continue
        y0 = aft + aircraft.FRAME_BOX[0] / 2 + WINDOW_MARGIN
        y1 = min(fore - aircraft.FRAME_BOX[0] / 2, BULKHEAD_Y - aircraft.LIGHT_FRAME[0] / 2) - WINDOW_MARGIN
        heights = [aircraft.cabin_section(aircraft.lerp(y0, y1, t / 4))[0] for t in range(5)]
        z0 = max(sill for _, sill, _ in heights) + WINDOW_MARGIN
        z1 = min(head for _, _, head in heights) - WINDOW_MARGIN
        bays.append((y0, y1, z0, z1))
    bays.sort()
    return [Window(side, *bay, WINDOW_R) for side in (-1, 1) for bay in bays]
