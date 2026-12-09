"""Reusable animation behaviours for `character.Actor`.

Rig conventions (found by probing the rig):
  limbs (thigh/shin/upperarm/forearm): rot X negative = swing forward
  upperarm.L rot Z negative = raise sideways (R: positive)
  spine/neck/head rot X positive = lean forward, Y = twist, Z = side bend
  brow bone location Z = raise, rot Y (+ on L / - on R) = outer end up (angry)
"""
import math

REST = {b: (0, 0, 0) for b in ('hips', 'spine', 'neck', 'head', 'upperarm.L', 'upperarm.R', 'forearm.L',
                               'forearm.R', 'hand.L', 'hand.R', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R',
                               'foot.L', 'foot.R')}
IDLE = dict(REST, **{'upperarm.L': (0, 0, -4), 'upperarm.R': (0, 0, 4), 'forearm.L': (-12, 0, 0), 'forearm.R': (-12, 0, 0)})
SIT = dict(IDLE, **{'thigh.L': (-90, 0, 0), 'thigh.R': (-90, 0, 0), 'shin.L': (88, 0, 0), 'shin.R': (88, 0, 0),
                    'foot.L': (0, 0, 0), 'forearm.L': (-50, 0, 0), 'forearm.R': (-50, 0, 0)})
SIP = dict(IDLE, **{'upperarm.R': (-40, 0, 12), 'forearm.R': (-115, 0, 0), 'hand.R': (0, 0, 0)})
SHOCK = dict(IDLE, **{'upperarm.L': (-20, 0, -55), 'upperarm.R': (-20, 0, 55), 'forearm.L': (-60, 0, 0),
                      'forearm.R': (-60, 0, 0), 'spine': (-10, 0, 0), 'head': (-8, 0, 0)})
GIVE = dict(IDLE, **{'upperarm.R': (-75, 0, 0), 'forearm.R': (-10, 0, 0), 'spine': (6, 0, 0)})
JUMP = dict(REST, **{'thigh.L': (-75, 0, 0), 'shin.L': (20, 0, 0), 'thigh.R': (45, 0, 0), 'shin.R': (70, 0, 0),
                     'upperarm.L': (-160, 0, -20), 'upperarm.R': (-160, 0, 20), 'forearm.L': (-10, 0, 0),
                     'forearm.R': (-10, 0, 0), 'spine': (8, 0, 0), 'head': (-15, 0, 0)})
FLAIL_A = dict(JUMP, **{'upperarm.L': (-120, 0, -70), 'upperarm.R': (-170, 0, 50)})
SINK = dict(REST, **{'upperarm.L': (-30, 0, -80), 'upperarm.R': (-30, 0, 80), 'forearm.L': (-50, 0, 0),
                     'forearm.R': (-50, 0, 0), 'head': (-5, 0, 0)})
FLAT = dict(REST, **{'upperarm.L': (-170, 0, -10), 'upperarm.R': (-170, 0, 10), 'thigh.L': (0, 0, -8),
                     'thigh.R': (0, 0, 8), 'head': (-35, 0, 0)})
RIDE = dict(SIT, **{'thigh.L': (-80, 0, -12), 'thigh.R': (-80, 0, 12), 'shin.L': (60, 0, 0), 'shin.R': (60, 0, 0),
                    'upperarm.L': (-55, 0, -10), 'upperarm.R': (-55, 0, 10), 'forearm.L': (-30, 0, 0),
                    'forearm.R': (-30, 0, 0), 'spine': (15, 0, 0)})
HANG = dict(IDLE, **{'upperarm.R': (-180, 0, 15), 'forearm.R': (0, 0, 0), 'upperarm.L': (-60, 0, -70),
                     'forearm.L': (-20, 0, 0), 'thigh.L': (-20, 0, -15), 'spine': (0, 0, -12)})


def heading_from(dx, dy):
    return math.degrees(math.atan2(dx, -dy))


def path_pos(path, f):
    """path: [(frame, x, y[, z])] piecewise linear."""
    if f <= path[0][0]:
        p = path[0]
        return p[1], p[2], (p[3] if len(p) > 3 else 0.0)
    for a, b in zip(path, path[1:]):
        if a[0] <= f <= b[0]:
            t = (f - a[0]) / max(1e-6, b[0] - a[0])
            za = a[3] if len(a) > 3 else 0.0
            zb = b[3] if len(b) > 3 else 0.0
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, za + (zb - za) * t
    p = path[-1]
    return p[1], p[2], (p[3] if len(p) > 3 else 0.0)


def locomote(actor, path, period=10, style='run', heading=None, steps=None, f0=None, f1=None):
    """Bake a run/walk cycle along a path. style: 'run' (silly NPC sprint) | 'walk' | 'scurry'.
    Appends contact frames to `steps` for footstep sound effects."""
    f0 = path[0][0] if f0 is None else f0
    f1 = path[-1][0] if f1 is None else f1
    last_h = heading
    amp = {'run': 48, 'walk': 26, 'scurry': 35}[style]
    arm = {'run': 75, 'walk': 22, 'scurry': 30}[style]
    prev_s = 0
    for f in range(f0, f1 + 1):
        x, y, z = path_pos(path, f)
        nx, ny, _ = path_pos(path, f + 1)
        px, py, _ = path_pos(path, f - 1)
        dx, dy = nx - px, ny - py
        h = heading if heading is not None else (heading_from(dx, dy) if abs(dx) + abs(dy) > 1e-4 else last_h or 0)
        last_h = h
        ph = 2 * math.pi * (f - f0) / period
        s = math.sin(ph)
        bob = (0.07 if style == 'run' else 0.03) * abs(math.cos(ph))
        actor.at(f, x, y, z + bob, h)
        k = lambda v: max(0.0, v)
        actor.pose(f, {
            'thigh.L': (-amp * s, 0, 0), 'thigh.R': (amp * s, 0, 0),
            'shin.L': (10 + amp * 1.1 * k(math.sin(ph - 1.4)), 0, 0),
            'shin.R': (10 + amp * 1.1 * k(math.sin(ph - 1.4 + math.pi)), 0, 0),
            'foot.L': (0, 0, 0), 'foot.R': (0, 0, 0),
            # silly NPC arms: big straight pendulum swings, slightly out to the side
            'upperarm.L': (arm * s, 0, -12), 'upperarm.R': (-arm * s, 0, 12),
            'forearm.L': (-25 if style == 'run' else -10, 0, 0), 'forearm.R': (-25 if style == 'run' else -10, 0, 0),
            'spine': (14 if style == 'run' else 3, 6 * s, 0), 'neck': (0, 0, 0),
            'head': (-10 if style == 'run' else 0, -5 * s, 3 * s), 'hips': (0, -8 * s, 0),
        })
        if steps is not None and (prev_s < 0 <= s or prev_s > 0 >= s):
            steps.append(f)
        prev_s = s
    return last_h


def hold(actor, f0, f1, pose, x, y, z=0.0, heading=0.0, breathe=True, pitch=0.0):
    """Hold a pose: full pose keys only at both ends (so gestures keyed later
    in between still play), root keys and a subtle spine breathing."""
    actor.pose(f0, pose)
    actor.pose(f1, pose)
    sx, sy, sz = pose.get('spine', (0, 0, 0))
    for f in range(f0, f1 + 1, 4):
        actor.at(f, x, y, z, heading, pitch)
        if breathe and f0 < f < f1:
            actor.rot(f, 'spine', (sx + 1.5 * math.sin(f * 0.25), sy, sz))
    actor.at(f1, x, y, z, heading, pitch)


def talk(actor, start, env, gain=1.0, nod=True, text=None):
    """Lip sync: jaw + mouth from a per-frame loudness envelope.
    Actors with an acting face (photo face) get visemes from the line's phonemes instead."""
    if getattr(actor, 'face', None) is not None:
        actor.face_talk.append((start, list(env), gain, text))
        if nod:
            for i, e in enumerate(env):
                if i % 3 == 0:
                    e = min(1.0, e * gain)
                    actor.rot(start + i, 'neck', (4 * e * math.sin(i * 0.7), 5 * math.sin(i * 0.31), 0))
        return
    for i, e in enumerate(env + [0, 0]):
        f = start + i
        e = min(1.0, e * gain)
        actor.rot(f, 'jaw', (16 * e, 0, 0))
        actor.scale_part(f, 'mouth', 1.0 + 0.9 * e)
        if nod and i % 3 == 0:
            actor.rot(f, 'neck', (4 * e * math.sin(i * 0.7), 5 * math.sin(i * 0.31), 0))


def expression(actor, f, kind, ramp=3):
    """Facial expression keys at frame f (and a hold key ramp frames before)."""
    if getattr(actor, 'face', None) is not None:
        actor.face_expr.append((f, kind, ramp))
        return
    table = {
        'neutral': ((0, 0, 0), 0, 1.0, 1.0),
        'shock': ((0, 0, 0.035), 0, 1.4, 1.2),
        'angry': ((0, 0, -0.01), 22, 1.0, 1.0),
        'sad': ((0, 0, 0.01), -22, 0.9, 1.0),
        'happy': ((0, 0, 0.015), -8, 1.0, 1.1),
    }
    loc, tilt, eye, pupil = table[kind]
    for side, sgn in (('L', 1), ('R', -1)):
        actor.bloc(f, f'brow.{side}', loc)
        actor.rot(f, f'brow.{side}', (0, tilt * sgn, 0))
        actor.scale_part(f, f'eye.{side}', eye)
        actor.scale_part(f, f'pupil.{side}', pupil)
