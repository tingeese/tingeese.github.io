"""The skin's materials (#31): the outside metal with the blue band, the registration and the mark
on the nose (#34) (skin()),
the flight deck's skin, the same outside and #30's grey paint inside (deck_skin()), the glass of
every pane (glass()) and the cabin windows' pressed frames (window_frame()). One function per key,
so each can be worked on alone; make() builds them once per scene and returns them by key. The
design is in the plan's "The skin (#31)": "The metal", "The blue band", "The registration" and
"The glass". Colours are linear.
"""

import os

import bpy

import aircraft
from aircraft import srgb
from flight_deck import materials as deck


# --- The metal and the livery (plan, "The metal", "The blue band", "The registration") -------------
# Everything here is projected in the skin's object space, which is the level airframe's frame in
# metres (every skin object hangs from the attitude empty with no transform of its own), so the
# paint and the wear follow whatever surface they land on, smooth or corrugated, and need no UVs.

ALCLAD = (0.70, 0.71, 0.72)  # the bare sheet's colour: brighter than the structure's duralumin (#65)
ROUGH = (0.235, 0.265)  # its roughness, from panel to panel: subtle, one bare aluminium aircraft at F (Robert, 2026-12-08)
SHEET_TONE = 0.015  # each sheet's tone, at most this share brighter than the darkest (Robert, 2026-12-08: was 0.06)
DULL = (0.012, 0.035)  # the dull patches' darkening and added roughness at their fullest (was 0.05, 0.14)
PANEL = (0.6, aircraft.FRAME_STEP, 0.6)  # a sheet's size for its variety, (x, y, z): one frame bay long
WING_PANEL = (0.6, aircraft.WING_CHORD / 2)  # the wing's sheets, (x, y): across the span, half the chord long
SOOT = (0.075, 0.068, 0.060)  # the exhaust's staining
GLASS_SPECULAR = 1.0  # the glass's Specular IOR Level: 0.5 is plain glass's reflection
GLASS_COAT = 1.0  # the cabin panes' coat, as the flight deck's single-face panes have
# Where the exhausts end (#32), along y, the wing engines' and the nose engine's: the ends of the
# wing engines' pipes under their nacelles (engines.nacelle.exhaust()) and of the nose engine's side
# outlets (engines.radial.outlets()). Not imported, as the engines package imports this module;
# blender/engines/test_engines.py checks them against the built pipes. The staining starts behind
# them.
SOOT_AHEAD = (0.80, 3.60)
SOOT_X = 3.41  # the wing engines' pipes' ends, across: the wing's staining is centred behind them
BAND_ROUGH = 0.45  # the band's satin paint, the page's blueprint blue (aircraft.PAPER)
LETTER_ROUGH = 0.50  # the registration's black satin paint
BAND_MARGIN = (0.06, 0.06)  # the band below the cabin windows' foot and above their head
# And below and above the flight deck's side windows: up to the roof's eave, so the strip over
# the windows is painted whole (Robert, 2026-12-10).
DECK_BAND = (0.06, aircraft.HEADER_DEPTH)
DECK_EDGE = 0.004  # ahead of the corner posts the band stops this far under the nose deck's edge
STEP = 0.25  # the band's step up to the flight deck's side windows, along y, forward from BULKHEAD_Y
CUT_AHEAD = 0.02  # the band's 45-degree end: its top corner this far ahead of the corner posts
BAND_TAIL = -9.0  # where the band ends aft, in a point
# Aft of the cabin the band sweeps up into a narrow line under the side's shoulder, which leaves
# the aft fuselage's side clear below it for the registration (Claude's call): its foot rises from
# the cabin's height at SWEEP[0] to SWEEP[1] at SWEEP[2], then runs on to the point.
SWEEP = (-3.0, 2.60, -4.4)
TAIL_POINT = 2.72  # the point's height
REGISTRATION = (-6.2, 0.28)  # its centre along y, and how far its centre is below the band's foot
# there; its width and height are its placard's in flight_deck/instruments.json, which the faces
# script draws it from (one source)
# The mark on the nose (#34; plan, "The mark"): the goose and the name, on both sides, under the side
# windows and the windscreen, from behind the firewall aft. Its centre along y and its height; its
# width and height are its placard's in flight_deck/instruments.json, as the registration's are.
MARK = (2.76, 1.94)
MARK_ROUGH = 0.45  # its satin paint, as the band's
MARK_SOOT = 0.7  # how much of the nose's exhaust staining lies over it, of what lies on the metal
# The fuselage's middle height along it, (y, z), from which the paint tells the outside from the
# inside of the sheet.
MIDDLE = [(-9.8, 2.73), (-8.0, 2.57), (-5.6, 2.37), (-3.4, 2.20), (1.6, 2.15), (4.0, 2.09)]
NOSE_Y = 3.2  # ahead of this the outside also faces forward (the nose)


def piecewise(points, y):
    """The piecewise linear function through points, (y, value) in rising y, at y: flat beyond the
    ends. The same as piecewise_node() builds."""
    v = points[0][1]
    for (y0, v0), (y1, v1) in zip(points, points[1:]):
        v += (v1 - v0) * min(max((y - y0) / (y1 - y0), 0.0), 1.0)
    return v


def band_edges():
    """The band's foot and head along the fuselage, each as (y, z) points in rising y for
    piecewise(), and the line of its forward end: the band is ahead of nothing with y + z greater
    than the returned sum (a 45-degree cut, leaning aft at the top)."""
    from flight_deck.layout import BULKHEAD_Y  # here, not at the top: it imports from aircraft
    from skin.common import cabin_windows
    windows = cabin_windows()
    foot = min(w.z0 for w in windows) - BAND_MARGIN[0]
    head = max(w.z1 for w in windows) + BAND_MARGIN[1]
    deck_foot = aircraft.SIDE_WINDOW[1] - DECK_BAND[0]
    deck_head = aircraft.SIDE_WINDOW[2] + DECK_BAND[1]
    # The step up to the cab's windows starts at the bulkhead (#76): they are higher than they
    # were, and a step centred on it would lift the band's foot into the cabin's first window.
    a, b = BULKHEAD_Y, BULKHEAD_Y + STEP
    low = [(BAND_TAIL, TAIL_POINT), (SWEEP[2], SWEEP[1]), (SWEEP[0], foot), (a, foot), (b, deck_foot)]
    high = [(BAND_TAIL, TAIL_POINT), (SWEEP[0], head), (a, head), (b, deck_head)]
    # Ahead of the corner posts the band keeps to the side, under the nose deck's edge (#76): the
    # deck beside the windscreen is at the band's height, and was painted in triangles by its cut.
    post = aircraft.POSTS[1]
    high += [(post, deck_head)] + [(y, aircraft.cockpit_section(y)[0][2] - DECK_EDGE)
                                   for y in (post + 0.004, post + 0.15, post + 0.30, post + 0.45, aircraft.WINDSCREEN_SILL[0])]
    cut = aircraft.POSTS[1] + CUT_AHEAD + deck_head  # top corner at y POSTS[1] + CUT_AHEAD
    return low, high, cut


def band(x, y, z):
    """1 where the band is painted, 0 elsewhere: the same as the 'livery band' group's nodes."""
    low, high, cut = band_edges()
    return float(abs(x) < 1.0 and BAND_TAIL < y and y + z < cut and piecewise(low, y) <= z <= piecewise(high, y))


def registration_box():
    """The registration's place on each side: (y, z) of its centre, its width and height."""
    y, below = REGISTRATION
    return (y, piecewise(band_edges()[0], y) - below, *_placard('registration'))


def _placard(name):
    """The width and height, in metres, of the paint called name in flight_deck/instruments.json,
    which the faces script draws it from (one source)."""
    import json  # here, not at the top: only this reads the placards
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'flight_deck', 'instruments.json')) as fh:
        plate = next(p for p in json.load(fh)['placards'] if p['id'] == name)
    return plate['w'], plate['h']


def mark_box():
    """The mark's place on each side of the nose: (y, z) of its centre, its width and height."""
    return (*MARK, *_placard('mark_nose'))


def piecewise_node(n, y, points):
    """The nodes for piecewise(points, y): the first value plus one clamped map range a segment."""
    v = points[0][1]
    for (y0, v0), (y1, v1) in zip(points, points[1:]):
        step = n.new('ShaderNodeMapRange', ((0, y), (1, y0), (2, y1), (3, 0.0), (4, v1 - v0)), clamp=True)
        v = n.math('ADD', v, step.outputs[0])
    return v


def _group(name, inputs, outputs):
    """A new shader node group with float or vector sockets, and its Nodes, input and output nodes."""
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    for sock, kind in inputs:
        ng.interface.new_socket(sock, in_out='INPUT', socket_type=f'NodeSocket{kind}')
    for sock, kind in outputs:
        ng.interface.new_socket(sock, in_out='OUTPUT', socket_type=f'NodeSocket{kind}')
    gin = ng.nodes.new('NodeGroupInput')
    gout = ng.nodes.new('NodeGroupOutput')
    return ng, aircraft.Nodes(ng), gin, gout


def band_group():
    """The node group 'livery band': from a point in the airframe's frame ('Position'), 'Band', 1
    in the band and 0 outside it, with hard edges, as paint has. A mask in height along the
    fuselage, so it follows the ridges: from the cabin windows' foot to their head (they cut
    through it), stepping up at the bulkhead to run through the flight deck's side windows and
    ending ahead of them in a 45-degree cut; aft, sweeping up into a line that runs to a point.
    Only on the fuselage (|x| < 1). Made once."""
    ng = bpy.data.node_groups.get('livery band')
    if ng:
        return ng
    ng, n, gin, gout = _group('livery band', [('Position', 'Vector')], [('Band', 'Float')])
    low, high, cut = band_edges()
    xyz = n.new('ShaderNodeSeparateXYZ', ((0, gin.outputs['Position']),))
    x, y, z = xyz.outputs
    inside = n.math('LESS_THAN', n.math('ABSOLUTE', x), 1.0)
    inside = n.math('MULTIPLY', inside, n.math('GREATER_THAN', y, BAND_TAIL))
    inside = n.math('MULTIPLY', inside, n.math('LESS_THAN', n.math('ADD', y, z), cut))
    inside = n.math('MULTIPLY', inside, n.math('LESS_THAN', piecewise_node(n, y, low), z))
    inside = n.math('MULTIPLY', inside, n.math('GREATER_THAN', piecewise_node(n, y, high), z))
    ng.links.new(inside, gout.inputs['Band'])
    return ng


def registration_group():
    """The node group 'livery registration': from a point in the airframe's frame ('Position'),
    the registration image's coordinates ('Vector', u and v from 0 to 1 over the image) projected
    along x onto both sides, and 'Inside', 1 on its box on the fuselage. The image reads left to
    right seen from either side, never mirrored: u runs aft on the port side, forward on the
    starboard. Made once."""
    return _side_group('livery registration', registration_box)


def mark_group():
    """The node group 'livery mark' (#34): as the registration's, for the mark's box on the nose.
    Each side has its own image, the starboard's with the goose mirrored at the name's other end,
    so the goose flies forward ahead of the name on both. Made once."""
    return _side_group('livery mark', mark_box)


def _side_group(name, box):
    """A node group that projects an image along x onto both sides of the fuselage, over box():
    'Vector' and 'Inside', as registration_group() describes. Made once."""
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng, n, gin, gout = _group(name, [('Position', 'Vector')],
                              [('Vector', 'Vector'), ('Inside', 'Float')])
    yc, zc, w, h = box()
    xyz = n.new('ShaderNodeSeparateXYZ', ((0, gin.outputs['Position']),))
    x, y, z = xyz.outputs
    u = n.math('ADD', 0.5, n.math('MULTIPLY', n.math('SIGN', x), n.math('DIVIDE', n.math('SUBTRACT', y, yc), w)))
    v = n.math('ADD', 0.5, n.math('DIVIDE', n.math('SUBTRACT', z, zc), h))
    inside = n.math('LESS_THAN', n.math('ABSOLUTE', x), 1.0)
    for t in (u, v):
        on = n.math('MULTIPLY', n.math('GREATER_THAN', t, 0.0), n.math('LESS_THAN', t, 1.0))
        inside = n.math('MULTIPLY', inside, on)
    ng.links.new(n.xyz(u, v, 0.0), gout.inputs['Vector'])
    ng.links.new(inside, gout.inputs['Inside'])
    return ng


def _image(n, file, colour, need_faces):
    """An image node for a file in the faces folder (flight_deck.FACES, or PANEL_FACES), clipped
    outside the image. If the file is missing (the faces not drawn: npm run faces), an error with
    need_faces, as for a full build, as a missing instrument face is (flight_deck.Deck); else
    None, with a warning, for a preview."""
    import flight_deck  # here, not at the top: it imports from aircraft
    path = os.path.join(os.path.normpath(os.environ.get('PANEL_FACES') or flight_deck.FACES), file)
    if not os.path.exists(path):
        if need_faces:
            raise RuntimeError(f'no {path}: draw the registration and the mark first (npm run faces)')
        print(f'skin: no {path}, so the skin is not painted with it (npm run faces)')
        return None
    node = n.new('ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
    node.image = bpy.data.images.load(path, check_existing=True)
    node.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    return node


def _metal(name, inside_rgb=None, need_faces=True, band=True):
    """The skin's metal and its livery, as material name (plan, "The metal"): Alclad, a little
    brighter and smoother than the structure's duralumin, each sheet's tone and roughness a little
    its own (a cell noise at the sheets' size, PANEL), a faint rolling grain along the ridges (every
    ridge runs fore and aft, so along y), light wear (dull patches; fingerprints round the cabin
    door and its step; exhaust staining behind the wing engines on the wing's underside and behind
    the nose engine on the nose's lower sides), the blue band, the registration and the mark on the
    nose (#34), painted on the outside only. With inside_rgb, the inside of the sheet is that satin
    paint instead. Without band, the band is left off: the windscreen's frame is bare metal to its
    ends (#76).
    need_faces makes a missing registration or mark image an error (_image())."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*ALCLAD, 1)
    nt = m.node_tree
    n = aircraft.Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    pos = n.new('ShaderNodeTexCoord').outputs['Object']
    sep = n.new('ShaderNodeSeparateXYZ', ((0, pos),))
    x, y, z = sep.outputs
    ax = n.math('ABSOLUTE', x)
    # The face's normal in the airframe's frame, on the side seen (Cycles turns it to the eye).
    normal = n.new('ShaderNodeVectorTransform', ((0, n.new('ShaderNodeNewGeometry').outputs['True Normal']),),
                   vector_type='NORMAL', convert_from='WORLD', convert_to='OBJECT').outputs[0]
    nz = n.new('ShaderNodeSeparateXYZ', ((0, normal),)).outputs[2]

    # The sheets: a number from 0 to 1 for each, seams over the heavy frames.
    y0 = aircraft.frame_ys()[0]
    cell = n.new('ShaderNodeVectorMath', ((0, pos), (1, (0.3, -y0, 0.0))), operation='ADD').outputs[0]
    cell = n.new('ShaderNodeVectorMath', ((0, cell), (1, PANEL)), operation='DIVIDE').outputs[0]
    cell = n.new('ShaderNodeVectorMath', ((0, cell),), operation='FLOOR').outputs[0]
    sheet = n.new('ShaderNodeTexWhiteNoise', ((0, cell),), noise_dimensions='3D').outputs['Value']
    # On the wing the sheets are strips across the span, running fore and aft with the ridges
    # (WING_PANEL), the upper face's apart from the lower's, not cells in height, which would
    # chequer it where its faces slope through them.
    wcell = n.xyz(n.math('FLOOR', n.math('DIVIDE', n.math('ADD', x, 0.3), WING_PANEL[0])),
                  n.math('FLOOR', n.math('DIVIDE', n.math('SUBTRACT', y, y0), WING_PANEL[1])),
                  n.math('ADD', n.math('GREATER_THAN', nz, 0.0), 7.0))
    wsheet = n.new('ShaderNodeTexWhiteNoise', ((0, wcell),), noise_dimensions='3D').outputs['Value']
    sheet = n.mix(sheet, wsheet, n.math('GREATER_THAN', z, aircraft.WING_LOW - 0.01))
    # The rolling grain: fine streaks along y.
    grain = n.noise(n.xyz(n.math('MULTIPLY', x, 900.0), n.math('MULTIPLY', y, 4.0), n.math('MULTIPLY', z, 900.0)),
                    1.0, detail=3.0)
    tone = n.noise(pos, 0.8, detail=2.0)
    # Dull patches: the oxide's slow blotches.
    dull = n.math('MULTIPLY', n.ramp(n.noise(pos, 1.6, detail=4.0, roughness=0.6), 0.56, 0.72), 0.8)
    # Fingerprints round the cabin door and its step, on the starboard side.
    door = n.math('MULTIPLY', n.math('GREATER_THAN', x, 0.3),
                  n.band(y, aircraft.DOOR[0], aircraft.DOOR[1], 0.35))
    door = n.math('MULTIPLY', door, n.band(z, 1.0, 2.3, 0.25))
    voro = n.new('ShaderNodeTexVoronoi', ((0, pos), (2, 38.0), (5, 0.8)), voronoi_dimensions='3D')
    prints = n.math('SUBTRACT', 1.0, n.ramp(voro.outputs['Distance'], 0.12, 0.32))
    prints = n.math('MULTIPLY', prints, n.ramp(n.noise(pos, 7.0, detail=2.0), 0.55, 0.68))
    prints = n.math('MULTIPLY', prints, door)
    # Exhaust: streaks along y behind the wing engines under the wing (faces facing down), and
    # behind the nose engine along the nose's lower sides.
    streak = n.noise(n.xyz(n.math('MULTIPLY', x, 14.0), n.math('MULTIPLY', y, 0.6), n.math('MULTIPLY', z, 14.0)),
                     1.0, detail=4.0, roughness=0.55)
    streak = n.ramp(streak, 0.38, 0.7)
    wing = n.math('MULTIPLY', n.band(ax, SOOT_X - 0.25, SOOT_X + 0.25, 0.25),
                  n.ramp(n.math('MULTIPLY', nz, -1.0), 0.3, 0.6))
    # Each only behind its engine's exhaust, heaviest there and fading aft: none ahead of where the
    # exhaust ends (SOOT_AHEAD).
    wing = n.math('MULTIPLY', wing, n.ramp(y, -1.2, SOOT_AHEAD[0] + 0.25))
    wing = n.math('MULTIPLY', wing, n.math('SUBTRACT', 1.0, n.ramp(y, SOOT_AHEAD[0], SOOT_AHEAD[0] + 0.15)))
    nose = n.math('MULTIPLY', n.band(z, 1.3, 1.80, 0.25), n.ramp(ax, 0.2, 0.4))
    nose = n.math('MULTIPLY', nose, n.ramp(y, 0.8, SOOT_AHEAD[1] - 0.25))
    nose = n.math('MULTIPLY', nose, n.math('SUBTRACT', 1.0, n.ramp(y, SOOT_AHEAD[1], SOOT_AHEAD[1] + 0.15)))
    soot = n.math('MULTIPLY', streak, n.math('MAXIMUM', wing, nose))
    soot = n.math('MULTIPLY', soot, 0.6)

    colour = n.scale((*ALCLAD, 1), n.math('ADD', 0.985, n.math('ADD', n.math('MULTIPLY', sheet, SHEET_TONE),
                                                                n.math('MULTIPLY', tone, 0.01))))
    colour = n.scale(colour, n.math('SUBTRACT', 1.0, n.math('ADD', n.math('MULTIPLY', dull, DULL[0]),
                                                            n.math('MULTIPLY', prints, 0.04))))
    colour = n.mix(colour, SOOT, soot)
    rough = n.math('ADD', ROUGH[0], n.math('MULTIPLY', sheet, ROUGH[1] - ROUGH[0]))
    rough = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', grain, 0.5), 0.04))
    rough = n.math('ADD', rough, n.math('MULTIPLY', dull, DULL[1]))
    rough = n.mix(rough, 0.45, n.math('MULTIPLY', prints, 0.7))
    rough = n.mix(rough, 0.55, soot)
    metallic = n.math('SUBTRACT', 1.0, n.math('MULTIPLY', soot, 0.4))
    anisotropic = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, dull), 0.3)

    # Outside or inside: the face seen faces away from the fuselage's middle line (and forward at
    # the nose), so paint lands on the outside of the sheet only.
    middle = n.xyz(0.0, n.math('MINIMUM', y, NOSE_Y), piecewise_node(n, y, MIDDLE))
    out = n.new('ShaderNodeVectorMath', ((0, pos), (1, middle)), operation='SUBTRACT').outputs[0]
    out = n.new('ShaderNodeVectorMath', ((0, out),), operation='NORMALIZE').outputs[0]
    facing = n.new('ShaderNodeVectorMath', ((0, normal), (1, out)), operation='DOT_PRODUCT').outputs['Value']
    outside = n.math('GREATER_THAN', facing, 0.05)

    band_node = n.new('ShaderNodeGroup', ((0, pos),), node_tree=band_group())
    if band:
        paint = n.math('MULTIPLY', band_node.outputs['Band'], outside)
        colour = n.mix(colour, srgb(aircraft.PAPER), paint)
        rough = n.mix(rough, BAND_ROUGH, paint)
        metallic = n.mix(metallic, 0.0, paint)
        anisotropic = n.mix(anisotropic, 0.0, paint)

    reg = n.new('ShaderNodeGroup', ((0, pos),), node_tree=registration_group())
    ink = _image(n, 'registration.png', True, need_faces)
    mask = _image(n, 'registration-paint.png', False, need_faces)
    if ink and mask:
        n.put(ink.inputs['Vector'], reg.outputs['Vector'])
        n.put(mask.inputs['Vector'], reg.outputs['Vector'])
        letters = n.math('MULTIPLY', n.math('MULTIPLY', mask.outputs['Color'], reg.outputs['Inside']), outside)
        colour = n.mix(colour, ink.outputs['Color'], letters)
        rough = n.mix(rough, LETTER_ROUGH, letters)
        metallic = n.mix(metallic, 0.0, letters)
        anisotropic = n.mix(anisotropic, 0.0, letters)

    # The mark on the nose (#34): each side's own image, the exhaust's staining over its paint.
    mark = n.new('ShaderNodeGroup', ((0, pos),), node_tree=mark_group())
    sides = [(_image(n, f'{name}.png', True, need_faces), _image(n, f'{name}-paint.png', False, need_faces))
             for name in ('mark_nose', 'mark_nose_starboard')]
    if all(ink and mask for ink, mask in sides):
        for ink, mask in sides:
            n.put(ink.inputs['Vector'], mark.outputs['Vector'])
            n.put(mask.inputs['Vector'], mark.outputs['Vector'])
        starboard = n.math('GREATER_THAN', x, 0.0)
        ink = n.mix(sides[0][0].outputs['Color'], sides[1][0].outputs['Color'], starboard)
        mask = n.mix(sides[0][1].outputs['Color'], sides[1][1].outputs['Color'], starboard)
        painted = n.math('MULTIPLY', n.math('MULTIPLY', mask, mark.outputs['Inside']), outside)
        stained = n.math('MULTIPLY', soot, MARK_SOOT)
        colour = n.mix(colour, n.mix(ink, SOOT, stained), painted)
        rough = n.mix(rough, n.mix(MARK_ROUGH, 0.55, stained), painted)
        metallic = n.mix(metallic, 0.0, painted)
        anisotropic = n.mix(anisotropic, 0.0, painted)

    if inside_rgb is not None:  # the flight deck's paint inside (#30's grey)
        inner = n.math('SUBTRACT', 1.0, outside)
        colour = n.mix(colour, tuple(inside_rgb), inner)
        rough = n.mix(rough, deck.FINISHES['grey_paint'][1], inner)
        metallic = n.mix(metallic, 0.0, inner)
        anisotropic = n.mix(anisotropic, 0.0, inner)

    n.put(bsdf.inputs['Base Color'], colour)
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Metallic'], metallic)
    n.put(bsdf.inputs['Anisotropic'], anisotropic)
    along = n.new('ShaderNodeVectorTransform', ((0, (0.0, 1.0, 0.0)),), vector_type='VECTOR',
                  convert_from='OBJECT', convert_to='WORLD').outputs[0]
    n.put(bsdf.inputs['Tangent'], along)
    bump = n.new('ShaderNodeBump', (('Strength', 0.04), ('Distance', 0.0002), ('Height', grain)))
    n.put(bsdf.inputs['Normal'], bump.outputs[0])
    return m


def skin(need_faces=True):
    """The outside metal, with the band and the registration (_metal()); clear from inside
    (aircraft.outside_only()), as the smooth skin was."""
    return aircraft.outside_only(_metal('skin metal', need_faces=need_faces))


def deck_skin(need_faces=True):
    """The flight deck's skin: the same metal and band outside, and inside the flight deck's grey
    paint (#30, flight_deck.materials 'grey_paint'), as the reference photograph's walls are."""
    return _metal('skin deck metal', inside_rgb=aircraft.deck_paint(), need_faces=need_faces)


def frame_metal(need_faces=True):
    """The windscreen's frame outside (#76): the skin's metal without the band, so the header is
    one bare piece out to the ends of the panes' overhangs, which stand in the band's height."""
    return _metal('skin frame metal', need_faces=need_faces, band=False)


def glass():
    """The panes (plan, "The glass"): window glass, Principled with transmission 1 and IOR 1.52 on
    a pane of two faces (marked by glazing.THICK, as the cabin windows' are), so it refracts as a
    real pane does. A pane of a single face (the flight deck's windscreen and roof panes,
    #30) would bend every ray through it for good, so there the transmission's IOR is 1 and a coat
    at 1.52 gives its surface glass's reflection. Faintly green, more so at grazing angles, as
    glass is through more of its thickness, and a little grey through it, as old plate glass is.
    Its reflection is stronger than plain glass's (Specular IOR Level, and a coat on the cabin's
    panes too), so from outside it reflects more than it shows, rising towards grazing angles as
    glass does (Robert, 2026-12-08). A faint, fine film of dust, and fainter streaks running down
    it, raise its roughness to at most 0.07 and haze its colour a little: a film, not drops.
    Both faces render. Shadow rays see it
    as clear, a little green: refracting glass would leave the cabin and the flight deck unlit
    behind it."""
    from .glazing import THICK
    m = bpy.data.materials.new('skin glass')
    m.diffuse_color = (0.9, 0.95, 0.92, 0.1)
    nt = m.node_tree
    n = aircraft.Nodes(nt)
    bsdf = nt.nodes['Principled BSDF']
    thick = n.new('ShaderNodeAttribute', attribute_name=THICK, attribute_type='GEOMETRY').outputs['Fac']
    ior = n.new('ShaderNodeMapRange', ((0, thick), (1, 0.0), (2, 1.0), (3, 1.0), (4, 1.52)), clamp=True)
    # A film of dust: fine, soft and faint, thicker in patches; and fainter streaks running down.
    obj = n.new('ShaderNodeTexCoord').outputs['Object']
    xyz = n.new('ShaderNodeSeparateXYZ', ((0, obj),)).outputs
    film = n.math('MULTIPLY', n.ramp(n.noise(obj, 900.0, detail=2.0), 0.35, 0.75),
                  n.ramp(n.noise(obj, 6.0, detail=2.0), 0.3, 0.8))
    runs = n.xyz(*(n.math('MULTIPLY', xyz[i], k) for i, k in ((0, 60.0), (1, 60.0), (2, 3.0))))  # long down
    streaks = n.ramp(n.noise(runs, 1.0, detail=2.0), 0.58, 0.8)
    dust = n.math('MULTIPLY', n.math('MAXIMUM', film, n.math('MULTIPLY', streaks, 0.5)), 0.5)
    rough = n.math('ADD', 0.02, n.math('MULTIPLY', dust, 0.10))
    facing = n.new('ShaderNodeLayerWeight', ((0, 0.5),)).outputs['Facing']
    tint = n.mix((0.84, 0.86, 0.85), (0.70, 0.80, 0.75), n.ramp(facing, 0.3, 1.0))
    n.put(bsdf.inputs['Base Color'], n.mix(tint, (0.80, 0.79, 0.76), n.math('MULTIPLY', dust, 0.2)))
    n.put(bsdf.inputs['Specular IOR Level'], GLASS_SPECULAR)
    n.put(bsdf.inputs['Transmission Weight'], 1.0)
    n.put(bsdf.inputs['IOR'], ior.outputs[0])
    n.put(bsdf.inputs['Roughness'], rough)
    n.put(bsdf.inputs['Coat Weight'], n.math('SUBTRACT', 1.0, n.math('MULTIPLY', thick, 1.0 - GLASS_COAT)))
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
    m = aircraft.material('skin window frame', (0.70, 0.71, 0.72))
    n = aircraft.Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    vary = n.noise(n.new('ShaderNodeTexCoord').outputs['Object'], 3.0, detail=1.0)  # 0 to 1, slowly
    tone = n.math('ADD', 0.94, n.math('MULTIPLY', vary, 0.12))
    n.put(bsdf.inputs['Base Color'], n.scale((0.70, 0.71, 0.72, 1.0), tone))
    n.put(bsdf.inputs['Metallic'], 1.0)
    n.put(bsdf.inputs['Roughness'], n.math('ADD', 0.26, n.math('MULTIPLY', vary, 0.12)))
    return m


MAKERS = {'skin': skin, 'deck_skin': deck_skin, 'frame_metal': frame_metal, 'glass': glass, 'window_frame': window_frame}
NAMES = {'skin': 'skin metal', 'deck_skin': 'skin deck metal', 'frame_metal': 'skin frame metal', 'glass': 'skin glass',
         'window_frame': 'skin window frame'}


def make(need_faces=True):
    """The skin's materials by key, each made once: later calls in the same scene return the same
    materials. need_faces makes a missing registration image an error, as for a full build."""
    faces = {'skin', 'deck_skin', 'frame_metal'}
    return {key: bpy.data.materials.get(NAMES[key]) or (MAKERS[key](need_faces) if key in faces else MAKERS[key]())
            for key in MAKERS}
