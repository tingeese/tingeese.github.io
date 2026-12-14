"""Builds the aircraft with the engines' parts and renders one of them at stop E or D (#32).

    blender -b --factory-startup --python blender/engines/preview.py -- --part NAME [options]

(Put --python-exit-code 1 before --python for a Python error to exit non-zero too.)

The scene is built as the aircraft script builds it (aircraft.build_scene()), with only the named
part (or every part, with all) and the others as their placeholders, the blockout's shapes
(placeholders.py). It is set to
stop E (the engines landed and turning), or D for the airframe's parts (the nacelles, the nose's bay
and the gear, built at D with the skin), and renders OUT/<part>-<stop>.png from the stop's camera
and OUT/<part>-close.png from the part's close-up (CLOSE). It builds without the instrument faces,
leaving the panel's instruments plain if they are missing.

Options (after the `--`):
    --part NAME     the part to build: one of engines.PARTS, or all
    --stop d|e      the stop to render at (default: d for the airframe's parts, e for the others)
    --check         run the part's own checks (its module's checks()), or every part's with all;
                    prints 'checks: ok' or each failure, and exits 1 on any
    --close NAME    the close-up to render, from CLOSE (default: the part's)
    --out DIR       where to write (default renders/issue-32/preview, git-ignored)
    --width N       render width in pixels; the height follows the 1.44:1 frame (default 640)
    --sharp         render with the propellers' motion blur, the camera's depth of field and the
                    lens's softness at E off, to judge their shape and see the scene whole (the
                    blades are at the angle E's still has them; the files end -sharp)
    --samples N     Cycles samples per pixel, denoised (default 16)
    --loop N        render the Nth frame (from 1) of E's engine loop (with --stop e) instead of its
                    still, with the close-up's camera where it is at rest, to see the gear take the
                    shake (the files end -loopN)
    --frame N       render route frame N instead of the stop (not with --loop): from the route's
                    own camera, or with --close from that close-up only (the file is
                    <part>-frameN.png or <close>-close-frameN.png), such as the engines' arrival
                    on the move from D to E
    --hide NAME ... hide these objects (exact names) from the renders, to see what they cover,
                    such as the nose's accessory cowling or a nacelle's fairing (the files end
                    -cut)
"""

import argparse
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from engines import PARTS  # noqa: E402

AIRFRAME = ('nacelle', 'nose', 'gear')  # the parts built at D, with the skin
STOPS = {'d': 'skin', 'e': 'engines'}

# Each part's close-up: (eye, target, lens in mm), in the level airframe's frame. Set by hand
# to show each part well; those of the wing engines and the gear follow ENGINE_X.
X = aircraft.ENGINE_X
CLOSE = {
    'radial': ((-1.3, 7.2, 2.45), (0.0, 4.45, 1.95), 40.0),  # the bare nose engine, from ahead and to port
    'ring': ((1.0 - X, 5.55, 2.55), (-X, 2.6, 2.1), 40.0),  # the port engine in its ring cowl, from ahead, inboard
    'propeller': ((1.7 - X, 8.55, 2.7), (-X, 3.15, 2.1), 35.0),  # the port propeller and hub, from ahead and inboard
    'hub': ((0.45 - X, 4.45, 2.4), (-X, 3.0, 2.1), 50.0),  # the port propeller's hub and blade roots, close, from ahead
    'nacelle': ((-3.2 - X, 5.45, 1.4), (-X, 1.45, 2.1), 30.0),  # the port nacelle, from ahead, outboard and below
    'nacelle_front': ((-1.5 - X, 2.95, 2.4), (-X, 2.0, 2.02), 40.0),  # the port nacelle's open front, from D's side
    'exhaust_mouth': ((-0.75 - X, 2.65, 1.62), (-X, 2.1, 1.5), 50.0),  # the port exhaust pipe's flanged mouth, from D's side
    'exhaust_end': ((-1.0 - X, 0.15, 1.55), (-0.31 - X, 0.8, 1.70), 50.0),  # its open end, from aft and outboard
    'gauges': ((1.25 - X, 1.78, 2.66), (0.41 - X, 1.69, 2.70), 40.0),  # the port nacelle's gauges, from the flight deck's side
    # the same, from the port pilot's eye (nacelle.pilot_eye()), which is fixed by the seat, not the engine
    'seat': ((-0.39, 2.06, 2.55), (0.41 - X, 1.69, 2.70), 120.0),
    'gear': ((-2.3 - X, 5.6, 1.1), (0.3 - X, 1.6, 0.95), 30.0),  # the port main gear, from ahead and outboard
    'oleo': ((1.5 - X, 3.3, 0.75), (-X, 1.85, 0.8), 40.0),  # the port oleo and its fairing, from inboard and ahead
    'gear_side': ((-6.2 - X, 1.3, 1.0), (-X, 1.3, 1.0), 30.0),  # the port main gear from the side, square on
    # the port main wheel, close, from D's side: the tyre's sidewall, the hub's bolts and the axle's end
    'wheel': ((-3.6 - X, 3.6, 1.25), (-0.12 - X, 1.95, 0.52), 85.0),
    'tread': ((-0.12 - X, 5.2, 0.9), (-0.12 - X, 1.95, 0.46), 85.0),  # its tread, close, from ahead, as E sees it
    'nose': ((-1.5, 5.6, 2.75), (0.0, 3.85, 2.0), 32.0),  # the nose's bay, from ahead and to port, a little above
    'nose_side': ((-3.4, 3.85, 2.15), (0.0, 3.85, 2.0), 32.0),  # the nose's bay from port, square on
    'all': ((0.0, 14.0, 2.6), (0.0, 3.5, 2.0), 28.0),  # the three engines and the gear, from ahead
    # the nose engine's accessory section, from port, square on, into the bay behind the engine
    'accessories': ((-1.75, 3.92, 2.02), (0.0, 3.90, 1.95), 35.0),
    # the port engine's accessory section, from outboard, a little ahead and below (hide its fairing)
    'wing_accessories': ((-1.6 - X, 2.35, 1.80), (-X, 1.98, 2.08), 35.0),
    # the nose engine's mounting flange on its mount's lower port lugs, from port, behind and below
    # (hide its cowling and accessory section)
    'lug_seat': ((-0.52, 3.80, 1.62), (-0.17, 4.04, 1.86), 35.0),
}


def args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser(prog='preview.py')
    p.add_argument('--part', required=True, choices=(*PARTS, 'all'))
    p.add_argument('--stop', choices=tuple(STOPS))
    p.add_argument('--check', action='store_true')
    p.add_argument('--close', choices=tuple(CLOSE))
    p.add_argument('--out', default=os.path.join(HERE, '..', '..', 'renders', 'issue-32', 'preview'))
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--sharp', action='store_true')
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--loop', type=int)
    p.add_argument('--frame', type=int)
    p.add_argument('--hide', nargs='+', default=[])
    a = p.parse_args(argv)
    a.out = os.path.abspath(a.out)
    a.stop = a.stop or ('d' if a.part in AIRFRAME else 'e')
    if a.loop is not None and a.frame is not None:
        p.error('--loop and --frame are mutually exclusive: each picks the frame to render')
    if a.loop is not None and a.stop != 'e':
        p.error('--loop needs --stop e, the stop here with an engine loop')
    return a


def render(sc, cam, path):
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f'wrote {path}')


def main():
    a = args()
    scene = aircraft.build_scene(a.width, a.samples, need_faces=False,
                                 engine_parts=None if a.part == 'all' else [a.part])
    sc = scene.sc
    aircraft.go_to(sc, scene.stop_frame[STOPS[a.stop]])
    m = scene.att.matrix_world.copy()  # at rest, for the close-up
    if a.loop is not None:
        lp = next(lp for lp in scene.loops if lp['stop'] == STOPS[a.stop])
        assert 1 <= a.loop <= lp['last'] - lp['first'] + 1, f'the loop has {lp["last"] - lp["first"] + 1} frames'
        aircraft.go_to(sc, lp['first'] + a.loop - 1)

    failed = False
    if a.check:
        bad = [f for name in (PARTS if a.part == 'all' else (a.part,))
               for f in importlib.import_module(f'engines.{name}').checks()]
        print(f'checks: {", ".join(bad) if bad else "ok"}')
        failed = bool(bad)

    for name in a.hide:  # hidden for good: any keys that show it at the frame go first
        o = bpy.data.objects[name]
        curves = aircraft.fcurves(o)
        for fc in [fc for fc in curves if fc.data_path == 'hide_render']:
            curves.remove(fc)
        o.hide_render = True

    if a.sharp:  # no blur of any kind: the camera's depth of field (#118) goes too, for good
        sc.render.use_motion_blur = False
        curves = aircraft.fcurves(scene.cam.data)
        for fc in [fc for fc in curves if fc.data_path == 'dof.use_dof']:
            curves.remove(fc)
        scene.cam.data.dof.use_dof = False
        sc['softness'] = []  # and the lens's softness with it (aircraft.SOFTNESS)
    tag = ('-sharp' if a.sharp else '') + (f'-loop{a.loop}' if a.loop is not None else '') + ('-cut' if a.hide else '')
    os.makedirs(a.out, exist_ok=True)
    if a.frame is not None:
        aircraft.go_to(sc, a.frame)
        m = scene.att.matrix_world.copy()
        if not a.close:
            render(sc, scene.cam, os.path.join(a.out, f'{a.part}-frame{a.frame}{tag}.png'))
            sys.exit(1 if failed else 0)
    else:
        render(sc, scene.cam, os.path.join(a.out, f'{a.part}-{a.stop}{tag}.png'))
    eye, target, lens = CLOSE[a.close or a.part]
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
    frame = f'-frame{a.frame}' if a.frame is not None else ''
    render(sc, close, os.path.join(a.out, f'{a.close or a.part}-close{frame}{tag}.png'))
    sys.exit(1 if failed else 0)


main()
