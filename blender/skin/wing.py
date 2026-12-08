"""The wing's and the tail's corrugated skin (#31): 'skin wing', and 'skin tailplane', 'skin fin',
'skin elevator_left', 'skin elevator_right' and 'skin rudder'.

The ridges run with the airflow (plan, "The skin (#31)"): chordwise on the wing, over both faces,
and fore and aft on the tail surfaces. So the lines across them run along the span: for each chord
share of today's loft (aircraft.CHORD_SAMPLES, the upper and lower surfaces apart, with a line
added over each spar and where the smooth leading edge ends), the line along the span of today's
smooth surface as its loft has it, straight between its sections, so the corrugated skin stays
inside its stand-in. Each line is sampled every PITCH / 8 across the span, and each point pushed
out along the surface's normal by the corrugation's profile.

The ridges are placed by position across the span, not by distance along each line as
common.corrugate() places them: the lines' lengths differ where the wing tapers and where its tips
round off, and placed along each line the ridges would skew across the chord. Placed by span they
run straight fore and aft, mirrored about the centreline with a trough on it; the tailplane's
line up with the elevators', and the fin's with the rudder's.

Smooth sheet, where the corrugation ramps out to the flattened ends the real sheet has:
- the leading edge, ahead of NOSE[0] of the chord on the wing and the tail's fixed surfaces,
  ramping into the corrugation by NOSE[1], and on the elevators and the rudder just behind the
  hinge (HINGE);
- the trailing edges (TRAIL), so the faces closing them stay inside the stand-ins;
- within END_FLAT of a tip's outline, ramping in over END_RAMP more: the tip's end and its leading
  and trailing edges where they round off into it (within TIP_ROUND of the wing's end, TAIL_BAND of
  a tail surface's). Elsewhere the corrugation runs to the trailing edge's line.
The trailing edges and the tips are closed as the loft closes them.

Seams: a row of rivets over each spar (aircraft.SPARS, TAIL_SPARS), on both faces, one in each
trough, where the sheet lies on the spar's cap.
"""

import bisect
import math

import bmesh
import bpy
from mathutils import Vector, kdtree

import aircraft
from .common import DEPTH, PITCH, profile, sheet

STEP = PITCH / 8  # the points' spacing across the ridges
NOSE = (0.10, 0.12)  # chord shares: smooth ahead of the first, the corrugation's full depth from the second
HINGE = (0.0, 0.04)  # a control surface's likewise, behind its hinge
TRAIL = (0.97, 0.99)  # chord shares: the corrugation's full depth ahead of the first, smooth behind the second
END_FLAT = 0.05  # metres: the sheet is smooth this near a tip's end
END_RAMP = 0.05  # and the corrugation ramps in over this much more
OUTLINE_STEP = 0.002  # metres: the tips' outlines are sampled this finely
TAIL_BAND = 0.30  # metres: a tail surface's tip rounds off within this of its end, as the wing's within TIP_ROUND
RIVET_MARGIN = 0.10  # metres: no rivet nearer a line's end than this
RIVET = aircraft.SMALL_RIVET


def _ramp(v, a, b):
    """0 at or below a, 1 at or above b, smooth between."""
    t = min(max((v - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _ring(extra):
    """The lines' (share, surface) round the section in aircraft.airfoil_ring()'s order: the upper
    surface from the trailing edge forward, then the lower back, less its first and last shares
    (the upper's leading edge line is the lower's too, and the face back to the upper's trailing
    edge closes the section). extra adds shares to CHORD_SAMPLES."""
    shares = sorted(set(aircraft.CHORD_SAMPLES) | set(extra))
    return [(s, 'upper') for s in reversed(shares)] + [(s, 'lower') for s in shares[1:-1]]


def _samples(stations):
    """The positions across the span: every STEP, so every trough is one, and each section's;
    but none between two sections nearer than 2 STEP, as either side of a step in a tail
    surface's outline (aircraft.tail_stations()), which stays as sharp as the loft has it."""
    lo, hi = stations[0], stations[-1]
    us = [k * STEP for k in range(math.ceil(lo / STEP - 1e-9), math.floor(hi / STEP + 1e-9) + 1)]
    steps = [(a, b) for a, b in zip(stations, stations[1:]) if b - a < 2 * STEP]
    us = [u for u in us if not any(a < u < b for a, b in steps)]
    out = []
    for u in sorted(set(round(u, 7) for u in us + list(stations))):
        if out and u - out[-1] < 1e-4:  # nearly a repeat: keep the section's
            if any(abs(u - s) < 1e-9 for s in stations):
                out[-1] = u
            continue
        out.append(u)
    return out


def _across(line, j):
    """The direction across the ridges at line[j]: from its neighbours, or from the nearer one
    where the other is much further, across a step in the outline."""
    a = line[j] - line[j - 1] if j > 0 else None
    b = line[j + 1] - line[j] if j + 1 < len(line) else None
    if a is None or b is None:
        return b if a is None else a
    if max(a.length, b.length) > 3 * min(a.length, b.length):
        return a if a.length < b.length else b
    return a + b


class Surface:
    """One of the wing's or the tail's surfaces as today's loft has it: point(u, share, surface)
    at its sections (stations, across the span, increasing), with the positions of its tips' ends
    (ends), where the sheet is smooth. nose makes its leading edge smooth sheet; spars are the
    chord shares its rows of rivets run along."""

    def __init__(self, name, stations, point, ends, band, nose=True, spars=()):
        self.name, self.stations, self.point, self.ends, self.band = name, list(stations), point, ends, band
        self.nose, self.spars = nose, tuple(spars)
        self.ring = _ring(set(self.spars) | (set(NOSE) if nose else set()))
        self.tips = None

    def base(self, us, share, surface):
        """Today's surface along the line of share and surface, at each of us: straight between
        the sections, and between the chord samples, as the loft is."""
        st, cs = self.stations, aircraft.CHORD_SAMPLES
        if share in cs:
            at = [self.point(s, share, surface) for s in st]
        else:
            i = bisect.bisect_right(cs, share) - 1
            t = (share - cs[i]) / (cs[i + 1] - cs[i])
            at = [self.point(s, cs[i], surface).lerp(self.point(s, cs[i + 1], surface), t) for s in st]
        out = []
        for u in us:
            i = min(max(bisect.bisect_right(st, u) - 1, 0), len(st) - 2)
            out.append(at[i].lerp(at[i + 1], (u - st[i]) / (st[i + 1] - st[i])))
        return out

    def tip_outline(self, us):
        """The tips' outlines in plan, as a KD-tree of (u, y, 0) points no more than OUTLINE_STEP
        apart: each tip's end, and its leading and trailing edges within band of it, where they
        round off into it."""
        pts = []
        for e in self.ends:
            near = sorted((u for u in us if abs(u - e) <= self.band + 1e-9), key=lambda u: -abs(u - e))
            front = [Vector((u, p.y, 0)) for u, p in zip(near, self.base(near, 0.0, 'upper'))]
            back = [Vector((u, p.y, 0)) for u, p in zip(near, self.base(near, 1.0, 'upper'))]
            line = front + back[::-1]  # up the leading edge to the end, across it and back
            for a, b in zip(line, line[1:]):
                steps = max(1, math.ceil((b - a).length / OUTLINE_STEP))
                pts += [a.lerp(b, k / steps) for k in range(steps)]
            pts.append(line[-1])
        tree = kdtree.KDTree(len(pts))
        for i, p in enumerate(pts):
            tree.insert(p, i)
        tree.balance()
        return tree

    def depth(self, u, share, y):
        """The corrugation's depth at (u, share), whose point is at y, as a share of DEPTH."""
        d = _ramp(share, *(NOSE if self.nose else HINGE)) * (1 - _ramp(share, *TRAIL))
        if self.ends and min(abs(u - e) for e in self.ends) <= self.band + END_FLAT + END_RAMP:
            d *= _ramp(self.tips.find(Vector((u, y, 0)))[2], END_FLAT, END_FLAT + END_RAMP)
        return d

    def build(self):
        """The positions across the span, and for each of the ring's lines its points on today's
        surface, their outward normals and the corrugated points."""
        us = _samples(self.stations)
        self.tips = self.tip_outline(us)
        lines = [self.base(us, s, f) for s, f in self.ring]
        n, m = len(lines), len(us)
        # Turn the ring round if the normals as built, across x along, would face in.
        k = m // 2
        up = min((i for i, r in enumerate(self.ring) if r[1] == 'upper'), key=lambda i: abs(self.ring[i][0] - 0.5))
        low = min((i for i, r in enumerate(self.ring) if r[1] == 'lower'), key=lambda i: abs(self.ring[i][0] - 0.5))
        outward = lines[up][k] - lines[low][k]
        if (lines[up][k + 1] - lines[up][k - 1]).cross(lines[(up + 1) % n][k] - lines[up - 1][k]).dot(outward) < 0:
            self.ring.reverse()
            lines.reverse()
        normals = []
        for i, line in enumerate(lines):
            before, after = lines[i - 1], lines[(i + 1) % n]
            row = []
            for j in range(m):
                nv = _across(line, j).cross(after[j] - before[j])
                row.append(nv.normalized() if nv.length > 0 else Vector((0, 0, 1)))
            normals.append(row)
        grid = [[p + nv * (DEPTH * self.depth(u, share, p.y) * profile(u / PITCH)) for u, p, nv in zip(us, line, row)]
                for (share, _), line, row in zip(self.ring, lines, normals)]
        return us, lines, normals, grid

    def mesh(self, grid):
        """The mesh of the grid, closed round the section and at both ends, facing out."""
        bm = bmesh.new()
        verts = [[bm.verts.new(p) for p in line] for line in grid]
        n, m = len(verts), len(verts[0])
        for i in range(n):
            a, b = verts[i], verts[(i + 1) % n]
            for j in range(m - 1):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        # The faces face as build()'s normals, across x along, which face out; the ends' faces
        # go round the same way as their neighbours.
        bm.faces.new([line[0] for line in verts])
        bm.faces.new([line[-1] for line in reversed(verts)])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        return me

    def rivets(self, fast, us, lines, normals):
        """A rivet in each trough over each spar, on both faces, facing out."""
        lo, hi = us[0] + RIVET_MARGIN, us[-1] - RIVET_MARGIN
        for line, row, (share, _) in zip(lines, normals, self.ring):
            if share in self.spars:
                for u, p, nv in zip(us, line, row):
                    if lo <= u <= hi and abs(u / PITCH - round(u / PITCH)) < 1e-6:
                        fast.rivet(p, nv, RIVET)


def surfaces():
    """The wing's and the tail's surfaces, each a Surface, in the order of aircraft.tail_meshes()."""
    half = aircraft.SPAN / 2
    out = [Surface('wing', aircraft.wing_stations(), aircraft.wing_point, (-half, half), aircraft.TIP_ROUND,
                   spars=aircraft.SPARS)]
    for kind, control in (('tailplane', False), ('tailplane', True), ('fin', False), ('fin', True)):
        xs = aircraft.tail_stations(kind, control)
        lo, hi = xs[0], xs[-1]
        if kind == 'tailplane':  # u is x, across the span, mirrored to port

            def point(u, share, surface, control=control):
                return aircraft._mirror(aircraft.tail_point('tailplane', abs(u), share, surface, control), u)
            if not control:
                out.append(Surface('tailplane', [-x for x in reversed(xs)] + xs, point, (-hi, hi), TAIL_BAND,
                                   spars=aircraft.TAIL_SPARS))
            else:  # an elevator each side of the rudder
                out.append(Surface('elevator_left', [-x for x in reversed(xs)], point, (-hi, -lo), TAIL_BAND,
                                   nose=False))
                out.append(Surface('elevator_right', xs, point, (lo, hi), TAIL_BAND, nose=False))
        else:  # u is the height up the fin: never mirrored

            def point(u, share, surface, control=control):
                return aircraft.tail_point('fin', u, share, surface, control)
            if not control:  # the fin's root is inside the tailplane
                out.append(Surface('fin', xs, point, (hi,), TAIL_BAND, spars=aircraft.TAIL_SPARS))
            else:  # the rudder runs below the fin's root, behind the end of the fuselage
                out.append(Surface('rudder', xs, point, (lo, hi), TAIL_BAND, nose=False))
    return out


def build(skin):
    """The wing's and the tail's skins in the outside metal, with their sheet's thickness, and
    their spars' rivets. Returns their objects."""
    out = []
    for surf in surfaces():
        us, lines, normals, grid = surf.build()
        me = surf.mesh(grid)
        me.name = f'skin {surf.name}'
        me.materials.append(skin.mats['skin'])
        o = skin.add(bpy.data.objects.new(me.name, me))
        sheet(o)
        surf.rivets(skin.fast, us, lines, normals)
        out.append(o)
    return out
