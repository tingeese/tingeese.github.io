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
    """The panes: #30's thin glass, clear and non-refracting."""
    return deck.glass('skin glass')


def window_frame():
    """The cabin windows' pressed frames: the skin's metal."""
    return aircraft.material('window frame', (0.62, 0.64, 0.66))


MAKERS = {'skin': skin, 'deck_skin': deck_skin, 'glass': glass, 'window_frame': window_frame}
NAMES = {'skin': 'skin', 'deck_skin': 'deck skin', 'glass': 'skin glass', 'window_frame': 'window frame'}


def make():
    """The skin's materials by key, each made once: later calls in the same scene return the same
    materials."""
    return {key: bpy.data.materials.get(NAMES[key]) or MAKERS[key]() for key in MAKERS}
