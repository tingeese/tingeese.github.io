"""The engines' materials (#32): for now the blockout's (aircraft.build_aircraft()'s aluminium,
interior, tyre and blades, and the stand-ins' clear 'drawn'), which the parts' tasks replace. One
function per key, so each can be worked on alone; make() builds them once per scene and returns
them by key.
"""

import bpy

import aircraft


def metal():
    return aircraft.outside_only(aircraft.material('aluminium', (0.62, 0.64, 0.66)))


def dark():
    return aircraft.material('interior', (0.16, 0.17, 0.18))


def tyre():
    return aircraft.material('tyre', (0.05, 0.05, 0.05))


def blade():
    return aircraft.blade_material()


def drawn():
    """The stand-ins' faces: clear, never seen, only their lines (as the skin's stand-ins')."""
    m = bpy.data.materials.new('drawn')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    nt.links.new(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


MAKERS = {'metal': metal, 'dark': dark, 'tyre': tyre, 'blade': blade, 'drawn': drawn}
NAMES = {'metal': 'aluminium', 'dark': 'interior', 'tyre': 'tyre', 'blade': 'blade', 'drawn': 'drawn'}


def make():
    """The engines' materials by key, each made once: later calls in the same scene, and the
    aircraft's own materials of the same name, return the same materials."""
    return {key: bpy.data.materials.get(NAMES[key]) or MAKERS[key]() for key in MAKERS}
