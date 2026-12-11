"""Tests of the skin's livery (#31): the blue band, the registration and the mark on the nose
(#34), as the skin's material paints them (materials.py), read from the shader's own node groups.

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_livery.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import aircraft  # noqa: E402
from skin import common, materials  # noqa: E402
from skin.testing import run  # noqa: E402

MATH = {
    'ADD': lambda a, b: a + b, 'SUBTRACT': lambda a, b: a - b, 'MULTIPLY': lambda a, b: a * b,
    'DIVIDE': lambda a, b: a / b if b else 0.0, 'ABSOLUTE': lambda a, b: abs(a),
    'LESS_THAN': lambda a, b: float(a < b), 'GREATER_THAN': lambda a, b: float(a > b),
    'MINIMUM': min, 'MAXIMUM': max, 'SIGN': lambda a, b: float((a > 0) - (a < 0)),
}


def evaluate(group, output, position):
    """The value of a node group's output for the input 'Position', worked out from its nodes: the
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
            return Vector(position)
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
    names = ['registration', 'mark_nose', 'mark_nose_starboard']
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
    test_skins_are_in_the_airframes_frame,
    test_the_metal,
    test_a_missing_registration_fails_a_full_build,
])
