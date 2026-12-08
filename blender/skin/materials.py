"""The skin's materials (#31): the outside metal, the flight deck's skin, the glass and the cabin
windows' frames. One function per key, so each can be worked on alone; make() builds them once per
scene and returns them by key.

For now each is a placeholder that renders as the skin did before #31 (plan, "The skin (#31)",
"The metal" and "The glass"). Colours are linear.
"""

import bpy

import aircraft
from flight_deck import materials as deck


def skin():
    """The outside metal: the smooth skin's plain aluminium, clear from inside (aircraft.outside_only())."""
    return aircraft.outside_only(aircraft.material('skin', (0.62, 0.64, 0.66)))


def deck_skin():
    """The flight deck's skin: #30's placeholder, plain painted metal."""
    return deck.finish('deck skin', *deck.FINISHES['skin_placeholder'])


def glass():
    """The panes (plan, "The glass"): window glass, Principled with transmission 1 and IOR 1.52 on
    a pane of two faces (marked by glazing.THICK, as the cabin windows' are), so it refracts as a
    real pane does. A pane of a single face (the flight deck's windscreen, sashes and roof panes,
    #30) would bend every ray through it for good, so there the transmission's IOR is 1 and a coat
    at 1.52 gives its surface glass's reflection. Faintly green, more so at grazing angles, as
    glass is through more of its thickness. Faint dust and streaks running down it raise its
    roughness to at most 0.15 and haze its colour a little. Both faces render. Shadow rays see it
    as clear, a little green: refracting glass would leave the cabin and the flight deck unlit
    behind it."""
    from .glazing import THICK
    m = bpy.data.materials.new('skin glass')
    m.diffuse_color = (0.9, 0.95, 0.92, 0.1)
    m.use_nodes = True
    nt = m.node_tree
    n = aircraft.Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    thick = n.new('ShaderNodeAttribute', attribute_name=THICK, attribute_type='GEOMETRY').outputs['Fac']
    ior = n.new('ShaderNodeMapRange', ((0, thick), (1, 0.0), (2, 1.0), (3, 1.0), (4, 1.52)), clamp=True)
    # Dust in fine specks, and streaks running down the pane.
    obj = n.new('ShaderNodeTexCoord').outputs['Object']
    xyz = n.new('ShaderNodeSeparateXYZ', ((0, obj),)).outputs
    specks = n.ramp(n.noise(obj, 220.0, detail=3.0), 0.56, 0.74)
    runs = n.xyz(*(n.math('MULTIPLY', xyz[i], k) for i, k in ((0, 60.0), (1, 60.0), (2, 3.0))))  # long down
    streaks = n.ramp(n.noise(runs, 1.0, detail=2.0), 0.58, 0.76)
    dust = n.math('MAXIMUM', specks, n.math('MULTIPLY', streaks, 0.7))
    rough = n.math('ADD', 0.02, n.math('MULTIPLY', dust, 0.13))
    facing = n.new('ShaderNodeLayerWeight', ((0, 0.5),)).outputs['Facing']
    tint = n.mix((0.97, 0.99, 0.975), (0.80, 0.90, 0.84), n.ramp(facing, 0.3, 1.0))
    n.put(bsdf.inputs['Base Color'], n.mix(tint, (0.80, 0.79, 0.76), n.math('MULTIPLY', dust, 0.25)))
    n.put(bsdf.inputs['Transmission Weight'], 1.0)
    n.put(bsdf.inputs['IOR'], ior.outputs[0])
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Coat Weight'], n.math('SUBTRACT', 1.0, thick))
    n.put(bsdf.inputs['Coat IOR'], 1.52)
    n.put(bsdf.inputs['Coat Roughness'], rough)
    shadow = n.new('ShaderNodeLightPath').outputs['Is Shadow Ray']
    clear = n.new('ShaderNodeBsdfTransparent', ((0, (0.95, 0.98, 0.96, 1.0)),))
    mix = n.new('ShaderNodeMixShader', ((0, shadow),))
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    return m


def window_frame():
    """The cabin windows' pressed frames: bare aluminium, pressed from sheet, a little duller than
    the skin, each frame a little different in tone and finish."""
    m = aircraft.material('window frame', (0.70, 0.71, 0.72))
    n = aircraft.Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    vary = n.noise(n.new('ShaderNodeTexCoord').outputs['Object'], 3.0, detail=1.0)  # 0 to 1, slowly
    tone = n.math('ADD', 0.94, n.math('MULTIPLY', vary, 0.12))
    n.put(bsdf.inputs['Base Color'], n.scale((0.70, 0.71, 0.72, 1.0), tone))
    n.put(bsdf.inputs['Metallic'], 1.0)
    n.put(bsdf.inputs['Roughness'], n.math('ADD', 0.26, n.math('MULTIPLY', vary, 0.12)))
    return m


MAKERS = {'skin': skin, 'deck_skin': deck_skin, 'glass': glass, 'window_frame': window_frame}
NAMES = {'skin': 'skin', 'deck_skin': 'deck skin', 'glass': 'skin glass', 'window_frame': 'window frame'}


def make():
    """The skin's materials by key, each made once: later calls in the same scene return the same
    materials."""
    return {key: bpy.data.materials.get(NAMES[key]) or MAKERS[key]() for key in MAKERS}
