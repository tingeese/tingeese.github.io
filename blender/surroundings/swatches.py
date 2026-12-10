"""Renders each of the surroundings' materials at the distance and in the light its stop's camera
sees it, beside a close-up, into one contact sheet, for judging the materials one by one (#81).

    blender -b --factory-startup --python blender/surroundings/swatches.py -- [options]

(Put --python-exit-code 1 before --python for a Python error to exit non-zero too.)

Each swatch in SWATCHES is one material, made by the same call as its place makes it, and is
rendered twice, each in a fresh scene: OUT/<name>-far.png from its stop's camera, which stands
where that stop's camera stands and looks at the swatch's point (at), and OUT/<name>-close.png
from CLOSE metres off that point, with a CLOSE_LENS lens. The far tile is the middle of the stop's
frame at the TIER-pixel still tier, pixel for pixel: its lens is the stop's, times TIER over the
tile's width. OUT/sheet.png puts them together, a row per swatch in the order of SWATCHES, far left
and close right; the rows are listed in OUT/sheet.txt.

The light is the stop's: the sun (SUN_WATTS, at sun_rotation()) and the multiple-scattering sky, with
the place's EXPOSURE, seen through the film's view transform after B (aircraft.FILM_VIEW, AgX). Inside, the swatch stands in its place's own building, built by the place's
module without its props (workshop.py's walls, roof and lamps, with one bench and its toolbox;
hangar.py's floor, roof, arches, walls, ends, outside and lamps, on apron.py's apron and grass),
with the place's materials, so the sun and the sky come in through its windows and doors as they
do at the stop, and its lamps are lit. The swatch's material takes its key in the place's materials, so it has its real shape
and place too. Outside (the apron, the runway, the grass) the swatch is a slab of ground under the
open sky. Nothing is subdivided (common.adaptive()), so the workshop floor, the brick, the apron and
the runway show their relief as bump only, without the film's real relief.

Options (after the `--`):
    --only A,B      render only these swatches (their names, as in SWATCHES), and a sheet of them
    --out DIR       where to write (default renders/issue-81/swatches, git-ignored)
    --width N       each tile's width in pixels; the height follows the 1.44:1 frame (default 640)
    --samples N     Cycles samples per pixel, denoised (default 64)
"""

import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
import surroundings  # noqa: E402
from surroundings import apron, common, ground_equipment, hangar, runway, workshop  # noqa: E402

# Each stop's camera in the world (eye, lens in mm), as a `npm run blockout -- --no-render --save`
# build has them at the stop's frame (aircraft.stops_shots(), with the airframe's attitude).
EYES = {
    'C': ((0.0, 1.35, 2.42), 14.0),
    'D': ((-9.0, 2.96, 2.84), 37.7),
    'E': ((0.0, 18.52, 2.89), 43.4),
    'F': ((0.0, -26.0, 36.0), 42.4),
}
TIER = 1920  # the still tier the far tile shows pixel for pixel (plan, Resolution tiers: 1280, 1920, 2560)
CLOSE = 1.2  # metres from the swatch's point to the close-up's camera
CLOSE_LENS = 40.0
CLOSE_RISE = math.radians(35)  # the close-up looks at the surface at least this steeply

# The swatches, one per material as its place makes it: name; make, the place's call; shape, what
# the swatch is ('slab' a floor or the ground, 'wall', 'beam', 'sheet' a roof, 'pane', 'box');
# setting, where it stands ('workshop' or 'hangar', built by the place's module, or 'open'
# ground); key, the material it takes in that place's materials (workshop.materials(),
# hangar.materials()); stop and place (for the camera and the EXPOSURE); at, a point on the swatch
# that the stop's camera sees, and normal, the surface's normal there on the camera's side; and
# far, the typical distance from the stop's camera to the surfaces of that material in its view,
# measured by casting a grid of 120 × 83 rays from the camera in a `--no-render --save` build
# (the median of the hits, with the 10th to 90th percentile and the median angle to the surface).
SWATCHES = [
    {'name': 'workshop floor', 'shape': 'slab', 'setting': 'workshop', 'key': 'floor', 'stop': 'D',
     'place': 'workshop', 'at': (0.0, 0.5, 0.0), 'normal': (0, 0, 1),
     'far': 9.8,  # 7.8 to 16.4 m, 17° to the floor
     'make': lambda: common.concrete('workshop floor', (0.55, 0.54, 0.51), stains=0.55, joints=(4.4, 4.4, 0.012))},
    {'name': 'workshop starboard brick', 'shape': 'wall', 'setting': 'workshop', 'key': 'brick yz', 'stop': 'D',
     'place': 'workshop', 'at': (22.0, 6.2, 5.3), 'normal': (-1, 0, 0),  # over a window
     'far': 31.4,  # 31.0 to 31.8 m, 81° to the wall
     'make': lambda: common.brick('workshop brick', 'yz')},
    {'name': 'workshop doors', 'shape': 'wall', 'setting': 'workshop', 'key': 'door', 'stop': 'C',
     'place': 'workshop', 'at': (2.0, 25.90, 3.6), 'normal': (0, -1, 0),
     # From the geometry: the panel and the nose deck hide the doors from camera C, so no ray hit them.
     'far': 24.7,
     'make': lambda: common.timber('workshop doors', grain='Z', painted=(0.36, 0.42, 0.38))},
    {'name': 'workshop roof boards', 'shape': 'sheet', 'setting': 'workshop', 'key': 'boards', 'stop': 'C',
     'place': 'workshop', 'at': (5.61, 7.99, 8.48), 'normal': (0, 0.283, -0.959),  # a slope's underside
     'far': 10.6,  # 8.3 to 17.1 m, 22° to the boards
     'make': lambda: common.timber('workshop roof boards', grain='X', painted=(0.80, 0.79, 0.74))},
    {'name': 'workshop bench', 'shape': 'box', 'setting': 'workshop', 'key': 'bench', 'stop': 'D',
     'place': 'workshop', 'at': (21.35, 2.6, 0.92), 'normal': (0, 0, 1),  # the top of the bench under the 5th window
     # From the geometry, as the toolbox: the aircraft hides the starboard benches from the ray grid.
     'far': 30.4,
     'make': lambda: common.timber('workshop bench', (0.45, 0.32, 0.19), grain='Y')},
    {'name': 'workshop steel truss', 'shape': 'beam', 'setting': 'workshop', 'key': 'steel', 'stop': 'D',
     'place': 'workshop', 'at': (11.2, -2.06, 6.0), 'normal': (-1, 0, 0),  # a truss's bottom chord
     'far': 21.1,  # 14.1 to 28.4 m, 64° to the members' faces
     'make': lambda: common.steel('workshop steel', (0.24, 0.26, 0.25))},
    {'name': 'workshop glass', 'shape': 'pane', 'setting': 'workshop', 'key': 'glass', 'stop': 'D',
     'place': 'workshop', 'at': (22.12, 6.55, 3.2), 'normal': (-1, 0, 0),  # a starboard window, in its sash
     'far': 31.2,  # 27.6 to 31.8 m, 83° to the panes; the sash bars ('workshop sash') at 31.1 m
     'make': lambda: common.glass('workshop glass', dirt=0.3)},
    {'name': 'workshop toolbox', 'shape': 'box', 'setting': 'workshop', 'key': 'toolbox', 'stop': 'D',
     'place': 'workshop', 'at': (21.375, 1.0, 1.03), 'normal': (-1, 0, 0),  # on the bench under the 5th window
     # From the geometry: the aircraft hides the starboard benches' toolboxes from the ray grid.
     'far': 30.5,
     'make': lambda: common.paint('workshop toolbox', (0.48, 0.10, 0.07), rough=0.45, wear=0.6,
                                  under=(0.3, 0.3, 0.3))},
    {'name': 'hangar door cladding', 'shape': 'wall', 'setting': 'hangar', 'key': 'cladding door', 'stop': 'E',
     'place': 'apron', 'at': (8.0, -34.61, 12.9), 'normal': (0, 1, 0),  # the door girder's cladding
     'far': 55.2,  # 54.2 to 57.6 m, 73° to the sheet
     'make': lambda: common.corrugated('hangar door cladding', (0.40, 0.45, 0.43), axis='Z', rust=0.3, swizzle='xz', renewed=0.12,
                                       bled=(hangar.GIRDER_JOINT, hangar.DOOR_TOP + hangar.DOOR_GIRDER, 2.6))},
    {'name': 'hangar roof sheet', 'shape': 'sheet', 'setting': 'hangar', 'key': 'roof', 'stop': 'E',
     'place': 'apron', 'at': (-27.6, -69.3, 11.658), 'normal': (0.440, 0, -0.898),  # its underside, between purlins
     'far': 94.8,  # 76.1 to 121.9 m, 12° to the sheet, seen from under it through the doors
     'make': lambda: common.corrugated('hangar roof sheet', (0.46, 0.47, 0.46), axis='X', rust=0.25, swizzle='xy')},
    {'name': 'hangar floor', 'shape': 'slab', 'setting': 'hangar', 'key': 'floor', 'stop': 'E',
     'place': 'apron', 'at': (22.26, -52.28, 0.0), 'normal': (0, 0, 1),
     'far': 74.3,  # 61.1 to 91.2 m, 2° to the floor, through the doors
     'make': lambda: common.concrete('hangar floor', (0.58, 0.57, 0.54), stains=0.6, joints=(6.0, 6.0, 0.015))},
    {'name': 'apron asphalt', 'shape': 'slab', 'setting': 'open', 'key': None, 'stop': 'E',
     'place': 'apron', 'at': (6.0, 4.0, 0.0), 'normal': (0, 0, 1),
     'far': 15.8,  # 10.8 to 35.0 m, 11° to the apron
     'make': lambda: common.asphalt('apron asphalt', (0.18, 0.175, 0.165), **ground_equipment.WEAR)},
    {'name': 'runway asphalt', 'shape': 'slab', 'setting': 'open', 'key': None, 'stop': 'F',
     'place': 'runway', 'at': (-7.6, -4.09, 0.0), 'normal': (0, 0, 1),
     'far': 42.8,  # 39.0 to 53.4 m, 57° to the runway
     'make': lambda: common.asphalt('runway asphalt', (0.17, 0.17, 0.16), tracks=runway.TRACKS, aged=True)},
    {'name': 'airfield grass', 'shape': 'slab', 'setting': 'open', 'key': None, 'stop': 'F',
     'place': 'runway', 'at': (-17.09, 4.5, 0.0), 'normal': (0, 0, 1),
     'far': 50.2,  # 43.2 to 57.5 m, 46° to the ground
     'make': lambda: common.grass('airfield grass')},
]


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='swatches.py')
    p.add_argument('--only', default='')
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'renders', 'issue-81', 'swatches'))
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--samples', type=int, default=64)
    a = p.parse_args(argv)
    a.out = os.path.abspath(a.out)
    names = [s['name'] for s in SWATCHES]
    a.only = [n.strip() for n in a.only.split(',') if n.strip()] or names
    unknown = set(a.only) - set(names)
    if unknown:
        p.error(f'unknown swatches: {", ".join(sorted(unknown))}')
    return a


# --- The settings ----------------------------------------------------------------------------------


def build_workshop(place, m):
    """The workshop's floor, walls, roof and lamps, as workshop.build() makes them, and the bench
    under the starboard wall's 5th window with its toolbox, as workshop.bench() places them."""
    c = place.coll
    aircraft.box('workshop floor', (2 * workshop.HALF_W + 0.7, workshop.Y1 - workshop.Y0 + 0.7, 0.2),
                 (0, (workshop.Y0 + workshop.Y1) / 2, -0.1), c, m['floor'])
    workshop.walls(c, m)
    workshop.roof(c, m, place)
    workshop.lamps(c, m, place)
    x, y, length = workshop.BENCH_X, workshop.window_y(4), 3.2
    aircraft.box('bench top', (0.8, length, 0.07), (x, y, 0.885), c, m['bench'])
    aircraft.box('toolbox', (0.25, 0.5, 0.22), (x + 0.15, y - length / 4, 1.03), c, m['toolbox'])


def build_hangar(place, m):
    """The hangar, as hangar.build() makes it, without its props, on the apron and its grass, as
    apron.build() makes them, without the trees: the stop's camera stands on the apron."""
    c = place.coll
    common.quad('apron field', [(-3000, -3000, -0.02), (3000, -3000, -0.02), (3000, 3000, -0.02),
                                (-3000, 3000, -0.02)], c, common.grass('apron grass'))
    y0 = hangar.Y1 + 0.5
    aircraft.box('apron asphalt', (2 * apron.HALF_W, apron.Y_FAR - y0, 0.2), (0, (y0 + apron.Y_FAR) / 2, -0.101), c,
                 common.asphalt('apron asphalt', (0.18, 0.175, 0.165), **ground_equipment.WEAR))
    aircraft.box('hangar floor', (2 * hangar.HALF_W + 1.0, hangar.Y1 - hangar.Y0 + 1.0, 0.2),
                 (0, (hangar.Y0 + hangar.Y1) / 2, -0.1), c, m['floor'])
    hangar.roof(c, m, place)
    hangar.ribs(c, m)
    hangar.side_walls(c, m, place)
    hangar.ends(c, m, place)
    hangar.outside(c, m)
    hangar.lamps(c, m, place)


def build(s):
    """A fresh scene with the swatch s in its setting, lit as at its stop. Returns the scene."""
    sc = aircraft.reset(1, 1)  # the resolution and samples are set by render()
    world = sc.world.node_tree.nodes
    world['blueprint'].outputs[0].default_value = 0.0
    surroundings.sky(sc.world).default_value = 1.0
    sun = bpy.data.objects['sun']
    sun.rotation_euler = surroundings.sun_rotation()
    sun.data.energy = surroundings.SUN_WATTS
    aircraft.film_view(sc, True)  # as the film sees the places: AgX
    sc.view_settings.exposure = surroundings.EXPOSURE[s['place']]
    place = surroundings.Place(s['setting'], aircraft.collection('surroundings'))
    mat = s['make']()
    if s['setting'] == 'open':
        at = Vector(s['at'])
        aircraft.box(s['name'], (600.0, 600.0, 0.2), (at.x, at.y, at.z - 0.1), place.coll, mat)
    else:
        module = {'workshop': workshop, 'hangar': hangar}[s['setting']]
        m = module.materials()
        m[s['key']] = mat
        {'workshop': build_workshop, 'hangar': build_hangar}[s['setting']](place, m)
    return sc


def close_eye(s):
    """Where the close-up's camera stands: CLOSE metres from the swatch's point, towards the stop's
    camera, but raised to look at the surface at least CLOSE_RISE steeply."""
    at, n = Vector(s['at']), Vector(s['normal']).normalized()
    v = (Vector(EYES[s['stop']][0]) - at).normalized()
    rise = v.dot(n)
    if rise < math.sin(CLOSE_RISE):
        flat = (v - n * rise).normalized()
        v = flat * math.cos(CLOSE_RISE) + n * math.sin(CLOSE_RISE)
    return at + v * CLOSE


def camera(sc, name, eye, target, lens):
    data = bpy.data.cameras.new(name)
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = aircraft.SENSOR
    data.lens = lens
    data.clip_start = 0.01
    data.clip_end = 5000.0
    o = bpy.data.objects.new(name, data)
    sc.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    o.location = eye
    o.rotation_quaternion = aircraft.look(Vector(eye), Vector(target))
    return o


def slug(name):
    return name.replace(' ', '-')


def render(names, out, width, samples):
    """Renders the swatches named, each far and close. Returns their PNGs' paths, far then close
    for each swatch, in the order of SWATCHES."""
    os.makedirs(out, exist_ok=True)
    pngs = []
    for s in SWATCHES:
        if s['name'] not in names:
            continue
        eye, lens = EYES[s['stop']]
        dist = (Vector(s['at']) - Vector(eye)).length
        assert abs(dist - s['far']) < 0.1 * s['far'], f'{s["name"]}: at is {dist:.1f} m from {s["stop"]}, far {s["far"]}'
        for kind, cam_eye, cam_lens in (('far', Vector(eye), lens * TIER / width),
                                        ('close', close_eye(s), CLOSE_LENS)):
            t0 = time.time()
            sc = build(s)
            sc.cycles.samples = samples
            sc.render.resolution_x = width
            sc.render.resolution_y = round(width / aircraft.ASPECT / 2) * 2
            sc.camera = camera(sc, kind, cam_eye, s['at'], cam_lens)
            path = os.path.join(out, f'{slug(s["name"])}-{kind}.png')
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print(f'wrote {path} ({dist:.1f} m from {s["stop"]}; {time.time() - t0:.0f} s)' if kind == 'far' else
                  f'wrote {path} ({time.time() - t0:.0f} s)')
            pngs.append(path)
    return pngs


def sheet(pngs, out_path):
    """Puts the tiles together into one PNG at out_path: a row per pair of pngs (far, close), far on
    the left, with a gap between tiles."""
    import numpy as np
    gap = 8
    tiles = []
    for path in pngs:
        img = bpy.data.images.load(path)
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        tiles.append(px.reshape(h, w, 4))  # bottom row first, as Blender stores it
        bpy.data.images.remove(img)
    h, w = tiles[0].shape[:2]
    rows = len(tiles) // 2
    W, H = 2 * w + 3 * gap, rows * h + (rows + 1) * gap
    out = np.ones((H, W, 4), dtype=np.float32)
    out[..., :3] = 0.12
    for i in range(rows):
        y = H - gap - (i + 1) * (h + gap) + gap  # the first row at the top
        for j in range(2):
            x = gap + j * (w + gap)
            out[y:y + h, x:x + w] = tiles[2 * i + j]
    img = bpy.data.images.new('sheet', W, H, alpha=True)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    print(f'wrote {out_path}')


def main():
    a = args()
    t0 = time.time()
    pngs = render(a.only, a.out, a.width, a.samples)
    sheet(pngs, os.path.join(a.out, 'sheet.png'))
    rows = [s['name'] for s in SWATCHES if s['name'] in a.only]
    with open(os.path.join(a.out, 'sheet.txt'), 'w') as f:
        f.write('The rows of sheet.png, from the top: far (the stop\'s camera) left, close right.\n')
        for i, s in enumerate(s for s in SWATCHES if s['name'] in a.only):
            f.write(f'{i + 1:2d}  {s["name"]}  ({s["stop"]}, {s["far"]} m)\n')
    print('rows, from the top:', ', '.join(rows))
    print(f'{len(rows)} swatches in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
