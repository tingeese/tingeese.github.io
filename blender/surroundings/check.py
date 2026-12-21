"""Checks on the surroundings (#33, #80), run by aircraft.py on every build, before anything renders.

camera_clear(): on every frame, the camera is inside each place shown at that frame (its
INSIDE, but for the stand's, which is None: it has no space of its own), and clear of every one of its smaller objects (their bounding boxes, with a margin), so
no move passes through a wall, a roof, a column or a lamp while a place is shown.
fit_windows(): each cross-fade moved earlier until the camera is inside both places on every frame
of it.
clear_of_aircraft(): no object of a place but its floors and walls meets a part of the aircraft or
is inside one, so things may stand under the wing (#82) but not in the aircraft, in a propeller's
disc or in an engine's way down to its mount.
"""

import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

import aircraft

from . import shown_at

MARGIN = 0.25  # metres the camera keeps from any object's bounding box
LARGE = 12.0  # objects longer than this (walls, roofs, girders, floors) are held off by INSIDE


def inside(spec, p):
    if callable(spec):
        return spec(p)
    lo, hi = spec
    return all(lo[i] < p[i] < hi[i] for i in range(3))


def bounds(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def small_bounds(place):
    out = []
    for o in place.objects:
        if o.type != 'MESH':
            continue
        lo, hi = bounds(o)
        if max(hi - lo) <= LARGE:
            out.append((o.name, lo, hi))
    return out


def camera_path(cam, frames):
    """The camera's location at each frame, read from its baked keys."""
    fcs = {fc.array_index: fc for fc in aircraft.fcurves(cam) if fc.data_path == 'location'}
    return {f: Vector([fcs[i].evaluate(f) for i in range(3)]) for f in frames}


def camera_clear(cam, places, windows, route_end, loops, frame_end):
    """Problems, as strings: frames where the camera is outside a place that is shown, or inside
    one of its objects. loops: [(first frame, last frame, names of the places shown)]."""
    shown = {}
    for f in range(1, route_end + 1):
        shown[f] = [n for n, w in windows.items() if n in places and shown_at(w, f) > 0]
    for first, last, here in loops:
        for f in range(first, last + 1):
            shown[f] = [n for n in here if n in places]
    path = camera_path(cam, range(1, frame_end + 1))
    boxes = {n: small_bounds(p) for n, p in places.items()}
    problems = []
    for f, names in shown.items():
        p = path[f]
        for n in names:
            if places[n].inside is not None and not inside(places[n].inside, p):
                problems.append(f'frame {f}: the camera at {tuple(round(v, 2) for v in p)} is outside the {n}')
            for name, lo, hi in boxes[n]:
                if all(lo[i] - MARGIN < p[i] < hi[i] + MARGIN for i in range(3)):
                    problems.append(f'frame {f}: the camera is in {name} ({n})')
    return problems


class Solid:
    """A shape in world coordinates: its name, its box (lo, hi) and, made only if asked for, its
    points and its faces' BVH tree. make() returns (points, faces)."""

    def __init__(self, name, lo, hi, make):
        self.name, self.lo, self.hi, self._make, self._built = name, lo, hi, make, None

    def _build(self):
        if self._built is None:
            pts, faces = self._make()
            self._built = pts, BVHTree.FromPolygons(pts, faces)
        return self._built

    def holds(self, p):
        """Whether p is inside: this shape is met along every axis, both ways."""
        tree = self._build()[1]
        return all(tree.ray_cast(p, Vector(d))[0] is not None
                   for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))

    def meets(self, other):
        """Whether the two shapes' surfaces cross, or one is inside the other."""
        if any(self.lo[i] > other.hi[i] or self.hi[i] < other.lo[i] for i in range(3)):
            return False
        (pa, ta), (pb, tb) = self._build(), other._build()
        return bool(ta.overlap(tb)) or other.holds(pa[0]) or self.holds(pb[0])


def solid(o):
    """Mesh object o where it stands now, whatever moves it later."""
    m, me = o.matrix_world.copy(), o.data
    return Solid(o.name, *bounds(o), lambda: ([m @ v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons]))


def disc(name, pts):
    """The flat disc whose rim is pts: what a propeller's blades sweep."""
    lo, hi = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max))
    return Solid(name, lo, hi, lambda: (pts, [tuple(range(len(pts)))]))


STANDS = 1.0  # metres: an object that comes lower than this stands on the floor, not in the roof


def clear_of_aircraft(places, parts, coming=()):
    """Problems, as strings: objects of a place, but its large ones and what lies flat on its floor,
    that meet one of parts, the aircraft's Solids, or, if they stand on the floor, one of coming, the
    engines on their way down. The engines start among the roof's trusses, above the frame and
    still faint (the wing engines' cowlings, frames 110 to 115), so the roof is not held clear of them."""
    def extent(solids):
        """The box round them all: most things are outside it, and need no more tests."""
        return ([min((s.lo[i] for s in solids), default=math.inf) for i in range(3)],
                [max((s.hi[i] for s in solids), default=-math.inf) for i in range(3)])

    groups = [(parts, extent(parts), False), (coming, extent(coming), True)]
    problems = []
    for n, place in places.items():
        for o in place.objects:
            if o.type != 'MESH' or not o.data.polygons:
                continue
            s = solid(o)
            if max(s.hi - s.lo) > LARGE or s.hi.z <= 0.01:
                continue
            for solids, (lo, hi), standing in groups:
                if standing and s.lo.z >= STANDS or any(s.lo[i] > hi[i] or s.hi[i] < lo[i] for i in range(3)):
                    continue
                hit = next((p.name for p in solids if p.meets(s)), None)
                if hit:
                    problems.append(f'{o.name} ({n}) is in the aircraft: {hit}')
                    break
    return problems


def fit_windows(windows, places, path, order=('workshop', 'apron', 'runway')):
    """windows with each cross-fade moved earlier, frame by frame, until the camera is inside both
    the place fading out and the one fading in on every frame of it, so no fade ends after the
    camera has left the place going. Returns the new windows and a note of each move."""
    w = {n: list(v) for n, v in windows.items()}
    notes = []
    for going, coming in zip(order, order[1:]):
        if going not in places or coming not in places:
            continue
        moved = 0
        while not all(inside(places[going].inside, path[f]) and inside(places[coming].inside, path[f])
                      for f in range(w[going][2], w[going][3] + 1)):
            w[going][2] -= 1
            w[going][3] -= 1
            w[coming][0] -= 1
            w[coming][1] -= 1
            moved += 1
            if w[coming][0] <= w[going][1]:
                raise RuntimeError(f'the surroundings (#33): no frames inside both the {going} and the {coming}')
        if moved:
            notes.append(f'the {going} to the {coming}: {moved} frames earlier, frames {w[going][2]} to {w[going][3]}')
    return {n: tuple(v) for n, v in w.items()}, notes
