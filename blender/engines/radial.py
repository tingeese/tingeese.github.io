"""The three engines (#32): nine-cylinder Pratt & Whitney R-1340 Wasp radials, the nose engine bare
and the wing engines in their ring cowls, with their exhaust collectors and pipes, in the engines
group: each slides down onto its mount at E.

Fitted by eye to photographs of 5-ATs (plan, "The engines, propellers and landing gear (#32)"):
N9637's front view for the fit at E, and the Smithsonian's 5-AT-B for the bare engine. Each engine,
in its own frame (its empty: the origin on the thrust line at the mount face, axes the airframe's,
nose +y), from the back: behind the mount face, inside the mount's tubes, the accessory section
(the rear accessory case, its two magnetos, the starter, the generator, the fuel and oil pumps and
the carburettor under it; accessories()); ahead of it the supercharger section, the nine-sided
main case, the domed nose case with its cam housing and the propeller shaft, and over
the nose case the slotted front cover N9637's three engines carry (Claude's call: it is in the
photograph E is fitted to). Round the main case, nine cylinders 40 degrees apart, the top one
upright: each a steel barrel with close, deep fins, painted dark, a cast aluminium head with its
own fins, two rocker boxes on the head (intake behind, exhaust ahead) joined by a bridge, two
pushrod tubes down the front to the cam housing, a spark plug and its lead from the harness ring
round the nose case, an intake pipe from the supercharger section to the back of the head, and an
exhaust stub from the front of the head round its side, aft to the collector ring behind the
heads. The collector's outlet runs aft and down under the nacelle on the wing engines, and out to
the sides on the nose engine, open pipes sooted inside (#115), where #31's staining lies along
the nose's lower sides (skin.materials). The wing engines have a Townend ring round the heads, a narrow ring of airfoil
section on three brackets to the rocker boxes. Each engine has a cowling round its mount and
accessory section, in two halves hinged along the top (cowl()): the nose's closing from behind the
cylinders to the firewall, each wing engine's from its ring cowl to its nacelle's front lip.

The nine cylinders are one mesh, built once and shared by all 27 cylinder objects, each turned to
its place, so the scene stays light. The engines are drawn until they land by their stand-ins
(engines.Engines.standin()): nine plain cylinders, the crankcase, the exhaust ring, the accessory
section, the ring cowl and the cowling's halves.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import aircraft
from . import Unit, check
from .layout import ENGINES, FIREWALL_Y, MOUNT_Y, WASP_R

# Along y, in each engine's frame (metres ahead of its mount face).
CYL_Y = 0.42  # the cylinders' axes
CASE_R = 0.30  # the main case's corners: nine-sided, a flat under each cylinder
CASE_Y = (0.33, 0.51)  # the main case's back and front
# The rear sections and the nose case, as (radius, y) from the mount face forward: the supercharger
# section's rear housing, its mounting flange flat in the mount face out to MOUNT_FLANGE, where it
# is bolted to the mount's lugs (nacelle.LUG_IN to the ring), the supercharger section, and from the
# main case's front the cam housing and the dome. The flange's bolts, one through each lug, are on
# MOUNT_BOLTS = (radius, at angles from the top FLANGE_BOLT_AT + k * 45 degrees), nuts ahead.
MOUNT_FLANGE = 0.228  # inside the mount ring's tube (nacelle.RING_R - TUBE_R, 0.229)
REAR = [(0.15, 0.0), (MOUNT_FLANGE, 0.0), (MOUNT_FLANGE, 0.014), (0.24, 0.022), (0.24, 0.15), (0.29, 0.165),
        (0.33, 0.205), (0.33, 0.30), (0.29, 0.335)]
MOUNT_BOLTS = (0.200, math.radians(22.5))  # as nacelle.mount() places its lugs
NOSE = [(0.285, 0.505), (0.275, 0.555), (0.25, 0.585), (0.19, 0.62), (0.12, 0.65), (0.075, 0.665)]
SHAFT = (0.06, 0.95)  # the propeller shaft's radius and its nose: the engine's whole length
# The front cover over the nose case (N9637), (radius, y) from its rim in, and its slots: SLOTS
# of them between the radii SLOT_R, each SLOT_W of a turn wide.
COVER = [(0.405, 0.59), (0.39, 0.605), (0.36, 0.625), (0.31, 0.648), (0.25, 0.672), (0.19, 0.69), (0.12, 0.70),
         (0.085, 0.70), (0.075, 0.685), (0.075, 0.665)]
COVER_STEPS = 96  # steps round the cover
SLOTS, SLOT_R, SLOT_W = 12, (0.19, 0.36), 2  # SLOT_W in steps round
HARNESS = (0.23, 0.625, 0.012)  # the ignition harness ring: radius, y, tube radius

# Each cylinder, in its own frame: x across (tangential), y along the thrust line, z out along the
# cylinder from the thrust line.
BARREL = (0.079, 0.105, 0.28, 0.445)  # the barrel's radius, its fins' outer radius, its foot and top
FIN = (0.0088, 0.0035)  # the barrel's fins' pitch and thickness at the root
HEAD = (0.445, 0.585)  # the head's foot and the top of its fins
HEAD_FIN = (0.0115, 0.0045)
HEAD_SIZE = ((0.108, 0.125), (0.080, 0.092))  # its fins' half width and half length, at the foot and top
ROCKER = (0.065, 0.616, 0.031, 0.05)  # the rocker boxes: ahead of and behind CYL_Y, their axes' z, radius, half length
PUSHROD = 0.011  # the pushrod tubes' radius
EXHAUST_R = (0.53, 0.20, 0.045)  # the collector ring: radius, y, tube radius
INTAKE_R = 0.023  # the intake pipes' radius
STUB_R = 0.024  # the exhaust stubs' radius
OUTLET_R = 0.05  # the collector's outlet pipes' radius
# The exhaust's open pipes, the nacelles' (nacelle.exhaust()) and the nose engine's side outlets: a
# steel tube EXHAUST_WALL thick, sooted inside, its open end rolled over a bead of RIM_R (Part.pipe()).
EXHAUST_WALL = 0.002
RIM_R = 0.0035
# Where each wing engine's outlet stub ends, in its engine's frame: under the engine at its mount
# face, where the nacelle's exhaust pipe (nacelle.exhaust(), airframe, built at D) takes it on aft under the nacelle.
# The engine slides down from above at E, so nothing of it may reach aft of its mount face.
OUTLET_END = (0.0, 0.0, -0.60)

# The wing engines' ring cowls: their chord, from the leading edge (RING_LE along y) aft, and
# their thickness as a share of the chord, all of it outwards from the inside: from ahead the ring
# shows as a band about a sixth of its radius deep, as N9637's do.
RING_LE = CYL_Y + 0.17
RING_CHORD = 0.28
RING_THICK = 0.36
# The inside: clear of the rocker boxes by RING_CLEAR where it comes nearest them, over their
# front (RING_OVER, the y range the rocker boxes and their covers span), and about 4 cm over them
# at the cylinders' axes (CYL_Y), as it flares out aft by RING_FLARE over the chord; its lip curls
# in by RING_LIP at the leading edge.
RING_CLEAR = 0.03
RING_OVER = (0.30, 0.53)
RING_FLARE, RING_LIP = 0.03, 0.012
RING_BRACKETS = (0, 3, 6)  # the cylinders whose rocker boxes carry its brackets

# The nose engine's accessory cowling: from behind the cylinders (y, radius) back to the firewall.
ACCESSORY = (0.21, 0.40)
# A wing engine's cowling (cowl_loops()): WING_COWL_GAP clear of the ring cowl's trailing edge and
# the nacelle's lip; its bottom cut away round the exhaust outlet's stub, COWL_CUT either side of
# the bottom over its first COWL_CUT_ROWS rows from the front.
WING_COWL_GAP = 0.002
COWL_CUT, COWL_CUT_ROWS = math.radians(14), 12
KNUCKLES = 7  # the hinge's knuckles along the top

# The accessory section behind the mount face (Claude, 2026-12-09, answering Robert's review: the
# mount's cage stood empty behind the engine). On the Wasp the mount ring bolts to the rear of the
# supercharger section, and aft of it, inside the mount's tubes, are the rear accessory case and
# what it drives: two magnetos high either side, the starter in the middle of its back, the
# generator low on the port side and the fuel pump on the starboard, the oil pump at the top, and
# the carburettor under the case, with the throttle and mixture levers on its port side. At their
# true sizes, fitted by eye to the references: the case 0.45 m across, nearly the blower section's
# size, necking in through the mount's lugs and ring; magnetos 0.12 m across, the starter's drum
# 0.17, the generator's 0.12, the carburettor 0.14 wide and 0.22 long. Engine parts may pass through
# the airframe as they come down (Robert, 2026-12-09: the scene does not simulate an engine
# install), so only where it lands matters: it clears the mount's tubes, the firewall and what
# passes through it, and the cowling by ACC_CLEAR. Each accessory: (its axis's angle from the top
# towards +x, the axis's distance from the thrust line, its body's radius, its back along y); all
# stand on the case's back, CASE_BACK. All of it is within ACC_R of the thrust line.
ACC_R = 0.235
ACC_CLEAR = 0.01  # what the accessory section clears round it, landed
ACC_CASE = [(0.0005, 0.0), (0.155, 0.0), (0.155, -0.022), (0.198, -0.036), (0.220, -0.058), (0.222, -0.095),
            (0.210, -0.112), (0.170, -0.120), (0.0005, -0.120)]
CASE_BACK = -0.12
ON = 0.158  # the accessories' axes round the starter
MAGNETO = (math.radians(45), ON, 0.060, -0.26)  # each side, at the angle and its mirror
STARTER = (0.0, 0.0, 0.085, -0.25)  # its drum; its crank's jaw reaches STARTER_JAW
STARTER_JAW = -0.305
GENERATOR = (math.radians(260), ON, 0.060, -0.275)
FUEL_PUMP = (math.radians(110), ON, 0.040, -0.20)
OIL_PUMP = (0.0, ON, 0.040, -0.22)
CARB = (0.07, (-0.215, -0.12), (-0.26, -0.04))  # the carburettor: its half width, its z range, its y range
# Where the airframe's lines, rods and leads end, at their fittings, in the engine's frame (x, y, z
# from the thrust line at the mount face): beside or behind the accessory each serves and clear of
# it by ACC_CLEAR (nose.py, nacelle.through_firewall()).
PORTS = {
    'oil': ((-0.025, -0.25, 0.16), (0.025, -0.25, 0.16)),  # the oil pump's inlet and outlet, behind it
    'fuel': ((0.15, -0.235, -0.054),),  # the fuel pump's inlet, behind it
    'controls': ((-0.10, -0.20, -0.15), (-0.10, -0.20, -0.19)),  # the carburettor's throttle and mixture levers
    'leads': ((-0.20, -0.20, 0.12), (0.20, -0.20, 0.12)),  # each magneto's ground terminal
}


def cowled(name):
    """Whether the engine named has a ring cowl: the wing engines do; the nose engine is bare."""
    return name != 'nose'


class Part:
    """A mesh built in bmesh piece by piece, each piece with one of its materials, by key (keys of
    Engines.mats). The faces carry the structure's 'member' number, which the materials read for
    each part's own tone (materials.py), and its 'grain'."""

    def __init__(self, keys):
        self.bm = bmesh.new()
        self.layers = aircraft.finish_layers(self.bm)
        self.keys = list(keys)

    def _start(self):
        return len(self.bm.verts), len(self.bm.faces)

    def _done(self, start, key, member=None):
        """Gives the faces made since start the material key (and member number); returns the
        vertices made since start."""
        bm = self.bm
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        idx = self.keys.index(key)
        for i in range(start[1], len(bm.faces)):
            bm.faces[i].material_index = idx
            if member is not None:
                bm.faces[i][self.layers[0]] = member
        return [bm.verts[i] for i in range(start[0], len(bm.verts))]

    def lathe(self, key, profile, segments, axis='Y', centre=(0, 0, 0), closed=False, caps=False, skip=None,
              member=None, phase=0.0):
        """The profile, (radius, along) points, turned round the axis through centre in segments
        steps from phase radians: Y, the thrust line, from the top towards +x; Z, a cylinder's
        axis; X across. closed joins its last point to its first; caps closes its open ends;
        skip(i, j) leaves out the face between profile points i and i + 1 at step j round. Returns
        the vertices made."""
        start = self._start()
        bm, c = self.bm, Vector(centre)
        rings = []
        for j in range(segments):
            a = phase + 2 * math.pi * j / segments
            s, co = math.sin(a), math.cos(a)
            ring = []
            for r, h in profile:
                if axis == 'Y':
                    p = (r * s, h, r * co)
                elif axis == 'Z':
                    p = (r * co, r * s, h)
                else:
                    p = (h, r * co, r * s)
                ring.append(bm.verts.new(c + Vector(p)))
            rings.append(ring)
        n = len(profile)
        for j in range(segments):
            r0, r1 = rings[j], rings[(j + 1) % segments]
            for i in range(n if closed else n - 1):
                if skip and skip(i, j):
                    continue
                k = (i + 1) % n
                bm.faces.new((r0[i], r1[i], r1[k], r0[k]))
        if caps and not closed:
            bm.faces.new([ring[0] for ring in reversed(rings)])
            bm.faces.new([ring[-1] for ring in rings])
        return self._done(start, key, member)

    def rings(self, key, outlines, member=None):
        """A solid lofted through outlines, each (points (x, y), z) in a cylinder's frame, all
        with as many points, capped at both ends. Returns the vertices made."""
        start = self._start()
        bm = self.bm
        loops = [[bm.verts.new((x, y, z)) for x, y in pts] for pts, z in outlines]
        n = len(loops[0])
        for a, b in zip(loops, loops[1:]):
            for i in range(n):
                k = (i + 1) % n
                bm.faces.new((a[i], a[k], b[k], b[i]))
        bm.faces.new(list(reversed(loops[0])))
        bm.faces.new(loops[-1])
        return self._done(start, key, member)

    def tube(self, key, pts, radius, sides=12, bend=None, closed=False):
        """A round tube along the points, its corners rounded to bend metres, capped unless
        closed. Returns the vertices made."""
        start = self._start()
        pts = [Vector(p) for p in pts]
        hints = [None] * len(pts)
        if bend:
            pts, hints = aircraft.rounded_run(pts, hints[:-1] if not closed else hints, closed, bend)
        aircraft.sweep(self.bm, self.layers, pts, hints, closed, aircraft.oval(2 * radius, 2 * radius, sides), 0.0)
        return self._done(start, key)

    def pipe(self, pts, radius, wall, sides=16, bend=None, rim=None, closed_start=False):
        """An open pipe along the points, its corners rounded to bend metres: a wall wall thick,
        'exhaust' outside and 'soot' inside, open at its last end and rolled over a bead of radius
        rim there (none if None), and open at its first unless closed_start, which closes it with
        the outside's cap. Returns its centreline, rounded."""
        pts = [Vector(q) for q in pts]
        run, hints = pts, [None] * len(pts)
        if bend:
            run, hints = aircraft.rounded_run(pts, hints[:-1], False, bend)
        walls = []
        for key, r in (('exhaust', radius), ('soot', radius - wall)):
            start = self._start()
            aircraft.sweep(self.bm, self.layers, run, hints, False, aircraft.oval(2 * r, 2 * r, sides), 0.0)
            walls.append(self._done(start, key))
        bm = self.bm
        made = set(walls[0]) | set(walls[1])
        caps = [f for f in bm.faces if len(f.verts) == sides and all(v in made for v in f.verts)]
        if closed_start:
            first = set(walls[0][:sides])
            caps = [f for f in caps if not all(v in first for v in f.verts)]
        bmesh.ops.delete(bm, geom=caps, context='FACES_ONLY')
        outside = self.keys.index('exhaust')
        ends = [(walls[0][-sides:], walls[1][-sides:])]
        if not closed_start:
            ends.append((walls[0][:sides], walls[1][:sides]))
        for o, i in ends:
            for j in range(sides):
                k = (j + 1) % sides
                bm.faces.new((o[j], o[k], i[k], i[j])).material_index = outside
        if rim:  # the bead at the open end, round the wall's middle, its back flush with the end
            d = (run[-1] - run[-2]).normalized()
            u = d.cross(Vector((0, 0, 1))).normalized()
            v = u.cross(d)
            rm = radius - wall / 2
            c = run[-1] - d * rim
            self.tube('exhaust', [c + (u * math.cos(a) + v * math.sin(a)) * rm
                                  for a in (2 * math.pi * k / 48 for k in range(48))], rim, 10, closed=True)
        return run

    def mesh(self, name, mats, sharp=35):
        """The mesh, named name, with its materials (mats by key), smooth shaded but for edges
        sharper than sharp degrees. The Part is spent."""
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for key in self.keys:
            me.materials.append(mats[key])
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(sharp))
        return me

    def object(self, name, mats, coll, parent):
        """The mesh (mesh()) as an object named name in coll, hung from parent."""
        o = bpy.data.objects.new(name, self.mesh(name, mats))
        coll.objects.link(o)
        o.parent = parent
        return o


def superellipse(w, l, n=40, p=3.0, y=0.0):
    """A rounded rectangle's outline, w across and l along y from its middle at y: the head's fins'."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((w * math.copysign(abs(c) ** (2 / p), c), y + l * math.copysign(abs(s) ** (2 / p), s)))
    return out


def turned(a):
    """The rotation that turns a cylinder's frame to the cylinder at a radians round from the top,
    towards +x."""
    return Matrix.Rotation(a, 4, 'Y')


# --- The cylinder ------------------------------------------------------------------------------------


def cylinder(mats):
    """The cylinder's mesh, the top one's, upright: the barrel, the head, the rocker boxes and
    their bridge, the pushrod tubes, the spark plug and its lead from the harness ring, the intake
    pipe and the exhaust stub. Built once and shared by every cylinder."""
    p = Part(('paint', 'head', 'polished', 'case', 'exhaust', 'lead'))
    axis = (0, CYL_Y, 0)
    r, fin_r, foot, top = BARREL
    # The barrel: its hold-down flange on the main case's flat, its core, and its fins.
    p.lathe('paint', [(r, foot - 0.01), (0.118, foot - 0.01), (0.118, foot + 0.008), (0.095, foot + 0.02),
                      (r, foot + 0.02)], 32, 'Z', axis, closed=True)
    p.lathe('paint', [(r, foot), (r, top)], 32, 'Z', axis, caps=True)
    pitch, thick = FIN
    h = foot + 0.032
    while h + thick < top - 0.004:
        p.lathe('paint', [(r - 0.002, h), (fin_r, h + 0.0004), (fin_r, h + thick - 0.0009), (r - 0.002, h + thick)],
                32, 'Z', axis, closed=True)
        h += pitch
    # The head: its core rising into a dome, and its fins, shrinking towards the top.
    core = [(0.085, 0.098, HEAD[0] - 0.01), (0.085, 0.098, HEAD[1]), (0.074, 0.087, HEAD[1] + 0.013),
            (0.052, 0.064, HEAD[1] + 0.021)]
    p.rings('head', [(superellipse(w, l, y=CYL_Y), z) for w, l, z in core])
    (w0, l0), (w1, l1) = HEAD_SIZE
    pitch, thick = HEAD_FIN
    count = round((HEAD[1] - HEAD[0] - thick) / pitch) + 1
    for k in range(count):
        z = HEAD[0] + 0.007 + k * pitch
        s = (k / (count - 1)) ** 2
        w, l = aircraft.lerp(w0, w1, s), aircraft.lerp(l0, l1, s)
        p.rings('head', [(superellipse(w, l, y=CYL_Y), z), (superellipse(w - 0.002, l - 0.002, y=CYL_Y), z + thick)])
    # The rocker boxes, across the head ahead (exhaust) and behind (intake), each on a foot, with
    # its covers and their nuts, and the bridge between them.
    dy, rz, rr, half = ROCKER
    for sy in (-1, 1):
        c = (0, CYL_Y + sy * dy, rz)
        p.lathe('head', [(rr, -half), (rr, half)], 24, 'X', c, caps=True)
        for sx in (-1, 1):
            p.lathe('head', [(rr + 0.003, sx * half), (rr + 0.003, sx * (half + 0.008))], 24, 'X', c, caps=True)
            p.lathe('polished', [(0.011, sx * (half + 0.008)), (0.011, sx * (half + 0.015))], 6, 'X', c, caps=True)
        p.rings('head', [(superellipse(0.032, 0.022, 16, 4, CYL_Y + sy * dy), z) for z in (HEAD[1] - 0.005, rz)])
    p.rings('head', [([(-0.012, CYL_Y - dy), (0.012, CYL_Y - dy), (0.012, CYL_Y + dy), (-0.012, CYL_Y + dy)], z)
                     for z in (rz, rz + 0.022)])
    # The pushrod tubes, down the front of the cylinder from the rocker arms' housings to the cam
    # housing on the nose case, with a sleeve at each end.
    for sx in (-1, 1):
        a, b = Vector((sx * 0.028, 0.545, 0.60)), Vector((sx * 0.018, 0.572, 0.282))
        p.tube('head', [(sx * 0.028, CYL_Y + dy + 0.015, rz), a], 0.014, 10)
        p.tube('polished', [a, b], PUSHROD, 10)
        for t0, t1 in ((0.0, 0.08), (0.88, 1.0)):
            p.tube('polished', [a.lerp(b, t0), a.lerp(b, t1)], PUSHROD + 0.004, 10)
    # The spark plug in the front of the head and its lead from the harness ring.
    plug = [(0.06, 0.515, 0.50), (0.082, 0.552, 0.50)]
    p.tube('polished', plug, 0.010, 6)
    p.tube('lead', [plug[1], (0.098, 0.575, 0.50)], 0.008, 8)
    hr, hy, _ = HARNESS
    p.tube('lead', [(0.0, hy, hr), (0.09, hy - 0.015, 0.31), (0.125, 0.56, 0.43), (0.098, 0.575, 0.50)], 0.005, 8,
           bend=0.04)
    # The intake pipe from the supercharger section to the back of the head.
    p.tube('case', [(0, 0.255, 0.31), (0, 0.255, 0.43), (0, 0.30, 0.49)], INTAKE_R, 12, bend=0.04)
    p.lathe('case', [(INTAKE_R + 0.006, 0.29), (INTAKE_R + 0.006, 0.31)], 12, 'Y', (0, 0, 0.49), caps=True)
    # The exhaust stub, out of the front of the head, round its side and aft to the collector.
    ring_r, ring_y, _ = EXHAUST_R
    x = 0.155
    p.tube('exhaust', [(0.06, CYL_Y + 0.08, 0.515), (0.15, CYL_Y + 0.07, 0.515), (0.158, 0.36, 0.509),
                       (x, ring_y, math.sqrt(ring_r ** 2 - x ** 2))], STUB_R, 12, bend=0.05)
    return p.mesh('engine cylinder', mats)


# --- The crankcase, the front cover, the exhaust and the cowls -----------------------------------------


def crankcase(name, mats, coll, parent):
    """The crankcase: the supercharger section's rear housing, its flange seated and bolted on the
    mount's lugs, the supercharger section, the nine-sided main case, the nose case with its cam housing, the
    propeller shaft and the ignition harness ring round the nose case. What is behind the mount
    face, the accessory section, is accessories()."""
    p = Part(('case', 'paint', 'polished', 'lead'))
    p.lathe('case', REAR, 96, caps=True)
    # The flange's bolts through the mount's lugs: a nut on each, ahead of the flange.
    br, b0 = MOUNT_BOLTS
    for k in range(8):
        a = b0 + k * math.pi / 4
        c = (br * math.sin(a), 0.0, br * math.cos(a))
        p.lathe('polished', [(0.009, 0.013), (0.009, 0.021)], 6, 'Y', c, caps=True)
        p.lathe('polished', [(0.004, 0.020), (0.004, 0.026)], 8, 'Y', c, caps=True)  # the stud's end
    # The main case: nine flats, one under each cylinder, its corners between them.
    y0, y1 = CASE_Y
    corners = [(CASE_R * 0.95, y0 - 0.005), (CASE_R, y0 + 0.012), (CASE_R, y1 - 0.012), (CASE_R * 0.95, y1)]
    p.lathe('case', corners, 9, caps=True, phase=math.radians(20))
    p.lathe('case', NOSE + [(SHAFT[0] + 0.01, NOSE[-1][1])], 48, caps=True)
    p.lathe('polished', [(SHAFT[0], NOSE[-1][1] - 0.01), (SHAFT[0], SHAFT[1] - 0.01), (SHAFT[0] - 0.012, SHAFT[1])],
            24, caps=True)
    hr, hy, ht = HARNESS
    p.tube('lead', [(hr * math.sin(2 * math.pi * i / 72), hy, hr * math.cos(2 * math.pi * i / 72)) for i in range(72)],
           ht, 10, closed=True)
    return p.object(name, mats, coll, parent)


def cover(name, mats, coll, parent):
    """The front cover over the nose case, N9637's: a dished aluminium sheet, slotted."""
    p = Part(('head',))
    inside = [i for i, ((r0, _), (r1, _)) in enumerate(zip(COVER, COVER[1:]))
              if min(r0, r1) >= SLOT_R[0] - 1e-9 and max(r0, r1) <= SLOT_R[1] + 1e-9]
    period = COVER_STEPS // SLOTS
    p.lathe('head', COVER, COVER_STEPS, skip=lambda i, j: i in inside and j % period < SLOT_W)
    o = p.object(name, mats, coll, parent)
    mod = o.modifiers.new('sheet', 'SOLIDIFY')
    mod.thickness = 0.003
    return o


def collector(name, outlets, mats, coll, parent, open_ends=False):
    """The exhaust collector ring behind the cylinder heads, and its outlet pipes (each a list of
    points from the ring): capped stubs, or with open_ends open pipes, sooted inside, their ends
    rolled over a bead (Part.pipe()), where the exhaust leaves the engine."""
    p = Part(('exhaust', 'soot'))
    r, y, t = EXHAUST_R
    p.tube('exhaust', [(r * math.sin(2 * math.pi * i / 72), y, r * math.cos(2 * math.pi * i / 72)) for i in range(72)],
           t, 16, closed=True)
    for pts in outlets:
        if open_ends:
            p.pipe(pts, OUTLET_R, EXHAUST_WALL, 16, bend=0.12, rim=RIM_R, closed_start=True)
        else:
            p.tube('exhaust', pts, OUTLET_R, 16, bend=0.12)
    return p.object(name, mats, coll, parent)


def outlet_end(name):
    """Where the wing engine named's outlet stub ends, at rest, in the level airframe's frame: the
    nacelle's exhaust pipe (nacelle.exhaust()) starts here, of radius OUTLET_R, running aft."""
    assert cowled(name), 'the nose engine\'s outlets are its own, out to the sides'
    x, _, z = ENGINES[name]
    return Vector((x, MOUNT_Y[name], z)) + Vector(OUTLET_END)


def port(name, key, i=0):
    """Where the airframe's line, rod or lead PORTS[key][i] ends for the engine named, at rest, in
    the level airframe's frame."""
    x, _, z = ENGINES[name]
    return Vector((x, MOUNT_Y[name], z)) + Vector(PORTS[key][i])


def outlets(name):
    """The collector's outlet pipes: on the wing engines a short stub down and aft from the ring's
    foot to the mount face (OUTLET_END), where the nacelle's pipe takes over; on the nose engine
    one each side from low on the ring, out past the nose's sides, ending aft of the firewall,
    where #31's staining lies along the nose's lower sides."""
    r, y, _ = EXHAUST_R
    if cowled(name):
        # Its last few centimetres run straight aft, so its open end lies in the mount face.
        x, y1, z1 = OUTLET_END
        return [[(0, y, -r), (0, y - 0.10, z1 + 0.01), (x, y1 + 0.06, z1), OUTLET_END]]
    a = math.radians(125)
    out = []
    for side in (-1, 1):
        out.append([(side * r * math.sin(a), y, r * math.cos(a)), (side * 0.52, y - 0.10, -0.34),
                    (side * 0.70, -0.15, -0.34), (side * 0.73, -0.45, -0.33)])
    return out


def ring_section():
    """The ring cowl's section, (radius, y) round from its trailing edge's outside, forward over
    the outside and back along the inside: a nearly straight inside, flaring a little aft and
    curled in at the lip, clear of the rocker boxes by RING_CLEAR where it comes nearest them,
    and an airfoil's thickness outside it."""
    def thick(x):
        return 5 * RING_THICK * RING_CHORD * (0.2969 * math.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3
                                              - 0.1036 * x ** 4)

    def inner(x):  # x from 0 at the leading edge to 1 at the trailing edge
        return RING_FLARE * x - RING_LIP * (1 - x) ** 6

    def at(y):
        return (RING_LE - y) / RING_CHORD
    lift = WASP_R + RING_CLEAR - min(inner(at(y)) for y in RING_OVER)  # inner rises aft: its ends bound it
    xs = [0.5 * (1 - math.cos(math.pi * i / 16)) for i in range(17)]  # 0 at the leading edge
    outer = [(lift + inner(x) + thick(x), RING_LE - x * RING_CHORD) for x in reversed(xs)]
    inside = [(lift + inner(x), RING_LE - x * RING_CHORD) for x in xs[1:-1]]
    return outer + inside


def ring_cowl(name, mats, coll, parent):
    """The Townend ring round a wing engine's cylinder heads."""
    p = Part(('cowl',))
    p.lathe('cowl', ring_section(), 96, closed=True)
    return p.object(name, mats, coll, parent)


def ring_brackets(name, mats, coll, parent):
    """The ring cowl's brackets: a strap up from the bridge of each of three cylinders' rocker
    boxes into the ring's inside."""
    p = Part(('paint',))
    inside = min(r for r, y in ring_section() if abs(y - CYL_Y) < 0.03)
    rz = ROCKER[1]
    for k in RING_BRACKETS:
        made = p.rings('paint', [([(-0.012, CYL_Y - 0.03), (0.012, CYL_Y - 0.03), (0.012, CYL_Y + 0.03),
                                   (-0.012, CYL_Y + 0.03)], z) for z in (rz + 0.015, inside + 0.004)])
        bmesh.ops.transform(p.bm, matrix=turned(math.radians(40 * k)), verts=made)
    return p.object(name, mats, coll, parent)


def polar(poly, a):
    """How far from the origin a ray at a radians from +z towards +x leaves the polygon poly, (x, z)
    points round it."""
    d = (math.sin(a), math.cos(a))
    far = 0.0
    for (x0, z0), (x1, z1) in zip(poly, poly[1:] + poly[:1]):
        ex, ez = x1 - x0, z1 - z0
        den = d[0] * ez - d[1] * ex
        if abs(den) < 1e-12:
            continue
        t = (x0 * ez - z0 * ex) / den  # along the ray
        u = (x0 * d[1] - z0 * d[0]) / den  # along the edge
        if t > 0 and -1e-9 <= u <= 1 + 1e-9:
            far = max(far, t)
    return far


def cowl_loops(name, steps=14, step_deg=5):
    """The cowling round the engine named's mount and accessory section, as loops of (x, y, z)
    points in its engine's frame, from front to back, each loop round from the top (angle 0)
    towards +x, with points at 0 and 180 degrees so it splits into its halves there.

    The nose's (its accessory cowling): a smooth sheet from round the back of the cylinders
    (ACCESSORY) to the fuselage's outline at the firewall, leaving and meeting each along the
    thrust line, with points at the section's corners so it meets the skin's end there. A wing
    engine's (Claude, 2026-12-09, from N9637's sheet behind each ring cowl): from the ring cowl's
    trailing edge, round its outside, closing smoothly onto the nacelle's rolled front lip
    (nacelle.FRONT_R) at the mount face, WING_COWL_GAP clear of each."""
    raw = [2 * math.pi * j / (360 // step_deg) for j in range(360 // step_deg)]
    if cowled(name):
        from .nacelle import FRONT_R
        te = min(ring_section(), key=lambda q: q[1])
        (r0, y0), (r1, y1) = (te[0], te[1] - WING_COWL_GAP), (FRONT_R + WING_COWL_GAP, WING_COWL_GAP)

        def radius(a, t):
            return aircraft.lerp(r0, r1, aircraft.smooth(t))
    else:
        zc = ENGINES['nose'][2]
        section = [(x, z - zc) for x, z in aircraft.fuselage_section(FIREWALL_Y)[0]]
        y0, r0 = ACCESSORY
        y1 = FIREWALL_Y - MOUNT_Y['nose']
        raw += [math.atan2(x, z) % (2 * math.pi) for x, z in section if math.hypot(x, z) > 1e-6]

        def radius(a, t):
            return aircraft.lerp(r0, polar(section, a), aircraft.smooth(t))
    raw = sorted(raw + [math.pi])
    angles = [a for i, a in enumerate(raw) if i == 0 or a - raw[i - 1] > 1e-4]
    loops = []
    for i in range(steps + 1):
        t = i / steps
        y = aircraft.lerp(y0, y1, t)
        loops.append([(radius(a, t) * math.sin(a), y, radius(a, t) * math.cos(a)) for a in angles])
    return loops, angles


def _half_faces(loops, angles, side, skip=None):
    """The quads of one half of the loops (side -1 port, angles from 180 to 360 degrees; 1
    starboard, 0 to 180), as rows of point indices (loop, point); skip(loop, a) leaves a quad out."""
    n = len(angles)
    pick = [j for j, a in enumerate(angles) if (a <= math.pi + 1e-6 if side > 0 else a >= math.pi - 1e-6)]
    if side < 0:
        pick.append(n)  # round to 360 degrees, the top again
    quads = []
    for i in range(len(loops) - 1):
        for j0, j1 in zip(pick, pick[1:]):
            mid = (angles[j0] + (angles[j1 % n] if j1 < n else 2 * math.pi)) / 2
            if skip and skip(i, mid):
                continue
            quads.append(((i, j0 % n), (i, j1 % n), (i + 1, j1 % n), (i + 1, j0 % n)))
    return quads


def hinge_line(loops):
    """The cowling's hinge, along its top on the vertical plane through the thrust line: (a point
    on it, the middle of the top's run, and its direction, forward), in the engine's frame."""
    front, back = Vector(loops[0][0]), Vector(loops[-1][0])
    return (front + back) / 2, (front - back).normalized()


def cowl_skip(name):
    """Which quads a cowling leaves out: under a wing engine, round the exhaust outlet's stub where
    it passes through the cowling's bottom (COWL_CUT either side of the bottom, over its first
    COWL_CUT_ROWS rows from the front)."""
    if not cowled(name):
        return None
    return lambda i, a: abs(a - math.pi) < COWL_CUT and i < COWL_CUT_ROWS


def cowl(eng, name, mats, coll):
    """The engine named's cowling round its mount and accessory section, in two halves, port and
    starboard, hinged along the top (Robert's idea, 2026-12-09; the shapes are Claude's calls): each
    half on a hinge empty ('engine_<name>_cowl_hinge_<side>', rotation about the hinge's line, its
    angle keyed by aircraft.py), both on the cowling's own empty ('engine_<name>_cowl', which comes
    down on its own, aircraft.py), at the engine's place, hung from the attitude empty. Smooth Alclad
    sheet, with the hinge's knuckles along the top, alternately on each half, and latches along the
    bottom seam. Returns the cowling's empty, its hinges as (hinge, side), and the halves, each with
    its stand-in's mesh: the same half, plain."""
    x, _, z = ENGINES[name]
    carrier = bpy.data.objects.new(f'engine_{name}_cowl', None)
    carrier.location = (x, MOUNT_Y[name], z)
    eng.add(carrier, 'engine')
    loops, angles = cowl_loops(name)
    coarse, coarse_angles = cowl_loops(name, steps=2, step_deg=30)
    at, d = hinge_line(loops)
    skip = cowl_skip(name)
    hinges, halves = [], []
    for side, label in ((-1, 'port'), (1, 'starboard')):
        h = bpy.data.objects.new(f'engine_{name}_cowl_hinge_{label}', None)
        h.parent = carrier
        h.location = at
        h.rotation_mode = 'AXIS_ANGLE'
        h.rotation_axis_angle = (0.0, *d)
        coll.objects.link(h)
        p = Part(('cowl', 'polished'))
        start = p._start()
        vs = {}
        for quad in _half_faces(loops, angles, side, skip):
            for key in quad:
                if key not in vs:
                    vs[key] = p.bm.verts.new(Vector(loops[key[0]][key[1]]) - at)
            p.bm.faces.new([vs[k] for k in quad])
        p._done(start, 'cowl')
        # The hinge's knuckles: KNUCKLES along the top, this half's every other one.
        length = (Vector(loops[0][0]) - Vector(loops[-1][0])).length
        for k in range(KNUCKLES):
            if (k % 2 == 0) != (side < 0):
                continue
            c = d * ((k + 0.5) / KNUCKLES - 0.5) * length
            half = d * (length / KNUCKLES / 2 - 0.002)
            p.tube('polished', [c - half, c + half], 0.007, 10)
        # The latches along the bottom seam, on its last rows where the seam is closed.
        bottom = angles.index(min(angles, key=lambda a: abs(a - math.pi)))
        rows = [i for i in range(len(loops)) if not (skip and skip(min(i, len(loops) - 2), math.pi))]
        for i in rows[1:-1][::max(1, len(rows) // 4)][:3]:
            q = Vector(loops[i][bottom]) - at
            p.rings('polished', [([(side * 0.004, q.y - 0.018), (side * 0.024, q.y - 0.018), (side * 0.024, q.y + 0.018),
                                    (side * 0.004, q.y + 0.018)], zz) for zz in (q.z - 0.004, q.z + 0.004)])
        o = p.object(f'engine_{name}_cowl_{label}', mats, coll, h)
        mod = o.modifiers.new('sheet', 'SOLIDIFY')
        mod.thickness = 0.0015
        mod.offset = 0.0
        sp = Part(('drawn',))
        cv = {}
        for quad in _half_faces(coarse, coarse_angles, side):
            for key in quad:
                if key not in cv:
                    cv[key] = sp.bm.verts.new(Vector(coarse[key[0]][key[1]]) - at)
            sp.bm.faces.new([cv[k] for k in quad])
        eng.add(h, 'engine')
        hinges.append((h, side))
        halves.append((o, sp.mesh(f'drawn engine_{name}_cowl_{label}', mats)))
    return carrier, hinges, halves


def _axis(angle, dist):
    """The point (x, z) dist from the thrust line at angle from the top towards +x."""
    return dist * math.sin(angle), dist * math.cos(angle)


def accessories(name, mats, coll, parent):
    """The accessory section behind the mount face (ACC_CASE and the accessories after it): the
    rear accessory case; on its back the two magnetos with their distributor caps and the leads
    from each to the harness, round the starter in the middle with its crank's jaw, the generator,
    the fuel pump and the oil pump; and under it the carburettor, with its air intake's screen
    facing down and its throttle and mixture levers. Plain shapes at their true sizes, fitted by eye
    to the references; all within ACC_R."""
    p = Part(('case', 'paint', 'polished', 'lead', 'head'))
    p.lathe('case', ACC_CASE, 48, closed=True)
    # The studs round the case's rim, where it bolts to the supercharger section.
    for k in range(20):
        x, z = _axis(2 * math.pi * (k + 0.5) / 20, 0.205)
        p.lathe('polished', [(0.007, -0.105), (0.007, -0.093)], 6, 'Y', (x, 0.0, z), caps=True)

    def body(spec, key, front_r=None, cap=None):
        """An accessory's round body along -y from the case's back, on a flange, with a cap."""
        angle, dist, r, back = spec
        x, z = _axis(angle, dist)
        c = (x, 0.0, z)
        fr = front_r or r + 0.004
        p.lathe('case', [(0.0005, CASE_BACK + 0.002), (fr, CASE_BACK + 0.002), (fr, CASE_BACK - 0.008),
                         (0.0005, CASE_BACK - 0.008)], 24, 'Y', c, closed=True)  # its mounting flange
        p.lathe(key, [(0.0005, CASE_BACK - 0.006), (r, CASE_BACK - 0.006), (r, back + 0.012), (r - 0.010, back),
                      (0.0005, back)], 24, 'Y', c, closed=True)
        if cap:
            p.lathe(cap[0], cap[1], 24, 'Y', c, closed=True)
        return Vector(c)

    # The magnetos, black, each with its distributor cap and three leads from it forward along its
    # outer side into the case's back, which carries them to the harness ring round the nose case.
    for side in (-1, 1):
        angle, dist, r, back = MAGNETO
        spec = (side * angle, dist, r, back)
        cap = [(0.0005, back + 0.002), (0.050, back + 0.002), (0.050, back - 0.014), (0.038, back - 0.026),
               (0.0005, back - 0.030)]
        c = body(spec, 'paint', cap=('lead', cap))
        out = Vector((math.sin(side * angle), 0, math.cos(side * angle)))
        across = Vector((0, 1, 0)).cross(out)
        lead_r = 0.006
        for k in (-1, 0, 1):
            off = across * (k * 0.020)
            on = out * (r + lead_r + 0.0005)  # lying along the body's outside
            p.tube('lead', [c + out * 0.026 + off + Vector((0, back - 0.022, 0)),
                            c + out * 0.044 + off + Vector((0, back - 0.026, 0)),
                            c + on + off + Vector((0, back - 0.006, 0)),
                            c + on + off + Vector((0, CASE_BACK - 0.006, 0)),
                            c + out * (r - 0.02) + off + Vector((0, CASE_BACK + 0.008, 0))], lead_r, 8, bend=0.010)
        # The ground terminal on the magneto's side, which the airframe's lead meets.
        d = Vector((math.sin(side * (angle + 1.2)), 0, math.cos(side * (angle + 1.2))))
        p.tube('polished', [c + d * (r - 0.004) + Vector((0, back + 0.05, 0)),
                            c + d * (r + 0.012) + Vector((0, back + 0.05, 0))], 0.007, 6)
    # The starter: an inertia starter's drum, its rear housing and the crank's shaft and jaw.
    angle, dist, r, back = STARTER
    body(STARTER, 'case', front_r=r + 0.004)
    p.lathe('case', [(0.0005, back + 0.001), (0.060, back + 0.001), (0.052, back - 0.025), (0.0005, back - 0.025)],
            24, 'Y', closed=True)
    p.lathe('polished', [(0.0005, back - 0.024), (0.022, back - 0.024), (0.022, STARTER_JAW + 0.012),
                         (0.028, STARTER_JAW + 0.010), (0.028, STARTER_JAW), (0.0005, STARTER_JAW)], 16, 'Y', closed=True)
    # The generator, its cooling band and end bell.
    c = body(GENERATOR, 'paint')
    _, _, r, back = GENERATOR
    p.lathe('polished', [(r + 0.002, -0.20), (r + 0.002, -0.175)], 24, 'Y', (c.x, 0.0, c.z), caps=True)
    p.lathe('case', [(0.0005, back + 0.001), (r - 0.012, back + 0.001), (r - 0.018, back - 0.012),
                     (0.0005, back - 0.012)], 16, 'Y', (c.x, 0.0, c.z), closed=True)
    # The fuel pump and the oil pump, each with its fitting.
    for spec in (FUEL_PUMP, OIL_PUMP):
        c = body(spec, 'case')
        angle, _, r, back = spec
        d = Vector((math.sin(angle), 0, math.cos(angle)))
        y = Vector((0, back + 0.04, 0))
        p.tube('polished', [c + d * (r - 0.004) + y, c + d * (r + 0.006) + y], 0.008, 6)
    # The carburettor: its body under the case, a flange onto the case, its air intake below with a
    # screen across its mouth, and the throttle and mixture levers on its port side.
    half, (z0, z1), (y0, y1) = CARB
    p.rings('case', [([(-half, y0), (half, y0), (half, y1 - 0.008), (-half, y1 - 0.008)], z) for z in (z0 + 0.012, z1)])
    p.rings('polished', [([(-half - 0.004, y1 - 0.010), (half + 0.004, y1 - 0.010), (half + 0.004, y1 + 0.004),
                           (-half - 0.004, y1 + 0.004)], z) for z in (z1 - 0.004, z1 + 0.012)])
    p.rings('head', [([(-half + 0.008, y0 + 0.010), (half - 0.008, y0 + 0.010), (half - 0.008, y1 - 0.018),
                       (-half + 0.008, y1 - 0.018)], z) for z in (z0, z0 + 0.013)])
    p.rings('paint', [([(-half + 0.012, y0 + 0.014), (half - 0.012, y0 + 0.014), (half - 0.012, y1 - 0.022),
                        (-half + 0.012, y1 - 0.022)], z) for z in (z0 - 0.0005, z0 + 0.002)])  # the screen
    for k, (_, _, pz) in enumerate(PORTS['controls']):  # the levers' bosses, by the rods' ends
        y = (y0 + y1) / 2 + (0.02 if k else -0.02)
        p.lathe('polished', [(0.012, -half - 0.003), (0.012, -half + 0.004)], 12, 'X', (0.0, y, pz + 0.01), caps=True)
    return p.object(name, mats, coll, parent)


# --- The stand-ins ------------------------------------------------------------------------------------


def standin_meshes(mats):
    """The stand-ins' plain shapes, by kind: a cylinder (in a cylinder's frame), the crankcase,
    the exhaust ring, the ring cowl and the accessory section, a plain drum (in an engine's)."""
    def made(name, build):
        p = Part(('drawn',))
        build(p)
        return p.mesh(name, mats)
    r, y, _ = EXHAUST_R
    section = ring_section()
    le = max(section, key=lambda q: q[1])
    te = min(section, key=lambda q: q[1])
    quad = [te, max(section, key=lambda q: q[0]), le, min(section, key=lambda q: q[0])]
    return {
        'cylinder': made('drawn cylinder', lambda p: p.lathe(
            'drawn', [(BARREL[1], BARREL[2]), (BARREL[1], ROCKER[1] + ROCKER[2])], 16, 'Z', (0, CYL_Y, 0), caps=True)),
        'crankcase': made('drawn crankcase', lambda p: p.lathe(
            'drawn', [(0.24, 0.0), (0.33, 0.20), (CASE_R, CASE_Y[1]), (0.10, 0.70)], 16, caps=True)),
        'exhaust': made('drawn exhaust ring', lambda p: p.tube(
            'drawn', [(r * math.sin(2 * math.pi * i / 24), y, r * math.cos(2 * math.pi * i / 24)) for i in range(24)],
            EXHAUST_R[2], 4, closed=True)),
        'ring': made('drawn ring cowl', lambda p: p.lathe('drawn', quad, 24, closed=True)),
        'accessories': made('drawn accessories', lambda p: p.lathe(
            'drawn', [(0.155, 0.0), (0.225, -0.05), (0.225, STARTER_JAW)], 16, caps=True)),
    }


# --- The engines ----------------------------------------------------------------------------------------


def build(eng):
    """Each engine: its empty at its mount face (Unit.eng, which slides), its crankcase, front
    cover, nine cylinders, exhaust collector and outlets, accessory section and ring cowl, each a
    child of the empty; its cowling's two halves on their hinges and their own empty (Unit.cowl,
    Unit.hinges), which come down on their own; and their stand-ins. Returns every object."""
    mats, coll = eng.mats, eng.detail
    cyl = cylinder(mats)
    plain = standin_meshes(mats)
    out = []
    for name, (x, _, z) in ENGINES.items():
        e = bpy.data.objects.new(f'engine_{name}', None)
        e.location = (x, MOUNT_Y[name], z)
        eng.add(e, 'engine')
        unit = eng.units[name] = Unit(e)
        made = []
        case = crankcase(f'engine_{name}_crankcase', mats, coll, e)
        made += [case, cover(f'engine_{name}_cover', mats, coll, e)]
        cyls = []
        for k in range(9):
            o = bpy.data.objects.new(f'engine_{name}_cylinder_{k}', cyl)
            coll.objects.link(o)
            o.parent = e
            o.matrix_basis = turned(math.radians(40 * k))
            o['wasp'] = 'cylinder'
            cyls.append(o)
        made += cyls
        # The nose engine's outlets are where its exhaust leaves it, open (#115); the wing engines'
        # stubs end in the nacelles' pipes (nacelle.exhaust()).
        exhaust = collector(f'engine_{name}_exhaust_ring', outlets(name), mats, coll, e, open_ends=not cowled(name))
        rear = accessories(f'engine_{name}_accessories', mats, coll, e)
        made += [exhaust, rear]
        ring = ring_cowl(f'engine_{name}_ring_cowl', mats, coll, e) if cowled(name) else None
        if ring:
            made += [ring, ring_brackets(f'engine_{name}_ring_brackets', mats, coll, e)]
        carrier, hinges, halves = cowl(eng, name, mats, coll)
        unit.cowl, unit.hinges = carrier, hinges
        made += [carrier] + [h for h, _ in hinges] + [o for o, _ in halves]
        for o in made:
            o['engine'] = name
            unit.parts.append(eng.add(o, 'engine'))
        for o, mesh in halves:
            eng.standin(o, unit, mesh)
        for o in cyls:
            eng.standin(o, unit, plain['cylinder'])
        eng.standin(case, unit, plain['crankcase'])
        eng.standin(exhaust, unit, plain['exhaust'])
        eng.standin(rear, unit, plain['accessories'])
        if ring:
            eng.standin(ring, unit, plain['ring'])
        out += [e] + made
    return out


# --- Checks ----------------------------------------------------------------------------------------------


def _parts(name):
    return {o.name: o for o in bpy.data.objects if o.get('engine') == name}


def reach(o):
    """The farthest of o's vertices from its engine's thrust line, in the engine's frame."""
    m = o.matrix_basis
    return max(math.hypot(p.x, p.z) for p in (m @ v.co for v in o.data.vertices))


def around_accessories(name):
    """The names of what stands round the engine named's accessory section once it lands: its
    mount, the firewall and what passes through it, the wing nacelle's fairing, lip and frames, and
    the cowling's halves."""
    cowls = [f'engine_{name}_cowl_port', f'engine_{name}_cowl_starboard']
    if cowled(name):
        return [f'mount_{name}', f'nacelle_{name}', f'nacelle_{name}_lip', f'nacelle_{name}_firewall',
                f'nacelle_{name}_frames', f'nacelle_{name}_lines', f'nacelle_{name}_controls',
                f'nacelle_{name}_leads', f'exhaust_pipe_{name}'] + cowls
    return ['mount_nose', 'nose_firewall', 'nose_oil_tank', 'nose_lines', 'nose_controls', 'nose_leads'] + cowls


def accessory_clearances(name):
    """How far the engine named's accessory section is from each of around_accessories() that is
    built (a placeholder's are not meshes), at the current frame: {name: metres}."""
    obj = bpy.data.objects
    rear = obj.get(f'engine_{name}_accessories')
    if rear is None:
        return {}
    return {n: check.distance(rear, obj[n]) for n in around_accessories(name)
            if n in obj and obj[n].type == 'MESH'}


def checks():
    """The radials' own checks, with the engines at rest: each engine's cylinders reach WASP_R over
    their heads; each ring cowl and each cowling's halves clear their cylinders and exhaust; the nose's exhaust pipes clear the fuselage's drawing; no exhaust
    touches a nacelle, a gear leg or a wheel; and each accessory section clears its mount, its
    firewall and what passes through it, and its cowling or nacelle by ACC_CLEAR."""
    bad = []
    obj = bpy.data.objects
    for name in ENGINES:
        for other, d in accessory_clearances(name).items():
            if d < ACC_CLEAR:
                bad.append(f'engine_{name}_accessories is {d * 100:.1f} cm from {other}')
    for name in ENGINES:
        parts = _parts(name)
        cyls = [o for o in parts.values() if o.get('wasp') == 'cylinder']
        if not cyls:
            continue  # built as its placeholder
        far = max(reach(o) for o in cyls)
        if abs(far - WASP_R) > 0.015:
            bad.append(f'{name}: the cylinders reach {far:.3f} m, not {WASP_R}')
        exhaust = parts[f'engine_{name}_exhaust_ring']
        halves = [parts[f'engine_{name}_cowl_{side}'] for side in ('port', 'starboard')]
        hit = check.clear(halves, cyls + [exhaust], 0.005)
        if cowled(name):
            hit += check.clear([parts[f'engine_{name}_ring_cowl']], cyls + [exhaust], 0.005)
        else:
            hit += check.clear([exhaust], [obj[n] for n in ('fuselage', 'fuselage forward') if n in obj], 0.005)
        airframe = [o for o in obj if o.type == 'MESH' and o.name.startswith(('nacelle_', 'gear_', 'wheel_'))]
        hit += check.clear([exhaust], airframe, 0.005)
        bad += [f'{a} touches {b}' for a, b in hit]
    return bad
