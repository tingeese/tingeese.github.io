"""The wing's and the tail's corrugated skin (#31): 'skin wing', the ailerons' (#106), 'skin
aileron_left' and 'skin aileron_right', and 'skin tailplane', 'skin fin', 'skin elevator_left',
'skin elevator_right' and 'skin rudder'.

The ridges run with the airflow (plan, "The skin (#31)"): chordwise on the wing, over both faces,
and fore and aft on the tail surfaces. So the lines across them run along the span: for each chord
share of today's loft (aircraft.CHORD_SAMPLES, the upper and lower surfaces apart, with a line
added over each spar and where the smooth leading edge ends), the line along the span of today's
smooth surface as its loft has it, straight between its sections, so the corrugated skin stays
inside its stand-in. Each line is sampled every PITCH / 8 across the span, and each point pushed
out along the surface's normal by the corrugation's profile.

The ridges are placed by position across the span, not by distance along each line: the lines'
lengths differ where the wing tapers and where its tips round off, and placed along each line the
ridges would skew across the chord. Placed by span they
run straight fore and aft, mirrored about the centreline with a trough on it; the tailplane's
line up with the elevators', and the fin's with the rudder's.

Smooth sheet, where the corrugation ramps out to the flattened ends the real sheet has:
- the leading edge, ahead of NOSE[0] of the chord on the wing and the tail's fixed surfaces,
  ramping into the corrugation by NOSE[1], on the elevators and the rudder just behind the
  hinge (HINGE), and on the ailerons their rounded nose (ROUND);
- the trailing edges (TRAIL), so the faces closing them stay inside the stand-ins;
- ahead of each aileron, the edge of the cove the wing ends in (COVE), and the cove's wall;
- within END_FLAT of a tip's outline, ramping in over END_RAMP more: the tip's end and its leading
  and trailing edges where they round off into it (within TIP_ROUND of the wing's end, TAIL_BAND of
  a tail surface's). Elsewhere the corrugation runs to the trailing edge's line.
The trailing edges and the tips are closed as the loft closes them.

The ailerons (#106) are surfaces of their own, as the elevators are, each in a notch in the wing's
trailing edge with a gap round it. The wing's Surface is the loft with the notches
(aircraft.wing_fixed_point()): where it is cut back, the lines behind the cove's edge run down the
cove's wall, so the wall is closed as a trailing edge is, and the notch is the same in the skin
and in its stand-in. The ailerons' ridges line up with the wing's, as all are placed by span.

Seams: a row of rivets over each spar (aircraft.SPARS, TAIL_SPARS), on both faces, one in each
trough, where the sheet lies on the spar's cap; and on the wing a row along each rib
(aircraft.wing_rib_xs(), #113), on both faces, in the trough nearest it, every RIVET_PITCH from
the front spar back to where the rib ends (the rear spar, ahead of an aileron, so no row crosses
the cove), with a closer row (NOSE_PITCH) round the smooth leading edge along the nose rib. The
ailerons' sheet has a row along each of their own ribs, at the same stations. The sheet's slight
dip along these lines is the metal's quilting (materials.quilting_group()), not geometry.

The wing-root fairing, 'skin wing fairing' (fairing_mesh()): ahead of the cabin roof the wing's
underside curves up to its leading edge while the flight deck's roof curves down to its rails, so
between them, from the cabin roof's end (FAIRING[0]) to the roof glazing's aft edge, the wing's
fittings on the fuselage show in an open wedge. The real aircraft closes it with a fairing of
smooth sheet (realism first: the controller's ruling for #31): here the fuselage's sides run on up
to the wing's underside, rounding at the front into a panel that leans back from the roof to just
behind the leading edge. Its edges tuck into the fuselage and the wing, and a row of rivets runs
along each, where it meets them. The drawing has a stand-in for it, as for every skin
(aircraft.build_aircraft()).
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
COVE = (aircraft.AILERON_CUT - 0.020, aircraft.AILERON_CUT - 0.006)  # the wing's likewise, ahead of an aileron's cove
ROUND = (aircraft.AILERON_NOSE, aircraft.CHORD_SAMPLES[5])  # an aileron's, as HINGE: smooth round its nose
END_FLAT = 0.05  # metres: the sheet is smooth this near a tip's end
END_RAMP = 0.05  # and the corrugation ramps in over this much more
OUTLINE_STEP = 0.002  # metres: the tips' outlines are sampled this finely
TAIL_BAND = 0.30  # metres: a tail surface's tip rounds off within this of its end, as the wing's within TIP_ROUND
RIVET_MARGIN = 0.10  # metres: no rivet nearer a line's end than this
RIVET = aircraft.SMALL_RIVET
NOSE_PITCH = 0.030  # metres: the rows along the nose ribs, round the smooth leading edge, closer than RIVET_PITCH
RIB_END = 0.92  # the chord share a whole rib ends at, as aircraft.wing_structure() builds it
SPAR_END = 0.25  # metres: the tail's spars end this short of a surface's end (aircraft.tail_structure())
# The wing-root fairing: its aft end, its front's foot on the roof and its front's head under the
# wing (y), its corners' radius in plan, and how far its edges tuck into the fuselage and the wing.
FAIRING = (1.62, 2.09, 2.03)
FAIRING_R = 0.10
FAIRING_MIDDLE = (FAIRING[0] + FAIRING[1]) / 2  # y: the middle under it, which it faces away from
FAIRING_TUCK = (0.02, 0.006)
FAIRING_STEP = aircraft.RIVET_PITCH / 3  # its points along its outline: every third has a rivet
FAIRING_RIVETS = (0.015, 0.020)  # its rows of rivets this far off the fuselage and the wing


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
    (ends), where the sheet is smooth. nose makes its leading edge smooth sheet; lead is where
    the corrugation ramps in behind its leading edge, as chord shares (NOSE with nose, else
    HINGE); spars are the chord shares its rows of rivets run along, and reach the ranges of u,
    (lo, hi), the spars run across (the structure's: aircraft.wing_structure(),
    tail_structure()). cove(u) is how far its section at u is cut back to an aileron's cove
    (aircraft.aileron_notch()), where its sheet ends smooth (COVE). ribs are the rows of rivets
    along its ribs (#113), each (u, runs): the rib at u, its row in the trough nearest it, and
    runs, each (a, b, pitch), the chord shares a row runs between, on both faces, and the
    rivets' spacing along it."""

    def __init__(self, name, stations, point, ends, band, nose=True, spars=(), reach=(), lead=None, cove=None,
                 ribs=()):
        self.name, self.stations, self.point, self.ends, self.band = name, list(stations), point, ends, band
        self.nose, self.spars, self.reach, self.ribs = nose, tuple(spars), tuple(reach), tuple(ribs)
        self.lead = lead or (NOSE if nose else HINGE)
        self.cove = cove
        self.ring = _ring(set(self.spars) | (set(NOSE) if nose else set()) | (set(COVE) if cove else set()))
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

    def at(self, u, share, surface):
        """base() at a single u: from the two sections either side of it alone."""
        st, cs = self.stations, aircraft.CHORD_SAMPLES
        i = min(max(bisect.bisect_right(st, u) - 1, 0), len(st) - 2)
        k = min(max(bisect.bisect_right(cs, share) - 1, 0), len(cs) - 2)
        t = (share - cs[k]) / (cs[k + 1] - cs[k])

        def on(x):
            return self.point(x, cs[k], surface).lerp(self.point(x, cs[k + 1], surface), t)
        return on(st[i]).lerp(on(st[i + 1]), (u - st[i]) / (st[i + 1] - st[i]))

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
        d = _ramp(share, *self.lead) * (1 - _ramp(share, *TRAIL))
        if self.cove:  # smooth at the cove's edge, and down its wall, where the shares behind it are
            d *= 1 - self.cove(u) * _ramp(share, *COVE)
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
        """A rivet in each trough over each spar, on both faces, facing out, where the spar runs
        (reach); and the rows along the ribs (ribs, #113), in the trough nearest each rib."""
        lo, hi = us[0] + RIVET_MARGIN, us[-1] - RIVET_MARGIN
        for line, row, (share, _) in zip(lines, normals, self.ring):
            if share in self.spars:
                for u, p, nv in zip(us, line, row):
                    if not any(a - 1e-6 <= u <= b + 1e-6 for a, b in self.reach):
                        continue
                    if lo <= u <= hi and abs(u / PITCH - round(u / PITCH)) < 1e-6:
                        fast.rivet(p, nv, RIVET)
        for x, runs in self.ribs:
            u = round(x / PITCH) * PITCH  # a trough, where the sheet lies on the rib's cap
            j = min(range(len(us)), key=lambda k: abs(us[k] - u))
            assert abs(us[j] - u) < 1e-6, (self.name, x)
            if not lo <= u <= hi:
                continue
            for surface in ('upper', 'lower'):
                for a, b, pitch in runs:
                    for share in self.along(u, a, b, surface, pitch):
                        fast.rivet(self.at(u, share, surface), self.normal(normals, j, share, surface), RIVET)

    def along(self, u, a, b, surface, pitch):
        """The chord shares from a to b on surface at u, both included, about pitch apart along
        the surface (round the leading edge too)."""
        steps = 200
        shares = [a + (b - a) * k / steps for k in range(steps + 1)]
        pts = [self.at(u, s, surface) for s in shares]
        dist = [0.0]
        for p, q in zip(pts, pts[1:]):
            dist.append(dist[-1] + (q - p).length)
        n = max(1, round(dist[-1] / pitch))
        out, i = [], 0
        for k in range(n + 1):
            want = dist[-1] * k / n
            while i < steps - 1 and dist[i + 1] < want:
                i += 1
            t = (want - dist[i]) / (dist[i + 1] - dist[i]) if dist[i + 1] > dist[i] else 0.0
            out.append(shares[i] + (shares[i + 1] - shares[i]) * min(max(t, 0.0), 1.0))
        return out

    def normal(self, normals, j, share, surface):
        """The outward normal at us[j], at share on surface: between those of the ring's lines
        either side of it on that surface (the leading and trailing edges' lines are the upper
        surface's, and both surfaces')."""
        lines = sorted((s, i) for i, (s, f) in enumerate(self.ring)
                       if f == surface or s in (0.0, 1.0))
        k = max(0, min(bisect.bisect_right([s for s, _ in lines], share) - 1, len(lines) - 2))
        (s0, i0), (s1, i1) = lines[k], lines[k + 1]
        t = min(max((share - s0) / (s1 - s0), 0.0), 1.0)
        return normals[i0][j].lerp(normals[i1][j], t).normalized()


def surfaces():
    """The wing's, the ailerons' and the tail's surfaces, each a Surface, in the order of
    aircraft.aileron_meshes() and tail_meshes()."""
    half = aircraft.SPAN / 2
    end = half - aircraft.TIP_ROUND  # the wing's spars end where its tips round off
    # The rows along the wing's ribs (#113): round the smooth leading edge along the nose rib,
    # closer, and from the front spar back to where the rib ends, the rear spar ahead of an
    # aileron, so that no row crosses the cove.
    front = aircraft.SPARS[0]
    ribs = [(x, [(0.0, front, NOSE_PITCH),
                 (front, aircraft.SPARS[-1] if aircraft.aileron_notch(round(x / PITCH) * PITCH) else RIB_END,
                  aircraft.RIVET_PITCH)])
            for x in aircraft.wing_rib_xs()]
    out = [Surface('wing', aircraft.wing_stations(), aircraft.wing_fixed_point, (-half, half), aircraft.TIP_ROUND,
                   spars=aircraft.SPARS, reach=[(-end, end)], cove=aircraft.aileron_notch, ribs=ribs)]
    # The ailerons (#106), each in its notch: smooth at their square ends, with no rounding to follow.
    # Their sheet is riveted along their own ribs, at the wing's rib stations, between their
    # frame's strips (aircraft.wing_structure(), AILERON_FRAME), as the wing's is (#113).
    a_lo, a_hi = aircraft.aileron_span()
    xs = aircraft.aileron_stations()
    f_front, f_back = aircraft.AILERON_FRAME
    a_ribs = [(x, [(f_front / aircraft.aileron_chord(x), 1 - f_back / aircraft.aileron_chord(x), aircraft.RIVET_PITCH)])
              for x in aircraft.wing_rib_xs() if a_lo + f_front + 0.1 < x < a_hi - f_front - 0.1]
    out.append(Surface('aileron_left', [-x for x in reversed(xs)], aircraft.aileron_point, (-a_hi, -a_lo), 0.0,
                       nose=False, lead=ROUND, ribs=[(-x, runs) for x, runs in a_ribs]))
    out.append(Surface('aileron_right', xs, aircraft.aileron_point, (a_lo, a_hi), 0.0, nose=False, lead=ROUND,
                       ribs=a_ribs))
    # The tail's spars run to SPAR_END short of a surface's end, and the fin's from above the
    # tailplane, which it sits in (aircraft.tail_structure()).
    t_lo, t_hi = aircraft.tail_span('tailplane')
    f_lo, f_hi = aircraft.tail_span('fin')
    f_lo += 0.5 * aircraft.TAIL_THICK * 1.30 + aircraft.TAIL_INSET
    for kind, control in (('tailplane', False), ('tailplane', True), ('fin', False), ('fin', True)):
        xs = aircraft.tail_stations(kind, control)
        lo, hi = xs[0], xs[-1]
        if kind == 'tailplane':  # u is x, across the span, mirrored to port

            def point(u, share, surface, control=control):
                return aircraft._mirror(aircraft.tail_point('tailplane', abs(u), share, surface, control), u)
            if not control:
                out.append(Surface('tailplane', [-x for x in reversed(xs)] + xs, point, (-hi, hi), TAIL_BAND,
                                   spars=aircraft.TAIL_SPARS,
                                   reach=[(-(t_hi - SPAR_END), -t_lo), (t_lo, t_hi - SPAR_END)]))
            else:  # an elevator each side of the rudder
                out.append(Surface('elevator_left', [-x for x in reversed(xs)], point, (-hi, -lo), TAIL_BAND,
                                   nose=False))
                out.append(Surface('elevator_right', xs, point, (lo, hi), TAIL_BAND, nose=False))
        else:  # u is the height up the fin: never mirrored

            def point(u, share, surface, control=control):
                return aircraft.tail_point('fin', u, share, surface, control)
            if not control:  # the fin's root is inside the tailplane
                out.append(Surface('fin', xs, point, (hi,), TAIL_BAND, spars=aircraft.TAIL_SPARS,
                                   reach=[(f_lo, f_hi - SPAR_END)]))
            else:  # the rudder runs below the fin's root, behind the end of the fuselage
                out.append(Surface('rudder', xs, point, (lo, hi), TAIL_BAND, nose=False))
    return out


def build(skin):
    """The wing's and the tail's skins in the outside metal, with their sheet's thickness, and
    their spars' rivets, and the wing-root fairing with its rivets. The tail and the fairing are
    the body's, built at C, and the wing and its ailerons (#106) are built at D (#108). Returns their
    objects."""
    out = []
    for surf in surfaces():
        us, lines, normals, grid = surf.build()
        me = surf.mesh(grid)
        me.name = f'skin {surf.name}'
        me.materials.append(skin.mats['skin'])
        body = surf.name not in ('wing', 'aileron_left', 'aileron_right')  # the tail's
        o = skin.add(bpy.data.objects.new(me.name, me), body)
        sheet(o)
        surf.rivets(skin.rivets(body), us, lines, normals)
        out.append(o)
    # The wing-root fairing, smooth sheet, with its rivets.
    me = fairing_mesh()
    me.name = 'skin wing fairing'
    me.materials.append(skin.mats['skin'])
    o = skin.add(bpy.data.objects.new(me.name, me), body=True)
    sheet(o)
    fairing_rivets(skin.body_fast)
    out.append(o)
    return out


def _fuselage_top(x, y):
    """The height of the fuselage's top at (x, y): its section's top (aircraft.fuselage_section()),
    across from its outer point to the middle, level beyond it; and that outer point's x."""
    pts, at = aircraft.fuselage_section(y)
    i = at['top starboard']
    half = pts[i:i + aircraft.ARCH // 2 + 1]  # outer point to the middle, x falling
    ax = abs(x)
    if ax >= half[0][0]:
        return half[0][1], half[0][0]
    for (x0, z0), (x1, z1) in zip(half, half[1:]):
        if x1 <= ax <= x0:
            return z0 + (z1 - z0) * ((ax - x0) / (x1 - x0) if x1 != x0 else 0.0), half[0][0]
    return half[-1][1], half[0][0]


def _wing_under(x, y):
    """The height of the wing's underside at (x, y), on its centre section."""
    y_le, chord, low, thick = aircraft.wing_at(x)
    return low + aircraft.wing_lower(min(max((y_le - y) / chord, 0.0), 1.0)) * thick


def _fairing_outline(y_front):
    """The fairing's outline in plan with its front at y_front, from the port side's aft end
    forward, round the port corner, across the front and back along the starboard side: (x, y)
    points about FAIRING_STEP apart, as many whatever y_front is, so the foot's and the head's
    pair off."""
    side = _fuselage_top(0.0, y_front)[1]
    r = FAIRING_R
    port = []
    n = max(1, math.ceil((FAIRING[1] - r - FAIRING[0]) / FAIRING_STEP))
    for k in range(n):
        y = FAIRING[0] + (y_front - r - FAIRING[0]) * k / n
        port.append((-_fuselage_top(0.0, y)[1], y))
    arc = max(2, math.ceil(math.pi / 2 * r / FAIRING_STEP))
    for k in range(arc + 1):
        a = math.pi / 2 * k / arc
        port.append((-(side - r) - r * math.cos(a), y_front - r + r * math.sin(a)))
    n = max(1, math.ceil(2 * (_fuselage_top(0.0, FAIRING[1])[1] - r) / FAIRING_STEP))
    front = [(-(side - r) + 2 * (side - r) * k / n, y_front) for k in range(1, n)]
    starboard = [(-x, y) for x, y in reversed(port)]
    return port + front + starboard


def fairing_mesh():
    """The wing-root fairing's smooth sheet, as a mesh facing out: between its outline's foot on
    the fuselage's top, tucked in by FAIRING_TUCK[0], and its head on the wing's underside, tucked
    up by FAIRING_TUCK[1], in straight lines up. Its rivets are fairing_rivets()."""
    foot = _fairing_outline(FAIRING[1])
    head = _fairing_outline(FAIRING[2])
    assert len(foot) == len(head)
    rows = 6
    bm = bmesh.new()
    lines = []
    for (x0, y0), (x1, y1) in zip(foot, head):
        a = Vector((x0, y0, _fuselage_top(x0, y0)[0] - FAIRING_TUCK[0]))
        b = Vector((x1, y1, _wing_under(x1, y1) + FAIRING_TUCK[1]))
        lines.append([a.lerp(b, k / rows) for k in range(rows + 1)])
    verts = [[bm.verts.new(p) for p in line] for line in lines]
    for a, b in zip(verts, verts[1:]):
        for k in range(rows):
            bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    # Facing out: away from the fuselage's middle under the wing (FAIRING_MIDDLE).
    f = bm.faces[len(bm.faces) // 2]
    c = f.calc_center_median()
    if f.normal.dot(c - Vector((0.0, FAIRING_MIDDLE, c.z))) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new('wing fairing')
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    return me


def fairing_rivets(fast):
    """The fairing's rows of rivets, every third point of its outline, FAIRING_RIVETS off the
    fuselage and the wing along its foot and its head, where it is tall enough for both."""
    foot = _fairing_outline(FAIRING[1])
    head = _fairing_outline(FAIRING[2])
    for k in range(0, len(foot), 3):
        (x0, y0), (x1, y1) = foot[k], head[k]
        z0, z1 = _fuselage_top(x0, y0)[0], _wing_under(x1, y1)
        a, b = Vector((x0, y0, z0 - FAIRING_TUCK[0])), Vector((x1, y1, z1 + FAIRING_TUCK[1]))
        up = b - a
        if z1 - z0 < 0.08:
            continue
        j = min(max(k, 1), len(foot) - 2)
        along = Vector((foot[j + 1][0] - foot[j - 1][0], foot[j + 1][1] - foot[j - 1][1], 0.0))
        facing = along.cross(up).normalized()
        if facing.dot(Vector((x0, y0 - FAIRING_MIDDLE, 0.0))) < 0:
            facing.negate()
        for t in ((FAIRING_TUCK[0] + FAIRING_RIVETS[0]) / up.length,
                  1 - (FAIRING_TUCK[1] + FAIRING_RIVETS[1]) / up.length):
            fast.rivet(a.lerp(b, t), facing, RIVET)
