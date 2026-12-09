"""Core helpers shared by every asset builder.

Low-poly meshes are built with bmesh (fast, no operator context needed),
sizes are baked into the mesh so every object has a clean transform,
and materials work in both the Workbench and EEVEE render engines.
"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector, Euler

_MATS = {}


def clear_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                 bpy.data.armatures, bpy.data.curves, bpy.data.images,
                 bpy.data.lights, bpy.data.actions):
        for item in list(coll):
            coll.remove(item)
    _MATS.clear()


def hexcol(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def srgb_to_linear(c):
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, color, image=None, emission=0.0):
    """Material usable by Workbench (diffuse_color) and EEVEE (nodes).

    color: '#rrggbb' or (r, g, b) in sRGB 0..1.
    image: optional path to a texture (signs, truck art...).
    """
    key = (name, image)
    if key in _MATS:
        return _MATS[key]
    if isinstance(color, str):
        color = hexcol(color)
    lin = srgb_to_linear(color)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*lin, 1.0)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*lin, 1.0)
        bsdf.inputs['Roughness'].default_value = 0.85
        if emission:
            bsdf.inputs['Emission Color'].default_value = (*lin, 1.0)
            bsdf.inputs['Emission Strength'].default_value = emission
    if image:
        img = bpy.data.images.load(image, check_existing=True)
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'  # crunchy PS2-era texels
        if bsdf:
            nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        nt.nodes.active = tex
    _MATS[key] = m
    return m


def _collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _finish(bm, name, loc, rot, material, parent, coll, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    _collection(coll).objects.link(ob)
    if material is not None:
        me.materials.append(material)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    if parent is not None:
        ob.parent = parent
    return ob


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None,
        coll='World', taper=None, uv=False):
    """Axis aligned box. size=(x,y,z). taper=(sx, sy) shrinks the top face."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, calc_uvs=uv)
    if taper:
        for v in bm.verts:
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return _finish(bm, name, loc, rot, m, parent, coll)


def cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None,
        verts=8, r2=None, coll='World', scale=(1, 1, 1)):
    """Cylinder / cone along local Z, centred on its middle. r2 = top radius."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts,
                          radius1=r, radius2=r if r2 is None else r2, depth=depth)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _finish(bm, name, loc, rot, m, parent, coll)


def sphere(name, r, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None,
           seg=10, rings=6, scale=(1, 1, 1), coll='World', smooth=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _finish(bm, name, loc, rot, m, parent, coll, smooth=smooth)


def plane(name, w, h, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, coll='World'):
    """Vertical-ready plane in local XY with proper 0..1 UVs (for sign textures)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    for loop, uvc in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uvl].uv = uvc
    return _finish(bm, name, loc, rot, m, parent, coll)


def torus_rect(name, w, h, thick, loc=(0, 0, 0), rot=(0, 0, 0), m=None, parent=None, coll='World'):
    """Rectangular frame (spectacles, windows) built from four thin boxes."""
    root = empty(name, loc, rot, parent=parent, coll=coll)
    box(name + '_t', (w, thick, thick), (0, 0, h / 2), m=m, parent=root, coll=coll)
    box(name + '_b', (w, thick, thick), (0, 0, -h / 2), m=m, parent=root, coll=coll)
    box(name + '_l', (thick, thick, h), (-w / 2, 0, 0), m=m, parent=root, coll=coll)
    box(name + '_r', (thick, thick, h), (w / 2, 0, 0), m=m, parent=root, coll=coll)
    return root


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, coll='World', size=0.2):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    _collection(coll).objects.link(ob)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    if parent is not None:
        ob.parent = parent
    return ob


def wire(name, pts, radius=0.012, m=None, coll='World', res=2):
    """A sagging cable through world-space points (poly curve with bevel)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 0
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.resolution_u = res
    ob = bpy.data.objects.new(name, cu)
    _collection(coll).objects.link(ob)
    if m is not None:
        cu.materials.append(m)
    return ob


def sag_points(a, b, sag, n=6):
    a, b = Vector(a), Vector(b)
    out = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        out.append(tuple(p))
    return out


def set_bone_parent(ob, rig, bone):
    """Attach a mesh to a bone while keeping its current world placement."""
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = rig
    ob.parent_type = 'BONE'
    ob.parent_bone = bone
    ob.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    bone_mat = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    ob.matrix_parent_inverse = bone_mat.inverted()
    ob.matrix_basis = mw


def key_loc(ob, frame, loc, interp=None):
    ob.location = loc
    ob.keyframe_insert('location', frame=frame)
    if interp:
        set_interp(ob, interp, frame)


def key_rot(ob, frame, rot_deg):
    ob.rotation_euler = Euler([math.radians(a) for a in rot_deg])
    ob.keyframe_insert('rotation_euler', frame=frame)


def key_scale(ob, frame, s):
    ob.scale = (s, s, s) if isinstance(s, (int, float)) else s
    ob.keyframe_insert('scale', frame=frame)


def key_hide(ob, frame, hidden):
    """Toggle render visibility (constant interpolation)."""
    ob.hide_render = hidden
    ob.keyframe_insert('hide_render', frame=frame)


def set_interp(ob, interp, frame=None):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    for fc in fcurves_of(ad.action):
        for kp in fc.keyframe_points:
            if frame is None or int(round(kp.co.x)) == frame:
                kp.interpolation = interp


def fcurves_of(action):
    """Blender 4.4+ layered actions keep fcurves inside channelbags."""
    if hasattr(action, 'fcurves') and len(getattr(action, 'fcurves', [])):
        return list(action.fcurves)
    out = []
    for layer in getattr(action, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def hide_tree(ob, hidden, frame):
    key_hide(ob, frame, hidden)
    for c in ob.children_recursive:
        key_hide(c, frame, hidden)
