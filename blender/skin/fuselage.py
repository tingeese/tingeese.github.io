"""The fuselage's skin (#31): aft of the bulkhead behind the flight deck, 'skin fuselage', and
forward of it the flight deck's finished skin (forward_mesh()), which aircraft.flight_deck_skin()
finishes with its bulkheads and fades in on the systems' schedule (#30); and the cabin door's
outside, 'skin cabin door', with its hinges and handle, 'skin cabin door fittings'.

Both pieces are today's skin (aircraft.fuselage_grid()'s rings, nose to tail) laid as sheets, the
way the real one was built, each corrugated with ridges running nose to tail (plan, "The skin
(#31)"):

- The sides, from the floor's corner up to the top of the side, the floor's chamfer included, are
  one sheet each. Their ridges are level, PITCH apart, set so that in the cabin, where the section
  is constant, the floor's corner and the top of the side both fall in a trough. Where the
  fuselage narrows, nose and tail, the ridges run on level and the sheet's edge cuts across them,
  as a real sheet is trimmed; there the corrugation flattens towards the edge over FLAT, where its
  phase does not meet it in a trough. The sides are built flat, as (y, z) on the wall, cut there
  with clean edges (the cabin windows, the door, the flight deck's side windows), and then put on
  the skin's surface: each point on the loft between its rings, pushed out along its normal.
  (Claude's call: the photographs show the side's ridges level along the cabin; how they meet the
  floor's line where it rises at the nose and tail is settled in the stills.)
- The belly, between the floor's corners, and the top behind the wing are a sheet each, resampled
  round each ring with a whole number of ridges (set from the cabin's
  section), which close up where the fuselage narrows; there their depth closes up with them.
- Forward of the bulkhead (the flight deck) only the sides below the windows, the walls beside and
  below the windscreen and the belly are corrugated. The nose deck, the windscreen's surround
  (WINDSCREEN_CLEAR of its foot) and the roof are smooth, as the photographs show, and the
  corrugation ends there, at the nose and at the tail in the flattened ends of the real sheet.
- The skin starts at the firewall, on the foremost frame (#32): ahead of it the nose is an open
  engine bay (engines/nose.py), so the skin is open there, its end riveted to the frame (END_RIVETS).

The cabin windows' openings are exactly common.cabin_windows()' rectangles, with the corrugation
running on to their edges (no flattening round them). The heavy frames carry lap seams: a ring of
rivets on every trough at each, and rows along the floor's corners and the top of the sides, in
skin.body_fast (the body's, built at C, #108); the flight deck's sheet's in skin.deck_fast, which go with the flight deck's fasteners
and fade in with its sheet over the push in.
"""

import bisect
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from aircraft import lerp, smooth
from .common import DEPTH, PITCH, cabin_windows, length, profile, resample, sheet

FLAT = 0.05  # metres over which the corrugation ramps from smooth to its full depth: its flattened ends
WINDSCREEN_CLEAR = 0.06  # the skin round the windscreen is smooth this near its glazing
MISALIGNED = 0.1  # a sheet's edge this far (in ridges) from a trough or more is flattened fully
DOOR_GAP = 0.003  # between the door's skin and the side's
CORNER_ARC = 6  # segments in a cabin window's rounded corner
DOOR_ARC = 12  # in each of the door's round ends, as its frame has (aircraft.door_frame())
SEAM_PITCH = aircraft.RIVET_PITCH  # the rivets along the seams at the floor's corners and the top of the sides
SIDE_LINES = ('floor', 'bottom', 'sill', 'head', 'top')  # a side's named points, from the floor's corner up
ON_LINE = 1e-5  # metres: a point this near a line is on it (bmesh keeps single-precision points)
LAP = 0.015  # metres: the row of rivets where the cabin's sheets lap over the flight deck's, aft of its edge
DEGENERATE = 1e-4  # metres: edges shorter than this are slivers left by the cuts, and go
END_RIVETS = 0.012  # metres: the ring of rivets aft of the skin's open end at the nose, over the firewall's frame (#32)
CREASE = math.radians(45)  # faces meeting at more than this shade as a bend: the corrugation's are under 40


def _cabin():
    """The sides' ridges, set from the cabin's section: the top of the side and the floor's corner
    (z), the ridges' pitch between them and the rows of points across them (8 to a ridge)."""
    pts, at = aircraft.fuselage_section(0.0)
    top, floor = pts[at['top starboard']][1], pts[at['floor starboard']][1]
    pitch = (top - floor) / round((top - floor) / PITCH)
    return top, pitch, pitch / 8


Z_TOP, SIDE_PITCH, ROW = _cabin()
TAIL_FRONT = aircraft.TAIL_OUTLINES[('tailplane', False)][0][0][1]  # the tailplane's leading edge, y


def _phase(z):
    """The sides' corrugation's phase at height z, in ridges: whole at the troughs."""
    return (Z_TOP - z) / SIDE_PITCH


def _off(phase):
    """How far phase is from a whole ridge, 0 to 0.5."""
    return abs(phase - round(phase))


class _Piece:
    """The rings of one piece of the skin, 'forward' or 'aft' of the bulkhead behind the flight
    deck, nose to tail: ys (descending), rings (points) and ats (their named points)."""

    def __init__(self, part):
        from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from aircraft
        ys, rings, ats = aircraft.fuselage_grid()
        cut = ys.index(BULKHEAD_Y)
        keep = slice(0, cut + 1) if part == 'forward' else slice(cut, None)
        self.part = part
        self.ys, self.rings, self.ats = ys[keep], rings[keep], ats[keep]
        self._neg = [-y for y in self.ys]

    def interval(self, y):
        """The ring interval i (between rings i and i + 1) holding y, and y's share t across it."""
        ys = self.ys
        i = min(max(bisect.bisect_right(self._neg, -y) - 1, 0), len(ys) - 2)
        return i, min(max((ys[i] - y) / (ys[i] - ys[i + 1]), 0.0), 1.0)

    def ends(self, y):
        """The corrugation's flattened end at the nose (forward) or the tail (aft): 0 at the end."""
        if self.part == 'forward':
            return smooth((self.ys[0] - y) / FLAT)
        return smooth((y - self.ys[-1]) / FLAT)


def _convex_inside(poly, p):
    """Whether the point p, (y, z), is inside the convex polygon poly, anticlockwise."""
    n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]
        if (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) <= 0:
            return False
    return True


def _rounded_rect(y0, y1, z0, z1, r):
    """A rectangle's outline with rounded corners, (y, z) points anticlockwise."""
    if r <= 0:
        return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    out = []
    for (cy, cz), start in (((y1 - r, z0 + r), 270), ((y1 - r, z1 - r), 0), ((y0 + r, z1 - r), 90),
                            ((y0 + r, z0 + r), 180)):
        for k in range(CORNER_ARC + 1):
            a = math.radians(start + 90 * k / CORNER_ARC)
            out.append((cy + r * math.cos(a), cz + r * math.sin(a)))
    return out


def door_outline(gap=0.0):
    """The cabin door's outline on the starboard side, (y, z) anticlockwise: straight sides and
    round ends (aircraft.door_shape()), set in by gap."""
    yc, r, z0, z1, _ = aircraft.door_shape(0.0)
    r -= gap
    out = [(yc + r * math.cos(a), z1 + r * math.sin(a)) for a in (math.pi * k / DOOR_ARC for k in range(DOOR_ARC + 1))]
    out += [(yc + r * math.cos(a), z0 + r * math.sin(a))
            for a in (math.pi + math.pi * k / DOOR_ARC for k in range(DOOR_ARC + 1))]
    return out


def _bbox(poly, pad=0.0):
    ys, zs = [p[0] for p in poly], [p[1] for p in poly]
    return min(ys) - pad, max(ys) + pad, min(zs) - pad, max(zs) + pad


def _face_bbox(f):
    ys, zs = [v.co.x for v in f.verts], [v.co.y for v in f.verts]
    return min(ys), max(ys), min(zs), max(zs)


def _overlaps(a, b):
    return a[0] <= b[1] and b[0] <= a[1] and a[2] <= b[3] and b[2] <= a[3]


def _cut(bm, faces, a, b):
    """Cuts faces, in the flat (y, z) sheet, along the line through a and b, (y, z). Returns the
    faces they become."""
    no = Vector((a[1] - b[1], b[0] - a[0], 0.0))
    if no.length < 1e-12 or not faces:
        return faces
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    r = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=Vector((a[0], a[1], 0.0)),
                               plane_no=no.normalized())
    return [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]


class _Side:
    """One side's sheet (sign -1 port, 1 starboard) of a piece, from the floor's corner up to the
    top of the side: for the flight deck's rings ahead of the corner posts, up to the head of the
    wall, where the nose deck and the windscreen's surround begin. Built flat as (y, z), with the
    openings in holes (groups of anticlockwise outlines that are cut together: the door's with its
    skin's), and then put on the skin (at())."""

    def __init__(self, piece, sign, holes=()):
        self.piece, self.sign, self.holes = piece, sign, [list(g) for g in holes]
        name = 'starboard' if sign > 0 else 'port'
        self.lines = []
        for y, ring, at in zip(piece.ys, piece.rings, piece.ats):
            top = 'head' if y > aircraft.POSTS[1] + 1e-6 else 'top'
            self.lines.append([ring[at[f'{top if n == "top" else n} {name}']] for n in SIDE_LINES])
        for line in self.lines:
            assert all(a.z <= b.z + 1e-9 for a, b in zip(line, line[1:])), line

    def line_z(self, y, k):
        """The height of the side's named line k (SIDE_LINES) at y."""
        i, t = self.piece.interval(y)
        return lerp(self.lines[i][k].z, self.lines[i + 1][k].z, t)

    def point(self, y, z):
        """The point of the smooth skin (the loft between its rings) on this side at (y, z)."""
        i, t = self.piece.interval(y)
        a, b = self.lines[i], self.lines[i + 1]
        zs = [lerp(p.z, q.z, t) for p, q in zip(a, b)]
        z = min(max(z, zs[0]), zs[-1])
        segs = [k for k in range(4) if zs[k + 1] - zs[k] > 1e-12]
        k = next((k for k in segs if z <= zs[k + 1]), segs[-1])
        s = (z - zs[k]) / (zs[k + 1] - zs[k])
        return a[k].lerp(a[k + 1], s).lerp(b[k].lerp(b[k + 1], s), t)

    def normal(self, y, z):
        """The smooth skin's outward normal at (y, z): across a crease (the chamfer's), the mean."""
        lo, hi = self.piece.ys[-1], self.piece.ys[0]
        across = self.point(y, z + 0.002) - self.point(y, z - 0.002)
        along = self.point(min(y + 0.03, hi), z) - self.point(max(y - 0.03, lo), z)
        n = across.cross(along)
        return (n if n.x * self.sign > 0 else -n).normalized()

    def depth(self, y, z):
        """The corrugation's depth at (y, z), as a share of DEPTH: flattened towards an edge it
        does not meet in a trough, round the windscreen, above the side windows and at the ends."""
        f = self.piece.ends(y)
        for k, up in ((0, 1), (4, -1)):  # the floor's corner, the top of the side
            zl = self.line_z(y, k)
            m = min(1.0, _off(_phase(zl)) / MISALIGNED)
            f *= 1 - m * (1 - smooth(up * (z - zl) / FLAT))
        if y > aircraft.POSTS[0]:  # beside and ahead of the windscreen: the top is its surround
            f *= smooth((self.line_z(y, 4) - z - WINDSCREEN_CLEAR) / FLAT)
        # Over the side windows' head (the strip up to the roof's rail), smooth.
        f *= 1 - (smooth((z - aircraft.SIDE_WINDOW[2] + FLAT) / FLAT)
                  * smooth((y - aircraft.SIDE_WINDOW[0] + FLAT) / FLAT))
        # And over the corner posts, from the side windows' sill up, as NC8407's are (#76): the
        # ridges ran on across them to the windscreen's edge, which showed as a wavy post.
        f *= 1 - (smooth((z - aircraft.SIDE_WINDOW[1] + FLAT) / FLAT)
                  * smooth((y - aircraft.POSTS[0] + FLAT) / FLAT))
        return f

    def on_edge(self, y, z):
        """Whether (y, z) is on the floor's corner or the top of the side, where the sheet meets
        its neighbours."""
        return abs(z - self.line_z(y, 0)) < ON_LINE or abs(z - self.line_z(y, 4)) < ON_LINE

    def at(self, y, z):
        """The corrugated skin's point at (y, z)."""
        p = self.point(y, z)
        if self.on_edge(y, z):
            return p
        d = DEPTH * profile(_phase(z)) * self.depth(y, z)
        return p + self.normal(y, z) * d if d > 0 else p

    def opening(self, y, z):
        """Whether (y, z) is in one of the side's openings."""
        return any(_convex_inside(group[0], (y, z)) for group in self.holes)

    def build(self):
        """The flat sheet: a bmesh in (y, z, 0), cut to the side's outline and its openings; and
        the faces of the holes' second outlines (the door's skin), in a list."""
        bm = bmesh.new()
        ys, lines = self.piece.ys, self.lines
        verts = {}

        def vert(i, k):
            if (i, k) not in verts:
                verts[i, k] = bm.verts.new((ys[i], Z_TOP - k * ROW, 0.0))
            return verts[i, k]
        cols = []
        for i in range(len(ys) - 1):  # every column's grid first, so the cuts split shared edges
            a, b = lines[i], lines[i + 1]
            k0 = math.floor((Z_TOP - max(a[4].z, b[4].z)) / ROW + 1e-9)
            k1 = math.ceil((Z_TOP - min(a[0].z, b[0].z)) / ROW - 1e-9)
            cols.append([bm.faces.new((vert(i, k), vert(i + 1, k), vert(i + 1, k + 1), vert(i, k + 1)))
                         for k in range(k0, k1)])
        dead = []
        for i in range(len(ys) - 1):
            a, b = lines[i], lines[i + 1]
            faces = cols[i]
            for k in range(len(SIDE_LINES)):
                faces = _cut(bm, faces, (ys[i], a[k].z), (ys[i + 1], b[k].z))
            keep = []
            for f in faces:
                c = f.calc_center_median()
                t = (ys[i] - c.x) / (ys[i] - ys[i + 1])
                inside = lerp(a[0].z, b[0].z, t) < c.y < lerp(a[4].z, b[4].z, t)
                (keep if inside else dead).append(f)
            cols[i] = keep
        bmesh.ops.delete(bm, geom=dead, context='FACES')
        door = []
        for group in self.holes:
            box = _bbox(group[0], 0.01)
            cand = [f for i, faces in enumerate(cols) if ys[i + 1] <= box[1] and ys[i] >= box[0]
                    for f in faces if f.is_valid and _overlaps(_face_bbox(f), box)]
            for poly in group:
                for k in range(len(poly)):
                    p, q = poly[k], poly[(k + 1) % len(poly)]
                    seg = _bbox((p, q), 1e-5)
                    hit = [f for f in cand if _overlaps(_face_bbox(f), seg)]
                    if hit:
                        out = _cut(bm, hit, p, q)
                        gone = set(hit)
                        cand = [f for f in cand if f not in gone] + out
            gone = []
            for f in cand:
                c = f.calc_center_median()
                c = (c.x, c.y)
                if _convex_inside(group[0], c):
                    (door if len(group) > 1 and _convex_inside(group[1], c) else gone).append(f)
            bmesh.ops.delete(bm, geom=gone, context='FACES')
        return bm, door


def _add_flat(bm, flat, side, faces, seams=None):
    """Adds the flat sheet's faces (all of them, or those in faces) to bm, each point put on the
    corrugated skin (side.at()). With seams, records there the points along the floor's corner and
    the top of the side between rings, which the neighbouring sheets take into their faces:
    {(sign, 'floor' or 'top', interval): [(y, point)]}."""
    ys = side.piece.ys
    made = {}
    for f in (flat.faces if faces is None else faces):
        loop = []
        for v in f.verts:
            if v not in made:
                y, z = v.co.x, v.co.y
                p = side.at(y, z)
                made[v] = bm.verts.new(p)
                if seams is not None and min(abs(y - r) for r in ys) > ON_LINE:
                    i, _ = side.piece.interval(y)
                    for k, edge in ((0, 'floor'), (4, 'top')):
                        if abs(z - side.line_z(y, k)) < ON_LINE:
                            seams.setdefault((side.sign, edge, i), []).append((y, p))
            loop.append(made[v])
        bm.faces.new(loop)


def _mids(seams, key, ascending):
    """The points recorded along a seam in one ring interval, in order of y."""
    return [p for _, p in sorted(seams.get(key, ()), key=lambda e: e[0], reverse=not ascending)]


class _Panel:
    """A sheet resampled round each ring between named points (the belly, or the top behind the
    wing), with a whole number of ridges: lines[i][k], its points on ring i (k = 0 to n), smooth,
    and normals[i][k], outward."""

    def __init__(self, piece, names, ridges):
        self.piece, self.ridges, self.n = piece, ridges, 8 * ridges
        self.lines, self.normals, self.lengths = [], [], []
        for ring, at in zip(piece.rings, piece.ats):
            line = [ring[at[a]] if isinstance(a, str) else ring[a] for a in names(at)]
            self.lengths.append(length(line, False))
            self.lines.append(resample(line, False, self.n))
        for i, line in enumerate(self.lines):
            before, after = self.lines[max(i - 1, 0)], self.lines[min(i + 1, len(self.lines) - 1)]
            centre = sum(piece.rings[i], Vector()) / len(piece.rings[i])
            row = []
            for k, p in enumerate(line):
                across = line[min(k + 1, self.n)] - line[max(k - 1, 0)]
                nrm = across.cross(after[k] - before[k])
                if nrm.length < 1e-12:
                    nrm = p - centre
                nrm.normalize()
                row.append(nrm if nrm.dot(p - centre) > 0 else -nrm)
            self.normals.append(row)

    def at(self, i, k, depth):
        """The corrugated point k on ring i: its depth closes up with its pitch where the ring is
        short, and is depth(point) as a share."""
        p = self.lines[i][k]
        pitch = self.lengths[i] / self.ridges
        d = DEPTH * profile(self.ridges * k / self.n) * min(1.0, pitch / PITCH) * depth(p)
        return p + self.normals[i][k] * d

    def troughs(self, y):
        """The troughs' points and normals at y, between rings, but those at the sheet's edges
        (k = 0 and k = n), where the side's ring and the seams' rows have rivets already."""
        i, t = self.piece.interval(y)
        for k in range(8, self.n, 8):
            yield (self.lines[i][k].lerp(self.lines[i + 1][k], t),
                   self.normals[i][k].lerp(self.normals[i + 1][k], t).normalized())

    def add(self, bm, depth, closed, seams, first, last):
        """Adds the sheet's faces to bm, but between rings where closed(i) is False; first and last
        name the side seams (sign, edge) at its ends (k = 0 and k = n), whose points between rings
        go into its end faces."""
        pts = {}

        def vert(i, k):
            if (i, k) not in pts:
                pts[i, k] = bm.verts.new(self.at(i, k, depth))
            return pts[i, k]
        for i in range(len(self.lines) - 1):
            if not closed(i):
                continue
            for k in range(self.n):
                loop = [vert(i, k), vert(i, k + 1)]
                if k + 1 == self.n:
                    loop += [bm.verts.new(p) for p in _mids(seams, (*last, i), ascending=False)]
                loop += [vert(i + 1, k + 1), vert(i + 1, k)]
                if k == 0:
                    loop += [bm.verts.new(p) for p in _mids(seams, (*first, i), ascending=True)]
                bm.faces.new(loop)


def _upper(bm, piece, seams):
    """The flight deck's skin above its sides, smooth, as today's: the nose deck, the windscreen's
    surround and the roof, open where aircraft.skin_open() says, at the rings' own resolution."""
    ys, rings, ats = piece.ys, piece.rings, piece.ats
    n = len(rings[0])
    pts = {}

    def vert(i, j):
        j %= n
        if (i, j) not in pts:
            pts[i, j] = bm.verts.new(rings[i][j])
        return pts[i, j]
    for i in range(len(ys) - 1):
        at = ats[i]
        head = ys[i] > aircraft.POSTS[1] + 1e-6  # the sides end at the head of the wall
        top0, top1 = at['arch']
        js = list(range(top0, top1))
        starboard, port = top0, top1 - 1  # the faces against the sides' tops
        if head:
            js = [at['head starboard']] + js + [top1]
            starboard, port = at['head starboard'], top1
        ym = (ys[i] + ys[i + 1]) / 2
        for j in js:
            if aircraft.skin_open(j, ym, at):
                continue
            loop = [vert(i, j), vert(i, j + 1)]
            if j == port:
                loop += [bm.verts.new(p) for p in _mids(seams, (-1, 'top', i), ascending=False)]
            loop += [vert(i + 1, j + 1), vert(i + 1, j)]
            if j == starboard:
                loop += [bm.verts.new(p) for p in _mids(seams, (1, 'top', i), ascending=True)]
            bm.faces.new(loop)
    # The roof, skinned, with the canopy's windows cut through it (#76, aircraft.roof_panes()).
    points, roof, _ = aircraft.roof_panes()
    vs = [bm.verts.new(p) for p in points]
    for tri in roof:
        bm.faces.new([vs[k] for k in tri])


def _cap(bm, y):
    """Closes the end of the skin at y with a face, round its open edge there."""
    edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.y - y) < ON_LINE for v in e.verts)]
    if not edges:
        return
    nxt = {}
    for e in edges:
        a, b = e.verts
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    start = edges[0].verts[0]
    loop, prev, cur = [start], None, start
    while True:
        step = [v for v in nxt[cur] if v is not prev]
        if not step or step[0] is start:
            break
        prev, cur = cur, step[0]
        loop.append(cur)
    if len(loop) >= 3:
        bm.faces.new(loop)


def _clean(bm):
    """Merges the sheets' shared points and faces bm's faces outwards, from the fuselage's middle,
    consistently."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=ON_LINE)
    bmesh.ops.dissolve_degenerate(bm, dist=DEGENERATE, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    score = 0.0
    for f in bm.faces:
        if abs(f.normal.x) > 0.8:
            score += f.calc_area() * (1 if f.normal.x * f.calc_center_median().x > 0 else -1)
    if score < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)


def shade(bm):
    """Shades bm smooth but for edges where the sheet bends sharply (CREASE), such as the nose
    deck's fold into the windscreen's surround and a bulkhead's edge, which shade as a bend in the
    sheet does and do not darken the faces either side, and but for the sheet's own edges."""
    bm.normal_update()
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > CREASE:
            e.smooth = False
        elif len(e.link_faces) == 1:
            # A sheet's edge: its sheet's rim (the SOLIDIFY's) would otherwise round the shading
            # off over the last row of faces, as at the bulkhead's seam, which read as a step.
            e.smooth = False


def _mesh(bm, name):
    """bm as a mesh, shaded (shade())."""
    shade(bm)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _belly_names(at):
    return ['floor port', 'floor starboard']


def _top_names(at):
    return list(range(at['top starboard'], at['top port'] + 1))


def _ridges(piece, names):
    """A sheet's ridges: the belly's from the cabin's floor, the top's from its longest ring."""
    if names is _belly_names:
        pts, at = aircraft.fuselage_section(0.0)
        longest = abs(pts[at['floor starboard']][0] - pts[at['floor port']][0])
    else:
        longest = max(length([ring[a] for a in names(at)], False) for ring, at in zip(piece.rings, piece.ats))
    return max(1, round(longest / PITCH))


def _skin(part):
    """The corrugated skin of the piece part ('forward' or 'aft'): the piece, its bmesh, its sides,
    its sheets resampled round the rings (belly, top), and for the aft piece the door's flat skin
    (the starboard side's flat bmesh, the side and the door's faces)."""
    piece = _Piece(part)
    holes = {-1: [], 1: []}
    if part == 'aft':
        for w in cabin_windows():
            holes[w.side].append([_rounded_rect(w.y0, w.y1, w.z0, w.z1, w.r)])
        holes[1].append([door_outline(), door_outline(DOOR_GAP)])
    else:
        sw = aircraft.SIDE_WINDOW
        for s in (-1, 1):
            holes[s].append([_rounded_rect(sw[0], aircraft.POSTS[0], sw[1], sw[2], 0.0)])
    bm = bmesh.new()
    seams = {}
    sides, door = [], None
    for s in (-1, 1):
        side = _Side(piece, s, holes[s])
        flat, door_faces = side.build()
        skip = set(door_faces)
        _add_flat(bm, flat, side, [f for f in flat.faces if f not in skip], seams)
        if door_faces:
            door = (flat, side, door_faces)
        else:
            flat.free()
        sides.append(side)
    belly = _Panel(piece, _belly_names, _ridges(piece, _belly_names))
    belly.add(bm, lambda p: piece.ends(p.y), lambda i: True, seams, (-1, 'floor'), (1, 'floor'))
    panels = [belly]
    if part == 'aft':
        top = _Panel(piece, _top_names, _ridges(piece, _top_names))
        ro = aircraft.ROOF_OPEN

        def top_depth(p):  # hidden under the tailplane, where the decking runs into it
            return piece.ends(p.y) * smooth((p.y - TAIL_FRONT) / FLAT)

        def roofed(i):
            return not ro[0] < (piece.ys[i] + piece.ys[i + 1]) / 2 < ro[1]
        top.add(bm, top_depth, roofed, seams, (1, 'top'), (-1, 'top'))
        panels.append(top)
    else:
        _upper(bm, piece, seams)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=ON_LINE)
    if part == 'aft':  # the tail's end is closed; the nose's is open, on the firewall (#32)
        _cap(bm, piece.ys[-1])
    _clean(bm)
    return piece, bm, sides, panels, door


def _rivets(fast, piece, sides, panels, inside=0.0):
    """The seams' rivets: a ring on every trough at each heavy frame, and at the bulkhead behind
    the flight deck, where the cabin's sheets lap over the flight deck's (LAP aft of their edge,
    which stands out from the flight deck's sheet by its INSIDE_DRAWN, as a lap's does); and rows
    along the floor's corners and the top of the sides where the top's sheet meets them; and on the
    flight deck's sheet a ring round its open end at the nose, END_RIVETS aft of it, on the
    firewall's frame (#32); each inside by inside."""
    size = aircraft.SMALL_RIVET
    lo, hi = piece.ys[-1] + 0.02, piece.ys[0] - 0.02
    ro = aircraft.ROOF_OPEN

    def put(p, n):
        fast.rivet(p - n * inside, n, size)
    seams = [y for y in aircraft.frame_ys() if lo < y < hi]
    if piece.part == 'aft':  # the cabin's sheets lap over the flight deck's at its bulkhead
        from flight_deck.layout import BULKHEAD_Y
        seams.append(BULKHEAD_Y - LAP)
    for y in seams:
        for side in sides:
            zl, zh = side.line_z(y, 0), side.line_z(y, 4)
            for m in range(math.ceil(_phase(zh) - 1e-9), math.floor(_phase(zl) + 1e-9) + 1):
                z = Z_TOP - m * SIDE_PITCH
                if not side.opening(y, z) and (piece.part == 'aft' or side.depth(y, z) > 0):
                    put(side.point(y, z), side.normal(y, z))
        for k, panel in enumerate(panels):
            if k == 1 and not TAIL_FRONT < y <= ro[0]:
                continue  # the top's sheet: open under the wing, hidden under the tailplane
            for p, n in panel.troughs(y):
                put(p, n)
    if piece.part == 'forward':  # the open end at the nose, on the firewall's frame (#32)
        y = piece.ys[0] - END_RIVETS
        for side in sides:  # on every trough, flattened or not
            zl, zh = side.line_z(y, 0), side.line_z(y, 4)
            for m in range(math.ceil(_phase(zh) - 1e-9), math.floor(_phase(zl) + 1e-9) + 1):
                z = Z_TOP - m * SIDE_PITCH
                put(side.point(y, z), side.normal(y, z))
        for p, n in panels[0].troughs(y):  # the belly
            put(p, n)
        for p, n in _deck_end(piece, y):
            put(p, n)
    steps = int((hi - lo) / SEAM_PITCH)
    for side in sides:
        for s in range(steps + 1):
            y = hi - s * SEAM_PITCH
            z = side.line_z(y, 0)
            put(side.point(y, z), side.normal(y, z))
            if piece.part == 'aft' and TAIL_FRONT < y < ro[0]:
                z = side.line_z(y, 4)
                put(side.point(y, z), side.normal(y, z))


def _deck_end(piece, y):
    """Points along the nose deck at y, from one side's head over to the other's, SEAM_PITCH or so
    apart (but the heads, on the sides' lines), with their outward normals."""
    i, t = piece.interval(y)
    at, a, b = piece.ats[i], piece.rings[i], piece.rings[i + 1]
    line = [a[j].lerp(b[j], t) for j in range(at['head starboard'], at['head port'] + 1)]
    line = [p for k, p in enumerate(line) if k == 0 or (p - line[k - 1]).length > 1e-6]
    centre = sum(a, Vector()) / len(a)
    n = max(2, round(length(line, False) / SEAM_PITCH))
    pts = resample(line, False, n)
    for k in range(1, n):
        nrm = (pts[k + 1] - pts[k - 1]).cross(Vector((0, 1, 0))).normalized()
        yield pts[k], (nrm if nrm.dot(pts[k] - centre) > 0 else -nrm)


def _box(bm, centre, normal, along, size):
    """A box size (along, across, out) on the skin at centre, lying on it: its depth out along
    normal, its length along `along`."""
    u = (along - normal * along.dot(normal)).normalized()
    v = normal.cross(u)
    turn = Matrix((u, v, normal)).transposed()
    for vert in bmesh.ops.create_cube(bm, size=1.0)['verts']:
        c = vert.co.copy()
        vert.co = centre + turn @ Vector((c.x * size[0], c.y * size[1], c.z * size[2]))


def _door_fittings(side):
    """The door's two hinge plates, across the gap on its forward edge, and its handle, near its
    aft edge: plates lying on the ridges' crests, inside the drawing's stand-in."""
    yc, r, z0, z1, _ = aircraft.door_shape(0.0)
    bm = bmesh.new()
    y = yc + r - DOOR_GAP / 2
    for z in (z0 + 0.06, z1 - 0.06):
        n = side.normal(y, z)
        _box(bm, side.point(y, z) + n * (DEPTH + 0.00075), n, Vector((0, 1, 0)), (0.09, 0.05, 0.0015))
    y, z = yc - r + 0.07, (z0 + z1) / 2
    n = side.normal(y, z)
    base = side.point(y, z) + n * DEPTH
    _box(bm, base + n * 0.0006, n, Vector((0, 0, 1)), (0.11, 0.035, 0.0012))  # the escutcheon
    _box(bm, base + n * (0.0012 + 0.00075), n, Vector((0, 0, 1)), (0.085, 0.014, 0.0015))  # the grip
    me = bpy.data.meshes.new('skin cabin door fittings')
    bm.to_mesh(me)
    bm.free()
    return me


def build(skin):
    """The fuselage's skin aft of the flight deck's bulkhead, 'skin fuselage', in the outside metal,
    with the cabin windows' openings and the door's cut out; the door's skin, 'skin cabin door', and
    its hinges and handle, 'skin cabin door fittings'; and the seams' rivets, in skin.body_fast:
    all of them the body, built at C (#108). Forward
    of the bulkhead the skin is the flight deck's (forward_mesh()), whose rivets go in a Fasteners of
    their own, skin.deck_fast (deck_rivets()), for the flight deck's fasteners. Returns the objects."""
    piece, bm, sides, panels, door = _skin('aft')
    _rivets(skin.body_fast, piece, sides, panels)
    me = _mesh(bm, 'skin fuselage')
    me.materials.append(skin.mats['skin'])
    out = [skin.add(sheet(bpy.data.objects.new('skin fuselage', me)), body=True)]

    flat, side, faces = door
    dbm = bmesh.new()
    _add_flat(dbm, flat, side, faces)
    flat.free()
    _clean(dbm)
    me = _mesh(dbm, 'skin cabin door')
    me.materials.append(skin.mats['skin'])
    out.append(skin.add(sheet(bpy.data.objects.new('skin cabin door', me)), body=True))
    me = _door_fittings(side)
    me.materials.append(skin.mats['skin'])
    out.append(skin.add(bpy.data.objects.new('skin cabin door fittings', me), body=True))

    # The flight deck's sheet's rivets go with the flight deck's own fasteners, which
    # aircraft.build_aircraft() takes from skin.deck_fast, so they are built over the push in on its
    # schedule, as the sheet is, and not at D with the rest of the skin.
    skin.deck_fast = deck_rivets()
    return out


def deck_rivets():
    """The flight deck's sheet's seam rivets (forward_mesh()), as aircraft.Fasteners."""
    fast = aircraft.Fasteners()
    piece, bm, sides, panels, _ = _skin('forward')
    bm.free()
    _rivets(fast, piece, sides, panels, aircraft.INSIDE_DRAWN)
    return fast


def forward_mesh():
    """The flight deck's finished skin, forward of the bulkhead behind it, before its bulkheads are
    added: corrugated as the cabin is on its sides below the windows and on its belly, smooth over
    the nose deck, round the windscreen and on the roof, and a millimetre inside today's smooth skin
    (aircraft.INSIDE_DRAWN), as #30 had it inside the drawn fuselage; the drawing's stand-in is now
    STANDIN_OUT outside that smooth skin (common.standin()). So the cabin's sheets stand a millimetre
    proud of it at the bulkhead, as a lap does."""
    _, bm, _, _, _ = _skin('forward')
    bm.normal_update()
    for v in bm.verts:
        v.co -= v.normal * aircraft.INSIDE_DRAWN
    return _mesh(bm, 'fuselage forward')
