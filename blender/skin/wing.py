"""The wing's and the tail's skin (#31): 'skin wing', and 'skin tailplane', 'skin fin',
'skin elevator_left', 'skin elevator_right' and 'skin rudder'.

For now they are today's smooth skins, so nothing renders differently; the chordwise corrugation
and the smooth leading edges and fillets come next (plan, "The skin (#31)").
"""

import aircraft


def build(skin):
    """The wing's and the tail's skins in the outside metal. Returns their objects."""
    out = [aircraft.wing_mesh(skin.coll, skin.mats['skin'], skin.parent)]
    out += aircraft.tail_meshes(skin.coll, skin.mats['skin'], skin.parent)
    for o in out:  # named as today's, less the '.001' a stand-in of that name already there adds
        o.name = o.data.name = f'skin {o.name.split(".")[0]}'
    return out
