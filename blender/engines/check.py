"""Checks on the engines' parts (#32), run by preview.py --check (each part module's checks()) and
by the tests.

joined(a, b): objects a and b touch, or nearly: a part meant to be fixed to another is.
grounded(tyres): the tyres whose lowest point is off the ground (z 0) at the current frame.
clear(objs, others, gap): the pairs, one of objs and one of others, closer than gap.
overlap(a, b): the surfaces of objects a and b cross or touch.

All read the objects as evaluated, with their modifiers, in world coordinates.
"""

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _evaluated(o):
    """o's evaluated vertices in world coordinates, and its faces."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    m = ev.matrix_world
    pts = [m @ v.co for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return pts, faces


def distance(a, b):
    """The distance between the surfaces of mesh objects a and b: 0 where they meet or cross, else
    the nearest of each one's vertices to the other's faces (near enough for parts bolted together
    or kept apart, whose nearest points are at or near a corner of one of them)."""
    pa, fa = _evaluated(a)
    pb, fb = _evaluated(b)
    ta, tb = BVHTree.FromPolygons(pa, fa), BVHTree.FromPolygons(pb, fb)
    if ta.overlap(tb):
        return 0.0
    near = [t.find_nearest(p)[3] for t, pts in ((tb, pa), (ta, pb)) for p in pts]
    return min((d for d in near if d is not None), default=float('inf'))


def overlap(a, b):
    """Whether the surfaces of mesh objects a and b cross or touch anywhere (their faces' BVH trees
    overlap), however near the rest of them are: where distance() gives 0."""
    pa, fa = _evaluated(a)
    pb, fb = _evaluated(b)
    return bool(BVHTree.FromPolygons(pa, fa).overlap(BVHTree.FromPolygons(pb, fb)))


def joined(a, b, tol=0.01):
    """Whether the nearest points of objects a and b are within tol metres."""
    return distance(a, b) <= tol


def grounded(tyres, tol=0.005):
    """The names of the tyres whose lowest point is not on the ground, z 0, within tol: with the
    aircraft at rest, at the current frame."""
    return [o.name for o in tyres if abs(min(p.z for p in _evaluated(o)[0])) > tol]


def _box(o):
    """o's evaluated bounding box in world coordinates, as its lowest and highest corners."""
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def clear(objs, others, gap):
    """The pairs of names (one of objs, one of others) whose objects are closer than gap metres,
    in order. Pairs whose bounding boxes are gap apart are passed without measuring."""
    boxes = {o.name: _box(o) for o in list(objs) + list(others)}

    def apart(a, b):
        (a0, a1), (b0, b1) = boxes[a.name], boxes[b.name]
        return any(b0[i] - a1[i] >= gap or a0[i] - b1[i] >= gap for i in range(3))
    return [(a.name, b.name) for a in objs for b in others
            if a is not b and not apart(a, b) and distance(a, b) < gap]
