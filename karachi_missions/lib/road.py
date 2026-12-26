"""Realistic-looking Karachi main road (Shahrah-e-Faisal style) for 'normal' animated videos.

Layout (metres). The road runs along -Y, away from the camera:
  x  -5.5 .. 5.5   our carriageway (3 lanes)
  x  -9.0 .. -5.5  median: yellow/black kerbs, dry grass, trees, double-arm street lights
  x -20.5 .. -9.0  opposite carriageway
  x   5.5 .. 8.5   footpath, railing
  x  ~15           elevated BRT track on pillars, with a station
  far left         glass towers in the haze
Rendered with EEVEE (sun + sky + haze).
"""
import math
import os
import random

import bpy
from PIL import Image, ImageDraw, ImageFilter

from . import core as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(ROOT, 'assets', 'generated')
Y0, Y1 = 30.0, -420.0
COLL = 'Road'
CLEAR = (-12.0, 10.0)   # median kept free of trees here (where the actors stand)


# ---------------------------------------------------------------- materials
_PBR = {}


def pbr(name, color, rough=0.8, metal=0.0, image=None, noise=0.0, scale=4.0, emission=0.0, alpha=None):
    """Principled material; noise>0 adds subtle procedural colour variation (dirt, wear)."""
    if name in _PBR:
        return _PBR[name]
    lin = C.srgb_to_linear(C.hexcol(color) if isinstance(color, str) else color)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*lin, 1)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emission:
        b.inputs['Emission Color'].default_value = (*lin, 1)
        b.inputs['Emission Strength'].default_value = emission
    if image:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(image, check_existing=True)
        tex.interpolation = 'Linear'
        nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    elif noise:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 8
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        dark = [max(0, c * (1 - noise)) for c in lin]
        light = [min(1, c * (1 + noise * 0.6)) for c in lin]
        ramp.color_ramp.elements[0].color = (*dark, 1)
        ramp.color_ramp.elements[1].color = (*light, 1)
        nt.links.new(n.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
    _PBR[name] = m
    return m


def box_uv(ob):
    """Planar UVs per face: each side shows the whole texture once (facade grids)."""
    me = ob.data
    uvl = me.uv_layers.new(name='UVMap')
    vs = me.vertices
    xs = [v.co.x for v in vs]; ys = [v.co.y for v in vs]; zs = [v.co.z for v in vs]
    rx, ry, rz = (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))
    nz = lambda c, r: (c - r[0]) / max(1e-6, r[1] - r[0])
    for p in me.polygons:
        n = p.normal
        for li in p.loop_indices:
            co = vs[me.loops[li].vertex_index].co
            if abs(n.z) > 0.5:
                uv = (0.02, 0.02)          # roof: a flat facade colour
            elif abs(n.x) > abs(n.y):
                uv = (nz(co.y, ry), nz(co.z, rz))
            else:
                uv = (nz(co.x, rx), nz(co.z, rz))
            uvl.data[li].uv = uv


def merge(objs, name, parent=None, coll=COLL):
    """Merge many static meshes into one object (multi-material). Hugely speeds up EEVEE.
    With parent: objects must be direct children of it (their local matrices are kept)."""
    import bmesh
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for ob in objs:
        if ob.type != 'MESH':
            continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))   # modifiers (bevels) applied
        mat = parent.matrix_world.inverted() @ ob.matrix_world if parent else ob.matrix_world
        me.transform(mat)
        remap = []
        for m in me.materials:
            if m not in mats:
                mats.append(m)
            remap.append(mats.index(m))
        n0 = len(bm.faces)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]:
            f.material_index = remap[f.material_index] if remap else 0
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    ob = bpy.data.objects.new(name, out)
    C._collection(coll).objects.link(ob)
    if parent:
        ob.parent = parent
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    return ob


def merge_collection(coll=COLL):
    """Merge every static mesh of a collection into one object per material."""
    groups = {}
    for ob in list(C._collection(coll).objects):
        if ob.type == 'MESH' and ob.parent is None and not ob.animation_data:
            key = ob.data.materials[0].name if ob.data.materials else ''
            groups.setdefault(key, []).append(ob)
    for key, obs in groups.items():
        if len(obs) > 1:
            merge(obs, f'static_{key}', coll=coll)


def bevel(ob, width=0.03, seg=2):
    mod = ob.modifiers.new('bevel', 'BEVEL')
    mod.width = width
    mod.segments = seg
    mod.limit_method = 'ANGLE'
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


# ---------------------------------------------------------------- textures (PIL)
def _tower_tex(seed, tint):
    p = os.path.join(GEN, f'tower_{seed}.png')
    if os.path.exists(p):
        return p
    os.makedirs(GEN, exist_ok=True)
    rnd = random.Random(seed)
    W, H = 256, 1024
    im = Image.new('RGB', (W, H), tint)
    d = ImageDraw.Draw(im)
    cols, rows = 8, 40
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * W // cols, r * H // rows
            g = rnd.randint(-18, 18)
            col = tuple(max(0, min(255, v + g)) for v in tint)
            d.rectangle((x0 + 2, y0 + 3, x0 + W // cols - 2, y0 + H // rows - 2), fill=col)
        d.line((0, r * H // rows, W, r * H // rows), fill=(200, 204, 206), width=3)  # floor slabs
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(p)
    return p


def _station_sign():
    p = os.path.join(GEN, 'brt_sign.png')
    if os.path.exists(p):
        return p
    im = Image.new('RGB', (512, 96), (22, 120, 60))
    d = ImageDraw.Draw(im)
    try:
        from PIL import ImageFont
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf', 44)
    except Exception:
        f = None
    d.text((20, 18), 'GREEN LINE  BRT', font=f, fill=(255, 255, 255))
    im.save(p)
    return p


# ---------------------------------------------------------------- pieces
def ground():
    L = Y0 - Y1
    cy = (Y0 + Y1) / 2
    asphalt = pbr('asphalt', '#4d4a46', rough=0.9, noise=0.25, scale=0.6)
    dirt = pbr('dry_ground', '#a89a7a', rough=1.0, noise=0.35, scale=0.3)
    pave = pbr('footpath', '#9e978b', rough=0.95, noise=0.2, scale=1.5)
    C.box('road_main', (11.0, L, 0.1), (0, cy, -0.05), m=asphalt, coll=COLL)
    C.box('road_opp', (11.5, L, 0.1), (-14.75, cy, -0.05), m=asphalt, coll=COLL)
    C.box('median', (3.5, L, 0.25), (-7.25, cy, 0.05), m=dirt, coll=COLL)
    C.box('footpath_r', (3.0, L, 0.22), (7.0, cy, 0.06), m=pave, coll=COLL)
    C.box('land_r', (40, L, 0.1), (28.5, cy, 0.0), m=dirt, coll=COLL)
    C.box('land_l', (200, L, 0.1), (-120.5, cy, 0.0), m=dirt, coll=COLL)
    C.box('footpath_l', (3.0, L, 0.22), (-22.0, cy, 0.06), m=pave, coll=COLL)
    # lane markings
    white = pbr('paint_white', '#e9e6de', rough=0.6)
    yellow = pbr('paint_yellow', '#e2b627', rough=0.6)
    for x in (-1.85, 1.85, -16.6, -12.9):
        y = Y0
        while y > Y1:
            C.box(f'dash_{x}_{int(y)}', (0.14, 3.0, 0.012), (x, y - 1.5, 0.006), m=white, coll=COLL)
            y -= 9.0
    for x in (-5.3, 5.3, -9.25, -20.3):
        C.box(f'edge_{x}', (0.15, L, 0.012), (x, cy, 0.006), m=yellow if x in (-5.3, -9.25) else white, coll=COLL)


def kerbs():
    """Alternating yellow/black kerb stones along both median edges (Karachi classic)."""
    yel = pbr('kerb_yellow', '#e4bb2a', rough=0.7, noise=0.15, scale=3)
    blk = pbr('kerb_black', '#1c1c1c', rough=0.7)
    for x in (-5.45, -9.05, 5.55):
        y, k = Y0, 0
        while y > max(Y1, -220):
            C.box(f'kerb_{x}_{k}', (0.22, 0.98, 0.3), (x, y - 0.5, 0.15), m=yel if k % 2 == 0 else blk, coll=COLL)
            y -= 1.0
            k += 1


def conifer(name, x, y, h, rnd):
    trunk = pbr('trunk', '#4a3a2c', rough=1)
    leaf = pbr('pine', '#2f4a2a', rough=0.9, noise=0.3, scale=6)
    C.cyl(name + '_t', 0.18, h * 0.5, (x, y, h * 0.25), m=trunk, verts=6, coll=COLL)
    for i in range(4):
        z = h * (0.35 + 0.17 * i)
        r = h * (0.28 - 0.055 * i)
        ob = C.cyl(f'{name}_c{i}', r, h * 0.3, (x + rnd.uniform(-0.2, 0.2), y, z), m=leaf, r2=r * 0.25, verts=9, coll=COLL)
        ob.rotation_euler.z = rnd.uniform(0, 3)


def leafy(name, x, y, h, rnd):
    trunk = pbr('trunk', '#4a3a2c', rough=1)
    leaf = pbr('leaf', '#3f5a2c', rough=0.9, noise=0.35, scale=5)
    C.cyl(name + '_t', 0.16, h * 0.55, (x, y, h * 0.27), m=trunk, verts=6, coll=COLL)
    for i in range(5):
        r = h * rnd.uniform(0.16, 0.24)
        C.sphere(f'{name}_l{i}', r, (x + rnd.uniform(-1, 1) * h * 0.15, y + rnd.uniform(-1, 1) * h * 0.15,
                                     h * rnd.uniform(0.62, 0.85)), m=leaf, seg=8, rings=6, smooth=True,
                 scale=(1, 1, 0.8), coll=COLL)


def trees(seed=4):
    rnd = random.Random(seed)
    y, i = Y0 - 4, 0
    while y > -260:
        kind = conifer if rnd.random() < 0.5 else leafy
        if not (CLEAR[0] < y < CLEAR[1]):
            kind(f'mtree{i}', -7.25 + rnd.uniform(-0.6, 0.6), y, rnd.uniform(6, 10), rnd)
        y -= rnd.uniform(9, 16)
        i += 1
    y = Y0
    while y > -300:   # far side of the opposite road
        kind = conifer if rnd.random() < 0.6 else leafy
        kind(f'ltree{i}', -24 - rnd.uniform(0, 8), y, rnd.uniform(7, 12), rnd)
        y -= rnd.uniform(6, 12)
        i += 1


def street_lights():
    metal = pbr('pole_metal', '#7c8288', rough=0.45, metal=0.7)
    lamp = pbr('lamp_head', '#d9dde0', rough=0.3)
    y, i = Y0 - 10, 0
    while y > -330:
        x = -7.25
        C.cyl(f'pole{i}', 0.11, 10.0, (x, y, 5.0), m=metal, verts=8, r2=0.07, coll=COLL)
        for s in (-1, 1):
            arm = C.cyl(f'arm{i}{s}', 0.05, 2.6, (x + s * 1.2, y, 9.85), rot=(0, 90 - s * 8, 0), m=metal, verts=6, coll=COLL)
            C.box(f'lamp{i}{s}', (0.7, 0.28, 0.12), (x + s * 2.4, y, 10.05), m=lamp, coll=COLL)
        y -= 32
        i += 1
    # right side lights along the footpath
    y = Y0 - 26
    while y > -330:
        C.cyl(f'rpole{i}', 0.1, 9.0, (8.0, y, 4.5), m=metal, verts=8, r2=0.07, coll=COLL)
        C.cyl(f'rarm{i}', 0.05, 2.2, (7.0, y, 8.9), rot=(0, 90, 0), m=metal, verts=6, coll=COLL)
        C.box(f'rlamp{i}', (0.7, 0.28, 0.12), (6.0, y, 9.0), m=lamp, coll=COLL)
        y -= 32
        i += 1


def railing():
    rail = pbr('railing', '#2b2e31', rough=0.5, metal=0.6)
    cy = (Y0 + Y1) / 2
    C.box('rail_top', (0.06, Y0 - Y1, 0.06), (8.6, cy, 1.1), m=rail, coll=COLL)
    C.box('rail_mid', (0.04, Y0 - Y1, 0.04), (8.6, cy, 0.6), m=rail, coll=COLL)
    y = Y0
    while y > -250:
        C.box(f'rail_p{int(y)}', (0.05, 0.05, 1.1), (8.6, y, 0.55), m=rail, coll=COLL)
        y -= 2.5


def brt():
    """Elevated bus track on pillars, with a station (red roof) further down the road."""
    conc = pbr('concrete', '#b9b4aa', rough=0.9, noise=0.2, scale=2)
    red = pbr('station_red', '#c8343a', rough=0.5)
    glass = pbr('station_glass', '#556670', rough=0.15, metal=0.3)
    X, Z = 15.0, 7.0
    cy = (Y0 + Y1) / 2
    C.box('brt_deck', (8.5, Y0 - Y1, 0.9), (X, cy, Z), m=conc, coll=COLL)
    C.box('brt_parapetL', (0.3, Y0 - Y1, 1.0), (X - 4.1, cy, Z + 0.9), m=conc, coll=COLL)
    C.box('brt_parapetR', (0.3, Y0 - Y1, 1.0), (X + 4.1, cy, Z + 0.9), m=conc, coll=COLL)
    y = Y0
    while y > Y1:
        C.box(f'brt_pier{int(y)}', (1.6, 1.6, Z), (X, y, Z / 2), m=conc, coll=COLL)
        C.box(f'brt_cap{int(y)}', (7.0, 1.8, 0.8), (X, y, Z - 0.5), m=conc, coll=COLL)
        y -= 28
    # station: platform, glass walls and a long curved red roof
    sy, sl = -70.0, 70.0
    C.box('st_glassL', (0.1, sl, 2.6), (X - 3.8, sy, Z + 1.8), m=glass, coll=COLL)
    for k in range(12):   # curved roof built from slats
        a = math.radians(-70 + k * 140 / 11)
        r = 5.0
        C.box(f'st_roof{k}', (1.4, sl, 0.12), (X + r * math.sin(a), sy, Z + 3.0 + r * math.cos(a) * 0.55),
              rot=(0, math.degrees(a) * 0.9, 0), m=red, coll=COLL)
    C.plane('st_sign', 6, 1.1, (X - 4.3, sy + 30, Z + 3.2), rot=(90, 0, -90),
            m=pbr('brt_sign', '#ffffff', image=_station_sign(), rough=0.6), coll=COLL)


def towers(seed=9):
    rnd = random.Random(seed)
    spots = [(-48, -170, 95, 22), (-30, -230, 70, 18), (-70, -260, 120, 26), (-40, -330, 85, 24),
             (-95, -190, 60, 30), (40, -300, 55, 22), (-20, -380, 110, 28), (60, -380, 80, 30)]
    for i, (x, y, h, w) in enumerate(spots):
        tint = rnd.choice([(118, 138, 152), (140, 150, 156), (104, 124, 140), (150, 156, 150)])
        m = pbr(f'tower{i}', '#ffffff', rough=0.25, metal=0.2, image=_tower_tex(i, tint))
        ob = C.box(f'tower{i}', (w, w * 0.8, h), (x, y, h / 2), m=m, coll=COLL, uv=True)
        box_uv(ob)
    # low mid-rise blocks along the left skyline
    for i in range(14):
        h = rnd.uniform(10, 28)
        C.box(f'block{i}', (rnd.uniform(12, 25), 14, h), (-35 - rnd.uniform(0, 40), -60 - i * 22, h / 2),
              m=pbr(f'block{i % 4}', rnd.choice(['#d8d2c4', '#c9c1b0', '#e2dcd0', '#b9b2a4']), rough=0.9, noise=0.15),
              coll=COLL)


def hatchback(name, loc, heading=0.0, color='#f2f2ef', plate=True):
    """Small white 1990s-style hatchback (generic), front faces -Y, ~3.5 m long."""
    root = C.empty(name, loc, (0, 0, heading), coll='Vehicles')
    paint = pbr(f'paint_{color}', color, rough=0.25, metal=0.0)
    glass = pbr('car_glass', '#1d2328', rough=0.05, metal=0.4)
    rubber = pbr('rubber', '#141414', rough=0.9)
    trim = pbr('car_trim', '#222222', rough=0.6)
    bevel(C.box(name + '_body', (1.45, 3.45, 0.62), (0, 0, 0.58), m=paint, parent=root, coll='Vehicles'), 0.08, 3)
    bevel(C.box(name + '_cab', (1.36, 2.0, 0.6), (0, 0.35, 1.15), m=paint, taper=(0.9, 0.78), parent=root, coll='Vehicles'), 0.07, 3)
    C.box(name + '_ws', (1.2, 0.05, 0.5), (0, -0.55, 1.15), rot=(-35, 0, 0), m=glass, parent=root, coll='Vehicles')
    C.box(name + '_rw', (1.15, 0.05, 0.45), (0, 1.27, 1.15), rot=(25, 0, 0), m=glass, parent=root, coll='Vehicles')
    for s in (-1, 1):
        C.box(f'{name}_sw{s}', (0.04, 1.55, 0.42), (s * 0.655, 0.35, 1.17), m=glass, parent=root, coll='Vehicles')
        C.box(f'{name}_hl{s}', (0.36, 0.06, 0.16), (s * 0.5, -1.73, 0.72), m=pbr('headlamp', '#f4f2e6', rough=0.1, emission=0.3), parent=root, coll='Vehicles')
        C.box(f'{name}_tl{s}', (0.22, 0.06, 0.26), (s * 0.56, 1.73, 0.78), m=pbr('taillamp', '#b11a1a', rough=0.2, emission=0.4), parent=root, coll='Vehicles')
        C.box(f'{name}_mirror{s}', (0.16, 0.06, 0.1), (s * 0.78, -0.42, 0.98), m=paint, parent=root, coll='Vehicles')
    C.box(name + '_bumpF', (1.46, 0.14, 0.2), (0, -1.75, 0.38), m=trim, parent=root, coll='Vehicles')
    C.box(name + '_bumpR', (1.46, 0.14, 0.2), (0, 1.75, 0.38), m=trim, parent=root, coll='Vehicles')
    C.box(name + '_grille', (0.6, 0.05, 0.1), (0, -1.74, 0.6), m=trim, parent=root, coll='Vehicles')
    if plate:
        C.box(name + '_plateR', (0.42, 0.03, 0.12), (0, 1.79, 0.55), m=pbr('plate', '#f2f2f2', rough=0.4), parent=root, coll='Vehicles')
    wheels = []
    for i, (wx, wy) in enumerate(((0.66, -1.1), (-0.66, -1.1), (0.66, 1.1), (-0.66, 1.1))):
        piv = C.empty(f'{name}_w{i}', (wx, wy, 0.29), parent=root, coll='Vehicles')
        t = C.cyl(f'{name}_tyre{i}', 0.29, 0.18, (0, 0, 0), rot=(0, 90, 0), m=rubber, verts=16, parent=piv, coll='Vehicles')
        for p in t.data.polygons:
            p.use_smooth = True
        C.cyl(f'{name}_rim{i}', 0.17, 0.19, (0, 0, 0), rot=(0, 90, 0), m=pbr('rim', '#b9bec2', rough=0.3, metal=0.8), verts=12, parent=piv, coll='Vehicles')
        wheels.append(piv)
    for piv in wheels:
        merge(list(piv.children), piv.name + '_wheel', parent=piv, coll='Vehicles')
    merge([o for o in root.children if o.type == 'MESH'], name + '_shell', parent=root, coll='Vehicles')
    return {'root': root, 'wheels': wheels, 'radius': 0.29}


def lighting(scene):
    scene.render.engine = 'BLENDER_EEVEE'
    ee = scene.eevee
    ee.taa_render_samples = 24
    for attr, val in (('use_shadows', True), ('shadow_ray_count', 1), ('shadow_step_count', 4),
                      ('volumetric_tile_size', '16'), ('volumetric_samples', 24), ('volumetric_end', 600.0),
                      ('use_gtao', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.9
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 5.0
    sun.data.angle = math.radians(1.5)
    sun.data.color = (1.0, 0.95, 0.86)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-150))   # afternoon sun from behind-left
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new('sky')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sky_type = 'NISHITA'
        sky.sun_elevation = math.radians(38)
        sky.sun_rotation = math.radians(150)
        sky.air_density = 2.0
        sky.dust_density = 4.0
    except Exception:
        pass
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.3
    # (haze is added in post from the mist pass: a world volume in EEVEE blocks the sky light)
    return sun


def build(seed=4):
    ground()
    kerbs()
    trees(seed)
    street_lights()
    railing()
    brt()
    towers()
    merge_collection(COLL)
