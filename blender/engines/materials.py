"""The engines' materials (#32): the aircraft's own (aircraft.py's aluminium, interior, tyre and
blades, which this finds by name; its clear 'drawn' for the stand-ins, which must already exist),
and the Wasp's (radial.py): its cylinders' dark paint, the heads' cast aluminium, the crankcase's
grey enamel, the polished pushrod tubes, the heat-blued exhaust, the ignition leads and the cowls'
Alclad, and the propeller's (propeller.py): the polished blades with their painted tips and the
hub's steel, and the nacelles' (nacelle.py): their smooth sheet, the mounts' black tube and the
struts' paint, with the flight deck's black paint and glass for the gauges on the struts. One
function per key, so each can be worked on alone; make() builds them once per scene and returns
them by key. Colours are linear.

Each of the Wasp's varies a little from part to part, as the flight deck's do (#30): by the
'member' number the sweeps give each tube and by the object's own random number, so the nine
cylinders, each its own object sharing one mesh, are not quite alike; and over each part by a
slow mottle, as paint and castings weather.
"""

import bpy

import aircraft
from aircraft import Nodes
from skin.materials import ALCLAD, ROUGH


def metal():
    return aircraft.outside_only(aircraft.material('aluminium', (0.62, 0.64, 0.66)))


def dark():
    return aircraft.material('interior', (0.16, 0.17, 0.18))


def tyre():
    return aircraft.material('tyre', (0.05, 0.05, 0.05))


def blade():
    return aircraft.blade_material()


# The Wasp's finishes, and the mounts' and struts', key: (name, base colour, roughness, metallic,
# how much the colour varies from part to part, how much it mottles over a part).
FINISHES = {
    # the barrels, magnetos
    'paint': ('engine paint', (0.020, 0.020, 0.021), 0.50, 0.0, 0.25, 0.35),
    'head': ('engine head', (0.40, 0.40, 0.38), 0.48, 1.0, 0.10, 0.30),  # cast aluminium, weathered
    'case': ('engine case', (0.15, 0.16, 0.17), 0.36, 0.0, 0.10, 0.15),  # grey enamel
    'polished': ('engine polished', (0.70, 0.70, 0.68), 0.18, 1.0, 0.04, 0.05),  # the pushrod tubes
    'lead': ('engine lead', (0.30, 0.30, 0.29), 0.50, 0.8, 0.10, 0.20),  # the harness and leads
    # the mounts' black enamel
    'mount': ('engine mount', (0.025, 0.025, 0.026), 0.42, 0.0, 0.15, 0.25),
    # aluminium paint on steel
    'strut': ('nacelle strut', (0.50, 0.51, 0.52), 0.40, 0.55, 0.06, 0.12),
    # the exhaust pipes' insides: steel burnt dark and sooted by the exhaust
    'soot': ('exhaust soot', (0.022, 0.019, 0.017), 0.80, 0.25, 0.10, 0.40),
}


def _finish(key):
    name, rgb, rough, metallic, spread, mottle = FINISHES[key]
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    member = n.new('ShaderNodeAttribute', attribute_name='member', attribute_type='GEOMETRY').outputs['Fac']
    vary = n.math('SUBTRACT', n.math('FRACT', n.math('ADD', member, n.new('ShaderNodeObjectInfo').outputs['Random'])),
                  0.5)  # -0.5 to 0.5 for each part
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    # about -0.2 to 0.2
    blot = n.math('SUBTRACT', n.noise(pos, 9.0, detail=4.0, roughness=0.6), 0.5)
    tone = n.math('ADD', 1.0, n.math('ADD', n.math('MULTIPLY', vary, 2 * spread), n.math('MULTIPLY', blot, 2 * mottle)))
    n.put(bsdf.inputs['Base Color'], n.scale((*rgb, 1), tone))
    n.put(bsdf.inputs['Roughness'], n.math('ADD', rough, n.math('ADD', n.math('MULTIPLY', vary, 0.08),
                                                                   n.math('MULTIPLY', blot, 0.25)), clamp=True))
    n.put(bsdf.inputs['Metallic'], metallic)
    return m


def paint():
    return _finish('paint')


def head():
    return _finish('head')


def case():
    return _finish('case')


def polished():
    return _finish('polished')


def lead():
    return _finish('lead')


BLUED = (0.075, 0.080, 0.115)  # the exhaust's heat-blued steel
RUST = (0.16, 0.065, 0.025)  # and its rust
SOOTED = (0.035, 0.032, 0.030)  # and its soot


def exhaust():
    """The exhaust collector and its pipes: steel blued and browned by the heat, rusty in patches,
    sooted towards the outlets."""
    m = bpy.data.materials.new('engine exhaust')
    m.diffuse_color = (*BLUED, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    heat = n.noise(pos, 3.0, detail=3.0)
    rust = n.math('MULTIPLY', n.ramp(n.noise(pos, 14.0, detail=5.0, roughness=0.65), 0.60, 0.72), 0.7)
    soot = n.ramp(n.noise(pos, 1.5, detail=2.0), 0.45, 0.7)
    colour = n.mix(BLUED, (0.10, 0.085, 0.075), heat)
    colour = n.mix(colour, SOOTED, n.math('MULTIPLY', soot, 0.7))
    colour = n.mix(colour, RUST, rust)
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], n.mix(n.math('ADD', 0.38, n.math('MULTIPLY', soot, 0.3)), 0.85, rust))
    n.put(bsdf.inputs['Metallic'], n.mix(0.85, 0.15, n.math('MAXIMUM', rust, n.math('MULTIPLY', soot, 0.6))))
    return m


def cowl():
    """The ring cowls and the nose engine's accessory cowling: bare Alclad, as the skin's (#31:
    skin.materials' colour and roughness), each sheet's tone a little its own, with a faint grain
    round the ring as it was spun. Not the skin's own material, which paints the band and the
    registration in the airframe's frame, where the engines' parts, which slide, are not."""
    m = bpy.data.materials.new('engine cowl')
    m.diffuse_color = (*ALCLAD, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    rnd = n.new('ShaderNodeObjectInfo').outputs['Random']
    dull = n.ramp(n.noise(pos, 1.6, detail=4.0, roughness=0.6), 0.56, 0.72)
    tone = n.math('ADD', 0.985, n.math('ADD', n.math('MULTIPLY', rnd, 0.015), n.math('MULTIPLY', dull, -0.012)))
    n.put(bsdf.inputs['Base Color'], n.scale((*ALCLAD, 1), tone))
    n.put(bsdf.inputs['Roughness'], n.math('ADD', ROUGH[0], n.math('ADD', n.math('MULTIPLY', rnd, ROUGH[1] - ROUGH[0]),
                                                                    n.math('MULTIPLY', dull, 0.035))))
    n.put(bsdf.inputs['Metallic'], 1.0)
    n.put(bsdf.inputs['Anisotropic'], n.math('MULTIPLY', n.math('SUBTRACT', 1.0, dull), 0.3))
    # The grain round the thrust line (each cowl's object's y axis), as the rings were spun.
    n.put(bsdf.inputs['Tangent'], n.new('ShaderNodeTangent', direction_type='RADIAL', axis='Y').outputs[0])
    return m


TIP_YELLOW = aircraft.srgb((0.96, 0.76, 0.12))  # the blades' painted tips (N9637's, Claude's call)
TIP_RED = aircraft.srgb((0.62, 0.08, 0.06))
TIP_PAINT = 0.140  # the yellow's length from the tip, metres
TIP_BAND = (0.145, 0.170)  # the red band's inner and outer edge from the tip


def propeller():
    """The propeller's blades: polished aluminium, brushed along the blade and a little mottled,
    with the tips painted yellow and a narrow red band inboard of them, each paint edge crisp. By
    the blade object's x, so the hub's axis is 0 and the tip PROP_R."""
    from .layout import PROP_R
    m = bpy.data.materials.new('propeller blade')
    m.diffuse_color = (0.7, 0.7, 0.7, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    p = n.new('ShaderNodeSeparateXYZ', ((0, pos),))
    out = n.math('SUBTRACT', PROP_R, n.math('ABSOLUTE', p.outputs[0]))  # the distance from the tip
    yellow = n.math('LESS_THAN', out, TIP_PAINT)
    red = n.math('MULTIPLY', n.math('GREATER_THAN', out, TIP_BAND[0]), n.math('LESS_THAN', out, TIP_BAND[1]))
    streak = n.noise(n.xyz(n.math('MULTIPLY', p.outputs[0], 1.5), n.math('MULTIPLY', p.outputs[1], 90.0),
                           n.math('MULTIPLY', p.outputs[2], 90.0)), 1.0, detail=3.0, roughness=0.6)
    metal = n.scale((0.80, 0.81, 0.82, 1), n.math('ADD', 0.92, n.math('MULTIPLY', streak, 0.16)))
    colour = n.mix(n.mix(metal, TIP_YELLOW, yellow), TIP_RED, red)
    paint = n.math('MAXIMUM', yellow, red)
    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Metallic'], n.math('SUBTRACT', 1.0, paint))
    n.put(bsdf.inputs['Roughness'], n.mix(n.math('ADD', 0.20, n.math('MULTIPLY', streak, 0.12)), 0.42, paint))
    n.put(bsdf.inputs['Anisotropic'], n.math('MULTIPLY', n.math('SUBTRACT', 1.0, paint), 0.25))
    n.put(bsdf.inputs['Tangent'], n.new('ShaderNodeTangent', direction_type='RADIAL', axis='Y').outputs[0])
    return m


def steel():
    """The hub's steel: dark, machined, a little oiled."""
    m = bpy.data.materials.new('propeller steel')
    m.diffuse_color = (0.3, 0.3, 0.3, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    blot = n.noise(pos, 22.0, detail=4.0, roughness=0.6)
    n.put(bsdf.inputs['Base Color'], n.scale((0.34, 0.35, 0.36, 1), n.math('ADD', 0.85, n.math('MULTIPLY', blot, 0.3))))
    n.put(bsdf.inputs['Metallic'], 1.0)
    n.put(bsdf.inputs['Roughness'], n.math('ADD', 0.32, n.math('MULTIPLY', blot, 0.2)))
    return m


def nacelle():
    """The nacelles' fairings: smooth Alclad sheet, as the photographs of N9637 and NC9645 show it
    behind the engines, beaten to shape, so a little less even than the cowls' spun rings."""
    m = bpy.data.materials.new('nacelle sheet')
    m.diffuse_color = (*ALCLAD, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    rnd = n.new('ShaderNodeObjectInfo').outputs['Random']
    dull = n.ramp(n.noise(pos, 1.3, detail=4.0, roughness=0.6), 0.52, 0.74)
    dents = n.noise(pos, 7.0, detail=2.0)
    tone = n.math('ADD', 0.975, n.math('ADD', n.math('MULTIPLY', rnd, 0.02), n.math('MULTIPLY', dull, -0.018)))
    n.put(bsdf.inputs['Base Color'], n.scale((*ALCLAD, 1), tone))
    n.put(bsdf.inputs['Roughness'], n.math('ADD', ROUGH[0], n.math('ADD', n.math('MULTIPLY', dull, 0.05),
                                                                    n.math('MULTIPLY', dents, 0.03))))
    n.put(bsdf.inputs['Metallic'], 1.0)
    return m


def mount():
    """The engine mounts' welded steel tube, and the exhaust pipes' hangers: black enamel, worn a
    little."""
    return _finish('mount')


def soot():
    """The exhaust pipes' insides: burnt dark by the heat and sooted."""
    return _finish('soot')


def strut():
    """The nacelles' struts and brace: streamlined steel tube painted aluminium, as on N9637."""
    return _finish('strut')


def gauge_black():
    """The gauges' bezels and cases: the flight deck's black paint (#30)."""
    from flight_deck import materials as deck
    return deck.make()['black_paint']


def gauge_glass():
    """The gauges' glass: the flight deck's (#30)."""
    from flight_deck import materials as deck
    return deck.make()['glass']


MAKERS = {'metal': metal, 'dark': dark, 'tyre': tyre, 'blade': blade, 'paint': paint,
          'head': head, 'case': case, 'polished': polished, 'lead': lead, 'exhaust': exhaust, 'cowl': cowl,
          'propeller': propeller, 'steel': steel, 'nacelle': nacelle, 'mount': mount, 'strut': strut,
          'soot': soot, 'gauge_black': gauge_black, 'gauge_glass': gauge_glass}
NAMES = {'metal': 'aluminium', 'dark': 'interior', 'tyre': 'tyre', 'blade': 'blade',
         **{key: f[0] for key, f in FINISHES.items()}, 'exhaust': 'engine exhaust', 'cowl': 'engine cowl', 'propeller': 'propeller blade',
         'steel': 'propeller steel', 'nacelle': 'nacelle sheet', 'gauge_black': 'black paint', 'gauge_glass': 'glass'}


def make():
    """The engines' materials by key, each made once: later calls in the same scene, and the
    aircraft's own materials of the same name, return the same materials."""
    mats = {key: bpy.data.materials.get(NAMES[key]) or MAKERS[key]() for key in MAKERS}
    # The stand-ins' clear 'drawn' is the aircraft's own, made when its scene is built.
    mats['drawn'] = bpy.data.materials.get('drawn')
    if mats['drawn'] is None:
        raise RuntimeError("materials.make(): the aircraft's 'drawn' material is missing")
    return mats
