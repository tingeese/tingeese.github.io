"""The seats, the floor and its step, the fittings on the port wall (the centre engine's fuel
valve, the light switches) and the pen (#30).

Stub: a box for each seat's cushion and back, the floor as a slab, and the pen.
"""

from aircraft import box

from .layout import BULKHEAD_Y, FLOOR_Z, PEN, SEAT, SEAT_W


def build(deck):
    front = 3.40  # where the fuselage's bottom has risen to the floor
    deck.add(box('seats stub floor', (1.20, front - BULKHEAD_Y, 0.01), (0, (front + BULKHEAD_Y) / 2, FLOOR_Z - 0.005),
                 deck.coll, deck.mats['grey_paint']))
    for (x, y_front, y_back, cushion, back_top), name in zip(SEAT, ('left', 'right')):
        deck.add(box(f'seats stub cushion {name}', (SEAT_W, y_front - y_back, cushion - FLOOR_Z),
                     (x, (y_front + y_back) / 2, (FLOOR_Z + cushion) / 2), deck.coll, deck.mats['fabric']))
        deck.add(box(f'seats stub back {name}', (SEAT_W, 0.06, back_top - cushion),
                     (x, y_back + 0.03, (cushion + back_top) / 2), deck.coll, deck.mats['fabric']))
    deck.add(box('seats stub pen', (0.012, 0.13, 0.012), PEN, deck.coll, deck.mats['black_paint']))
