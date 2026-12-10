"""Fit camera C to the interior photograph (#76).

    blender -b --factory-startup --python blender/reference/frame_c.py

Camera C stands on the centreline with no roll, as layout.py has it. This finds its eye (y, z),
its pitch and its lens so the model's windscreen and side-window corners fall where Robert clicked
them on the interior photograph (canopy-points.json), and prints EYE_C, LOOK_C and LENS_C for
flight_deck/layout.py with each point's miss. The eye is kept inside the cab and the lens to an
ultra-wide's range: a free fit of one photograph of near-planar points runs off to a long lens far
behind the bulkhead, which is how solve_canopy.py's own camera for this photo went wrong.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import numpy as np  # noqa: E402

import aircraft  # noqa: E402
from mathutils import Vector  # noqa: E402

PHOTO = 'int-md1-cockpit.jpg'
SENSOR = 36.0
clicks = json.load(open(os.path.join(HERE, 'canopy-points.json')))['photos'][PHOTO]
size = json.load(open(os.path.join(HERE, 'canopy-photos.json')))[PHOTO]['size']

foot, head = aircraft.windscreen_line('foot'), aircraft.windscreen_line('head')
ear = aircraft.windscreen_overhang()
y0 = aircraft.POSTS[0]
sill, top = aircraft.SIDE_WINDOW[1], aircraft.SIDE_WINDOW[2]
STARBOARD = {
    'ws_lo': foot(1), 'ws_hi': head(1), 'ws_tip_lo': ear[1], 'ws_tip_hi': ear[2],
    'sf_lo_f': Vector((aircraft.wall_x(y0, sill), y0, sill)), 'sf_hi_f': Vector((aircraft.wall_x(y0, top), y0, top)),
}
model = {'ws_foot': foot(0), 'ws_head': head(0)}
for k, p in STARBOARD.items():
    model['S.' + k] = p
    model['P.' + k] = Vector((-p.x, p.y, p.z))
keys = [k for k in model if k in clicks and not clicks[k].get('hidden')]
X = np.array([model[k] for k in keys])
uv = np.array([[clicks[k]['x'], clicks[k]['y']] for k in keys])


def project(y, z, pitch, f):
    """Pixels of X from an eye at (0, y, z) looking forward and pitch down, focal f widths."""
    d = X - np.array([0.0, y, z])
    c, s = math.cos(pitch), math.sin(pitch)
    ahead = d[:, 1] * c - d[:, 2] * s
    up = d[:, 1] * s + d[:, 2] * c
    px = size[0] / 2 + f * size[0] * d[:, 0] / ahead
    py = size[1] / 2 - f * size[0] * up / ahead
    return np.stack([px, py], axis=1)


def miss(v):
    return np.sqrt(np.mean(np.sum((project(*v) - uv) ** 2, axis=1))) / size[0] * 100


for lens in (11.0, 12.0, 14.0, 16.0, 18.0, 21.0):  # the fit at each fixed lens, to see how well any pinhole does
    f = lens / SENSOR
    b = None
    for y in np.arange(1.50, 2.61, 0.05):
        for z in np.arange(2.30, 3.11, 0.05):
            for pitch in np.radians(np.arange(-5, 40.1, 2.5)):
                m = miss((y, z, pitch, f))
                if b is None or m < b[0]:
                    b = (m, y, z, math.degrees(pitch))
    print(f'LENS {lens:4.0f} mm: rms {b[0]:.2f}% with the eye at y {b[1]:.2f}, z {b[2]:.2f}, {b[3]:.1f} degrees down')
best = None
for y in np.arange(1.50, 2.61, 0.05):
    for z in np.arange(2.30, 3.11, 0.05):
        for f in np.arange(0.25, 0.71, 0.025):
            for pitch in np.radians(np.arange(-5, 40.1, 2.5)):
                m = miss((y, z, pitch, f))
                if best is None or m < best[0]:
                    best = (m, (y, z, pitch, f))
v = np.array(best[1])
step = np.array([0.02, 0.02, math.radians(1), 0.01])
for _ in range(200):  # a pattern search from the grid's best, inside the same bounds
    moved = False
    for i in range(4):
        for sign in (1, -1):
            w = v.copy()
            w[i] += sign * step[i]
            if not (1.50 <= w[0] <= 2.60 and 2.30 <= w[1] <= 3.10 and 0.25 <= w[3] <= 0.70):
                continue
            if miss(w) < miss(v) - 1e-9:
                v, moved = w, True
    if not moved:
        step /= 2
        if step[0] < 1e-4:
            break
y, z, pitch, f = v
look = (0.0, y + math.cos(pitch), z - math.sin(pitch))
print(f'FIT rms {miss(v):.2f}% of the width over {len(keys)} points')
print(f'EYE_C = Vector((0.0, {y:.3f}, {z:.3f}))')
print(f'LOOK_C = Vector((0.0, {look[1]:.3f}, {look[2]:.3f}))  # {math.degrees(pitch):.1f} degrees below level')
print(f'LENS_C = {f * SENSOR:.1f}  # {math.degrees(2 * math.atan(0.5 / f)):.0f} degrees across')
for k, p, q in zip(keys, project(*v), uv):
    print(f'  {k:12s} off by {np.linalg.norm(p - q) / size[0] * 100:5.2f}%')
