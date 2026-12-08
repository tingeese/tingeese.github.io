"""Checks on the skin's parts (#31), run by preview.py --check and by the parts' tests.

clearance(skin_objs): no vertex of the structure inside the skin's sheet.
covered(skin_objs, standins): every vertex of the skin, and every rivet head on it, inside a stand-in.

Both read the objects as evaluated, with their modifiers, in world coordinates.
"""

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from .common import HEAD, sheet

REACH = 0.05  # metres: a skin vertex is tested against the stand-ins this near it
RAYS = (Vector((0.31, 0.17, 0.93)).normalized(), Vector((-0.23, -0.41, -0.88)).normalized())


def _evaluated(o, normals=False):
    """o's evaluated vertices in world coordinates, and its faces, or with normals its vertices'
    normals in world coordinates in place of the faces."""
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    me = ev.to_mesh()
    m = ev.matrix_world
    pts = [m @ v.co for v in me.vertices]
    if normals:
        turn = m.to_3x3()
        out = [(turn @ v.normal).normalized() for v in me.vertices]
    else:
        out = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return pts, out


def _tree(objs):
    pts, faces = [], []
    for o in objs:
        p, f = _evaluated(o)
        faces += [tuple(i + len(pts) for i in face) for face in f]
        pts += p
    return BVHTree.FromPolygons(pts, faces) if faces else None


def _crossings(tree, p, d):
    """How many faces of tree a ray from p along d crosses."""
    n, start = 0, p
    while True:
        hit, _, _, dist = tree.ray_cast(start, d)
        if hit is None:
            return n
        n += 1
        start = hit + d * max(1e-6, 1e-7 * dist)


def _is_fastener(o):
    return any(m.type == 'NODES' and m.name == 'fasteners' for m in o.modifiers)


def _heads(o):
    """The tops of a fastener object's heads (aircraft.fastener_objects()), in world coordinates,
    each place out along its facing by HEAD, and their facings."""
    turns = o.data.attributes['turn'].data
    m = o.matrix_world
    facings = [(m.to_3x3() @ Euler(turns[i].vector, 'XYZ').to_matrix() @ Vector((0, 0, 1))).normalized()
               for i in range(len(o.data.vertices))]
    return [m @ v.co + f * HEAD for v, f in zip(o.data.vertices, facings)], facings


def clearance(skin_objs, structure=None):
    """The names of the structure's objects with a vertex inside the skin's sheet, between its
    outer and inner faces, sorted. Empty means the structure is clear of the skin. structure
    defaults to the 'structure' collection's meshes, without its fasteners.

    The sheet is a closed shell (common.sheet()), so a point is inside it where a ray from the
    point crosses its faces an odd number of times; a point is taken to be inside only where two
    rays, in different directions, both say so. A skin without its sheet yet (as today's smooth
    skins have none) is tested as if it had one. A point can only be inside the sheet within its
    thickness of the skin, so only the points that near are cast from."""
    skins = [o for o in skin_objs if o.type == 'MESH' and not _is_fastener(o)]
    added = [o for o in skins if not any(m.type == 'SOLIDIFY' for m in o.modifiers)]
    for o in added:
        sheet(o)
    tree = _tree(skins)
    reach = 2 * max((m.thickness for o in skins for m in o.modifiers if m.type == 'SOLIDIFY'), default=0)
    for o in added:
        o.modifiers.remove(o.modifiers['sheet'])
    if tree is None:
        return []
    if structure is None:
        fasteners = set(bpy.data.collections['fasteners'].all_objects)
        structure = [o for o in bpy.data.collections['structure'].all_objects
                     if o.type == 'MESH' and o not in fasteners and not _is_fastener(o)]
    out = []
    for o in structure:
        pts, _ = _evaluated(o)
        for p in pts:
            if tree.find_nearest(p, reach)[0] is None:
                continue
            if all(_crossings(tree, p, d) % 2 for d in RAYS):
                out.append(o.name)
                break
    return sorted(out)


def covered(skin_objs, standins):
    """The names of the skin's objects with a vertex (or, for its rivets, a head's top) outside
    every stand-in, sorted. Empty means the drawing's stand-ins cover the skin, so it hides none
    of their lines as it fades in.

    The stand-ins are surfaces, not all closed, whose faces face out, as the skins' do. A point is
    inside one where the stand-in's nearest face, within REACH, faces away from it, or where a ray
    out along the point's normal (a rivet's facing) meets a face of it from behind within REACH:
    the second catches the points the first misses where a stand-in, pushed out round a sharp
    hollow, folds over itself. Each skin object is tried first against the stand-in of its name
    ('skin wing' in 'wing'), then the others."""
    trees = {}
    for s in standins:
        pts, faces = _evaluated(s)
        trees[s.name] = BVHTree.FromPolygons(pts, faces)

    def inside(p, d, tree):
        loc, normal, _, _ = tree.find_nearest(p, REACH)
        if loc is None:
            return False
        if (p - loc).dot(normal) <= 0:
            return True
        hit, normal, _, _ = tree.ray_cast(p, d, REACH)
        return hit is not None and normal.dot(d) > 0

    out = []
    for o in skin_objs:
        if o.type != 'MESH':
            continue
        pts, dirs = _heads(o) if _is_fastener(o) else _evaluated(o, normals=True)
        own = trees.get(o.name.removeprefix('skin '))
        order = ([own] if own else []) + [t for t in trees.values() if t is not own]
        if not all(any(inside(p, d, t) for t in order) for p, d in zip(pts, dirs)):
            out.append(o.name)
    return sorted(out)
