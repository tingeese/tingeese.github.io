"""The flight deck (#30): the panel and its instruments, the controls, the pedestal, the seats, the
hatch's pull ring overhead, the stabilizer crank on the bulkhead, the compass, and the control
cables, built at C in the systems group.

Each component is a module of its own here, with a build(deck) that adds its objects through the
Deck, so the components can be built and previewed on their own (preview.py) before they meet in
the scene. They share the layout (layout.py), the instrument list (instruments.json) and the
materials (materials.py). The design is in design/implementation-plan.md, "The flight deck (#30)".

instruments.json holds two lists. "instruments": each {"id", "kind", "d", "u", "v", "legend",
"range", "where"}: d the bezel's diameter in metres, u and v the face's centre in
layout.PANEL_UV's terms (null for an instrument not on the panel), legend the words on the face,
range the scale's ends (null for one with no scale), where the module that places it. "placards":
each {"id", "w", "h", "text", "where"}, w and h in metres, and u and v for those on the panel. In
text and legend, a line break starts a new line and "|" separates the cells of a row of labels;
where "aircraft" means aircraft.py places it (the hatch's, with the glazing), "skin" the
skin's material (#31: the registration painted on the aft fuselage, and on the top of the
starboard wing (#114), skin/materials.py, which takes their w and h from here), and "nacelle" the engines' nacelles (#32: the wing engines' gauges on their
struts, engines/nacelle.py).
"""

import importlib
import os

from . import materials

# The components, in the order they are built.
PARTS = ('panel', 'instruments', 'controls', 'pedals', 'pedestal', 'seats', 'overhead', 'cables')

FACES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'renders', 'faces')


class Deck:
    """What a component needs to build: the systems collection (coll), the systems lines collection
    its drawn parts also go in (lines), the 'attitude' empty every part hangs from (parent), the
    Fasteners its screws and bolts go to (fast), the materials (mats, from materials.make()) and
    the folder of instrument faces and placards (faces): FACES, or the folder the environment
    variable PANEL_FACES names. With need_faces, as for a full build, a folder with no faces.json
    in it is an error; without (the preview), the parts whose images are missing are left plain."""

    def __init__(self, coll, lines, parent, fast, need_faces=True):
        self.coll, self.lines, self.parent, self.fast = coll, lines, parent, fast
        self.mats = materials.make()
        self.faces = os.path.normpath(os.environ.get('PANEL_FACES') or FACES)
        if need_faces and not os.path.exists(os.path.join(self.faces, 'faces.json')):
            raise RuntimeError(f'no faces.json in {self.faces}: draw the instrument faces first '
                               '(npm run faces), or set PANEL_FACES to the folder they are in')

    def add(self, o, drawn=True):
        """Puts o in the systems collection, hung from the attitude empty, and, if drawn, in the
        systems lines, so it is drawn until it is built at C. Returns o."""
        if o.name not in self.coll.objects:
            self.coll.objects.link(o)
        o.parent = self.parent
        if drawn and o.name not in self.lines.objects:
            self.lines.objects.link(o)
        return o


def build(deck, parts=None):
    """Builds every component in PARTS, in order, or only those in parts."""
    for name in PARTS:
        if parts is None or name in parts:
            importlib.import_module(f'{__name__}.{name}').build(deck)
