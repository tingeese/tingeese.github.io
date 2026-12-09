"""The main landing gear (#32): airframe, built at D in the skin group and drawn by its own edges
until then (engines.Engines.add(..., drawn=True)). The tailwheel stays the blockout's, in
aircraft.py.

Fitted by eye to photographs of 5-ATs (plan, "The engines, propellers and landing gear (#32)"):
N9637's front view and NC9645's side and three-quarter views. In the level airframe's frame
(metres; nose +y, span x, up z), each side, under its wing engine:

- the knuckle ('gear_<side>_axle', with the axle): a forged block KNUCKLE_IN inboard of the engine's
  centreline, at the axle's height (WHEEL_R) and place along y (WHEEL_Y), which every member meets;
  the axle runs outboard from it through the wheel, held by its nut. The 5-AT's axle is split: the
  knuckle swings on the radius rods, and the shock strut carries it.
- the shock strut ('gear_<side>_shock'): an oleo, nearly upright from ahead, and from the side
  running down and forward from the nacelle's 'shock' joint (nacelle.joints()) under its firewall
  frame to the knuckle, its foot 0.25 m ahead of its top: an eye on the joint's fitting, the painted barrel, its gland nut,
  and the polished piston below it, which slides in the barrel, to a fork on the knuckle.
- the leg ('gear_<side>_leg'): a streamlined tube from the knuckle up and aft to the nacelle's
  'leg' joint, under its rear frame, taking the drag.
- the radius rods ('gear_<side>_radius_rods'): a V of tubes from the knuckle inboard and up to the
  fuselage's lower longeron at the frames nearest RODS_SPREAD ahead of and behind the axle
  (longeron_ends()), clear of the nacelle's brace, which takes the frame between them. As N9637's
  and NC9645's front views show them (Claude, 2026-12-09, for Robert's review): round tubes about
  6 cm across, a third as wide again as the blockout's, each with three collars along it, tapering
  at both ends into rod ends, the fuselage's in a forked fitting bolted across.
- the wheel ('gear_<side>_wheel'): a pressed disc wheel on the axle, its rim under the tyre, its
  brake drum inboard; the brake's backing plate ('gear_<side>_brake') is fixed on the axle inside
  the drum's open side.
- the tyre ('gear_<side>_tyre', marked 'tyre', which tyres() finds): a 36 x 8 in tyre of the
  period, WHEEL_R by TYRE_W (layout.py), ribbed round its tread.

Steel tubes painted with aluminium, as the nacelles' struts are, the piston polished, the brake
enamelled grey.
"""

import math

import bpy
from mathutils import Matrix, Vector

import aircraft
from . import check
from .layout import ENGINE_X, TYRE_W, WHEEL_R, WHEEL_Y, WHEELS
from .nacelle import block, joints, strut
from .radial import Part

SIDES = (('left', -1), ('right', 1))

KNUCKLE_IN = 0.08  # the knuckle's centre inboard of the engine's centreline
KNUCKLE = (0.05, 0.06, 0.06)  # its half sizes: across, along, up
AXLE_R = 0.03
LEG = (0.085, 0.036)  # the leg's streamlined section: chord, thickness
ROD_R = 0.031  # the radius rods' tubes: about 6 cm across in the photographs
ROD_END = (0.015, 0.06, 0.13)  # their rod ends' radius and length, and where the taper reaches ROD_R
COLLARS = ((0.3, 0.5, 0.7), 0.005, 0.03)  # the collars: where along each rod, how proud, how long
ROD_FORK = (0.075, 0.042, 0.036)  # the fuselage's forked fitting: half sizes along the rod, across, up
RODS_SPREAD = 0.95  # how far ahead of and behind the axle the radius rods meet the longeron, about

# The shock strut, along its axis from the joint (metres): the eye's boss across the fitting, the
# barrel's radius and where it ends, the gland nut's, and the piston's radius.
EYE = (0.032, 0.07)  # radius, length across
BARREL_R, BARREL_END = 0.065, 0.62
GLAND = (0.073, 0.045)  # radius, length
PISTON_R = 0.034

# The tyre's section: its bead seat's radius on the rim; the tread's ribs, their depth and width.
BEAD_R = 0.254
RIBS = (-0.036, 0.0, 0.036)
RIB_DEPTH, RIB_W = 0.005, 0.005


def knuckle_centre(s):
    """The knuckle's centre on the side s (-1 left, 1 right)."""
    return Vector((s * (ENGINE_X - KNUCKLE_IN), WHEEL_Y, WHEEL_R))


def wheel_centre(s):
    return Vector((s * WHEELS[0], WHEEL_Y, WHEEL_R))


def longeron_ends(name):
    """Where name's radius rods meet the fuselage's lower longeron, ahead first: the longeron's
    centre at the frames nearest RODS_SPREAD ahead of and behind the axle (as the nacelle's brace
    meets it)."""
    ys = aircraft.frame_ys()
    out = []
    for want in (WHEEL_Y + RODS_SPREAD, WHEEL_Y - RODS_SPREAD):
        y = min(ys, key=lambda v: abs(v - want))
        ring, at = aircraft.inset_ring(y, aircraft.frame_gap(y) + 0.004 + aircraft.LOWER_LONGERON / 2)
        out.append(Vector(ring[at['floor port' if name == 'left' else 'floor starboard']]))
    return out


def along(verts, start, axis):
    """Moves verts, made along z from the origin, to run from start along axis."""
    m = Matrix.Translation(start) @ axis.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for v in verts:
        v.co = m @ v.co


def shock(eng, name, s):
    """The shock strut from the 'shock' joint down to the knuckle."""
    top = joints()[name]['shock']
    foot = knuckle_centre(s) + Vector((0, 0, KNUCKLE[2] - 0.01))
    axis = (foot - top).normalized()
    length = (foot - top).length
    p = Part(['strut', 'polished'])
    # The eye: a boss across the fitting, on the joint's bolt.
    p.lathe('strut', [(EYE[0], -EYE[1] / 2), (EYE[0], EYE[1] / 2)], 24, 'X', centre=top, caps=True)
    # The neck, the barrel and its gland nut, turned round the axis.
    barrel = [(0.026, 0.0), (0.026, 0.07), (0.05, 0.09), (BARREL_R, 0.13), (BARREL_R, BARREL_END),
              (GLAND[0], BARREL_END), (GLAND[0], BARREL_END + GLAND[1]), (PISTON_R + 0.004, BARREL_END + GLAND[1] + 0.006)]
    along(p.lathe('strut', barrel, 32, 'Z', caps=True), top, axis)
    # The piston, polished, from inside the gland nut down to the fork.
    along(p.lathe('polished', [(PISTON_R, BARREL_END), (PISTON_R, length - 0.07)], 32, 'Z', caps=True), top, axis)
    # The fork on the knuckle.
    along(p.lathe('strut', [(0.042, length - 0.09), (0.046, length - 0.07), (0.046, length + 0.02)], 24, 'Z',
                     caps=True), top, axis)
    return eng.add(p.object(f'gear_{name}_shock', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def axle(eng, name, s):
    """The knuckle and the axle through the wheel, with its nut."""
    k = knuckle_centre(s)
    c = wheel_centre(s)
    p = Part(['strut'])
    block(p, 'strut', k, (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), KNUCKLE)
    end = abs(c.x - k.x) + 0.135
    p.lathe('strut', [(AXLE_R, 0.0), (AXLE_R, s * end)], 24, 'X', centre=k, caps=True)
    nut = abs(c.x - k.x) + 0.115
    p.lathe('strut', [(0.045, s * nut), (0.045, s * (nut + 0.02))], 6, 'X', centre=k, caps=True)
    # The bolts through the knuckle: the shock strut's fork and the leg's foot.
    for dy in (0.02, -0.03):
        eng.fast.bolt(Vector((k.x - s * KNUCKLE[0], k.y + dy, k.z + 0.03)), Vector((s, 0, 0)), 2 * KNUCKLE[0])
    return eng.add(p.object(f'gear_{name}_axle', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def leg(eng, name, s):
    """The leg: a streamlined tube from the knuckle up and aft to the 'leg' joint."""
    foot = knuckle_centre(s) + Vector((0, -0.03, 0.03))
    return strut(eng, f'gear_{name}_leg', foot, joints()[name]['leg'], LEG)


def radius_rods(eng, name, s):
    """The V of radius rods from the knuckle's inboard face to the lower longeron: each a tube
    turned along its axis, tapering at both ends into a rod end, with its collars, and the
    fuselage's forked fitting round its end, bolted across."""
    start = knuckle_centre(s) + Vector((-s * (KNUCKLE[0] - 0.01), 0, 0))
    p = Part(['strut'])
    r_end, l_end, l_taper = ROD_END
    at, proud, wide = COLLARS
    for end in longeron_ends(name):
        axis = (end - start).normalized()
        n = (end - start).length
        rod = [(r_end, 0.0), (r_end, l_end), (ROD_R, l_taper), (ROD_R, n - l_taper - 0.03), (r_end, n - l_end - 0.03),
               (r_end, n)]
        along(p.lathe('strut', rod, 16, 'Z', caps=True), start, axis)
        for t in at:
            h = t * n
            band = [(ROD_R + proud - 0.002, h - wide / 2), (ROD_R + proud, h - wide / 2 + 0.003),
                    (ROD_R + proud, h + wide / 2 - 0.003), (ROD_R + proud - 0.002, h + wide / 2)]
            along(p.lathe('strut', band, 16, 'Z', caps=True), start, axis)
        across = axis.cross(Vector((0, 0, 1))).normalized()
        up = across.cross(axis).normalized()
        centre = end - axis * (ROD_FORK[0] - 0.01)
        block(p, 'strut', centre, (axis, across, up), ROD_FORK)
        eng.fast.bolt(centre - axis * 0.02 - across * ROD_FORK[1], across, 2 * ROD_FORK[1])
    return eng.add(p.object(f'gear_{name}_radius_rods', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)


def wheel(eng, name, s):
    """The wheel: hub, dished disc and rim, turned round the axle, and the brake drum inboard; and
    the brake's backing plate, fixed on the axle."""
    c = wheel_centre(s)
    # (radius, across from the wheel's middle, outboard positive), round from the hub's bore.
    disc = [(AXLE_R + 0.005, -0.10), (0.065, -0.10), (0.065, -0.035), (0.225, -0.07), (0.245, -0.088),
            (0.275, -0.088), (0.275, -0.078), (BEAD_R - 0.004, -0.07), (BEAD_R - 0.004, 0.07), (0.275, 0.078),
            (0.275, 0.088), (0.245, 0.088), (0.225, 0.07), (0.10, 0.045), (0.075, 0.07), (0.075, 0.105),
            (0.05, 0.115), (AXLE_R + 0.005, 0.115)]
    drum = [(0.06, -0.125), (0.16, -0.125), (0.165, -0.12), (0.165, -0.05), (0.06, -0.05)]
    p = Part(['strut', 'case'])
    p.lathe('strut', [(r, s * u) for r, u in disc], 48, 'X', centre=c, closed=True)
    p.lathe('case', [(r, s * u) for r, u in drum], 48, 'X', centre=c, closed=True)
    out = [eng.add(p.object(f'gear_{name}_wheel', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True)]
    p = Part(['case'])
    plate = [(AXLE_R, -0.14), (0.17, -0.14), (0.17, -0.13), (0.10, -0.128), (AXLE_R, -0.128)]
    p.lathe('case', [(r, s * u) for r, u in plate], 48, 'X', centre=c, closed=True)
    out.append(eng.add(p.object(f'gear_{name}_brake', eng.mats, eng.airframe, eng.parent), 'airframe', drawn=True))
    return out


def tyre_section(n=240):
    """The tyre's section, (radius, across) round from its tread's middle: a rounded oblong from the
    bead seat to WHEEL_R, TYRE_W across, with the ribs pressed into its tread."""
    rc, hh, hw = (BEAD_R + WHEEL_R) / 2, (WHEEL_R - BEAD_R) / 2, TYRE_W / 2
    e = 2 / 2.6  # its squareness: between an ellipse (1) and a box (0)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, sn = math.cos(a), math.sin(a)
        r = rc + hh * math.copysign(abs(c) ** e, c)
        u = hw * math.copysign(abs(sn) ** e, sn)
        if r > rc + 0.8 * hh:
            r -= RIB_DEPTH * sum(math.exp(-((u - g) / RIB_W) ** 2) for g in RIBS)
        out.append((r, u))
    return out


def tyre(eng, name, s):
    """The tyre on the wheel's rim, marked 'tyre'."""
    p = Part(['tyre'])
    p.lathe('tyre', [(r, s * u) for r, u in tyre_section()], 96, 'X', centre=wheel_centre(s), closed=True)
    o = p.object(f'gear_{name}_tyre', eng.mats, eng.airframe, eng.parent)
    o['tyre'] = True
    return eng.add(o, 'airframe', drawn=True)


def build(eng):
    """Each side's gear: the shock strut, the leg, the radius rods, the knuckle and axle, the wheel
    and its brake, and the tyre. Returns every object."""
    out = []
    for name, s in SIDES:
        out += [shock(eng, name, s), leg(eng, name, s), radius_rods(eng, name, s), axle(eng, name, s)]
        out += wheel(eng, name, s)
        out.append(tyre(eng, name, s))
    return out


def tyres():
    """The main wheels' tyres in the current scene, marked 'tyre' (the placeholder's wheels too):
    not those of an earlier build left in Blender's data."""
    return [o for o in bpy.context.scene.objects if o.get('tyre')]


def checks():
    """The gear's own checks, at the current frame: the tyres stand on the ground; each shock strut
    and leg meets its nacelle's fitting and the knuckle, and each V of radius rods the knuckle and
    the fuselage's lower longeron; and each tyre clears the struts, the brake and the nacelle."""
    bad = [f'{n} is off the ground' for n in check.grounded(tyres())]
    obj = bpy.context.scene.objects  # this build's, as tyres()
    if 'gear_left_axle' not in obj:
        return bad  # built as its placeholder
    longerons = obj['fuselage_lower_longerons']
    for name, _ in SIDES:
        axle_o = obj[f'gear_{name}_axle']
        # none with the nacelle as its placeholder
        fittings = obj.get(f'nacelle_{name}_gear_fittings')
        for part in ('shock', 'leg'):
            o = obj[f'gear_{name}_{part}']
            if fittings and not check.joined(o, fittings):
                bad.append(f'{o.name} does not meet {fittings.name}')
            if not check.joined(o, axle_o):
                bad.append(f'{o.name} does not meet {axle_o.name}')
        rods = obj[f'gear_{name}_radius_rods']
        for target in (axle_o, longerons):
            if not check.joined(rods, target):
                bad.append(f'{rods.name} does not meet {target.name}')
        others = [obj[f'gear_{name}_{n}'] for n in ('shock', 'leg', 'radius_rods', 'brake')] + [obj[f'nacelle_{name}']]
        bad += [f'{a} touches {b}' for a, b in check.clear([obj[f'gear_{name}_tyre']], others, 0.01)]
    return bad
