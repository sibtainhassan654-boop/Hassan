"""Reusable low-poly Karachi vehicles. Each returns a dict with the root
empty (drive it along -Y by default) and its wheels (spin around local X)."""
import math
import random
from . import core as C


def _wheel(name, loc, r, w, parent):
    piv = C.empty(name, loc, parent=parent, coll='Vehicles')
    C.cyl(name + '_tyre', r, w, (0, 0, 0), rot=(0, 90, 0), m=C.mat('tyre', '#1a1a1a'), verts=10, parent=piv, coll='Vehicles')
    C.cyl(name + '_hub', r * 0.5, w * 1.05, (0, 0, 0), rot=(0, 90, 0), m=C.mat('chrome', '#d8dcdf'), verts=6, parent=piv, coll='Vehicles')
    return piv


def minibus(name, loc, heading=0, art_tex=None):
    """Decorated Karachi minibus, front faces -Y. ~7m long."""
    root = C.empty(name, loc, (0, 0, heading), coll='Vehicles')
    body = C.mat('bus_body', '#f4f1e6')
    win = C.mat('bus_window', '#22303a')
    chrome = C.mat('chrome', '#d8dcdf')
    C.box(name + '_lower', (2.3, 7.0, 1.2), (0, 0, 1.05), m=body, parent=root, coll='Vehicles')
    C.box(name + '_upper', (2.2, 6.8, 1.0), (0, 0.05, 2.15), m=body, parent=root, coll='Vehicles')
    C.box(name + '_roof', (2.25, 6.9, 0.12), (0, 0.05, 2.7), m=C.mat('bus_roof', '#d23b2b'), parent=root, coll='Vehicles')
    C.box(name + '_winL', (0.04, 6.0, 0.6), (1.11, 0.3, 2.2), m=win, parent=root, coll='Vehicles')
    C.box(name + '_winR', (0.04, 6.0, 0.6), (-1.11, 0.3, 2.2), m=win, parent=root, coll='Vehicles')
    C.box(name + '_windshield', (2.0, 0.05, 0.75), (0, -3.43, 2.2), m=win, parent=root, coll='Vehicles')
    C.box(name + '_bumper', (2.4, 0.2, 0.25), (0, -3.55, 0.55), m=chrome, parent=root, coll='Vehicles')
    C.box(name + '_grill', (1.4, 0.06, 0.4), (0, -3.52, 1.05), m=chrome, parent=root, coll='Vehicles')
    for s in (-1, 1):
        C.cyl(f'{name}_light{s}', 0.14, 0.06, (0.8 * s, -3.53, 1.05), rot=(90, 0, 0), m=C.mat('headlight', '#fff6b0', emission=2), verts=8, parent=root, coll='Vehicles')
    if art_tex:
        art = C.mat('bus_art', '#ffffff', image=art_tex)
        C.plane(name + '_artL', 6.8, 1.15, (1.16, 0, 1.05), rot=(90, 0, 90), m=art, parent=root, coll='Vehicles')
        C.plane(name + '_artR', 6.8, 1.15, (-1.16, 0, 1.05), rot=(90, 0, -90), m=art, parent=root, coll='Vehicles')
        C.plane(name + '_artF', 2.2, 0.5, (0, -3.53, 2.7), rot=(90, 0, 0), m=art, parent=root, coll='Vehicles')
    # roof carrier with luggage
    rack = C.mat('rack', '#3a3a3a')
    C.box(name + '_rack', (2.0, 4.0, 0.08), (0, 1.2, 2.95), m=rack, parent=root, coll='Vehicles')
    rnd = random.Random(7)
    for i in range(4):
        C.box(f'{name}_bag{i}', (rnd.uniform(0.4, 0.7), rnd.uniform(0.4, 0.7), rnd.uniform(0.3, 0.5)),
              (rnd.uniform(-0.6, 0.6), 1.8 + i * 0.5, 3.15), m=C.mat(f'luggage{i}', ['#7a2e1b', '#2b4f81', '#8b8b3a', '#5e3c6e'][i]), parent=root, coll='Vehicles')
    # hanging decorations (chains) at the front
    for i in range(10):
        C.sphere(f'{name}_chain{i}', 0.04, (-1.0 + i * 0.22, -3.6, 0.35), m=chrome, seg=5, rings=3, parent=root, coll='Vehicles')
    C.box(name + '_flag', (0.02, 0.4, 0.3), (1.0, -3.0, 3.25), m=C.mat('flag_green', '#0b6b2a'), parent=root, coll='Vehicles')
    C.cyl(name + '_flagpole', 0.015, 0.8, (1.0, -3.2, 3.1), m=chrome, verts=4, parent=root, coll='Vehicles')
    wheels = []
    for i, (wx, wy) in enumerate(((1.05, -2.4), (-1.05, -2.4), (1.05, 2.3), (-1.05, 2.3))):
        wheels.append(_wheel(f'{name}_w{i}', (wx, wy, 0.48), 0.48, 0.3, root))
    return {'root': root, 'wheels': wheels, 'radius': 0.48}


def rickshaw(name, loc, heading=0, color='#1e8f3a'):
    """Three-wheeler auto rickshaw, front faces -Y."""
    root = C.empty(name, loc, (0, 0, heading), coll='Vehicles')
    body = C.mat(f'rick_{color}', color)
    black = C.mat('rick_hood', '#151515')
    C.box(name + '_front', (0.9, 0.9, 0.9), (0, -0.9, 0.75), m=body, taper=(0.8, 0.7), parent=root, coll='Vehicles')
    C.box(name + '_cab', (1.3, 1.5, 0.55), (0, 0.4, 0.62), m=body, parent=root, coll='Vehicles')
    C.box(name + '_hood', (1.35, 1.9, 0.08), (0, 0.15, 1.75), m=black, parent=root, coll='Vehicles')
    C.box(name + '_back', (1.35, 0.08, 0.9), (0, 1.12, 1.3), m=black, parent=root, coll='Vehicles')
    C.box(name + '_windshield', (0.85, 0.05, 0.55), (0, -0.88, 1.45), m=C.mat('bus_window', '#22303a'), parent=root, coll='Vehicles')
    C.box(name + '_seat', (1.2, 0.5, 0.15), (0, 0.7, 0.95), m=C.mat('rick_seat', '#7a1010'), parent=root, coll='Vehicles')
    for s in (-1, 1):
        C.cyl(f'{name}_post{s}', 0.025, 1.0, (0.62 * s, -0.3, 1.25), m=C.mat('chrome', '#d8dcdf'), verts=4, parent=root, coll='Vehicles')
    C.box(name + '_stripe', (1.32, 1.52, 0.08), (0, 0.4, 0.75), m=C.mat('rick_stripe', '#ffd400'), parent=root, coll='Vehicles')
    wheels = [_wheel(f'{name}_wf', (0, -1.15, 0.25), 0.25, 0.14, root),
              _wheel(f'{name}_wl', (0.62, 0.7, 0.25), 0.25, 0.14, root),
              _wheel(f'{name}_wr', (-0.62, 0.7, 0.25), 0.25, 0.14, root)]
    return {'root': root, 'wheels': wheels, 'radius': 0.25}


def motorbike(name, loc, heading=0, color='#c41a1a'):
    """70cc motorcycle, front faces -Y. Rider attaches at seat ~ (0, 0.15, 0.8)."""
    root = C.empty(name, loc, (0, 0, heading), coll='Vehicles')
    paint = C.mat(f'bike_{color}', color)
    C.box(name + '_tank', (0.28, 0.5, 0.22), (0, -0.25, 0.8), m=paint, parent=root, coll='Vehicles')
    C.box(name + '_seat', (0.28, 0.6, 0.1), (0, 0.25, 0.78), m=C.mat('bike_seat', '#111111'), parent=root, coll='Vehicles')
    C.box(name + '_engine', (0.25, 0.4, 0.3), (0, -0.05, 0.45), m=C.mat('engine', '#6a6a6a'), parent=root, coll='Vehicles')
    C.box(name + '_fork', (0.06, 0.06, 0.7), (0, -0.62, 0.62), rot=(-20, 0, 0), m=C.mat('chrome', '#d8dcdf'), parent=root, coll='Vehicles')
    C.box(name + '_bar', (0.7, 0.04, 0.04), (0, -0.72, 0.98), m=C.mat('chrome', '#d8dcdf'), parent=root, coll='Vehicles')
    C.cyl(name + '_lamp', 0.08, 0.06, (0, -0.8, 0.88), rot=(90, 0, 0), m=C.mat('headlight', '#fff6b0', emission=2), verts=8, parent=root, coll='Vehicles')
    C.box(name + '_exhaust', (0.07, 0.6, 0.07), (0.17, 0.25, 0.35), m=C.mat('chrome', '#d8dcdf'), parent=root, coll='Vehicles')
    wheels = [_wheel(f'{name}_wf', (0, -0.72, 0.3), 0.3, 0.08, root),
              _wheel(f'{name}_wb', (0, 0.6, 0.3), 0.3, 0.08, root)]
    return {'root': root, 'wheels': wheels, 'radius': 0.3}


def drive(vehicle, keys, spin=True):
    """keys: list of (frame, (x, y, z), heading_deg). Wheels spin from distance travelled."""
    root = vehicle['root']
    prev = None
    dist = 0.0
    for f, pos, h in keys:
        C.key_loc(root, f, pos)
        C.key_rot(root, f, (0, 0, h))
        if prev is not None:
            dist += math.dist(prev, pos)
        prev = pos
        if spin:
            ang = -math.degrees(dist / vehicle['radius'])
            for w in vehicle['wheels']:
                C.key_rot(w, f, (ang, 0, 0))
    C.set_interp(root, 'LINEAR')
    for w in vehicle['wheels']:
        C.set_interp(w, 'LINEAR')
