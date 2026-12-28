"""Turns raw footage and photos into finished 1080x1920 shots (graded, stabilised, moving).

python shots.py <shots.json> <raw dir> <out dir> [--only id,id] [--proxy]
Each shot is cached: it is made again only when its recipe changes.
"""
import argparse, hashlib, json, os, subprocess, sys
import cv2, numpy as np
from grade import apply_match, look, match_params

W, H, FPS = 1080, 1920, 30
ap = argparse.ArgumentParser(); ap.add_argument('shots'); ap.add_argument('raw'); ap.add_argument('out'); ap.add_argument('--only'); ap.add_argument('--proxy', action='store_true')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
cv2.setNumThreads(4)
CODE = hashlib.sha1(b''.join(open(os.path.join(os.path.dirname(__file__), f), 'rb').read() for f in ('grade.py', 'shots.py'))).hexdigest()

def table(p, path):
    """match and look of this shot as one 3D LUT; FFmpeg applies it to every frame"""
    g = np.linspace(0, 1, 49, dtype=np.float32); b, gg, r = np.meshgrid(g, g, g, indexing='ij')
    x = apply_match(np.stack([r, gg, b], -1), p)
    if p.get('lift'):  # opens the shadows of a dark building without touching the sky
        y = (x @ np.array([.2126, .7152, .0722]))[..., None]; x = np.clip(x * (1 + p['lift'] * (1 - y) ** 3 * np.clip(y / .06, 0, 1)), 0, 1)
    o = look(x).reshape(-1, 3)
    with open(path, 'w') as f: f.write('LUT_3D_SIZE 49\n'); f.writelines('%.5f %.5f %.5f\n' % tuple(v) for v in o)
    return path

ease = lambda t, k='inout': t if k == 'linear' else (1 - (1 - t) ** 2 if k == 'out' else t * t * (3 - 2 * t))
mix = lambda u, v, t: u + (v - u) * t

def writer(path, lut, W=W, H=H):
    crf = '26' if a.proxy else '13'
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', f'lut3d=file={lut}:interp=tetrahedral,noise=alls=5:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', crf, '-g', '15', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', path], stdin=subprocess.PIPE)

def sharpen(img, amount):
    return cv2.addWeighted(img, 1 + amount, cv2.GaussianBlur(img, (0, 0), 1.6), -amount, 0) if amount else img

def read_clip(f, t0, dur, speed, fps_src=60):
    """30 even frames a second. The file is decoded at its own 60 and every second frame is taken by number:
    FFmpeg's fps=30 picks uneven frames here (steps of 1, 3, 2), and the walk jerks."""
    n = int(round(dur * FPS))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-i', f, '-t', str(dur * speed + .4), '-vf', f'fps={fps_src}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-'], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 1080, 1920, 3); k = np.round(np.arange(n) * fps_src * speed / FPS).astype(int)
    return fr[np.minimum(k, len(fr) - 1)]

def stabilise(fr, smooth):
    """camera path from tracked points, smoothed; returns one 2x3 matrix per frame"""
    g = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (960, 540)) for f in fr]
    path = [np.zeros(4)]
    for p, q in zip(g, g[1:]):
        pts = cv2.goodFeaturesToTrack(p, 400, .01, 12); d = np.zeros(4)
        if pts is not None:
            nx, st, _ = cv2.calcOpticalFlowPyrLK(p, q, pts, None, winSize=(25, 25)); ok = st.ravel() == 1
            if ok.sum() > 20:
                m, _ = cv2.estimateAffinePartial2D(pts[ok], nx[ok], ransacReprojThreshold=2)
                if m is not None: d = np.array([m[0, 2] * 2, m[1, 2] * 2, np.arctan2(m[1, 0], m[0, 0]), np.log(np.hypot(m[0, 0], m[1, 0]))])
        path.append(path[-1] + d)
    path = np.array(path); k = max(3, int(smooth * FPS)); x = np.arange(-2 * k, 2 * k + 1); w = np.exp(-.5 * (x / (k * .7)) ** 2); w /= w.sum()
    # mirror the ends through the end points, so the path does not sag there
    pad = 2 * k; idx = np.arange(1, pad + 1); L = len(path) - 1
    head = 2 * path[0] - path[np.minimum(idx, L)][::-1]; tail = 2 * path[-1] - path[np.maximum(L - idx, 0)]
    sm = np.stack([np.convolve(np.concatenate([head[:, i], path[:, i], tail[:, i]]), w, 'valid') for i in range(4)], 1)
    return sm - path

def do_clip(s, f, out):
    fr = read_clip(f, s['t'], s['dur'], s.get('speed', 1)); n = len(fr); SW, SH = 1920, 1080
    if s.get('turn'): fr = np.ascontiguousarray(np.rot90(fr, s['turn'], axes=(1, 2))); SW, SH = 1080, 1920; assert not s.get('stab', .8), 'a turned clip is drawn without the stabiliser'  # phone filmed on its side; -1 = clockwise
    cor = stabilise(fr, s.get('stab', 1.0)) if s.get('stab', .8) else np.zeros((n, 4))
    x0, x1 = s.get('x', [.5, .5]) if isinstance(s.get('x', .5), list) else (s['x'],) * 2 if 'x' in s else (.5, .5)
    y0, y1 = s.get('y', [.5, .5]) if isinstance(s.get('y', .5), list) else (s.get('y', .5),) * 2
    z0, z1 = s.get('zoom', [1.06, 1.10])
    ref = np.stack([cv2.resize(fr[i], (SW // 4, SH // 4)) for i in (0, n // 2, n - 1)]).astype(np.float32) / 255
    p = match_params(ref, s.get('exposure', .47), s.get('match', .8), s.get('sat', 1)); p['lift'] = s.get('lift', 0); wr = writer(out, table(p, out + '.cube'))
    for i in range(n):
        t = ease(i / max(1, n - 1), s.get('ease', 'linear')); z = mix(z0, z1, t) * H / SH
        cx, cy = mix(x0, x1, t) * SW, mix(y0, y1, t) * SH
        dx, dy, da, ds = cor[i]; q = np.exp(ds); ca, sa = np.cos(da) * q, np.sin(da) * q
        # stabilise around the picture centre, then frame
        A = np.array([[ca, -sa, 960 + dx - ca * 960 + sa * 540], [sa, ca, 540 + dy - sa * 960 - ca * 540], [0, 0, 1]])
        hw, hh = W / 2 / z, H / 2 / z
        cx, cy = np.clip(cx, hw, SW - hw), np.clip(cy, hh, SH - hh)
        F = np.array([[z, 0, W / 2 - z * cx], [0, z, H / 2 - z * cy], [0, 0, 1]])
        m = (F @ A)[:2]
        im = cv2.warpAffine(fr[i], m, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT_101)
        im = sharpen(im, s.get('sharp', .6))
        wr.stdin.write(im.tobytes())
    wr.stdin.close(); wr.wait(); return p

def do_rack(s, f, out):
    """Two real photos of the same station in one view: the nameboard close to the lens, a train behind it.
    First the board is sharp, then the focus moves to the train."""
    bg = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB); b = cv2.cvtColor(cv2.imread(os.path.join(a.raw, s['board'])), cv2.COLOR_BGR2RGB); n = int(round(s['dur'] * FPS)); q = np.array(s['quad'], np.float32)
    bw = s.get('boardWidth', 930); bh = int(bw * s['boardRatio']); plate = cv2.warpPerspective(b, cv2.getPerspectiveTransform(q, np.array([[0, 0], [2 * bw, 0], [2 * bw, 2 * bh], [0, 2 * bh]], np.float32)), (2 * bw, 2 * bh), flags=cv2.INTER_CUBIC)
    plate = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(plate), None, 5, 9, 5, 15)  # night photo: calm the colour noise
    D = cv2.GaussianBlur(depth(bg, os.path.splitext(os.path.basename(f))[0]), (0, 0), 7); ih, iw = bg.shape[:2]; A, B = np.array(s['from'], float), np.array(s['to'], float)
    p = match_params(cv2.resize(bg, (400, 400 * ih // iw), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, s.get('exposure', .44), s.get('match', .65), 1); p['lift'] = s.get('lift', 0); wr = writer(out, table(p, out + '.cube'))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = (xx + .5) / W - .5, (yy + .5) / H - .5
    for i in range(n):
        t = i / max(1, n - 1); cx, cy, ch = A + (B - A) * t; cw = ch * ih * W / H / iw; cx = np.clip(cx, cw / 2, 1 - cw / 2); cy = np.clip(cy, ch / 2, 1 - ch / 2)
        mx, my = ((cx + u * cw) * iw).astype(np.float32), ((cy + v * ch) * ih).astype(np.float32)
        d = cv2.remap(D, (mx / iw * D.shape[1]).astype(np.float32), (my / ih * D.shape[0]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        im = cv2.remap(bg, mx, (my - (d - .5) * (t - .5) * 2 * .03 * ch * ih).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
        r = ease(np.clip((t - s.get('rack', .52)) / .24, 0, 1)); far, near = 17 * (1 - r), 15 * r
        if far > .4: im = (cv2.GaussianBlur((im / 255) ** 2.2, (0, 0), far) ** (1 / 2.2)) * 255  # blur in light, so the lamps bloom
        z = 1 + .05 * t + .16 * r; w2, h2 = int(bw * z), int(bh * z); pl = cv2.resize(plate, (w2, h2), interpolation=cv2.INTER_AREA).astype(np.float32); m = np.ones((h2, w2), np.float32); g = 70
        pl = cv2.copyMakeBorder(pl, g, g, g, g, cv2.BORDER_REPLICATE); m = cv2.copyMakeBorder(m, g, g, g, g, cv2.BORDER_CONSTANT, value=0); m = cv2.GaussianBlur(m, (0, 0), max(.8, near))
        if near > .4: pl = cv2.GaussianBlur(pl, (0, 0), near)
        x, y = (W - w2) / 2 - g + 10 * t, s.get('boardY', 640) - h2 / 2 - g - 40 * t - 760 * r ** 1.6
        T = np.array([[1, 0, x], [0, 1, y]], np.float32); P1 = cv2.warpAffine(pl, T, (W, H)); M1 = cv2.warpAffine(m, T, (W, H))[..., None]
        sh = cv2.GaussianBlur(cv2.warpAffine(m, np.array([[1, 0, x + 6], [0, 1, y + 26]], np.float32), (W, H)), (0, 0), 24)[..., None]
        im = im * (1 - .45 * sh * (1 - r)); im = im * (1 - M1) + P1 * s.get('boardLight', .92) * M1
        wr.stdin.write(np.clip(im, 0, 255).astype(np.uint8).tobytes())
    wr.stdin.close(); wr.wait(); return p

_depth = None
def depth(img, key):
    """Depth Anything V2 Small (Apache-2.0): 0 = far, 1 = near, smoothed so buildings stay straight"""
    global _depth
    c = os.path.join(a.raw, 'depth', key + '.npy')
    if os.path.exists(c): return np.load(c)
    import onnxruntime as ort
    if _depth is None: _depth = ort.InferenceSession(os.path.join(a.raw, '..', 'models', 'depth', 'onnx', 'model.onnx'), providers=['CPUExecutionProvider'])
    h, w = img.shape[:2]; k = 518 / min(h, w); sz = (int(round(w * k / 14)) * 14, int(round(h * k / 14)) * 14)
    x = (cv2.resize(img, sz, interpolation=cv2.INTER_AREA).astype(np.float32) / 255 - [.485, .456, .406]) / [.229, .224, .225]
    d = _depth.run(None, {_depth.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    d = (d - np.quantile(d, .01)) / (np.quantile(d, .99) - np.quantile(d, .01)); d = np.clip(d, 0, 1)
    os.makedirs(os.path.dirname(c), exist_ok=True); np.save(c, d.astype(np.float32)); return d

def do_photo(s, f, out):
    W, H = s.get('size', [1080, 1920])
    img = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
    if 'rotate' in s:
        h, w = img.shape[:2]; img = cv2.warpAffine(img, cv2.getRotationMatrix2D((w / 2, h / 2), s['rotate'], 1.0), (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT_101)
    ih, iw = img.shape[:2]; n = int(round(s['dur'] * FPS))
    # crop windows: centre x, centre y and height as part of the picture; from -> to
    A, B = np.array(s['from'], float), np.array(s['to'], float)
    maxh = min(1.0, iw / ih * H / W)
    A[2], B[2] = min(A[2], maxh), min(B[2], maxh)
    par = s.get('parallax', 0)
    D = None
    if par:
        D = depth(img, os.path.splitext(os.path.basename(f))[0]); D = cv2.GaussianBlur(D, (0, 0), s.get('soft', 7))
    p = match_params(cv2.resize(img, (400, 400 * ih // iw), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, s.get('exposure', .46), s.get('match', .65), s.get('sat', 1))
    p['lift'] = s.get('lift', 0)
    # work on a picture that is a bit larger than needed: sharp, and no shimmering
    need = H / (min(A[2], B[2]) * ih); k = min(1.0, need * 1.25)
    if k < 1: img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    ih, iw = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = (xx + .5) / W - .5, (yy + .5) / H - .5
    wr = writer(out, table(p, out + '.cube'), W, H)
    for i in range(n):
        t = ease(i / max(1, n - 1), s.get('ease', 'inout')); cx, cy, ch = A + (B - A) * t
        # zoom in log space, so it feels constant
        ch = float(np.exp(mix(np.log(A[2]), np.log(B[2]), t))); cw = ch * ih * W / H / iw
        cx, cy = np.clip(cx, cw / 2, 1 - cw / 2), np.clip(cy, ch / 2, 1 - ch / 2)
        mx, my = ((cx + u * cw) * iw - .5).astype(np.float32), ((cy + v * ch) * ih - .5).astype(np.float32)
        if D is not None:
            d = cv2.remap(D, ((mx + .5) / iw * D.shape[1] - .5).astype(np.float32), ((my + .5) / ih * D.shape[0] - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            o = (t - .5) * 2; ax, ay = s.get('axis', [1, 0])
            mx = (mx - (d - .5) * o * par * ax * cw * iw).astype(np.float32); my = (my - (d - .5) * o * par * ay * ch * ih).astype(np.float32)
        im = cv2.remap(img, mx, my, cv2.INTER_LANCZOS4 if k == 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        wr.stdin.write(sharpen(im, s.get('sharp', .25)).tobytes())
    wr.stdin.close(); wr.wait(); return p

if __name__ == '__main__':
    for s in json.load(open(a.shots))['shots']:
        if 'src' not in s or (a.only and s['id'] not in a.only.split(',')): continue
        f = next(x for x in (os.path.join(a.raw, s['src']), os.path.join(a.raw, '..', 'hi', s['src'])) if os.path.exists(x)); out = f"{a.out}/{s['id']}.mp4"
        recipe = {k: v for k, v in s.items() if k not in ('note', 'why', 'at')}
        key = hashlib.sha1((json.dumps(recipe, sort_keys=True) + CODE + str(os.path.getsize(f)) + str(a.proxy)).encode()).hexdigest()
        if os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == key: continue
        import time; t = time.time()
        p = dict(photo=do_photo, clip=do_clip, rack=do_rack)[s['kind']](s, f, out); open(out + '.key', 'w').write(key)
        print(s['id'], round(time.time() - t, 1), 's', {k: np.round(v, 2).tolist() for k, v in p.items()}, flush=True)
