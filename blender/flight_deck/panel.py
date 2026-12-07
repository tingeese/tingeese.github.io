"""The instrument panel, its hood, the plate and the panel's placards, the primers' knobs and the
panel lights (#30).

Stub: the panel's face as one box, named 'panel', camera C's subject in the safe box.
"""

from aircraft import box

from .layout import PANEL_H, PANEL_W, PANEL_Y, PANEL_Z


def build(deck):
    deck.add(box('panel', (PANEL_W, 0.03, PANEL_H), (0, PANEL_Y + 0.015, PANEL_Z + PANEL_H / 2),
                 deck.coll, deck.mats['black_paint']))
