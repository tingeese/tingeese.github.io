"""The engines, propellers and landing gear (#32): the three Wasp radials, the bare nose engine
and the wing engines in their ring cowls, the propellers, the wing engines' nacelles and struts, the
main landing gear and the nose's open engine bay.

Each part is a module of its own here, with a build(eng) that adds its objects through the Engines
and returns them, so the parts can be built and previewed on their own (preview.py) before they meet
in the scene: nacelle (the nacelles, their struts and gauges, and all three engine mounts), nose
(the open bay: the firewall and the nose deck cut back), gear (the legs, shock struts, wheels and
tyres), radial (the engines) and propeller (the blades and hubs). They share where everything goes
(layout.py) and the materials (materials.py). The design is in design/implementation-plan.md, "The
engines, propellers and landing gear (#32)". Every part is detailed in its own module;
placeholders.py keeps the blockout's shapes, which preview.py builds for the parts it is not asked for.

Two build groups (plan, "Build groups"). The nacelles, struts, gear, nose bay and mounts are
airframe, in the skin group ('engine airframe'), built at D and drawn by their own edges until then;
but the main tyres, whose relief no drawing has, are drawn by plain stand-ins (gear.tyre_standin()).
Each engine with its propeller is the engines group ('engine detail'), which slides down onto its
mount at E; it is in no line computation, and is drawn until it lands by its stand-ins ('engine
stand-ins'), plain shapes in its place with clear faces (plan, "Drawn and real").
"""

import importlib

import bpy
from mathutils import Matrix, Vector

import aircraft
from . import materials

# The parts, in the order they are built: the nacelles build all three mounts first.
PARTS = ('nacelle', 'nose', 'gear', 'radial', 'propeller')


class Unit:
    """One engine: its empty (eng), which slides down onto its mount, the propeller's empty (prop),
    which turns, a child of eng, the propeller's blades and hub, children of prop, the cowling's
    empty (cowl), which comes down on its own, and its two halves' hinges (hinges, each (hinge,
    side), side -1 port), every object of the engine (parts) and its stand-ins (standins). The radial makes it; the propeller fills in
    prop, blades and hub."""

    def __init__(self, eng):
        self.eng = eng
        self.prop = self.blades = self.hub = None
        self.cowl, self.hinges = None, []  # the cowling's empty and its halves' hinges, (hinge, side)
        self.parts = [eng]
        self.standins = []


class Engines:
    """What a part needs to build: the airframe's collection (airframe, 'engine airframe' in the
    skin group) and the skin group's lines (lines), the engines' collection (detail, 'engine detail'
    in the engines group), the engines' stand-ins' collection (standins, 'engine stand-ins' under
    'lines', where the main tyres' stand-ins are too, drawn with the skin group's lines) and the
    engines group's lines (engine_lines), which also holds each engine's stand-in, the
    'attitude' empty every part hangs from (parent), the Fasteners the airframe's rivets and bolts
    go to (fast, built into 'engine fasteners' in the skin group), the gear's anchor and the
    fasteners hung from it (anchor and anchored, gear.py), the materials (mats, from
    materials.make()), the three engine mounts by name (mounts, which the nacelle fills) and the
    engines by name (units, which the radial fills)."""

    def __init__(self, airframe, lines, detail, standins, engine_lines, parent):
        self.airframe, self.lines, self.detail = airframe, lines, detail
        self.standins, self.engine_lines, self.parent = standins, engine_lines, parent
        self.fast = aircraft.Fasteners()
        # The gear's anchor and the fasteners that hang from it, which stay on the ground in the
        # loops (gear.py's build() and absorb()): None and empty with the gear's placeholder.
        self.anchor = None
        self.anchored = aircraft.Fasteners()
        self.mats = materials.make()
        self.mounts = {}
        self.units = {}

    def add(self, o, group, drawn=False):
        """Puts o in the airframe's collection (group 'airframe') or the engines' (group 'engine'),
        hung from the attitude empty unless it already hangs from another of the part's objects.
        drawn (airframe only) also puts it in the skin group's lines, to be drawn until D. Returns o."""
        assert group in ('airframe', 'engine'), group
        assert not (drawn and group == 'engine'), 'the engines are drawn by their stand-ins'
        coll = self.airframe if group == 'airframe' else self.detail
        if o.name not in coll.objects:
            coll.objects.link(o)
        if drawn and o.name not in self.lines.objects:
            self.lines.objects.link(o)
        if o.parent is None:
            o.parent = self.parent
        return o

    def standin(self, o, unit, mesh=None):
        """A stand-in for o, one of unit's objects: o's mesh (or mesh), at o's place with the
        engine at rest, hung from the attitude empty, with clear faces, in the stand-ins' collection
        and the engines group's lines. Adds it to unit.standins and returns it."""
        m = Matrix()
        p = o
        while p is not None and p is not self.parent:
            m = p.matrix_basis @ m
            p = p.parent
        s = bpy.data.objects.new(f'drawn {o.name}', mesh or o.data)
        self.standins.objects.link(s)
        self.engine_lines.objects.link(s)
        s.parent = self.parent
        s.matrix_basis = m
        for slot in s.material_slots:
            slot.link = 'OBJECT'
            slot.material = self.mats['drawn']
        unit.standins.append(s)
        return s


def exhausts():
    """Where each engine's exhaust leaves it, with the engine at rest on its mount (#115): {name:
    [(end, direction), ...]}, each end the middle of an open pipe's end and direction the way the
    gas leaves it (a unit vector), in the level airframe's frame. A wing engine's is its nacelle's
    pipe's end, under the wing (nacelle.exhaust_path()); the nose engine's are its collector's two
    side outlets (radial.outlets()). Read from the layout and the pipes' paths, not the built
    objects, so it holds with the parts' placeholders too. The haze (haze.py) starts here, and
    #31's staining (skin/materials.py, SOOT_AHEAD and SOOT_X) lies behind these ends."""
    from . import nacelle, radial
    from .layout import ENGINES, MOUNT_Y
    out = {}
    for name, (x, _, z) in ENGINES.items():
        if radial.cowled(name):
            pts = nacelle.exhaust_path(name)
            ends = [(pts[-1], pts[-2])]
        else:
            origin = Vector((x, MOUNT_Y[name], z))
            ends = [(origin + Vector(pts[-1]), origin + Vector(pts[-2])) for pts in radial.outlets(name)]
        out[name] = [(end.copy(), (end - before).normalized()) for end, before in ends]
    return out


def build(eng, parts=None):
    """Builds every part in PARTS, in order, or only those in parts, with the others as their
    placeholders (placeholders.py), so the scene is whole either way. Each placeholder's objects
    are marked with the part's name in their 'placeholder' property. Returns every object."""
    from . import placeholders
    out = []
    for name in PARTS:
        if parts is None or name in parts:
            out += importlib.import_module(f'{__name__}.{name}').build(eng)
        else:
            made = getattr(placeholders, name)(eng)
            for o in made:
                o['placeholder'] = name
            out += made
    return out
