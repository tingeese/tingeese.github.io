"""The control columns, their cross tube and the control wheels (#30).

Stub: a box for each wheel, at its place and size, and for each column.
"""

from aircraft import box

from .layout import COLUMN_FOOT, FLOOR_Z, WHEEL_C, WHEEL_D


def build(deck):
    for side, name in ((-1, 'left'), (1, 'right')):
        deck.add(box(f'controls stub wheel {name}', (WHEEL_D, 0.03, WHEEL_D), (side * WHEEL_C.x, WHEEL_C.y, WHEEL_C.z),
                     deck.coll, deck.mats['black_paint']))
        x, y = COLUMN_FOOT
        deck.add(box(f'controls stub column {name}', (0.05, 0.05, WHEEL_C.z - FLOOR_Z),
                     (side * x, y, (FLOOR_Z + WHEEL_C.z) / 2), deck.coll, deck.mats['black_paint']))
