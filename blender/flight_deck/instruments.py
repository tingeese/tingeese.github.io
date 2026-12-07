"""The instruments: bezels, faces, needles, glass and knobs, from instruments.json (#30).

Stub: one thin box over the panel's instruments.
"""

import json
import os

from aircraft import box

from .layout import PANEL_UV

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instruments.json')


def build(deck):
    with open(LIST) as fh:
        on_panel = [i for i in json.load(fh)['instruments'] if i['where'] == 'panel']
    lo = [min(PANEL_UV(i['u'], i['v'])[k] - i['d'] / 2 for i in on_panel) for k in (0, 2)]
    hi = [max(PANEL_UV(i['u'], i['v'])[k] + i['d'] / 2 for i in on_panel) for k in (0, 2)]
    y = PANEL_UV(0, 0).y - 0.005
    deck.add(box('instruments stub', (hi[0] - lo[0], 0.01, hi[1] - lo[1]),
                 ((lo[0] + hi[0]) / 2, y, (lo[1] + hi[1]) / 2), deck.coll, deck.mats['glass']))
