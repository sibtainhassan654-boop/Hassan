"""Episode 1 Blender scene: builds the set from the reusable library,
animates every actor/vehicle/camera, exports HUD tracking data and renders.

Run through make_episode.py (stage 'scene'), or directly:
    python3 scene.py --build build/ep01_bun_kebab [--preview] [--frames 1:810]
"""
import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from lib import core as C, character as CH, anim as A, props as P, vehicles as V  # noqa: E402
from lib import environment as E, textures as T, camera as CAM, render as R  # noqa: E402
from episodes.ep01_bun_kebab import script as S  # noqa: E402

NPC = {
    'vendor': dict(skin='#a8744f', kameez='#ece6d6', shalwar='#e2dccb', placket='#cfc7b0', cap='hair',
                   mustache='#161210', brows='#161210', belly=1.0, scarf='#c0262d', shoes='#3b2a1c'),
    'conductor': dict(skin='#b5835e', kameez='#3a5fa0', shalwar='#34548c', placket='#2a4677', cap='hair',
                      beard='short_black', mustache='#161210', brows='#161210', belly=0.2),
    'roof1': dict(skin='#9c6b4b', kameez='#8a6d3b', shalwar='#7a5f33', cap='white_topi', beard='short_black',
                  brows='#161210', belly=0.3),
    'roof2': dict(skin='#c29270', kameez='#6b6b6b', shalwar='#5e5e5e', cap='hair', mustache='#161210',
                  brows='#161210', belly=0.5),
    'rider': dict(skin='#b5835e', kameez='#222831', shalwar='#2b313b', cap='hair', mustache='#161210',
                  brows='#161210', belly=0.2),
    'sitter1': dict(skin='#b88a66', kameez='#c8b28a', shalwar='#bba57c', cap='white_topi', beard='short_black',
                    brows='#161210', belly=0.8),
    'sitter2': dict(skin='#9d6c4c', kameez='#5b7f95', shalwar='#4f7085', cap='hair', mustache='#161210',
                    brows='#161210', belly=0.4),
    'chaiwala': dict(skin='#9a6646', kameez='#a3412c', shalwar='#e0d8c4', cap='hair', mustache='#161210',
                     brows='#161210', belly=0.9, scarf='#f2f2f2'),
    'walker': dict(skin='#c29270', kameez='#6d4c8d', shalwar='#5f4279', cap='white_topi', beard='short_black',
                   brows='#161210', belly=0.3),
}

BUILD = os.environ.get('EP_BUILD', '')
SIDEWALK_Z = 0.1
STALL = (4.6, -45.0)
GUTTER = (1.5, -27.6)
JUMP_HOLE = (1.5, -24.9)
TRIP_HOLE = (2.4, -52.8)


def world_pos(ob, frame):
    bpy.context.scene.frame_set(frame)
    return ob.matrix_world.translation.copy()


def droplets(name, origin, n, f0, f1, spread, up, color, r=0.03, seed=0, direction=(0, 0, 0), gravity=9.8):
    import random
    rnd = random.Random(seed)
    m = C.mat(name, color)
    for i in range(n):
        ob = C.sphere(f'{name}{i}', r * rnd.uniform(0.6, 1.3), origin, m=m, seg=5, rings=3, coll='FX')
        vx = direction[0] + rnd.uniform(-spread, spread)
        vy = direction[1] + rnd.uniform(-spread, spread)
        vz = up * rnd.uniform(0.6, 1.2) + direction[2]
        C.key_hide(ob, 1, True)
        C.key_hide(ob, f0, False)
        for f in range(f0, f1 + 1, 2):
            t = (f - f0) / S.FPS
            z = origin[2] + vz * t - 0.5 * gravity * t * t
            C.key_loc(ob, f, (origin[0] + vx * t, origin[1] + vy * t, max(0.02, z)))
        C.key_hide(ob, f1 + 1, True)


def build(preview=False):
    C.clear_scene()
    scene = bpy.context.scene
    timing = json.load(open(os.path.join(BUILD, 'timing.json')))
    steps = []

    # ---------------------------------------------------------------- characters (built first: faster)
    chacha = CH.build_person('chacha', CH.CHACHA_PHOTO)   # the user's photo as the face
    npcs = {k: CH.build_person(k, cfg) for k, cfg in NPC.items()}

    # ---------------------------------------------------------------- environment
    st = E.build_street(seed=11, special={(1, 7): 'chai', (1, -45): 'bunkebab'})
    P.chai_hotel_props(5.3, 5.2)
    P.pothole('jumphole', *JUMP_HOLE, r=0.9)
    P.gutter('gutter', *GUTTER)
    P.pothole('triphole', *TRIP_HOLE, r=0.5)
    stall_sign = T.sign('cart', 'بن کباب', 'SPECIAL BUN KEBAB', '#b91c1c', seed=2)
    P.bun_kebab_stall('stall', STALL[0], STALL[1], 0, stall_sign)
    C.box('crates_a', (0.55, 0.55, 0.6), (4.6, -46.75, 0.4), m=C.mat('crate_wood', '#a0743c'), coll='Props')
    plate = C.cyl('plate', 0.12, 0.02, (4.25, -45.0, 1.065), m=C.mat('plate', '#f0f0f0'), verts=10, coll='Props')
    last_bun = P.bun_kebab('last_bun', (4.25, -45.0, 1.11))
    street_tex = T.street_sign('burns', 'BURNS ROAD', 'برنس روڈ')
    C.cyl('stsign_pole', 0.04, 3.2, (4.3, -40.5, 1.6), m=C.mat('pole_green', '#2b5d34'), verts=6, coll='Props')
    C.plane('stsign', 1.4, 0.52, (4.3, -40.5, 3.1), rot=(90, 0, -90), m=C.mat('streetsign', '#0d6b2f', image=street_tex), coll='Props')
    C.plane('stsign_b', 1.4, 0.52, (4.32, -40.5, 3.1), rot=(90, 0, 90), m=C.mat('streetsign', '#0d6b2f', image=street_tex), coll='Props')
    # parked stuff for life
    V.motorbike('parked_bike1', (-5.0, -8, SIDEWALK_Z), heading=70, color='#1b4fa0')
    V.motorbike('parked_bike2', (-5.2, -34, SIDEWALK_Z), heading=110, color='#c41a1a')
    V.rickshaw('parked_rick', (3.2, -60, 0), heading=10, color='#2a2a2a')

    # ---------------------------------------------------------------- vehicles
    bus = V.minibus('bus', (-1.6, 22, 0), art_tex=T.bus_side())
    V.drive(bus, [(60, (-1.6, 24, 0), 0), (210, (-1.6, -48, 0), 0)])
    rick = V.rickshaw('rick', (-3.3, -60, 0), heading=180, color='#1e8f3a')
    V.drive(rick, [(120, (-3.3, -62, 0), 180), (260, (-3.3, 6, 0), 180)])
    bike = V.motorbike('bike', (3.0, 16, 0))
    V.drive(bike, [(80, (2.9, 18, 0), 0), (190, (3.0, -45, 0), 0)])

    # riders / conductor / roof passengers are parented to their vehicles
    def mount(actor, parent, loc, heading, pose, f0=1, f1=S.FRAMES):
        actor.rig.parent = parent
        A.hold(actor, f0, f1, pose, *loc, heading=heading)

    mount(npcs['rider'], bike['root'], (0, 0.25, -0.12), 0, A.RIDE)
    mount(npcs['conductor'], bus['root'], (1.3, -2.3, 0.3), 25, A.HANG)
    mount(npcs['roof1'], bus['root'], (0.45, 0.4, 1.95), 0, A.SIT)
    mount(npcs['roof2'], bus['root'], (-0.5, 1.4, 1.95), 15, dict(A.SIT, **{'upperarm.R': (-150, 0, 30)}))
    t3 = timing['l3']
    A.talk(npcs['conductor'], t3['start'], t3['env'], gain=1.3)
    for k, f in enumerate(range(t3['start'], t3['end'], 8)):  # waving arm while shouting
        npcs['conductor'].rot(f, 'upperarm.L', (-80 - 40 * (k % 2), 0, -80))

    # chai hotel NPCs
    A.hold(npcs['sitter1'], 1, S.FRAMES, A.SIT, 5.9, 3.9, SIDEWALK_Z - 0.33, heading=-120)
    C.box('seat_s1', (0.45, 0.45, 0.05), (5.95, 3.95, 0.57), m=C.mat('chair_#1f5fbf', '#1f5fbf'), coll='Props')
    A.hold(npcs['sitter2'], 1, S.FRAMES, dict(A.SIT, **{'upperarm.R': (-60, 0, 10), 'forearm.R': (-90, 0, 0)}),
           5.5, 9.6, SIDEWALK_Z - 0.33, heading=180)
    A.hold(npcs['chaiwala'], 1, S.FRAMES, dict(A.IDLE, **{'upperarm.R': (-50, 0, 0), 'forearm.R': (-40, 0, 0)}),
           6.0, 3.0, SIDEWALK_Z, heading=150)
    A.locomote(npcs['walker'], [(1, -5.3, -30, SIDEWALK_Z), (S.FRAMES, -5.4, 8, SIDEWALK_Z)], period=18, style='walk')
    A.expression(npcs['sitter1'], 1, 'happy')

    # ---------------------------------------------------------------- CHACHA performance
    ch = chacha
    ch.face_range = (1, S.FRAMES)
    URDU = {lid: urdu for lid, spk, start, urdu, roman in S.LINES}
    X0, Y0, Z0 = 4.3, 3.8, SIDEWALK_Z
    cup = P.chai_cup('chacha_cup', (0, 0, 0))
    cup_world = None
    # hand.R bone tail sits at the wrist; place cup in the palm
    ch.rig.location = (0, 0, 0)
    bpy.context.view_layer.update()
    cup.location = (-0.30, -0.06, 0.80)
    C.set_bone_parent(cup, ch.rig, 'hand.R')

    # Hook: sipping -> spit take -> shock -> "BHAAGO!"
    A.hold(ch, 1, 10, A.SIP, X0, Y0, Z0, 0)
    ch.pose(12, dict(A.SIP, spine=(-12, 0, 0), head=(-15, 0, 0)))
    A.expression(ch, 1, 'neutral')
    A.expression(ch, 10, 'neutral')
    A.expression(ch, 13, 'shock')
    ch.pose(16, dict(A.SIP, spine=(14, 0, 0), head=(18, 0, 0)))   # spit forward
    ch.pose(22, A.SHOCK)
    A.hold(ch, 23, 46, A.SHOCK, X0, Y0, Z0, 0)
    ch.pose(52, dict(A.SHOCK, spine=(20, 0, 0), **{'upperarm.L': (-100, 0, -10), 'upperarm.R': (-100, 0, 10)}))
    ch.pose(58, dict(A.IDLE, spine=(-8, 0, 0), **{'thigh.L': (-30, 0, 0), 'shin.L': (40, 0, 0)}))
    ch.at(58, X0, Y0, Z0, 0)
    A.expression(ch, 50, 'shock')
    A.expression(ch, 58, 'angry')
    t1 = timing['l1']
    A.talk(ch, t1['start'], t1['env'], gain=1.2, text=URDU['l1'])
    droplets('chai_spray', (X0, Y0 - 0.25, Z0 + 1.6), 14, 14, 30, 0.6, 1.0, '#9c5a26', r=0.025, seed=1,
             direction=(0, -3.2, 0))

    # Run: chai hotel -> street -> towards Burns Road
    run1 = [(60, X0, Y0, Z0), (70, 2.4, 2.2, 0), (150, 1.6, -12.5, 0), (205, 1.5, -22.4, 0), (216, 1.5, -23.6, 0)]
    A.locomote(ch, run1, period=10, style='run', steps=steps)
    t2 = timing['l2']
    A.talk(ch, t2['start'], t2['env'], gain=1.2, nod=False, text=URDU['l2'])
    A.expression(ch, 96, 'angry')
    A.expression(ch, 150, 'neutral')

    # Slow-mo jump over the pothole
    j0, j1 = 216, 276
    for f in range(j0, j1 + 1, 2):
        t = (f - j0) / (j1 - j0)
        y = -23.6 + (-26.9 + 23.6) * t
        z = 4 * 1.25 * t * (1 - t)
        ch.at(f, 1.5, y, z, 0, pitch=10 * math.sin(math.pi * t))
    ch.pose(j0, A.JUMP)
    ch.pose(232, A.FLAIL_A)
    ch.pose(246, A.JUMP)
    ch.pose(258, A.FLAIL_A)
    ch.pose(272, dict(A.JUMP, **{'thigh.R': (-40, 0, 0), 'shin.R': (50, 0, 0)}))
    A.expression(ch, j0, 'happy')
    A.expression(ch, 262, 'happy')
    # proud landing pose, then one step... into the open gutter
    victory = dict(A.IDLE, **{'upperarm.L': (-20, 0, -150), 'upperarm.R': (-20, 0, 150), 'forearm.L': (0, 0, 0),
                              'forearm.R': (0, 0, 0), 'spine': (-10, 0, 0)})
    ch.pose(278, victory)
    ch.at(278, 1.5, -26.9, 0, 0)
    ch.pose(282, victory)
    ch.at(282, 1.5, -26.95, 0, 0)
    ch.at(285, GUTTER[0], GUTTER[1], 0.0, 0)
    ch.pose(285, dict(victory, **{'thigh.L': (-40, 0, 0)}))
    A.expression(ch, 284, 'happy')
    A.expression(ch, 287, 'shock')
    ch.at(290, GUTTER[0], GUTTER[1], -1.02, 0)
    ch.pose(290, A.SINK)
    A.hold(ch, 291, 334, A.SINK, GUTTER[0], GUTTER[1], -1.0, 0)
    A.expression(ch, 296, 'sad')
    t4 = timing['l4']
    A.talk(ch, t4['start'], t4['env'], gain=1.2, text=URDU['l4'])
    droplets('splash', (GUTTER[0], GUTTER[1], 0.3), 18, 286, 306, 1.6, 4.0, '#5a6633', r=0.05, seed=4)
    shalwar = bpy.data.materials['chacha_shalwar']
    shalwar.keyframe_insert('diffuse_color', frame=287)
    shalwar.diffuse_color = (*C.srgb_to_linear(C.hexcol('#5d5a2c')), 1)
    shalwar.keyframe_insert('diffuse_color', frame=289)

    # Burns Road: arrive at the stall (muddy), then the deal
    arrive = [(335, 2.0, -36.5, 0), (356, 3.2, -43.6, 0), (362, 3.45, -45.0, SIDEWALK_Z)]
    A.locomote(ch, arrive, period=10, style='run', steps=steps)
    ch.pose(364, A.IDLE)
    A.expression(ch, 335, 'neutral')
    A.hold(ch, 364, 486, A.IDLE, 3.45, -45.0, SIDEWALK_Z, heading=90)
    pant = 0
    for f in range(364, 436, 6):  # panting
        pant += 1
        ch.rot(f, 'spine', (10 + 6 * (pant % 2), 0, 0))
    A.expression(ch, 366, 'happy')
    t6 = timing['l6']
    ch.pose(440, A.IDLE)
    ch.pose(446, A.GIVE)
    ch.pose(486, A.GIVE)
    A.talk(ch, t6['start'], t6['env'], gain=1.2, text=URDU['l6'])
    note = P.money_note('rupee', loc=(-0.30, -0.08, 0.76))
    C.set_bone_parent(note, ch.rig, 'hand.R')
    C.key_hide(note, 1, True)
    C.key_hide(note, 440, False)
    C.key_hide(note, 606, True)
    # the cat steals it -> shock close-up
    A.expression(ch, 484, 'happy')
    A.expression(ch, 488, 'shock')
    ch.pose(490, A.SHOCK)
    A.hold(ch, 491, 600, A.SHOCK, 3.45, -45.0, SIDEWALK_Z, heading=90)
    t7 = timing['l7']
    A.talk(ch, t7['start'], t7['env'], gain=1.3, text=URDU['l7'])
    A.expression(ch, 556, 'angry')
    # chase, trip, faceplant
    chase = [(604, 3.45, -45.0, SIDEWALK_Z), (614, 2.7, -46.6, 0), (638, 2.45, -52.4, 0)]
    A.locomote(ch, chase, period=9, style='run', steps=steps)
    ch.at(642, 2.45, -53.0, 0.3, 0, pitch=50)
    ch.at(648, 2.45, -53.9, 0.16, 0, pitch=88)
    ch.pose(642, dict(A.FLAT, **{'thigh.R': (30, 0, 0)}))
    ch.pose(648, A.FLAT)
    A.expression(ch, 640, 'shock')
    A.hold(ch, 650, 686, A.FLAT, 2.45, -53.9, 0.16, 0, pitch=88)
    lift = dict(A.FLAT, neck=(-25, 0, 0), head=(-40, 0, 0))
    ch.pose(690, lift)
    A.hold(ch, 692, S.FRAMES, lift, 2.45, -53.9, 0.16, 0, pitch=88)
    A.expression(ch, 686, 'sad')
    t8 = timing['l8']
    A.talk(ch, t8['start'], t8['env'], gain=1.2, nod=False, text=URDU['l8'])

    # ---------------------------------------------------------------- vendor
    vd = npcs['vendor']
    A.hold(vd, 1, S.FRAMES, A.IDLE, 5.55, -45.0, SIDEWALK_Z, heading=-90)
    t5 = timing['l5']
    A.talk(vd, t5['start'], t5['env'], gain=1.2)
    A.expression(vd, 360, 'happy')
    point = dict(A.IDLE, **{'upperarm.L': (-70, 0, 10), 'forearm.L': (-20, 0, 0)})
    vd.pose(380, A.IDLE)
    vd.pose(386, point)
    vd.pose(426, point)
    vd.pose(432, A.IDLE)
    A.expression(vd, 484, 'happy')
    A.expression(vd, 490, 'shock')
    vd.pose(492, A.SHOCK)
    vd.pose(S.FRAMES, A.SHOCK)

    # ---------------------------------------------------------------- the cat
    cat = P.cat('cat', (4.6, -46.75, 0.7), heading=-90, fur='#e08a2e')
    croot = cat['root']
    C.key_loc(croot, 1, (4.6, -46.75, 0.7))
    C.key_rot(croot, 1, (0, 0, -90))
    C.key_loc(croot, 470, (4.6, -46.75, 0.7))
    C.key_rot(croot, 470, (0, 0, -90))
    for f in range(1, 470, 24):  # tail flicks while it waits
        C.key_rot(cat['tail'], f, (-35, 0, 25 * math.sin(f)))
    leap_h = A.heading_from(4.25 - 4.6, -45.0 + 46.75)
    C.key_rot(croot, 474, (0, 0, leap_h))
    for f in range(474, 487):
        t = (f - 474) / 12
        x = 4.6 + (4.25 - 4.6) * t
        y = -46.75 + (-45.2 + 46.75) * t
        z = 0.7 + (1.07 - 0.7) * t + 1.2 * t * (1 - t)
        C.key_loc(croot, f, (x, y, z))
    C.key_rot(croot, 486, (0, 0, leap_h))
    C.key_rot(croot, 496, (0, 0, 180))           # turns to the camera, bun in mouth
    C.key_loc(croot, 600, (4.25, -45.2, 1.07))
    C.key_rot(croot, 599, (0, 0, 180))
    C.key_rot(cat['head'], 486, (0, 0, 0))
    C.key_rot(cat['head'], 492, (8, 0, 18))       # smug head tilt at the camera
    C.key_rot(cat['head'], 540, (8, 0, 18))
    C.key_rot(cat['head'], 546, (0, 0, 0))
    for f in range(560, 600, 10):
        C.key_rot(cat['tail'], f, (-35, 0, 30 * math.sin(f * 0.5)))
    mouth_bun = P.bun_kebab('cat_bun', (0, -0.15, -0.05), parent=cat['head'], scale=0.75)
    C.hide_tree(mouth_bun, True, 1)
    C.hide_tree(mouth_bun, False, 486)
    C.hide_tree(last_bun, False, 1)
    C.hide_tree(last_bun, True, 486)
    # escape: hop down and scurry away, then sit and eat in front of the fallen hero
    esc = [(600, 4.25, -45.2, 1.07), (610, 3.0, -46.6, 0.0), (630, 3.3, -51.5, 0.0), (650, 3.1, -56.6, 0.0)]
    for f in range(600, 651):
        x, y, z = A.path_pos(esc, f)
        if f < 610:
            z += 0.5 * math.sin(math.pi * (f - 600) / 10)
        C.key_loc(croot, f, (x, y, z))
        nx, ny, _ = A.path_pos(esc, f + 1)
        if f < 650:
            C.key_rot(croot, f, (0, 0, A.heading_from(nx - x, ny - y)))
        for i, leg in enumerate(cat['legs']):
            C.key_rot(leg, f, (35 * math.sin(f * 1.6 + (i % 2) * math.pi + (i // 2) * 1.2), 0, 0))
    sit_h = A.heading_from(2.45 - 3.1, -55.5 + 56.6)
    C.key_rot(croot, 652, (0, 0, sit_h))
    C.key_rot(croot, S.FRAMES, (0, 0, sit_h))
    for i, leg in enumerate(cat['legs']):
        C.key_rot(leg, 652, (0, 0, 0))
    for f in range(660, S.FRAMES, 12):  # munching
        C.key_rot(cat['head'], f, (12, 0, 0))
        C.key_rot(cat['head'], f + 6, (-2, 0, 0))

    # ---------------------------------------------------------------- falling cup
    for ob in [cup] + list(cup.children_recursive):
        C.key_hide(ob, 1, False)
        C.key_hide(ob, 20, True)
    for a in (ch, vd, *npcs.values()):
        a.bake()
    cup_world = world_pos(cup, 19)
    fall = P.chai_cup('falling_cup', tuple(cup_world))
    C.hide_tree(fall, True, 1)
    C.hide_tree(fall, False, 20)
    for f in range(20, 35):
        t = (f - 20) / S.FPS
        z = max(Z0 + 0.05, cup_world.z - 0.5 * 9.8 * t * t)
        C.key_loc(fall, f, (cup_world.x + 0.3 * t, cup_world.y - 0.4 * t, z))
        C.key_rot(fall, f, (400 * t, 200 * t, 0))
    C.hide_tree(fall, True, 35)
    droplets('shards', (cup_world.x + 0.1, cup_world.y - 0.15, Z0 + 0.05), 10, 34, 46, 1.2, 1.5, '#f2efe6', r=0.02, seed=8)

    # ---------------------------------------------------------------- cameras
    shots = CAM.ShotList(scene)
    head = ch.rig
    shots.shot('s01_hook', 1, 62, [(1, (X0 - 0.05, Y0 - 1.35, Z0 + 1.68)), (62, (X0 + 0.15, Y0 - 1.1, Z0 + 1.66))],
               look=head, look_offset=(0, 0, 0.14), lens=26, lens_keys=[(1, 26), (16, 26), (22, 40), (46, 43), (54, 30)], shake=0.012)
    cam2, _ = shots.shot('s02_chase', 62, 150, [(62, (0.35, 4.6, 2.0)), (150, (0.2, 4.8, 2.1))], follow=head,
                         look=head, lens=24)
    cam2.constraints['Track To'].target.location = (0, -4.0, -0.5)
    shots.shot('s03_front', 150, 205, [(150, (0.5, -25.2, 0.6)), (205, (0.6, -25.5, 0.55))], look=head, lens=34)
    shots.shot('s04_side', 205, 290, [(205, (-3.2, -23.6, 1.1)), (290, (-3.2, -26.4, 1.0))], look=head, lens=22,
               lens_keys=[(205, 22), (282, 22), (290, 32)])
    shots.shot('s05_gutter', 290, 335, [(290, (1.55, -29.4, 0.55)), (335, (1.5, -28.9, 0.6))], look=head, lens=26,
               shake=0.01)
    shots.shot('s06_burns', 335, 362, [(335, (-1.8, -35.0, 5.5)), (362, (-0.6, -38.5, 3.0))],
               look_keys=[(335, (3.8, -44.0, 1.2)), (362, (3.9, -45.0, 1.4))], lens=22)
    shots.shot('s07_ots_vendor', 362, 436, [(362, (2.4, -43.9, 1.95)), (436, (2.45, -44.0, 1.92))],
               look=vd.rig, lens=28)
    shots.shot('s08_ots_chacha', 436, 472, [(436, (5.85, -45.7, 2.1)), (472, (5.8, -45.6, 2.1))],
               look=head, look_offset=(0, 0, 0.1), lens=30)
    shots.shot('s09_counter', 472, 505, [(472, (4.3, -43.8, 1.5)), (505, (4.3, -43.95, 1.45))],
               look_keys=[(472, (4.3, -45.2, 1.15)), (486, (4.25, -45.15, 1.2)), (505, (4.25, -45.2, 1.33))],
               lens=26, lens_keys=[(472, 26), (488, 26), (494, 62), (505, 66)])
    shots.shot('s10_shock', 505, 555, [(505, (4.35, -45.05, 1.85)), (555, (4.25, -45.0, 1.85))], look=head,
               look_offset=(0, 0, 0.16), lens=28, lens_keys=[(505, 28), (512, 36)], shake=0.015)
    shots.shot('s11_cat', 555, 600, [(555, (4.12, -44.3, 1.4)), (600, (4.18, -44.38, 1.36))],
               look_keys=[(555, (4.25, -44.95, 1.36)), (600, (4.25, -44.95, 1.34))], lens=34)
    shots.shot('s12_chase', 600, 668, [(600, (0.2, -38.0, 3.2)), (668, (0.6, -46.0, 2.4))],
               look=head, lens=24)
    shots.shot('s13_fail', 668, S.FRAMES, [(668, (0.7, -58.0, 1.5)), (S.FRAMES, (1.3, -57.3, 0.8))],
               look_keys=[(668, (2.75, -55.7, 0.35)), (S.FRAMES, (2.8, -55.9, 0.3))], lens=30)

    # ---------------------------------------------------------------- export tracking for the HUD minimap
    track = {}
    for f in range(1, S.FRAMES + 1, 3 if preview else 1):
        scene.frame_set(f)
        p = ch.rig.matrix_world.translation
        c = croot.matrix_world.translation
        b = bus['root'].matrix_world.translation
        track[f] = dict(p=[round(p.x, 2), round(p.y, 2), round(math.degrees(ch.rig.matrix_world.to_euler().z), 1)],
                        cat=[round(c.x, 2), round(c.y, 2)], bus=[round(b.x, 2), round(b.y, 2)])
    events = dict(steps=sorted(set(steps)), track=track, target=list(STALL),
                  lots=[[v[0], v[1], k[0]] for k, v in st.info['lots'].items()])
    with open(os.path.join(BUILD, 'events.json'), 'w') as fh:
        json.dump(events, fh)
    return scene


def render(scene, preview=False, frames=None):
    R.setup(scene, S.FRAMES, res=(270, 480) if preview else (1080, 1920), studio='outdoor.sl', exposure=0.6)
    out = os.path.join(BUILD, 'frames')
    f0, f1 = (1, S.FRAMES)
    if frames:
        f0, f1 = (int(v) for v in frames.split(':'))
    # Animation mode keeps the GPU context alive between frames (~40x faster
    # than calling render() per frame in background mode).
    scene.frame_start, scene.frame_end = f0, f1
    scene.frame_step = 3 if preview else 1
    scene.render.filepath = os.path.join(out, '')
    scene.render.use_file_extension = True
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    n = len(range(f0, f1 + 1, scene.frame_step))
    print(f'  rendered {n} frames in {time.time() - t0:.1f}s', flush=True)
    flat_face_pass(scene)


def flat_face_pass(scene):
    """Second pass: the photo face flat-lit (colours identical to the picture). Every other object is
    painted one key colour so it still hides the face; post.composite keys it out and blends the face."""
    face = bpy.data.objects.get('chacha_photoface')
    keep = set(face.children_recursive) if face else set()
    key = C.mat('flatpass_key', (1.0, 0.0, 1.0))
    for ob in scene.objects:
        if ob in keep or ob.type not in ('MESH', 'CURVE', 'FONT'):
            continue
        if not ob.material_slots:
            ob.data.materials.append(key)
        for slot in ob.material_slots:
            slot.link = 'OBJECT'
            slot.material = key
    sh = scene.display.shading
    sh.light = 'FLAT'
    sh.show_cavity = False
    sh.show_shadows = False
    scene.view_settings.exposure = 0.0
    scene.render.filepath = os.path.join(BUILD, 'flat', '')
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f'  flat face pass in {time.time() - t0:.1f}s', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--build', required=True)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--frames')
    ap.add_argument('--save-blend', action='store_true')
    a = ap.parse_args()
    BUILD = a.build
    t = time.time()
    sc = build(a.preview)
    print(f'  scene built in {time.time() - t:.1f}s, {len(bpy.data.objects)} objects', flush=True)
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD, 'ep01.blend'))
    render(sc, a.preview, a.frames)
