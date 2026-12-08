"""The skin (#31): the corrugated aluminium of the fuselage, the wing and the tail, the cabin
windows and every pane of glazing, built at D in the skin group.

Each part is a module of its own here, with a build(skin) that adds its objects through the Skin
and returns them, so the parts can be built and previewed on their own (preview.py) before they
meet in the scene: fuselage (with the flight deck's finished skin, forward_mesh()), wing (with the
tail) and glazing. They share the corrugation, the stand-ins and the cabin windows' places
(common.py) and the materials (materials.py). The design is in design/implementation-plan.md,
"The skin (#31)".

The corrugated skin is in no drawing and in no line computation: aircraft.py keeps today's smooth
skins as clear stand-ins pushed out past the crests (common.standin()), which carry the lines, and
leaves the corrugated skin and its rivets out of the view layer that draws them.
"""

import importlib

import aircraft
from . import materials

# The parts, in the order they are built.
PARTS = ('fuselage', 'wing', 'glazing')


class Skin:
    """What a part needs to build: the corrugated skin's collection (coll, 'corrugated skin' in
    the skin group), the 'attitude' empty every part hangs from (parent), the Fasteners its rivets
    go to (fast), the flight deck's sheet's rivets (deck_fast, on the flight deck's schedule),
    the materials (mats, from materials.make()) and the flight deck's finished skin's
    collection (deck_coll, 'flight deck skin'). need_faces makes a missing registration image an
    error, as for a full build (materials.make())."""

    def __init__(self, coll, parent, deck_coll, need_faces=True):
        self.coll, self.parent, self.deck_coll = coll, parent, deck_coll
        self.fast = aircraft.Fasteners()
        self.deck_fast = aircraft.Fasteners()  # the flight deck's sheet's, which the fuselage fills
        self.mats = materials.make(need_faces)

    def add(self, o):
        """Puts o in the corrugated skin's collection, hung from the attitude empty. Returns o."""
        if o.name not in self.coll.objects:
            self.coll.objects.link(o)
        o.parent = self.parent
        return o


def build(skin, parts=None):
    """Builds every part in PARTS, in order, or only those in parts. Returns their objects."""
    out = []
    for name in PARTS:
        if parts is None or name in parts:
            out += importlib.import_module(f'{__name__}.{name}').build(skin)
    return out
