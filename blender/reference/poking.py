"""List what pokes out through the flight deck's skin (#76).

    blender -b BLEND --python blender/reference/poking.py

BLEND is a build saved by `npm run blockout -- --no-render --save --out DIR`. For every mesh that
is not skin, glass or a stand-in, it finds the vertices forward of the bulkhead that lie outside the
drawn fuselage's forward piece (aircraft.fuselage_mesh('forward')), squarely off one of its faces,
and prints each object's worst and where. A long edge is checked along its length too: a straight
member can cut through a curved skin between its ends. The skin's own tests cover the structure;
this covers the flight deck's parts and frames too, which nothing else checks against the skin.
With STRUCTURE=1 in the environment it lists the structure as well, and with POKING=<object> it
prints that object's points.
"""
import os
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import aircraft  # noqa: E402

me = aircraft.fuselage_mesh('forward')
tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
import json  # noqa: E402
timeline = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'timeline.json')))
bpy.context.scene.frame_set(timeline['stops']['skin'])  # the objects' places are theirs at a stop
inv = bpy.data.objects['attitude'].matrix_world.inverted()
skip = ('skin', 'glazing', 'panes', 'stand-in', 'wing_', *(() if os.environ.get('STRUCTURE') else ('structure_',)), 'pulley', 'drawn', 'fuselage forward', 'surround', 'lettering', 'nose_art', 'engine', 'prop', 'nose_', 'mount')
out = []
for o in bpy.data.objects:
    if o.type != 'MESH' or any(k in o.name for k in skip) or any('lines' in c.name or 'stand-ins' in c.name for c in o.users_collection):
        continue
    worst = None
    m = inv @ o.matrix_world
    points = [m @ v.co for v in o.data.vertices]
    for e in o.data.edges:  # and along the long edges
        a, b = (points[k] for k in e.vertices)
        if (b - a).length > 0.04:
            points += [a.lerp(b, k / 8) for k in range(1, 8)]
    for p in points:
        if not 1.5 < p.y < 3.72 or abs(p.x) > 1.0 or p.z < 1.2:
            continue
        loc, n, _, d = tree.find_nearest(p, 0.04)
        if loc is None or d < 3e-4:
            continue
        off = (p - loc)
        if off.dot(n) > 0.8 * d and (worst is None or d > worst[0]):  # outside, and squarely off the face
            worst = (d, p.copy())
    if worst:
        out.append((worst[0], o.name, tuple(round(c, 3) for c in worst[1])))
        if os.environ.get('POKING') == o.name:
            for p in points:
                loc, n, _, d = tree.find_nearest(p, 0.04)
                if 1.5 < p.y < 3.72 and loc is not None and d > 3e-4 and (p - loc).dot(n) > 0.8 * d:
                    print('  VERT', tuple(round(c, 3) for c in p), round(d * 1000, 1))
for d, name, p in sorted(out, reverse=True):
    print(f'POKES {name:32s} {d * 1000:5.1f} mm at {p}')
print('POKES done', len(out))
