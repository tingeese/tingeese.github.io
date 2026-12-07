"""Checks on the flight deck's parts (#30), run by preview.py --check.

inside(objs): every vertex inside the fuselage's inner surface, the skin less SKIN_GAP.
clearance(objs, eyes): nothing within r of a camera position.

Both read the objects as evaluated, with their modifiers, in the level airframe's frame.
"""

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from aircraft import FUSELAGE, SKIN_GAP, inset_ring

STEP = 0.002  # metres: the inner surface's sections are taken this far apart along the fuselage


def _world_points(o):
    """o's evaluated vertices in world coordinates, and its faces."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return pts, faces


def _contains(poly, x, z):
    """Whether (x, z) is inside the polygon of (x, z) points: even-odd crossings."""
    hit = False
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            hit = not hit
    return hit


def inside(objs):
    """The names of the objects with a vertex outside the fuselage's inner surface (the skin less
    SKIN_GAP), sorted. Empty means every vertex is inside. The openings in the skin (windscreen,
    roof) are ignored: a part inside the fuselage's outline there passes."""
    to_level = bpy.data.objects['attitude'].matrix_world.inverted()
    front, back = FUSELAGE[0][0], FUSELAGE[-1][0]
    sections = {}
    out = []
    for o in objs:
        if o.type != 'MESH':
            continue
        pts, _ = _world_points(o)
        for p in pts:
            q = to_level @ p
            if not back <= q.y <= front:
                out.append(o.name)
                break
            k = round(q.y / STEP)
            if k not in sections:
                ring, _ = inset_ring(k * STEP, SKIN_GAP)
                sections[k] = [(v.x, v.z) for v in ring]
            if not _contains(sections[k], q.x, q.z):
                out.append(o.name)
                break
    return sorted(out)


def clearance(objs, eyes, r=0.05):
    """The names of the objects that come within r metres of any of the camera positions eyes
    (world coordinates), sorted. Empty means the camera clears them all."""
    eyes = [Vector(e) for e in eyes]
    out = []
    for o in objs:
        if o.type != 'MESH':
            continue
        pts, faces = _world_points(o)
        if not pts:
            continue
        if faces:
            tree = BVHTree.FromPolygons(pts, faces)
            near = any(tree.find_nearest(e, r)[0] is not None for e in eyes)
        else:
            near = any((p - e).length < r for p in pts for e in eyes)
        if near:
            out.append(o.name)
    return sorted(out)
