"""The rudder pedals, their cross tubes and the tube framework under the panel (#30).

Stub: a box for each pedal plate.
"""

from aircraft import box

from .layout import PEDALS


def build(deck):
    pairs, y, z = PEDALS
    for pair in pairs:
        for x in pair:
            deck.add(box(f'pedals stub {x:+.2f}', (0.09, 0.02, 0.20), (x, y, z), deck.coll, deck.mats['steel']))
