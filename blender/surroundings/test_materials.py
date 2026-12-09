"""Tests of the surroundings' materials (#81): the shared wear and relief helpers on Nodes, and the
swatches that show each material (swatches.py).

    blender -b --factory-startup --python-exit-code 1 --python blender/surroundings/test_materials.py

Each test prints 'ok <name>' as it passes; a failing test prints its traceback and the run exits 1
(skin.testing.run()).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # blender/, where aircraft.py is

import bpy  # noqa: E402

from surroundings import common  # noqa: E402
from skin.testing import run  # noqa: E402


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
    """Every call the places make to common.concrete(), copied from their modules."""
    return [
        common.concrete('workshop floor', (0.55, 0.54, 0.51), stains=0.55, joints=(4.4, 4.4, 0.012)),
        common.concrete('workshop plinth', (0.6, 0.59, 0.56), stains=0.1),
        common.concrete('hangar plinth', (0.6, 0.59, 0.56), stains=0.2),
        common.concrete('hangar floor', (0.58, 0.57, 0.54), stains=0.6, joints=(6.0, 6.0, 0.015)),
    ]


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


def _asphalt_calls():
    """Every call the places make to common.asphalt(), copied from their modules."""
    from surroundings import runway
    return [
        common.asphalt('apron asphalt', (0.18, 0.175, 0.165)),
        common.asphalt('runway asphalt', (0.17, 0.17, 0.16), tracks=runway.TRACKS),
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
    """Every call the places make to common.brick(), copied from their modules."""
    return [
        common.brick('workshop brick', 'yz'),
        common.brick('workshop brick across', 'xz'),
    ]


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
    """Every call the places make to common.timber(), copied from their modules."""
    return [
        common.timber('workshop roof boards', grain='X', painted=(0.80, 0.79, 0.74)),
        common.timber('workshop doors', grain='Z', painted=(0.36, 0.42, 0.38)),
        common.timber('workshop bench', (0.45, 0.32, 0.19), grain='Y'),
        common.timber('workshop tool handles', (0.55, 0.38, 0.22), grain='Z'),
        common.timber('workshop crate', (0.62, 0.50, 0.33), grain='X'),
        common.timber('hangar door', grain='Z', painted=(0.36, 0.42, 0.38)),
        common.timber('hangar bench', (0.45, 0.32, 0.19), grain='X'),
        common.timber('hangar tool handles', (0.55, 0.38, 0.22), grain='Z'),
        common.timber('hangar crate', (0.62, 0.50, 0.33), grain='X'),
    ]


def test_timber_builds_as_called():
    for m in _timber_calls():
        assert isinstance(m, bpy.types.Material), m
        assert m.node_tree.nodes['Material Output'].inputs['Surface'].is_linked, m.name


def test_painted_timber_wears_at_its_edges():
    """Painted timber finds its arrises with a Bevel node, where the paint is worn through."""
    for m in _timber_calls():
        if 'door' in m.name or 'boards' in m.name:  # the painted calls
            assert any(nd.type == 'BEVEL' for nd in m.node_tree.nodes), f'{m.name}: no Bevel node'


def _paint_calls():
    """Every call the places make to common.paint(), copied from their modules."""
    return [
        common.paint('workshop iron', (0.10, 0.10, 0.10), rough=0.4, metallic=0.7),
        common.paint('workshop lamp enamel', (0.18, 0.30, 0.22), rough=0.25),
        common.paint('workshop vice', (0.22, 0.28, 0.33), rough=0.45, wear=0.5, under=(0.4, 0.4, 0.4)),
        common.paint('workshop toolbox', (0.48, 0.10, 0.07), rough=0.45, wear=0.6, under=(0.3, 0.3, 0.3)),
        common.paint('workshop sheet aluminium', (0.78, 0.79, 0.80), rough=0.3, metallic=1.0),
        common.paint('workshop red', (0.55, 0.10, 0.07), rough=0.5, wear=0.4),
        common.paint('workshop machine', (0.20, 0.24, 0.22), rough=0.5, wear=0.35),
        common.paint('workshop drum', (0.23, 0.27, 0.30), rough=0.5, wear=0.5, under=(0.3, 0.16, 0.08)),
        common.paint('hangar flashing', (0.30, 0.33, 0.31), rough=0.5, metallic=0.4, wear=0.3,
                     under=(0.32, 0.18, 0.10)),
        common.paint('hangar tool board', (0.70, 0.68, 0.60), rough=0.8),
        common.paint('hangar vice', (0.22, 0.28, 0.33), rough=0.45, wear=0.5, under=(0.4, 0.4, 0.4)),
        common.paint('hangar toolbox', (0.48, 0.10, 0.07), rough=0.45, wear=0.6, under=(0.3, 0.3, 0.3)),
        common.paint('hangar iron', (0.10, 0.10, 0.10), rough=0.4, metallic=0.7),
        common.paint('hangar red', (0.58, 0.09, 0.06), rough=0.45, wear=0.3),
        common.paint('hangar scaffold', (0.40, 0.42, 0.42), rough=0.4, metallic=0.6, wear=0.3),
        common.paint('hangar drum', (0.23, 0.27, 0.30), rough=0.5, wear=0.5, under=(0.3, 0.16, 0.08)),
        common.paint('hangar lamp enamel', (0.20, 0.22, 0.22), rough=0.3),
        common.paint('tree line', (0.13, 0.18, 0.09), rough=0.9),  # runway.trees() (and apron's)
    ]


def _steel_calls():
    """Every call the places make to common.steel(), copied from their modules."""
    return [
        common.steel('workshop sash', (0.17, 0.19, 0.18), rough=0.5, rust=0.25),
        common.steel('workshop steel', (0.24, 0.26, 0.25)),
        common.steel('hangar steel', (0.30, 0.32, 0.31)),
        common.steel('hangar sash', (0.17, 0.19, 0.18), rough=0.5, rust=0.3),
    ]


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
    """Every call the places make to common.corrugated(), copied from hangar.materials()."""
    return [
        common.corrugated('hangar roof sheet', (0.46, 0.47, 0.46), axis='X', rust=0.25, swizzle='xy'),
        common.corrugated('hangar cladding', (0.52, 0.54, 0.53), axis='Z', rust=0.2, swizzle='yz'),
        common.corrugated('hangar end cladding', (0.52, 0.54, 0.53), axis='Z', rust=0.2, swizzle='xz'),
        common.corrugated('hangar door cladding', (0.40, 0.45, 0.43), axis='Z', rust=0.3, swizzle='xz'),
    ]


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


def _glass_calls():
    return [
        common.glass('workshop glass', dirt=0.3),  # workshop.materials()
        common.glass('hangar glass', dirt=0.35),  # hangar.materials()
    ]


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


def _grass_calls():
    return [
        common.grass('airfield grass'),  # runway.build()
        common.grass('apron grass'),  # apron.build(), and swatches.build_hangar()
    ]


def test_grass_builds_as_called():
    """Every call the places make returns a material, its surface linked, with no displacement (the
    field is one quad thousands of metres across, never subdivided) and its relief as bump."""
    for m in _grass_calls():
        assert isinstance(m, bpy.types.Material), m
        nodes = m.node_tree.nodes
        assert nodes['Material Output'].inputs['Surface'].is_linked, m.name
        assert not nodes['Material Output'].inputs['Displacement'].is_linked, m.name
        assert any(nd.type == 'BUMP' for nd in nodes), f'{m.name}: no bump'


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
    inside the asphalt's edges: grass under it would show through its ruts and cracks."""
    import aircraft
    import surroundings
    aircraft.reset(320, 1)
    surroundings.build(['apron', 'runway'])
    for field, paved in (('apron field', 'apron asphalt'), ('ground', 'runway asphalt')):
        f, box = bpy.data.objects[field], bpy.data.objects[paved].bound_box
        x0, y0, x1, y1 = box[0][0], box[0][1], box[6][0], box[6][1]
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
         test_concrete_relief_and_chipped_joints, test_asphalt_builds_as_called,
         test_asphalt_stays_below_the_surface, test_pavement_is_asphalt, test_brick_builds_as_called,
         test_brick_mortar_recessed, test_brick_openings_match_the_workshop, test_timber_builds_as_called,
         test_painted_timber_wears_at_its_edges, test_paint_builds_as_called, test_steel_builds_as_called,
         test_worn_paint_finds_edges_and_crevices, test_corrugated_builds_as_called, test_corrugation_is_displaced,
         test_glass_builds_as_called, test_glass_stays_transparent_and_glossy, test_sash_glass_knows_its_panes,
         test_grass_builds_as_called, test_grass_verge_matches_the_runway,
         test_adaptive_only_where_close, test_starboard_wall_has_no_buried_faces, test_no_field_under_the_asphalt,
         test_every_material_has_a_swatch])
