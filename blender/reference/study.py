"""A study of the nose and cab's shape as solve_canopy.py found it, for looking at (#76).

    blender -b BLEND --python blender/reference/study.py -- --out FILE.png [--eye x,y,z] [--look x,y,z] [--lens MM]

BLEND is a build saved by `npm run blockout -- --no-render --save --out DIR`. The model's own nose,
flight deck and structure are hidden and a plain surface is put in their place: sections through
the solved landmarks (canopy-fit.json), widened by WIDEN to meet the model's fuselage, with
straight lines between them. It is not the model's geometry and has no frames, fasteners or
corrugation: it shows the proportions only.
"""
import argparse
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--eye', default='-5.2,8.2,3.3')
ap.add_argument('--look', default='0,2.9,2.45')
ap.add_argument('--lens', type=float, default=50)
ap.add_argument('--stop', default='engines')
ap.add_argument('--photo', help="render from this photo's solved camera, on a clear background, to lay over it")
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
P = {k: Vector(v['at']) for k, v in json.load(open(os.path.join(here, 'canopy-fit.json')))['points'].items()}
WIDEN = 1.12  # NC8407's half widths to the model's fuselage at the cab's aft end
for p in P.values():
    p.x *= WIDEN


def curve(*knots):
    """A function of y through (y, value) knots, straight between them and held beyond."""
    knots = sorted(knots)

    def f(y):
        if y <= knots[0][0]:
            return knots[0][1]
        for (y0, v0), (y1, v1) in zip(knots, knots[1:]):
            if y <= y1:
                return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
        return knots[-1][1]
    return f


AFT, RING = 1.48, P['ring_top'].y
CORNER, APEX = P['ws_lo'].y, P['ws_foot'].y
belly = curve((AFT, 1.25), (2.4, 1.26), (3.0, 1.28), (P['belly_front'].y, P['belly_front'].z), (RING, P['ring_bottom'].z))
floor_w = curve((AFT, 0.81), (1.9, 0.80), (2.6, 0.77), (3.0, 0.71), (P['belly_front'].y, P['belly_front'].x), (RING, 0.30))
sill_x = curve((AFT, 0.76), (P['sa_lo_a'].y, P['sa_lo_a'].x), (P['sa_lo_k'].y, P['sa_lo_k'].x), (P['sf_lo_a'].y, P['sf_lo_a'].x), (CORNER, P['ws_lo'].x),
               (P['panel_top'].y, P['panel_top'].x - 0.02), (APEX, 0.50), (RING, P['ring_side'].x))
sill_z = curve((AFT, 2.62), (P['sa_lo_a'].y, P['sa_lo_a'].z), (P['sa_lo_k'].y, P['sa_lo_k'].z), (CORNER, P['ws_lo'].z),
               (P['panel_top'].y, 2.55), (APEX, 2.47), (RING, 2.30))
head_x = curve((AFT, 0.76), (P['sa_hi_a'].y, P['sa_hi_a'].x), (P['sf_hi_a'].y, P['sf_hi_a'].x), (CORNER, P['ws_hi'].x))
head_z = curve((AFT, 2.80), (P['sa_hi_a'].y, P['sa_hi_a'].z), (P['sf_hi_a'].y, P['sf_hi_a'].z), (CORNER, P['ws_hi'].z))
edge_x = curve((AFT, 0.72), (P['roof_wing'].y, 0.70), (P['rf_ao'].y, P['rf_ao'].x), (P['rf_fo'].y, P['rf_fo'].x))  # the roof's outer edge
edge_z = curve((AFT, 3.06), (P['roof_wing'].y, 3.05), (P['rf_ao'].y, P['rf_ao'].z), (P['rf_fo'].y, P['rf_fo'].z))
inner_x = curve((AFT, 0.48), (P['roof_wing'].y, P['roof_wing'].x), (P['rf_ai'].y, P['rf_ai'].x), (P['rf_fi'].y, P['rf_fi'].x))
inner_z = curve((AFT, 3.32), (P['roof_wing'].y, P['roof_wing'].z), (P['rf_ai'].y, P['rf_ai'].z), (P['rf_fi'].y, P['rf_fi'].z))
crown = curve((AFT, 3.37), (P['roof_wing'].y, 3.34), (P['rf_ai'].y, P['rf_ai'].z + 0.05), (P['rf_fi'].y, P['rf_fi'].z + 0.03), (APEX, P['ws_head'].z + 0.04))
deck = curve((APEX, P['ws_foot'].z), (RING, P['ring_top'].z))  # the nose's top on the centreline
HEADER = 0.04
SEGMENTS = (('floor', 3), ('side', 6), ('deck', 3), ('glass', 1), ('eave', 2), ('roof', 3), ('crown', 3))


def section(y):
    """The starboard half's outline at y, bottom centre to top centre, as [(name, [(x, z), ...])]."""
    zb = belly(y)
    low = [(0, zb), (floor_w(y) - 0.07, zb)]
    side = [(floor_w(y), zb + 0.07), (sill_x(y), sill_z(y))]
    if y <= CORNER:  # the cab: side windows under an eave, and the roof
        glass = [(head_x(y), head_z(y))]
        return [('floor', low), ('side', side), ('deck', [side[-1]]), ('glass', glass), ('eave', [(edge_x(y), edge_z(y))]),
                ('roof', [(inner_x(y), inner_z(y))]), ('crown', [(0, crown(y))])]
    if y <= APEX:  # beside the windscreen: the deck in to the pane, the pane, the header and the roof
        s = (APEX - y) / (APEX - CORNER)
        foot = P['ws_foot'].lerp(P['ws_lo'], s)
        head = P['ws_head'].lerp(P['ws_hi'], s)
        top = (head.x * 0.97, head.z + HEADER)
        return [('floor', low), ('side', side), ('deck', [(foot.x, foot.z)]), ('glass', [(head.x, head.z)]), ('eave', [top]),
                ('roof', [(top[0] * 0.55, max(top[1], crown(y) - 0.02))]), ('crown', [(0, crown(y))])]
    top = (0, deck(y))  # the nose: the deck over to the centreline
    return [('floor', low), ('side', side), ('deck', [(sill_x(y) * 0.55, lerp(sill_z(y), top[1], 0.8))]), ('glass', [top]), ('eave', [top]),
            ('roof', [top]), ('crown', [top])]


def lerp(a, b, t):
    return a + (b - a) * t


def ring(y):
    """section(y) with each stretch cut into its SEGMENTS' steps, rounded towards an ellipse ahead of
    the windscreen: [(name of the stretch the step after the point is in, x, z), ...]."""
    out, last = [], None
    for (name, pts), (_, n) in zip(section(y), SEGMENTS):
        for p in pts if last is None else [last] + pts:
            pass
        chain = pts if last is None else [last] + pts
        if last is None:
            chain = pts
            steps = [(chain[0], name)] + [((lerp(chain[0][0], chain[1][0], i / (n - 1)), lerp(chain[0][1], chain[1][1], i / (n - 1))), name) for i in range(1, n)]
        elif name == 'side':
            a, b, c = chain
            steps = [(b, name)] + [((lerp(b[0], c[0], i / (n - 1)), lerp(b[1], c[1], i / (n - 1))), name) for i in range(1, n)]
        else:
            a, b = chain[0], chain[-1]
            steps = [((lerp(a[0], b[0], i / n), lerp(a[1], b[1], i / n)), name) for i in range(1, n + 1)]
        out += steps
        last = pts[-1]
    if y > APEX:
        r = min(1.0, (y - APEX) / (RING - APEX))
        r = r * r * (3 - 2 * r)
        zb, zt = belly(y), deck(y)
        a = max(sill_x(y), floor_w(y) * 0.9)
        m = len(out) - 1
        rounded = []
        for i, ((x, z), name) in enumerate(out):
            t = -math.pi / 2 + math.pi * i / m
            e = (a * math.cos(t), (zb + zt) / 2 + (zt - zb) / 2 * math.sin(t))
            rounded.append(((lerp(x, e[0], r), lerp(z, e[1], r)), name))
        out = rounded
    return out


ys = sorted({AFT + (RING - AFT) * i / 60 for i in range(61)} | {CORNER, APEX, P['sa_lo_a'].y, P['sf_lo_a'].y, P['sa_lo_f'].y}, reverse=True)
rings = [ring(y) for y in ys]
skin, glass = bmesh.new(), bmesh.new()
for sign in (1, -1):
    for (y0, r0), (y1, r1) in zip(zip(ys, rings), zip(ys[1:], rings[1:])):
        ym = (y0 + y1) / 2
        for i in range(len(r0) - 1):
            name = r0[i + 1][1]
            quad = [Vector((sign * r[j][0][0], y, r[j][0][1])) for r, y, j in ((r0, y0, i), (r0, y0, i + 1), (r1, y1, i + 1), (r1, y1, i))]
            if (quad[0] - quad[1]).length < 1e-6 and (quad[2] - quad[3]).length < 1e-6:
                continue
            post = P['sa_lo_f'].y < ym < P['sf_lo_a'].y
            pane = name == 'glass' and ((P['sa_lo_a'].y < ym < CORNER - 0.03 and not post) or CORNER < ym < APEX - 0.02)
            bm = glass if pane else skin
            vs = []
            for q in quad:
                if not vs or (vs[-1].co - q).length > 1e-6:
                    vs.append(bm.verts.new(q))
            if len(vs) >= 3:
                bm.faces.new(vs if sign > 0 else list(reversed(vs)))
    # The windscreen's frame carries on outboard past the corner post, and the large roof pane.
    tip = [Vector((sign * P[k].x, P[k].y, P[k].z)) for k in ('ws_lo', 'ws_tip_lo', 'ws_tip_hi', 'ws_hi')]
    skin.faces.new([skin.verts.new(q) for q in tip])
    pane = [Vector((sign * P[k].x, P[k].y, P[k].z + 0.006)) for k in ('rf_fo', 'rf_fi', 'rf_ai', 'rf_ao')]
    glass.faces.new([glass.verts.new(q) for q in pane])

sc = bpy.context.scene
sc.frame_set(json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'timeline.json')))['stops'][args.stop])
attitude = bpy.data.objects['attitude']
hide = ('flight deck', 'systems', 'structure', 'workshop', 'apron', 'runway', 'hangar', 'stand-ins', 'lines', 'fasteners')
for c in bpy.data.collections:
    if any(h in c.name.lower() for h in hide):
        c.hide_render = True
        for o in c.objects:
            o.hide_render = True
for o in bpy.data.objects:
    if o.name.startswith(('engine_nose_cowl', 'nose_', 'skin wing fairing', 'nose_art', 'flight_deck')):
        o.hide_render = True
study = {}
for name, bm, colour in (('study skin', skin, (0.16, 0.36, 0.62, 1)), ('study glass', glass, (0.05, 0.07, 0.09, 1))):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.parent = attitude
    o.color = colour
    study[name] = o
for o in bpy.data.objects:
    if o.name not in study and o.type == 'MESH':
        o.color = (0.72, 0.73, 0.75, 1)
cam = bpy.data.objects.new('study', bpy.data.cameras.new('study'))
sc.collection.objects.link(cam)
cam.parent = attitude
eye, look = (Vector(float(v) for v in a.split(',')) for a in (args.eye, args.look))
cam.matrix_local = Matrix.Translation(eye) @ (look - eye).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
# Level the horizon to the ground, not the airframe.
cam.data.lens, cam.data.clip_start, cam.data.clip_end = args.lens, 0.05, 2000
if args.photo:
    c = json.load(open(os.path.join(here, 'canopy-fit.json')))['cameras'][args.photo]
    v = Vector(c['rotation'])
    m = (Matrix.Rotation(v.length, 3, v.normalized()).transposed() @ Matrix.Diagonal((1, -1, -1))).to_4x4()
    m.translation = c['eye']
    cam.matrix_local = m
    cam.data.sensor_fit, cam.data.sensor_width, cam.data.lens = 'HORIZONTAL', 36, c['focal'] * 36
sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.use_compositing = sc.render.use_sequencer = sc.render.use_freestyle = False
sh = sc.display.shading
sh.light, sh.color_type, sh.show_shadows, sh.show_cavity, sh.show_object_outline = 'STUDIO', 'OBJECT', True, True, True
sh.shadow_intensity = 0.35
sc.display.render_aa = '16'
sc.render.film_transparent = False
sc.world.color = (0.9, 0.92, 0.95)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1800, 1250, 100
if args.photo:
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.resolution_x, sc.render.resolution_y = 1600, round(1600 * c['size'][1] / c['size'][0])
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = args.out
bpy.ops.render.render(write_still=True)
