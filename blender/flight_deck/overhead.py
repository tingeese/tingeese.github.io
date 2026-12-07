"""Overhead: the stabilizer's crank, its indicator, chain and sprocket, and the compass (#30).

Stub: a box for the crank's handwheel, lying flat, and one for the compass.
"""

from aircraft import box

from .layout import COMPASS_C, CRANK_C, CRANK_D


def build(deck):
    deck.add(box('overhead stub crank', (CRANK_D, CRANK_D, 0.03), CRANK_C, deck.coll, deck.mats['red_paint']))
    deck.add(box('overhead stub compass', (0.08, 0.08, 0.08), COMPASS_C, deck.coll, deck.mats['black_paint']))
