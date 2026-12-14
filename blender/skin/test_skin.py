"""Tests of the skin's shared module (common.py) and of its plumbing in aircraft.py (#31): the
corrugation's profile, the cabin windows, and in the built scene the
corrugated skin's collections, the lines layer and when the skin is seen: the body at C and the
wing at D (#108); and the flight deck's glass, in no line computation (#109).

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_skin.py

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
import surroundings  # noqa: E402
from skin import common  # noqa: E402
from skin.testing import run  # noqa: E402


def test_profile():
    assert common.profile(0) == 0
    assert abs(common.profile(0.5) - 1) < 1e-9
    for k in range(100):
        assert 0 <= common.profile(k / 37.3) <= 1


def test_cabin_windows():
    from flight_deck.layout import BULKHEAD_Y
    windows = common.cabin_windows()
    port = [w for w in windows if w.side == -1]
    starboard = [w for w in windows if w.side == 1]
    assert port and len(port) + len(starboard) == len(windows)
    # The door's bay is aft of the window bays (DOOR[1] < y), so both sides have one to each bay.
    assert len(port) == len(starboard)
    for w in windows:
        assert aircraft.DOOR[1] < w.y0 < w.y1 < BULKHEAD_Y, w
        assert w.z0 < w.z1, w
        assert w.r == 0.06
    for side in (port, starboard):
        side = sorted(side, key=lambda w: w.y0)
        for a, b in zip(side, side[1:]):
            assert a.y1 < b.y0, (a, b)
    # Each window lies between the sill and head points less the margin, all along its length.
    for w in windows:
        for y in (w.y0, w.y1):
            _, sill, head = aircraft.cabin_section(y)[0]
            assert sill + 0.03 - 1e-9 <= w.z0 and w.z1 <= head - 0.03 + 1e-9, w


SCENES = {}


def scene(mode='composite'):
    """The scene, built once for each lines mode."""
    if mode not in SCENES:
        SCENES.clear()  # building a scene resets Blender's data: the old one is gone
        SCENES[mode] = aircraft.build_scene(320, 1, mode, need_faces=False)
    return SCENES[mode]


def find(lc, name):
    if lc.name == name:
        return lc
    return next((hit for c in lc.children if (hit := find(c, name))), None)


def test_corrugated_skin_is_in_no_drawing():
    scene()
    objs = list(bpy.data.collections['corrugated skin'].all_objects)
    assert {'skin fuselage', 'skin wing', 'skin aileron_left', 'skin aileron_right', 'skin tailplane', 'skin fin',
            'skin elevator_left', 'skin elevator_right', 'skin rudder'} <= {o.name for o in objs}
    for o in objs:
        assert not [c.name for c in o.users_collection if c.name.endswith(' lines')], o.name


def test_standins_are_drawn():
    scene()
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    assert {'fuselage', 'fuselage forward', 'wing', 'aileron_left', 'aileron_right', 'tailplane', 'fin',
            'elevator_left', 'elevator_right', 'rudder'} <= {o.name for o in standins}
    for o in standins:
        assert {c.name for c in o.users_collection} & {'skin lines', 'body lines', 'flight deck skin lines'}, o.name
        assert [m.name for m in o.data.materials] == ['drawn'], o.name
    # The ailerons (#106) are drawn with the wing, whose trailing edge they are: in the skin's lines,
    # which fade at D. The body's are drawn by its own line sets, which fade as it is built at C (#108).
    for name in ('wing', 'aileron_left', 'aileron_right'):
        assert 'skin lines' in {c.name for c in bpy.data.objects[name].users_collection}, name
    body = {o.name for o in bpy.data.collections['body lines'].objects}
    assert body == {'fuselage', 'wing fairing', 'tailplane', 'fin', 'elevator_left', 'elevator_right', 'rudder'}, body


def test_lines_layer_leaves_out_the_corrugated_skin():
    sc = scene().sc
    layer = sc.view_layers['lines']
    for name in ('corrugated skin', 'skin fasteners', 'fasteners'):
        assert find(layer.layer_collection, name).exclude, name
    # The flight deck's finished skin lies inside its stand-in, so it stays in the drawing's view.
    assert not find(layer.layer_collection, 'flight deck corrugated').exclude
    assert not find(sc.view_layers[0].layer_collection, 'corrugated skin').exclude
    # In composite the stand-ins are only drawn: the scene's layer leaves them out.
    assert find(sc.view_layers[0].layer_collection, 'skin stand-ins').exclude
    assert not find(layer.layer_collection, 'skin stand-ins').exclude


BODY = ('skin fuselage', 'skin cabin door', 'skin cabin door fittings', 'skin window frames', 'skin window panes',
        'skin wing fairing', 'skin tailplane', 'skin elevator_left', 'skin elevator_right', 'skin fin',
        'skin rudder', 'skin_body_rivets')


def test_wing_is_seen_from_the_move_into_d_and_the_body_from_its_fade():
    """The wing's skin and rivets are there from the move into D, where they fade in; the body's
    from the frame its fade starts, late in the push in, so the whole body is there at C (#108)."""
    s = scene()
    first = next(m for m in s.moves if m['name'] == 'systems-skin')['first']
    body = [bpy.data.objects[name] for name in BODY]
    rest = [o for o in bpy.data.collections['corrugated skin'].all_objects if o not in body]
    rest += [o for o in bpy.data.collections['skin fasteners'].all_objects if o not in body]
    assert {'skin wing', 'skin aileron_left', 'skin aileron_right', 'skin_rivets'} <= {o.name for o in rest}
    start = body_start(s)
    for f, shown in ((first - 1, False), (first, True)):
        for o in rest:
            assert bool(keyed(o, 'hide_render', f)) != shown, (o.name, f)
    for f, shown in ((s.stop_frame['structure'], False), (start - 1, False), (start, True),
                     (s.stop_frame['systems'], True), (first, True)):
        for o in body:
            assert bool(keyed(o, 'hide_render', f)) != shown, (o.name, f)


def keyed(owner, path, frame, index=0):
    """The value of owner's animation at frame, on the curve whose data path ends in path. Read
    from the curve, so the scene stays at the frame it is on, for the tests that follow."""
    ad = owner.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            for curve in (bag.fcurves if bag else ()):
                if curve.data_path.endswith(path) and curve.array_index == index:
                    return curve.evaluate(frame)
    raise KeyError(f'{owner.name}: no curve for {path}')


def alpha(style, frame):
    return keyed(bpy.data.linestyles[style], 'alpha', frame)


def deck_built(frame):
    """How far the flight deck's finished skin is built at frame, 0 to 1."""
    tree = bpy.data.materials['skin deck metal (flight deck skin)'].node_tree
    return keyed(tree, 'nodes["built"].outputs[0].default_value', frame)


def body_built(frame, name='skin metal (body)'):
    """How far the body is built at frame, 0 to 1 (#108)."""
    return keyed(bpy.data.materials[name].node_tree, 'nodes["built"].outputs[0].default_value', frame)


def body_start(s):
    """The first frame at which the body is part built."""
    return next(f for f in range(1, s.stop_frame['skin']) if body_built(f) > 0.0)


def test_body_is_built_at_c_and_the_wing_at_d():
    """The body (#108): the fuselage aft of the bulkhead, its door and windows, the wing-root
    fairing and the tail, with their rivets, fade in on materials of their own over the last frames
    of the push in, and are whole, with no lines, at C and on every frame of the move from C to D.
    The wing keeps the skin's fade, over the second half of that move."""
    s = scene()
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    cd = next(m for m in s.moves if m['name'] == 'systems-skin')
    for name in BODY:
        for slot in bpy.data.objects[name].material_slots:
            assert slot.link == 'OBJECT' and slot.material.name.endswith(' (body)'), (name, slot.material.name)
    for name in ('skin wing', 'skin aileron_left', 'skin aileron_right'):  # the ailerons (#106) are the wing's
        for slot in bpy.data.objects[name].material_slots:
            assert not slot.material.name.endswith(' (body)'), (name, slot.material.name)
    # The rivets' instances take the material their geometry nodes set: the body's for the body's,
    # and the skin group's own copy for the wing's, so each fades in with its skin.
    for name, owner in (('skin_body_rivets', 'body'), ('skin_rivets', 'skin')):
        o = bpy.data.objects[name]
        set_to = {n.inputs['Material'].default_value.name for m in o.modifiers if m.type == 'NODES'
                  for n in m.node_group.nodes if n.bl_idname == 'GeometryNodeSetMaterial'}
        assert set_to == {o.material_slots[0].material.name}, (name, set_to)
        assert o.material_slots[0].material.name.endswith(f' ({owner})'), (name, o.material_slots[0].material.name)
    body_mats = {slot.material.name for name in BODY for slot in bpy.data.objects[name].material_slots}
    fading = [f for f in range(1, s.stop_frame['skin'] + 1) if 0.0 < body_built(f) < 1.0]
    assert len(fading) >= 3, fading
    assert bc['first'] < fading[0] and fading[-1] < s.stop_frame['systems'], fading
    for f in range(s.stop_frame['systems'], s.stop_frame['skin'] + 1):
        for name in body_mats:
            assert body_built(f, name) == 1.0, (name, f)
        assert alpha('body visible', f) == 0.0 and alpha('body hidden', f) == 0.0, f
    for f in fading:  # the body's lines go as it comes, as every group's do
        want = (1 - body_built(f)) ** aircraft.LINE_FADE
        assert abs(alpha('body visible', f) - want) < 1e-5, (f, alpha('body visible', f), want)
    # The wing, on the skin group's schedule, is clear at C and on the move's first half.
    wing = bpy.data.objects['skin wing'].material_slots[0].material.name
    for f in (s.stop_frame['systems'], cd['first'], (cd['first'] + cd['last']) // 2 - 1):
        assert body_built(f, wing) == 0.0, (f, body_built(f, wing))
    assert body_built(s.stop_frame['skin'], wing) == 1.0
    assert alpha('skin visible', s.stop_frame['systems']) == 1.0


def test_body_fades_in_out_of_view():
    """No point of the body, or of its stand-ins, is in frame while it is part built (#108):
    build_scene() checks it with in_frame(), which this checks finds the body where it is seen."""
    s = scene()
    body = [bpy.data.objects[name] for name in BODY] + list(bpy.data.collections['body lines'].objects)
    fading = [f for f in range(1, s.stop_frame['skin'] + 1) if 0.0 < body_built(f) < 1.0]
    assert aircraft.in_frame(s.sc, s.cam, body, fading, aircraft.BODY_MARGIN) == {}
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    cd = next(m for m in s.moves if m['name'] == 'systems-skin')
    seen = aircraft.in_frame(s.sc, s.cam, body, [s.stop_frame['structure'], bc['first'] + 20, cd['last']])
    assert len(seen) == 3 and min(seen.values()) > 100, seen
    # The panel, which the camera looks at as the body fades, is found on every frame of the fade.
    assert set(aircraft.in_frame(s.sc, s.cam, [bpy.data.objects['panel']], fading)) == set(fading)


def first_frame_inside(s, move):
    """The first frame of the move at which the camera is inside the fuselage's outline."""
    inv = s.att.matrix_basis.inverted()  # the aircraft itself is at rest until the takeoff
    for f in range(move['first'], move['last'] + 1):
        p = inv @ Vector([keyed(s.cam, 'location', f, k) for k in range(3)])
        pts, _ = aircraft.fuselage_section(p.y)
        xs, zs = [x for x, _ in pts], [z for _, z in pts]
        if min(xs) < p.x < max(xs) and min(zs) < p.z < max(zs):
            return f
    raise AssertionError(f'the camera is never inside the fuselage on {move["name"]}')


def test_flight_deck_skin_fades_in_while_seen_from_outside():
    """The flight deck's finished skin is built over a long stretch of the push in (#100): from
    nothing at B, most of it while the camera is still outside, where the nose is in view, and
    whole on the move's last four frames, so the still at C changes nothing."""
    s = scene()
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    frames = range(bc['first'], bc['last'] + 1)
    assert deck_built(s.stop_frame['structure']) == 0.0 and deck_built(bc['first']) == 0.0
    built = [deck_built(f) for f in frames]
    assert all(a <= b for a, b in zip(built, built[1:])), built
    fading = [f for f in frames if 0.0 < deck_built(f) < 1.0]
    assert len(fading) >= 24, f'{len(fading)} frames'  # 19 before #100, a third of them unseen
    inside = first_frame_inside(s, bc)
    assert deck_built(inside - 1) > 0.7, (inside, deck_built(inside - 1))
    for f in range(bc['last'] - 3, s.stop_frame['systems'] + 1):
        assert deck_built(f) == 1.0, (f, deck_built(f))
    # It is there from the frame its fade starts, and the drawn forward piece goes once it is whole.
    sheet, forward = bpy.data.objects['flight deck skin'], bpy.data.objects['fuselage forward']
    for f in (s.stop_frame['drawing'], s.stop_frame['structure'], fading[0] - 1, fading[0], fading[-1], fading[-1] + 1):
        assert bool(keyed(sheet, 'hide_render', f)) == (f < fading[0]), f
        assert bool(keyed(forward, 'hide_render', f)) == (f > fading[-1]), f


def test_lines_are_gone_before_the_still_at_c():
    """No line of the flight deck is left for the still at C to take away (#100): the systems'
    lines and the forward piece's are out on the push in's last four frames. Before that the
    systems' lines are fully drawn before their material starts, and every fading line's alpha is
    its share to the power LINE_FADE, so it fades evenly to the eye over dark parts."""
    s = scene()
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    for f in range(bc['last'] - 3, s.stop_frame['systems'] + 1):
        for style in ('systems visible', 'flight deck skin visible', 'flight deck skin hidden'):
            assert alpha(style, f) < 0.01, (style, f, alpha(style, f))
    panel = bpy.data.objects['panel'].material_slots[0].material.node_tree

    def systems_built(f):
        return keyed(panel, 'nodes["built"].outputs[0].default_value', f)
    starts = next(f for f in range(bc['first'], bc['last'] + 1) if systems_built(f) > 0.0)
    assert alpha('systems visible', starts - 1) > 0.99, alpha('systems visible', starts - 1)
    # The flight deck's skin and the systems share one schedule.
    assert aircraft.LINE_FADE > 1.0
    for f in range(starts, bc['last'] + 1):
        assert abs(systems_built(f) - deck_built(f)) < 1e-6, f
        want = (1 - deck_built(f)) ** aircraft.LINE_FADE
        assert abs(alpha('flight deck skin visible', f) - want) < 1e-5, (f, alpha('flight deck skin visible', f), want)
        assert abs(alpha('systems visible', f) - want) < 1e-5, (f, alpha('systems visible', f), want)


def surfaces_before(dg, origin, target, skip=1e-5):
    """The names of the objects whose surfaces lie between origin and target in dg, one for each
    surface crossed, nearest first: their number is Freestyle's quantitative invisibility of a
    line at target, seen from origin. The step past each surface is well under the flight deck
    sheet's thickness, so both its faces count."""
    way = target - origin
    left = way.length - 1e-3
    d = way.normalized()
    names = []
    p = origin
    while left > 0:
        hit, at, _, _, ob, _ = dg.scene.ray_cast(dg, p, d, distance=left)
        if not hit:
            break
        names.append(ob.name)
        left -= (at - p).length + skip
        p = at + d * skip
    return names


def test_systems_lines_show_through_the_flight_deck_skin():
    """The flight deck is seen as lines through the cabin wall before it is built at C (Robert,
    2026-12-07), and its finished skin, fading in over them from early in the push in (#100),
    does not take them away: a line drawn through up to two surfaces is still drawn with the
    sheet's two faces in front of it too. Counted along rays from the camera to points on the
    systems' parts, while the camera is outside, on the lines layer, the one Freestyle draws on."""
    from bpy_extras.object_utils import world_to_camera_view
    s = scene()
    sc = s.sc
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    sheet = 'flight deck skin'
    shown = next(f for f in range(bc['first'], bc['last'] + 1)
                 if not keyed(bpy.data.objects[sheet], 'hide_render', f))
    inside = first_frame_inside(s, bc)
    assert shown < inside - 6, (shown, inside)
    layer = sc.view_layers['lines']
    qi = {ls.qi_end for ls in layer.freestyle_settings.linesets if ls.name.startswith('systems visible')}
    assert len(qi) == 1, qi
    qi = qi.pop()
    parts = [o for o in bpy.data.collections['systems lines'].all_objects if o.type == 'MESH']
    was = sc.frame_current
    reach = {}
    try:
        for f in (shown, (shown + inside) // 2, inside - 3):
            assert alpha('systems visible', f) > 0.01, (f, alpha('systems visible', f))
            sc.frame_set(f)
            dg = layer.depsgraph
            dg.update()
            cam = s.cam.matrix_world.translation.copy()
            behind = []  # the depth of each point seen through the sheet and up to two more surfaces
            for o in parts:
                ev = o.evaluated_get(dg)
                vs = ev.data.vertices
                for v in list(vs)[::max(1, len(vs) // 12)]:
                    p = ev.matrix_world @ v.co
                    uv = world_to_camera_view(sc, s.cam, p)
                    if 0 < uv.x < 1 and 0 < uv.y < 1 and uv.z > 0:
                        names = surfaces_before(dg, cam, p)
                        if names.count(sheet) == 2 and len(names) - 2 <= 2:
                            behind.append(len(names))
            assert len(behind) >= 20, (f, len(behind))
            reach[f] = sum(n <= qi for n in behind) / len(behind)
    finally:
        sc.frame_set(was)
    print(f'  drawn through the sheet, with qi up to {qi}: ' + ', '.join(f'{f}: {r:.2f}' for f, r in reach.items()))
    for f, r in reach.items():
        assert r == 1.0, reach


def test_lines_at_a_and_b_are_whole():
    """The drawings at A and B, and the move between them, are drawn at full strength: every line
    at 1, every hidden edge at HIDDEN_ALPHA, and none of the flight deck's own parts. The fades
    start on the push in, and LINE_FADE changes nothing before it."""
    s = scene()
    for f in range(s.stop_frame['drawing'], s.stop_frame['structure'] + 1):
        for group in ('skin', 'body', 'engines', 'flight deck skin'):
            assert alpha(f'{group} visible', f) == 1.0, (group, f, alpha(f'{group} visible', f))
            hidden = alpha(f'{group} hidden', f)
            assert abs(hidden - aircraft.HIDDEN_ALPHA) < 1e-6, (group, f, hidden)
        assert alpha('systems visible', f) == 0.0, (f, alpha('systems visible', f))


def at_d():
    """The scene at D, where every part of the skin is there and so evaluated: a part hidden in
    the viewport is not, and moving it would change nothing the checks read."""
    s = scene()
    s.sc.frame_set(s.stop_frame['skin'])
    return s


def test_standins_cover_the_skin():
    from skin import check
    at_d()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    standins = list(bpy.data.collections['skin stand-ins'].objects)
    assert check.covered(skins, standins) == []
    fin = bpy.data.objects['skin fin']
    fin.location.x += 0.03  # out past its stand-in's side
    bpy.context.view_layer.update()
    try:
        assert check.covered([fin], standins) == ['skin fin']
    finally:
        fin.location.x -= 0.03
        bpy.context.view_layer.update()


def test_structure_is_inside_the_skin():
    from skin import check
    at_d()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    assert check.clearance(skins) == []
    # The lists name only what pierces today's skins: an entry fixed is taken off.
    assert set(check.pierces(skins)) == set(check.EXEMPT + check.KNOWN)


def test_a_member_poking_through_the_skin_is_found():
    from skin import check
    at_d()
    skins = list(bpy.data.collections['corrugated skin'].all_objects)
    frames = bpy.data.objects['fuselage_frames']  # their outer faces SKIN_GAP inside the skin
    try:
        for out, found in ((aircraft.SKIN_GAP - 0.004, False), (aircraft.SKIN_GAP + 0.005, True)):
            frames.location.x = -out  # out through the port side
            bpy.context.view_layer.update()
            depth = check.pierces(skins, [frames]).get('fuselage_frames')
            assert (depth is not None) == found, (out, depth)
            if found:
                assert 0.004 < depth < 0.008, depth  # 5 mm past the skin, and its sheet
    finally:
        frames.location.x = 0.0
        bpy.context.view_layer.update()


def glazing_start(s):
    """The first frame at which the flight deck's glazing is there."""
    glazing = bpy.data.objects['flight deck glazing']
    for f in range(1, s.stop_frame['systems'] + 1):
        s.sc.frame_set(f)
        if not glazing.hide_render:
            return f


def test_glass_hides_no_lines():
    """The flight deck's glazing is in no line computation (#109): Freestyle takes a clear face for
    a solid one, and the panes hid every line behind the windscreen, the nose propeller's at C
    among them. The lines layer leaves it out in both modes, and in single mode the scene's layer,
    which renders it, draws no lines on any frame it is there."""
    for mode in ('composite', 'single'):
        s = scene(mode)
        sc = s.sc
        glass = find(sc.view_layers['lines'].layer_collection, 'flight deck glass')
        assert glass.exclude, mode
        assert [o.name for o in glass.collection.all_objects] == ['flight deck glazing'], mode
        assert not find(sc.view_layers[0].layer_collection, 'flight deck glass').exclude, mode
        start = glazing_start(s)
        assert start < body_start(s), (mode, start)
        for f in [*range(start, sc['lines_until'], 4), sc['lines_until'] - 1]:
            aircraft.go_to(sc, f)
            assert not sc.view_layers[0].use_freestyle, (mode, f)
            assert sc.view_layers['lines'].use, (mode, f)


def test_single_mode_uses_the_lines_layer_only_once_the_glazing_is_there():
    s = scene('single')
    sc = s.sc
    main, lines = sc.view_layers[0], sc.view_layers['lines']
    assert not find(lines.layer_collection, 'fasteners').exclude, 'single draws over the fasteners'
    ab = next(m for m in s.moves if m['name'] == 'drawing-structure')
    aircraft.go_to(sc, (ab['first'] + ab['last']) // 2)
    assert sc.render.use_freestyle and main.use and main.use_freestyle and not lines.use
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    aircraft.go_to(sc, bc['first'] + 2)  # the push in, before the flight deck's skin: still one pass
    assert main.use_freestyle and not lines.use
    # From the glazing's first frame (#109), the lines layer, which leaves the glass out, as it
    # leaves out the body's corrugated skin, there from later in the push in (#108).
    start = glazing_start(s)
    assert sc['layered_from'] == start and bc['first'] < start < body_start(s) < s.stop_frame['systems']
    aircraft.go_to(sc, start - 1)
    assert main.use_freestyle and not lines.use
    for f in (start, body_start(s), s.stop_frame['systems']):
        aircraft.go_to(sc, f)
        assert sc.render.use_freestyle and main.use and not main.use_freestyle and lines.use, f
    cd = next(m for m in s.moves if m['name'] == 'systems-skin')
    aircraft.go_to(sc, cd['last'] - 2)
    assert sc.render.use_freestyle and main.use and not main.use_freestyle and lines.use
    over = aircraft.compositor(sc).nodes['lines over']
    assert not over.mute
    # The lines go over the render, not into its factor (Blender 5 reordered the node's inputs); the
    # render passes through the lens's softness on its way (aircraft.SOFTNESS), the lines do not.
    links = over.id_data.links

    def source(node):
        while node.name == 'softness':
            node = next(link.from_node for link in links if link.to_node == node)
        return node.layer

    fed = {link.to_socket.name: source(link.from_node) for link in links if link.to_node == over}
    assert fed == {'Background': main.name, 'Foreground': 'lines'}, fed
    under = next(link.from_node for link in links if link.to_socket == over.inputs['Background'])
    assert under.name == 'softness', under.name
    # Once nothing is drawn (the engines landed), no Freestyle and no lines layer.
    aircraft.go_to(sc, sc['lines_until'])
    assert not sc.render.use_freestyle and not main.use_freestyle and not lines.use
    assert aircraft.compositor(sc).nodes['lines over'].mute
    # The scene's layer keeps the stand-ins: it draws the lines itself until the glazing is there.
    assert not find(main.layer_collection, 'skin stand-ins').exclude


def test_no_frame_is_rendered_in_tiles():
    """Cycles' tile is larger than any frame the script will render. A frame larger than the tile is
    rendered in tiles, and a tiled frame of two view layers, as single mode renders from early in
    the push in (#109), is not denoised: the still at D at 2560 px was all noise (#35)."""
    sc = scene('single').sc
    assert sc.cycles.tile_size == aircraft.TILE and aircraft.TILE > 2 * 2560
    argv = sys.argv[:]
    try:
        for flag in ('--width', '--move-width'):
            sys.argv[:] = ['blender', '--', flag, str(aircraft.TILE)]
            assert getattr(aircraft.args(), flag[2:].replace('-', '_')) == aircraft.TILE
            sys.argv[:] = ['blender', '--', flag, str(aircraft.TILE + 1)]
            try:
                aircraft.args()
            except SystemExit as stop:
                assert stop.code == 2, stop.code
            else:
                raise AssertionError(f'{flag} {aircraft.TILE + 1} was taken')
    finally:
        sys.argv[:] = argv


def test_view_transform_by_stop():
    """Standard at A, B and on the move between them, so the blueprint blue is the page's --paper;
    AgX from the frame the blueprint is gone, at C to F, the takeoff and the loops; go_to() sets it,
    whichever frame came before. The exposure is each place's own under AgX."""
    s = scene()
    sc = s.sc
    ab = next(m for m in s.moves if m['name'] == 'drawing-structure')
    bc = next(m for m in s.moves if m['name'] == 'structure-systems')
    blueprint = sc.world.node_tree.nodes['blueprint'].outputs[0]
    after = ('systems', 'skin', 'engines', 'complete', 'contact')
    frames = [s.stop_frame[stop] for stop in after] + [lp['first'] for lp in s.loops]
    for f in frames + [s.stop_frame['drawing'], (ab['first'] + ab['last']) // 2, s.stop_frame['structure']]:
        aircraft.go_to(sc, f)
        vs = sc.view_settings
        want = 'AgX' if f in frames else 'Standard'
        assert (vs.view_transform, vs.look) == (want, 'None'), (f, vs.view_transform, vs.look)
    # The switch is where nothing of the blueprint is seen, and none of the push in before it is AgX.
    for f in range(bc['first'], s.stop_frame['systems'] + 1):
        aircraft.go_to(sc, f)
        gone = blueprint.default_value == 0.0
        assert (sc.view_settings.view_transform == 'AgX') == (f >= sc['film_from']), f
        if f >= sc['film_from']:
            assert gone, (f, blueprint.default_value)
    aircraft.go_to(sc, sc['film_from'] - 1)
    assert blueprint.default_value > 0.0
    # The exposure: the workshop's under Standard at most until the switch, then each place's own.
    ex = surroundings.EXPOSURE
    places = {'systems': 'workshop', 'skin': 'workshop', 'engines': 'apron', 'complete': 'runway', 'contact': 'runway'}
    want = {sc['film_from']: ex['workshop']} | {s.stop_frame[stop]: ex[place] for stop, place in places.items()}
    want |= {f: ex[places[lp['stop']]] for lp in s.loops for f in (lp['first'], lp['last'])}
    takeoff = next(m for m in s.moves if m['name'] == 'takeoff')
    want |= {f: ex['runway'] for f in range(takeoff['first'], takeoff['last'] + 1)}
    for f, v in want.items():
        aircraft.go_to(sc, f)
        assert abs(sc.view_settings.exposure - v) < 1e-4, (f, sc.view_settings.exposure, v)
    aircraft.go_to(sc, sc['film_from'] - 1)
    assert 0.0 < sc.view_settings.exposure <= surroundings.WORKSHOP_STANDARD + 1e-6, sc.view_settings.exposure
    # A --save'd .blend's text block does the same on every frame change, once it has run.
    handlers = bpy.app.handlers.frame_change_pre
    exec(aircraft.FILM_VIEW_SCRIPT, {})
    try:
        for f in (sc['film_from'], s.stop_frame['structure'], sc['film_from'] - 1, s.stop_frame['complete']):
            sc.frame_set(f)
            want = 'AgX' if f >= sc['film_from'] else 'Standard'
            assert sc.view_settings.view_transform == want, (f, sc.view_settings.view_transform)
    finally:
        handlers[:] = [h for h in handlers if h.__name__ != 'film_view']


def test_build_stops_if_the_body_would_be_seen_fading_in():
    """build_scene() stops with an error naming the frames if the body's fade is moved where it is
    in frame (#108): here to the push in's middle, where the camera is outside, looking at the
    fuselage. It runs last: the build it stops leaves no scene for the tests after it."""
    fades = dict(aircraft.FADES)
    SCENES.clear()
    try:
        aircraft.FADES['body'] = (0.5, 0.6)
        try:
            aircraft.build_scene(320, 1, need_faces=False)
        except RuntimeError as e:
            message = str(e)
        else:
            raise AssertionError('the build did not stop')
        assert message.startswith('the body (#108) would be seen fading in, at route frames ['), message
        frames = [int(f) for f in message.split('[', 1)[1].split(']', 1)[0].split(',')]
        assert frames and frames == sorted(frames), frames  # the three part-built frames, 54 to 56 today
    finally:
        aircraft.FADES.clear()
        aircraft.FADES.update(fades)


run([test_profile, test_cabin_windows,
     test_corrugated_skin_is_in_no_drawing, test_standins_are_drawn,
     test_lines_layer_leaves_out_the_corrugated_skin, test_wing_is_seen_from_the_move_into_d_and_the_body_from_its_fade,
     test_body_is_built_at_c_and_the_wing_at_d, test_body_fades_in_out_of_view,
     test_flight_deck_skin_fades_in_while_seen_from_outside, test_lines_are_gone_before_the_still_at_c,
     test_systems_lines_show_through_the_flight_deck_skin, test_lines_at_a_and_b_are_whole,
     test_standins_cover_the_skin, test_structure_is_inside_the_skin,
     test_a_member_poking_through_the_skin_is_found,
     test_glass_hides_no_lines, test_single_mode_uses_the_lines_layer_only_once_the_glazing_is_there,
     test_no_frame_is_rendered_in_tiles, test_view_transform_by_stop,
     test_build_stops_if_the_body_would_be_seen_fading_in])
