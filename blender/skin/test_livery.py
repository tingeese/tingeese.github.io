"""Tests of the skin's livery (#31): the blue band, the registration, on the fuselage and on the
top of the starboard wing (#114), and the mark on the nose (#34), as the skin's material paints
them (materials.py), read from the shader's own node groups.

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_livery.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
"""

import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from skin import common, materials, wing  # noqa: E402
from skin.testing import run  # noqa: E402

MATH = {
    'ADD': lambda a, b: a + b, 'SUBTRACT': lambda a, b: a - b, 'MULTIPLY': lambda a, b: a * b,
    'DIVIDE': lambda a, b: a / b if b else 0.0, 'ABSOLUTE': lambda a, b: abs(a),
    'LESS_THAN': lambda a, b: float(a < b), 'GREATER_THAN': lambda a, b: float(a > b),
    'MINIMUM': min, 'MAXIMUM': max, 'SIGN': lambda a, b: float((a > 0) - (a < 0)),
}


def evaluate(group, output, position, normal=(0.0, 0.0, 1.0)):
    """The value of a node group's output for the input 'Position' (and 'Normal', for the groups
    that take the face's normal: the wing's registration, #114), worked out from its nodes: the
    few kinds the livery's groups use (separate and combine XYZ, math, clamped linear map range)."""
    out = group.nodes['Group Output'].inputs[output]

    def socket(s):
        if s.is_linked:
            link = s.links[0]
            return node(link.from_node, link.from_socket)
        v = s.default_value
        return Vector(v) if hasattr(v, '__len__') else v

    def node(nd, out_socket):
        ins = [socket(s) for s in nd.inputs]
        if nd.type == 'GROUP_INPUT':
            return Vector(normal if out_socket.name == 'Normal' else position)
        if nd.type == 'SEPXYZ':
            return ins[0]['XYZ'.index(out_socket.name)]
        if nd.type == 'COMBXYZ':
            return Vector(ins[:3])
        if nd.type == 'MATH':
            v = MATH[nd.operation](ins[0], ins[1])
            return min(max(v, 0.0), 1.0) if nd.use_clamp else v
        if nd.type == 'MAP_RANGE':
            assert nd.data_type == 'FLOAT' and nd.interpolation_type == 'LINEAR'
            x, a, b, c, d = ins[:5]
            t = (x - a) / (b - a)
            if nd.clamp:
                t = min(max(t, 0.0), 1.0)
            return c + t * (d - c)
        raise AssertionError(f'evaluate() does not know {nd.type}')

    return socket(out)


SCENE = {}


def scene():
    """The aircraft, built once, with every part of the skin."""
    if not SCENE:
        SCENE['s'] = aircraft.build_scene(320, 1, need_faces=False)
    return SCENE['s']


def band_at(p):
    return evaluate(materials.band_group(), 'Band', p)


def test_the_band_matches_its_description():
    """The nodes and band() agree, over a grid on both sides of the fuselage."""
    for side in (-1, 1):
        for i in range(-95, 42):
            for j in range(0, 20):
                p = (side * 0.6, i / 10, 1.6 + j * 0.07)
                assert band_at(p) == materials.band(*p), p


def test_the_mark_is_on_the_nose_clear_of_the_band():
    """The mark's box (#34) is on the nose's flat side, on both sides: behind the firewall, below
    the side windows and clear of the band, and between the floor's corner and the side's top along
    its whole length. The object that frames it for D's safe box covers that box."""
    yc, zc, w, h = materials.mark_box()
    assert yc + w / 2 < aircraft.FUSELAGE[0][0], 'behind the firewall'
    assert zc + h / 2 < aircraft.SIDE_WINDOW[1], 'below the side windows'
    for i in range(25):
        y = yc - w / 2 + w * i / 24
        for z in (zc - h / 2, zc, zc + h / 2):
            assert band_at((-0.5, y, z)) == 0 and band_at((0.5, y, z)) == 0, (y, z)
        _, _, bottom, top, _ = (f(y) for f in aircraft._fus)
        assert bottom + aircraft.CHAMFER < zc - h / 2 and zc + h / 2 < top, (y, bottom, top)
    scene()
    ys = [v.co.y for v in bpy.data.objects['nose mark'].data.vertices]
    zs = [v.co.z for v in bpy.data.objects['nose mark'].data.vertices]
    assert abs(min(ys) - (yc - w / 2)) < 1e-6 and abs(max(ys) - (yc + w / 2)) < 1e-6
    assert abs(min(zs) - (zc - h / 2)) < 1e-6 and abs(max(zs) - (zc + h / 2)) < 1e-6
    assert all(v.co.x < 0 for v in bpy.data.objects['nose mark'].data.vertices), 'on the port side'


def test_the_mark_reads_left_to_right_on_both_sides():
    """As the registration: each side's image is laid left to right as seen from that side, its
    left end forward on the port side and aft on the starboard, and its top up."""
    group = materials.mark_group()
    yc, zc, w, h = materials.mark_box()
    port_fwd = evaluate(group, 'Vector', (-0.5, yc + w / 4, zc))
    port_aft = evaluate(group, 'Vector', (-0.5, yc - w / 4, zc))
    stbd_fwd = evaluate(group, 'Vector', (0.5, yc + w / 4, zc))
    stbd_aft = evaluate(group, 'Vector', (0.5, yc - w / 4, zc))
    assert port_fwd.x < 0.5 < port_aft.x
    assert stbd_aft.x < 0.5 < stbd_fwd.x
    assert evaluate(group, 'Vector', (-0.5, yc, zc + h / 4)).y > 0.5 > evaluate(group, 'Vector', (-0.5, yc, zc - h / 4)).y
    assert evaluate(group, 'Inside', (-0.5, yc, zc)) == 1 and evaluate(group, 'Inside', (0.5, yc, zc)) == 1
    assert evaluate(group, 'Inside', (-0.5, yc, zc + h)) == 0
    assert evaluate(group, 'Inside', (-0.5, yc + w, zc)) == 0
    assert evaluate(group, 'Inside', (-aircraft.ENGINE_X, yc, zc)) == 0, 'only on the fuselage'


def test_the_mark_is_each_sides_own_image():
    """The metal paints the mark from two images and their masks, the port side's and the
    starboard's, which the faces script draws with the goose flying forward on each."""
    import tempfile
    names = ['registration', 'registration_wing', 'mark_nose', 'mark_nose_starboard']
    old = os.environ.get('PANEL_FACES')
    with tempfile.TemporaryDirectory() as faces:
        for name in names:
            for file in (f'{name}.png', f'{name}-paint.png'):
                img = bpy.data.images.new(file, 8, 2, alpha=True)
                img.filepath_raw, img.file_format = os.path.join(faces, file), 'PNG'
                img.save()
                bpy.data.images.remove(img)
        os.environ['PANEL_FACES'] = faces
        try:
            m = materials._metal('test mark metal')
            used = sorted(os.path.basename(n.image.filepath) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE')
            assert used == sorted(f'{name}{part}.png' for name in names for part in ('', '-paint')), used
            assert any(n.type == 'GROUP' and n.node_tree.name == 'livery mark' for n in m.node_tree.nodes)
            os.remove(os.path.join(faces, 'mark_nose_starboard.png'))
            try:
                materials._metal('test mark metal 2')
            except RuntimeError as e:
                assert 'mark_nose_starboard.png' in str(e), e
            else:
                raise AssertionError('no error for a missing mark')
        finally:
            if old is None:
                del os.environ['PANEL_FACES']
            else:
                os.environ['PANEL_FACES'] = old


def test_the_band_runs_through_the_cabin_windows():
    """Painted between two cabin windows, at the middle of their height, on both sides; and the
    windows lie wholly within it, so they cut through it."""
    windows = sorted((w for w in common.cabin_windows() if w.side == -1), key=lambda w: w.y0)
    for a, b in zip(windows, windows[1:]):
        y = (a.y1 + b.y0) / 2
        z = (b.z0 + b.z1) / 2
        for side in (-1, 1):
            assert band_at((side * 0.8, y, z)) == 1, (side, y, z)
    for w in common.cabin_windows():
        for y in (w.y0, w.y1):
            for z in (w.z0, w.z1):
                assert band_at((w.side * 0.8, y, z)) == 1, w


def test_the_band_runs_through_the_side_windows():
    """Ahead of the step it runs through the flight deck's side windows, and ends ahead of them;
    it ends aft in a point at BAND_TAIL."""
    _, sill, head = aircraft.SIDE_WINDOW
    for y in (aircraft.SIDE_WINDOW[0], aircraft.POSTS[0]):
        for z in (sill, head):
            assert band_at((-0.7, y, z)) == 1, (y, z)
    assert band_at((-0.7, aircraft.POSTS[1] + 0.3, head)) == 0, 'the cut leans aft at the top'
    assert band_at((-0.7, materials.BAND_TAIL - 0.01, materials.TAIL_POINT)) == 0
    assert band_at((-0.3, materials.BAND_TAIL + 0.05, materials.TAIL_POINT)) == 1


def test_the_band_is_only_on_the_fuselage():
    assert band_at((-aircraft.ENGINE_X, 0.0, 2.4)) == 0


def test_the_registration_reads_left_to_right_on_both_sides():
    """u runs from the image's left to its right as seen from each side: aft on the port side
    (seen from port, aft is to the right), forward on the starboard."""
    group = materials.registration_group()
    yc, zc, w, h = materials.registration_box()
    port_fwd = evaluate(group, 'Vector', (-0.5, yc + w / 4, zc))
    port_aft = evaluate(group, 'Vector', (-0.5, yc - w / 4, zc))
    stbd_fwd = evaluate(group, 'Vector', (0.5, yc + w / 4, zc))
    stbd_aft = evaluate(group, 'Vector', (0.5, yc - w / 4, zc))
    assert port_fwd.x < 0.5 < port_aft.x
    assert stbd_aft.x < 0.5 < stbd_fwd.x
    assert abs(port_fwd.y - 0.5) < 1e-9, 'v is 0.5 at the centre'
    assert evaluate(group, 'Inside', (-0.5, yc, zc)) == 1
    assert evaluate(group, 'Inside', (-0.5, yc, zc + h)) == 0
    assert evaluate(group, 'Inside', (-0.5, yc + w, zc)) == 0


def test_the_registration_is_on_the_side_clear_of_the_band():
    """Its box is clear of the band, and its letters (92% of its height) stay on the flat side,
    above the floor's chamfer, along their whole length (the image's middle 76%)."""
    yc, zc, w, h = materials.registration_box()
    for i in range(25):
        y = yc - w / 2 + w * i / 24
        for z in (zc - h / 2, zc + h / 2):
            assert band_at((-0.5, y, z)) == 0 and band_at((0.5, y, z)) == 0, (y, z)
    letters = 0.76 * w
    for i in range(13):
        y = yc - letters / 2 + letters * i / 12
        bottom = aircraft.cabin_section(y)[0][0]
        assert zc - 0.46 * h > bottom, (y, zc - 0.46 * h, bottom)


def test_skins_are_in_the_airframes_frame():
    """The livery is projected in object space, which is the airframe's frame only if no skin
    object has a transform of its own."""
    scene()
    names = {'skin metal', 'skin deck metal'}
    objs = [o for o in bpy.data.objects if o.type == 'MESH' and any(
        s.material and s.material.name.split(' (')[0] in names for s in o.material_slots)]
    assert any(o.name == 'skin fuselage' for o in objs) and any(o.name == 'flight deck skin' for o in objs)
    for o in objs:
        assert o.matrix_basis == o.matrix_basis.Identity(4), o.name
        assert o.matrix_parent_inverse == o.matrix_parent_inverse.Identity(4), o.name
        assert o.parent and o.parent.name == 'attitude', o.name


def test_the_metal():
    """The skin's colour and roughness: Alclad, metallic, and a subtle roughness from sheet to
    sheet before wear, so the aircraft reads as one bare metal at F (Robert, 2026-12-08)."""
    assert materials.ALCLAD == (0.70, 0.71, 0.72)
    assert materials.ROUGH[1] - materials.ROUGH[0] <= 0.04 and materials.SHEET_TONE <= 0.02
    m = materials.make()['skin']
    assert m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].is_linked
    assert any(n.type == 'GROUP' and n.node_tree.name == 'livery band' for n in m.node_tree.nodes)
    d = materials.make()['deck_skin']
    assert any(n.type == 'GROUP' and n.node_tree.name == 'livery band' for n in d.node_tree.nodes)


TEXTURES = {'TEX_NOISE', 'TEX_VORONOI', 'TEX_WHITE_NOISE'}


def run_group(group, inputs, textures):
    """The values of a node group's outputs, by name, for its inputs by name, worked out from its
    nodes, with each texture's output stood in for by textures[node name] (0 to 1): the finish's
    noises are not worked out here, only what the finish does with them. Colours are 3-vectors."""
    cache = {}

    def value(v):
        if hasattr(v, '__len__'):
            return Vector(tuple(v)[:3])
        return v

    def socket(s):
        if s.is_linked:
            link = s.links[0]
            return out(link.from_node, link.from_socket)
        return value(s.default_value)

    def out(nd, sock):
        key = (nd.name, sock.identifier)
        if key not in cache:
            cache[key] = compute(nd, sock)
        return cache[key]

    def compute(nd, sock):
        if nd.type == 'GROUP_INPUT':
            return value(inputs[sock.name])
        if nd.type in TEXTURES:
            t = textures[nd.name]
            return Vector((t, t, t)) if sock.type in ('VECTOR', 'RGBA') else t
        if nd.type == 'MATH':
            a, b = socket(nd.inputs[0]), socket(nd.inputs[1])
            v = {**MATH, 'POWER': lambda a, b: a ** b, 'FRACT': lambda a, b: a - math.floor(a)}[nd.operation](a, b)
            return min(max(v, 0.0), 1.0) if nd.use_clamp else v
        if nd.type == 'MAP_RANGE':
            x, a, b, c, d = (socket(nd.inputs[i]) for i in range(5))
            t = (x - a) / (b - a)
            if nd.clamp or nd.interpolation_type == 'SMOOTHSTEP':
                t = min(max(t, 0.0), 1.0)
            if nd.interpolation_type == 'SMOOTHSTEP':
                t = t * t * (3 - 2 * t)
            return c + t * (d - c)
        if nd.type == 'MIX':
            f = socket(nd.inputs[0])
            if nd.clamp_factor:
                f = min(max(f, 0.0), 1.0)
            if nd.data_type == 'FLOAT':
                a, b = socket(nd.inputs[2]), socket(nd.inputs[3])
                return a + f * (b - a)
            a, b = socket(nd.inputs[6]), socket(nd.inputs[7])
            if nd.blend_type == 'MULTIPLY':
                return a.lerp(Vector(x * y for x, y in zip(a, b)), f)
            return a.lerp(b, f)
        if nd.type == 'COMBINE_COLOR':
            return Vector(socket(nd.inputs[i]) for i in range(3))
        if nd.type == 'SEPXYZ':
            return socket(nd.inputs[0])['XYZ'.index(sock.name)]
        raise AssertionError(f'run_group() does not know {nd.type}')

    gout = group.nodes['Group Output']
    return {s.name: socket(s) for s in gout.inputs if s.name}


def textures_of(group):
    return sorted(nd.name for nd in group.nodes if nd.type in TEXTURES)


METAL_IN = {'Color': (*materials.ALCLAD, 1.0), 'Roughness': 0.25, 'Metallic': 1.0, 'Anisotropic': 0.3,
            'Position': (0.6, -2.0, 2.0), 'Spangle': 1.0, 'Trough': 1.0, 'Lap': 1.0}


def test_the_finish_scales_with_one_strength():
    """Every part of the finish (#112) is in proportion to its strength: at 0 the metal is as it
    was before it, and at the finish's strength it is rougher everywhere, less metallic and
    relieved, whatever its noises are."""
    import random
    group = materials.finish_group()
    names = textures_of(group)
    assert len(names) >= 4, names
    rnd = random.Random(112)
    for _ in range(40):
        tex = {k: rnd.random() for k in names}
        none = run_group(group, {**METAL_IN, 'Strength': 0.0}, tex)
        assert (none['Color'] - Vector(METAL_IN['Color'][:3])).length < 1e-6, none
        for k in ('Roughness', 'Metallic', 'Anisotropic'):
            assert abs(none[k] - METAL_IN[k]) < 1e-6, (k, none[k])
        assert abs(none['Rotation']) < 1e-9 and abs(none['Height']) < 1e-9, none
        full = run_group(group, {**METAL_IN, 'Strength': materials.FINISH}, tex)
        assert full['Roughness'] > METAL_IN['Roughness'] + 0.1 * materials.FINISH, full['Roughness']
        assert full['Metallic'] < METAL_IN['Metallic'], full['Metallic']
        assert full['Anisotropic'] < METAL_IN['Anisotropic'], full['Anisotropic']
    # And twice the strength, twice the roughening.
    tex = {k: 0.5 for k in names}
    one = run_group(group, {**METAL_IN, 'Trough': 0.0, 'Lap': 0.0, 'Strength': 0.5}, tex)
    two = run_group(group, {**METAL_IN, 'Trough': 0.0, 'Lap': 0.0, 'Strength': 1.0}, tex)
    assert abs((two['Roughness'] - 0.25) - 2 * (one['Roughness'] - 0.25)) < 1e-6, (one, two)


def test_the_finish_stays_metal():
    """Off the troughs and the laps, the finished sheet is still metal, mostly, and no lighter than
    the bare: the oxide dulls it by roughness and a darker tone, and takes little of its metallic,
    or the bright Alclad becomes a diffuse white in the sun, and F reads as white paint (#112's
    review)."""
    import random
    group = materials.finish_group()
    names = textures_of(group)
    rnd = random.Random(1120)
    for _ in range(60):
        tex = {k: rnd.random() for k in names}
        done = run_group(group, {**METAL_IN, 'Trough': 0.0, 'Lap': 0.0, 'Strength': materials.FINISH}, tex)
        assert done['Metallic'] >= 0.85, done['Metallic']
        # Brighter only by the spangle's own tone, at its brightest.
        bare = luminance(METAL_IN['Color']) * (1 + materials.SPANGLE[1] * materials.FINISH)
        assert luminance(done['Color']) <= bare + 1e-6, (luminance(done['Color']), bare)


def test_the_finish_is_set_by_one_constant():
    """The skin's metals, the nacelles' sheet and the cowls all take their finish from FINISH, the
    cowls one step less (COWL_FINISH); none of them uses an image for it."""
    scene()
    want = {'skin metal': materials.FINISH, 'skin deck metal': materials.FINISH,
            'skin frame metal': materials.FINISH, 'nacelle sheet': materials.FINISH,
            'engine cowl': materials.FINISH * materials.COWL_FINISH}
    assert 0 < materials.COWL_FINISH < 1
    for name, strength in want.items():
        m = bpy.data.materials[name]
        nodes = [nd for nd in m.node_tree.nodes if nd.type == 'GROUP' and nd.node_tree.name == 'skin finish']
        assert len(nodes) == 1, name
        s = nodes[0].inputs['Strength']
        assert not s.is_linked and abs(s.default_value - strength) < 1e-6, (name, s.default_value)
        bsdf = m.node_tree.nodes['Principled BSDF']
        assert bsdf.inputs['Normal'].is_linked and bsdf.inputs['Anisotropic Rotation'].is_linked, name
    assert not [nd for nd in materials.finish_group().nodes if nd.type == 'TEX_IMAGE']
    for name in ('nacelle sheet', 'engine cowl'):
        assert not [nd for nd in bpy.data.materials[name].node_tree.nodes if nd.type == 'TEX_IMAGE'], name
    spangle = [nd.inputs['Spangle'].default_value for nd in bpy.data.materials['engine cowl'].node_tree.nodes
               if nd.type == 'GROUP' and nd.node_tree.name == 'skin finish']
    assert spangle == [0.0], 'the cowls are spun, not spangled'


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def test_the_paint_keeps_its_contrast():
    """The band and the registration read on the finished metal as on the bare: their paint is laid
    over the finish, unchanged, and the metal at its darkest, at twice the finish's strength, is
    still more than three times as bright as the band (as contrast ratios count it) and far brighter
    than the lettering."""
    import itertools
    group = materials.finish_group()
    names = textures_of(group)
    darkest = min(luminance(run_group(group, {**METAL_IN, 'Strength': 2 * materials.FINISH}, dict(zip(names, t)))['Color'])
                  for t in itertools.product((0.0, 1.0), repeat=len(names)))
    paper = luminance(aircraft.srgb(aircraft.PAPER))
    assert (darkest + 0.05) / (paper + 0.05) > 3.0, (darkest, paper)
    # The registration's black, as the faces script paints it, at ordinary text's 4.5.
    with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), 'scripts', 'instrument-faces.mjs')) as f:
        ink = re.search(r"registration: \{[^}]*ink: '#([0-9a-fA-F]{3})'", f.read()).group(1)
    letter = luminance(aircraft.srgb([int(c * 2, 16) / 255 for c in ink]))
    assert (darkest + 0.05) / (letter + 0.05) > 4.5, (darkest, letter)
    # The paint's mixes are after the finish: the band's mix takes the finished metal as its A.
    m = materials.make()['skin']
    band = next(nd for nd in m.node_tree.nodes if nd.type == 'MIX' and not nd.inputs[7].is_linked
                and (Vector(nd.inputs[7].default_value[:3]) - Vector(aircraft.srgb(aircraft.PAPER))).length < 1e-6)

    def upstream(nd, seen):
        for s in nd.inputs:
            for link in s.links:
                if link.from_node.name not in seen:
                    seen.add(link.from_node.name)
                    upstream(link.from_node, seen)
        return seen
    assert any(m.node_tree.nodes[k].type == 'GROUP' and m.node_tree.nodes[k].node_tree.name == 'skin finish'
               for k in upstream(band, set())), 'the band is painted over the finish'


def test_a_missing_registration_fails_a_full_build():
    """A full build stops where the registration's image is missing, as it does for a missing
    instrument face; a preview warns and paints none."""
    import tempfile
    old = os.environ.get('PANEL_FACES')
    with tempfile.TemporaryDirectory() as empty:
        os.environ['PANEL_FACES'] = empty
        try:
            try:
                materials.skin(need_faces=True)
            except RuntimeError as e:
                assert 'registration' in str(e), e
            else:
                raise AssertionError('no error for a missing registration')
            m = materials.skin(need_faces=False)
            assert not [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'], m.name
        finally:
            if old is None:
                del os.environ['PANEL_FACES']
            else:
                os.environ['PANEL_FACES'] = old


def quilt_at(p):
    """The quilting's height (#113) at a point, as the skin's metal has it: metres, 0 or less."""
    return run_group(materials.quilting_group(), {'Position': tuple(p)}, {})['Height']


def test_the_wing_is_quilted_along_its_ribs_and_spars():
    """The wing's sheet dips a little along every rib and spar (#113), where it is riveted down,
    and is flat between them: deepest on the smooth leading edge, where the nose ribs pull it in,
    and nowhere but on the wing. On both faces, on the centre section and the outer panels, and on
    the ailerons, whose ribs are at the wing's rib stations."""
    xs = aircraft.wing_rib_xs()
    bay = xs[1] - xs[0]
    deep = materials.QUILT
    assert 0 < deep <= 0.010, 'slight: a few millimetres at most'
    for x in (xs[13], xs[15], xs[19], -xs[18], xs[21]):  # the centre section, inboard of a nacelle, outer panels
        mid = x + bay / 2
        for face in ('upper', 'lower'):
            for share in (0.235, 0.475, 0.71):  # between the spars
                assert quilt_at(aircraft.wing_point(mid, share, face)) == 0, (x, face, share)
            for share in aircraft.SPARS:
                h = quilt_at(aircraft.wing_point(mid, share, face))
                assert -deep <= h < -0.25 * deep, (x, face, share, h)
            for share in (0.235, 0.475, 0.71):
                h = quilt_at(aircraft.wing_point(x, share, face))
                assert -deep <= h < -0.25 * deep, (x, face, share, h)
            nose = quilt_at(aircraft.wing_point(x, 0.03, face))
            assert abs(nose + deep) < 1e-6, (x, face, nose)  # the full depth on the smooth leading edge
            assert nose < quilt_at(aircraft.wing_point(x, 0.475, face)), (x, face)
            # it falls off within a hand's width of the line
            assert quilt_at(aircraft.wing_point(x + materials.QUILT_WIDTH + 0.001, 0.475, face)) == 0, (x, face)
            # and is steepest at the line, where the rivets pull the sheet in, so the highlight
            # kinks there rather than rolling gently over a broad hollow
            w = materials.QUILT_WIDTH
            near = quilt_at(aircraft.wing_point(x + 0.1 * w, 0.03, face)) - nose
            half = quilt_at(aircraft.wing_point(x + 0.6 * w, 0.03, face)) - quilt_at(aircraft.wing_point(x + 0.5 * w, 0.03, face))
            assert near > half > 0, (x, face, near, half)
    lo, hi = aircraft.aileron_span()
    x = next(v for v in xs if lo + 0.2 < v < hi - 0.2)
    for face in ('upper', 'lower'):
        on = quilt_at(aircraft.aileron_point(x, 0.5, face))
        off = quilt_at(aircraft.aileron_point(x + bay / 2, 0.5, face))
        assert on < -0.25 * deep and off == 0, (face, on, off)
    # Nowhere but the wing: the fuselage's side and roof, the tail, the tips beyond the ribs, and
    # the wing-root fairing (the same metal), under the wing over the fuselage.
    half = aircraft.SPAN / 2
    fairing = wing.fairing_mesh()
    points = [v.co.copy() for v in fairing.vertices]
    bpy.data.meshes.remove(fairing)
    bad = [tuple(round(c, 3) for c in p) for p in points if quilt_at(p) != 0]
    assert not bad, f'{len(bad)} of the fairing\'s {len(points)} points quilted, as {bad[:3]}'
    for p in [(0.6, -2.0, 2.0), (-0.6, 1.0, 2.6), (0.0, -1.0, aircraft.WING_LOW - 0.05),
              aircraft.tail_point('fin', 1.0, 0.25, 'upper'), aircraft.tail_point('tailplane', 1.5, 0.25, 'upper'),
              aircraft.wing_point(half - 0.3, 0.35, 'upper'), aircraft.wing_point(-(half - 0.3), 0.35, 'lower')]:
        assert quilt_at(p) == 0, tuple(p)


def test_the_quilting_is_in_the_skin_metal():
    """The skin's metal takes the quilting's height into its bump, with the finish's waviness and
    the grain's: one group, set by one depth, QUILT, and no image."""
    m = materials.make()['skin']
    nodes = [nd for nd in m.node_tree.nodes if nd.type == 'GROUP' and nd.node_tree.name == 'skin quilting']
    assert len(nodes) == 1
    assert nodes[0].outputs['Height'].is_linked
    bsdf = m.node_tree.nodes['Principled BSDF']

    def upstream(nd, seen):
        for s in nd.inputs:
            for link in s.links:
                if link.from_node.name not in seen:
                    seen.add(link.from_node.name)
                    upstream(link.from_node, seen)
        return seen
    before = upstream(bsdf, set())
    assert nodes[0].name in before
    assert not [nd for nd in materials.quilting_group().nodes if nd.type.startswith('TEX')]


# The registration on the top of the starboard wing (#114): projected straight down onto the wing's
# upper face, between the smooth leading edge and the aileron, tops of the letters forward.

def wing_share_y(x, share):
    """The y of the wing's upper surface at span x and chord share."""
    return aircraft.wing_point(x, share, 'upper').y


def test_the_wing_registration_is_between_the_leading_edge_and_the_aileron():
    """Its box is on the starboard wing, short of the tip's rounding (the next test keeps it off the
    fuselage and the wing-root fairing), and along its whole width aft of the smooth leading edge (where the
    corrugation is at its full depth) and ahead of where the sheet smooths for the aileron's cove
    beside the aileron, or for the trailing edge inboard of it. It runs inboard past the aileron's
    inboard end: it is not held to the aileron's length."""
    xc, yc, w, h = materials.wing_registration_box()
    half = aircraft.SPAN / 2
    assert 0 < xc - w / 2 < aircraft.AILERON[0], 'inboard past the aileron'
    assert xc + w / 2 < half - aircraft.TIP_ROUND, 'short of the tip\'s rounding'
    for i in range(41):
        x = xc - w / 2 + w * i / 40
        assert yc + h / 2 < wing_share_y(x, wing.NOSE[1]), (x, 'aft of the smooth leading edge')
        aft = wing.COVE[0] if aircraft.aileron_notch(x) else wing.TRAIL[0]
        assert yc - h / 2 > wing_share_y(x, aft), (x, 'ahead of the cove or the trailing edge')
    # Large, as the period's were: its capitals (92% of the box) span more than half the room
    # between the smooth leading edge and the cove at its middle, and most of it at its outboard end.
    def room(x):
        return wing_share_y(x, wing.NOSE[1]) - wing_share_y(x, wing.COVE[0])
    assert 0.92 * h > 0.5 * room(xc), (h, room(xc))
    assert 0.92 * h > 0.7 * room(xc + w / 2), (h, room(xc + w / 2))


def test_the_wing_registration_reads_from_behind_tops_forward():
    """Seen from above and behind, as at F, it reads left to right, never mirrored: u rises
    outboard (to the right, seen from behind), v rises forward, so the letters' tops are towards
    the leading edge."""
    group = materials.wing_registration_group()
    xc, yc, w, h = materials.wing_registration_box()
    z = aircraft.wing_point(xc, 0.5, 'upper').z
    centre = evaluate(group, 'Vector', (xc, yc, z))
    assert abs(centre.x - 0.5) < 1e-9 and abs(centre.y - 0.5) < 1e-9
    assert evaluate(group, 'Vector', (xc - w / 4, yc, z)).x < 0.5 < evaluate(group, 'Vector', (xc + w / 4, yc, z)).x
    assert evaluate(group, 'Vector', (xc, yc - h / 4, z)).y < 0.5 < evaluate(group, 'Vector', (xc, yc + h / 4, z)).y
    # From above, with y up the page, x runs to the right: u's left-to-right is the page's.
    du = Vector(evaluate(group, 'Vector', (xc + 0.1, yc, z))) - centre
    dv = Vector(evaluate(group, 'Vector', (xc, yc + 0.1, z))) - centre
    assert du.x > 0 and abs(du.y) < 1e-9 and dv.y > 0 and abs(dv.x) < 1e-9
    assert du.x * dv.y - du.y * dv.x > 0, 'not mirrored'


def test_the_wing_registration_is_on_the_top_of_the_starboard_wing_only():
    """Painted across its box on the starboard wing's upper face; nowhere on its underside, the port
    wing, the aileron, the smooth leading edge, the wing-root fairing, the fuselage or the tail."""
    group = materials.wing_registration_group()
    xc, yc, w, h = materials.wing_registration_box()
    up, down = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)

    def inside(p, normal=up):
        return evaluate(group, 'Inside', tuple(p), normal)
    for i in range(1, 10):
        x = xc - w / 2 + w * i / 10
        for j in range(1, 6):
            y = yc - h / 2 + h * j / 6
            share = (aircraft.wing_point(x, 0.0, 'upper').y - y) / aircraft.wing_at(x)[1]
            top = aircraft.wing_fixed_point(x, share, 'upper')
            assert abs(top.y - y) < 1e-6
            assert inside(top) == 1, (x, y)
            # The upper face's normal, a little tilted by its camber, still counts as the top.
            assert inside(top, (0.0, 0.2, 0.98)) == 1, (x, y)
            assert inside(top, down) == 0, ('seen from below', x, y)
            assert inside(aircraft.wing_fixed_point(x, share, 'lower'), down) == 0, ('underside', x, y)
            assert inside(aircraft.wing_fixed_point(-x, share, 'upper')) == 0, ('port', x, y)
            assert inside(aircraft.wing_fixed_point(-x, share, 'lower'), down) == 0, ('port underside', x, y)
        for share in (0.0, 0.03, 0.06, wing.NOSE[0]):  # the smooth leading edge
            assert inside(aircraft.wing_point(x, share, 'upper')) == 0, (x, share)
        for share in (0.1, 0.5, 0.9):  # the aileron
            assert inside(aircraft.aileron_point(x, share, 'upper')) == 0, (x, share)
    fairing = wing.fairing_mesh()
    bad = [tuple(v.co) for v in fairing.vertices if inside(v.co) or inside(v.co, down)]
    bpy.data.meshes.remove(fairing)
    assert not bad, bad[:3]
    ry, rz, _, _ = materials.registration_box()
    for p in [(0.5, ry, rz), (-0.5, ry, rz), (0.0, 0.0, 3.4), (0.0, yc, aircraft.WING_LOW + 0.3),
              aircraft.tail_point('tailplane', 1.5, 0.25, 'upper'), aircraft.tail_point('fin', 1.0, 0.25, 'upper')]:
        assert inside(p) == 0, tuple(p)


def test_the_wing_registration_is_painted_from_its_own_image():
    """The metal paints the wing's number from its own image and mask, mapped by the wing's group,
    which takes the face's normal so that only the upper face is painted."""
    import tempfile
    names = ['registration', 'registration_wing', 'mark_nose', 'mark_nose_starboard']
    old = os.environ.get('PANEL_FACES')
    with tempfile.TemporaryDirectory() as faces:
        for name in names:
            for file in (f'{name}.png', f'{name}-paint.png'):
                img = bpy.data.images.new(file, 8, 2, alpha=True)
                img.filepath_raw, img.file_format = os.path.join(faces, file), 'PNG'
                img.save()
                bpy.data.images.remove(img)
        os.environ['PANEL_FACES'] = faces
        try:
            m = materials._metal('test wing registration metal')
            group = next(nd for nd in m.node_tree.nodes
                         if nd.type == 'GROUP' and nd.node_tree.name == 'livery wing registration')
            assert group.inputs['Position'].is_linked and group.inputs['Normal'].is_linked
            images = [nd for nd in m.node_tree.nodes if nd.type == 'TEX_IMAGE'
                      and os.path.basename(nd.image.filepath).startswith('registration_wing')]
            assert sorted(os.path.basename(nd.image.filepath) for nd in images) == \
                ['registration_wing-paint.png', 'registration_wing.png']
            for nd in images:
                assert nd.inputs['Vector'].links[0].from_node == group, nd.name
                assert nd.outputs['Color'].is_linked, nd.name
            assert group.outputs['Inside'].is_linked
            os.remove(os.path.join(faces, 'registration_wing-paint.png'))
            try:
                materials._metal('test wing registration metal 2')
            except RuntimeError as e:
                assert 'registration_wing-paint.png' in str(e), e
            else:
                raise AssertionError('no error for a missing wing registration')
            m = materials._metal('test wing registration metal 3', need_faces=False)
            assert not any(nd.type == 'TEX_IMAGE' and 'registration_wing' in nd.image.filepath
                           and nd.outputs['Color'].is_linked for nd in m.node_tree.nodes), 'a preview paints none'
        finally:
            if old is None:
                del os.environ['PANEL_FACES']
            else:
                os.environ['PANEL_FACES'] = old


run([
    test_the_band_matches_its_description,
    test_the_mark_is_on_the_nose_clear_of_the_band,
    test_the_mark_reads_left_to_right_on_both_sides,
    test_the_mark_is_each_sides_own_image,
    test_the_band_runs_through_the_cabin_windows,
    test_the_band_runs_through_the_side_windows,
    test_the_band_is_only_on_the_fuselage,
    test_the_registration_reads_left_to_right_on_both_sides,
    test_the_registration_is_on_the_side_clear_of_the_band,
    test_the_wing_registration_is_between_the_leading_edge_and_the_aileron,
    test_the_wing_registration_reads_from_behind_tops_forward,
    test_the_wing_registration_is_on_the_top_of_the_starboard_wing_only,
    test_the_wing_registration_is_painted_from_its_own_image,
    test_skins_are_in_the_airframes_frame,
    test_the_metal,
    test_the_finish_scales_with_one_strength,
    test_the_finish_stays_metal,
    test_the_finish_is_set_by_one_constant,
    test_the_paint_keeps_its_contrast,
    test_the_wing_is_quilted_along_its_ribs_and_spars,
    test_the_quilting_is_in_the_skin_metal,
    test_a_missing_registration_fails_a_full_build,
])
