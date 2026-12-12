"""The work in the front of the hangar (#83), seen from E through the open doors: an engine on a stand
under a chain hoist on a gantry, benches, trestles with a spar across them, tall staging, stores.
No second aircraft (the brief: one aircraft, in one place).

From E the aircraft's wing hides what stands here from about 1.5 m to 5 m up, and the propellers'
discs cover the floor under it from one wing engine's outboard edge to the other's. From 50 to 80 m
off, with the camera 2.9 m up, the pieces' feet all fall within a few pixels of one line, however
deep they stand, so what keeps them from reading as a row is their height: the low pieces stand in
the strip under the wing, the stores stacked up to it, and the two stagings stand in the frame's
margins outboard of the discs, where their uprights rise clear from the floor, through the strip
and past the wing, against the dark. The gantry rises over the engine. hangar.py's props() are
older, against the far wall.

Each piece is built round the origin, facing the doors (+Y), and moved to its place in PLACES.
"""

import math

from mathutils import Vector

import aircraft
from . import common, hangar

Y = hangar.Y1  # the doors


def bench(c, m, length, rng):
    """A bench with a vice and the tools and parts of a job left out on it."""
    wood = [aircraft.box('work bench', (length, 0.8, 0.07), (0, 0, 0.885), c, m['bench']),
            aircraft.box('work bench', (length - 0.2, 0.7, 0.03), (0, 0, 0.22), c, m['bench'])]
    for dx in (-length / 2 + 0.1, 0, length / 2 - 0.1):
        wood += [aircraft.box('work bench', (0.09, 0.09, 0.85), (dx, dy, 0.425), c, m['bench']) for dy in (-0.33, 0.33)]
    out = [common.join('work bench', wood)]
    vx = -length / 2 + 0.4
    out.append(common.join('work vice', [aircraft.box('work vice', (0.16, 0.24, 0.12), (vx, 0.25, 0.98), c, m['vice']),
                                         aircraft.box('work vice', (0.2, 0.05, 0.1), (vx, 0.42, 1.06), c, m['vice']),
                                         common.tube('work vice', (vx, 0.4, 0.98), (vx, 0.6, 0.98), 0.014, c, m['vice'])]))
    out.append(aircraft.box('work toolbox', (0.55, 0.26, 0.24), (0.1, 0.1, 1.04), c, m['toolbox']))
    bits = [aircraft.box('work tools', (rng.uniform(0.08, 0.35), rng.uniform(0.03, 0.12), rng.uniform(0.02, 0.1)),
                         (rng.uniform(0.5, length / 2 - 0.25), rng.uniform(-0.2, 0.3), 0.95), c, m['iron']) for _ in range(9)]
    out.append(common.join('work tools', bits))
    crates = [aircraft.box('work crates', (0.6, 0.45, 0.35), (dx, 0, 0.41), c, m['crate']) for dx in (-0.9, 0.2, 1.0)]
    out.append(common.join('work crates', crates))
    return out


def engine(c, m):
    """A nine-cylinder radial on a stand, its face to +Y."""
    hub = Vector((0, 0, 0.92))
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
        stand.append(common.beam('work engine stand', (dx, -0.75, 0.16), (dx, 0.55, 0.16), 0.08, 0.1, c, m['red']))
        stand.append(common.beam('work engine stand', (dx, -0.6, 0.16), (dx * 0.4, -0.3, 0.92), 0.07, 0.07, c, m['red']))
        stand += [common.tube('work engine stand', (dx - 0.03, dy, 0.06), (dx + 0.03, dy, 0.06), 0.06, c, m['red'])
                  for dy in (-0.65, 0.45)]
    stand.append(common.beam('work engine stand', (-0.5, -0.6, 0.16), (0.5, -0.6, 0.16), 0.08, 0.08, c, m['red']))
    stand.append(aircraft.box('work engine stand', (0.5, 0.06, 0.5), (0, -0.29, 0.92), c, m['red']))
    tray = aircraft.box('work drip tray', (0.8, 0.6, 0.05), (0, 0.05, 0.025), c, m['iron'])
    return [common.join('work engine case', case), common.join('work engine cylinders', barrels),
            common.join('work engine fins', fins), common.join('work engine stand', stand), tray]


def gantry(c, m, span=5.6, top=6.7):
    """A rolling gantry over the engine: a trussed beam on two A-frames, a trolley and a chain hoist."""
    steel = [common.beam('work gantry', (-span / 2 - 0.4, 0, z), (span / 2 + 0.4, 0, z), 0.16, 0.1, c, m['gantry']) for z in (top - 0.55, top)]
    n = 10
    for i in range(n):
        a, b = -span / 2 + span * i / n, -span / 2 + span * (i + 1) / n
        za, zb = (top - 0.5, top - 0.05) if i % 2 else (top - 0.05, top - 0.5)
        steel.append(common.beam('work gantry', (a, 0, za), (b, 0, zb), 0.05, 0.05, c, m['gantry'], up=Vector((0, 1, 0))))
    for s in (-1, 1):
        gx = s * span / 2
        for dy in (-1.2, 1.2):
            steel.append(common.beam('work gantry', (gx, dy, 0.2), (gx, 0, top - 0.55), 0.12, 0.12, c, m['gantry'], up=Vector((1, 0, 0))))
            steel.append(common.tube('work gantry', (gx - 0.04, dy, 0.12), (gx + 0.04, dy, 0.12), 0.12, c, m['gantry'], 18))
        steel.append(common.beam('work gantry', (gx, -1.3, 0.27), (gx, 1.3, 0.27), 0.1, 0.12, c, m['gantry']))
        steel.append(common.beam('work gantry', (gx, -0.65, 2.9), (gx, 0.65, 2.9), 0.07, 0.07, c, m['gantry']))
        steel.append(common.beam('work gantry', (gx, 0, top - 1.7), (gx - s * 1.1, 0, top - 0.6), 0.08, 0.08, c, m['gantry'], up=Vector((0, 1, 0))))
    hoist = [aircraft.box('work hoist', (0.4, 0.26, 0.2), (0, 0, top - 0.72), c, m['iron']),
             common.tube('work hoist', (0, -0.12, top - 1.05), (0, 0.12, top - 1.05), 0.19, c, m['iron'], 24),
             aircraft.box('work hoist', (0.18, 0.12, 0.22), (0, 0, 2.35), c, m['iron'])]
    for dx in (-0.06, 0.06):  # the fall, its chains drawn as rods: the links are under a pixel from E
        hoist.append(common.tube('work hoist', (dx, 0, 2.4), (dx, 0, top - 1.05), 0.014, c, m['iron'], 6))
    for dx in (0.19, 0.27):  # the hand chain's loop
        hoist.append(common.tube('work hoist', (dx, 0.1, 1.1), (dx, 0.1, top - 1.05), 0.009, c, m['iron'], 6))
    for dx in (-0.2, 0.2):  # the sling
        hoist.append(common.tube('work hoist', (0, 0, 2.3), (dx, -0.1, 1.5), 0.012, c, m['iron'], 6))
    return [common.join('work gantry', steel), common.join('work hoist', hoist)]


def staging(c, m, top, size=(2.6, 1.7)):
    """Tall timber staging on castors, its decks and rails, with a ladder up its side."""
    w, d = size
    poles, decks = [], []
    levels = [top * k / 3 for k in (1, 2, 3)]
    for dx in (-w / 2, w / 2):
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (dx, dy, 0.18), (dx, dy, top + 1.05), 0.035, c, m['scaffold']))
            poles.append(common.tube('work staging', (dx - 0.03, dy, 0.1), (dx + 0.03, dy, 0.1), 0.1, c, m['iron']))
    for k, z in enumerate(levels):
        for i in range(6):
            decks.append(aircraft.box('work staging decks', (w + 0.3, d / 6 - 0.012, 0.045), (0, -d / 2 + d * (i + 0.5) / 6, z), c, m['bench']))
        below = levels[k - 1] if k else 0.25
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (-w / 2, dy, z - 0.06), (w / 2, dy, z - 0.06), 0.026, c, m['scaffold']))
            a, b = (-w / 2, w / 2) if k % 2 else (w / 2, -w / 2)
            poles.append(common.tube('work staging', (a, dy, below), (b, dy, z - 0.06), 0.02, c, m['scaffold']))
    for z in (top + 0.55, top + 1.0):
        for dy in (-d / 2, d / 2):
            poles.append(common.tube('work staging', (-w / 2, dy, z), (w / 2, dy, z), 0.024, c, m['scaffold']))
    lx = w / 2 + 0.12
    for dy in (-0.2, 0.2):
        poles.append(common.tube('work staging', (lx, dy, 0.02), (lx, dy, top + 0.9), 0.02, c, m['scaffold']))
    for i in range(1, int(top / 0.3) + 2):
        poles.append(common.tube('work staging', (lx, -0.2, 0.3 * i), (lx, 0.2, 0.3 * i), 0.014, c, m['scaffold'], 6))
    return [common.join('work staging', poles), common.join('work staging decks', decks)]


def trestles(c, m, length=6.5):
    """Three trestles carrying a timber spar and spare planks."""
    wood = []
    for dx in (-length / 2 + 0.6, 0, length / 2 - 0.6):
        wood.append(common.beam('work trestles', (dx, -0.55, 0.8), (dx, 0.55, 0.8), 0.1, 0.1, c, m['bench']))
        for sx in (-0.22, 0.22):
            for dy in (-0.45, 0.45):
                wood.append(common.beam('work trestles', (dx + sx, dy * 1.1, 0.02), (dx, dy, 0.78), 0.06, 0.06, c, m['bench'], up=Vector((0, 1, 0))))
    spar = [aircraft.box('work spar', (length, 0.09, 0.24), (0, 0.25, 0.97), c, m['crate']),
            aircraft.box('work spar', (length - 1.2, 0.28, 0.05), (0.2, -0.15, 0.875), c, m['crate']),
            aircraft.box('work spar', (length - 2.0, 0.22, 0.05), (-0.3, -0.17, 0.925), c, m['crate'])]
    return [common.join('work trestles', wood), common.join('work spar', spar)]


# The stores' crates: where each stands along the stores (x), how high its foot is (on the crate
# under it) and its size. Two stacks, one up to the wing's edge in E's view.
CRATES = ((0, 0, 0.95), (1.2, 0, 0.8), (0.2, 0.8, 0.5), (1.15, 0.66, 0.72), (1.25, 1.27, 0.55))


def stores(c, m, rng):
    """Crates, two stacks of them, and drums waiting to be put away, and an aircraft's tyre leaning
    on the drums."""
    crates = []
    for dx, dz, s in CRATES:
        crate = [aircraft.box('work stores', (s * 1.15, s, s * 0.82), (0, 0, dz + s * 0.41), c, m['crate'])]
        crate += [aircraft.box('work stores', (s * 1.18, s * 1.04, 0.07), (0, 0, dz + s * sz), c, m['crate'])
                  for sz in (0.12, 0.70)]  # its battens, round it
        crates += common.moved(crate, (dx, 0, 0), rng.uniform(-0.15, 0.15))
    drums = [common.cylinder('work drums', (dx, dy, 0), 0.29, 0.88, c, m['drum']) for dx, dy in ((2.3, 0.1), (2.95, -0.1), (2.6, -0.6))]
    tyre = common.ring('work wheel', (2.75, 0.62, 0.43), (0.05, 1, 0.22), 0.34, 0.09, c, m['iron'])
    return [common.join('work stores', crates), common.join('work drums', drums), tyre]


# What stands where: the piece, its place (x, metres inside the doors), its turn about Z in degrees,
# and what else its builder takes. The low pieces stand where E sees the floor under the wing; the
# gantry rises over the engine, and the stagings stand outboard of the wing engines' discs in E's
# frame and inside its safe box, where they are seen whole from the floor up (test_surroundings.py).
# They stand as the work left them (Robert, 2026-12-11, #100: not in a row, nor square to
# the doors and each other): at their own depths, each at its own angle, none within 10 degrees of
# square to the doors and no two within 4 of parallel or square (test_surroundings.py).
PLACES = (
    (engine, (6.1, 9.2), -34.0),
    (gantry, (6.3, 9.4), -21.0),
    (bench, (-5.7, 3.0), 48.0, 4.4),
    (trestles, (-20.0, 12.0), -66.0),
    (staging, (-22.5, 16.0), 13.0, 6.6, (2.3, 1.6)),
    (staging, (23.7, 20.0), -12.0, 7.5, (2.3, 1.6)),
    (stores, (15.4, 2.6), 19.0),
    (bench, (23.5, 14.0), -60.0, 3.6),
)


def build(c, m, rng):
    """The pieces in their PLACES, each moved there in its mesh (common.moved()), so the materials
    read world metres."""
    out = []
    for make, (x, inside), turn, *args in PLACES:
        if make in (bench, stores):
            args.append(rng)  # what lies on it, and the crates' turns
        out += common.moved(make(c, m, *args), (x, Y - inside, 0.0), math.radians(turn))
    return out
