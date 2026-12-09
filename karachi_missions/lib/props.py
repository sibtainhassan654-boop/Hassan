"""Reusable low-poly street props: electric poles + tangled wires, potholes,
overflowing gutters, trash, plastic chairs, chai hotel, bun kebab stall,
stray cats, bun kebab."""
import math
import random
from . import core as C


def electric_pole(name, x, y, danger_tex=None, transformer=False):
    conc = C.mat('concrete', '#9c9890')
    rust = C.mat('rust_metal', '#6b4a35')
    root = C.empty(name, (x, y, 0), coll='Props')
    C.cyl(name + '_pole', 0.16, 9.0, (0, 0, 4.5), m=conc, r2=0.10, verts=6, parent=root, coll='Props')
    C.box(name + '_arm', (1.6, 0.12, 0.12), (0, 0, 8.4), m=rust, parent=root, coll='Props')
    C.box(name + '_arm2', (1.1, 0.1, 0.1), (0, 0, 7.6), m=rust, parent=root, coll='Props')
    for i, ax in enumerate((-0.7, -0.25, 0.25, 0.7)):
        C.cyl(f'{name}_ins{i}', 0.04, 0.12, (ax, 0, 8.52), m=C.mat('insulator', '#e8e8e0'), verts=6, parent=root, coll='Props')
    if transformer:
        C.box(name + '_tx', (0.7, 0.6, 1.0), (0, 0.45, 6.2), m=C.mat('transformer', '#5d6b5f'), parent=root, coll='Props')
        for i in range(3):
            C.cyl(f'{name}_txfin{i}', 0.05, 0.3, (-0.2 + 0.2 * i, 0.45, 6.85), m=C.mat('insulator', '#e8e8e0'), verts=6, parent=root, coll='Props')
    if danger_tex:
        side = -1 if x > 0 else 1
        C.plane(name + '_danger', 0.45, 0.45, (0.17 * side, 0, 2.6), rot=(90, 0, 90 * side),
                m=C.mat('danger', '#ffd400', image=danger_tex), parent=root, coll='Props')
    # bunch of junk boxes / meters strapped to the pole
    C.box(name + '_meter', (0.25, 0.2, 0.35), (0, -0.2, 3.4), m=C.mat('meterbox', '#7a7f87'), parent=root, coll='Props')
    return root


def tangled_wires(name, a, b, n=6, seed=0, sag=(0.6, 1.6)):
    """Many sagging cables between two points, with random offsets (Karachi spaghetti)."""
    rnd = random.Random(seed)
    m = C.mat('cable', '#141414')
    obs = []
    for i in range(n):
        off = (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.6, 0.3))
        pa = (a[0] + off[0], a[1] + off[1], a[2] + off[2])
        pb = (b[0] + rnd.uniform(-0.5, 0.5), b[1] + rnd.uniform(-0.2, 0.2), b[2] + rnd.uniform(-0.6, 0.3))
        pts = C.sag_points(pa, pb, rnd.uniform(*sag), n=6)
        obs.append(C.wire(f'{name}_{i}', pts, radius=rnd.uniform(0.008, 0.02), m=m, coll='Wires'))
    # a messy coil hanging off the middle
    mid = [(a[j] + b[j]) / 2 for j in range(3)]
    coil = []
    for k in range(9):
        t = k / 8 * math.tau * 1.5
        coil.append((mid[0] + 0.25 * math.cos(t), mid[1] + 0.25 * math.sin(t), mid[2] - 1.4 - 0.12 * k))
    obs.append(C.wire(f'{name}_coil', coil, radius=0.012, m=m, coll='Wires'))
    return obs


def pothole(name, x, y, r=0.7, water=True):
    root = C.empty(name, (x, y, 0), coll='Props')
    C.cyl(name + '_rim', r * 1.12, 0.03, (0, 0, 0.005), m=C.mat('broken_asphalt', '#5d5750'), verts=9, parent=root, coll='Props')
    C.cyl(name + '_hole', r, 0.04, (0, 0, 0.012), m=C.mat('hole_dark', '#262019'), verts=9, parent=root, coll='Props')
    if water:
        C.cyl(name + '_water', r * 0.8, 0.02, (0, 0, 0.03), m=C.mat('dirty_water', '#5a5a3a'), verts=9, parent=root, coll='Props')
    rnd = random.Random(hash(name) & 0xffff)
    for i in range(5):
        a = rnd.uniform(0, math.tau)
        C.box(f'{name}_chunk{i}', (0.12, 0.1, 0.05), (math.cos(a) * r * 1.2, math.sin(a) * r * 1.2, 0.03),
              rot=(0, 0, rnd.uniform(0, 90)), m=C.mat('broken_asphalt', '#5d5750'), parent=root, coll='Props')
    return root


def gutter(name, x, y):
    """Open manhole with an overflowing sewage puddle."""
    root = C.empty(name, (x, y, 0), coll='Props')
    C.cyl(name + '_puddle', 1.5, 0.02, (0, 0, 0.012), m=C.mat('sewage', '#4f5a32'), verts=12,
          scale=(1, 1.4, 1), parent=root, coll='Props')
    C.cyl(name + '_ring', 0.42, 0.06, (0, 0, 0.03), m=C.mat('manhole_ring', '#4a4a4a'), verts=10, parent=root, coll='Props')
    C.cyl(name + '_hole', 0.36, 0.07, (0, 0, 0.035), m=C.mat('hole_black', '#0b0b08'), verts=10, parent=root, coll='Props')
    # broken lid lying next to it
    C.cyl(name + '_lid', 0.38, 0.05, (0.75, 0.5, 0.04), rot=(8, 0, 0), m=C.mat('manhole_ring', '#4a4a4a'), verts=10, parent=root, coll='Props')
    # bubbles
    for i in range(4):
        C.sphere(f'{name}_bub{i}', 0.05 + 0.02 * i, (0.6 * math.cos(i * 1.7), 0.8 * math.sin(i * 1.7), 0.03),
                 m=C.mat('sewage_bub', '#6d7a42'), seg=6, rings=4, parent=root, coll='Props')
    return root


def trash_pile(name, x, y, seed=0):
    rnd = random.Random(seed)
    root = C.empty(name, (x, y, 0), coll='Props')
    cols = ['#1d1d1d', '#2a4fa0', '#e8e8e8', '#3b7d3b', '#b22222']
    for i in range(7):
        C.sphere(f'{name}_bag{i}', rnd.uniform(0.18, 0.32), (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.4, 0.4), 0.15),
                 m=C.mat(f'bag{i % 5}', cols[i % 5]), seg=7, rings=5, scale=(1, 1, 0.75), parent=root, coll='Props')
    return root


def plastic_chair(name, x, y, rot=0, color='#c42121'):
    m = C.mat(f'chair_{color}', color)
    root = C.empty(name, (x, y, 0), (0, 0, rot), coll='Props')
    C.box(name + '_seat', (0.45, 0.45, 0.05), (0, 0, 0.45), m=m, parent=root, coll='Props')
    C.box(name + '_back', (0.45, 0.05, 0.45), (0, 0.22, 0.7), rot=(-8, 0, 0), m=m, parent=root, coll='Props')
    for i, (lx, ly) in enumerate(((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2))):
        C.box(f'{name}_leg{i}', (0.05, 0.05, 0.45), (lx, ly, 0.22), m=m, parent=root, coll='Props')
    return root


def chai_table(name, x, y):
    root = C.empty(name, (x, y, 0), coll='Props')
    m = C.mat('table_steel', '#b8bcc0')
    C.cyl(name + '_top', 0.4, 0.04, (0, 0, 0.72), m=m, verts=10, parent=root, coll='Props')
    C.cyl(name + '_leg', 0.04, 0.7, (0, 0, 0.36), m=m, verts=6, parent=root, coll='Props')
    for i in range(3):
        a = i * 2.1
        chai_cup(f'{name}_cup{i}', (0.2 * math.cos(a), 0.2 * math.sin(a), 0.78), parent=root)
    return root


def chai_cup(name, loc, parent=None):
    root = C.empty(name, loc, parent=parent, coll='Props')
    C.cyl(name + '_glass', 0.035, 0.08, (0, 0, 0), m=C.mat('cup', '#f2efe6'), r2=0.042, verts=8, parent=root, coll='Props')
    C.cyl(name + '_tea', 0.036, 0.01, (0, 0, 0.035), m=C.mat('tea', '#a0612e'), verts=8, parent=root, coll='Props')
    return root


def bun_kebab(name, loc, parent=None, scale=1.0):
    root = C.empty(name, loc, parent=parent, coll='Props')
    s = scale
    bun = C.mat('bun', '#d9a05b')
    C.sphere(name + '_top', 0.075 * s, (0, 0, 0.035 * s), m=bun, seg=8, rings=5, scale=(1, 1, 0.5), parent=root, coll='Props')
    C.cyl(name + '_patty', 0.072 * s, 0.025 * s, (0, 0, 0.0), m=C.mat('patty', '#5b3018'), verts=8, parent=root, coll='Props')
    C.cyl(name + '_egg', 0.074 * s, 0.01 * s, (0, 0, 0.016 * s), m=C.mat('egg', '#f2d43a'), verts=8, parent=root, coll='Props')
    C.cyl(name + '_bottom', 0.07 * s, 0.03 * s, (0, 0, -0.025 * s), m=bun, verts=8, parent=root, coll='Props')
    C.box(name + '_onion', (0.09 * s, 0.02 * s, 0.01 * s), (0.02 * s, 0.03 * s, 0.022 * s), m=C.mat('onion', '#c98bb7'), parent=root, coll='Props')
    return root


def cat(name, loc, heading=0, fur='#e08a2e', belly='#f4efe4'):
    """Low-poly stray cat. Returns dict of animatable parts (root faces -Y)."""
    fm, bm = C.mat(f'fur_{fur}', fur), C.mat(f'fur_{belly}', belly)
    root = C.empty(name, loc, (0, 0, heading), coll='Props')
    body = C.sphere(name + '_body', 0.16, (0, 0, 0.2), m=fm, seg=8, rings=6, scale=(0.75, 1.5, 0.75), parent=root, coll='Props')
    C.sphere(name + '_chest', 0.1, (0, -0.15, 0.17), m=bm, seg=6, rings=4, scale=(0.9, 1, 0.9), parent=root, coll='Props')
    head = C.empty(name + '_headpivot', (0, -0.26, 0.33), parent=root, coll='Props')
    C.sphere(name + '_head', 0.11, (0, 0, 0), m=fm, seg=8, rings=6, scale=(1.05, 0.95, 0.9), parent=head, coll='Props')
    C.sphere(name + '_muzzle', 0.05, (0, -0.09, -0.03), m=bm, seg=6, rings=4, scale=(1.2, 0.8, 0.7), parent=head, coll='Props')
    for s in (-1, 1):
        C.cyl(f'{name}_ear{s}', 0.045, 0.08, (0.06 * s, 0.0, 0.1), rot=(0, 15 * s, 0), m=fm, r2=0.0, verts=4, parent=head, coll='Props')
        C.sphere(f'{name}_eye{s}', 0.022, (0.045 * s, -0.09, 0.025), m=C.mat('cat_eye', '#c8e03a'), seg=6, rings=4, parent=head, coll='Props')
        C.sphere(f'{name}_pupil{s}', 0.011, (0.045 * s, -0.108, 0.025), m=C.mat('black', '#101010'), seg=6, rings=4,
                 scale=(0.5, 1, 1.4), parent=head, coll='Props')
    C.sphere(name + '_nose', 0.012, (0, -0.135, -0.01), m=C.mat('cat_nose', '#d46a7e'), seg=6, rings=4, parent=head, coll='Props')
    legs = []
    for i, (lx, ly) in enumerate(((-0.07, -0.13), (0.07, -0.13), (-0.07, 0.15), (0.07, 0.15))):
        piv = C.empty(f'{name}_legpiv{i}', (lx, ly, 0.2), parent=root, coll='Props')
        C.cyl(f'{name}_leg{i}', 0.03, 0.2, (0, 0, -0.1), m=fm if i > 1 else bm, verts=6, parent=piv, coll='Props')
        legs.append(piv)
    tail = C.empty(name + '_tailpivot', (0, 0.22, 0.25), rot=(-35, 0, 0), parent=root, coll='Props')
    C.cyl(name + '_tail', 0.025, 0.32, (0, 0, 0.16), m=fm, r2=0.018, verts=6, parent=tail, coll='Props')
    return {'root': root, 'head': head, 'legs': legs, 'tail': tail, 'body': body}


def bun_kebab_stall(name, x, y, heading, sign_tex):
    """Street cart (faces -X when heading=90: customer side is -X)."""
    root = C.empty(name, (x, y, 0), (0, 0, heading), coll='Props')
    wood = C.mat('cart_wood', '#8a5a2b')
    steel = C.mat('steel', '#c0c4c8')
    C.box(name + '_base', (1.0, 2.0, 0.9), (0, 0, 0.55), m=C.mat('cart_blue', '#2f6db5'), parent=root, coll='Props')
    C.box(name + '_counter', (1.1, 2.1, 0.06), (0, 0, 1.02), m=steel, parent=root, coll='Props')
    for i, wy in enumerate((-0.7, 0.7)):
        C.cyl(f'{name}_wheel{i}', 0.25, 0.08, (0.55, wy, 0.25), rot=(0, 90, 0), m=C.mat('tyre', '#1a1a1a'), verts=10, parent=root, coll='Props')
    # tawa (griddle) with patties
    C.cyl(name + '_tawa', 0.38, 0.04, (0.15, 0.45, 1.08), m=C.mat('tawa', '#1b1b1b'), verts=12, parent=root, coll='Props')
    for i in range(4):
        C.cyl(f'{name}_patty{i}', 0.07, 0.02, (0.15 + 0.18 * math.cos(i * 1.6), 0.45 + 0.18 * math.sin(i * 1.6), 1.11),
              m=C.mat('patty', '#5b3018'), verts=8, parent=root, coll='Props')
    # glass case with buns
    case = C.mat('glass_case', '#bfe0e8')
    C.box(name + '_case', (0.5, 0.7, 0.35), (0.2, -0.45, 1.23), m=case, parent=root, coll='Props')
    for i in range(6):
        C.sphere(f'{name}_bun{i}', 0.07, (0.1 + 0.18 * (i % 2), -0.65 + 0.14 * (i // 2), 1.45), m=C.mat('bun', '#d9a05b'),
                 seg=8, rings=5, scale=(1, 1, 0.55), parent=root, coll='Props')
    # roof + sign
    for i, (px, py) in enumerate(((0.45, -0.95), (0.45, 0.95), (-0.45, -0.95), (-0.45, 0.95))):
        C.box(f'{name}_post{i}', (0.05, 0.05, 1.3), (px, py, 1.7), m=wood, parent=root, coll='Props')
    C.box(name + '_roof', (1.4, 2.4, 0.06), (0, 0, 2.38), rot=(0, -6, 0), m=C.mat('tarp_red', '#c0262d'), parent=root, coll='Props')
    C.plane(name + '_sign', 2.0, 0.62, (-0.62, 0, 2.6), rot=(90, 0, -90),
            m=C.mat('sign_bunkebab', '#ffffff', image=sign_tex), parent=root, coll='Props')
    C.sphere(name + '_bulb', 0.06, (0, 0, 2.2), m=C.mat('bulb', '#fff7c0', emission=3.0), seg=6, rings=4, parent=root, coll='Props')
    return root


def chai_hotel_props(x, y, seed=1):
    rnd = random.Random(seed)
    cols = ['#c42121', '#1f5fbf', '#f0f0f0', '#e0b000']
    obs = []
    for i in range(3):
        tx, ty = x + rnd.uniform(-0.3, 0.3), y + i * 2.2
        obs.append(chai_table(f'chaitable{i}', tx, ty))
        for k in range(3):
            a = k * 2.1 + rnd.uniform(-0.3, 0.3)
            obs.append(plastic_chair(f'chair{i}_{k}', tx + 0.75 * math.cos(a), ty + 0.75 * math.sin(a),
                                     rot=math.degrees(a) + 90, color=cols[(i + k) % 4]))
    # kettle on stove
    obs.append(C.box('stove', (0.6, 0.6, 0.8), (x + 1.3, y - 1.5, 0.4), m=C.mat('stove', '#3a3a3a'), coll='Props'))
    obs.append(C.cyl('kettle', 0.22, 0.35, (x + 1.3, y - 1.5, 0.98), m=C.mat('kettle', '#b9b9b0'), r2=0.14, verts=8, coll='Props'))
    obs.append(C.cyl('kettle_spout', 0.04, 0.25, (x + 1.1, y - 1.5, 1.05), rot=(0, -60, 0), m=C.mat('kettle', '#b9b9b0'), verts=6, coll='Props'))
    return obs


def money_note(name, parent=None, loc=(0, 0, 0)):
    return C.box(name, (0.13, 0.005, 0.065), loc, m=C.mat('rupee_note', '#b5432f'), parent=parent, coll='Props')
