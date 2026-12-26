"""Karachi Life ep 2: 'Karachi Mein Sadak Paar Karna' (normal animated video style, no game HUD).

    python3 episodes/ep02_sadak_paar/make.py --preview    # quick low-res check -> output/ep02_sadak_paar_preview.mp4
    python3 episodes/ep02_sadak_paar/make.py              # final 1080x1920   -> output/ep02_sadak_paar.mp4

Story: Chacha only wants to cross Shahrah-e-Faisal. The traffic never stops, a rickshaw wants Rs 300
to take him across, he finally sprints over... and only then sees the other half of the road.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import core as C, character as CH, anim as A, props as P, vehicles as V, road as RD  # noqa: E402

FPS = 30
EP = 'ep02_sadak_paar'

LINES = [  # id, speaker, urdu (for the voice), roman urdu (subtitle)
    ('c1', 'chacha', 'بس سامنے والی سائیڈ جانا ہے، دو منٹ کا کام ہے۔', 'Bas saamne wali side jana hai... do minute ka kaam hai.'),
    ('c2', 'chacha', 'ارے بھائی! رکو ذرا!', 'Arey bhai! Ruko zara!'),
    ('c3', 'chacha', 'یہ گاڑیاں ختم کیوں نہیں ہوتیں؟', 'Yeh gaariyan khatam kyun nahi hoteen?'),
    ('r1', 'rickshawala', 'کہاں جانا ہے چاچا؟', 'Kahan jana hai chacha?'),
    ('c4', 'chacha', 'بس سڑک کے اس پار۔', 'Bas sadak ke us paar.'),
    ('r2', 'rickshawala', 'تین سو روپے۔', 'Teen sau rupay.'),
    ('c5', 'chacha', 'تین سو؟ سڑک پار کرنے کے؟', 'Teen sau?! Sadak paar karne ke?!'),
    ('c6', 'chacha', 'دیکھا! کراچی والا ہوں!', 'Dekha! Karachi wala hoon!'),
    ('c7', 'chacha', 'ابھی آدھی سڑک باقی ہے۔', 'Abhi aadhi sadak baaki hai...'),
]
NAMES = {'chacha': 'CHACHA', 'rickshawala': 'RICKSHAW WALA'}

FOOT_Z = 0.17     # footpath top
MED_Z = 0.30      # median top
LANES = (3.6, 0.0, -3.6)          # our carriageway, traffic moves -Y (keeps left)
OPP = (-11.2, -14.8, -18.4)       # opposite carriageway, traffic moves +Y


# ------------------------------------------------------------------------------ voices + timeline
def make_voices(build):
    from lib import audio as AU
    os.makedirs(build, exist_ok=True)
    out = {}
    for lid, spk, urdu, roman in LINES:
        wav = os.path.join(build, f'{lid}.wav')
        sig = AU.tts(urdu, spk, wav)
        env = AU.envelope(sig)
        out[lid] = dict(spk=spk, urdu=urdu, roman=roman, wav=wav, env=env, n=len(env))
    return out


def plan(V_):
    T = {}
    n = lambda k: V_[k]['n']
    T['c1'] = 30
    T['step'] = T['c1'] + n('c1') + 8              # steps off the footpath
    T['carpass'] = T['step'] + 16                  # the car that nearly hits him passes y=0
    T['c2'] = T['carpass'] + 6
    T['wait'] = T['c2'] + n('c2') + 18             # cut: "20 minute baad..."
    T['c3'] = T['wait'] + 40
    T['rick_stop'] = T['c3'] + n('c3') + 18
    T['r1'] = T['rick_stop'] + 6
    T['c4'] = T['r1'] + n('r1') + 6
    T['r2'] = T['c4'] + n('c4') + 8
    T['c5'] = T['r2'] + n('r2') + 8
    T['rick_go'] = T['c5'] + n('c5') + 4
    T['getup'] = T['rick_go'] + 10
    T['run0'] = T['getup'] + 22
    T['run1'] = T['run0'] + 42                     # reaches the median
    T['c6'] = T['run1'] + 12
    T['turn'] = T['c6'] + n('c6') + 10
    T['c7'] = T['turn'] + 26
    T['end'] = T['c7'] + n('c7') + 50
    for k, v in V_.items():
        V_[k]['start'] = T[k]
        V_[k]['end'] = T[k] + v['n']
    return T


# ------------------------------------------------------------------------------ traffic
def car_pass(name, lane_x, t0, speed, f_end, direction=-1, color='#f2f2ef', y_at_t0=0.0, kind='car',
             stop=None):
    """Vehicle that is at y_at_t0 on frame t0 and moves at `speed` m/s along `direction`.
    stop=(frame_arrive, frame_leave, y_stop): decelerate, wait, accelerate (rickshaw)."""
    heading = 0 if direction < 0 else 180
    if kind == 'car':
        veh = RD.hatchback(name, (lane_x, 200, 0), heading=heading, color=color)
    elif kind == 'rickshaw':
        veh = V.rickshaw(name, (lane_x, 200, 0), heading=heading, color=color)
    else:
        veh = V.motorbike(name, (lane_x, 200, 0), heading=heading, color=color)
    v = speed / FPS
    span = int(220 / speed * FPS)
    f0, f1 = t0 - span, t0 + span
    keys = []
    if stop is None:
        for f in range(max(-2000, f0), min(f_end + 2, f1) + 1, 3):
            keys.append((f, (lane_x, y_at_t0 + direction * v * (f - t0), 0), heading))
    else:
        fa, fl, ys = stop
        dec = 40
        for f in range(fa - 400, fl + 400, 2):
            if f < fa - dec:      # cruising, then a smooth stop at ys
                y = ys - direction * v * dec / 2 + direction * v * (f - (fa - dec))
            elif f < fa:
                u = (f - (fa - dec)) / dec
                y = ys - direction * v * dec / 2 * (1 - u) ** 2
            elif f < fl:
                y = ys
            else:
                u = f - fl
                acc = v / 30
                y = ys + direction * (0.5 * acc * u * u if u < 30 else 0.5 * acc * 900 + v * (u - 30))
            keys.append((f, (lane_x, y, 0), heading))
    keys = [k for k in keys if -60 <= k[0] <= f_end + 2] or keys[:2]
    V.drive(veh, keys)
    return veh


def traffic(T, end, rnd):
    """Continuous left-hand traffic, with the gaps and near misses the story needs."""
    cars = []
    whoosh = []      # (frame, gain) close passes for sound
    palette = ['#f2f2ef'] * 6 + ['#c9ccd0', '#2c2f33', '#8b1d1d', '#d8d3c4']
    # forced events
    cars.append(car_pass('car_honk', LANES[0], T['carpass'], 13.0, end, color='#f2f2ef'))
    whoosh.append((T['carpass'] - 10, 1.0))
    near = T['run0'] + 18      # brakes hard just after Chacha passes lane 0
    cars.append(car_pass('car_brake', LANES[1], near, 6.0, end, color='#c9ccd0', y_at_t0=-1.0,
                         stop=(near + 4, T['run1'] + 30, 2.4)))   # stops just short of him
    i = 0
    blocked = {  # lane -> list of (f0, f1) windows where y~0 must stay clear
        LANES[0]: [(T['step'] - 6, T['carpass'] - 18), (T['carpass'] - 8, T['carpass'] + 26),
                   (T['rick_stop'] - 50, T['rick_go'] + 70), (T['run0'] - 25, T['run0'] + 30)],
        LANES[1]: [(T['run0'] - 10, T['run1'] + 40)],
        LANES[2]: [(T['run0'], T['run1'] + 40)],
    }
    for lane in LANES:
        f = -40 + rnd.randint(0, 40)
        while f < end + 40:
            speed = rnd.uniform(10, 14)
            if not any(a - 8 <= f <= b + 8 for a, b in blocked[lane]):
                kind = 'bike' if rnd.random() < 0.18 else 'car'
                cars.append(car_pass(f'car{i}', lane + rnd.uniform(-0.25, 0.25), f, speed, end,
                                     color=rnd.choice(palette) if kind == 'car' else rnd.choice(['#c41a1a', '#1b4fa0', '#111111']),
                                     kind=kind))
                if lane == LANES[0]:
                    whoosh.append((f - 8, 0.7))
                i += 1
            f += rnd.randint(55, 95)
    # opposite carriageway: busy all the time, bumper to bumper at the end
    for lane in OPP:
        f = -300
        while f < end + 60:
            speed = rnd.uniform(8, 11)
            cars.append(car_pass(f'opp{i}', lane, f, speed, end, direction=1, color=rnd.choice(palette)))
            i += 1
            f += rnd.randint(22, 40) if f > T['turn'] - 200 else rnd.randint(40, 80)
    return cars, whoosh


# ------------------------------------------------------------------------------ the scene
def build(T, V_, preview):
    C.clear_scene()
    sc = bpy.context.scene
    end = T['end']
    rnd = random.Random(5)
    RD.build()
    sun = RD.lighting(sc)
    sc.frame_start, sc.frame_end = 1, end

    # ---------------- Chacha
    ch = CH.build_person('chacha', CH.CHACHA_PHOTO)
    ch.face_range = (1, end)
    URDU = {k: v['urdu'] for k, v in V_.items()}
    X0, Y0 = 6.8, 0.0
    LEFT = -90      # heading that faces the road (-X)
    hand_up = dict(A.IDLE, **{'upperarm.R': (-20, 0, 150), 'forearm.R': (-30, 0, 0)})        # 'ruko!'
    point = dict(A.IDLE, **{'upperarm.L': (-80, 0, -10), 'forearm.L': (-10, 0, 0)})
    # 1. on the footpath, looking across
    A.hold(ch, 1, T['step'] - 1, A.IDLE, X0, Y0, FOOT_Z, LEFT)
    ch.pose(T['c1'] + 6, point)
    ch.pose(T['c1'] + V_['c1']['n'] - 4, point)
    ch.pose(T['step'] - 2, A.IDLE)
    A.expression(ch, 1, 'neutral')
    A.expression(ch, T['c1'], 'happy')
    A.talk(ch, T['c1'], V_['c1']['env'], gain=1.2, text=URDU['c1'])
    # 2. steps off, a car zooms past, jumps back
    A.locomote(ch, [(T['step'], X0, Y0, FOOT_Z), (T['step'] + 12, 5.0, Y0 - 0.1, 0.0)], period=14, style='walk')
    ch.pose(T['carpass'] - 6, dict(A.SHOCK, spine=(-20, 0, 0)))
    ch.at(T['carpass'] - 6, 5.0, Y0 - 0.1, 0.0, LEFT)
    ch.at(T['carpass'] + 2, 6.4, Y0, FOOT_Z + 0.25, LEFT)
    ch.at(T['carpass'] + 6, 6.8, Y0, FOOT_Z, LEFT)
    ch.pose(T['carpass'] + 6, A.SHOCK)
    A.expression(ch, T['carpass'] - 8, 'shock')
    ch.pose(T['c2'] + 4, hand_up)
    A.hold(ch, T['carpass'] + 7, T['wait'] - 1, hand_up, 6.8, Y0, FOOT_Z, LEFT)
    for k, f in enumerate(range(T['c2'], T['c2'] + V_['c2']['n'], 6)):   # shaking the raised hand
        ch.rot(f, 'forearm.R', (-30 - 25 * (k % 2), 0, 0))
    A.expression(ch, T['c2'] + 2, 'angry')
    A.talk(ch, T['c2'], V_['c2']['env'], gain=1.3, text=URDU['c2'])
    # 3. twenty minutes later: on a plastic chair with chai
    chair = P.plastic_chair('chair', 7.0, 0.6, rot=-90)
    chair.location.z = FOOT_Z
    C.hide_tree(chair, True, 1)
    C.hide_tree(chair, False, T['wait'])
    sit = dict(A.SIT, **{'upperarm.R': (-40, 0, 12), 'forearm.R': (-100, 0, 0)})
    sip = dict(sit, head=(-14, 0, 0), **{'forearm.R': (-125, 0, 0)})
    sz = FOOT_Z + 0.475 - 0.825
    A.hold(ch, T['wait'], T['getup'] - 1, sit, 7.0, 0.6, sz, LEFT)
    ch.pose(T['wait'] + 12, sip)
    ch.pose(T['wait'] + 26, sit)
    cup = P.chai_cup('chacha_cup', (0, 0, 0))
    ch.rig.location = (0, 0, 0)
    bpy.context.view_layer.update()
    cup.location = (-0.30, -0.06, 0.80)
    C.set_bone_parent(cup, ch.rig, 'hand.R')
    for ob in [cup] + list(cup.children_recursive):
        C.key_hide(ob, 1, True)
        C.key_hide(ob, T['wait'], False)
        C.key_hide(ob, T['getup'], True)
    A.expression(ch, T['wait'], 'sad')
    A.expression(ch, T['c3'] + 4, 'confused')
    A.talk(ch, T['c3'], V_['c3']['env'], gain=1.2, text=URDU['c3'])
    # 4. the rickshaw
    A.expression(ch, T['rick_stop'] - 4, 'happy')
    A.talk(ch, T['c4'], V_['c4']['env'], gain=1.2, text=URDU['c4'])
    ch.pose(T['c4'] + 2, dict(sit, **{'upperarm.L': (-75, 0, -10)}))   # points across
    ch.pose(T['c4'] + V_['c4']['n'], sit)
    A.expression(ch, T['c5'] - 2, 'shock')
    ch.pose(T['c5'] + 2, dict(sit, spine=(-14, 0, 0), **{'upperarm.L': (-30, 0, -60), 'forearm.L': (-60, 0, 0)}))
    A.talk(ch, T['c5'], V_['c5']['env'], gain=1.3, text=URDU['c5'])
    A.expression(ch, T['rick_go'] + 4, 'angry')
    # 5. gets up and sprints across
    stand = dict(A.IDLE, spine=(8, 0, 0))
    ch.pose(T['getup'], sit)
    ch.at(T['getup'], 7.0, 0.6, sz, LEFT)
    ch.pose(T['getup'] + 10, stand)
    A.hold(ch, T['getup'] + 10, T['run0'] - 1, stand, 6.6, 0.3, FOOT_Z, LEFT)
    run = [(T['run0'], 6.6, 0.3, FOOT_Z), (T['run0'] + 6, 5.2, 0.1, 0.0), (T['run0'] + 22, 0.4, -0.6, 0.0),
           (T['run0'] + 30, -2.6, -0.9, 0.0), (T['run0'] + 38, -5.0, -1.0, 0.0), (T['run1'], -6.6, -1.0, MED_Z)]
    A.locomote(ch, run, period=9, style='run')
    A.expression(ch, T['run0'] - 6, 'angry')
    A.expression(ch, T['run0'] + 16, 'shock')
    # 6. proud on the median
    proud = dict(A.IDLE, **{'upperarm.L': (-20, 0, -150), 'upperarm.R': (-20, 0, 150), 'forearm.L': (0, 0, 0),
                            'forearm.R': (0, 0, 0), 'spine': (-10, 0, 0)})
    ch.pose(T['run1'] + 2, A.IDLE)
    ch.at(T['run1'] + 2, -6.6, -1.0, MED_Z, 90)
    ch.pose(T['c6'], proud)
    A.hold(ch, T['run1'] + 3, T['turn'] - 1, proud, -6.6, -1.0, MED_Z, 90)
    A.expression(ch, T['run1'] + 4, 'grin')
    A.talk(ch, T['c6'], V_['c6']['env'], gain=1.25, text=URDU['c6'])
    # 7. turns round: the other half of the road
    ch.pose(T['turn'] + 10, A.IDLE)
    ch.at(T['turn'], -6.6, -1.0, MED_Z, 90)
    ch.at(T['turn'] + 12, -6.6, -1.0, MED_Z, -90)
    slump = dict(A.IDLE, spine=(16, 0, 0), head=(12, 0, 0), **{'upperarm.L': (0, 0, -2), 'upperarm.R': (0, 0, 2)})
    ch.pose(T['c7'], slump)
    A.hold(ch, T['turn'] + 13, end, slump, -6.6, -1.0, MED_Z, -90)
    A.expression(ch, T['turn'] + 14, 'shock')
    A.expression(ch, T['c7'] + 2, 'sad')
    A.talk(ch, T['c7'], V_['c7']['env'], gain=1.1, text=URDU['c7'], nod=False)

    # ---------------- rickshaw + driver
    rick = car_pass('rick', LANES[0] + 0.3, T['rick_stop'], 9.0, end, kind='rickshaw', color='#1e8f3a',
                    stop=(T['rick_stop'], T['rick_go'], 0.4))
    rw = CH.build_person('rickshawala', dict(skin='#9c6b4b', kameez='#7a5f3b', shalwar='#6a5233', cap='hair',
                                             mustache='#161210', brows='#161210', belly=0.4, beard='short_black'))
    rw.rig.parent = rick['root']
    lean = dict(A.SIT, **{'upperarm.L': (-55, 0, 0), 'upperarm.R': (-55, 0, 0), 'forearm.L': (-30, 0, 0), 'forearm.R': (-30, 0, 0)})
    A.hold(rw, 1, end, lean, 0, -0.25, -0.25, 0)
    look = dict(lean, neck=(0, 0, 0), head=(0, 55, 0))      # turns his head to Chacha (+X side)
    rw.pose(T['rick_stop'] + 2, look)
    rw.pose(T['rick_go'] - 2, look)
    rw.pose(T['rick_go'] + 6, lean)
    A.talk(rw, T['r1'], V_['r1']['env'], gain=1.3)
    A.talk(rw, T['r2'], V_['r2']['env'], gain=1.3)
    A.expression(rw, 1, 'neutral')
    A.expression(rw, T['r2'], 'happy')

    # ---------------- traffic + people around
    cars, whoosh = traffic(T, end, rnd)
    for i, (x, y, h) in enumerate(((-7.6, -18.0, 160), (-7.0, -34.0, 30), (7.2, -22.0, -100))):
        p = CH.build_person(f'ped{i}', dict(skin=['#a8744f', '#b5835e', '#9d6c4c'][i], kameez=['#c0662e', '#e8e2d2', '#3a5fa0'][i],
                                             shalwar=['#c9b79a', '#e2dccb', '#34548c'][i], cap='hair' if i != 1 else 'white_topi',
                                             mustache='#161210', brows='#161210', belly=0.3))
        A.hold(p, 1, end, A.IDLE, x, y, MED_Z if x < 0 else FOOT_Z, h)
        p.bake()
    for a in (ch, rw):
        a.bake()

    # ---------------- cameras
    cams = []

    def shot(name, f0, f1, keys, look_keys, lens=26):
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        sc.collection.objects.link(cam)
        cam.data.lens = lens
        cam.data.clip_end = 1200
        tgt = bpy.data.objects.new(name + '_tgt', None)
        sc.collection.objects.link(tgt)
        for f, p in keys:
            C.key_loc(cam, f, p)
        for f, p in look_keys:
            C.key_loc(tgt, f, p)
        con = cam.constraints.new('TRACK_TO')
        con.target = tgt
        con.track_axis = 'TRACK_NEGATIVE_Z'
        con.up_axis = 'UP_Y'
        cams.append((f0, cam))
        return cam

    f = T
    shot('sA_wide', 1, f['step'] - 4, [(1, (9.4, 3.9, 2.1)), (f['step'], (9.0, 3.3, 2.0))],
         [(1, (2.0, -6.0, 1.2)), (f['step'], (2.6, -5.5, 1.25))], lens=22)
    shot('sB_whoosh', f['step'] - 4, f['c2'] - 2, [(f['step'] - 4, (7.9, 6.2, 1.65)), (f['c2'], (7.7, 5.6, 1.6))],
         [(f['step'] - 4, (4.6, -3.5, 1.15)), (f['c2'], (4.8, -3.0, 1.2))], lens=24)
    shot('sB2_ruko', f['c2'] - 2, f['wait'] - 1, [(f['c2'] - 2, (4.95, -3.6, 1.5)), (f['wait'], (4.95, -3.2, 1.55))],
         [(f['c2'] - 2, (6.6, 0.0, 1.5)), (f['wait'], (6.7, 0.0, 1.6))], lens=26)
    shot('sC_chair', f['wait'], f['rick_stop'] - 30, [(f['wait'], (5.0, -2.6, 1.25)), (f['rick_stop'], (5.05, -2.1, 1.25))],
         [(f['wait'], (7.0, 0.6, 1.05)), (f['rick_stop'], (7.0, 0.6, 1.05))], lens=30)
    shot('sD_rick', f['rick_stop'] - 30, f['c4'] - 2, [(f['rick_stop'] - 30, (8.6, 2.9, 1.55)), (f['c4'], (8.4, 2.6, 1.55))],
         [(f['rick_stop'] - 30, (4.0, -0.5, 1.15)), (f['c4'], (4.0, 0.0, 1.2))], lens=28)
    shot('sE_chacha', f['c4'] - 2, f['r2'] - 2, [(f['c4'] - 2, (5.1, -1.6, 1.25)), (f['r2'], (5.15, -1.4, 1.25))],
         [(f['c4'] - 2, (7.0, 0.6, 1.1)), (f['r2'], (7.0, 0.6, 1.1))], lens=34)
    shot('sF_rick2', f['r2'] - 2, f['c5'] - 2, [(f['r2'] - 2, (8.4, 2.6, 1.55)), (f['c5'], (8.3, 2.4, 1.55))],
         [(f['r2'] - 2, (4.0, 0.0, 1.2)), (f['c5'], (4.0, 0.1, 1.2))], lens=30)
    shot('sG_shock', f['c5'] - 2, f['getup'] + 8, [(f['c5'] - 2, (5.3, -1.0, 1.2)), (f['c5'] + 8, (5.9, -0.3, 1.15)), (f['getup'] + 8, (5.9, -0.3, 1.15))],
         [(f['c5'] - 2, (7.0, 0.6, 1.1)), (f['getup'] + 8, (7.0, 0.6, 1.1))], lens=38)
    shot('sH_run', f['getup'] + 8, f['run1'] + 6, [(f['getup'] + 8, (10.0, 4.2, 2.6)), (f['run0'] + 10, (8.0, 4.6, 2.8)), (f['run1'] + 6, (1.5, 5.2, 3.0))],
         [(f['getup'] + 8, (5.0, -1.0, 1.0)), (f['run0'] + 20, (1.0, -1.5, 1.0)), (f['run1'] + 6, (-6.0, -2.0, 1.2))], lens=24)
    shot('sI_proud', f['run1'] + 6, f['turn'] + 4, [(f['run1'] + 6, (-4.9, -2.4, 1.75)), (f['turn'], (-4.95, -2.1, 1.75))],
         [(f['run1'] + 6, (-6.6, -1.0, 1.85)), (f['turn'], (-6.6, -1.0, 1.85))], lens=32)
    shot('sJ_reveal', f['turn'] + 4, end, [(f['turn'] + 4, (-4.95, 1.8, 2.0)), (f['c7'], (-5.0, 1.2, 1.95)), (end, (-5.05, 0.9, 1.9))],
         [(f['turn'] + 4, (-12.0, -6.0, 1.2)), (f['c7'], (-15.0, -9.0, 1.0)), (end, (-15.5, -9.5, 1.0))], lens=24)
    # camera switching through markers bound to cameras
    sc.timeline_markers.clear()
    for f0, cam in cams:
        mk = sc.timeline_markers.new(cam.name, frame=max(1, f0))
        mk.camera = cam
    sc.camera = cams[0][1]
    return sc, whoosh


# ------------------------------------------------------------------------------ render
def render(sc, build, preview, step):
    sc.render.resolution_x, sc.render.resolution_y = (360, 640) if preview else (720, 1280)
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 6 if preview else 20
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.frame_step = step
    out = os.path.join(build, 'frames')
    os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, '')
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f'  rendered in {time.time() - t0:.0f}s', flush=True)


# ------------------------------------------------------------------------------ sound + overlay + encode
def finish(T, V_, whoosh, build, preview, step):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from lib import audio as AU, post as PO
    end = T['end']
    dur = end / FPS + 0.6
    mix = AU.Mix(dur)
    mix.add(AU.ambience(dur), 0, 0.55)
    for lid, v in V_.items():
        mix.add(AU.read_wav(v['wav']), v['start'], 1.0, 0.0)
    for fr, g in whoosh:
        if 0 < fr < end:
            mix.add(AU.SFX['car_pass'](), fr, 0.5 * g, 0.4)
    mix.add(AU.SFX['car_horn'](), T['carpass'] - 18, 0.8, 0.3)
    mix.add(AU.SFX['rickshaw'](3.0), T['rick_stop'] - 70, 0.6, 0.3)
    mix.add(AU.SFX['rickshaw'](2.5), T['rick_go'] - 5, 0.6, 0.3)
    mix.add(AU.SFX['car_horn'](0.9), T['run0'] + 16, 0.9, -0.1)
    for k in range(4):   # the other side honks at him
        mix.add(AU.SFX['car_horn'](0.5 + 0.2 * k, double=k % 2 == 0), T['turn'] + 14 + 9 * k, 0.45, -0.5 + 0.2 * k)
    mix.add(AU.SFX['boing'](), T['c7'] + V_['c7']['n'] + 4, 0.5)
    wav = os.path.join(build, 'mix.wav')
    mix.write(wav)

    W, H = 1080, 1920
    comp = os.path.join(build, 'comp')
    os.makedirs(comp, exist_ok=True)
    for fn in os.listdir(comp):
        os.remove(os.path.join(comp, fn))
    subs = [(v['start'], v['end'] + 10, v['spk'], v['roman']) for v in V_.values()]
    idx = 0
    for f in range(1, end + 1, step):
        img = Image.open(os.path.join(build, 'frames', f'{f:04d}.png')).convert('RGB').resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(img, 'RGBA')
        if f < 90:   # title
            a = int(255 * min(1, f / 8) * min(1, (90 - f) / 10))
            d.rectangle((0, 150, W, 330), fill=(0, 0, 0, int(a * 0.45)))
            PO.text(d, (W / 2, 205), 'KARACHI LIFE', 46, (255, 210, 60, a), PO.FONT_B, 5)
            PO.text(d, (W / 2, 275), 'Sadak Paar Karna', 74, (255, 255, 255, a), PO.FONT_BI, 7)
        if T['wait'] <= f < T['wait'] + 36:   # time skip card
            a = int(255 * min(1, (f - T['wait']) / 5) * min(1, (T['wait'] + 36 - f) / 6))
            d.rectangle((0, 0, W, H), fill=(0, 0, 0, int(a * 0.55)))
            PO.text(d, (W / 2, H / 2), '20 minute baad...', 84, (255, 255, 255, a), PO.FONT_BI, 7)
        if f >= end - 45:   # end card
            a = int(255 * min(1, (f - (end - 45)) / 8))
            d.rectangle((0, 300, W, 520), fill=(0, 0, 0, int(a * 0.5)))
            PO.text(d, (W / 2, 370), 'Karachi mein sadak paar karna', 58, (255, 255, 255, a), PO.FONT_B, 6)
            PO.text(d, (W / 2, 455), '= full time job', 66, (255, 210, 60, a), PO.FONT_BI, 7)
        for a0, a1, spk, s in subs:
            if a0 <= f < a1:
                PO.text(d, (W / 2, 1560), NAMES[spk], 34, (255, 210, 60), PO.FONT_B, 5)
                for i, line in enumerate(PO.wrap(s, PO.FONT_B, 58, 980)):
                    PO.text(d, (W / 2, 1625 + i * 70), line, 58, (255, 255, 255), PO.FONT_B, 7)
        idx += 1
        img.save(os.path.join(comp, f'{idx:04d}.jpg'), quality=93)
    out = os.path.join(ROOT, 'output', EP + ('_preview' if preview else '') + '.mp4')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS / step), '-i', os.path.join(comp, '%04d.jpg'),
                    '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', '26' if preview else '19', '-pix_fmt', 'yuv420p', '-r', str(FPS),
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    print('wrote', out, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview', action='store_true')
    a = ap.parse_args()
    bdir = os.path.join(ROOT, 'build', EP + ('_preview' if a.preview else ''))
    os.makedirs(bdir, exist_ok=True)
    step = 2 if a.preview else 1
    t0 = time.time()
    V_ = make_voices(bdir)
    T = plan(V_)
    json.dump(T, open(os.path.join(bdir, 'timeline.json'), 'w'), indent=1)
    print('timeline', T, flush=True)
    sc, whoosh = build(T, V_, a.preview)
    print(f'  scene built in {time.time() - t0:.0f}s, {len(bpy.data.objects)} objects', flush=True)
    render(sc, bdir, a.preview, step)
    finish(T, V_, whoosh, bdir, a.preview, step)


if __name__ == '__main__':
    main()
