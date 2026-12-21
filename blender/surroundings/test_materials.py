"""Tests of the surroundings' materials (#81): the shared wear and relief helpers on Nodes, and the
swatches that show each material (swatches.py).

    blender -b --factory-startup --python-exit-code 1 --python blender/surroundings/test_materials.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from surroundings import common  # noqa: E402
from skin.testing import run  # noqa: E402


def _read(make, pick, corners, window, px):
    """The values of the sockets pick(material) gives, for the material make() makes, on a quad with
    corners, flat or standing along X, as arrays (rows up, columns along X): window (centre along X,
    centre along the other axis, width, height), in metres, px pixels across, one point to a
    pixel. The quad is not displaced."""
    import aircraft
    sc = aircraft.reset(px, 1)
    mat = make()
    cx, cy, w, h = window
    common.quad('read', corners, sc.collection, mat)
    data = bpy.data.cameras.new('read')
    data.type, data.ortho_scale = 'ORTHO', max(w, h)
    cam = bpy.data.objects.new('read', data)
    sc.collection.objects.link(cam)
    standing = len({c[2] for c in corners}) > 1
    cam.location = (cx, -5.0, cy) if standing else (cx, cy, 5.0)
    cam.rotation_euler = (math.pi / 2 if standing else 0.0, 0.0, 0.0)
    sc.camera = cam
    sc.cycles.device, sc.cycles.use_denoising = 'CPU', False
    sc.cycles.pixel_filter_type, sc.cycles.filter_width = 'BOX', 0.01
    sc.render.resolution_x, sc.render.resolution_y = px, max(1, round(px * h / w))
    sc.render.use_freestyle = False
    sc.render.use_compositing = False
    sc.view_settings.view_transform, sc.view_settings.exposure = 'Raw', 0.0
    settings = sc.render.image_settings
    settings.media_type = 'IMAGE'
    settings.file_format, settings.color_depth = 'OPEN_EXR', '32'
    nt = mat.node_tree
    out = nt.nodes['Material Output']
    for link in list(out.inputs['Displacement'].links):
        nt.links.remove(link)
    glow = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(glow.outputs[0], out.inputs['Surface'])
    values = []
    with tempfile.TemporaryDirectory() as tmp:
        sc.render.filepath = os.path.join(tmp, 'read.exr')
        for sock in pick(mat):
            nt.links.new(sock, glow.inputs['Color'])
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(sc.render.filepath, check_existing=False)
            img.colorspace_settings.name = 'Non-Color'
            a = np.empty(len(img.pixels), dtype=np.float32)
            img.pixels.foreach_get(a)
            values.append(a.reshape(img.size[1], img.size[0], -1)[..., 0].copy())
            bpy.data.images.remove(img)
    return values


def _flat(x0, y0, x1, y1):
    return [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)]


def _standing(x0, z0, x1, z1):
    return [(x0, 0.0, z0), (x1, 0.0, z0), (x1, 0.0, z1), (x0, 0.0, z1)]


def _input(mat, kind, name):
    """The socket linked to the input name of mat's node of type kind."""
    return next(nd for nd in mat.node_tree.nodes if nd.type == kind).inputs[name].links[0].from_socket


def _made(kind):
    """The materials the workshop's and the hangar's materials() make with common's function kind."""
    from surroundings import hangar, workshop
    made, real = [], getattr(common, kind)

    def record(*args, **kwargs):
        made.append(real(*args, **kwargs))
        return made[-1]

    setattr(common, kind, record)
    try:
        for module in (workshop, hangar):
            module.materials()
    finally:
        setattr(common, kind, real)
    assert made, kind
    return made


def test_helpers_build():
    n = common.Nodes('t')
    vec = n.coords('Object')
    results = {
        'fbm': n.fbm(vec, (1.0, 4.0, 16.0), (1.0, 0.5, 0.25)),
        'box': n.box(lambda v: n.noise(v, 3.0), 2.0),
        'edges': n.edges(0.02),
        'cavity': n.cavity(0.1),
        'facing_up': n.facing_up(),
        'streaks': n.streaks(vec, 4.0, 2.0),
        'pools': n.pools(vec, 0.5, 0.6),
    }
    for name, sock in results.items():
        assert isinstance(sock, bpy.types.NodeSocket), name


def test_displace_sets_both():
    n = common.Nodes('d')
    n.displace(n.noise(n.coords('Object'), 5.0), 0.05)
    assert n.m.displacement_method == 'BOTH'
    assert n.out.inputs['Displacement'].is_linked


def _concrete_calls():
    return _made('concrete')


def test_concrete_builds_as_called():
    for m in _concrete_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_concrete_relief_and_chipped_joints():
    for m in _concrete_calls():
        assert m.displacement_method == 'BOTH', m.name
        assert m.node_tree.nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        disp = [nd for nd in m.node_tree.nodes if nd.type == 'DISPLACEMENT']
        assert disp and abs(disp[0].inputs['Scale'].default_value - 0.004) < 1e-6, m.name
        if 'floor' in m.name:  # the calls with joints
            assert any(nd.type == 'BEVEL' for nd in m.node_tree.nodes), f'{m.name}: no Bevel node'


def test_the_workshop_floor_is_worn_where_the_work_is():
    """The floor is walked and oiled (#82) at the places given and not elsewhere, and both show: the
    oil well below the bare floor's tone and the walked way below it, and neither shinier than the bare
    floor. D looks along the floor at the windows, and their glare in a polished stain hides it."""
    from surroundings import workshop
    walked, oiled, tone, rough, shine = _read(workshop.floor, lambda m: (
        m.node_tree.nodes['walked'].outputs[0], m.node_tree.nodes['oiled'].outputs[0],
        _input(m, 'BSDF_PRINCIPLED', 'Base Color'), _input(m, 'BSDF_PRINCIPLED', 'Roughness'),
        _input(m, 'BSDF_PRINCIPLED', 'Specular IOR Level')), _flat(-8.0, -8.0, 8.0, 8.0), (0.0, 1.0, 12.0, 12.0), 480)
    x = -6.0 + 12.0 * (np.arange(480) + 0.5) / 480
    y = -5.0 + 12.0 * (np.arange(480) + 0.5) / 480
    xx, yy = np.meshgrid(x, y)

    def off(a, b):
        t = np.clip(((xx - a[0]) * (b[0] - a[0]) + (yy - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)
        return np.hypot(xx - a[0] - t * (b[0] - a[0]), yy - a[1] - t * (b[1] - a[1]))
    way = np.min([off(a, b) / (w / 2) for a, b, w in workshop.WALKS], axis=0)
    spot = np.min([np.hypot(xx - cx, yy - cy) / r for cx, cy, r, _ in workshop.OILED], axis=0)
    assert walked[way < 0.3].mean() > 0.7, walked[way < 0.3].mean()
    assert walked[way > 2.5].mean() < 0.05, walked[way > 2.5].mean()
    assert oiled[spot < 0.3].mean() > 0.4, oiled[spot < 0.3].mean()
    assert oiled[spot > 2.5].mean() < 0.02, oiled[spot > 2.5].mean()
    bare = np.median(tone[(way > 2.5) & (spot > 2.5)])
    assert np.median(tone[(way < 0.5) & (spot > 2.5)]) < 0.7 * bare, (np.median(tone[(way < 0.5) & (spot > 2.5)]), bare)
    assert np.median(tone[oiled > 0.5]) < 0.5 * bare, (np.median(tone[oiled > 0.5]), bare)
    clean = (way > 2.5) & (spot > 2.5)
    for worn in (walked > 0.7, oiled > 0.5):
        assert np.median(rough[worn]) > np.median(rough[clean]) - 0.02, (np.median(rough[worn]), np.median(rough[clean]))
        assert np.median(shine[worn]) < 0.8 * np.median(shine[clean]), (np.median(shine[worn]), np.median(shine[clean]))


def _asphalt_calls():
    """Every call the places make to common.asphalt(), copied from their modules."""
    from surroundings import runway
    return [
        common.asphalt('apron asphalt', (0.18, 0.175, 0.165)),
        common.asphalt('runway asphalt', (0.17, 0.17, 0.16), tracks=runway.TRACKS, aged=True),
    ]


def test_asphalt_builds_as_called():
    """Each asphalt the places make is shaded, displaced (cracks, ruts and patches) and bumped, and
    finds its cracks' and crumbled edges with a Bevel or an AO node."""
    for m in _asphalt_calls():
        assert isinstance(m, bpy.types.Material), m
        out = m.node_tree.nodes['Material Output']
        assert out.inputs['Surface'].is_linked, m.name
        assert m.displacement_method == 'BOTH', m.name
        assert out.inputs['Displacement'].is_linked, m.name
        assert any(nd.type in ('BEVEL', 'AMBIENT_OCCLUSION') for nd in m.node_tree.nodes), \
            f'{m.name}: no Bevel or AO node'


def test_asphalt_stays_below_the_surface():
    """The asphalt displaces only downwards (its height tops out at the Displacement node's
    midlevel), so the runway's top stays at or below z = 0, under the address painted 3 mm above."""
    for m in _asphalt_calls():
        disp = [nd for nd in m.node_tree.nodes if nd.type == 'DISPLACEMENT']
        assert disp and disp[0].inputs['Midlevel'].default_value >= 1.0, m.name
        clamp = disp[0].inputs['Height'].links[0].from_node
        assert clamp.type == 'MAP_RANGE' and clamp.clamp and clamp.inputs['To Max'].default_value <= 1.0, m.name


def _asphalts():
    """The apron's and the runway's asphalt: how each is made, its quad, and a window on it."""
    from surroundings import runway
    half = runway.WIDTH / 2
    return [(lambda: common.asphalt('apron'), _flat(-45, -35.5, 45, 64), (0.0, 14.0, 88.0, 90.0)),
            (lambda: common.asphalt('runway', tracks=runway.TRACKS, aged=True), _flat(-half, runway.START, half, runway.END),
             (0.0, 150.0, 28.0, 90.0))]


def test_puddles_lie_in_the_low_ground():
    """The asphalt's height falls towards the low spots that hold the water, the dry ground meets the
    water at its edge, the water is level (but in the ruts, which it follows), and next to nothing is
    cut off at the top."""
    for make, corners, window in _asphalts():
        height, low, wet = _read(make, lambda m: (
            _input(m, 'DISPLACEMENT', 'Height').node.inputs['Value'].links[0].from_socket,
            m.node_tree.nodes['low'].outputs[0], _input(m, 'BSDF_PRINCIPLED', 'Coat Weight')), corners, window, 300)
        mm = height * common.ASPHALT_DEPTH * 1000
        dry = wet < 0.01
        high_ground, rim = np.median(mm[dry & (low < 0.45)]), np.median(mm[dry & (low > 0.61)])
        x = window[0] + window[2] * ((np.arange(mm.shape[1]) + 0.5) / mm.shape[1] - 0.5)
        pools = mm[(wet > 0.99) & (low > 0.64) & (np.abs(np.abs(x) - 2.8) > 1.5)]  # clear of the runway's ruts
        assert pools.size > 50, pools.size
        assert rim < high_ground - 1.0, f'the rim of the puddles {rim:.1f} mm, the high ground {high_ground:.1f} mm'
        assert abs(rim - np.median(pools)) < 0.5, f'the rim {rim:.1f} mm, the water {np.median(pools):.1f} mm'
        assert np.ptp(pools) < 0.1, f'the water varies by {np.ptp(pools):.2f} mm'
        assert (height > 1.0).mean() < 0.001, (height > 1.0).mean()


def test_asphalt_seams_wander():
    """The seams between the strips wander by a few centimetres either side of a straight line."""
    make, corners, _ = _asphalts()[0]
    seam, = _read(make, lambda m: (m.node_tree.nodes['seam'].outputs[0],), corners,
                  (common.ASPHALT_LANE - 0.4, 20.0, 0.4, 20.0), 80)
    at = np.argmin(seam, axis=1) * 0.4 / 80
    assert 0.03 < np.ptp(at) < 0.15, np.ptp(at)


def test_asphalt_meets_the_tyres():
    """The asphalt comes up to its top, level, under each tyre of the aircraft at rest. (Its top is at
    the ground the tyres stand on: test_no_field_under_the_asphalt; and contacts() is where they are:
    engines/test_gear.py.)"""
    for make, corners, _ in _asphalts():
        for x, y in common.contacts():
            height, = _read(make, lambda m: (_input(m, 'DISPLACEMENT', 'Height'),), corners, (x, y, 0.16, 0.16), 16)
            assert height.min() > 0.99, (x, y, height.min())


def test_sample_reads_the_material():
    """scatter.sample() gives what the renderer draws: the asphalt's ragged edge and weeds and the
    grass's margin at points along the runway's edge, against a render of the same nodes."""
    from surroundings import runway, scatter
    half, px = runway.WIDTH / 2, 64
    length = runway.END - runway.START
    for make, corners, names, box, (cx, cy) in (
            (lambda: common.asphalt('runway', tracks=runway.TRACKS, aged=True), _flat(-half, runway.START, half, runway.END),
             ('ragged', 'weed'), ((-half, runway.START, 0.0), (runway.WIDTH, length, 1.0)), (half - 2.0, 10.0)),
            (lambda: common.grass('grass'), _flat(half, runway.START, half + 30, runway.END),
             ('margin',), ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)), (half + 2.0, 10.0))):
        drawn = _read(make, lambda m: [m.node_tree.nodes[name].outputs[0] for name in names], corners, (cx, cy, 3.0, 3.0), px)
        at = (np.arange(px) + 0.5) / px * 3.0 - 1.5
        xs, ys = np.meshgrid(cx + at, cy + at)
        got = scatter.sample(make(), names, np.column_stack([xs.ravel(), ys.ravel()]), box)
        for name, want in zip(names, drawn):
            off = np.abs(got[name].reshape(px, px) - want)
            assert np.median(off) < 1e-2 and (off < 0.05).mean() > 0.95, (name, np.median(off), (off < 0.05).mean())


def test_the_apron_is_worn_where_it_is_used():
    """The apron's oil lies under each engine (#83), its joints are tarred, and the ground still meets
    the tyres."""
    from surroundings import ground_equipment
    make, corners = (lambda: common.asphalt('apron', **ground_equipment.WEAR)), _flat(-45, -35.5, 45, 64)
    for x, y, r, _ in ground_equipment.WEAR['oiled']:
        oil, = _read(make, lambda m: (m.node_tree.nodes['oil'].outputs[0],), corners, (x, y, 2 * r, 2 * r), 60)
        assert oil[20:40, 20:40].mean() > 0.6, (x, y, oil[20:40, 20:40].mean())
    bay = ground_equipment.WEAR['bays'][0]
    tar, = _read(make, lambda m: (m.node_tree.nodes['joints'].outputs[0],), corners, (bay / 2, 12.0, 0.5, 6.0), 50)
    assert tar.max(axis=1).mean() > 0.9, 'the joint is broken'
    for x, y in common.contacts():
        height, = _read(make, lambda m: (_input(m, 'DISPLACEMENT', 'Height'),), corners, (x, y, 0.16, 0.16), 16)
        assert height.min() > 0.99, (x, y, height.min())


def test_rust_runs_from_the_girder():
    """Rust runs down the door girder's cladding from its joints (#83), and not between them."""
    from surroundings import hangar
    top, joint = hangar.DOOR_TOP + hangar.DOOR_GIRDER, hangar.GIRDER_JOINT
    corners = _standing(-30, hangar.DOOR_TOP, 30, top)

    def bled(x):
        a, = _read(lambda: hangar.materials()['cladding door'], lambda m: (m.node_tree.nodes['bled'].outputs[0],), corners,
                   (x, top - 0.6, 0.6, 1.0), 60)
        return a.mean()

    for k in (-2, 1, 3):
        assert bled(k * joint) > 0.3, (k, bled(k * joint))
        assert bled((k + 0.5) * joint) < 0.2, (k, bled((k + 0.5) * joint))


def test_pavement_is_asphalt():
    """The apron and the runway are paved with asphalt (Robert, 2026-12-09), not concrete."""
    import aircraft
    import surroundings
    aircraft.reset(320, 1)
    surroundings.build(['apron', 'runway'])
    for obj in ('apron asphalt', 'runway asphalt'):
        m = bpy.data.objects[obj].active_material
        assert 'asphalt' in m.name and m.get('kind') == 'asphalt', f'{obj}: {m.name}'
    left = [m.name for m in bpy.data.materials if m.name.split('.')[0] in ('apron concrete', 'runway concrete')]
    assert not left, left


def _brick_calls():
    return _made('brick')


def test_brick_builds_as_called():
    for m in _brick_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_brick_mortar_recessed():
    for m in _brick_calls():
        assert m.displacement_method == 'BOTH', m.name
        assert m.node_tree.nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        disp = [nd for nd in m.node_tree.nodes if nd.type == 'DISPLACEMENT']
        assert disp and disp[0].inputs['Scale'].default_value >= 0.004, m.name


def test_brick_openings_match_the_workshop():
    """The brick stains under the workshop's windows and from its eaves, so it keeps their places."""
    from surroundings import workshop
    assert common.BRICK_SILL == workshop.SILL
    assert common.BRICK_TOP == workshop.EAVE
    assert common.BRICK_BAY == workshop.BAY
    assert abs((workshop.window_y(0) - common.BRICK_WINDOW['yz']) % workshop.BAY) < 1e-9
    assert abs((-17.6 - common.BRICK_WINDOW['xz']) % workshop.BAY) < 1e-9  # the south wall's first window


def _timber_calls():
    return _made('timber')


def test_timber_builds_as_called():
    for m in _timber_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_painted_timber_wears_at_its_edges():
    """Painted timber finds its arrises with a Bevel node, where the paint is worn through."""
    for m in _timber_calls():
        if 'door' in m.name or 'boards' in m.name:  # the painted calls
            assert any(nd.type == 'BEVEL' for nd in m.node_tree.nodes), f'{m.name}: no Bevel node'


def test_grain_runs_unbroken_across_a_board():
    """The rings of a board built as a piece of its own run on across it: they break only between the
    boards drawn on one piece."""
    rings, = _read(lambda: common.timber('board', grain='Z'), lambda m: (m.node_tree.nodes['rings'].outputs[0],),
                   _standing(0.0855, 0.0, 0.2305, 5.2), (0.158, 2.0, 0.144, 0.002), 288)
    steps = np.abs(np.diff(rings[0]))
    assert 0 < steps.max() < 1.0, f'a step of {steps.max():.1f} rings in half a millimetre'


def _paint_calls():
    return _made('paint') + [common.paint('tree line', (0.13, 0.18, 0.09), rough=0.9)]  # a matte one, with no wear


def _steel_calls():
    return _made('steel')


def test_paint_builds_as_called():
    for m in _paint_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_steel_builds_as_called():
    for m in _steel_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_worn_paint_finds_edges_and_crevices():
    """Paint with wear above 0 (and all painted steel) chips at its edges, found with a Bevel node,
    and holds grime in its crevices, found with an AO node."""
    worn = [m for m in _paint_calls() if any(k in m.name for k in ('vice', 'toolbox', 'red', 'machine', 'drum',
                                                                    'flashing', 'scaffold'))]
    assert len(worn) == 11, [m.name for m in worn]
    for m in worn + _steel_calls():
        kinds = {nd.type for nd in m.node_tree.nodes}
        assert 'BEVEL' in kinds, f'{m.name}: no Bevel node'
        assert 'AMBIENT_OCCLUSION' in kinds, f'{m.name}: no AO node'


def _corrugated_calls():
    return _made('corrugated')


def test_corrugated_builds_as_called():
    for m in _corrugated_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_corrugation_is_displaced():
    """The corrugation is one height, displaced where the surface is subdivided and bumped beyond
    (displacement 'BOTH'), as deep as a 3-inch sheet's (about 19 mm)."""
    for m in _corrugated_calls():
        out = m.node_tree.nodes['Material Output'].inputs['Displacement']
        assert out.is_linked, f'{m.name}: displacement not linked'
        assert m.displacement_method == 'BOTH', m.name
        disp = out.links[0].from_node
        assert disp.type == 'DISPLACEMENT', m.name
        assert 0.012 <= disp.inputs['Scale'].default_value <= 0.025, m.name


def test_each_fixing_has_one_run():
    """The numbers that set a fixing's rust run change halfway between fixings, not on one."""
    for axis in ('Z', 'X'):
        corners, window = ((_standing(-2, 0, 2, 4), (0.0, 2.0, 1.0, 0.002)) if axis == 'Z'
                           else (_flat(-2, -2, 2, 2), (1.0, 0.0, 0.002, 1.0)))
        plane = 'xz' if axis == 'Z' else 'xy'
        k, off = _read(lambda: common.corrugated('sheet', (0.4, 0.45, 0.43), axis=axis, swizzle=plane),
                       lambda m: [m.node_tree.nodes[name].outputs[0] for name in ('fixing', 'from fixing')],
                       corners, window, 1000 if axis == 'Z' else 2)
        k, off = (k[0], off[0]) if axis == 'Z' else (k[:, 0], off[:, 0])
        on_one = np.abs(off) < 0.05  # the fixings are 0.152 m apart
        changes = np.flatnonzero(np.diff(k))
        assert len(changes) > 4, len(changes)
        assert not on_one[changes].any(), off[changes]


def _glass_calls():
    return _made('glass')


def test_glass_builds_as_called():
    for m in _glass_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_glass_stays_transparent_and_glossy():
    """Glass keeps its transparent and glossy mix (the plan, Glass): a Transparent BSDF lets the sun
    through without shadow caustics, and no Principled BSDF transmits."""
    for m in _glass_calls():
        nodes = m.node_tree.nodes
        assert any(nd.type == 'BSDF_TRANSPARENT' for nd in nodes), f'{m.name}: no Transparent BSDF'
        assert any(nd.type == 'BSDF_GLOSSY' for nd in nodes), f'{m.name}: no Glossy BSDF'
        for nd in nodes:
            if nd.type == 'BSDF_PRINCIPLED':
                t = nd.inputs['Transmission Weight']
                assert t.is_linked is False and t.default_value == 0.0, f'{m.name}: a Principled BSDF transmits'


def test_sash_glass_knows_its_panes():
    """sash() gives its glass a 'panes' UV map counting the panes (0..cols, 0..rows), which the
    glass reads to vary pane by pane; the window's own UVs stay 0..1."""
    coll = bpy.data.collections.new('test sash')
    bpy.context.scene.collection.children.link(coll)
    _, pane = common.sash('test window', 0.0, 1.0, 2.8, 3.0, 4, 6, 'x', 0.0, coll, None, None)
    uvs = pane.data.uv_layers
    assert 'panes' in uvs and 'UVMap' in uvs, list(uvs.keys())
    assert {tuple(round(c, 6) for c in d.uv) for d in uvs['UVMap'].data} == {(0, 0), (1, 0), (1, 1), (0, 1)}
    assert {tuple(round(c, 6) for c in d.uv) for d in uvs['panes'].data} == {(0, 0), (4, 0), (4, 6), (0, 6)}
    for m in _glass_calls():
        maps = [nd.uv_map for nd in m.node_tree.nodes if nd.type == 'UVMAP']
        assert 'panes' in maps, f'{m.name}: does not read the panes'


def test_glass_without_panes_has_runs():
    """Glass with no 'panes' map (the hangar's skylights) has runs of dried rain too, long down the roof (X)."""
    runs, = _read(lambda: common.glass('skylight', dirt=0.35), lambda m: (m.node_tree.nodes['runs'].outputs[0],),
                  _flat(8, -110, 13, -36), (10.5, -70.0, 4.0, 4.0), 400)
    assert 0.02 < runs.mean() < 0.4, runs.mean()
    along, across = np.abs(np.diff(runs, axis=1)).mean(), np.abs(np.diff(runs, axis=0)).mean()
    assert across > 4 * along, (along, across)


def _grass_calls():
    return [
        common.grass('airfield grass'),  # runway.build()
        common.grass('apron grass'),  # apron.build(), and swatches.build_hangar()
    ]


def test_grass_builds_as_called():
    """Every call the places make returns a material, its surface linked, with no displacement (the
    field is eight faces thousands of metres across, round the pavement, never subdivided) and its relief as bump."""
    for m in _grass_calls():
        assert isinstance(m, bpy.types.Material), m
        nodes = m.node_tree.nodes
        assert nodes['Material Output'].inputs['Surface'].is_linked, m.name
        assert not nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        assert any(nd.type == 'BUMP' for nd in nodes), f'{m.name}: no bump'


def test_grass_blades_have_gaps():
    """The dark gaps between the blades lie between them, not over the whole field, and leave its mean
    tone as Robert approved it (2026-12-10), when the blades' factor was 0.48 all over."""
    gap, shade = _read(lambda: common.grass('grass'), lambda m: [m.node_tree.nodes[name].outputs[0]
                                                                for name in ('gap', 'blade shade')],
                       _flat(-60, -60, 60, 60), (20.0, 3.0, 0.4, 0.4), 400)
    assert (gap < 0.01).mean() > 0.1 and (gap > 0.5).mean() > 0.1 and gap.mean() < 0.7, gap.mean()
    assert abs(shade.mean() - 0.48) < 0.01, shade.mean()


def test_grass_verge_matches_the_runway():
    """The grass is worn and left unmown along the runway's edges, so its idea of them must be
    runway.py's: the asphalt's half width, and its ends along Y."""
    from surroundings import runway
    assert common.GRASS_RUNWAY == (runway.WIDTH / 2, runway.START, runway.END), common.GRASS_RUNWAY


def test_adaptive_only_where_close():
    """Adaptive subdivision, which makes the materials' displacement real relief, is on exactly the
    surfaces a resting camera is close to: the workshop's floor and starboard wall (D), the apron (E)
    and the runway (F and the takeoff). Each keeps its shape, and its faces are small enough for the
    level cap to reach the dicing rate."""
    import aircraft
    import surroundings
    from surroundings import workshop
    aircraft.reset(320, 1)
    surroundings.build()
    bays = round((workshop.Y1 - workshop.Y0) / workshop.BAY)
    wall = 'workshop starboard wall'
    want = {'workshop floor', 'apron asphalt', 'runway asphalt', f'{wall} base', f'{wall} head', f'{wall} pier'}
    want |= {f'{wall} pier.{i:03}' for i in range(1, bays + 1)}  # a pier either side of each window
    found = {o.name: m for o in bpy.data.objects for m in o.modifiers
             if m.type == 'SUBSURF' and m.use_adaptive_subdivision}
    assert set(found) == want, set(found) ^ want
    cap = bpy.context.scene.cycles.max_subdivisions
    for name, m in found.items():
        o = bpy.data.objects[name]
        assert m.subdivision_type == 'SIMPLE', name
        assert m.adaptive_space == 'PIXEL' and m.adaptive_pixel_size >= 1.0, name
        assert o.active_material.displacement_method == 'BOTH', name
        longest = max((o.data.vertices[a].co - o.data.vertices[b].co).length for a, b in o.data.edge_keys)
        assert longest / 2 ** cap <= 0.005, f'{name}: {longest:.2f} m edges at level {cap}'
    floor = bpy.data.objects['workshop floor']
    assert abs(floor.dimensions.x - (2 * workshop.HALF_W + 0.7)) < 1e-3 and abs(floor.dimensions.z - 0.2) < 1e-3
    assert all(o.bound_box[0][0] > 0 for n, o in bpy.data.objects.items() if n.startswith(wall))


def test_dicing_follows_the_frames_width():
    """The relief is cut to faces a pixel across up to common.DICED_AT wide, and to the faces that
    width has in any wider frame: at 2560 px a pixel across was four times the faces, and the apron
    was left out of the render (#35). dice() sets it when the width changes, and adaptive() as a
    surface is built."""
    import aircraft
    import surroundings
    sc = aircraft.reset(320, 1)
    surroundings.build()
    relief = [m for o in bpy.data.objects for m in o.modifiers if m.type == 'SUBSURF' and m.use_adaptive_subdivision]
    assert relief and all(m.adaptive_pixel_size == 1.0 for m in relief)
    for width, pixels in ((2560, 2.0), (1920, 1.5), (1440, 1.125), (1280, 1.0), (960, 1.0)):
        sc.render.resolution_x = width
        common.dice(sc)
        assert all(abs(m.adaptive_pixel_size - pixels) < 1e-6 for m in relief), (width, relief[0].adaptive_pixel_size)
    # A surface built in a wide frame is cut for it from the start.
    sc = aircraft.reset(2560, 1)
    box = aircraft.box('relief', (2, 2, 0.2), (0, 0, 0), sc.collection, common.asphalt('relief'))
    assert abs(common.adaptive(box).adaptive_pixel_size - 2.0) < 1e-6


def test_starboard_wall_has_no_buried_faces():
    """Where the starboard wall's pieces meet, neither has a face against the other: displaced, the
    two would draw apart and open a slit through the wall. Its sills and reveals stay."""
    import aircraft
    import surroundings
    from surroundings import workshop
    aircraft.reset(320, 1)
    surroundings.build(['workshop'])
    pieces = [o for o in bpy.data.objects if o.name.startswith('workshop starboard wall')]
    x, sill, head = workshop.HALF_W + 0.175, workshop.SILL, workshop.HEAD
    windows = workshop.windows_along(workshop.Y0, workshop.Y1, 2.8)
    in_window = lambda y: any(a < y < b for a, b in windows)  # noqa: E731
    level = {sill: 0.0, head: 0.0}
    for o in pieces:
        for f in o.data.polygons:
            z = next((h for h in level if abs(f.center.z - h) < 1e-4 and abs(f.normal.z) > 0.9), None)
            if z is not None:
                assert in_window(f.center.y), f'{o.name}: a face against its neighbour at {tuple(f.center)}'
                level[z] += f.area
    for z, area in level.items():  # the sills and the heads, whole
        assert abs(area - 0.35 * 2.8 * len(windows)) < 1e-2, (z, area)
    for y in (workshop.window_y(3) + 1.6, workshop.window_y(3)):
        hits = sum(o.ray_cast((x - 1, y, 0.5), (1, 0, 0))[0] for o in pieces)
        assert hits == 1, (y, hits)


def test_no_field_under_the_asphalt():
    """The asphalt displaces down to ASPHALT_DEPTH, below the field's level, so the field stops just
    inside the asphalt's edges: grass under it would show through its ruts and cracks. The asphalt's
    top is at the ground the tyres stand on, z = 0, to about a millimetre."""
    import aircraft
    import surroundings
    aircraft.reset(320, 1)
    surroundings.build(['apron', 'runway'])
    for field, paved in (('apron field', 'apron asphalt'), ('ground', 'runway asphalt')):
        f, box = bpy.data.objects[field], bpy.data.objects[paved].bound_box
        x0, y0, x1, y1 = box[0][0], box[0][1], box[6][0], box[6][1]
        assert -0.0015 <= box[6][2] <= 0.0, (paved, box[6][2])
        for x, y, inside in (((x0 + x1) / 2, (y0 + y1) / 2, True), (x0 + 0.5, y0 + 0.5, True), (x1 - 0.5, y1 - 0.5, True),
                             (x0 - 0.5, y0 + 1, False), (x1 + 0.5, y1 - 1, False), (x0 + 0.02, y0 + 1, False),
                             (x0 + 1, y0 - 0.5, False), (x1 - 1, y1 + 0.5, False)):
            hit = f.ray_cast((x, y, 1.0), (0, 0, -1))[0]
            assert hit != inside, f'{field} at {x:.2f}, {y:.2f}'


def test_every_material_has_a_swatch():
    from surroundings import swatches
    kinds = ('concrete', 'asphalt', 'brick', 'timber', 'paint', 'steel', 'corrugated', 'glass', 'grass')
    # Each make() is matched by the names its code calls: common.steel(...) names 'steel'.
    seen = set()
    for entry in swatches.SWATCHES:
        names = set(entry['make'].__code__.co_names)
        seen |= {k for k in kinds if k in names}
        m = entry['make']()
        assert isinstance(m, bpy.types.Material), entry['name']
    missing = [k for k in kinds if k not in seen]
    assert not missing, f'no swatch calls {", ".join(missing)}'


if __name__ == '__main__':
    run([test_helpers_build, test_displace_sets_both, test_concrete_builds_as_called,
         test_concrete_relief_and_chipped_joints, test_the_workshop_floor_is_worn_where_the_work_is,
         test_asphalt_builds_as_called,
         test_asphalt_stays_below_the_surface, test_puddles_lie_in_the_low_ground, test_asphalt_seams_wander,
         test_asphalt_meets_the_tyres, test_sample_reads_the_material, test_the_apron_is_worn_where_it_is_used,
         test_rust_runs_from_the_girder, test_pavement_is_asphalt, test_brick_builds_as_called,
         test_brick_mortar_recessed, test_brick_openings_match_the_workshop, test_timber_builds_as_called,
         test_painted_timber_wears_at_its_edges, test_grain_runs_unbroken_across_a_board,
         test_paint_builds_as_called, test_steel_builds_as_called,
         test_worn_paint_finds_edges_and_crevices, test_corrugated_builds_as_called, test_corrugation_is_displaced,
         test_each_fixing_has_one_run, test_glass_without_panes_has_runs, test_grass_blades_have_gaps,
         test_glass_builds_as_called, test_glass_stays_transparent_and_glossy, test_sash_glass_knows_its_panes,
         test_grass_builds_as_called, test_grass_verge_matches_the_runway,
         test_adaptive_only_where_close, test_dicing_follows_the_frames_width, test_starboard_wall_has_no_buried_faces,
         test_no_field_under_the_asphalt,
         test_every_material_has_a_swatch])
