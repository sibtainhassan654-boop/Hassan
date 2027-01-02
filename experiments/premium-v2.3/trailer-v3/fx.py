"""The camera and the light of the cinema trailer. Every shot is a move with depth, real motion blur, its own light, and a cut on the beat.
python trailer-v3/fx.py <plan.json> <work> [--only id,id] [--still id:0.5,...]   -> work/fx/<id>.mp4 (1920x1080, 24 pictures a second, 2.39:1)
Nothing is added to a place: photos are moved, lit and graded, clips are cut, slowed or sped up."""
import json, os, re, subprocess, sys
from multiprocessing import Pool
import cv2, numpy as np
P = json.load(open(sys.argv[1])); WORK = sys.argv[2]; A = sys.argv; FPS, BEAT = 24, .5; W, H, FULL = 1920, 804, 1080; E22 = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../premium-v2.2'); cv2.setNumThreads(1)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X0, Y0 = xx - W / 2 + .5, yy - H / 2 + .5; VIG = 1 - .55 * np.clip(np.hypot(X0 / 1180, Y0 / 700) - .42, 0, 1) ** 1.5
rng = np.random.default_rng(4); GRAIN = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) * .020 for _ in range(7)]
EASE = {'lin': lambda t: t, 'io': lambda t: t * t * (3 - 2 * t), 'out': lambda t: 1 - (1 - t) ** 3, 'in': lambda t: t ** 2.4}
LOOK = dict(  # mean light, contrast, saturation, shadows BGR, lights BGR, glow
    dark=(.172, .62, .66, (.022, .008, -.012), (-.045, .004, .05), .5), night=(.205, .5, .92, (.03, .01, -.012), (-.04, .01, .06), .8), cold=(.25, .52, .62, (.035, .012, -.012), (-.02, .01, .03), .45),
    epic=(.385, .46, 1.08, (.03, .006, -.018), (-.05, .01, .06), .55), gold=(.37, .46, 1.12, (.018, .004, -.006), (-.09, .012, .085), .7), map=(.27, .25, 1.05, (.01, 0, 0), (-.02, 0, .02), .6))
_onnx = None
def depth(im, src):
    global _onnx
    c = f"{WORK}/depth/{src.replace('/', '_')}.npy"; os.makedirs(WORK + '/depth', exist_ok=True)
    if not os.path.exists(c):
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = 2; _onnx = _onnx or ort.InferenceSession(E22 + '/../premium-v2/.work/models/depth/onnx/model.onnx', o, providers=['CPUExecutionProvider'])
        h, w = im.shape[:2]; k = 518 / min(h, w); sz = (round(w * k / 14) * 14, round(h * k / 14) * 14); x = (cv2.resize(im, sz, interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255 - [.485, .456, .406]) / [.229, .224, .225]
        d = _onnx.run(None, {_onnx.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]; d = np.clip((d - np.quantile(d, .01)) / (np.quantile(d, .99) - np.quantile(d, .01)), 0, 1); np.save(c, d.astype(np.float32))
    return np.load(c)
def path(src): return f"{WORK}/raw/{src}" if os.path.exists(f"{WORK}/raw/{src}") else f"{E22}/.work/{src}"
def load(s, T):
    if re.search(r'\.(webm|mp4)$', s['src']):
        sp = s.get('speed', [1, 1]); need = T * max(sp) + .3; f = path(s['src']); r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(s.get('t', 0)), '-i', f, '-t', str(need), '-vf', 'fps=60,scale=1920:1080', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
        return np.frombuffer(r, np.uint8).reshape(-1, 1080, 1920, 3), None
    im = cv2.imread(path(s['src'] + '.jpg')); h, w = im.shape[:2]; k = min(1, 3600 / max(h, w)); im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
    d = depth(im, s['src']) if s.get('deep', 1) else None
    return im, None if d is None else cv2.GaussianBlur(cv2.resize(d, (im.shape[1] // 4, im.shape[0] // 4)), (0, 0), 5)
def pose(s, t, T):
    """centre x, centre y, height of the window, roll, sideways step and dolly of the camera at second t"""
    a, b = np.array(s['a'], float), np.array(s.get('b', s['a']), float); u = min(1, max(0, t / T)); p = a + (b - a) * EASE[s.get('e', 'lin')](u); cx, cy, h = p; bx, by = cx, cy; r = np.interp(u, [0, 1], s.get('roll', [0, 0])); px = np.interp(u, [0, 1], s.get('par', [-.5, .5])) * .05; z = np.interp(u, [0, 1], s.get('dolly', [0, 1])) * .16
    k, o = s.get('in', ''), s.get('out', ''); e = np.exp(-max(t, 0) * 11); g = np.exp(-max(t, 0) * 17)
    if k == 'punch': h *= 1 - .30 * e
    if k == 'pull': h *= 1 + .0; z += .9 * e; h *= 1 - .18 * e
    if k == 'left': cx += .42 * h * g
    if k == 'right': cx -= .42 * h * g
    if k == 'up': cy += .34 * h * g
    if k == 'down': cy -= .34 * h * g
    if k == 'spin': r += 9 * g; h *= 1 - .25 * g
    v = min(1, max(0, (t - (T - .15)) / .15)) ** 2
    if o == 'zoom': h *= 1 - .55 * v
    if o == 'left': cx += .3 * h * v; h *= 1 - .3 * v
    if o == 'right': cx -= .3 * h * v; h *= 1 - .3 * v
    if o == 'up': cy += .25 * h * v; h *= 1 - .3 * v
    sh = s.get('shake', 0)
    if sh: q = sh * np.exp(-max(t, 0) * 6.5); cx += .016 * q * np.sin(t * 61 + 1); cy += .020 * q * np.sin(t * 73); r += .55 * q * np.sin(t * 47 + 2)
    return bx, by, h, r, px, z, cx - bx, cy - by
def view(im, D, p, half):
    cx, cy, h, r, px, z, ox, oy = p; ih, iw = im.shape[:2]; q = 2 if half else 1; X, Y = X0[::q, ::q], Y0[::q, ::q]; h = min(h, .97 * min(1.0, iw / ih * H / W)); k = H / (h * ih); w = h * ih * W / H / iw
    cx = np.clip(cx, w / 2, 1 - w / 2) + ox; cy = np.clip(cy, h / 2, 1 - h / 2) + oy  # only a whip may leave the picture, for a blink
    c, n = np.cos(np.radians(r)), np.sin(np.radians(r)); Xr, Yr = (X * c - Y * n), (X * n + Y * c); mx, my = cx * iw + Xr / k, cy * ih + Yr / k
    if D is not None:
        d = cv2.remap(D, (mx / 4).astype(np.float32), (my / 4).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) - .42; kk = k * (1 + z * d); mx, my = cx * iw + Xr / kk - px * d * h * ih * 1.6, cy * ih + Yr / kk
    return cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR if half or k > .9 else cv2.INTER_AREA if 0 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def frame(s, im, D, t, T):
    def at(t):
        if im.ndim == 4:
            a, b = s.get('speed', [1, 1]); u = t / T; ts = T * (a * u + (b - a) * u * u / 2); i = min(len(im) - 1, max(0, int(ts * 60))); return im[i]
        return im
    p0, p1 = pose(s, t, T), pose(s, t + .55 / FPS, T); ih, iw = (im.shape[1:3] if im.ndim == 4 else im.shape[:2]); k = H / (p0[2] * ih); mv = np.hypot((p1[0] - p0[0]) * iw * k, (p1[1] - p0[1]) * ih * k) + abs(p1[2] / p0[2] - 1) * 900 + abs(p1[3] - p0[3]) * 16; n = int(np.clip(mv / 7, 1, 16))
    if im.ndim == 4 and n < 3: n = 3
    half = n > 5; x = 0
    for j in range(n): tt = t + .55 / FPS * j / n; x = x + view(at(tt), D, pose(s, tt, T), half).astype(np.float32)
    x = x / (255 * n); return cv2.resize(x, (W, H), interpolation=cv2.INTER_LINEAR) if half else x
def grade(x, s, G, t, T, i):
    m, con, sat, sh, hi, glow = LOOK[s.get('look', 'epic')]; x = np.clip((x - G[0]) * G[1], 0, 1.6) ** G[2]; y = (x @ np.array([.0722, .7152, .2126], np.float32))[..., None]; x = y + (x - y) * sat; x = np.clip(x, 0, 1.25); c = np.clip(x, 0, 1); x = x + .62 * con * (c * c * (3 - 2 * c) - c)
    y = np.clip(x @ np.array([.0722, .7152, .2126], np.float32), 0, 1)[..., None]; x = x + (1 - y) ** 2 * np.array(sh, np.float32) + y * np.array(hi, np.float32)
    q = cv2.resize(np.clip(x - .62, 0, 1), (W // 4, H // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), 9) + .6 * cv2.GaussianBlur(q, (0, 0), 28); x = x + glow * cv2.resize(q, (W, H)) * np.array([.75, .95, 1.15], np.float32)
    v = VIG[..., None]
    if 'spot' in s:  # a light that finds the thing in the dark
        sx, sy, r0, r1 = s['spot']; u = EASE['out'](min(1, t / T * 1.15)); r = r0 + (r1 - r0) * u; v = v * (.05 + .95 * np.clip(1.25 - np.hypot((X0 / W - sx + .5), (Y0 / W - (sy - .5) * H / W)) / r, 0, 1) ** 1.3)[..., None]
    x = x * v * s.get('gain', 1); fi, fo = s.get('fade', [0, 0]); g = 1.0
    if fi: g *= min(1, t / fi) ** 1.5
    if fo: g *= min(1, max(0, T - t) / fo) ** 1.2
    fl = s.get('flash', 0); x = x * g + fl * np.exp(-t * 15) * np.array([.72, .9, 1.0], np.float32); x = x + GRAIN[i % 7][..., None] * (.35 + np.sqrt(np.clip(y, 0, 1)))
    x = np.where(x > .68, .68 + .32 * (1 - np.exp(-(x - .68) / .34)), x)  # bright parts roll off like film
    return np.clip(x, 0, 1)
def levels(s, im, D, T):
    z = [frame(s, im, D, u * T, T)[::6, ::6] for u in (.3, .6, .9)]; x = np.concatenate([q.reshape(-1, 3) for q in z]); y = x @ np.array([.0722, .7152, .2126]); lo, hi = np.quantile(y, .006), np.quantile(y, .99); g = .88 / max(.12, hi - lo * .8); g = min(g, 3.2); lo *= .6; y = np.clip((y - lo) * g, 1e-4, 1); m = LOOK[s.get('look', 'epic')][0]; gm = 1.0
    for _ in range(12): gm *= np.log(m) / np.log(max(1e-3, (y ** gm).mean())) if (y ** gm).mean() < .999 else 1
    return lo, g, float(np.clip(gm, .55, 2.6))
def make(s):
    T = s['len'] * BEAT; key = json.dumps(s, sort_keys=True) + str(CODE); n = round(T * FPS); im, D = load(s, T); ih, iw = im.shape[1:3] if im.ndim == 4 else im.shape[:2]; hm = .97 * min(1.0, iw / ih * H / W); big = max(s['a'][2], s['b'][2]); k = min(1, hm / big); s['a'] = [*s['a'][:2], s['a'][2] * k]; s['b'] = [*s['b'][:2], s['b'][2] * k]; G = levels(s, im, D, T); out = f"{WORK}/fx/{s['id']}.mp4"
    st = [q.split(':') for q in A[A.index('--still') + 1].split(',')] if '--still' in A else None
    if st:
        for a, u in st:
            if a == s['id']: cv2.imwrite(f"{WORK}/fx/{a}_{u}.jpg", (grade(frame(s, im, D, float(u) * T, T), s, G, float(u) * T, T, 0) * 255).astype(np.uint8))
        return s['id']
    if os.path.exists(out + '.key') and open(out + '.key').read() == key: return s['id'] + ' =' 
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', f'pad={W}:{FULL}:0:{(FULL - H) // 2}:black,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-g', '12', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], stdin=subprocess.PIPE)
    for i in range(n): t = i / FPS; w.stdin.write((grade(frame(s, im, D, t, T), s, G, t, T, i) * 255 + .5).astype(np.uint8).tobytes())
    w.stdin.close(); w.wait(); open(out + '.key', 'w').write(key); return f"{s['id']} {n} {[round(float(q), 2) for q in G]}"
CODE = hash(open(__file__).read()) if 0 else __import__('hashlib').sha1(open(__file__, 'rb').read()).hexdigest()[:8]
if __name__ == '__main__':
    os.makedirs(WORK + '/fx', exist_ok=True); S = P['shots']
    if '--only' in A: S = [s for s in S if s['id'] in A[A.index('--only') + 1].split(',')]
    if '--still' in A: ids = {q.split(':')[0] for q in A[A.index('--still') + 1].split(',')}; S = [s for s in S if s['id'] in ids]
    with Pool(int(A[A.index('--jobs') + 1]) if '--jobs' in A else 3) as p:
        for r in p.imap_unordered(make, S): print(r, flush=True)
