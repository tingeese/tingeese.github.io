"""Builds the aircraft with one of the skin's parts and renders it at stop D (#31), or at another stop.

    blender -b --factory-startup --python blender/skin/preview.py -- --part NAME [options]

(Put --python-exit-code 1 before --python for a Python error to exit non-zero too.)

The scene is built as the aircraft script builds it (aircraft.build_scene()), with only the named
part of the skin, and set to stop D: the skin built, the engines still drawn in lines. It renders
OUT/<part>-D.png from camera D and OUT/<part>-close.png from the part's close-up (CLOSE). With
--stop it is set to that stop instead, as F for the wing's top in the sun, and the files are named
for it (OUT/<part>-F.png, OUT/<close>-close-F.png). It
builds without the instrument faces, leaving the panel's instruments plain if they are missing.

Options (after the `--`):
    --part NAME     the part to build: one of skin.PARTS, or all
    --check         check the part's objects: no vertex of the structure outside the skin's
                    inner face, but for check.EXEMPT and check.KNOWN (listed with their depths),
                    and the skin and its rivets inside the drawing's stand-ins (check.py); prints
                    'clearance: ok' and 'covered: ok' or the failing objects, and exits 1 if
                    either fails
    --close NAME    the close-up to render, from CLOSE (default: the part's)
    --stop NAME     the stop to render at, one of aircraft.STOPS (default skin, which is D)
    --out DIR       where to write (default renders/issue-31/preview, git-ignored)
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
from skin import PARTS, check  # noqa: E402

# Each part's close-up: (eye, target, lens in mm), in the level airframe's frame. Starting views,
# for the parts' modules to set as they are built.
CLOSE = {
    'fuselage': ((-2.6, 0.6, 2.5), (-0.9, 0.0, 2.0), 30.0),  # the cabin's port wall, from aft of D
    'wing': ((-7.0, 4.2, 3.55), (-8.5, 1.6, 3.35), 40.0),  # the port leading edge, from in front and outboard
    'glazing': ((-1.9, -0.9, 2.55), (-0.75, -1.5, 2.40), 35.0),  # the 2nd port window, from forward
    'all': ((-3.0, 0.4, 2.3), (-0.9, -0.6, 2.1), 28.0),  # the cabin's windows at D
    'registration': ((-4.6, -3.2, 2.7), (-0.45, -6.0, 2.4), 35.0),  # NC2021 and the band, from the port side aft
    # For the review of the whole skin (#31, Task 6):
    'registration_starboard': ((4.6, -3.2, 2.7), (0.45, -6.0, 2.4), 35.0),  # NC2021 on the starboard side
    'door': ((3.0, -1.8, 2.3), (0.72, -3.42, 2.1), 35.0),  # the cabin door and the band across it, starboard
    'corrugation': ((-1.6, 1.25, 2.05), (-0.73, 0.75, 1.95), 45.0),  # the port wall's ridges and a frame's seam
    'window': ((-1.55, 0.95, 2.5), (-0.74, 0.37, 2.40), 40.0),  # the 4th port window, from forward
    'fairing': ((-2.2, 4.6, 3.9), (-0.5, 1.8, 3.0), 30.0),  # the wing-root fairing, from in front and above
    'nose': ((-1.8, 5.6, 3.3), (-0.2, 3.6, 2.4), 30.0),  # the nose deck and the windscreen, from in front
    # The cab and the nose (#76): from the port forward quarter, as D but further forward, and from above.
    'canopy': ((-5.6, 8.6, 2.75), (0.0, 2.9, 2.4), 50.0),
    'canopy_high': ((-3.6, 7.2, 5.0), (0.0, 2.7, 2.6), 50.0),
    'windscreen': ((-2.3, 5.6, 3.75), (0.05, 3.1, 2.75), 55.0),  # the windscreen, its overhang and the roof's panes, close
    'overhang': ((-2.7, 4.3, 3.05), (-0.66, 3.0, 2.70), 70.0),  # the port pane's overhang and the band's end, close
    # The ailerons (#106): the wing's top is in the sun at F (--stop complete).
    'aileron': ((-9.3, -2.9, 5.9), (-8.0, -0.8, 3.3), 40.0),  # the port aileron, from above and behind
    'cove': ((-8.6, -1.5, 4.3), (-8.18, -0.70, 3.33), 50.0),  # its gap and nose at a hinge, close
    # The registration on the top of the starboard wing (#114), from above and behind, as at F
    # (--stop complete for the sun).
    'registration_wing': ((7.25, -8.0, 10.5), (7.25, 0.6, 3.5), 35.0),
}


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='preview.py')
    p.add_argument('--part', required=True, choices=(*PARTS, 'all'))
    p.add_argument('--check', action='store_true')
    p.add_argument('--close', choices=tuple(CLOSE))
    p.add_argument('--stop', choices=tuple(aircraft.STOPS), default='skin')
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'renders', 'issue-31', 'preview'))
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
    scene = aircraft.build_scene(a.width, a.samples, skin_parts=None if a.part == 'all' else [a.part],
                                 need_faces=False)
    sc = scene.sc
    aircraft.go_to(sc, scene.stop_frame[a.stop])
    letter = 'ABCDEFG'[aircraft.STOPS.index(a.stop)]
    coll = bpy.data.collections
    skins = [o for o in coll['corrugated skin'].all_objects if o.type == 'MESH']
    rivets = [o for o in coll['skin fasteners'].all_objects if o.type == 'MESH']

    failed = False
    if a.check:
        pierced = check.pierces(skins)
        known = [f'{n} ({1000 * d:.1f} mm)' for n, d in sorted(pierced.items()) if n in check.KNOWN]
        print(f'known pierces, not failures: {", ".join(known) if known else "none"}')
        for name, bad in (('clearance', sorted(n for n in pierced if n not in check.EXEMPT + check.KNOWN)),
                          ('covered', check.covered(skins + rivets, list(coll['skin stand-ins'].objects)))):
            print(f'{name}: {", ".join(bad) if bad else "ok"}')
            failed |= bool(bad)

    os.makedirs(a.out, exist_ok=True)
    render(sc, scene.cam, os.path.join(a.out, f'{a.part}-{letter}.png'))
    eye, target, lens = CLOSE[a.close or a.part]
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
    render(sc, close, os.path.join(a.out, f'{a.close or a.part}-close{"" if a.stop == "skin" else "-" + letter}.png'))
    sys.exit(1 if failed else 0)


main()
