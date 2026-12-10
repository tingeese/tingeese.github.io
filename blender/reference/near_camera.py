"""What the camera passes close to on a move (#76).

    blender -b BLEND --python blender/reference/near_camera.py -- MOVE [WITHIN]

BLEND is a build saved by `npm run blockout -- --no-render --save --out DIR`, MOVE a move's name
from its timeline.json ('structure-systems'), WITHIN metres (default 0.10). For each frame of the
move it prints the camera's place in the level airframe and the meshes with a vertex within WITHIN
of it, nearest first: to see that a re-framed stop's approach still clears the doorway, the crank
and the seats.
"""
import json
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
move, within = argv[0], float(argv[1]) if len(argv) > 1 else 0.10
timeline = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'timeline.json')))
m = next(x for x in timeline['moves'] if x['name'] == move)
sc = bpy.context.scene
att = bpy.data.objects['attitude']
for frame in range(m['first'], m['last'] + 2):
    sc.frame_set(frame)
    inv = att.matrix_world.inverted()
    eye = inv @ sc.camera.matrix_world.translation
    if not (-0.9 < eye.x < 0.9 and 0.5 < eye.y < 4.0):
        continue  # outside the fuselage's forward part: nothing of the flight deck near
    near = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or not o.data.vertices:
            continue
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', co)
        w = np.array(inv @ o.matrix_world)
        p = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
        d = np.sqrt(((p - np.array(eye)) ** 2).sum(1)).min()
        if d < within:
            near.append((round(float(d) * 1000), o.name))
    print(f'NEAR frame {frame}: eye ({eye.x:.2f}, {eye.y:.2f}, {eye.z:.2f})', sorted(near)[:6])
