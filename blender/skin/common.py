"""What the skin's parts share (#31): the corrugation's size and profile, the resampling of a line
into equal steps, the sheet's thickness, the smooth stand-ins the drawing keeps, and the cabin
windows' places.

The corrugation is real geometry (Robert, 2026-12-08): each skin is resampled densely across its
ridges and coarsely along them, and each point pushed outwards along the surface's normal by the
profile, from nothing at the trough (on today's smooth surface) to DEPTH at the crest. So the skin
only grows outwards, and the structure inside it stays clear. Each part places its ridges its own
way (fuselage.py, wing.py), from profile(). PITCH and DEPTH were confirmed in the stills (plan,
"The skin (#31)", What the build settled).

Units are metres, in the level airframe's frame (aircraft.py).
"""

import math
from collections import namedtuple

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


def length(line, closed):
    pts = line + line[:1] if closed else line
    return sum((b - a).length for a, b in zip(pts, pts[1:]))


def resample(line, closed, n):
    """line's points n equal steps apart along it: n points round a closed line, n + 1 along an
    open one from end to end."""
    pts = line + line[:1] if closed else line
    total = length(line, closed)
    out, i, start = [], 0, 0.0
    for k in range(n if closed else n + 1):
        s = total * k / n
        while i < len(pts) - 2 and start + (pts[i + 1] - pts[i]).length < s:
            start += (pts[i + 1] - pts[i]).length
            i += 1
        seg = (pts[i + 1] - pts[i]).length
        out.append(pts[i].lerp(pts[i + 1], min(max((s - start) / seg, 0.0), 1.0) if seg else 0.0))
    return out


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
