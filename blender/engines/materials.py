"""The engines' materials (#32): the aircraft's own (aircraft.py's aluminium, interior, tyre and
blades, which this finds by name; its clear 'drawn' for the stand-ins, which must already exist),
and the Wasp's (radial.py): its cylinders' dark paint, the heads' cast aluminium, the crankcase's
grey enamel, the polished pushrod tubes, the heat-blued exhaust, the ignition leads and the cowls'
Alclad, and the propeller's (propeller.py): the varnished laminated wood with its brass sheath and
the hub's steel, and the nacelles' (nacelle.py): their smooth sheet, the mounts' black tube and the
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


# The propellers' wood and its brass sheath (propeller.py; Claude's calls, 2026-12-09).
MAHOGANY = aircraft.srgb((0.46, 0.21, 0.11))  # the planks' wood under the varnish
WALNUT = aircraft.srgb((0.30, 0.17, 0.10))  # every other plank a little darker, as in a mixed glue-up
GLUE = aircraft.srgb((0.12, 0.06, 0.035))  # the glue lines between the planks
BRASS = aircraft.srgb((0.80, 0.62, 0.34))
LAMINATION = 0.019  # each plank's thickness along the thrust line: three-quarter-inch boards


def propeller():
    """The propellers' wood, under clear varnish, and the brass sheath along each blade's leading
    edge and round its tip. All procedural, a simulation of the materials: no image. The planks are
    stacked along the propeller's thrust line (its object's y), so each glue line is the contour
    where a plane across the thrust line cuts the carved blade, following its twist and camber
    over the faces; every other plank is a darker wood, each plank's tone a little its own, with a
    long grain along the blade and fine pores. The varnish is a clear coat, a little uneven. The
    sheath is where the mesh's 'span' and 'edge' attributes (propeller.blade()) put it, by
    propeller.sheathed()'s rule, its edge a crisp step with rows of small screw heads inside it."""
    from . import propeller as prop
    m = bpy.data.materials.new('propeller wood')
    m.diffuse_color = (*MAHOGANY, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    p = n.new('ShaderNodeSeparateXYZ', ((0, pos),))
    x, y, z = p.outputs[0], p.outputs[1], p.outputs[2]
    # The laminations: planks along y, the glue lines a little wavy where the boards were not dead flat.
    wave = n.math('MULTIPLY', n.math('SUBTRACT', n.noise(pos, 2.5, detail=2.0), 0.5), 0.003)
    along = n.math('DIVIDE', n.math('ADD', y, wave), LAMINATION)
    plank = n.math('FLOOR', along)
    off = n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('ADD', along, 0.5)), 0.5)),
                 LAMINATION)  # metres from the nearest glue line
    glue = n.math('SUBTRACT', 1.0, n.ramp(off, 0.00025, 0.0007))
    rnd = n.new('ShaderNodeTexWhiteNoise', (('W', plank),), noise_dimensions='1D').outputs['Value']
    odd = n.math('FLOORED_MODULO', plank, 2.0)
    # The grain: long streaks along the blade (x), fine across it, and the pores finer still.
    streak = n.noise(n.xyz(n.math('MULTIPLY', x, 1.2), n.math('MULTIPLY', y, 140.0), n.math('MULTIPLY', z, 30.0)),
                     1.0, detail=6.0, roughness=0.62)
    figure = n.ramp(streak, 0.35, 0.75)
    pores = n.noise(n.xyz(n.math('MULTIPLY', x, 40.0), n.math('MULTIPLY', y, 900.0), n.math('MULTIPLY', z, 400.0)),
                    1.0, detail=2.0)
    wood = n.mix(MAHOGANY, WALNUT, n.math('MULTIPLY', odd, 0.55))
    tone = n.math('ADD', 0.86, n.math('ADD', n.math('MULTIPLY', rnd, 0.20), n.math('MULTIPLY', figure, 0.22)))
    wood = n.scale(wood, n.math('SUBTRACT', tone, n.math('MULTIPLY', n.ramp(pores, 0.6, 0.8), 0.12)))
    wood = n.mix(wood, GLUE, n.math('MULTIPLY', glue, 0.85))
    # The sheath, from the mesh's attributes: span metres out, edge metres back from the leading edge.
    span = n.new('ShaderNodeAttribute', attribute_name='span', attribute_type='GEOMETRY').outputs['Fac']
    edge = n.new('ShaderNodeAttribute', attribute_name='edge', attribute_type='GEOMETRY').outputs['Fac']
    r0, r1 = prop.SHEATH_FROM * prop.PROP_R, prop.SHEATH_TIP * prop.PROP_R
    t = n.math('DIVIDE', n.math('SUBTRACT', span, r0), r1 - r0, clamp=False)
    width = n.math('ADD', prop.SHEATH_W[0], n.math('MULTIPLY', n.math('MINIMUM', n.math('MAXIMUM', t, 0.0), 1.0),
                                                    prop.SHEATH_W[1] - prop.SHEATH_W[0]))
    strip = n.math('MULTIPLY', n.math('GREATER_THAN', span, r0 - 1e-6), n.math('LESS_THAN', edge, width))
    tip = n.math('GREATER_THAN', span, r1)
    sheath = n.math('MAXIMUM', strip, tip)
    # Its screws: a row along the strip's edge, SCREW_IN inside it, and a row across the blade just
    # outboard of where the tip's sheath begins.
    pitch = prop.SCREW_PITCH
    a1 = n.math('MULTIPLY', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', span, pitch)), 0.5), pitch)
    b1 = n.math('SUBTRACT', edge, n.math('SUBTRACT', width, prop.SCREW_IN))
    d1 = n.new('ShaderNodeVectorMath', ((0, n.xyz(a1, b1, 0.0)),), operation='LENGTH').outputs['Value']
    d1 = n.math('ADD', d1, n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.math('LESS_THAN', span, r1)), 1.0))
    a2 = n.math('SUBTRACT', span, r1 + prop.SCREW_IN)
    b2 = n.math('MULTIPLY', n.math('SUBTRACT', n.math('FRACT', n.math('DIVIDE', edge, pitch)), 0.5), pitch)
    d2 = n.new('ShaderNodeVectorMath', ((0, n.xyz(a2, b2, 0.0)),), operation='LENGTH').outputs['Value']
    screws = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.ramp(n.math('MINIMUM', d1, d2), prop.SCREW_R * 0.6,
                                                                prop.SCREW_R)), sheath)
    blot = n.noise(pos, 18.0, detail=4.0, roughness=0.6)
    brass = n.scale((*BRASS, 1), n.math('ADD', 0.82, n.math('MULTIPLY', blot, 0.3)))
    brass = n.mix(brass, (0.55, 0.42, 0.25), n.math('MULTIPLY', screws, 0.6))
    n.put(bsdf.inputs['Base Color'], n.mix(wood, brass, sheath))
    n.put(bsdf.inputs['Metallic'], sheath)
    # The varnish: the wood's own roughness under a clear coat, a little uneven; the brass bare.
    uneven = n.noise(pos, 6.0, detail=3.0)
    n.put(bsdf.inputs['Roughness'], n.mix(n.math('ADD', 0.42, n.math('MULTIPLY', pores, 0.15)),
                                          n.math('ADD', 0.26, n.math('MULTIPLY', blot, 0.18)), sheath))
    n.put(bsdf.inputs['Coat Weight'], n.math('SUBTRACT', 1.0, sheath))
    n.put(bsdf.inputs['Coat Roughness'], n.math('ADD', 0.05, n.math('MULTIPLY', uneven, 0.12)))
    n.put(bsdf.inputs['Coat Tint'], (1.0, 0.93, 0.82, 1.0))
    # The sheath's edge a small step, and the screws' heads domed.
    height = n.math('ADD', n.math('MULTIPLY', sheath, 0.0008), n.math('MULTIPLY', screws, 0.0006))
    bump = n.new('ShaderNodeBump', (('Height', height),))
    bump.inputs['Distance'].default_value = 1.0
    n.put(bsdf.inputs['Normal'], bump.outputs['Normal'])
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
         **{key: f[0] for key, f in FINISHES.items()}, 'exhaust': 'engine exhaust', 'cowl': 'engine cowl', 'propeller': 'propeller wood',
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
