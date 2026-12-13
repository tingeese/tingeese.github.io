"""The skin's materials (#31): the outside metal with the blue band, the registration (on the aft
fuselage, and on the top of the starboard wing, #114) and the mark on the nose (#34) (skin()),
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
# The registration on the top of the starboard wing (#114; plan, "The registration on the right
# wing"): its centre (x, y), projected straight down onto the wing's upper face. Its size is its
# placard's, registration_wing in flight_deck/instruments.json: 7.0 m by 1.4 m, capitals 1.29 m,
# large as the period's wing numbers were (Claude's call, for Robert to confirm). The chord's room
# is least at the box's outboard end, which is just inside the aileron's (x 10.75), short of the
# tip's rounding; there it is midway between the smooth leading edge and the cove, with about
# 0.13 m to spare each side. It runs inboard past the aileron's inboard end, over the centre
# section, where the chord is longer and there is no cove.
WING_REGISTRATION = (7.25, 0.69)
WING_UP = 0.5  # the face's normal points up at least this much: the wing's upper face, not its underside
# The mark on the nose (#34; plan, "The mark"): the goose and the name, on both sides, under the side
# windows and the windscreen, from behind the firewall aft. Its centre along y and its height; its
# width and height are its placard's in flight_deck/instruments.json, as the registration's are.
MARK = (2.76, 1.94)
MARK_ROUGH = 0.45  # its satin paint, as the band's
MARK_SOOT = 0.7  # how much of the nose's exhaust staining lies over it, of what lies on the metal

# The finish (#112; plan, "The skin's finish"): the bare metal weathered towards a galvanized look,
# duller and less perfect, every part of it at centimetre scale so that F still reads as one metal.
# FINISH is its strength, the one number to change to make it more or less so: 0 is the smooth
# metal of #31 (2026-12-08), and every amount below is at FINISH 1 and in proportion to it. 1 was
# Claude's pick from stills at 0, 1 and 1.6 (1.6 goes flat and chalky); Robert adjusts it by this
# number (Robert, 2026-12-12). The film dulls the metal mostly by darkening it, with little added
# roughness and little metallic taken off: a rougher bright sheet spreads the sun's highlight over
# the whole of it and reads at F as white paint, its corrugation gone (Claude's call, from stills).
FINISH = 1.0
COWL_FINISH = 0.6  # the cowlings' share of it: one step less, and spun, so not spangled (Claude's call)
ROUGHER = 0.08  # roughness added to every sheet
SPANGLE = (40.0, 0.07, 0.05)  # its cells per metre (25 mm flakes), and each flake's tone and roughness, either way
OXIDE_RGB = (0.40, 0.405, 0.40)  # the oxide film's grey, darker than the metal
OXIDE = (0.60, 0.12, 0.04)  # at its thickest: its share of the colour, metallic taken off, roughness added
OXIDE_FLOOR = 0.40  # the film's thinnest, as a share of its thickest: some everywhere, heavier in blotches
OXIDE_FINE = 0.2  # the finer blotches' share of the film, the rest a hand across
DIRT_RGB = (0.20, 0.19, 0.17)  # the dirt in the corrugation's troughs
DIRT = (0.25, 0.15, 0.40)  # at the bottom of a trough: its share of the colour, roughness added, metallic taken off
STAIN_RGB = (0.30, 0.27, 0.22)  # the grime run aft from each lap
STAIN = (0.25, 0.10)  # at the lap's edge: its share of the colour, roughness added
LAP_RUN = 0.30  # how far aft of its lap the staining runs out, in metres
WAVE = (3.5, 0.0005)  # the smooth sheet's waviness: its waves per metre, and their height either way in metres
ANISO_CUT = 0.6  # the rolling grain's sheen taken off, at its fullest: the long highlights it draws go
TROUGH = (0.006, 0.03)  # the troughs by Cycles' pointiness, from this far below flat (0.5) to the bottom
# The wing's quilting (#113; plan, "The wing's dimples"): the sheet dips a little along every rib
# and spar it is riveted to, and lies flat between them. QUILT is its depth on a line, the one
# number to change to make it more or less so; it is a bump, in the material, not geometry.
QUILT = 0.004  # metres, on the smooth leading edge: Claude's pick from stills at D and F at 0, 3, 5 and 8 mm
QUILT_WIDTH = 0.06  # metres: it falls to nothing this far either side of a line
QUILT_CORRUGATED = 0.5  # its share of QUILT on the corrugated sheet, which is stiffer across the ridges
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


def wing_registration_box():
    """The wing's registration's place on the top of the starboard wing (#114): (x, y) of its
    centre, its width (across the span) and height (along the chord)."""
    return (*WING_REGISTRATION, *_placard('registration_wing'))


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


def wing_registration_group():
    """The node group 'livery wing registration' (#114): from a point in the airframe's frame
    ('Position') and the face's normal there, on the side seen ('Normal'), the image's coordinates
    ('Vector') projected straight down onto the top of the starboard wing, and 'Inside', 1 on its
    box on the wing's upper face. u runs outboard and v forward, so seen from above and behind, as
    at F, it reads left to right, never mirrored, the letters' tops towards the leading edge. Not on
    the underside (the normal points down there), the port wing (outside the box) or anything
    below the wing. Made once."""
    ng = bpy.data.node_groups.get('livery wing registration')
    if ng:
        return ng
    ng, n, gin, gout = _group('livery wing registration', [('Position', 'Vector'), ('Normal', 'Vector')],
                              [('Vector', 'Vector'), ('Inside', 'Float')])
    xc, yc, w, h = wing_registration_box()
    x, y, z = n.new('ShaderNodeSeparateXYZ', ((0, gin.outputs['Position']),)).outputs
    nz = n.new('ShaderNodeSeparateXYZ', ((0, gin.outputs['Normal']),)).outputs[2]
    u = n.math('ADD', 0.5, n.math('DIVIDE', n.math('SUBTRACT', x, xc), w))
    v = n.math('ADD', 0.5, n.math('DIVIDE', n.math('SUBTRACT', y, yc), h))
    inside = n.math('MULTIPLY', n.math('GREATER_THAN', z, aircraft.WING_LOW - 0.01), n.math('GREATER_THAN', nz, WING_UP))
    for t in (u, v):
        on = n.math('MULTIPLY', n.math('GREATER_THAN', t, 0.0), n.math('LESS_THAN', t, 1.0))
        inside = n.math('MULTIPLY', inside, on)
    ng.links.new(n.xyz(u, v, 0.0), gout.inputs['Vector'])
    ng.links.new(inside, gout.inputs['Inside'])
    return ng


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


def finish_group():
    """The node group 'skin finish' (#112): the bare metal weathered, from the metal as it was
    ('Color', 'Roughness', 'Metallic', 'Anisotropic') to the same, finished, with the flakes'
    turn for 'Anisotropic Rotation' ('Rotation') and the sheet's waviness in metres for a bump
    ('Height'). 'Strength' sets it all, 0 leaving the metal as it was (the materials give it
    FINISH); 'Spangle' is the share of the spangle (the cowls, spun, have none); 'Trough' is how
    deep in a corrugation's trough the point is and 'Lap' how much of a lap's staining reaches it,
    both 0 to 1, worked out by the material. 'Position' is where the noises are read. Every
    noise is at centimetre scale, or finer, so that F, where a metre is some 36 pixels, still
    reads as one metal. Made once."""
    ng = bpy.data.node_groups.get('skin finish')
    if ng:
        return ng
    ng, n, gin, gout = _group('skin finish', [('Color', 'Color'), ('Roughness', 'Float'), ('Metallic', 'Float'),
                                              ('Anisotropic', 'Float'), ('Position', 'Vector'), ('Strength', 'Float'),
                                              ('Spangle', 'Float'), ('Trough', 'Float'), ('Lap', 'Float')],
                              [('Color', 'Color'), ('Roughness', 'Float'), ('Metallic', 'Float'),
                               ('Anisotropic', 'Float'), ('Rotation', 'Float'), ('Height', 'Float')])
    i = gin.outputs
    pos, s = i['Position'], i['Strength']
    # The spangle: flakes about 25 mm across, each its own tone, roughness and turn of the grain.
    voro = n.new('ShaderNodeTexVoronoi', ((0, pos), (2, SPANGLE[0])), voronoi_dimensions='3D', name='spangle')
    flake = n.new('ShaderNodeTexWhiteNoise', ((0, voro.outputs['Position']),), noise_dimensions='3D',
                  name='spangle flake').outputs['Value']
    flake = n.math('MULTIPLY', n.math('SUBTRACT', flake, 0.5), n.math('MULTIPLY', s, i['Spangle']))  # -0.5 to 0.5
    # The oxide film: some everywhere, heavier in blotches a hand across and finer.
    blot = n.math('ADD', n.math('MULTIPLY', n.new('ShaderNodeTexNoise', ((0, pos), (2, 6.0), (3, 3.0), (4, 0.6)),
                                                    name='oxide').outputs[0], 1 - OXIDE_FINE),
                  n.math('MULTIPLY', n.new('ShaderNodeTexNoise', ((0, pos), (2, 24.0), (3, 2.0)),
                                           name='oxide fine').outputs[0], OXIDE_FINE))
    film = n.math('MULTIPLY', n.mix(OXIDE_FLOOR, 1.0, n.ramp(blot, 0.42, 0.62)), s)
    # The dirt in the troughs, patchy along them.
    patchy = n.new('ShaderNodeTexNoise', ((0, pos), (2, 9.0), (3, 2.0)), name='dirt').outputs[0]
    dirt = n.math('MULTIPLY', n.math('MULTIPLY', i['Trough'], n.mix(0.5, 1.0, n.ramp(patchy, 0.35, 0.65))), s)
    lap = n.math('MULTIPLY', i['Lap'], s)

    colour = n.scale(i['Color'], n.math('ADD', 1.0, n.math('MULTIPLY', flake, 2 * SPANGLE[1])))
    colour = n.mix(colour, OXIDE_RGB, n.math('MULTIPLY', film, OXIDE[0]))
    colour = n.mix(colour, STAIN_RGB, n.math('MULTIPLY', lap, STAIN[0]))
    colour = n.mix(colour, DIRT_RGB, n.math('MULTIPLY', dirt, DIRT[0]))
    rough = n.math('ADD', i['Roughness'], n.math('MULTIPLY', s, ROUGHER))
    rough = n.math('ADD', rough, n.math('MULTIPLY', flake, 2 * SPANGLE[2]))
    rough = n.math('ADD', rough, n.math('MULTIPLY', film, OXIDE[2]))
    rough = n.math('ADD', rough, n.math('MULTIPLY', lap, STAIN[1]))
    rough = n.math('ADD', rough, n.math('MULTIPLY', dirt, DIRT[1]), clamp=True)
    metallic = n.math('SUBTRACT', i['Metallic'], n.math('MULTIPLY', film, OXIDE[1]))
    metallic = n.math('SUBTRACT', metallic, n.math('MULTIPLY', dirt, DIRT[2]), clamp=True)
    # The rolling grain's sheen, which draws long sharp highlights along the leading edge, mostly
    # goes under the film.
    aniso = n.mix(i['Anisotropic'], 0.0, n.math('MULTIPLY', s, ANISO_CUT))
    # The waviness: sheet beaten and riveted to shape is never quite flat.
    wave = n.new('ShaderNodeTexNoise', ((0, pos), (2, WAVE[0]), (3, 1.0)), name='wave').outputs[0]
    height = n.math('MULTIPLY', n.math('SUBTRACT', wave, 0.5), n.math('MULTIPLY', s, 2 * WAVE[1]))

    for name, v in (('Color', colour), ('Roughness', rough), ('Metallic', metallic), ('Anisotropic', aniso),
                    ('Rotation', flake), ('Height', height)):
        ng.links.new(v, gout.inputs[name])
    return ng


def quilting_group():
    """The node group 'skin quilting' (#113): from a point in the airframe's frame ('Position'),
    'Height', in metres, for a bump: -QUILT * the line's share on a rib's or a spar's line, rising
    to 0 QUILT_WIDTH either side of it as (1 - distance / QUILT_WIDTH) squared, so steepest on the
    line itself, and 0 everywhere else. On the wing only, as
    aircraft.wing_at() lays it out: its leading edge and chord by span, so the chord share of the
    point; the spars at their shares (aircraft.SPARS) out to where the tips round off, and the ribs
    at aircraft.wing_rib_xs(), on the ailerons too, whose ribs are at the same stations. Full on
    the smooth leading edge, where the nose ribs pull the sheet in, and QUILT_CORRUGATED of it on
    the corrugation. Not on the wing-root fairing, the same metal, under the wing's root. Made
    once."""
    ng = bpy.data.node_groups.get('skin quilting')
    if ng:
        return ng
    ng, n, gin, gout = _group('skin quilting', [('Position', 'Vector')], [('Height', 'Float')])
    xyz = n.new('ShaderNodeSeparateXYZ', ((0, gin.outputs['Position']),))
    x, y, z = xyz.outputs
    ax = n.math('ABSOLUTE', x)
    half = aircraft.SPAN / 2
    ribs = aircraft.wing_rib_xs()
    end, bay = ribs[-1], ribs[1] - ribs[0]
    # The chord and its share, as wing_at() has them inboard of the tips' rounding.
    chord = piecewise_node(n, ax, [(aircraft.CENTRE, aircraft.WING_CHORD), (half, aircraft.TIP_CHORD)])
    y_le = n.math('ADD', aircraft.WING_LE - aircraft.STRAIGHT * aircraft.WING_CHORD,
                  n.math('MULTIPLY', chord, aircraft.STRAIGHT))
    share = n.math('DIVIDE', n.math('SUBTRACT', y_le, y), chord)
    # How near the spars' and the ribs' lines, in metres, and each line's pull.
    spar = None
    for s in aircraft.SPARS:
        d = n.math('ABSOLUTE', n.math('SUBTRACT', share, s))
        spar = d if spar is None else n.math('MINIMUM', spar, d)
    spar = n.math('MULTIPLY', spar, chord)
    rib = n.math('ADD', n.math('DIVIDE', n.math('SUBTRACT', x, ribs[0]), bay), 0.5)
    rib = n.math('MULTIPLY', n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', rib), 0.5)), bay)
    def crease(d):
        # (1 - d / QUILT_WIDTH) squared: steepest on the line, where the rivets pull the sheet
        # down, so the highlight kinks there, and flattening out to nothing at QUILT_WIDTH.
        t = n.new('ShaderNodeMapRange', ((0, d), (1, 0.0), (2, QUILT_WIDTH)), clamp=True).outputs[0]
        return n.math('POWER', n.math('SUBTRACT', 1.0, t), 2.0)

    pull = n.math('MAXIMUM', n.math('MULTIPLY', crease(spar), n.math('LESS_THAN', ax, end)),
                  n.math('MULTIPLY', crease(rib), n.math('LESS_THAN', ax, end + bay / 2)))
    # Full on the smooth leading edge, less on the corrugation, where the skin's corrugation ramps in.
    from skin.wing import FAIRING, NOSE, _fairing_outline  # here, not at the top, as band_edges() imports
    lead = n.new('ShaderNodeMapRange', ((0, share), (1, NOSE[0]), (2, NOSE[1]), (3, 1.0), (4, QUILT_CORRUGATED)),
                 clamp=True).outputs[0]
    # On the wing alone: above the cabin roof (as the metal's wing sheets are), across its chord
    # and inside its span.
    on = n.math('MULTIPLY', n.math('GREATER_THAN', z, aircraft.WING_LOW - 0.01), n.math('LESS_THAN', ax, half))
    on = n.math('MULTIPLY', on, n.math('GREATER_THAN', share, -0.05))
    on = n.math('MULTIPLY', on, n.math('LESS_THAN', share, 1.05))
    # But not on the wing-root fairing, which is the same metal: it lies under the wing over the
    # fuselage, below the leading edge's height, where the wing's own underside is hidden by it
    # and the cabin roof.
    side = max(abs(px) for px, _ in _fairing_outline(FAIRING[1])) + 0.02
    under = n.math('MULTIPLY', n.math('LESS_THAN', ax, side),
                   n.math('LESS_THAN', z, aircraft.wing_point(0.0, 0.0, 'upper').z))
    on = n.math('MULTIPLY', on, n.math('SUBTRACT', 1.0, under))
    height = n.math('MULTIPLY', n.math('MULTIPLY', pull, lead), n.math('MULTIPLY', on, -QUILT))
    ng.links.new(height, gout.inputs['Height'])
    return ng


def finish(n, pos, colour, rough, metallic, anisotropic, strength, spangle=1.0, trough=0.0, lap=0.0):
    """The finish (finish_group()) on a material's metal, in its Nodes n: the group's node, whose
    outputs are the finished metal. strength is a number (FINISH, or the cowls' share of it), so
    the material says what it takes."""
    node = n.new('ShaderNodeGroup', node_tree=finish_group())
    for name, v in (('Color', colour), ('Roughness', rough), ('Metallic', metallic), ('Anisotropic', anisotropic),
                    ('Position', pos), ('Strength', strength), ('Spangle', spangle), ('Trough', trough), ('Lap', lap)):
        n.put(node.inputs[name], v)
    return node


def wave_bump(n, height, normal):
    """A bump for the finish's waviness ('Height', in metres), after the bump normal if there is
    one."""
    bump = n.new('ShaderNodeBump', (('Strength', 1.0), ('Distance', 1.0), ('Height', height)))
    if normal is not None:
        n.put(bump.inputs['Normal'], normal)
    return bump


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


def _metal(name, inside_rgb=None, need_faces=True, band=True, quilt=True):
    """The skin's metal and its livery, as material name (plan, "The metal"): Alclad, a little
    brighter and smoother than the structure's duralumin, each sheet's tone and roughness a little
    its own (a cell noise at the sheets' size, PANEL), a faint rolling grain along the ridges (every
    ridge runs fore and aft, so along y), light wear (dull patches; fingerprints round the cabin
    door and its step; exhaust staining behind the wing engines on the wing's underside and behind
    the nose engine on the nose's lower sides), weathered by the finish (#112, finish_group(): a
    spangle, an oxide film, dirt in the troughs, staining aft of the laps and a waviness, at
    FINISH), and the blue band, the registration and the mark on the nose (#34), painted over it on
    the outside only, and the registration again on the top of the starboard wing (#114). With inside_rgb, the inside of the sheet is that satin
    paint instead. Without band, the band is left off: the windscreen's frame is bare metal to its
    ends (#76). With quilt, the wing's sheet dips along its ribs and spars (#113,
    quilting_group()); the flight deck's skin and the windscreen's frame are never on the wing.
    need_faces makes a missing registration (either) or mark image an error (_image())."""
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
    rough = n.math('ADD', ROUGH[0], n.math('MULTIPLY', sheet, ROUGH[1] - ROUGH[0]))
    rough = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', grain, 0.5), 0.04))
    rough = n.math('ADD', rough, n.math('MULTIPLY', dull, DULL[1]))
    rough = n.mix(rough, 0.45, n.math('MULTIPLY', prints, 0.7))
    anisotropic = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, dull), 0.3)

    # The finish (#112): the troughs by Cycles' pointiness, below 0.5 where the surface is hollow;
    # and the laps' staining, run aft from each sheet's forward edge (the seams of the sheets
    # above), in streaks.
    point = n.new('ShaderNodeNewGeometry').outputs['Pointiness']
    trough = n.ramp(n.math('SUBTRACT', 0.5, point), TROUGH[0], TROUGH[1])
    step = n.mix(PANEL[1], WING_PANEL[1], n.math('GREATER_THAN', z, aircraft.WING_LOW - 0.01))
    aft = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.math('FRACT', n.math('DIVIDE', n.math('SUBTRACT', y, y0), step))),
                 step)  # how far aft of the seam ahead
    runs = n.noise(n.xyz(n.math('MULTIPLY', x, 40.0), n.math('MULTIPLY', y, 3.0), n.math('MULTIPLY', z, 40.0)),
                   1.0, detail=3.0, roughness=0.55)
    lap = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.ramp(aft, 0.0, LAP_RUN)), n.ramp(runs, 0.4, 0.68))
    done = finish(n, pos, colour, rough, 1.0, anisotropic, FINISH, trough=trough, lap=lap)
    colour, rough, metallic, anisotropic = (done.outputs[k] for k in ('Color', 'Roughness', 'Metallic', 'Anisotropic'))
    # The exhaust's staining over the finished metal.
    colour = n.mix(colour, SOOT, soot)
    rough = n.mix(rough, 0.55, soot)
    metallic = n.math('SUBTRACT', metallic, n.math('MULTIPLY', soot, 0.4))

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

    # And on the top of the starboard wing (#114), in the same paint, over the finished metal as the
    # fuselage's is. Its group tells the upper face by the normal, where outside, measured from the
    # fuselage's middle line, does not.
    wreg = n.new('ShaderNodeGroup', ((0, pos), (1, normal)), node_tree=wing_registration_group())
    ink = _image(n, 'registration_wing.png', True, need_faces)
    mask = _image(n, 'registration_wing-paint.png', False, need_faces)
    if ink and mask:
        n.put(ink.inputs['Vector'], wreg.outputs['Vector'])
        n.put(mask.inputs['Vector'], wreg.outputs['Vector'])
        letters = n.math('MULTIPLY', mask.outputs['Color'], wreg.outputs['Inside'])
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
    n.put(bsdf.inputs['Anisotropic Rotation'], done.outputs['Rotation'])
    bump = n.new('ShaderNodeBump', (('Strength', 0.04), ('Distance', 0.0002), ('Height', grain)))
    # The finish's waviness and, on the wing, its quilting (#113), both in metres, in one bump.
    height = done.outputs['Height']
    if quilt:
        quilting = n.new('ShaderNodeGroup', ((0, pos),), node_tree=quilting_group())
        height = n.math('ADD', height, quilting.outputs['Height'])
    n.put(bsdf.inputs['Normal'], wave_bump(n, height, bump.outputs[0]).outputs[0])
    return m


def skin(need_faces=True):
    """The outside metal, with the band and the registration (_metal()). A face seen from behind
    is clear (aircraft.outside_only()), as the smooth skin's was, but every skin is a sheet with
    thickness (common.sheet()) whose inner face faces in: a built skin is metal from inside too, and
    the cabin is closed once the body is built, at C (#108)."""
    return aircraft.outside_only(_metal('skin metal', need_faces=need_faces))


def deck_skin(need_faces=True):
    """The flight deck's skin: the same metal and band outside, and inside the flight deck's grey
    paint (#30, flight_deck.materials 'grey_paint'), as the reference photograph's walls are."""
    return _metal('skin deck metal', inside_rgb=aircraft.deck_paint(), need_faces=need_faces, quilt=False)


def frame_metal(need_faces=True):
    """The windscreen's frame outside (#76): the skin's metal without the band, so the header is
    one bare piece out to the ends of the panes' overhangs, which stand in the band's height."""
    return _metal('skin frame metal', need_faces=need_faces, band=False, quilt=False)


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
    """The cabin windows' pressed frames: bare aluminium, pressed from sheet, each frame a little
    different in tone and finish, and as dull as the skin's finished metal (#112: rougher by the
    finish's ROUGHER), or they would be the shiniest thing on the side."""
    m = aircraft.material('skin window frame', (0.70, 0.71, 0.72))
    n = aircraft.Nodes(m.node_tree)
    bsdf = m.node_tree.nodes['Principled BSDF']
    vary = n.noise(n.new('ShaderNodeTexCoord').outputs['Object'], 3.0, detail=1.0)  # 0 to 1, slowly
    tone = n.math('ADD', 0.94, n.math('MULTIPLY', vary, 0.12))
    n.put(bsdf.inputs['Base Color'], n.scale((0.70, 0.71, 0.72, 1.0), tone))
    n.put(bsdf.inputs['Metallic'], 1.0)
    n.put(bsdf.inputs['Roughness'], n.math('ADD', 0.26 + ROUGHER * FINISH, n.math('MULTIPLY', vary, 0.12)))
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
