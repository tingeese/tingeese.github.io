"""The control cables, from the columns and pedals under the floor, round the pulleys and through
the fairleads (aircraft.cable_route_points()) to the tail and the ailerons (#30). They are in no
drawing: they only fade in as material.

Stub: one cable's length aft from the first pulley under the flight deck.
"""

from aircraft import box, cable_route_points


def build(deck):
    c, _ = cable_route_points()['deck_pulleys'][0]
    deck.add(box('cables stub', (0.006, 1.0, 0.006), (c.x, c.y - 0.5, c.z), deck.coll, deck.mats['cable']), drawn=False)
