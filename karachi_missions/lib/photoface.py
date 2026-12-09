"""Photo face: the user's reference picture mapped onto a 3D relief head.

The face is NOT redesigned: the original photo (cap, glasses, beard, skin) is cut out
and projected from the front onto an inflated 3D surface, so it stays identical to the
picture but still turns in 3D, catches light, talks, blinks and emotes.

How the animation keeps the picture intact
  * talking   - the mesh is split along the real mouth line; the chin/beard part drops
                (jaw) and a dark mouth cavity with teeth shows through the gap.
  * blinking  - eyes-closed / half-closed versions of the SAME photo are painted
                (skin from just under the eye + lash line) and cross-faded in the shader.
  * eyes      - the UVs inside the lens openings are nudged so the real irises move.
  * emotions  - small warps of the photo around the mouth corners and the brow/frame.
  * beard     - the long part of the beard sways (shape keys driven by head motion).

The reference photo is personal data: keep it in assets/reference/ (git-ignored).
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

from . import core as C

# ---------------------------------------------------------------- photo landmarks (pixels of the 479x585 photo)
CROP = (140, 90, 328, 516)          # x0, y0, x1, y1 of the region that becomes the head
CX, EYE_Y = 233, 246                # face centre column, eye line
EYES = {'L': (265, 244), 'R': (201, 244)}   # character's left = viewer's right
MOUTH_Y, MOUTH_X0, MOUTH_X1 = 302, 214, 254
NOSE = (233, 276)
S = 0.00182                         # metres per photo pixel (matches the HD head size)
Z_OFF = 0.026                       # eye line height above the head-bone origin
STEP = 2                            # grid spacing in photo pixels

BACK_HAIR = (192, 338)   # photo rows that become hair on the back of the head
RIM_ROWS = (196, 330)    # head rows whose outer rim gets the hair texture
RIM_PX = 0     # 0 = off: any rim change shows on the front edge of the approved face
BACK_SRC = 372           # beard rows used as the hair texture
DEFAULT_REF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'assets', 'reference', 'chacha_ref.jpg')


def to_local(px, py):
    return (px - CX) * S, (EYE_Y - py) * S + Z_OFF


def sm(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def gs(d, s):
    return math.exp(-(d * d) / (2 * s * s))


# ---------------------------------------------------------------- 1. cut-out mask
def _inside_poly(xs, ys, poly):
    im = Image.new('L', (xs.shape[1], xs.shape[0]), 0)
    ImageDraw.Draw(im).polygon(poly, fill=255)
    return np.asarray(im) > 127


def build_mask(img):
    a = np.asarray(img).astype(np.float32)
    H, W = a.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = g - np.maximum(r, b)
    key = np.clip(1 - (green - 4) / 12, 0, 1)             # green background / kurta -> 0
    head = ((xs - CX) / 84.0) ** 2 + ((ys - 214) / 124.0) ** 2 <= 1.0
    beard_poly = [(176, 300), (290, 300), (304, 312), (312, 330), (316, 350), (318, 390), (313, 440), (302, 482), (286, 504),
                  (262, 513), (206, 513), (182, 504), (166, 482), (154, 440), (150, 390), (152, 350), (156, 330), (163, 312)]
    beard = _inside_poly(xs, ys, beard_poly)
    shape = (head | beard).astype(np.float32)
    # the skin/glasses area is kept solid; everything else (cap edge, ears, beard) is colour-keyed
    solid = ((xs - CX) / 70.0) ** 2 + ((ys - 255) / 62.0) ** 2 <= 1.0
    m = np.where(solid, shape, shape * key)
    # drop specks: keep only what survives a small open (erode then dilate)
    im = Image.fromarray((m * 255).astype('uint8'))
    im = im.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(0.8))) / 255.0
    return m


def despill(img):
    """Remove the green cast that the background leaves on the beard edges."""
    a = np.asarray(img).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    a[..., 1] = np.minimum(g, (r + b) / 2 + 10)
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def erosion_distance(inside, n):
    """Chessboard/cross alternating distance (in pixels) from the mask edge, capped at n."""
    d = np.zeros(inside.shape, np.float32)
    cur = inside.copy()
    for k in range(n):
        p = np.pad(cur, 1, constant_values=False)
        if k % 2 == 0:
            nb = p[1:-1, :-2] & p[1:-1, 2:] & p[:-2, 1:-1] & p[2:, 1:-1]
        else:
            nb = (p[1:-1, :-2] & p[1:-1, 2:] & p[:-2, 1:-1] & p[2:, 1:-1] &
                  p[:-2, :-2] & p[:-2, 2:] & p[2:, :-2] & p[2:, 2:])
        cur = cur & nb
        d += cur
    return d


# ---------------------------------------------------------------- 2. textures (open / half / closed eyes)
UP = 4  # texture upscale


def _paint_lids(img, amount):
    """Lower the eyelids on the upscaled crop using the photo's own skin. amount: 0.5 half, 1 closed."""
    a = np.asarray(img).astype(np.float32)
    out = a.copy()
    x0, y0 = CROP[0], CROP[1]
    cover = 0.5 * amount + (0.12 if amount >= 1 else 0.0)   # fraction of the eye height the lid covers
    for side, (ex, ey) in EYES.items():
        cx, cy = (ex - x0) * UP, (ey - y0) * UP
        rx, ry = 13.5 * UP, 6.5 * UP
        X0, X1, Y0, Y1 = int(cx - rx - 3 * UP), int(cx + rx + 3 * UP), int(cy - ry - 3 * UP), int(cy + ry + 3 * UP)
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        dx = (xx - cx) / rx
        half = ry * np.sqrt(np.clip(1 - dx * dx, 0, 1))
        top = cy - half
        edge = top + 2 * half * cover
        # skin above the eye (between eye and frame bar) and below it, per column
        above = a[int(cy - ry - 1.5 * UP), X0:X1][None, :, :]
        below = a[int(cy + ry + 2.5 * UP), X0:X1][None, :, :]
        t = np.clip((yy - (cy - ry)) / (2 * ry), 0, 1)[..., None]
        skin = above * (1 - t) + below * t
        skin *= (1 - 0.06 * t)                                  # a little shading toward the lash line
        # coverage: inside ellipse and above the lid edge, feathered
        fe = 1.4 * UP
        inside = np.clip((half - np.abs(yy - cy)) / fe + 0.5, 0, 1) * np.clip((1 - np.abs(dx)) * rx / fe, 0, 1)
        lid = np.clip((edge - yy) / fe + 0.5, 0, 1)
        cov = np.clip(inside * lid + np.clip((top + 1.5 * UP - yy) / fe, 0, 1) * inside, 0, 1)[..., None]
        reg = out[Y0:Y1, X0:X1]
        reg[:] = reg * (1 - cov) + skin * cov
        # lash line along the lid edge
        lash = np.exp(-((yy - edge) ** 2) / (2 * (0.6 * UP) ** 2)) * np.clip((1 - np.abs(dx)) * 4, 0, 1)
        lash = (lash * 0.8)[..., None]
        reg[:] = reg * (1 - lash) + np.array([52, 36, 30], np.float32) * lash
    im = Image.fromarray(np.clip(out, 0, 255).astype('uint8'))
    return im


def bleed(rgb, alpha, passes=6):
    """Push inside colours outward so edges never show the old background (Workbench ignores alpha)."""
    a = np.asarray(alpha).astype(np.float32)[..., None] / 255.0
    c = np.asarray(rgb).astype(np.float32)
    w = (a > 0.6).astype(np.float32)
    acc, wacc = c * w, w.copy()
    for k in range(passes):
        r = 2 ** k
        ai = Image.fromarray(np.clip(acc / np.maximum(wacc, 1e-6), 0, 255).astype('uint8'))
        blur = np.asarray(ai.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
        wb = np.asarray(Image.fromarray((np.clip(wacc[..., 0], 0, 1) * 255).astype('uint8'))
                        .filter(ImageFilter.GaussianBlur(r))).astype(np.float32)[..., None] / 255.0
        fill = (wacc < 0.5) & (wb > 0.02)
        acc = np.where(fill, blur * 1.0, acc)
        wacc = np.where(fill, 1.0, wacc)
    out = np.where(w > 0, c, acc / np.maximum(wacc, 1e-6))
    return Image.fromarray(np.clip(out, 0, 255).astype('uint8'))


def prepare(ref_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    src = Image.open(ref_path).convert('RGB')
    mask = build_mask(src)
    x0, y0, x1, y1 = CROP
    crop = despill(src).crop(CROP)
    big = crop.resize(((x1 - x0) * UP, (y1 - y0) * UP), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    alpha = Image.fromarray((mask[y0:y1, x0:x1] * 255).astype('uint8')).resize(big.size, Image.BICUBIC)
    big = bleed(big, alpha)
    paths = {}
    for name, amt in (('open', 0), ('half', 0.5), ('closed', 1.0)):
        im = big if amt == 0 else _paint_lids(big, amt)
        rgba = im.copy()
        rgba.putalpha(alpha)
        p = os.path.join(out_dir, f'photoface_{name}.png')
        rgba.save(p)
        paths[name] = p
    # back of the head: same cap, but the face rows replaced by real hair texture taken from the
    # photo's own beard (shifted up), so no second face appears when the head is seen from behind
    b = np.asarray(big).astype(np.float32)
    H = b.shape[0]
    r0, r1, shift = (BACK_HAIR[0] - y0) * UP, (BACK_HAIR[1] - y0) * UP, (BACK_SRC - BACK_HAIR[0]) * UP
    back = b.copy()
    rows = np.arange(H)[:, None, None].astype(np.float32)
    # tile a mirrored band of beard rows so the texture never runs past the photo's bottom edge
    band = b[(BACK_SRC - y0) * UP:(BACK_SRC + 70 - y0) * UP]
    band = np.concatenate([band, band[::-1]], axis=0)
    reps = H // band.shape[0] + 2
    src = np.roll(np.tile(band, (reps, 1, 1))[:H], r0 % band.shape[0], axis=0) * np.array([0.86, 0.86, 0.88])
    # use only the middle of the beard (the photo's edge columns hold background/glasses colours)
    cxu = (CX - x0) * UP
    cols = np.arange(b.shape[1])
    src = src[:, cxu + ((cols - cxu) * 0.45).astype(int)]
    w = np.clip((rows - r0) / (6 * UP), 0, 1) * np.clip((r1 - rows) / (10 * UP), 0, 1)
    cap = b[(130 - y0) * UP:(160 - y0) * UP, cxu - 40 * UP:cxu + 40 * UP].mean(axis=(0, 1))
    wc = np.clip((r0 + 8 * UP - rows) / (6 * UP), 0, 1) * (rows >= r0 - 6 * UP)  # cap reaches a bit lower at the back
    back = back * (1 - w) + src * w
    back = back * (1 - wc) + cap * wc
    bim = Image.fromarray(np.clip(back, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2))
    bim.putalpha(alpha)
    paths['back'] = os.path.join(out_dir, 'photoface_back.png')
    bim.save(paths['back'])
    # soft eye mask (for gaze UV nudging), same UV space
    em = Image.new('L', big.size, 0)
    d = ImageDraw.Draw(em)
    for ex, ey in EYES.values():
        cx, cy = (ex - x0) * UP, (ey - y0) * UP
        d.ellipse((cx - 15 * UP, cy - 9 * UP, cx + 15 * UP, cy + 9 * UP), fill=255)
    em = em.filter(ImageFilter.GaussianBlur(5 * UP))
    paths['eyemask'] = os.path.join(out_dir, 'photoface_eyemask.png')
    em.save(paths['eyemask'])
    return paths, mask


# ---------------------------------------------------------------- 3. relief geometry
def depth_front(px, py):
    head = 0.05 + 0.115 * math.sqrt(max(0.0, 1 - ((px - CX) / 96.0) ** 2 - ((py - 212) / 140.0) ** 2))
    head += 0.032 * gs(math.hypot(px - NOSE[0], (py - NOSE[1]) * 0.8), 9)          # nose
    head += 0.008 * gs(math.hypot(abs(px - CX) - 40, py - 285), 14)                  # cheeks
    beard = (0.04 + 0.07 * (1 - 0.45 * sm(330, 510, py))) * math.sqrt(max(0.0, 1 - ((px - CX) / 95.0) ** 2))
    w = sm(300, 345, py)
    return head * (1 - w) + beard * w


def depth_back(px, py):
    head = 0.06 + 0.12 * math.sqrt(max(0.0, 1 - ((px - CX) / 96.0) ** 2 - ((py - 205) / 130.0) ** 2))
    beard = 0.025
    w = sm(305, 350, py)
    return head * (1 - w) + beard * w


def plane_offset(py):
    """The beard hangs forward, in front of the chest."""
    return -0.15 * sm(310, 445, py)


class PhotoFace:
    """Photo-mapped acting head. Same animation API as HDFace: bake(f0, f1, layers)."""

    CONTROLS = ['open', 'wide', 'round', 'pucker', 'smile', 'frown', 'press', 'fv', 'side', 'cheek',
                'sway_x', 'sway_y', 'blinkL', 'blinkR', 'squint', 'lid_wide', 'lid_angry', 'lid_sad',
                'gaze_x', 'gaze_y', 'browL_raise', 'browR_raise', 'browL_frown', 'browR_frown',
                'browL_sad', 'browR_sad']

    def __init__(self, name, cfg, ref_path=None, gen_dir=None):
        self.name = name
        self.cfg = cfg
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.gen_dir = gen_dir or os.path.join(root_dir, 'assets', 'generated')
        ref = ref_path or cfg.get('photo') or os.environ.get('CHACHA_REF') or DEFAULT_REF
        if not os.path.exists(ref):
            raise FileNotFoundError(f'reference photo not found: {ref} (put it in assets/reference/chacha_ref.jpg)')
        self.paths, self.mask = prepare(ref, self.gen_dir)
        self.root = C.empty(name + '_photoface', (0, 0, 0), coll='Characters')
        self._build_mesh()
        self._build_material()
        self._build_mouth()

    # ---------------------------------------------------------------- mesh
    def _build_mesh(self):
        x0, y0, x1, y1 = CROP
        mask = self.mask
        inside_px = mask > 0.5
        dist = erosion_distance(inside_px, 40)
        RPX = 24.0
        cols = list(range(x0, x1 + 1, STEP))
        rows = list(range(y0, y1 + 1, STEP))
        nx, ny = len(cols), len(rows)
        ins = np.zeros((ny, nx), bool)
        dd = np.zeros((ny, nx), np.float32)
        for j, py in enumerate(rows):
            for i, px in enumerate(cols):
                pyc, pxc = min(py, mask.shape[0] - 1), min(px, mask.shape[1] - 1)
                ins[j, i] = inside_px[pyc, pxc]
                dd[j, i] = dist[pyc, pxc]
        verts, uvs, info = [], [], []   # info: (px, py, front, lower)
        F = -np.ones((ny, nx), int)
        B = -np.ones((ny, nx), int)

        def add(px, py, y, front, lower=False):
            X, Z = to_local(px, py)
            verts.append(Vector((X, y, Z)))
            uvs.append(((px - x0) / (x1 - x0), 1 - (py - y0) / (y1 - y0)))
            info.append((px, py, front, lower))
            return len(verts) - 1

        for j, py in enumerate(rows):
            for i, px in enumerate(cols):
                if not ins[j, i]:
                    continue
                t = min(1.0, dd[j, i] / RPX)
                prof = math.sqrt(max(0.0, t * (2 - t)))
                off = plane_offset(py)
                if dd[j, i] < 0.5:
                    F[j, i] = B[j, i] = add(px, py, off, True)
                else:
                    F[j, i] = add(px, py, off - depth_front(px, py) * prof, True)
                    B[j, i] = add(px, py, off + depth_back(px, py) * prof, False)
        # split the front surface along the mouth line (lower copies for the inner slit vertices)
        mj = (MOUTH_Y - y0) // STEP
        lowdup = {}
        for i, px in enumerate(cols):
            if MOUTH_X0 < px < MOUTH_X1 and F[mj, i] >= 0:
                lowdup[i] = add(px, MOUTH_Y, verts[F[mj, i]].y, True, lower=True)
        faces = []
        back_faces = set()
        for j in range(ny - 1):
            for i in range(nx - 1):
                q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                if not all(ins[a, b] for a, b in q):
                    continue
                fv = [F[a, b] for a, b in q]
                if j == mj:   # cells just below the mouth line use the lower copies
                    fv[0] = lowdup.get(i, fv[0])
                    fv[1] = lowdup.get(i + 1, fv[1])
                # front faces must face -Y (toward the camera)
                faces.append((fv[3], fv[2], fv[1], fv[0]))
                # steep rim around the head sides (ears): only seen from the side, where the
                # front-projected photo would smear -> give it the hair texture instead
                if RIM_ROWS[0] < rows[j] < RIM_ROWS[1] and min(dd[a, b] for a, b in q) < RIM_PX:
                    back_faces.add(len(faces) - 1)
                bv = [B[a, b] for a, b in q]
                faces.append(tuple(bv))
                back_faces.add(len(faces) - 1)
        me = bpy.data.meshes.new(self.name + '_photohead')
        me.from_pydata([tuple(v) for v in verts], [], faces)
        me.update()
        uvl = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                uvl.data[li].uv = uvs[me.loops[li].vertex_index]
        self.back_faces = back_faces
        ob = bpy.data.objects.new(self.name + '_photohead', me)
        C._collection('Characters').objects.link(ob)
        ob.parent = self.root
        self.ob = ob
        self.info = info
        self.base = [v.copy() for v in verts]
        self._shape_keys()

    def _shape_keys(self):
        ob, info, base = self.ob, self.info, self.base
        ob.shape_key_add(name='Basis')
        mx0, mx1 = MOUTH_X0, MOUTH_X1
        mcx = (mx0 + mx1) / 2
        defs = {}

        def key(name, fn):
            defs[name] = fn

        def lower_of(px, py, low):
            return low or py > MOUTH_Y

        # jaw / mouth open: chin + beard drop, fading toward the cheeks
        key('open', lambda px, py, fr, low: (0, 0.006 if lower_of(px, py, low) else 0,
                                             -0.03 * gs(px - mcx, 34) * (1.0 if lower_of(px, py, low) else 0)
                                             * (1 - 0.35 * sm(380, 510, py))))
        mouth_w = lambda px, py: gs(px - mcx, 26) * gs(py - MOUTH_Y, 13)
        key('wide', lambda px, py, fr, low: (0.009 * math.tanh((px - mcx) / 18) * mouth_w(px, py), 0, 0))
        key('round', lambda px, py, fr, low: (-0.008 * math.tanh((px - mcx) / 18) * mouth_w(px, py), -0.006 * mouth_w(px, py),
                                              -0.012 * gs(px - mcx, 20) * (1 if lower_of(px, py, low) else 0) * gs(py - MOUTH_Y, 30)))
        key('pucker', lambda px, py, fr, low: (-0.011 * math.tanh((px - mcx) / 15) * mouth_w(px, py), -0.012 * mouth_w(px, py), 0))
        corner = lambda px, py: gs(abs(px - mcx) - 20, 9) * gs(py - MOUTH_Y, 9)
        cheek = lambda px, py: gs(abs(px - mcx) - 30, 16) * gs(py - 282, 14)
        key('smile', lambda px, py, fr, low: (0.004 * math.copysign(1, px - mcx) * corner(px, py),
                                              -0.003 * cheek(px, py),
                                              0.0095 * corner(px, py) + 0.004 * cheek(px, py)))
        key('frown', lambda px, py, fr, low: (0, 0, -0.008 * corner(px, py)))
        key('press', lambda px, py, fr, low: (0, 0, (0.0025 if lower_of(px, py, low) else -0.002) * mouth_w(px, py)))
        key('fv', lambda px, py, fr, low: (0, -0.004 * mouth_w(px, py) * (1 if lower_of(px, py, low) else 0),
                                           0.004 * mouth_w(px, py) * (1 if lower_of(px, py, low) else 0)))
        key('side', lambda px, py, fr, low: (0.007 * gs(px - mcx, 30) * gs(py - MOUTH_Y, 16),
                                             0, 0.006 * gs(px - mx1, 10) * gs(py - MOUTH_Y, 9)))
        for side, (ex, ey) in EYES.items():
            sx = 1 if ex > CX else -1
            band = lambda px, py, ex=ex: gs(px - ex, 26) * gs(py - 222, 13)
            inner = lambda px, py, ex=ex: gs(px - (ex - sx * 20), 12) * gs(py - 226, 11)
            key(f'brow{side}_raise', lambda px, py, fr, low, band=band: (0, 0, 0.011 * band(px, py)))
            key(f'brow{side}_frown', lambda px, py, fr, low, inner=inner, sx=sx:
                (-sx * 0.004 * inner(px, py), -0.002 * inner(px, py), -0.009 * inner(px, py)))
            key(f'brow{side}_sad', lambda px, py, fr, low, inner=inner:
                (0, 0, 0.008 * inner(px, py)))
        hang = lambda py: sm(350, 512, py) ** 1.5
        key('sway_x', lambda px, py, fr, low: (0.035 * hang(py), 0, 0))
        key('sway_y', lambda px, py, fr, low: (0, 0.03 * hang(py), 0.004 * hang(py)))
        key('cheek', lambda px, py, fr, low: (0, -0.004 * cheek(px, py), 0.003 * cheek(px, py)))
        self._key_defs = defs
        for name, fn in defs.items():
            kb = ob.shape_key_add(name=name, from_mix=False)
            for k, (px, py, fr, low) in enumerate(info):
                dx, dy, dz = fn(px, py, fr, low)
                kb.data[k].co = base[k] + Vector((dx, dy, dz))
            kb.value = 0.0
        self.keys = list(defs)

    # ---------------------------------------------------------------- material + eye patches
    def _build_material(self):
        """Plain image material (works in Workbench and EEVEE)."""
        self.mat = C.mat(self.name + '_photo', '#ffffff', image=self.paths['open'])
        self.ob.data.materials.append(self.mat)
        self.mat_back = C.mat(self.name + '_photo_back', '#ffffff', image=self.paths['back'])
        self.ob.data.materials.append(self.mat_back)
        for poly in self.ob.data.polygons:
            if poly.index in self.back_faces:
                poly.material_index = 1
        self._build_patches()

    PATCH = (176, 226, 292, 264)    # photo box covering both lens openings
    GAZE_PX = (3.2, 2.6)            # iris shift in photo pixels for gaze 1.0

    def _patch_mesh(self, name, image, du=0.0, dv=0.0):
        x0, y0, x1, y1 = CROP
        bx0, by0, bx1, by1 = self.PATCH
        cols = list(range(bx0, bx1 + 1, 1))
        rows = list(range(by0, by1 + 1, 1))
        verts, uvs, info = [], [], []
        for py in rows:
            for px in cols:
                X, Z = to_local(px, py)
                verts.append(Vector((X, plane_offset(py) - depth_front(px, py) - 0.0012, Z)))
                m = 0.0
                for ex, ey in EYES.values():
                    m = max(m, math.exp(-(((px - ex) / 10.0) ** 2 + ((py - ey) / 5.5) ** 2) / 2))
                u = (px - du * m - x0) / (x1 - x0)
                v = 1 - (py - dv * m - y0) / (y1 - y0)
                uvs.append((u, v))
                info.append((px, py, True, False))
        nx = len(cols)
        faces = []
        for j in range(len(rows) - 1):
            for i in range(nx - 1):
                a = j * nx + i
                faces.append((a + nx, a + nx + 1, a + 1, a))
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in verts], [], faces)
        uvl = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            poly.use_smooth = True
            for li in poly.loop_indices:
                uvl.data[li].uv = uvs[me.loops[li].vertex_index]
        me.materials.append(C.mat(name + '_m', '#ffffff', image=image))
        ob = bpy.data.objects.new(name, me)
        C._collection('Characters').objects.link(ob)
        ob.parent = self.root
        # same shape keys as the head so the patch follows every warp
        ob.shape_key_add(name='Basis')
        for k, fn in self._key_defs.items():
            kb = ob.shape_key_add(name=k, from_mix=False)
            for n, (px, py, fr, low) in enumerate(info):
                dx, dy, dz = fn(px, py, fr, low)
                kb.data[n].co = verts[n] + Vector((dx, dy, dz))
            kb.value = 0.0
        return ob

    def _build_patches(self):
        self.patches = {}
        self.patches['half'] = self._patch_mesh(self.name + '_lidhalf', self.paths['half'])
        self.patches['closed'] = self._patch_mesh(self.name + '_lidclosed', self.paths['closed'])
        gx, gy = self.GAZE_PX
        for key, (sx, sy) in {'L': (1, 0), 'R': (-1, 0), 'U': (0, 1), 'UL': (1, 1), 'UR': (-1, 1),
                              'D': (0, -1)}.items():
            # gaze L = toward the character's left (+X, viewer's right): the iris moves right in the image
            self.patches['g' + key] = self._patch_mesh(f'{self.name}_gaze{key}', self.paths['open'],
                                                       du=sx * gx, dv=-sy * gy)
        for ob in self.patches.values():
            ob.hide_render = True

    @staticmethod
    def eye_state(c):
        b = max(c.get('blinkL', 0), c.get('blinkR', 0))
        lid = max(b, 0.5 * c.get('squint', 0), 0.45 * c.get('lid_angry', 0), 0.35 * c.get('lid_sad', 0))
        if c.get('lid_wide', 0) > 0.5 and b < 0.5:
            lid = 0
        if lid >= 0.7:
            return 'closed'
        if lid >= 0.3:
            return 'half'
        gx, gy = c.get('gaze_x', 0), c.get('gaze_y', 0)
        qx = 0 if abs(gx) < 0.4 else (1 if gx > 0 else -1)
        qy = 1 if gy > 0.3 else (-1 if gy < -0.4 else 0)
        key = {(0, 0): None, (1, 0): 'gL', (-1, 0): 'gR', (0, 1): 'gU', (1, 1): 'gUL', (-1, 1): 'gUR',
               (0, -1): 'gD', (1, -1): 'gL', (-1, -1): 'gR'}[(qx, qy)]
        return key

    def _build_mouth(self):
        """Dark mouth cavity + teeth, visible only through the opened mouth slit."""
        X, Z = to_local(MOUTH_X0 + (MOUTH_X1 - MOUTH_X0) / 2, MOUTH_Y)
        yf = -depth_front((MOUTH_X0 + MOUTH_X1) / 2, MOUTH_Y)
        inner = C.mat(self.name + '_mouthin', '#2a0b0b')
        self.mouth_parts = []
        C.sphere(self.name + '_cavity', 0.045, (X, yf + 0.065, Z - 0.012), m=inner, seg=16, rings=8,
                 scale=(1.0, 0.6, 0.75), parent=self.root, coll='Characters', smooth=True)
        teeth = C.mat(self.name + '_teeth', '#e9e3d6')
        C.box(self.name + '_teethup', (0.05, 0.012, 0.008), (X, yf + 0.02, Z - 0.0045), m=teeth,
              parent=self.root, coll='Characters')
        tongue = C.mat(self.name + '_tongue', '#a8484a')
        C.sphere(self.name + '_tongue', 0.022, (X, yf + 0.05, Z - 0.022), m=tongue, seg=12, rings=6,
                 scale=(1.2, 0.8, 0.45), parent=self.root, coll='Characters', smooth=True)

    def objects(self):
        """Every object that shows the photo face (for the flat-colour pass)."""
        return [self.ob] + list(self.patches.values()) + [o for o in self.root.children if o not in self.patches.values() and o != self.ob]

    # ---------------------------------------------------------------- animation
    def bake(self, f0, f1, layers):
        obs = [self.ob] + list(self.patches.values())
        prev = 'unset'
        for f in range(f0, f1 + 1):
            c = {k: 0.0 for k in self.CONTROLS}
            c.update(layers(f))
            vals = {k: c.get(k, 0.0) for k in self.keys}
            vals['cheek'] = max(c['cheek'], 0.6 * c['smile'])
            for ob in obs:
                kbs = ob.data.shape_keys.key_blocks
                for k, v in vals.items():
                    kbs[k].value = v
                    kbs[k].keyframe_insert('value', frame=f)
            st = self.eye_state(c)
            if st != prev:
                for key, ob in self.patches.items():
                    C.key_hide(ob, f, key != st)
                prev = st
