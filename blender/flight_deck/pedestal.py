"""The control pedestal: throttles, switch box, mixture lever, their placards, and the brake lever
(#30).

Stub: the pedestal as one box, from the floor to the panel's foot.
"""

from aircraft import box

from .layout import FLOOR_Z, PEDESTAL


def build(deck):
    front, back, width, top = PEDESTAL
    deck.add(box('pedestal stub', (width, front - back, top - FLOOR_Z), (0, (front + back) / 2, (FLOOR_Z + top) / 2),
                 deck.coll, deck.mats['grey_paint']))
