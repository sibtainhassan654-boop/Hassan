"""Reusable Karachi street: road, broken sidewalks, multi-storey buildings with
Urdu shop signs, shutters with wall-chalking, balconies, laundry, water tanks,
electric poles with tangled wires, potholes, trash and narrow galiyan.

Street runs along the Y axis, road x in [-4, 4], sidewalks to +-6.5,
building facades at x = +-6.5.  `build_street` is seeded, so each episode
can get a different but repeatable neighbourhood.
"""
import math
import random
from . import core as C
from . import props as P
from . import textures as T

SHOPS = {
    'chai': ('استاد چائے ہوٹل', 'USTAAD CHAI HOTEL', '#b01818'),
    'biryani': ('کراچی بریانی ہاؤس', 'KARACHI BIRYANI HOUSE', '#1d6e2f'),
    'tailor': ('جانی ٹیلرز', 'JANI TAILORS', '#1b3f8f'),
    'mobile': ('موبائل لوڈ و ریپئرنگ', 'MOBILE LOAD & REPAIR', '#c98a00'),
    'general': ('مدینہ جنرل اسٹور', 'MADINA GENERAL STORE', '#7a1f6e'),
    'nihari': ('دہلی نہاری ہاؤس', 'DEHLI NIHARI HOUSE', '#c2410c'),
    'paan': ('نیو پان شاپ', 'NEW PAAN SHOP', '#0f766e'),
    'hardware': ('الحمد ہارڈویئر', 'AL-HAMD HARDWARE', '#374151'),
    'bunkebab': ('برنس روڈ بن کباب', 'BURNS ROAD BUN KEBAB', '#b91c1c'),
    'juice': ('تازہ جوس سینٹر', 'TAZA JUICE CENTRE', '#ea580c'),
    'pharmacy': ('شفا میڈیکل اسٹور', 'SHIFA MEDICAL STORE', '#15803d'),
    'bakery': ('نیو کراچی بیکری', 'NEW KARACHI BAKERY', '#9a3412'),
    'sweets': ('مٹھائی والا', 'MITHAI WALA SWEETS', '#be185d'),
    'tikka': ('بندو خان تکہ', 'BUNDU KHAN TIKKA', '#7c2d12'),
}
CHALK = ['یہاں کچرا پھینکنا منع ہے', 'گاڑی یہاں پارک نہ کریں', 'عامل بابا  ہر مسئلے کا حل', 'ٹیوشن سینٹر', '', '']
WALLS = ['#d9c7a1', '#b9d0c4', '#e0b8a0', '#c9c3d8', '#e8e0c8', '#a8b8c8', '#d8a8a8', '#cfd6a3', '#e3c4d6', '#bfb39b']
FACADE_X = 6.5


class Street:
    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.info = {}
        self.textures = {}

    # facade coordinates: y along street, z height, d = distance out towards the road
    @staticmethod
    def fx(side, d=0.0):
        return side * (FACADE_X - d)

    def tex(self, key, fn, *a, **kw):
        if key not in self.textures:
            self.textures[key] = fn(*a, **kw)
        return self.textures[key]


def _facing(side):
    return (90, 0, -90) if side > 0 else (90, 0, 90)


def building(st, name, side, y0, y1, floors, shop=None, chalk=''):
    rnd = st.rnd
    w = y1 - y0
    yc = (y0 + y1) / 2
    depth = 8
    H = 3.3 * floors + 0.6
    wall = C.mat(f'wall_{name}', rnd.choice(WALLS))
    trim = C.mat('trim', '#efe9dc')
    xc = side * (FACADE_X + depth / 2)
    C.box(name, (depth, w - 0.06, H), (xc, yc, H / 2), m=wall, coll='Buildings')
    # dirty bottom band
    C.box(name + '_stain', (0.04, w - 0.1, 1.0), (st.fx(side, 0.01), yc, 0.5), m=C.mat('stain', '#7c7263'), coll='Buildings')
    # ---- ground floor shop --------------------------------------------------------
    sw = min(w - 1.0, 4.2)
    C.box(name + '_shopdark', (0.05, sw, 2.5), (st.fx(side, 0.02), yc, 1.45), m=C.mat('shop_dark', '#3b3128'), coll='Buildings')
    stex = st.tex('shutter_' + chalk, T.shutter, str(abs(hash(chalk)) % 997), chalk, seed=len(chalk))
    shutter_h = rnd.uniform(0.8, 1.6) if shop else 2.5
    C.plane(name + '_shutter', sw, shutter_h, (st.fx(side, 0.04), yc, 2.7 - shutter_h / 2),
            rot=_facing(side), m=C.mat('shutter_' + chalk, '#8d8f91', image=stex), coll='Buildings')
    if shop:
        ur, en, bg = SHOPS[shop]
        tex = st.tex('sign_' + shop, T.sign, shop, ur, en, bg, seed=len(shop))
        C.box(name + '_signframe', (0.1, min(w - 0.4, 5.2), 1.35), (st.fx(side, 0.3), yc, 3.55), m=C.mat('signframe', '#2a2a2a'), coll='Buildings')
        C.plane(name + '_sign', min(w - 0.6, 5.0), 1.2, (st.fx(side, 0.36), yc, 3.55), rot=_facing(side),
                m=C.mat('sign_' + shop, bg, image=tex), coll='Buildings')
        # shop goods spilling on the floor
        for i in range(3):
            C.box(f'{name}_crate{i}', (0.5, 0.5, 0.4), (st.fx(side, 0.4 + 0.1 * i), yc - sw / 2 + 0.6 + i * 1.2, 0.2 + 0.2),
                  rot=(0, 0, rnd.uniform(-20, 20)), m=C.mat(f'crate{i}', ['#c99a4a', '#3a7a3a', '#b33a2a'][i]), coll='Buildings')
    # awning
    if rnd.random() < 0.7:
        aw = C.mat(f'awning{rnd.randrange(4)}', rnd.choice(['#1f6fb2', '#c0262d', '#2f8f4a', '#e0a800']))
        C.box(name + '_awning', (1.4, sw + 0.4, 0.05), (st.fx(side, 0.65), yc, 2.6),
              rot=(0, 18 * side, 0), m=aw, coll='Buildings')
    # ---- upper floors ------------------------------------------------------------------------
    win = C.mat('window', '#2b3a44')
    nwin = max(1, int(w / 2.3))
    for fl in range(1, floors):
        z = 3.3 * fl + 1.5
        if fl >= 2:
            C.box(f'{name}_ledge{fl}', (0.25, w - 0.06, 0.12), (st.fx(side, 0.1), yc, 3.3 * fl), m=trim, coll='Buildings')
        balcony = fl >= 2 and rnd.random() < 0.6
        for k in range(nwin):
            wy = y0 + (k + 0.5) * w / nwin
            C.box(f'{name}_win{fl}_{k}', (0.06, 1.1, 1.3), (st.fx(side, 0.02), wy, z), m=win, coll='Buildings')
            C.box(f'{name}_wtop{fl}_{k}', (0.18, 1.3, 0.1), (st.fx(side, 0.06), wy, z + 0.72), m=trim, coll='Buildings')
            if rnd.random() < 0.35:
                C.box(f'{name}_ac{fl}_{k}', (0.5, 0.75, 0.45), (st.fx(side, 0.27), wy + 0.9, z - 0.6),
                      m=C.mat('ac', '#e6e6e0'), coll='Buildings')
            if rnd.random() < 0.3:  # grill on window
                for g in range(4):
                    C.box(f'{name}_grill{fl}_{k}_{g}', (0.04, 0.03, 1.3), (st.fx(side, 0.06), wy - 0.45 + g * 0.3, z),
                          m=C.mat('grill', '#2a2a2a'), coll='Buildings')
        if balcony:
            C.box(f'{name}_balc{fl}', (1.0, w * 0.7, 0.15), (st.fx(side, 0.5), yc, 3.3 * fl + 0.1), m=trim, coll='Buildings')
            C.box(f'{name}_rail{fl}', (0.05, w * 0.7, 0.9), (st.fx(side, 1.0), yc, 3.3 * fl + 0.6),
                  m=C.mat('railing', '#3d5a4a'), coll='Buildings')
            if rnd.random() < 0.8:  # laundry hanging on the railing
                for c in range(int(w * 0.7 / 0.7)):
                    cy = yc - w * 0.35 + 0.35 + c * 0.7
                    col = rnd.choice(['#e63946', '#f1faee', '#457b9d', '#ffb703', '#8ecae6', '#6a4c93', '#2a9d8f'])
                    C.box(f'{name}_cloth{fl}_{c}', (0.03, 0.55, rnd.uniform(0.5, 1.0)), (st.fx(side, 1.04), cy, 3.3 * fl + 0.5),
                          m=C.mat('cloth' + col, col), coll='Buildings')
    # ---- roof --------------------------------------------------------------------------------------
    C.box(name + '_parapet', (0.2, w - 0.06, 0.6), (st.fx(side, -0.1), yc, H + 0.3), m=wall, coll='Buildings')
    for i in range(rnd.randrange(1, 3)):
        C.cyl(f'{name}_tank{i}', 0.6, 1.2, (side * (FACADE_X + 2 + 2.2 * i), yc + rnd.uniform(-1, 1), H + 0.6),
              m=C.mat('water_tank', '#161616'), verts=10, coll='Buildings')
    if rnd.random() < 0.5:
        C.cyl(name + '_dish', 0.5, 0.15, (side * (FACADE_X + 1.2), yc - w / 3, H + 1.0), rot=(0, -60 * side, 0),
              m=C.mat('dish', '#d8d8d8'), r2=0.1, verts=8, coll='Buildings')
    if rnd.random() < 0.5:  # unfinished top floor rebars
        for i in range(5):
            C.cyl(f'{name}_rebar{i}', 0.03, 1.4, (side * (FACADE_X + 0.4), y0 + 0.5 + i * (w - 1) / 4, H + 0.7),
                  m=C.mat('rebar', '#5b3a29'), verts=4, coll='Buildings')
    return H


def build_street(seed=11, y_start=28, y_end=-80, special=None, potholes=True):
    """special: {(side, y_index_center): shop_key} forced shops. Returns Street with info."""
    special = special or {}
    st = Street(seed)
    rnd = st.rnd
    T.ensure_dir()
    length = y_start - y_end
    yc = (y_start + y_end) / 2
    # ground, road, sidewalks ----------------------------------------------------------------
    C.box('ground', (80, length + 60, 0.2), (0, yc, -0.12), m=C.mat('dirt', '#8f8371'), coll='Street')
    C.box('road', (8.0, length, 0.1), (0, yc, -0.05), m=C.mat('asphalt', '#4d4b48'), coll='Street')
    for i in range(40):  # asphalt patches
        C.box(f'patch{i}', (rnd.uniform(0.6, 2.5), rnd.uniform(0.8, 3.5), 0.02),
              (rnd.uniform(-3.5, 3.5), rnd.uniform(y_end, y_start), 0.0),
              rot=(0, 0, rnd.uniform(-20, 20)), m=C.mat(f'patchc{i % 3}', ['#3b3936', '#5e5a55', '#45433f'][i % 3]), coll='Street')
    for i in range(int(length / 6)):  # faded centre dashes
        if rnd.random() < 0.55:
            C.box(f'dash{i}', (0.15, 1.6, 0.01), (0, y_end + i * 6, 0.005), m=C.mat('paint_faded', '#b8b29a'), coll='Street')
    for side in (-1, 1):
        C.box(f'sidewalk{side}', (2.5, length, 0.2), (side * 5.25, yc, 0.0), m=C.mat('pavement', '#a39c8d'), coll='Street')
        C.box(f'curb{side}', (0.18, length, 0.24), (side * 4.05, yc, 0.0), m=C.mat('curb', '#c9c2b0'), coll='Street')
        C.box(f'drain{side}', (0.35, length, 0.02), (side * 3.75, yc, 0.005), m=C.mat('drain', '#2d2a24'), coll='Street')
        for i in range(25):  # broken tiles
            C.box(f'tile{side}_{i}', (rnd.uniform(0.4, 1.2), rnd.uniform(0.4, 1.2), 0.03),
                  (side * rnd.uniform(4.4, 6.3), rnd.uniform(y_end, y_start), 0.1),
                  rot=(0, 0, rnd.uniform(0, 45)), m=C.mat('tile_broken', '#857e70'), coll='Street')
    # buildings ---------------------------------------------------------------------------------------
    shop_keys = [k for k in SHOPS if k not in ('chai', 'bunkebab')]
    lots = {}
    for side in (-1, 1):
        y = y_start
        idx = 0
        while y > y_end:
            w = rnd.uniform(5.0, 8.0)
            y1, y0 = y, y - w
            forced = None
            for (sd, sy), key in special.items():
                if sd == side and y0 <= sy <= y1:
                    forced = key
            if forced is None and rnd.random() < 0.15 and idx > 0:
                # narrow galli: dark alley with a back wall and hanging wires
                gw = rnd.uniform(1.8, 2.6)
                C.box(f'galli{side}_{idx}', (0.3, gw, 9), (side * (FACADE_X + 9), y - gw / 2, 4.5),
                      m=C.mat('galli_back', '#6e6357'), coll='Buildings')
                C.box(f'galli_floor{side}_{idx}', (9, gw, 0.05), (side * (FACADE_X + 4.5), y - gw / 2, 0.02),
                      m=C.mat('galli_floor', '#5c5246'), coll='Buildings')
                for k in range(3):
                    C.wire(f'galliwire{side}_{idx}_{k}', C.sag_points((side * (FACADE_X + 0.5), y, 5 + k),
                                                                       (side * (FACADE_X + 0.5), y - gw, 5.2 + k), 0.5),
                           m=C.mat('cable', '#141414'), coll='Wires')
                y -= gw
                idx += 1
                continue
            floors = rnd.randrange(2, 6)
            shop = forced or (rnd.choice(shop_keys) if rnd.random() < 0.75 else None)
            chalk = '' if shop else rnd.choice(CHALK)
            name = f'bld{side}_{idx}'
            building(st, name, side, y0, y1, floors, shop=shop, chalk=chalk)
            lots[(side, idx)] = (y0, y1, shop)
            if forced:
                st.info[forced] = (side, (y0 + y1) / 2)
            y = y0
            idx += 1
    # closing blocks at both ends with a big billboard
    for yy, nm in ((y_end - 4, 'end_far'), (y_start + 4, 'end_near')):
        C.box(nm, (40, 8, 18), (0, yy, 9), m=C.mat('wall_end', '#cbbfa6'), coll='Buildings')
    bill = st.tex('billboard', T.sign, 'billboard', 'کراچی والوں کا اپنا شہر', 'KARACHI: CITY OF LIGHTS (SOMETIMES)',
                  '#0b3d91', accent='#ffd400', w=1024, h=320, seed=4)
    C.plane('billboard', 14, 4.4, (0, y_end + 0.05, 12), rot=(90, 0, 0), m=C.mat('billboard', '#0b3d91', image=bill), coll='Buildings')
    # electric poles + wires ------------------------------------------------------------------------------
    danger = st.tex('danger', T.danger_board)
    for side in (-1, 1):
        prev = None
        k = 0
        for y in range(int(y_start) - 3, int(y_end), -13):
            yy = y + rnd.uniform(-1, 1)
            pole = P.electric_pole(f'pole{side}_{k}', side * 4.4, yy, danger_tex=danger if k % 2 == 0 else None,
                                   transformer=(k % 3 == 1))
            top = (side * 4.4, yy, 8.4)
            if prev:
                P.tangled_wires(f'wires{side}_{k}', prev, top, n=rnd.randrange(4, 8), seed=k * 7 + side)
            # random cables to the buildings
            for j in range(2):
                P.tangled_wires(f'bw{side}_{k}_{j}', top, (side * (FACADE_X + 0.1), yy + rnd.uniform(-4, 4), rnd.uniform(4, 9)),
                                n=2, seed=k * 13 + j, sag=(0.3, 0.9))
            if k % 2 == 0 and side > 0:  # cross-street spaghetti
                P.tangled_wires(f'cross{k}', top, (-4.4, yy + rnd.uniform(-2, 2), 8.0), n=3, seed=k, sag=(0.8, 1.6))
            prev = top
            k += 1
    # trash, potholes --------------------------------------------------------------------------------------
    for i in range(6):
        side = rnd.choice((-1, 1))
        P.trash_pile(f'trash{i}', side * rnd.uniform(4.6, 6.0), rnd.uniform(y_end + 5, y_start - 5), seed=i)
    if potholes:
        for i in range(7):
            P.pothole(f'pot{i}', rnd.uniform(-3.2, -0.6), rnd.uniform(y_end + 5, y_start - 5), r=rnd.uniform(0.35, 0.8),
                      water=rnd.random() < 0.6)
    st.info['lots'] = lots
    return st
