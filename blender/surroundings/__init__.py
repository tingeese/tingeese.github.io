"""The surroundings (#33): the workshop at C and D, the apron in front of the hangar at E (#80), and
the runway at F and the takeoff, with the address painted on it, built round the aircraft, which
stands at the origin in every one of them; and the aircraft's stand (#117), the chocks at its main
wheels (stand.py), a place of its own that comes with the gear and stays while the floor under it
changes.

Each place is a module of its own here, with a build(place) that adds its objects and lamps
through the Place, and an INSIDE box: the space the camera may be in while the place is shown,
which check.py holds the camera path to. The hangar (hangar.py) is part of the apron, which builds
it. They share the shapes and materials in common.py. The design is in
design/implementation-plan.md, "The surroundings (#33)" and "Finishing the surroundings (#78)".

aircraft.py builds them (build()), lights them (sky(), SUN) and fades them in and out
(animate()): every material of a place has a value node 'shown', 0 clear and 1 as it is (fade()), and
its lamps fade with it. A place is rendered only while it is shown. The stand's fade is the gear's,
held until the apron's fade out (held()).
"""

import importlib
import math

import bpy
from mathutils import Vector

import aircraft

# The places, in the order the camera meets them, and the stops each is seen at.
PARTS = ('workshop', 'apron', 'runway')
# The aircraft's stand (#117): built as a place, with no space the camera must be in (its INSIDE is
# None) and no exposure of its own, shown on the main gear's schedule (held()).
STAND = 'stand'

# One sun for every place after B (Claude's call): from 30 degrees west of south, 38 degrees up, so
# the aircraft's shadow falls ahead of it and to its right on the runway. TO_SUN points at it.
SUN_ELEVATION = math.radians(38)
SUN_AZIMUTH = math.radians(210)  # clockwise from north (+Y), as a compass gives it
TO_SUN = Vector((math.sin(SUN_AZIMUTH) * math.cos(SUN_ELEVATION), math.cos(SUN_AZIMUTH) * math.cos(SUN_ELEVATION),
                 math.sin(SUN_ELEVATION)))
SUN_WATTS = 4.0  # the sun lamp's strength, in W/m²
# The multiple-scattering sky's strength. It is in physical units, and lights the shadows more than the
# single-scattering sky did, so 0.22 put the open concrete 5 to 7 percent above the single-scattering
# stills of #80 at D and F; 0.18 puts the lower part of each frame within 3 percent of them (Robert, 2026-12-09).
SKY_STRENGTH = 0.18

# The film's exposure in each place, in stops, under AgX (aircraft.FILM_VIEW): the inside of a
# building is darker than the open apron and runway. A and B keep 0, under Standard. Set from
# stills of C to F against the Standard stills (Claude, 2026-12-09): AgX rolls the highlights off
# and lays the mids lower than Standard, so at Standard's 1.3 the workshop came out 10 levels
# darker (of 255) and its shade crushed; at 1.8, C's mean is Standard's and D's a little above it,
# with the windows' sky still blue, not white. Outside, 0.2 keeps the means within 3 to 6% of
# Standard's while the sunlit concrete, which Standard clipped (2.5% of F), keeps its texture.
EXPOSURE = {'workshop': 1.8, 'apron': 0.2, 'runway': 0.2}
# The workshop's exposure while it fades in, the blueprint still seen and so the film still
# Standard (aircraft.go_to()): the value it was set to under Standard, so the frame keeps its
# brightness when the view turns to AgX at the fade's end.
WORKSHOP_STANDARD = 1.3


class Place:
    """A place being built: its collection (coll, under 'surroundings'), its lamps with their full
    strength, and its INSIDE box once built."""

    def __init__(self, name, parent):
        self.name = name
        self.coll = aircraft.collection(name, parent)
        self.lamps = []  # (light object, watts)
        self.inside = None
        self.sockets = []

    def lamp(self, o):
        """Records a lamp, which fades with the place. Returns o."""
        self.lamps.append((o, o.data.energy))
        return o

    @property
    def objects(self):
        return list(self.coll.all_objects)


def build(parts=None):
    """Builds every place in PARTS and the stand (STAND), or those in parts, in a collection
    'surroundings'. Returns {name: Place}, each with its materials' 'shown' sockets."""
    top = aircraft.collection('surroundings')
    places = {}
    for name in PARTS + (STAND,):
        if parts is not None and name not in parts:
            continue
        module = importlib.import_module(f'{__name__}.{name}')
        place = Place(name, top)
        module.build(place)
        place.inside = module.INSIDE
        mats = {s.material for o in place.objects if o.type == 'MESH' for s in o.material_slots if s.material}
        for m in mats:
            own = m.node_tree.nodes.get('shown')  # one that fades in its own way (treeline.foliage())
            socket = own.outputs[0] if own else fade(m)
            node = socket.node
            node.name = node.label = 'shown'
            place.sockets.append(socket)
        places[name] = place
    return places


def fade(m):
    """Gives material m a place's fade and returns its socket, 0 clear and 1 as it is.

    Part shown, each ray that meets the surface finds it all there or all clear, in the share shown,
    by a random number of its own (white noise of where it hits, which no two samples share): over a
    pixel's samples the same picture as a surface part clear to every ray, which is what
    aircraft.fading() makes. A part-clear surface runs its whole material for every ray that crosses
    it, shadow rays included, only to let most of them through; here a ray let through skips the
    material (Cycles jumps a Mix Shader's unused side). That is what made the cross-fades slow once
    the materials were detailed (#89).

    At 0 and at 1 the white noise is multiplied by 0, so Cycles folds the factor to a constant and
    the mix away: a place shown whole renders as if it had no fade at all, as it did before."""
    socket = aircraft.fading(m)
    nt = m.node_tree
    mix = socket.links[0].to_node

    def math(op, a, b):
        node = nt.nodes.new('ShaderNodeMath')
        node.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                nt.links.new(v, node.inputs[i])
            else:
                node.inputs[i].default_value = v
        return node.outputs[0]

    # 1 while part shown, 0 at rest: a constant on any one frame.
    part = math('GREATER_THAN', math('MULTIPLY', socket, math('SUBTRACT', 1.0, socket)), 0.0)
    noise = nt.nodes.new('ShaderNodeTexWhiteNoise')
    noise.noise_dimensions = '3D'
    nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'], noise.inputs['Vector'])
    # The ray's number, 0 to 1, while part shown; a half at rest, which is under 1 and not under 0.
    level = math('ADD', math('MULTIPLY', noise.outputs['Value'], part), math('MULTIPLY', math('SUBTRACT', 1.0, part), 0.5))
    there = math('LESS_THAN', level, socket)
    there.node.name = there.node.label = 'there'
    nt.links.new(there, mix.inputs['Fac'])
    return socket


# --- Light -----------------------------------------------------------------------------------------


def sky(world):
    """Puts Blender's multiple-scattering sky in the world beside the blockout's even grey, which A and B keep:
    a value node 'sky', 0 the grey and 1 the sky, which animate() turns up as the workshop fades in.
    The sky's own sun disc is off: the sun lamp (sun()) gives the sunlight, with sharp shadows.
    Returns the 'sky' value's socket."""
    nt = world.node_tree
    grey = nt.nodes['Background']
    tex = nt.nodes.new('ShaderNodeTexSky')
    tex.sky_type = 'MULTIPLE_SCATTERING'  # the sky lights the shadows too, which the single-scattering one leaves dark
    tex.sun_disc = False
    tex.sun_elevation = SUN_ELEVATION
    # The sky's rotation is the sun's angle round Z from -Y, anticlockwise seen from above.
    tex.sun_rotation = math.atan2(TO_SUN.x, -TO_SUN.y) * -1 % (2 * math.pi)
    tex.altitude = 200.0
    tex.air_density, tex.aerosol_density, tex.ozone_density = 1.0, 1.6, 1.0
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = SKY_STRENGTH
    nt.links.new(tex.outputs['Color'], bg.inputs['Color'])
    value = nt.nodes.new('ShaderNodeValue')
    value.name = value.label = 'sky'
    value.outputs[0].default_value = 0.0
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(value.outputs[0], mix.inputs['Fac'])
    # Whatever took the grey takes the mix instead.
    for link in list(grey.outputs[0].links):
        nt.links.new(mix.outputs[0], link.to_socket)
    nt.links.new(grey.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    return value.outputs[0]


def sun_rotation():
    """The sun lamp's rotation, shining along -TO_SUN."""
    return (-TO_SUN).to_track_quat('-Z', 'Y').to_euler()


# --- Fades -----------------------------------------------------------------------------------------


def shown_at(window, f):
    """How much a place with window (in_first, in_last, out_first, out_last) is shown at frame f, 0
    to 1, eased; out_first None: it stays. A window may instead be {frame: shown} (held())."""
    if isinstance(window, dict):
        return window.get(f, 0.0)
    a0, a1, b0, b1 = window
    if f < a0:
        return 0.0
    if f <= a1:
        return aircraft.smooth((f - a0 + 1) / (a1 - a0 + 2))
    if b0 is None or f < b0:
        return 1.0
    if f <= b1:
        return 1 - aircraft.smooth((f - b0 + 1) / (b1 - b0 + 2))
    return 0.0


def held(plan, window):
    """A window that follows plan, {frame: shown}, until the fade out of the place with window,
    and goes with that place from then on: the stand (#117), on the gear's plan, held in the apron."""
    out_first = window[2]
    return {f: v if out_first is None or f < out_first else shown_at(window, f) for f, v in plan.items()}


def animate(sc, places, windows, route_end, loops, blueprint):
    """Keys each place's fades on the route (windows: {name: (in_first, in_last, out_first,
    out_last)} or {name: {frame: shown}}, frames), and on each loop the state of its stop's places
    (loops: [(first frame, names)]): their 'shown' sockets and lamps, their visibility (rendered
    only while shown), the world's blueprint blue and sky, the sun, and the film's exposure."""
    def key(socket, f, v):
        socket.default_value = v
        socket.keyframe_insert('default_value', frame=f)

    states = {}  # frame -> {name: shown}
    for f in range(1, route_end + 1):
        states[f] = {name: shown_at(w, f) for name, w in windows.items()}
    first = min(f for f, st in states.items() if any(st.values()))

    def keep(seq, f):
        """Only frames where something changes, and either side of them."""
        return f == 1 or f == route_end or seq.get(f - 1) != seq[f] or seq.get(f + 1) != seq[f]

    for name, place in places.items():
        seq = {f: s[name] for f, s in states.items()}
        objs = place.objects
        visible = None
        for f, v in seq.items():
            if (v > 0) != visible:
                visible = v > 0
                aircraft.key_visible(objs, f, visible)
            if keep(seq, f):
                for socket in place.sockets:
                    key(socket, f, v)
                for o, watts in place.lamps:
                    o.data.energy = watts * v
                    o.data.keyframe_insert('energy', frame=f)

    world = sc.world.node_tree.nodes
    sky_v = world['sky'].outputs[0]
    win = windows['workshop']
    # The blueprint gives way to the workshop, and the grey to the sky, over the workshop's fade.
    seq = {f: s['workshop'] if f <= win[1] else 1.0 for f, s in states.items()}
    for f, v in seq.items():
        if keep(seq, f):
            key(blueprint, f, 1 - v)
            key(sky_v, f, v)
    # The sun moves to its place as the workshop starts to fade in: A and B keep the blockout's.
    sun = bpy.data.objects['sun']
    old_rot, old_watts = sun.rotation_euler.copy(), sun.data.energy
    for f, rot, watts in ((1, old_rot, old_watts), (first - 1, old_rot, old_watts), (first, sun_rotation(), SUN_WATTS)):
        sun.rotation_euler, sun.data.energy = rot, watts
        sun.keyframe_insert('rotation_euler', frame=f)
        sun.data.keyframe_insert('energy', frame=f)
    for fc in list(aircraft.fcurves(sun)) + list(aircraft.fcurves(sun.data)):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    # The exposure follows what is shown: each place's in proportion, from 0 at A and B, and the
    # workshop's under Standard until its fade in ends, where the view turns to AgX. The stand has
    # none of its own: it is always in another place.
    vs = sc.view_settings
    seq = {f: sum((WORKSHOP_STANDARD if n == 'workshop' and f <= win[1] else EXPOSURE[n]) * v
                  for n, v in st.items() if n in EXPOSURE) for f, st in states.items()}
    for f, v in seq.items():
        if keep(seq, f):
            vs.exposure = v
            vs.keyframe_insert('exposure', frame=f)

    # Each loop shows its stop's places alone, as they are at rest.
    for f, here in loops:
        for name, place in places.items():
            on = name in here
            aircraft.key_visible(place.objects, f, on)
            for socket in place.sockets:
                key(socket, f, float(on))
            for o, watts in place.lamps:
                o.data.energy = watts * on
                o.data.keyframe_insert('energy', frame=f)
        key(blueprint, f, 0.0)
        key(sky_v, f, 1.0)
        vs.exposure = sum(EXPOSURE[n] for n in here if n in EXPOSURE)
        vs.keyframe_insert('exposure', frame=f)
    # From the route's end on, every value holds until its next key, so nothing eases from the
    # route into a loop or from one loop into the next.
    owners = [sc, sc.world.node_tree] + [s.node.id_data for p in places.values() for s in p.sockets] + \
        [o.data for p in places.values() for o, _ in p.lamps]
    for owner in set(owners):
        for fc in aircraft.fcurves(owner):
            for kp in fc.keyframe_points:
                if kp.co.x >= route_end:
                    kp.interpolation = 'CONSTANT'
