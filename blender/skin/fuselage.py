"""The fuselage's skin (#31): aft of the bulkhead behind the flight deck, 'skin fuselage', and
forward of it the flight deck's finished skin (forward_mesh()), which aircraft.flight_deck_skin()
finishes with its bulkheads and fades in on the systems' schedule (#30).

For now both are today's smooth skin, so nothing renders differently; the corrugation, the cabin
windows' openings, the seams' rivets and the door's outside come next (plan, "The skin (#31)").
"""

import bmesh
import bpy

import aircraft


def build(skin):
    """The fuselage's skin aft of the flight deck's bulkhead, 'skin fuselage', in the outside metal.
    Forward of it the skin is the flight deck's (forward_mesh()). Returns its objects."""
    o = bpy.data.objects.new('skin fuselage', aircraft.fuselage_mesh('aft'))
    o.data.name = 'skin fuselage'
    o.data.materials.append(skin.mats['skin'])
    return [skin.add(o)]


def forward_mesh():
    """The flight deck's finished skin, forward of the bulkhead behind it, before its bulkheads are
    added: today's forward piece of the skin, a millimetre inside the drawn fuselage
    (aircraft.INSIDE_DRAWN), as #30 has it."""
    me = aircraft.fuselage_mesh('forward')
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    for v in bm.verts:
        v.co -= v.normal * aircraft.INSIDE_DRAWN
    bm.to_mesh(me)
    bm.free()
    return me
