"""Checks on the skin's parts (#31), run by preview.py --check and by the parts' tests.

clearance(skin_objs): no vertex of the structure outside the skin's inner face (pierces()),
but the structure built to be outside it (EXEMPT) and the known mistakes (KNOWN).
covered(skin_objs, standins): every vertex of the skin, and every rivet head on it, inside a stand-in.

Both read the objects as evaluated, with their modifiers, in world coordinates.
"""

import bpy
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

from .common import HEAD, SHEET

REACH = 0.05  # metres: a point is tested against the skin, or a stand-in, this near it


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


# Structure built to be outside the skin, left out of clearance(): each checked against the
# skins with pierces() (#31).
EXEMPT = (
    'tail_struts',  # the tailplane's struts (#68), outside, from the fuselage's sides to its underside
    'tail_wires',  # the tail's bracing wires (#68), outside, between the fin, the tailplane and the fuselage
    'tail_post',  # the tail post (#68): on the hinge line, in the gap between the fin and the rudder
)
# Structure that pierces today's skins by mistake, found by pierces() (#31), and left to the part
# that owns that skin to fix: reported apart, not as a failure, until then. The depths are on
# today's smooth skins.
KNOWN = (
    'tail_control_frames',  # 1 mm through the rudder's thin aft part, near its foot
    'wing_gussets',  # 29 mm through the wing's upper skin near the port tip, where the tip rounds off
    'wing_joints',  # 9 mm above the wing's upper skin, at the outer panels' joints (x 4.8)
    'wing_fuselage_fittings',  # 51 mm into the wedge between the fuselage's top and the wing's
    # underside behind its leading edge (y 1.8), where the fillet goes
    'pulley_brackets',  # 3 mm into the same wedge
)


def pierces(skin_objs, structure=None):
    """For each of the structure's objects with a vertex outside the skin's inner face, how far
    past it its worst vertex is, in metres: {name: depth}. structure defaults to the 'structure'
    collection's meshes, without its fasteners.

    The skin's outer surface is its objects' faces without their sheet (their SOLIDIFY), facing
    out; the inner face lies the sheet's thickness inside it (SHEET where a skin has no sheet
    yet). A vertex is tested against the nearest point of each skin object within REACH, on the
    side of that point's face, and is outside where it is outside every one near it and a ray out
    along that face's normal leaves the aircraft without meeting the back of another skin: so a
    member poking through the skin, by any amount up to REACH, is found, and one inside the cabin
    near the wing's underside, where the wing is the cabin's roof, is not."""
    skins = [o for o in skin_objs if o.type == 'MESH' and not _is_fastener(o)]
    # The flight deck's finished skin closes the envelope forward of the cabin: rays out may meet
    # it, but it is no skin to be inside, since its bulkheads face along the fuselage.
    deck = bpy.data.collections.get('flight deck corrugated')
    envelope = skins + [o for o in (deck.objects if deck else ()) if o.type == 'MESH' and o not in skins]
    # Each skin's own sheet: a pane is thicker than the metal.
    thick = {o.name: max((m.thickness for m in o.modifiers if m.type == 'SOLIDIFY'), default=SHEET)
             for o in skins}
    off = [m for o in envelope for m in o.modifiers if m.type == 'SOLIDIFY' and m.show_viewport]
    for m in off:
        m.show_viewport = False
    try:
        trees = [(t, thick[o.name]) for o, t in ((o, _tree([o])) for o in skins) if t]
        whole = _tree(envelope)
    finally:
        for m in off:
            m.show_viewport = True
    if not trees:
        return {}
    if structure is None:
        fasteners = set(bpy.data.collections['fasteners'].all_objects)
        structure = [o for o in bpy.data.collections['structure'].all_objects
                     if o.type == 'MESH' and o not in fasteners and not _is_fastener(o)]
    out = {}
    for o in structure:
        pts, _ = _evaluated(o)
        worst = None
        for p in pts:
            near = []
            for tree, sheet in trees:
                loc, normal, _, _ = tree.find_nearest(p, REACH)
                if loc is not None:
                    near.append(((p - loc).dot(normal) + sheet, normal))  # > 0: outside its inner face
            if not near or min(past for past, _ in near) <= 0:
                continue
            past, normal = min(near, key=lambda n: n[0])
            hit, behind, _, _ = whole.ray_cast(p + normal * 1e-5, normal)
            if hit is not None and behind.dot(normal) > 0:
                continue  # inside another skin's envelope, as under the wing where it is the cabin roof
            if worst is None or past > worst:
                worst = past
        if worst is not None:
            out[o.name] = worst
    return out


def clearance(skin_objs, structure=None):
    """The names of the structure's objects with a vertex outside the skin's inner face
    (pierces()), less EXEMPT and KNOWN, sorted. Empty means the structure is inside the skin."""
    return sorted(n for n in pierces(skin_objs, structure) if n not in EXEMPT + KNOWN)


def covered(skin_objs, standins):
    """The names of the skin's objects with a vertex of its outer face (without its sheet's
    thickness, whose inner face lies inside it) or, for its rivets, a head's top outside every
    stand-in, sorted. Empty means the drawing's stand-ins cover the skin, so it hides none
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
        if _is_fastener(o):
            pts, dirs = _heads(o)
        else:  # its outer face: its sheet's inner face lies inside it, facing in
            sheets = [m for m in o.modifiers if m.type == 'SOLIDIFY' and m.show_viewport]
            for m in sheets:
                m.show_viewport = False
            try:
                pts, dirs = _evaluated(o, normals=True)
            finally:
                for m in sheets:
                    m.show_viewport = True
        own = trees.get(o.name.removeprefix('skin '))
        order = ([own] if own else []) + [t for t in trees.values() if t is not own]
        if not all(any(inside(p, d, t) for t in order) for p, d in zip(pts, dirs)):
            out.append(o.name)
    return sorted(out)
