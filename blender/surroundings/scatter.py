"""Small things scattered in their thousands over a place (#84): where they go, read from the
ground's own material, and their instances.

sample() reads values inside a material (its marked nodes, Nodes.mark()) at points on the ground, by
copying the nodes behind them into geometry nodes, whose textures are the same as the shader's. So a
weed stands in the crack the asphalt draws, and a tussock in the margin the grass leaves unmown,
with nothing worked out twice.

instances() puts a prototype from a list at each point, as aircraft.fastener_objects() does, so a
hundred thousand clumps cost little more to build and render than the few they are copies of.
"""

import bpy
import numpy as np

import aircraft

# Node settings that are the node's place and look in the editor, not what it computes.
_LOOK = {'name', 'label', 'location', 'location_absolute', 'width', 'height', 'parent', 'select', 'hide', 'color',
         'use_custom_color', 'show_options', 'show_preview', 'show_texture', 'mute', 'warning_propagation'}


def _copy(node, nt, done, origin, size):
    """node and everything behind it, copied from its material into the geometry node tree nt, with
    the texture coordinates replaced by the points' own: 'Object' by their position (the places'
    objects are in world coordinates), 'Generated' by their place in the object's box (origin, size),
    and the attribute 'dimensions' by size. done holds the copies made. Returns the copy."""
    if node in done:
        return done[node]
    if node.bl_idname not in ('ShaderNodeTexCoord', 'ShaderNodeAttribute'):
        new = nt.nodes.new(node.bl_idname)
        for p in node.bl_rna.properties:
            if not p.is_readonly and p.identifier not in _LOOK and p.type in ('ENUM', 'BOOLEAN', 'INT', 'FLOAT'):
                setattr(new, p.identifier, getattr(node, p.identifier))
        done[node] = new
        for a, b in zip(node.inputs, new.inputs):
            if a.is_linked:
                link = a.links[0]
                nt.links.new(_socket(link.from_socket, nt, done, origin, size), b)
            elif hasattr(a, 'default_value'):
                b.default_value = a.default_value
        return new
    raise ValueError(f'{node.bl_idname} has no copy of its own')


def _socket(sock, nt, done, origin, size):
    """The copy in nt of a material's output socket (_copy())."""
    node = sock.node
    if node.bl_idname == 'ShaderNodeTexCoord' and sock.name == 'Object':
        return aircraft._gn(nt, 'GeometryNodeInputPosition').outputs[0]
    if node.bl_idname == 'ShaderNodeTexCoord' and sock.name == 'Generated':
        at = aircraft._gn(nt, 'GeometryNodeInputPosition').outputs[0]
        off = aircraft._gn(nt, 'ShaderNodeVectorMath', operation='SUBTRACT')
        nt.links.new(at, off.inputs[0])
        off.inputs[1].default_value = origin
        part = aircraft._gn(nt, 'ShaderNodeVectorMath', operation='DIVIDE')
        nt.links.new(off.outputs[0], part.inputs[0])
        part.inputs[1].default_value = size
        return part.outputs[0]
    if node.bl_idname == 'ShaderNodeAttribute' and node.attribute_name == 'dimensions':
        vec = nt.nodes.new('FunctionNodeInputVector')
        vec.vector = size
        return vec.outputs[0]
    i = list(node.outputs).index(sock)
    return _copy(node, nt, done, origin, size).outputs[i]


def sample(mat, names, pts, box=((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))):
    """The values of mat's marked nodes (names) at pts, an (n, 2) array of x and y in metres: {name:
    array}, (n,) for a number and (n, 3) for a colour or a vector. box is the corner and the size of
    the object the material is on, for the materials that find its edges."""
    nt = bpy.data.node_groups.new('sample', 'GeometryNodeTree')
    nt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    nt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    geo = nt.nodes.new('NodeGroupInput').outputs[0]
    done, wide = {}, {}
    for name in names:
        node = mat.node_tree.nodes[name]
        sock = next(s for s in node.outputs if s.enabled)
        wide[name] = sock.type in ('RGBA', 'VECTOR')
        store = aircraft._gn(nt, 'GeometryNodeStoreNamedAttribute', {'Geometry': geo, 'Name': f'read {name}'},
                             data_type='FLOAT_VECTOR' if wide[name] else 'FLOAT', domain='POINT')
        value = next(s for s in store.inputs if s.name == 'Value' and s.enabled)
        nt.links.new(_socket(sock, nt, done, *box), value)
        geo = store.outputs[0]
    nt.links.new(geo, nt.nodes.new('NodeGroupOutput').inputs[0])

    me = bpy.data.meshes.new('sample')
    me.vertices.add(len(pts))
    me.vertices.foreach_set('co', np.column_stack([pts, np.zeros(len(pts))]).astype(np.float32).ravel())
    o = bpy.data.objects.new('sample', me)
    bpy.context.scene.collection.objects.link(o)
    o.modifiers.new('sample', 'NODES').node_group = nt
    got = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    out = {}
    for name in names:
        k = 3 if wide[name] else 1
        a = np.empty(len(pts) * k, dtype=np.float32)
        got.attributes[f'read {name}'].data.foreach_get('vector' if wide[name] else 'value', a)
        out[name] = a.reshape(-1, 3) if wide[name] else a
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    bpy.data.node_groups.remove(nt)
    return out


def instances(name, protos, pts, turns, sizes, kinds, coll, mat, tones=None):
    """One object, name, of points pts (n, 3), each with an instance of protos[kinds[i]] (meshes),
    turned by turns[i] (Euler angles) and scaled by sizes[i]. tones (n, 3) is a colour for each, which
    mat reads as the instancer's attribute 'tone'. The object carries mat too, so the place fades it
    (surroundings.build())."""
    n = len(pts)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set('co', np.asarray(pts, dtype=np.float32).ravel())
    for attr, kind, field, values in (('turn', 'FLOAT_VECTOR', 'vector', turns), ('size', 'FLOAT', 'value', sizes),
                                      ('kind', 'INT', 'value', kinds), ('tone', 'FLOAT_VECTOR', 'vector', tones)):
        if values is not None:
            dtype = np.int32 if kind == 'INT' else np.float32
            me.attributes.new(attr, kind, 'POINT').data.foreach_set(field, np.asarray(values, dtype=dtype).ravel())
    o = aircraft.mesh_object(name, me, coll, mat)
    nt = bpy.data.node_groups.new(f'{name} instances', 'GeometryNodeTree')
    nt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    nt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    source = nt.nodes.new('NodeGroupInput').outputs[0]

    def read(attr, kind):
        return aircraft._gn(nt, 'GeometryNodeInputNamedAttribute', {'Name': attr}, data_type=kind).outputs['Attribute']

    # The prototypes, in a collection in no scene: the depsgraph reaches it through the modifier.
    shelf = bpy.data.collections.new(f'{name} prototypes')
    for i, proto in enumerate(protos):
        proto.materials.clear()
        proto.materials.append(mat)
        shelf.objects.link(bpy.data.objects.new(f'{name} {i:02}', proto))  # in order: the node sorts by name
    info = aircraft._gn(nt, 'GeometryNodeCollectionInfo', {'Collection': shelf, 'Separate Children': True,
                                                          'Reset Children': True})
    rotation = aircraft._gn(nt, 'FunctionNodeEulerToRotation', {'Euler': read('turn', 'FLOAT_VECTOR')}).outputs[0]
    inst = aircraft._gn(nt, 'GeometryNodeInstanceOnPoints',
                        {'Points': source, 'Instance': info.outputs[0], 'Pick Instance': True,
                         'Instance Index': read('kind', 'INT'), 'Rotation': rotation, 'Scale': read('size', 'FLOAT')})
    nt.links.new(inst.outputs[0], nt.nodes.new('NodeGroupOutput').inputs[0])
    o.modifiers.new('instances', 'NODES').node_group = nt
    print(f'{n:7} {name}')
    return o
