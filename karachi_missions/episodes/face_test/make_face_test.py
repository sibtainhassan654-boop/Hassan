"""FACE TEST - approve the face before the full episode is made.

Close-up of Chacha (reference photo mapped on a 3D head) on a blurred Karachi street:
blinks + eye darts -> head turn left/right -> smile -> angry -> confused -> 2 spoken lines.

    python3 episodes/face_test/make_face_test.py --preview   # 360x640 quick check
    python3 episodes/face_test/make_face_test.py             # 1080x1920 final test
Needs the reference photo at assets/reference/chacha_ref.jpg (git-ignored, personal data).
"""
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

PREVIEW = '--preview' in sys.argv
BUILD = os.path.join(ROOT, 'build', 'face_test' + ('_preview' if PREVIEW else ''))
OUT = os.path.join(ROOT, 'output', 'face_test' + ('_preview' if PREVIEW else '') + '.mp4')
FPS = 30
FLAT_MIX = 0.65   # share of the flat-lit (photo-true) face over the shaded one

LINES = [
    ('l1', 'استاد، سائیڈ دو! مشن چل رہا ہے!', 'Ustaad, side do! Mission chal raha hai!'),
    ('l2', 'یہ کراچی ہے یا ہارڈ موڈ؟', 'Yeh Karachi hai ya hard mode?'),
]


# ------------------------------------------------------------------------------------------ helpers
def sm(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def window(f, a, b, ramp=6):
    """1 inside [a, b] with smooth ramps."""
    return sm(a - ramp, a, f) * (1 - sm(b, b + ramp, f))


def blink_curve(f, frames, dur=5):
    v = 0.0
    for b in frames:
        d = f - b
        if 0 <= d <= dur:
            v = max(v, math.sin(math.pi * d / dur))
    return v


def keys_interp(table, f):
    """Piecewise smooth interpolation of [(frame, value)]."""
    if f <= table[0][0]:
        return table[0][1]
    for (f0, v0), (f1, v1) in zip(table, table[1:]):
        if f0 <= f <= f1:
            t = sm(0, 1, (f - f0) / max(1, f1 - f0))
            return v0 + (v1 - v0) * t
    return table[-1][1]


# ------------------------------------------------------------------------------------------ 1. voices
def make_voices():
    from lib import audio as A
    os.makedirs(BUILD, exist_ok=True)
    data = {}
    for key, urdu, roman in LINES:
        wav = os.path.join(BUILD, key + '.wav')
        sig = A.tts(urdu, 'chacha', wav)
        phon = subprocess.run(['espeak-ng', '-v', 'ur', '-q', '-x', urdu], capture_output=True, text=True).stdout.strip()
        data[key] = dict(sig=sig, env=A.envelope(sig), phon=phon, frames=int(math.ceil(len(sig) / A.SR * FPS)))
    return data


# ------------------------------------------------------------------------------------------ 2. timeline
def plan(voices):
    T = {}
    T['intro'] = (1, 30)
    T['blink'] = (31, 100)
    T['turn'] = (101, 180)
    T['smile'] = (181, 228)
    T['angry'] = (229, 282)
    T['confused'] = (283, 336)
    s1 = 346
    T['l1'] = (s1, s1 + voices['l1']['frames'])
    s2 = T['l1'][1] + 16
    T['l2'] = (s2, s2 + voices['l2']['frames'])
    T['end'] = T['l2'][1] + 34
    return T


LABELS = [('intro', 'FACE TEST'), ('blink', 'BLINK + EYES'), ('turn', 'HEAD TURN'), ('smile', 'SMILE'),
          ('angry', 'GUSSA (ANGRY)'), ('confused', 'CONFUSED'), ('l1', 'DIALOGUE 1'), ('l2', 'DIALOGUE 2')]


def face_layers(T, voices):
    from lib import face as FC
    E = FC.EXPRESSIONS
    tracks = {k: FC.phoneme_track(voices[k]['phon'], voices[k]['env'], T[k][0]) for k in ('l1', 'l2')}
    blinks = [8, 38, 66, 74, 112, 158, 190, 300, 352, 395, 430]
    blinks = [b for b in blinks] + [T['l2'][0] + 4, T['l2'][1] + 10]

    def expr_weights(f):
        w = {}
        w['grin'] = window(f, *T['smile'], ramp=6)
        w['angry'] = window(f, *T['angry'], ramp=5)
        w['confused'] = window(f, *T['confused'], ramp=6)
        # dialogue acting: line 1 excited (brows up), line 2 confused -> smug at the end
        w['surprised'] = 0.45 * window(f, T['l1'][0], T['l1'][1] - 4, ramp=4)
        w['confused'] += 0.7 * window(f, T['l2'][0] - 4, T['l2'][1] - 10, ramp=5)
        w['smug'] = window(f, T['l2'][1] - 4, T['end'], ramp=6)
        return w

    def visemes(f):
        out = {}
        for k, tr in tracks.items():
            a, b = T[k]
            if not (a - 3 <= f <= b + 3):
                continue
            env = voices[k]['env']
            for (s, e, vis, strength) in tr:
                mid, half = (s + e) / 2, max(1.5, (e - s) * 0.85)
                wgt = max(0.0, 1 - abs(f - mid) / half)
                if wgt <= 0:
                    continue
                for kk, vv in FC.VISEMES[vis].items():
                    out[kk] = max(out.get(kk, 0.0), vv * wgt * min(1.2, strength))
            i = int(f - a)
            loud = env[i] if 0 <= i < len(env) else 0.0
            out['open'] = max(out.get('open', 0.0), 0.0) * (0.35 + 0.75 * loud)
        return out

    def gaze(f):
        gx = keys_interp([(40, 0), (44, 1), (56, 1), (60, 0), (78, 0), (82, -1), (92, -1), (96, 0)], f)
        gy = keys_interp([(56, 0), (60, 0.6), (64, 0.6), (68, 0)], f)
        # eyes lead the head turns
        gx += keys_interp([(100, 0), (104, 1), (122, 1), (126, -1), (150, -1), (158, 0)], f)
        gx += 0.5 * window(f, *T['confused'], ramp=6)
        gy += 0.5 * window(f, *T['confused'], ramp=6)
        gx += -0.4 * window(f, T['l1'][0], T['l1'][0] + 20, ramp=3)
        gx += 0.5 * window(f, T['l2'][0] + 10, T['l2'][1] - 10, ramp=4)
        return max(-1, min(1, gx)), max(-1, min(1, gy))

    def layer(f):
        c = {}
        for name, w in expr_weights(f).items():
            if w <= 0:
                continue
            for k, v in E[name].items():
                c[k] = c.get(k, 0.0) + v * w
        vis = visemes(f)
        speaking = 1.0 if vis else 0.0
        for k, v in vis.items():
            c[k] = c.get(k, 0.0) * (1 - 0.5 * speaking) + v
        b = blink_curve(f, blinks)
        c['blinkL'] = c['blinkR'] = b
        gx, gy = gaze(f)
        c['gaze_x'] = c.get('gaze_x', 0) * 0.3 + gx
        c['gaze_y'] = c.get('gaze_y', 0) * 0.3 + gy
        for k in list(c):
            if k not in ('gaze_x', 'gaze_y', 'sway_x', 'sway_y'):
                c[k] = max(0.0, min(1.3, c[k]))
        return c

    return layer


def head_motion(T):
    """(yaw, tilt, nod) degrees per frame for the head bone; also used to drive beard sway."""
    yaw = [(0, 0), (100, 0), (110, 15), (124, 15), (138, -15), (152, -15), (164, 0),
           (T['l1'][0], 0), (T['l1'][0] + 8, -8), (T['l1'][0] + 24, 6), (T['l1'][1], 0),
           (T['l2'][0] + 6, 5), (T['l2'][1] - 6, 10), (T['end'], 0)]
    tilt = [(0, 0), (180, 0), (188, 6), (226, 6), (232, 0), (283, 0), (292, -13), (332, -13), (340, 0),
            (T['l2'][0], 0), (T['l2'][0] + 12, -9), (T['l2'][1] - 6, -9), (T['end'], 3)]
    nod = [(0, 0), (229, 0), (236, 9), (276, 9), (284, 0)]
    return (lambda f: keys_interp(yaw, f)), (lambda f: keys_interp(tilt, f)), (lambda f: keys_interp(nod, f))


# ------------------------------------------------------------------------------------------ 3. scene + render
def build_and_render(T, voices):
    import bpy
    from mathutils import Vector
    from lib import core as C, character as CH, environment as E, anim as AN
    C.clear_scene()
    sc = bpy.context.scene
    E.build_street(seed=11, special={(1, 7): 'chai', (1, -45): 'bunkebab'}, potholes=False)
    Y0 = -22.0
    ch = CH.build_person('chacha', CH.CHACHA_PHOTO, loc=(0, Y0, 0), heading=0)
    face = ch.face
    end = T['end']
    yaw, tilt, nod = head_motion(T)
    # body: idle with breathing; small talking gestures
    for f in range(1, end + 1, 2):
        br = math.sin(2 * math.pi * f / 70)
        pose = dict(AN.IDLE)
        pose['spine'] = (1.2 * br, 0, 0)
        y, t, n = yaw(f), tilt(f), nod(f)
        pose['neck'] = (0.4 * n, 0.35 * y, 0.3 * t)
        talking = window(f, *T['l1'], ramp=4) + window(f, *T['l2'], ramp=4)
        n_talk = 3 * math.sin(f * 0.55) * talking
        pose['head'] = (0.6 * n + n_talk, 0.65 * y, 0.7 * t)
        g1 = window(f, T['l1'][0] + 4, T['l1'][0] + 30, ramp=6)       # "side do!" hand wave
        pose['upperarm.R'] = (-40 * g1, 0, 4 + 30 * g1)
        pose['forearm.R'] = (-12 - 70 * g1 + 15 * g1 * math.sin(f * 0.9), 0, 0)
        g2 = window(f, T['l2'][0] + 6, T['l2'][1], ramp=6)              # palm up shrug
        pose['upperarm.L'] = (-25 * g2, 0, -4 - 20 * g2)
        pose['forearm.L'] = (-12 - 60 * g2, 0, 0)
        ch.pose(f, pose)
    ch.at(1, 0, Y0, 0, 0)
    ch.bake()
    # beard secondary motion: damped spring on the head yaw/nod velocity
    sway = {}
    px, vx, py_, vy = 0.0, 0.0, 0.0, 0.0
    for f in range(1, end + 1):
        ty = -(yaw(f) - yaw(f - 1)) * 0.25
        tn = -(nod(f) - nod(f - 1)) * 0.2 + (math.sin(f * 0.55) * 0.02 if face_talk(T, f) else 0)
        vx += (ty - px) * 0.35 - vx * 0.25
        px += vx
        vy += (tn - py_) * 0.35 - vy * 0.25
        py_ += vy
        sway[f] = (max(-1, min(1, px)), max(-1, min(1, py_)))
    base_layer = face_layers(T, voices)

    def layer(f):
        c = base_layer(f)
        c['sway_x'], c['sway_y'] = sway[f]
        return c
    face.bake(1, end, layer)
    # camera: close-up, slow push-ins
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 50
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 1.6
    tgt = bpy.data.objects.new('tgt', None)
    sc.collection.objects.link(tgt)
    cam.data.dof.focus_object = tgt
    tc = cam.constraints.new('TRACK_TO')
    tc.target = tgt
    tc.track_axis = 'TRACK_NEGATIVE_Z'
    tc.up_axis = 'UP_Y'
    dist = [(1, 1.45), (30, 1.2), (100, 1.15), (180, 1.2), (229, 1.05), (283, 1.05), (336, 1.15),
            (T['l1'][0], 1.15), (T['l1'][1], 1.05), (T['l2'][1], 0.98), (end, 1.02)]
    for f in list(range(1, end + 1, 3)) + [end]:
        d = keys_interp(dist, f)
        sh = 0.006 * math.sin(f * 0.21) + 0.004 * math.sin(f * 0.13)
        cam.location = (0.0 + sh, Y0 - d, 1.7 + 0.004 * math.sin(f * 0.17))
        cam.keyframe_insert('location', frame=f)
        tgt.location = (0, Y0 - 0.15, 1.6 + 0.05 * (1.2 - d))
        tgt.keyframe_insert('location', frame=f)
    from lib import render as R
    R.setup(sc, end, engine='WORKBENCH', res=(360, 640) if PREVIEW else (1080, 1920), fps=FPS,
            exposure=0.45, studio='outdoor.sl')
    sh = sc.display.shading
    try:
        sh.use_dof = True
    except Exception:
        pass
    sc.display.render_aa = '8' if not PREVIEW else 'FXAA'
    sc.render.filepath = os.path.join(BUILD, 'frames', '')
    os.makedirs(os.path.join(BUILD, 'frames'), exist_ok=True)
    bpy.ops.render.render(animation=True)
    # pass 2: the photo face alone, flat-lit, so its colours stay identical to the picture
    keep = set(face.objects())
    for ob in sc.objects:
        if ob not in keep and ob.type in ('MESH', 'CURVE', 'FONT'):
            ob.hide_render = True
    sc.display.shading.light = 'FLAT'
    sc.view_settings.exposure = 0.0
    sc.display.shading.show_cavity = False
    sc.display.shading.show_shadows = False
    sc.render.filepath = os.path.join(BUILD, 'flat', '')
    os.makedirs(os.path.join(BUILD, 'flat'), exist_ok=True)
    bpy.ops.render.render(animation=True)


def face_talk(T, f):
    return T['l1'][0] <= f <= T['l1'][1] or T['l2'][0] <= f <= T['l2'][1]


# ------------------------------------------------------------------------------------------ 4. overlay + audio + encode
def finish(T, voices):
    from PIL import Image, ImageDraw
    from lib import audio as A, post as P
    end = T['end']
    mix = A.Mix(end / FPS + 0.5)
    mix.add(A.ambience(end / FPS + 0.5), 0, gain=0.25)
    for k in ('l1', 'l2'):
        mix.add(voices[k]['sig'], T[k][0], gain=1.0)
    for k in ('blink', 'turn', 'smile', 'angry', 'confused'):
        mix.add(A.sfx_whoosh(0.35), T[k][0], gain=0.18)
    mix.add(A.sfx_dun_dun_dun(), T['angry'][0] + 4, gain=0.25)
    mix.add(A.sfx_boing(0.5), T['confused'][0] + 6, gain=0.3)
    wav = os.path.join(BUILD, 'mix.wav')
    mix.write(wav)
    comp = os.path.join(BUILD, 'comp')
    os.makedirs(comp, exist_ok=True)
    W, H = P.W, P.H
    sky = P.sky((W, H)).convert('RGB')
    for f in range(1, end + 1):
        src = os.path.join(BUILD, 'frames', f'{f:04d}.png')
        fr = Image.open(src).convert('RGBA').resize((W, H), Image.BICUBIC if PREVIEW else Image.LANCZOS)
        img = sky.copy()
        img.paste(fr, (0, 0), fr)
        flat = Image.open(os.path.join(BUILD, 'flat', f'{f:04d}.png')).convert('RGBA').resize((W, H), Image.BICUBIC if PREVIEW else Image.LANCZOS)
        fa = flat.getchannel('A').point(lambda v: int(v * FLAT_MIX))
        img.paste(flat.convert('RGB'), (0, 0), fa)
        img = img.convert('RGB')
        d = ImageDraw.Draw(img, 'RGBA')
        # header
        d.rectangle((0, 0, W, 150), fill=(0, 0, 0, 120))
        P.text(d, (W / 2, 52), 'KARACHI MISSIONS', 46, P.YELLOW, P.FONT_BI, 5)
        P.text(d, (W / 2, 110), 'FACE TEST  -  APPROVAL', 32, P.WHITE, P.FONT_B, 4)
        cur = None
        for key, lab in LABELS:
            a = T[key][0]
            if f >= a:
                cur = (key, lab, a)
        if cur:
            key, lab, a = cur
            pop = min(1.0, (f - a + 1) / 6)
            size = int(30 + 22 * pop)
            tw = P.font(P.FONT_B, size).getlength(lab) + 50
            d.rounded_rectangle((W / 2 - tw / 2, 178, W / 2 + tw / 2, 246), 14, fill=(230, 40, 40, 220))
            P.text(d, (W / 2, 212), lab, size, P.WHITE, P.FONT_B, 3)
        for key, urdu, roman in LINES:
            a, b = T[key]
            if a - 2 <= f <= b + 12:
                lines = P.wrap(roman, P.FONT_B, 56, 960)
                y = 1660 - (len(lines) - 1) * 36
                P.text(d, (W / 2, y - 64), 'CHACHA', 34, P.SPEAKER_COL['chacha'], P.FONT_B, 5)
                for i, line in enumerate(lines):
                    P.text(d, (W / 2, y + i * 70), line, 56, P.WHITE, P.FONT_B, 7)
        img.save(os.path.join(comp, f'{f:04d}.jpg'), quality=92)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(comp, '%04d.jpg'),
                    '-i', wav, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20' if not PREVIEW else '26',
                    '-preset', 'medium', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT],
                   check=True)
    print('wrote', OUT)


if __name__ == '__main__':
    import bpy  # noqa: F401  (registers bmesh etc.)
    v = make_voices()
    T = plan(v)
    print('timeline', T)
    if '--no-render' not in sys.argv:
        build_and_render(T, v)
    finish(T, v)
