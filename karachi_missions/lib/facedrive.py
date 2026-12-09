"""Drive an acting face (PhotoFace) from an episode's simple acting calls.

Episodes keep using `anim.expression(actor, frame, kind)` and `anim.talk(actor, start, env, text=...)`;
for actors with an acting face those calls are recorded on the actor and turned here into per-frame
shape-key layers: expression blends, phoneme visemes, automatic blinks and small eye glances.
"""
import math
import random
import subprocess

from . import face as FC

# episode expression names -> acting-face expression mix
KINDS = {
    'neutral': {},
    'happy': {'smile': 1.0},
    'shock': {'surprised': 1.0},
    'angry': {'angry': 1.0},
    'sad': {'sad': 1.0},
    'confused': {'confused': 1.0},
    'smug': {'smug': 1.0},
    'grin': {'grin': 1.0},
}


def sm(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def phonemes(text):
    if not text:
        return ''
    try:
        return subprocess.run(['espeak-ng', '-v', 'ur', '-q', '-x', text], capture_output=True,
                              text=True, timeout=20).stdout.strip()
    except Exception:
        return ''


def _expr_timeline(keys):
    keys = sorted(keys)

    def weights(f):
        w = {}
        for i, (kf, kind, ramp) in enumerate(keys):
            a = 1.0 if i == 0 and f >= kf - ramp else sm(kf - ramp, kf, f)
            if a <= 0:
                continue
            w = {k: v * (1 - a) for k, v in w.items()}
            for name, v in KINDS.get(kind, {}).items():
                w[name] = w.get(name, 0.0) + v * a
        return w
    return weights


def _visemes(talks):
    tracks = []
    for start, env, gain, text in talks:
        phon = phonemes(text)
        tr = FC.phoneme_track(phon, env, start) if phon else []
        tracks.append((start, start + len(env), env, gain, tr))

    def at(f):
        out = {}
        for a, b, env, gain, tr in tracks:
            if not (a - 3 <= f <= b + 3):
                continue
            i = int(f - a)
            loud = min(1.0, (env[i] if 0 <= i < len(env) else 0.0) * gain)
            if tr:
                for (s, e, vis, strength) in tr:
                    mid, half = (s + e) / 2, max(1.5, (e - s) * 0.85)
                    wgt = max(0.0, 1 - abs(f - mid) / half)
                    if wgt <= 0:
                        continue
                    for kk, vv in FC.VISEMES[vis].items():
                        out[kk] = max(out.get(kk, 0.0), vv * wgt * min(1.2, strength))
                out['open'] = out.get('open', 0.0) * (0.35 + 0.75 * loud)
            else:   # no phonemes: loudness-driven jaw with alternating shapes
                vis = 'AEOU'[(i // 4) % 4]
                for kk, vv in FC.VISEMES[vis].items():
                    out[kk] = max(out.get(kk, 0.0), vv * loud)
        return out
    return at


def _blinks(f0, f1, seed, talks, expr_keys):
    rnd = random.Random(seed)
    out, f = [], f0 + rnd.randint(10, 40)
    while f < f1:
        out.append(f)
        f += rnd.randint(55, 110)
    # people blink when their expression changes and when they start a line
    out += [kf - 1 for kf, kind, _ in expr_keys if kind not in ('shock',)]
    out += [s + 2 for s, *_ in talks]
    return sorted(set(out))


def _glances(f0, f1, seed):
    rnd = random.Random(seed + 7)
    keys, f = [(f0, 0.0, 0.0)], f0 + rnd.randint(30, 60)
    while f < f1:
        gx = rnd.choice([-1, 1, 0, 0]) * 1.0
        keys.append((f, gx, 0.0))
        f += rnd.randint(12, 24)
        keys.append((f, 0.0, 0.0))
        f += rnd.randint(60, 140)
    return keys


def bake(actor, f0, f1, seed=3):
    face = actor.face
    expr = _expr_timeline(actor.face_expr or [(f0, 'neutral', 1)])
    vis = _visemes(actor.face_talk)
    blinks = _blinks(f0, f1, seed, actor.face_talk, actor.face_expr)
    glances = _glances(f0, f1, seed)
    shock_frames = [kf for kf, kind, _ in actor.face_expr if kind == 'shock']

    # a shocked stare: no blinks for the first 40 frames after a shock
    blinks = [b for b in blinks if not any(0 <= b - s <= 40 for s in shock_frames)]

    def blink(f):
        v = 0.0
        for b in blinks:
            d = f - b
            if 0 <= d <= 5:
                v = max(v, math.sin(math.pi * d / 5))
        return v

    def gaze(f):
        gx = 0.0
        for (a, x0, _), (b, x1, _) in zip(glances, glances[1:]):
            if a <= f <= b:
                gx = x0 + (x1 - x0) * sm(a, a + 3, f)
        return gx

    def layer(f):
        c = {}
        for name, w in expr(f).items():
            for k, v in FC.EXPRESSIONS[name].items():
                c[k] = c.get(k, 0.0) + v * w
        if any(0 <= f - s <= 40 for s in shock_frames):   # eyes pop for the first moment of a shock
            c['lid_wide'] = 1.0
        v = vis(f)
        if v:
            for k in list(c):
                if k in ('open', 'wide', 'round', 'pucker', 'press', 'fv'):
                    c[k] *= 0.5
            for k, val in v.items():
                c[k] = c.get(k, 0.0) + val
        b = blink(f)
        c['blinkL'] = max(c.get('blinkL', 0.0), b)
        c['blinkR'] = max(c.get('blinkR', 0.0), b)
        c['gaze_x'] = gaze(f)
        return c

    face.bake(f0, f1, layer)
