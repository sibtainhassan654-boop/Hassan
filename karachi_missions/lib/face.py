"""High-detail stylised face rig for Chacha Jani (hybrid style: low-poly body
and world, smoother and more detailed face for acting).

Everything is built procedurally in "head units" (head centre at origin,
face looking down -Y, +X = character's left) and scaled by `scale`.

Facial controls (0..1 unless noted), all keyable per frame:
  mouth:  open wide round pucker smile frown press fv side(-1..1)
  cheeks: cheek (smile raise)
  brows:  browL_raise browR_raise browL_frown browR_frown browL_sad browR_sad
  lids:   blinkL blinkR (1 = closed), lid_wide, squint, lid_angry, lid_sad
  eyes:   gaze_x (-1..1, + = character's left), gaze_y (-1..1, + = up)
  beard:  sway_x sway_y (secondary motion, -1..1)
Mouth parts (lips, teeth, tongue, inner mouth), moustache and beard are
generated from ONE parametric function, so every shape key matches.
"""
import math
import os

import bpy
import bmesh
from mathutils import Vector

from . import core as C

# ------------------------------------------------------------------ helpers


def smoothstep(e0, e1, x):
    if e0 == e1:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def g(d, s):
    return math.exp(-(d * d) / (2 * s * s))


def g2(ax, az, bx, bz, s):
    return g(math.hypot(ax - bx, az - bz), s)


def lerp_table(tab, z):
    """piecewise-linear lookup; tab = [(z, value), ...] sorted by descending z"""
    if z >= tab[0][0]:
        return tab[0][1]
    for (z0, v0), (z1, v1) in zip(tab, tab[1:]):
        if z0 >= z >= z1:
            t = (z - z0) / (z1 - z0)
            return v0 + (v1 - v0) * t
    return tab[-1][1]


def pbr(name, color, rough=0.6, sheen=0.0, spec=0.5, image=None, subsurface=0.0):
    m = C.mat(name, color, image=image)
    b = m.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Roughness'].default_value = rough
        if 'Sheen Weight' in b.inputs:
            b.inputs['Sheen Weight'].default_value = sheen
        if 'Specular IOR Level' in b.inputs:
            b.inputs['Specular IOR Level'].default_value = spec
        if subsurface and 'Subsurface Weight' in b.inputs:
            b.inputs['Subsurface Weight'].default_value = subsurface
            b.inputs['Subsurface Radius'].default_value = (0.4, 0.15, 0.08)
            b.inputs['Subsurface Scale'].default_value = 0.02
    return m


def hair_streaks(m, light='#f5f3ef', dark='#aaa59d', scale=22.0, bump=0.35, axis='X'):
    """Add vertical strand streaks (wave texture) to a material: hair/beard look without hair particles."""
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    if not b:
        return m
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = axis
    wv.inputs['Scale'].default_value = scale
    wv.inputs['Distortion'].default_value = 7.0
    wv.inputs['Detail'].default_value = 4.0
    wv.inputs['Detail Scale'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*C.srgb_to_linear(C.hexcol(dark)), 1)
    ramp.color_ramp.elements[1].position = 0.8
    ramp.color_ramp.elements[1].color = (*C.srgb_to_linear(C.hexcol(light)), 1)
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    nt.links.new(wv.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def make_mesh(name, verts, faces, mats=None, face_mats=None, smooth=True, parent=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if mats:
        for m in mats:
            me.materials.append(m)
        if face_mats:
            for p, mi in zip(me.polygons, face_mats):
                p.material_index = mi
    for p in me.polygons:
        p.use_smooth = smooth
    if uvs is not None:
        uvl = me.uv_layers.new(name='UVMap')
        for loop in me.loops:
            uvl.data[loop.index].uv = uvs[loop.vertex_index]
    ob = bpy.data.objects.new(name, me)
    C._collection('Characters').objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def add_keys(ob, keyfuncs):
    """keyfuncs: {name: list_of_positions} (same order as mesh verts)."""
    if ob.data.shape_keys is None:
        ob.shape_key_add(name='Basis', from_mix=False)
    for name, pts in keyfuncs.items():
        k = ob.shape_key_add(name=name, from_mix=False)
        for i, p in enumerate(pts):
            k.data[i].co = p
        k.slider_min = -1.0
        k.slider_max = 1.0


def grid_faces(nu, nv, wrap_u=True):
    faces = []
    cols = nu if wrap_u else nu - 1
    for v in range(nv - 1):
        for u in range(cols):
            a = v * nu + u
            b = v * nu + (u + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    return faces


# ------------------------------------------------------------------ head surface (shared by several parts)

HEAD_SX = 0.93


def head_point(x, y, z):
    """Unit-sphere point -> sculpted head (head units)."""
    X, Y, Z = x * HEAD_SX, y * 0.95, z * 1.08
    front = smoothstep(-0.05, -0.45, Y)
    w = 1 + 0.08 * g(Z + 0.3, 0.33)               # full cheeks
    if Z < -0.55:
        w *= 1 - 0.32 * smoothstep(-0.55, -1.08, Z)  # chin taper
    if Z > 0.55:
        w *= 1 - 0.06 * smoothstep(0.55, 1.08, Z)
    X *= w
    if Y < 0:
        Y *= 0.92
    ax = abs(X)
    Y += 0.075 * front * g2(ax, Z, 0.33, 0.13, 0.13)          # eye sockets
    Y -= 0.04 * front * g(Z - 0.33, 0.07) * g(ax - 0.3, 0.25)  # brow ridge
    Y -= 0.05 * front * g2(ax, Z, 0.47, -0.14, 0.18)          # cheekbones
    Y -= 0.06 * front * g2(X, Z, 0.0, -0.47, 0.24)            # muzzle
    Y -= 0.05 * front * g2(X, Z, 0.0, -0.86, 0.16)            # chin
    Y += 0.03 * g(Z - 0.2, 0.4) * smoothstep(0.1, 0.6, Y)     # flatter back of head
    return Vector((X, Y, Z))


_SIDE_CACHE = []


def head_side_x(y, z):
    """|x| of the head surface (side) at given y, z."""
    if not _SIDE_CACHE:
        for i in range(60):
            th = math.pi * (i + 0.5) / 60
            for j in range(60):
                ph = math.pi * (j + 0.5) / 60
                _SIDE_CACHE.append(head_point(math.sin(th) * math.sin(ph), -math.cos(ph) * math.sin(th) * 1.0,
                                              math.cos(th)))
    best = min(_SIDE_CACHE, key=lambda q: (q.y - y) ** 2 + (q.z - z) ** 2 - 0.0 * q.x)
    near = [q.x for q in _SIDE_CACHE if (q.y - y) ** 2 + (q.z - z) ** 2 < 0.004]
    return max(near) if near else best.x


def face_front_y(x, z):
    """Approximate y of the face surface at (x, z) (front)."""
    zz = z / 1.08
    xx = x / HEAD_SX
    r = 1 - xx * xx - zz * zz
    y = -0.95 * math.sqrt(max(0.02, r)) * 0.92
    return y


# ------------------------------------------------------------------ mouth / moustache / beard parametric model

MOUTH_C = (0.0, -0.885, -0.47)
NEUTRAL = dict(open=0, wide=0, round=0, pucker=0, smile=0, frown=0, press=0, fv=0, side=0, cheek=0,
               sway_x=0, sway_y=0)


def mouth_params(c):
    W, Hu, Hl = 0.205, 0.022, 0.03
    W *= 1 + 0.2 * c['wide'] - 0.38 * c['round'] - 0.5 * c['pucker'] + 0.12 * c['smile'] - 0.04 * c['frown']
    Hu += 0.035 * c['open'] + 0.015 * c['wide'] + 0.055 * c['round'] + 0.02 * c['pucker'] - 0.012 * c['press']
    Hl += 0.2 * c['open'] + 0.05 * c['wide'] + 0.1 * c['round'] + 0.03 * c['pucker'] - 0.017 * c['press'] - 0.02 * c['fv']
    return dict(W=W, Hu=max(0.006, Hu), Hl=max(0.006, Hl),
                cz=0.07 * c['smile'] - 0.075 * c['frown'], cy=0.05 * c['smile'],
                fwd=-0.05 * c['round'] - 0.09 * c['pucker'] + 0.012 * c['press'],
                dx=0.07 * c['side'], tilt=0.05 * c['side'], fv=c['fv'])


def mouth_line(t, P):
    """Point on the lip centre-line at angle t (0 = left corner, pi/2 = top)."""
    s = math.sin(t)
    co = math.cos(t)
    cx = P['W'] * co
    z = (P['Hu'] if s >= 0 else P['Hl']) * s
    corner = abs(co) ** 3
    z += P['cz'] * corner + P['tilt'] * co * corner
    y = MOUTH_C[1] + 1.1 * cx * cx + P['cy'] * corner + P['fwd'] * (1 - corner)
    if s < 0 and P['fv'] > 0:  # lower lip tucks up under the teeth
        z += 0.03 * P['fv'] * (1 - corner)
        y += 0.035 * P['fv'] * (1 - corner)
    return Vector((cx + P['dx'], y, MOUTH_C[2] + z))


NT, NTUBE, NS = 48, 8, 6


def mouth_verts(c):
    P = mouth_params(c)
    verts = []
    centre = Vector((P['dx'], MOUTH_C[1], MOUTH_C[2]))
    line = [mouth_line(2 * math.pi * i / NT, P) for i in range(NT)]
    # lips tube
    for i in range(NT):
        t = 2 * math.pi * i / NT
        p = line[i]
        out = Vector((p.x - centre.x, 0, p.z - centre.z))
        out.y = 0
        if out.length < 1e-6:
            out = Vector((0, 0, 1))
        out.normalize()
        upper = math.sin(t) >= 0
        r = (0.026 if upper else 0.04) * (0.45 + 0.55 * (1 - abs(math.cos(t)) ** 4))
        for k in range(NTUBE):
            a = 2 * math.pi * k / NTUBE
            off = out * math.cos(a) * r + Vector((0, -1, 0)) * math.sin(a) * r * 1.1
            verts.append(p + off)
    # inner mouth (concave dark disc)
    verts_inner = []
    for si in range(NS + 1):
        s = si / NS  # 0 = centre, 1 = lip line
        for i in range(NT):
            p = line[i]
            q = centre + (p - centre) * s
            q.y = p.y + 0.02 + 0.09 * (1 - s * s)
            verts_inner.append(q)
    verts.extend(verts_inner)
    # teeth (upper and lower arcs)
    for top in (True, False):
        for i in range(13):
            t = math.pi * (0.18 + 0.64 * i / 12) * (1 if top else -1)
            p = line[int(round((t % (2 * math.pi)) / (2 * math.pi) * NT)) % NT]
            base = centre + (p - centre) * 0.86
            base.y = p.y + 0.035
            h = 0.06 if top else -0.05
            verts.append(base)
            verts.append(base + Vector((0, 0, -h)))
    # tongue
    for i in range(9):
        t = math.pi * (1.2 + 0.6 * i / 8)
        p = line[int(round(t / (2 * math.pi) * NT)) % NT]
        q = centre + (p - centre) * 0.55
        q.y = p.y + 0.05
        verts.append(q + Vector((0, 0, 0.02)))
        verts.append(q + Vector((0, 0.06, 0.03)))
    return verts


def mouth_faces():
    faces, mats = [], []
    for i in range(NT):
        for k in range(NTUBE):
            a = i * NTUBE + k
            b = i * NTUBE + (k + 1) % NTUBE
            c = ((i + 1) % NT) * NTUBE + (k + 1) % NTUBE
            d = ((i + 1) % NT) * NTUBE + k
            faces.append((a, b, c, d))
            mats.append(0)
    base = NT * NTUBE
    for si in range(NS):
        for i in range(NT):
            a = base + si * NT + i
            b = base + si * NT + (i + 1) % NT
            faces.append((a, b, b + NT, a + NT))
            mats.append(1)
    tb = base + (NS + 1) * NT
    for arc in range(2):
        o = tb + arc * 26
        for i in range(12):
            a = o + 2 * i
            faces.append((a, a + 2, a + 3, a + 1) if arc == 0 else (a, a + 1, a + 3, a + 2))
            mats.append(2)
    to = tb + 52
    for i in range(8):
        a = to + 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
        mats.append(3)
    return faces, mats


def moustache_verts(c):
    P = mouth_params(c)
    verts = []
    nx = 17
    for i in range(nx):
        u = -1 + 2 * i / (nx - 1)
        x = u * 0.30
        # z follows the upper lip
        tt = math.acos(max(-1, min(1, x / max(P['W'], 0.05))))
        p = mouth_line(tt, P)
        edge = smoothstep(0.55, 1.0, abs(u))
        zc = p.z + 0.058 - 0.07 * edge + 0.5 * P['cz'] * edge
        yc = min(p.y, MOUTH_C[1] + 1.1 * x * x) - 0.03 + 0.03 * edge
        h = 0.055 * (1 - 0.45 * edge)
        d = 0.045
        bristle = 0.012 * math.sin(i * 2.7)
        for (dz, dy) in ((h / 2, 0), (h / 2 + 0.005, -d), (-h / 2 + bristle, -d * 0.8), (-h / 2, 0.01)):
            verts.append(Vector((x + P['dx'] * (1 - edge * 0.5), yc + dy, zc + dz)))
    return verts


def moustache_faces():
    faces = []
    for i in range(16):
        for k in range(4):
            a = i * 4 + k
            b = i * 4 + (k + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((3, 2, 1, 0))
    faces.append((64, 65, 66, 67))
    return faces


BEARD_YF = [(0.10, -0.15), (-0.20, -0.52), (-0.45, -0.80), (-0.80, -0.99), (-1.15, -1.1), (-1.6, -1.13),
            (-2.0, -1.09), (-2.3, -0.99), (-2.45, -0.86)]
BEARD_YB = [(0.10, 0.10), (-0.5, 0.05), (-1.0, -0.40), (-1.4, -0.62), (-2.0, -0.70), (-2.45, -0.72)]
BEARD_W = [(0.10, 0.93), (-0.15, 1.0), (-0.45, 1.0), (-0.8, 0.9), (-1.2, 0.74), (-1.6, 0.6), (-2.0, 0.46),
           (-2.3, 0.3), (-2.47, 0.06)]
BNZ, BNA = 30, 40


def beard_verts(c):
    P = mouth_params(c)
    verts = []
    for i in range(BNZ):
        v = i / (BNZ - 1)
        Z0 = 0.10 - 2.57 * (v ** 1.05)
        for j in range(BNA):
            a = 2 * math.pi * j / BNA
            xs, ys = math.sin(a), -math.cos(a)
            # rounded-square cross-section
            sx = math.copysign(abs(xs) ** 0.75, xs)
            Z = Z0
            # jagged bottom clumps
            Z += smoothstep(-1.7, -2.45, Z0) * (0.12 * math.sin(a * 9 + 1.3) + 0.06 * math.sin(a * 23 + 0.4))
            W = lerp_table(BEARD_W, Z0)
            yf, yb = lerp_table(BEARD_YF, Z0), lerp_table(BEARD_YB, Z0)
            ym, hd = (yf + yb) / 2, (yb - yf) / 2
            y = ym + ys * hd
            x = W * sx
            # strand grooves on the front/sides
            groove = (0.032 * math.sin(a * 17 + Z0 * 2.5) + 0.018 * math.sin(a * 41 - Z0 * 4)) * \
                smoothstep(-0.45, -1.0, Z0) * smoothstep(0.3, -0.6, ys)
            x += groove * xs
            y += groove * ys
            # keep the area right under the lower lip clear (beard starts below the lip)
            near_mouth = g(x, 0.22) * g(Z0 + 0.42, 0.12) * smoothstep(0.0, -0.8, ys)
            y += 0.12 * near_mouth
            # jaw follows mouth opening
            jaw_w = smoothstep(-0.3, -0.62, Z0) * g(x, 0.55) * smoothstep(0.2, -0.6, ys)
            jaw_w *= 1 - 0.6 * smoothstep(-1.4, -2.2, Z0)
            Z += -(P['Hl'] - 0.03) * 1.05 * jaw_w
            # smile lifts the cheek beard
            cheek_w = smoothstep(0.1, -0.35, Z0) * smoothstep(-0.9, -0.5, Z0) * smoothstep(0.3, 0.8, abs(x))
            Z += 0.035 * c['smile'] * cheek_w
            # secondary sway of the long part
            hang = smoothstep(-0.9, -2.45, Z0) ** 1.6
            x += 0.22 * c['sway_x'] * hang
            y += 0.15 * c['sway_y'] * hang
            verts.append(Vector((x, y, Z)))
    verts.append(Vector((0, -0.6, -2.5)))
    return verts


def beard_faces():
    faces = grid_faces(BNA, BNZ)
    bot = BNZ * BNA
    last = (BNZ - 1) * BNA
    for j in range(BNA):
        faces.append((last + j, last + (j + 1) % BNA, bot))
    faces.append(tuple(range(BNA))[::-1])
    return faces


# ------------------------------------------------------------------ brows

def brow_verts(side, raise_=0.0, frown=0.0, sad=0.0):
    sx = 1 if side == 'L' else -1
    n = 9
    verts = []
    for i in range(n):
        u = i / (n - 1)          # 0 = inner, 1 = outer
        x = 0.13 + 0.42 * u
        z = 0.405 + 0.045 * math.sin(math.pi * u) - 0.02 * u
        z += 0.11 * raise_ * (0.7 + 0.5 * math.sin(math.pi * u))
        z += -0.13 * frown * (1 - u) ** 1.2 + 0.03 * frown * u
        x += -0.05 * frown * (1 - u)
        z += 0.085 * sad * (1 - u) ** 1.3 - 0.035 * sad * u
        y = face_front_y(x, z) - 0.045
        h = 0.075 * (1 - 0.45 * u) + 0.01 * math.sin(i * 2.3)
        d = 0.05
        for (dz, dy) in ((h / 2, 0.01), (h / 2 + 0.01, -d), (-h / 2, -d), (-h / 2, 0.01)):
            verts.append(Vector((sx * x, y + dy, z + dz)))
    return verts


def brow_faces(n=9, flip=False):
    faces = []
    for i in range(n - 1):
        for k in range(4):
            a = i * 4 + k
            b = i * 4 + (k + 1) % 4
            f = (a, b, b + 4, a + 4)
            faces.append(f[::-1] if flip else f)
    faces.append((3, 2, 1, 0)[::-1] if flip else (3, 2, 1, 0))
    e = (n - 1) * 4
    faces.append((e, e + 1, e + 2, e + 3)[::-1] if flip else (e, e + 1, e + 2, e + 3))
    return faces


# ------------------------------------------------------------------ skin texture

def paint_skin(path, base=(184, 132, 104)):
    from PIL import Image, ImageFilter
    import numpy as np
    W, H = 1024, 512
    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    U, V = np.meshgrid(u, v)
    lon = 2 * np.pi * U
    lat = np.pi * (V - 0.5)
    # bmesh uv sphere: x = cos(lat)cos(lon) , y = cos(lat) sin(lon)?  determined by probe (see HEAD_UV_ROT)
    x = np.cos(lat) * np.cos(lon + HEAD_UV_ROT[0]) * HEAD_UV_ROT[1]
    y = np.cos(lat) * np.sin(lon + HEAD_UV_ROT[0]) * HEAD_UV_ROT[2]
    z = np.sin(lat)
    X, Z = x * HEAD_SX, z * 1.08
    front = np.clip((-y - 0.05) / 0.4, 0, 1)
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[:] = base
    gauss = lambda cx, cz, s: np.exp(-((np.abs(X) - cx) ** 2 + (Z - cz) ** 2) / (2 * s * s))
    blush = gauss(0.47, -0.2, 0.16) * front
    img += blush[..., None] * np.array([18, -14, -12])
    under_eye = gauss(0.33, -0.03, 0.07) * front
    img += under_eye[..., None] * np.array([-26, -24, -14])
    nose_red = np.exp(-(X ** 2 + (Z + 0.12) ** 2) / (2 * 0.1 ** 2)) * front
    img += nose_red[..., None] * np.array([14, -6, -8])
    # forehead wrinkles (age lines)
    for zl, amp in ((0.47, 1.0), (0.55, 0.8), (0.62, 0.6)):
        line = np.exp(-((Z - zl - 0.03 * (X / 0.4) ** 2) ** 2) / (2 * 0.006 ** 2)) * np.clip(1 - np.abs(X) / 0.42, 0, 1)
        img -= (line * front * amp)[..., None] * np.array([34, 34, 28])
    # crow's feet
    for k in range(3):
        cz = 0.16 - 0.05 * k
        line = np.exp(-((Z - cz + 0.25 * (np.abs(X) - 0.55)) ** 2) / (2 * 0.005 ** 2)) * \
            np.exp(-((np.abs(X) - 0.6) ** 2) / (2 * 0.04 ** 2))
        img -= (line * 0.8)[..., None] * np.array([30, 30, 25])
    # stubble shadow where beard/moustache grow
    stub = np.clip((-0.2 - Z) / 0.3, 0, 1) * front
    img += stub[..., None] * np.array([-10, -8, -6])
    rng = np.random.default_rng(3)
    img += rng.normal(0, 3.0, img.shape)
    out = Image.fromarray(np.clip(img, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(0.6))
    out.save(path)
    return path


# lon offset / sign multipliers for the bmesh UV sphere layout (probed in build_head)
HEAD_UV_ROT = [0.0, 1.0, 1.0]


# ------------------------------------------------------------------ the rig

class HDFace:
    CONTROLS = ['open', 'wide', 'round', 'pucker', 'smile', 'frown', 'press', 'fv', 'side', 'cheek',
                'browL_raise', 'browR_raise', 'browL_frown', 'browR_frown', 'browL_sad', 'browR_sad',
                'blinkL', 'blinkR', 'lid_wide', 'squint', 'lid_angry', 'lid_sad', 'gaze_x', 'gaze_y',
                'sway_x', 'sway_y']

    def __init__(self, name, cfg, scale=0.2, gen_dir=None):
        self.name, self.cfg, self.S = name, cfg, scale
        self.root = C.empty(name + '_face', coll='Characters')
        self.root.scale = (scale, scale, scale)
        self.objs = {}
        gen_dir = gen_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'generated')
        os.makedirs(gen_dir, exist_ok=True)
        self.gen_dir = gen_dir
        self._build()
        self.track = {}   # frame -> dict(control -> value)

    # ---------------------------------------------------------- build
    def _build(self):
        cfg = self.cfg
        R = self.root
        skin_col = cfg.get('skin_hd', '#b8846a')
        # head ------------------------------------------------------------
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0, calc_uvs=True)
        # probe the UV layout so the painted texture lines up
        bm.verts.ensure_lookup_table()
        samples = []
        for f in bm.faces:
            for l in f.loops:
                samples.append((l.vert.co.copy(), l[uvl].uv.copy()))
            if len(samples) > 400:
                break
        self._probe_uv(samples)
        for v in bm.verts:
            v.co = head_point(*v.co)
        hole = [v for v in bm.verts if abs(v.co.x) < 0.2 and -0.53 < v.co.z < -0.41 and v.co.y < -0.5]
        bmesh.ops.delete(bm, geom=hole, context='VERTS')
        base_pts = [v.co.copy() for v in bm.verts]
        me = bpy.data.meshes.new(self.name + '_headmesh')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        tex = paint_skin(os.path.join(self.gen_dir, f'{self.name}_skin.png'), C.hexcol(skin_col) and tuple(int(c * 255) for c in C.hexcol(skin_col)))
        skin = pbr(self.name + '_skinhd', skin_col, rough=0.55, image=tex, subsurface=0.15)
        me.materials.append(skin)
        head = bpy.data.objects.new(self.name + '_headhd', me)
        C._collection('Characters').objects.link(head)
        head.parent = R
        self.objs['head'] = head
        # head shape keys: cheeks, jaw, brow region
        keys = {}
        sm, jw, fr, up = [], [], [], []
        for p0 in base_pts:
            p = p0.copy()
            front = smoothstep(-0.1, -0.5, p.y)
            ax = abs(p.x)
            ws = g2(ax, p.z, 0.45, -0.24, 0.2) * front
            sm.append(p + Vector((0.015 * math.copysign(1, p.x) * ws, -0.03 * ws, 0.065 * ws)))
            wj = smoothstep(-0.41, -0.5, p.z) * (1 - 0.6 * smoothstep(-0.8, -1.1, p.z)) * g(p.x, 0.45) * front
            jw.append(p + Vector((0, 0.0, -0.2 * wj)))
            wf = g2(p.x, p.z, 0.0, 0.34, 0.12) * front
            fr.append(p + Vector((0, -0.025 * wf, -0.05 * wf)))
            wu = smoothstep(0.35, 0.6, p.z) * front * g(p.x, 0.5)
            up.append(p + Vector((0, 0, 0.025 * wu)))
        add_keys(head, {'smile': sm, 'jaw': jw, 'frown': fr, 'brow_up': up})

        # nose -------------------------------------------------------------
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=1.0)
        for v in bm.verts:
            x, y, z = v.co
            # z in [-1,1] maps from tip-bottom (-0.25) to bridge (0.17)
            Z = -0.06 + 0.2 * z
            bulb = g(Z + 0.13, 0.08)
            wdt = 0.07 + 0.08 * bulb + 0.05 * smoothstep(-0.12, -0.22, Z)
            dep = 0.06 + 0.2 * smoothstep(0.17, -0.12, Z) - 0.12 * smoothstep(-0.16, -0.25, Z)
            Y = face_front_y(0, Z) + 0.05 - dep * max(0.0, -y) + 0.06 * max(0.0, y)
            v.co = Vector((x * wdt, Y, Z))
        me = bpy.data.meshes.new(self.name + '_nose')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(skin)
        nose = bpy.data.objects.new(self.name + '_nosehd', me)
        C._collection('Characters').objects.link(nose)
        nose.parent = R
        for s in (-1, 1):  # nostril wings
            C.sphere(f'{self.name}_nostril{s}', 0.07, (0.105 * s, -0.95, -0.2), m=skin, seg=10, rings=8,
                     scale=(0.9, 0.8, 0.7), parent=R, coll='Characters', smooth=True)
            C.sphere(f'{self.name}_nhole{s}', 0.03, (0.06 * s, -1.0, -0.235), m=pbr('nostril', '#3a1c14'), seg=8, rings=6,
                     scale=(1.2, 0.6, 0.6), parent=R, coll='Characters', smooth=True)

        # ears -------------------------------------------------------------
        for s in (-1, 1):
            C.sphere(f'{self.name}_earhd{s}', 0.2, (0.92 * s, 0.05, 0.02), rot=(0, 0, -12 * s), m=skin, seg=14, rings=10,
                     scale=(0.35, 0.55, 1.0), parent=R, coll='Characters', smooth=True)
            C.sphere(f'{self.name}_earin{s}', 0.1, (0.98 * s, 0.03, 0.02), m=pbr('earin', '#8e5a44'), seg=10, rings=8,
                     scale=(0.3, 0.6, 1.1), parent=R, coll='Characters', smooth=True)

        # eyes + lids --------------------------------------------------------
        white = pbr('eyewhite', '#f2ede6', rough=0.15, spec=0.8)
        iris = pbr('iris', '#3d2617', rough=0.2)
        pupil = pbr('pupilhd', '#050505', rough=0.1, spec=1.0)
        lidm = pbr(self.name + '_lid', cfg.get('lid_hd', '#b98a70'), rough=0.6, subsurface=0.1)
        self.eyes, self.lids = {}, {}
        for side, s in (('L', 1), ('R', -1)):
            ec = (0.33 * s, -0.64, 0.13)
            piv = C.empty(f'{self.name}_eye{side}', ec, parent=R, coll='Characters')
            C.sphere(f'{self.name}_ball{side}', 0.15, (0, 0, 0), m=white, seg=24, rings=16, parent=piv, coll='Characters', smooth=True)
            C.sphere(f'{self.name}_iris{side}', 0.072, (0, -0.132, 0), m=iris, seg=20, rings=10,
                     scale=(1, 0.32, 1), parent=piv, coll='Characters', smooth=True)
            C.sphere(f'{self.name}_pup{side}', 0.036, (0, -0.153, 0), m=pupil, seg=16, rings=8,
                     scale=(1, 0.3, 1), parent=piv, coll='Characters', smooth=True)
            C.sphere(f'{self.name}_glint{side}', 0.013, (0.026, -0.16, 0.03), m=C.mat('glint', '#ffffff', emission=4.0), seg=8, rings=6, scale=(1, 0.4, 1), parent=piv, coll='Characters')
            self.eyes[side] = piv
            for part in ('up', 'lo'):
                lp = C.empty(f'{self.name}_lid{part}{side}', ec, parent=R, coll='Characters')
                bm = bmesh.new()
                bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.172)
                kill = [v for v in bm.verts if (v.co.z < -0.002 if part == 'up' else v.co.z > 0.002)]
                bmesh.ops.delete(bm, geom=kill, context='VERTS')
                # thicker lid rim
                me = bpy.data.meshes.new(f'{self.name}_lid{part}{side}')
                bm.to_mesh(me)
                bm.free()
                for p in me.polygons:
                    p.use_smooth = True
                me.materials.append(lidm)
                lid = bpy.data.objects.new(me.name, me)
                C._collection('Characters').objects.link(lid)
                lid.parent = lp
                sol = lid.modifiers.new('thick', 'SOLIDIFY')
                sol.thickness = 0.02
                sol.offset = 1.0
                self.lids[(part, side)] = lp

        # brows ----------------------------------------------------------------
        browm = pbr(self.name + '_brow', '#cfc9c1', rough=0.9)
        self.brows = {}
        for side in ('L', 'R'):
            b = make_mesh(f'{self.name}_browhd{side}', brow_verts(side), brow_faces(flip=(side == 'R')), [browm],
                          smooth=False, parent=R)
            add_keys(b, {'raise': brow_verts(side, raise_=1), 'frown': brow_verts(side, frown=1),
                         'sad': brow_verts(side, sad=1)})
            self.brows[side] = b

        # mouth --------------------------------------------------------------------
        lipm = pbr(self.name + '_lips', '#9c5a4c', rough=0.35, subsurface=0.1)
        innm = pbr('mouth_in', '#3a1010', rough=0.7)
        teeth = pbr('teeth', '#f1ece0', rough=0.25)
        tongue = pbr('tongue', '#b54a4a', rough=0.4)
        mf, mm = mouth_faces()
        mouth = make_mesh(self.name + '_mouthhd', mouth_verts(NEUTRAL), mf, [lipm, innm, teeth, tongue], mm,
                          smooth=True, parent=R)
        mkeys = {}
        for k in ('open', 'wide', 'round', 'pucker', 'smile', 'frown', 'press', 'fv'):
            mkeys[k] = mouth_verts(dict(NEUTRAL, **{k: 1}))
        mkeys['side'] = mouth_verts(dict(NEUTRAL, side=1))
        add_keys(mouth, mkeys)
        self.objs['mouth'] = mouth
        # moustache (trimmed, grey)
        mus = pbr(self.name + '_mus', cfg.get('moustache_hd', '#a39d95'), rough=0.9)
        mo = make_mesh(self.name + '_moustachehd', moustache_verts(NEUTRAL), moustache_faces(), [mus], smooth=False, parent=R)
        add_keys(mo, {k: moustache_verts(dict(NEUTRAL, **{k: 1})) for k in mkeys if k != 'side'} |
                 {'side': moustache_verts(dict(NEUTRAL, side=1))})
        self.objs['moustache'] = mo
        # beard
        beardm = hair_streaks(pbr(self.name + '_beardhd', '#eceae6', rough=0.95), scale=26.0)
        bd = make_mesh(self.name + '_beardhd', beard_verts(NEUTRAL), beard_faces(), [beardm], smooth=True, parent=R)
        bkeys = {'open': beard_verts(dict(NEUTRAL, open=1)), 'round': beard_verts(dict(NEUTRAL, round=1)),
                 'wide': beard_verts(dict(NEUTRAL, wide=1)), 'smile': beard_verts(dict(NEUTRAL, smile=1)),
                 'sway_x': beard_verts(dict(NEUTRAL, sway_x=1)), 'sway_y': beard_verts(dict(NEUTRAL, sway_y=1))}
        add_keys(bd, bkeys)
        self.objs['beard'] = bd
        # sideburns / white hair band under the cap
        hair = hair_streaks(pbr(self.name + '_hairhd', '#e4e1dc', rough=0.95), scale=30.0, axis='Z')
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
        for v in bm.verts:
            v.co = head_point(*v.co) * 1.035
        kill = [v for v in bm.verts if not (-0.25 < v.co.z < 0.62 and (v.co.y > -0.42 or abs(v.co.x) > 0.8))]
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        for v in bm.verts:  # jagged lower edge
            if v.co.z < -0.1:
                v.co.z += 0.04 * math.sin(v.co.y * 30)
        me = bpy.data.meshes.new(self.name + '_hair')
        bm.to_mesh(me)
        bm.free()
        me.materials.append(hair)
        hob = bpy.data.objects.new(self.name + '_hairhd', me)
        C._collection('Characters').objects.link(hob)
        hob.parent = R
        hob.modifiers.new('thick', 'SOLIDIFY').thickness = 0.03

        # glasses ---------------------------------------------------------------------
        self._glasses(R)
        # cap -------------------------------------------------------------------------
        self._cap(R)

    def _probe_uv(self, samples):
        # find lon offset/signs: uv.x*2pi + off -> atan2(y, x)
        best = None
        for off in [k * math.pi / 2 for k in range(4)]:
            for sx in (1, -1):
                for sy in (1, -1):
                    err = 0
                    for co, uv in samples[:200]:
                        if abs(co.z) > 0.95:
                            continue
                        lon = 2 * math.pi * uv.x
                        r = math.hypot(co.x, co.y)
                        px = math.cos(lon + off) * r * sx
                        py = math.sin(lon + off) * r * sy
                        err += (px - co.x) ** 2 + (py - co.y) ** 2
                    if best is None or err < best[0]:
                        best = (err, off, sx, sy)
        HEAD_UV_ROT[0], HEAD_UV_ROT[1], HEAD_UV_ROT[2] = best[1], best[2], best[3]

    def _glasses(self, R):
        fm = pbr('frames', '#0a0a0a', rough=0.25, spec=0.9)
        n = 40
        for side, s in (('L', 1), ('R', -1)):
            cx, cz, w, h, rr = 0.335 * s, 0.135, 0.47, 0.31, 0.06
            verts, faces = [], []
            pts = []
            for i in range(n):
                a = 2 * math.pi * i / n
                # rounded rectangle via superellipse
                ca, sa = math.cos(a), math.sin(a)
                px = w / 2 * math.copysign(abs(ca) ** 0.3, ca)
                pz = h / 2 * math.copysign(abs(sa) ** 0.3, sa)
                pts.append((px, pz, sa))
            for px, pz, sa in pts:
                thick = 0.022 + 0.04 * max(0.0, sa) ** 2   # heavy top bar
                x = cx + px
                y = -0.98 + 0.25 * (abs(x) - 0.3) ** 2
                z = cz + pz
                nx, nz = px / (w / 2), pz / (h / 2)
                ln = math.hypot(nx, nz) or 1
                nx, nz = nx / ln, nz / ln
                for (o, dy) in ((0, 0.025), (1, 0.025), (1, -0.025), (0, -0.025)):
                    verts.append((x + nx * thick * o, y + dy, z + nz * thick * o + (0.012 if sa > 0.5 and o else 0)))
            for i in range(n):
                for k in range(4):
                    a = i * 4 + k
                    b = i * 4 + (k + 1) % 4
                    c = ((i + 1) % n) * 4 + (k + 1) % 4
                    d = ((i + 1) % n) * 4 + k
                    faces.append((a, b, c, d) if s > 0 else (d, c, b, a))
            make_mesh(f'{self.name}_frame{side}', verts, faces, [fm], smooth=True, parent=R)
            # temple arm
            # temple arm hugging the side of the head, hooking behind the ear
            pts = [(0.6 * s, -0.93, 0.19)]
            for yy in (-0.7, -0.45, -0.2, 0.0):
                zz = 0.19 - 0.06 * (yy + 0.7)
                pts.append(((head_side_x(yy, zz) + 0.035) * s, yy, zz))
            pts.append(((head_side_x(0.15, 0.0) + 0.06) * s, 0.15, -0.06))
            pts.append(((head_side_x(0.2, -0.15) + 0.02) * s, 0.2, -0.2))
            t = C.wire(f'{self.name}_temple{side}', pts, radius=0.022, m=fm, coll='Characters', res=6)
            t.parent = R
        C.box(f'{self.name}_bridgehd', (0.2, 0.04, 0.045), (0, -0.975, 0.22), m=fm, parent=R, coll='Characters')
        # faint lens glare
        glare = pbr('glare', '#ffffff', rough=0.0)
        for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
            try:
                setattr(glare, attr, val)
            except Exception:
                pass
        b = glare.node_tree.nodes.get('Principled BSDF')
        if b:
            b.inputs['Alpha'].default_value = 0.12
        for s in (-1, 1):
            C.plane(f'{self.name}_lens{s}', 0.44, 0.29, (0.335 * s, -0.985, 0.135), rot=(90, 0, 0), m=glare, parent=R,
                    coll='Characters')

    def _cap(self, R):
        cm = pbr('cap_velvet', '#070606', rough=0.85, sheen=0.12, spec=0.25)
        nu, nv = 48, 14
        verts = []
        for j in range(nv):
            phi = (j / (nv - 1)) * math.pi / 2
            for i in range(nu):
                a = 2 * math.pi * i / nu
                xs, ys = math.sin(a), -math.cos(a)
                rim = 0.5 + 0.08 * (-ys)  # sits high on the forehead, lower at the back
                rx, ry = 0.9, 0.92
                k = math.cos(phi) ** 0.45
                x = rx * k * xs
                y = 0.02 + ry * k * ys
                z = rim + 0.6 * math.sin(phi) ** 1.5 + 0.02 * math.sin(a * 22) * (1 - math.sin(phi))
                verts.append((x, y, z))
        faces = grid_faces(nu, nv)
        top = len(verts)
        verts.append((0, 0.02, 0.5 + 0.62))
        for i in range(nu):
            faces.append(((nv - 1) * nu + i, (nv - 1) * nu + (i + 1) % nu, top))
        make_mesh(self.name + '_caphd', verts, faces, [cm], smooth=True, parent=R)
        # rolled rim band
        bandv = []
        for j in range(4):
            for i in range(nu):
                a = 2 * math.pi * i / nu
                xs, ys = math.sin(a), -math.cos(a)
                rim = 0.5 + 0.08 * (-ys)
                off = (0.035, 0.05, 0.035, 0.0)[j]
                dz = (0.0, 0.04, 0.09, 0.1)[j]
                bandv.append(((0.9 + off) * xs, 0.02 + (0.92 + off) * ys, rim - 0.02 + dz))
        make_mesh(self.name + '_capband', bandv, grid_faces(nu, 4), [pbr('cap_band', '#050404', rough=0.85, sheen=0.1, spec=0.25)],
                  smooth=True, parent=R)

    # ---------------------------------------------------------- animation API
    def set(self, frame, **ctrl):
        d = self.track.setdefault(frame, {})
        d.update(ctrl)

    def bake(self, f0, f1, layers):
        """layers: callable(frame) -> dict(control -> value). Keys every frame."""
        head = self.objs['head']
        mouth = self.objs['mouth']
        mo = self.objs['moustache']
        bd = self.objs['beard']
        for f in range(f0, f1 + 1):
            c = {k: 0.0 for k in self.CONTROLS}
            c.update(layers(f))
            m = {k: c[k] for k in ('open', 'wide', 'round', 'pucker', 'smile', 'frown', 'press', 'fv', 'side')}
            for ob in (mouth, mo):
                for k, val in m.items():
                    kb = ob.data.shape_keys.key_blocks[k]
                    kb.value = val
                    kb.keyframe_insert('value', frame=f)
            for k in ('open', 'round', 'wide', 'smile', 'sway_x', 'sway_y'):
                kb = bd.data.shape_keys.key_blocks[k]
                kb.value = c[k]
                kb.keyframe_insert('value', frame=f)
            hk = head.data.shape_keys.key_blocks
            jaw = (mouth_params(dict(NEUTRAL, **m))['Hl'] - 0.03) / 0.2
            for k, val in (('smile', max(c['smile'], c['cheek'])), ('jaw', jaw),
                           ('frown', max(c['browL_frown'], c['browR_frown'])),
                           ('brow_up', max(c['browL_raise'], c['browR_raise']))):
                hk[k].value = val
                hk[k].keyframe_insert('value', frame=f)
            for side in ('L', 'R'):
                kb = self.brows[side].data.shape_keys.key_blocks
                for k in ('raise', 'frown', 'sad'):
                    kb[k].value = c[f'brow{side}_{k}']
                    kb[k].keyframe_insert('value', frame=f)
                # lids
                blink = c[f'blink{side}']
                sx = 1 if side == 'L' else -1
                up_open = -12 - 30 * c['lid_wide'] + 16 * c['lid_angry'] + 12 * c['squint'] + 8 * c['lid_sad']
                up_closed = 14
                a_up = up_open + (up_closed - up_open) * blink
                tilt = (22 * c['lid_angry'] - 16 * c['lid_sad']) * sx
                lo_open = 28 + 12 * c['lid_wide'] - 18 * c['squint'] - 6 * c['lid_angry']
                a_lo = lo_open + (14 - lo_open) * blink
                lu = self.lids[('up', side)]
                ll = self.lids[('lo', side)]
                lu.rotation_euler = (math.radians(a_up), math.radians(tilt), 0)
                lu.keyframe_insert('rotation_euler', frame=f)
                ll.rotation_euler = (math.radians(a_lo), 0, 0)
                ll.keyframe_insert('rotation_euler', frame=f)
                e = self.eyes[side]
                e.rotation_euler = (math.radians(-22 * c['gaze_y']), 0, math.radians(28 * c['gaze_x']))
                e.keyframe_insert('rotation_euler', frame=f)


# ------------------------------------------------------------------ expression presets & visemes

EXPRESSIONS = {
    'neutral': {},
    'smile': dict(smile=1.0, wide=0.25, cheek=1.0, squint=0.55, browL_raise=0.25, browR_raise=0.25),
    'grin': dict(smile=1.0, wide=0.6, open=0.25, cheek=1.0, squint=0.7, browL_raise=0.4, browR_raise=0.4),
    'angry': dict(frown=1.0, press=0.25, open=0.12, wide=0.35, browL_frown=1.0, browR_frown=1.0, lid_angry=1.0, squint=0.35),
    'confused': dict(side=1.0, frown=0.45, pucker=0.25, browL_raise=1.2, browR_frown=1.0, lid_wide=0.3, squint=0.0, gaze_y=0.4, gaze_x=0.45),
    'surprised': dict(round=0.6, open=0.35, browL_raise=1.0, browR_raise=1.0, lid_wide=1.0),
    'sad': dict(frown=0.7, browL_sad=1.0, browR_sad=1.0, lid_sad=1.0, gaze_y=-0.3),
    'smug': dict(smile=0.6, side=-0.5, cheek=0.5, squint=0.5, browR_raise=0.7),
}

VISEMES = {
    'A': dict(open=0.85, wide=0.15),
    'E': dict(open=0.35, wide=0.75),
    'I': dict(open=0.18, wide=0.95, smile=0.15),
    'O': dict(open=0.3, round=0.95),
    'U': dict(pucker=1.0, open=0.08),
    'MBP': dict(press=1.0),
    'FV': dict(fv=1.0, open=0.1),
    'C': dict(open=0.28, wide=0.3),
    'L': dict(open=0.4, wide=0.2),
    'rest': {},
}
PH_MAP = {
    'a': 'A', 'A': 'A', '@': 'E', 'V': 'A', '&': 'A',
    'e': 'E', 'E': 'E', 'i': 'I', 'I': 'I', 'y': 'I',
    'o': 'O', 'O': 'O', 'u': 'U', 'U': 'U', 'w': 'U',
    'm': 'MBP', 'b': 'MBP', 'p': 'MBP',
    'f': 'FV', 'v': 'FV',
    'l': 'L', 'r': 'C', 'n': 'C', 'd': 'C', 't': 'C', 's': 'C', 'z': 'C', 'S': 'C', 'Z': 'C', 'k': 'C', 'g': 'C',
    'h': 'C', 'j': 'I', 'c': 'C', 'q': 'C', 'x': 'C', 'N': 'C', 'T': 'C', 'D': 'C', 'R': 'C', 'J': 'C',
}
VOWELS = set('aAeEiIoOuUV@&y')


def phoneme_track(phon, env, start, fps=30, thresh=0.07):
    """Spread espeak phonemes over the voiced part of the audio envelope.
    Returns list of (frame, viseme, strength)."""
    toks = []
    i = 0
    phon = phon.replace("'", '').replace(',', '').replace('_', ' ')
    while i < len(phon):
        ch = phon[i]
        if ch in ' .!?':
            toks.append(('rest', 0.8))
        elif ch == ':':
            if toks:
                toks[-1] = (toks[-1][0], toks[-1][1] + 1.0)
        elif ch in PH_MAP:
            toks.append((PH_MAP[ch], 1.6 if ch in VOWELS else 0.9))
        i += 1
    voiced = [k for k, e in enumerate(env) if e > thresh]
    if not voiced or not toks:
        return []
    a, b = voiced[0], voiced[-1] + 1
    total = sum(w for _, w in toks)
    out = []
    t = a
    for vis, w in toks:
        dur = (b - a) * w / total
        mid = t + dur / 2
        k = int(min(len(env) - 1, max(0, mid)))
        out.append((start + t, start + t + dur, vis, 0.55 + 0.6 * env[k]))
        t += dur
    return out
