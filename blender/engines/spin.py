"""The propellers' spin and their motion blur (#32; plan, "The spinning propellers: real motion
blur").

The real blades turn, and Cycles blurs them over a shutter of SHUTTER of a frame, as a film camera
does; nothing else blurs, so the moves, the cut after B and the stills stay sharp. At idle the
blades turn STEP a frame, 690 rpm at 24 frames a second: a two-blade propeller looks the same
every half turn, so each frame reads as the blades having moved back 7.5 degrees, and a 24-frame
loop turns them 23 half turns and repeats without a jump.

Each frame's turn is keyed at the frame and at half the shutter either side, with linear
interpolation, so the blur follows the turn exactly (angles(), loop_angles(), key()); a part that
appears on a frame is shown from half a frame before it (show()), since Cycles drops the blur of an
object hidden when the shutter opens; and the blur is on in the scene but off on every object but
the blades and hubs (flags()).
"""

import math

import bpy

import aircraft

STEP = math.radians(172.5)  # the turn a frame at idle: 690 rpm at 24 fps, apparently -7.5 degrees
SHUTTER = 0.20  # of a frame: about 34 degrees of smear at idle (Robert, 2026-12-08)
STEPS = 7  # motion steps on the blades and hubs, so the smear follows the arc
# Each propeller's angle as the engines appear, turned about the thrust line from level, the
# starboard blade going down: the angle the drawn blades keep until the engines land, and the one
# the turn starts from. The nose propeller's stands its port blade across the windscreen's port pane
# from camera C, clear of the centre post and the compass, so its line is seen through the glass
# (#109: from 25 to 155 degrees some of it is). At 65 it stands steeply across the pane, crossing
# the workshop's girders and braces behind it, with its tip seen above the windscreen's header; at
# 45, which showed the most, its edges lay along one of the workshop's diagonal braces and read as
# the brace's. At 65 its upper tip is the aircraft's highest point and its lower tip the foremost:
# the cameras are fitted without the blades, so neither moves a framing (#109). The wing
# propellers' keep the three at least 50 degrees apart by the half turn, so they are not in step
# at E, in the loops or at F; the port one's nearly level, so at D its drawn blades are short
# (Claude's calls).
STARTS = {'nose': math.radians(65), 'left': math.radians(165), 'right': math.radians(115)}
# Frames each engine's spin-up starts after the others', so a later detail pass can start them one
# after another by setting numbers (Robert, 2026-12-08). Each must still reach idle by E.
OFFSETS = {'nose': 0, 'left': 0, 'right': 0}
# Where the spin-up starts, as a share of the move from D to E, still to still: over its last 40%,
# from where the engines land (aircraft.SLIDE; the blockout's started at 55%, a little before).
SPIN_UP = 0.6
BLUR = 'motion_blur'  # the property that marks an object to blur (key(), flags())


def spin_up_start(first, last, offset=0):
    """The frame where the spin-up starts on the move from D to E, whose first and last frames are
    first and last, offset frames later than the others'. Fails if it would not reach idle by the
    move's last frame, so E's still is at idle, or if it would start before the move."""
    begin = first - 1 + SPIN_UP * (last - first + 2) + offset
    assert first <= begin < last, f'a spin-up offset of {offset} frames does not reach idle by E'
    return begin


def speed(f, first, last, offset=0):
    """The share of idle speed at route frame f: 0 until the spin-up starts (spin_up_start()),
    rising smoothly to 1 at the move from D to E's last frame, 1 from then on."""
    begin = spin_up_start(first, last, offset)
    return aircraft.smooth((f - begin) / (last - begin))


def _half_shutter(out, f, a, rate):
    """Adds the angle a at f and at half the shutter either side, turning rate a frame."""
    h = SHUTTER / 2
    out[f - h], out[f], out[f + h] = a - rate * h, a, a + rate * h


def angles(frames, start, first, last, offset=0):
    """The propeller's angle at each of the route frames given, in order, and at half the shutter
    either side: STEP times speed() (with the move from D to E's first and last frames and the
    engine's offset) summed frame by frame from start."""
    out, a = {}, start
    for f in frames:
        rate = STEP * speed(f, first, last, offset)
        a += rate
        _half_shutter(out, f, a, rate)
    return out


def loop_angles(start, n):
    """A loop's n frames, numbered from 0, at idle from start (the stop's still's angle), with the
    half-shutter keys either side: n of 24 turns 23 half turns, so the loop closes."""
    out = {}
    for i in range(n):
        _half_shutter(out, i, start + STEP * i, STEP)
    return out


def key(unit, angles):
    """Keys unit's propeller's turn about Y at every frame in angles (frame: angle), with linear
    interpolation, and marks its blades and hub to blur (flags())."""
    prop = unit.prop
    for f, a in sorted(angles.items()):
        prop.rotation_euler[1] = a
        prop.keyframe_insert('rotation_euler', index=1, frame=f)
    fc = aircraft.fcurves(prop).find('rotation_euler', index=1)
    for k in fc.keyframe_points:
        k.interpolation = 'LINEAR'
    for o in (unit.blades, unit.hub):
        o[BLUR] = True


def hold(obj, data_path, frames):
    """Holds obj's keyed data_path still through the shutter of each of frames: keys it at half the
    shutter either side of the frame with the frame's value, constant from the first to the last,
    so the blades blur by their turn alone and not by the aircraft's or an engine's motion. The
    motion from frame to frame happens between the shutters. Run once every key of data_path is
    in."""
    h = SHUTTER / 2
    for fc in aircraft.fcurves(obj):
        if fc.data_path != data_path:
            continue
        values = {f: fc.evaluate(f) for f in frames}  # all of them before the curve changes
        for f, v in values.items():
            for x in (f - h, f, f + h):
                fc.keyframe_points.insert(x, v)
        held = {round(x, 3) for f in values for x in (f - h, f)}  # keys' frames are 32-bit
        for k in fc.keyframe_points:
            if round(k.co.x, 3) in held:
                k.interpolation = 'CONSTANT'
        fc.update()


def flags(scene):
    """Motion blur on in the scene, with the shutter centred on the frame, and on only the objects
    key() marked, the blades and hubs: off on every other object, the camera included. Run again
    after objects are added, and before each render (write_frames())."""
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = SHUTTER
    scene.render.motion_blur_position = 'CENTER'
    for o in bpy.data.objects:
        o.cycles.use_motion_blur = bool(o.get(BLUR))
        if o.cycles.use_motion_blur:
            o.cycles.motion_steps = STEPS


def show(objs, frame, visible):
    """Shows or hides objs from frame, keyed half a frame before it, so a part that appears on a
    frame is there for the whole shutter and keeps its blur."""
    for o in objs:
        o.hide_render = o.hide_viewport = not visible
        o.keyframe_insert('hide_render', frame=frame - 0.5)
        o.keyframe_insert('hide_viewport', frame=frame - 0.5)
