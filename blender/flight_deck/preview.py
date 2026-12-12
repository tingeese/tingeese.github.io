"""Builds the aircraft with one of the flight deck's components and renders it at stop C (#30).

    blender -b --factory-startup --python blender/flight_deck/preview.py -- --part NAME [options]

(Put --python-exit-code 1 before --python for a Python error to exit non-zero too.)

The scene is built as the aircraft script builds it (aircraft.build_scene()), with only the named
component of the flight deck, and set to stop C: the systems and the body's skin built (#108), the
wing still drawn in lines.
It renders OUT/<part>-C.png from camera C and OUT/<part>-close.png from the part's close-up
(CLOSE).

Options (after the `--`):
    --part NAME     the component to build: one of flight_deck.PARTS, or all
    --check         check the part's objects: every vertex inside the fuselage's inner surface,
                    and nothing within 0.05 m of camera C; prints 'inside: ok' and
                    'clearance: ok' or the failing objects, and exits 1 if either fails
    --out DIR       where to write (default renders/issue-30/preview, git-ignored)
    --width N       render width in pixels; the height follows the 1.44:1 frame (default 640)
    --samples N     Cycles samples per pixel, denoised (default 16)
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from flight_deck import PARTS, check  # noqa: E402

# Each part's close-up: (eye, target, lens in mm), in the level airframe's frame.
CLOSE = {
    'panel': ((0.0, 2.30, 2.45), (0.0, 2.98, 2.30), 24.0),
    'instruments': ((-0.20, 2.45, 2.40), (-0.20, 2.98, 2.32), 28.0),
    'controls': ((-0.05, 2.05, 2.30), (-0.33, 2.74, 2.05), 20.0),
    'pedals': ((0.0, 2.20, 2.10), (-0.20, 2.91, 1.67), 20.0),
    'pedestal': ((0.25, 2.10, 2.35), (0.0, 2.80, 1.90), 22.0),
    'seats': ((0.0, 1.62, 2.55), (-0.25, 2.25, 1.85), 18.0),
    'overhead': ((0.0, 2.10, 2.40), (0.0, 2.90, 2.86), 20.0),
    'cables': ((0.0, 2.20, 1.95), (0.0, 2.75, 1.30), 20.0),
    'all': ((0.0, 1.74, 2.50), (0.0, 2.98, 2.38), 20.0),
}


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='preview.py')
    p.add_argument('--part', required=True, choices=(*PARTS, 'all'))
    p.add_argument('--check', action='store_true')
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'renders', 'issue-30', 'preview'))
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--samples', type=int, default=16)
    a = p.parse_args(argv)
    a.out = os.path.abspath(a.out)
    return a


def render(sc, cam, path):
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f'wrote {path}')


def main():
    a = args()
    scene = aircraft.build_scene(a.width, a.samples, deck_parts=None if a.part == 'all' else [a.part],
                                 need_faces=False)
    sc = scene.sc
    aircraft.go_to(sc, scene.stop_frame['systems'])
    objs = [o for o in scene.groups['systems'].all_objects if o.type == 'MESH']

    failed = False
    if a.check:
        for name, bad in (('inside', check.inside(objs)),
                          ('clearance', check.clearance(objs, [scene.shots['systems'].pos]))):
            print(f'{name}: {", ".join(bad) if bad else "ok"}')
            failed |= bool(bad)

    os.makedirs(a.out, exist_ok=True)
    render(sc, scene.cam, os.path.join(a.out, f'{a.part}-C.png'))
    eye, target, lens = CLOSE[a.part]
    m = scene.att.matrix_world
    data = bpy.data.cameras.new('close')
    data.sensor_fit = 'HORIZONTAL'
    data.sensor_width = aircraft.SENSOR
    data.lens = lens
    data.clip_start = 0.01
    close = bpy.data.objects.new('close', data)
    sc.collection.objects.link(close)
    close.rotation_mode = 'QUATERNION'
    close.location = m @ Vector(eye)
    close.rotation_quaternion = aircraft.look(m @ Vector(eye), m @ Vector(target))
    render(sc, close, os.path.join(a.out, f'{a.part}-close.png'))
    sys.exit(1 if failed else 0)


main()
