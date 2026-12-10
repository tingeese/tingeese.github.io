"""The work in the front of the hangar (#83), seen from E through the open doors: an engine on a stand
under a chain hoist on a gantry, benches, trestles with a spar across them, tall staging, stores.
No second aircraft (the brief: one aircraft, in one place).

From E the aircraft's wing hides what stands here from about 1.5 m to 5 m up, and the engines and
the fuselage hide three strips of the floor. So the low pieces stand in the gaps between them, in the
first few metres, and the gantry and the staging rise above the wing, against the dark. hangar.py's
props() are older, against the far wall.
"""

import math

from mathutils import Vector

import aircraft
from . import common, hangar

Y = hangar.Y1  # the doors


def bench(c, m, at, length, rng):
    """A bench with a vice and the tools and parts of a job left out on it."""
    x, y = at
    wood = [aircraft.box('work bench', (length, 0.8, 0.07), (x, y, 0.885), c, m['bench']),
            aircraft.box('work bench', (length - 0.2, 0.7, 0.03), (x, y, 0.22), c, m['bench'])]
    for dx in (-length / 2 + 0.1, 0, length / 2 - 0.1):
        wood += [aircraft.box('work bench', (0.09, 0.09, 0.85), (x + dx, y + dy, 0.425), c, m['bench']) for dy in (-0.33, 0.33)]
    out = [common.join('work bench', wood)]
    vx = x - length / 2 + 0.4
    out.append(common.join('work vice', [aircraft.box('work vice', (0.16, 0.24, 0.12), (vx, y + 0.25, 0.98), c, m['vice']),
                                         aircraft.box('work vice', (0.2, 0.05, 0.1), (vx, y + 0.42, 1.06), c, m['vice']),
                                         common.tube('work vice', (vx, y + 0.4, 0.98), (vx, y + 0.6, 0.98), 0.014, c, m['vice'])]))
    out.append(aircraft.box('work toolbox', (0.55, 0.26, 0.24), (x + 0.1, y + 0.1, 1.04), c, m['toolbox']))
    bits = [aircraft.box('work tools', (rng.uniform(0.08, 0.35), rng.uniform(0.03, 0.12), rng.uniform(0.02, 0.1)),
                         (x + rng.uniform(0.5, length / 2 - 0.25), y + rng.uniform(-0.2, 0.3), 0.95), c, m['iron']) for _ in range(9)]
    out.append(common.join('work tools', bits))
    crates = [aircraft.box('work crates', (0.6, 0.45, 0.35), (x + dx, y, 0.41), c, m['crate']) for dx in (-0.9, 0.2, 1.0)]
    out.append(common.join('work crates', crates))
    return out


def engine(c, m, at):
    """A nine-cylinder radial on a stand, its face to the doors."""
    x, y = at
    hub = Vector((x, y, 0.92))
    case = [common.tube('work engine case', hub + Vector((0, -0.25, 0)), hub + Vector((0, 0.18, 0)), 0.27, c, m['scaffold'], 18),
            common.tube('work engine case', hub + Vector((0, 0.18, 0)), hub + Vector((0, 0.32, 0)), 0.17, c, m['scaffold'], 24),
            common.tube('work engine case', hub + Vector((0, 0.32, 0)), hub + Vector((0, 0.52, 0)), 0.035, c, m['scaffold'])]
    barrels, fins = [], []
    for i in range(9):
        t = 2 * math.pi * i / 9
        out = Vector((math.sin(t), 0, math.cos(t)))
        barrels.append(common.tube('work engine cylinders', hub + out * 0.25, hub + out * 0.6, 0.075, c, m['iron'], 14))
        for k in range(9):
            fins.append(common.tube('work engine fins', hub + out * (0.34 + 0.032 * k), hub + out * (0.346 + 0.032 * k), 0.105, c, m['scaffold'], 16))
    stand = []
    for dx in (-0.5, 0.5):
        stand.append(common.beam('work engine stand', (x + dx, y - 0.75, 0.16), (x + dx, y + 0.55, 0.16), 0.08, 0.1, c, m['red']))
        stand.append(common.beam('work engine stand', (x + dx, y - 0.6, 0.16), (x + dx * 0.4, y - 0.3, 0.92), 0.07, 0.07, c, m['red']))
        stand += [common.tube('work engine stand', (x + dx - 0.03, y + dy, 0.06), (x + dx + 0.03, y + dy, 0.06), 0.06, c, m['red'])
                  for dy in (-0.65, 0.45)]
    stand.append(common.beam('work engine stand', (x - 0.5, y - 0.6, 0.16), (x + 0.5, y - 0.6, 0.16), 0.08, 0.08, c, m['red']))
    stand.append(aircraft.box('work engine stand', (0.5, 0.06, 0.5), (x, y - 0.29, 0.92), c, m['red']))
    tray = aircraft.box('work drip tray', (0.8, 0.6, 0.05), (x, y + 0.05, 0.025), c, m['iron'])
    return [common.join('work engine case', case), common.join('work engine cylinders', barrels),
            common.join('work engine fins', fins), common.join('work engine stand', stand), tray]


def gantry(c, m, at, span=5.6, top=6.7):
    """A rolling gantry over the engine: a trussed beam on two A-frames, a trolley and a chain hoist."""
    x, y = at
    steel = [common.beam('work gantry', (x - span / 2 - 0.4, y, z), (x + span / 2 + 0.4, y, z), 0.16, 0.1, c, m['gantry']) for z in (top - 0.55, top)]
    n = 10
    for i in range(n):
        a, b = x - span / 2 + span * i / n, x - span / 2 + span * (i + 1) / n
        za, zb = (top - 0.5, top - 0.05) if i % 2 else (top - 0.05, top - 0.5)
        steel.append(common.beam('work gantry', (a, y, za), (b, y, zb), 0.05, 0.05, c, m['gantry'], up=Vector((0, 1, 0))))
    for s in (-1, 1):
        gx = x + s * span / 2
        for dy in (-1.2, 1.2):
            steel.append(common.beam('work gantry', (gx, y + dy, 0.2), (gx, y, top - 0.55), 0.12, 0.12, c, m['gantry'], up=Vector((1, 0, 0))))
            steel.append(common.tube('work gantry', (gx - 0.04, y + dy, 0.12), (gx + 0.04, y + dy, 0.12), 0.12, c, m['gantry'], 18))
        steel.append(common.beam('work gantry', (gx, y - 1.3, 0.27), (gx, y + 1.3, 0.27), 0.1, 0.12, c, m['gantry']))
        steel.append(common.beam('work gantry', (gx, y - 0.65, 2.9), (gx, y + 0.65, 2.9), 0.07, 0.07, c, m['gantry']))
        steel.append(common.beam('work gantry', (gx, y, top - 1.7), (gx - s * 1.1, y, top - 0.6), 0.08, 0.08, c, m['gantry'], up=Vector((0, 1, 0))))
    hoist = [aircraft.box('work hoist', (0.4, 0.26, 0.2), (x, y, top - 0.72), c, m['iron']),
             common.tube('work hoist', (x, y - 0.12, top - 1.05), (x, y + 0.12, top - 1.05), 0.19, c, m['iron'], 24),
             aircraft.box('work hoist', (0.18, 0.12, 0.22), (x, y, 2.35), c, m['iron'])]
    for dx in (-0.06, 0.06):  # the fall, its chains drawn as rods: the links are under a pixel from E
        hoist.append(common.tube('work hoist', (x + dx, y, 2.4), (x + dx, y, top - 1.05), 0.014, c, m['iron'], 6))
    for dx in (0.19, 0.27):  # the hand chain's loop
        hoist.append(common.tube('work hoist', (x + dx, y + 0.1, 1.1), (x + dx, y + 0.1, top - 1.05), 0.009, c, m['iron'], 6))
    for dx in (-0.2, 0.2):  # the sling
        hoist.append(common.tube('work hoist', (x, y, 2.3), (x + dx, y - 0.1, 1.5), 0.012, c, m['iron'], 6))
    return [common.join('work gantry', steel), common.join('work hoist', hoist)]


def staging(c, m, at, top, size=(2.6, 1.7)):
    """Tall timber staging on castors, its decks and rails, with a ladder up its side."""
    x, y = at
    w, d = size
    poles, decks = [], []
    levels = [top * k / 3 for k in (1, 2, 3)]
    for dx in (-w / 2, w / 2):
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (x + dx, y + dy, 0.18), (x + dx, y + dy, top + 1.05), 0.035, c, m['scaffold']))
            poles.append(common.tube('work staging', (x + dx - 0.03, y + dy, 0.1), (x + dx + 0.03, y + dy, 0.1), 0.1, c, m['iron']))
    for k, z in enumerate(levels):
        for i in range(6):
            decks.append(aircraft.box('work staging decks', (w + 0.3, d / 6 - 0.012, 0.045), (x, y - d / 2 + d * (i + 0.5) / 6, z), c, m['bench']))
        below = levels[k - 1] if k else 0.25
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (x - w / 2, y + dy, z - 0.06), (x + w / 2, y + dy, z - 0.06), 0.026, c, m['scaffold']))
            a, b = (-w / 2, w / 2) if k % 2 else (w / 2, -w / 2)
            poles.append(common.tube('work staging', (x + a, y + dy, below), (x + b, y + dy, z - 0.06), 0.02, c, m['scaffold']))
    for z in (top + 0.55, top + 1.0):
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (x - w / 2, y + dy, z), (x + w / 2, y + dy, z), 0.024, c, m['scaffold']))
    lx = x + w / 2 + 0.12
    for dy in (-0.2, 0.2):
        poles.append(common.tube('work staging', (lx, y + dy, 0.02), (lx, y + dy, top + 0.9), 0.02, c, m['scaffold']))
    for i in range(1, int(top / 0.3) + 2):
        poles.append(common.tube('work staging', (lx, y - 0.2, 0.3 * i), (lx, y + 0.2, 0.3 * i), 0.014, c, m['scaffold'], 6))
    return [common.join('work staging', poles), common.join('work staging decks', decks)]


def trestles(c, m, at, length=6.5):
    """Three trestles carrying a timber spar and spare planks."""
    x, y = at
    wood = []
    for dx in (-length / 2 + 0.6, 0, length / 2 - 0.6):
        wood.append(common.beam('work trestles', (x + dx, y - 0.55, 0.8), (x + dx, y + 0.55, 0.8), 0.1, 0.1, c, m['bench']))
        for sx in (-0.22, 0.22):
            for dy in (-0.45, 0.45):
                wood.append(common.beam('work trestles', (x + dx + sx, y + dy * 1.1, 0.02), (x + dx, y + dy, 0.78), 0.06, 0.06, c, m['bench'], up=Vector((0, 1, 0))))
    spar = [aircraft.box('work spar', (length, 0.09, 0.24), (x, y + 0.25, 0.97), c, m['crate']),
            aircraft.box('work spar', (length - 1.2, 0.28, 0.05), (x + 0.2, y - 0.15, 0.875), c, m['crate']),
            aircraft.box('work spar', (length - 2.0, 0.22, 0.05), (x - 0.3, y - 0.17, 0.925), c, m['crate'])]
    return [common.join('work trestles', wood), common.join('work spar', spar)]


def stores(c, m, at, rng):
    """Crates and drums waiting to be put away, and an aircraft's tyre leaning on the drums."""
    x, y = at
    crates = []
    for dx, dz, s in ((0, 0, 0.95), (1.2, 0, 0.8), (0.2, 0.8, 0.5)):
        o = aircraft.box('work stores', (s * 1.15, s, s * 0.82), (0, 0, dz + s * 0.41), c, m['crate'])
        crates += common.moved([o], (x + dx, y, 0), rng.uniform(-0.15, 0.15))
        for sz in (0.12, 0.70):  # its battens
            b = aircraft.box('work stores', (s * 1.18, s * 1.04, 0.07), (0, 0, dz + s * sz), c, m['crate'])
            crates += common.moved([b], (x + dx, y, 0), 0.0)
    drums = [common.cylinder('work drums', (x + dx, y + dy, 0), 0.29, 0.88, c, m['drum']) for dx, dy in ((2.3, 0.1), (2.95, -0.1), (2.6, -0.6))]
    tyre = common.ring('work wheel', (x + 2.75, y + 0.62, 0.43), (0.05, 1, 0.22), 0.34, 0.09, c, m['iron'])
    return [common.join('work stores', crates), common.join('work drums', drums), tyre]


def build(c, m, rng):
    """The pieces in their places: the low ones where E sees the floor, either side of the fuselage
    and outboard of the wing engines; the gantry and the staging where they rise clear of the wing."""
    out = engine(c, m, (5.6, Y - 5.0))
    out += gantry(c, m, (5.6, Y - 5.2))
    out += bench(c, m, (-5.9, Y - 5.5), 4.4, rng)
    out += trestles(c, m, (-19.0, Y - 5.0))
    out += staging(c, m, (-13.5, Y - 13.0), 6.6)
    out += staging(c, m, (17.5, Y - 20.0), 7.5)
    out += stores(c, m, (17.0, Y - 4.5), rng)
    out += bench(c, m, (22.5, Y - 9.0), 3.6, rng)
    return out
