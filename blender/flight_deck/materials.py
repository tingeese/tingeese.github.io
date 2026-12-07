"""The flight deck's materials (#30): paint, rubber, metal, fabric, glass and the placeholder skin.

Each is a Principled material whose colour and roughness vary a little from part to part, as the
structure's do (#65): by the 'member' number members() and plates() give each member, and by the
object's own random number, so parts built either way differ. Colours are linear.
"""

import bpy

from aircraft import Nodes

# key: (base colour, roughness, metallic, how much the colour varies from part to part)
FINISHES = {
    'black_paint': ((0.022, 0.022, 0.023), 0.42, 0.0, 0.15),  # the panel, the wheels' spokes
    'grey_paint': ((0.30, 0.32, 0.33), 0.45, 0.0, 0.08),  # the hood, the pedestal, the frames: the photo's grey
    'red_paint': ((0.42, 0.025, 0.02), 0.38, 0.0, 0.10),  # the crank, the mixture lever
    'rubber': ((0.018, 0.018, 0.018), 0.72, 0.0, 0.20),  # the wheels' rims, the pedals' treads
    'polished': ((0.90, 0.89, 0.86), 0.10, 1.0, 0.04),  # the wheels' hubs
    'steel': ((0.55, 0.56, 0.57), 0.34, 1.0, 0.08),  # tubes, levers, brackets
    'cable': ((0.50, 0.50, 0.49), 0.40, 1.0, 0.06),  # the control cables: galvanised steel
    'fabric': ((0.42, 0.40, 0.36), 0.92, 0.0, 0.10),  # the seats' cushions
    'glass': ((1.0, 1.0, 1.0), 0.0, 0.0, 0.0),  # thin, clear, non-refracting (glass())
    'skin_placeholder': ((0.46, 0.47, 0.47), 0.50, 0.0, 0.05),  # plain painted metal, until #31
}


def _vary(n):
    """A number from 0 to 1 for each part: its member's, moved by the object's own."""
    member = n.new('ShaderNodeAttribute', attribute_name='member', attribute_type='GEOMETRY').outputs['Fac']
    rnd = n.new('ShaderNodeObjectInfo').outputs['Random']
    return n.math('FRACT', n.math('ADD', member, rnd))


def finish(name, rgb, rough, metallic, spread):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    vary = n.math('SUBTRACT', _vary(n), 0.5)  # -0.5 to 0.5
    n.put(bsdf.inputs['Base Color'], n.scale((*rgb, 1), n.math('ADD', 1.0, n.math('MULTIPLY', vary, 2 * spread))))
    n.put(bsdf.inputs['Roughness'], n.math('ADD', rough, n.math('MULTIPLY', vary, 0.08), clamp=True))
    n.put(bsdf.inputs['Metallic'], metallic)
    if name == 'fabric':
        n.put(bsdf.inputs['Sheen Weight'], 0.5)
    return m


def glass(name):
    """Thin glass that lets the light in: transmission 1 at an IOR of 1.0, so a pane bends no ray,
    with a clear coat for a slight reflection. Shadow rays see it as transparent, so the flight
    deck is lit through its glazing."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (0.9, 0.95, 1.0, 0.1)
    m.use_nodes = True
    nt = m.node_tree
    n = Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    n.put(bsdf.inputs['Transmission Weight'], 1.0)
    n.put(bsdf.inputs['IOR'], 1.0)
    n.put(bsdf.inputs['Roughness'], 0.0)
    n.put(bsdf.inputs['Coat Weight'], n.math('ADD', 0.12, n.math('MULTIPLY', _vary(n), 0.06)))
    n.put(bsdf.inputs['Coat IOR'], 1.5)
    n.put(bsdf.inputs['Coat Roughness'], 0.02)
    shadow = n.new('ShaderNodeLightPath').outputs['Is Shadow Ray']
    mix = n.new('ShaderNodeMixShader', ((0, shadow),))
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(n.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def make():
    """The flight deck's materials by key, each named for its key ('black paint' and so on). Made
    once: later calls return the same materials."""
    out = {}
    for key, (rgb, rough, metallic, spread) in FINISHES.items():
        name = key.replace('_', ' ')
        out[key] = bpy.data.materials.get(name) or (
            glass(name) if key == 'glass' else finish(name, rgb, rough, metallic, spread))
    return out
