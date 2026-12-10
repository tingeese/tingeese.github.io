"""Checks on the surroundings (#33, #80), run by aircraft.py on every build, before anything renders.

camera_clear(): on every frame, the camera is inside each place shown at that frame (its
INSIDE), and clear of every one of its smaller objects (their bounding boxes, with a margin), so
no move passes through a wall, a roof, a column or a lamp while a place is shown.
fit_windows(): each cross-fade moved earlier until the camera is inside both places on every frame
of it.
clear_of_aircraft(): no object of a place but its floors and walls reaches into the aircraft's
bounding box, so nothing stands in the aircraft or hangs into it, but the chocks at its wheels (#83).
"""

from mathutils import Vector

import aircraft

from . import shown_at

MARGIN = 0.25  # metres the camera keeps from any object's bounding box
LARGE = 12.0  # objects longer than this (walls, roofs, girders, floors) are held off by INSIDE
AT_THE_WHEELS = ('wheel chock', 'chock rope')  # the names, by their start, of what belongs inside the aircraft's bounding box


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
    one of its objects. loops: [(first frame, last frame, place)]."""
    shown = {}
    for f in range(1, route_end + 1):
        shown[f] = [n for n, w in windows.items() if n in places and shown_at(w, f) > 0]
    for first, last, here in loops:
        for f in range(first, last + 1):
            shown[f] = [here] if here in places else []
    path = camera_path(cam, range(1, frame_end + 1))
    boxes = {n: small_bounds(p) for n, p in places.items()}
    problems = []
    for f, names in shown.items():
        p = path[f]
        for n in names:
            if not inside(places[n].inside, p):
                problems.append(f'frame {f}: the camera at {tuple(round(v, 2) for v in p)} is outside the {n}')
            for name, lo, hi in boxes[n]:
                if all(lo[i] - MARGIN < p[i] < hi[i] + MARGIN for i in range(3)):
                    problems.append(f'frame {f}: the camera is in {name} ({n})')
    return problems


def clear_of_aircraft(places, aircraft_pts):
    """Problems, as strings: objects of a place, but its large ones, that reach into the aircraft's
    bounding box, above its floor, but those AT_THE_WHEELS."""
    lo = Vector([min(p[i] for p in aircraft_pts) for i in range(3)])
    hi = Vector([max(p[i] for p in aircraft_pts) for i in range(3)])
    problems = []
    for n, place in places.items():
        for name, a, b in small_bounds(place):
            if b.z <= 0.01 or name.startswith(AT_THE_WHEELS):
                continue  # on or under the floor, or a chock
            if all(a[i] < hi[i] and b[i] > lo[i] for i in range(3)):
                problems.append(f'{name} ({n}) reaches into the aircraft\'s bounding box')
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
