"""Render the model from the cameras solve_canopy.py found, to lay over the photographs (#76).

    blender -b BLEND --python blender/reference/overlay.py -- --out DIR [--photos a.jpg,b.jpg] [--stop engines]

BLEND is a build saved by `npm run blockout -- --no-render --save --out DIR`. Each render is the
photo's shape, 1600 px wide, on a clear background; scripts lay it over the photo.

    --hide NAMES    objects to leave out, comma-separated
    --view NAME:ex,ey,ez:lx,ly,lz:lens
                    also a view from that eye towards that point, in the level airframe: plain
                    grey, or with --samples N the scene as built (its materials, light and
                    surroundings, no lines) at N samples
"""
import argparse
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
ap.add_argument('--photos', default='')
ap.add_argument('--stop', default='engines')
ap.add_argument('--hide', default='', help='objects to leave out, by name, comma-separated (the glass, to see in)')
ap.add_argument('--view', action='append', default=[], help='NAME:ex,ey,ez:lx,ly,lz:lens, a plain grey view from that eye, in the level airframe')
ap.add_argument('--samples', type=int, default=0, help='render the views as built, with Cycles at this many samples')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
fit = json.load(open(os.path.join(here, 'canopy-fit.json')))
timeline = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), 'timeline.json')))
sc = bpy.context.scene
stops = timeline['stops']
frame = stops[args.stop]
sc.frame_set(frame)
engine = sc.render.engine
for name in ('workshop', 'apron', 'runway', 'hangar', 'surroundings'):
    for c in bpy.data.collections:
        if name in c.name.lower() and not args.samples:
            c.hide_render = True
for name in filter(None, args.hide.split(',')):
    bpy.data.objects[name].hide_render = True
attitude = bpy.data.objects['attitude']
cam = bpy.data.objects.new('overlay', bpy.data.cameras.new('overlay'))
sc.collection.objects.link(cam)
cam.parent = attitude
cam.data.sensor_fit = 'HORIZONTAL'
cam.data.sensor_width = 36
cam.data.clip_start, cam.data.clip_end = 0.05, 2000
sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sc.render.use_compositing = False
sc.render.use_sequencer = False
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'SINGLE'
sc.display.shading.single_color = (0.95, 0.35, 0.1)
sc.display.shading.show_object_outline = True
sc.display.shading.show_cavity = True
sc.render.film_transparent = True
sc.render.use_freestyle = False
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.frame_set(frame)
wanted = [p for p in args.photos.split(',') if p] or ([] if args.view else list(fit['cameras']))
for photo in wanted:
    c = fit['cameras'][photo]
    v = Vector(c['rotation'])
    R = Matrix.Rotation(v.length, 3, v.normalized()) if v.length > 1e-9 else Matrix.Identity(3)
    m = (R.transposed() @ Matrix.Diagonal((1, -1, -1))).to_4x4()
    m.translation = c['eye']
    cam.matrix_local = m
    cam.data.lens = c['focal'] * 36
    w, h = c['size']
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, round(1600 * h / w), 100
    sc.render.filepath = os.path.join(args.out, os.path.splitext(photo)[0] + '.png')
    bpy.ops.render.render(write_still=True)

sc.render.film_transparent = False
if args.samples:
    sc.render.engine = engine
    sc.cycles.samples = args.samples
    sc.render.image_settings.color_mode = 'RGB'
    for layer in sc.view_layers:
        layer.use = layer.name != 'lines'
sc.display.shading.single_color = (0.75, 0.76, 0.78)
sc.display.shading.show_shadows = True
sc.display.shading.shadow_intensity = 0.3
sc.world.color = (0.9, 0.92, 0.95)
cam.data.sensor_fit = 'AUTO'
for view in args.view:
    name, eye, look, lens = view.split(':')
    eye, look = (Vector(float(v) for v in a.split(',')) for a in (eye, look))
    cam.matrix_local = Matrix.Translation(eye) @ (look - eye).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    cam.data.lens = float(lens)
    sc.render.resolution_x, sc.render.resolution_y = 1800, 1250
    sc.render.filepath = os.path.join(args.out, name + '.png')
    bpy.ops.render.render(write_still=True)
