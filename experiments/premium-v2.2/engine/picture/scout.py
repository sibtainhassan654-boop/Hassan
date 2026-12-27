"""Finds the strongest moments in a long walking video, so that nobody has to pick seconds by feeling.
python scout.py measure <folder of small pieces> <cache dir> --piece 300        looks at every second
python scout.py pick <cache dir> --ask "a narrow old alley" --from 0 --to 3400  best moments for one line of the script
Measured per second: sharpness, light, camera shake, turning, how alike it is to other moments, what is in it (CLIP).
A moment is refused when it is blurred, too dark, burnt out, turning fast, or the camera looks at the ground or a wall."""
import argparse, glob, os, sys, subprocess, json
import numpy as np, cv2
a = argparse.ArgumentParser(); a.add_argument('what'); a.add_argument('p1'); a.add_argument('p2', nargs='?'); a.add_argument('--piece', type=float, default=300); a.add_argument('--ask', action='append', default=[]); a.add_argument('--from', dest='a', type=float, default=0); a.add_argument('--to', dest='b', type=float, default=1e9); a.add_argument('--n', type=int, default=8); a.add_argument('--sheet'); a = a.parse_args()
W, H, R = 426, 240, 6
CLIP = 'openai/clip-vit-base-patch32'
def one(job):
    f, t0 = job; cv2.setNumThreads(1)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-threads', '1', '-i', f, '-vf', f'fps={R},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE); prev = None; rows, keep, mv, k = [], [], [], 0
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        im = np.frombuffer(b, np.uint8).reshape(H, W, 3); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        if prev is not None:
            q = cv2.goodFeaturesToTrack(prev, 120, .01, 8); d = (0, 0, 0)
            if q is not None:
                n, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, q, None); ok = st[:, 0] == 1
                if ok.sum() > 12:
                    m, _ = cv2.estimateAffinePartial2D(q[ok], n[ok])
                    if m is not None: d = (m[0, 2] + m[0, 0] * W / 2 + m[0, 1] * H / 2 - W / 2, m[1, 2] + m[1, 0] * W / 2 + m[1, 1] * H / 2 - H / 2, np.hypot(m[0, 0], m[1, 0]) - 1)
            mv.append(d)
        prev = g
        if k % R == R // 2:
            c = g[:, 145:281]; rows.append([t0 + k / R, cv2.Laplacian(g, cv2.CV_32F).var(), g.mean(), (g < 12).mean(), (g > 248).mean(), im.reshape(-1, 3).std(0).mean()]); keep.append(im.copy())
        k += 1
    mv = np.array(mv + [mv[-1]]); out = []
    for i, r in enumerate(rows):
        w = mv[max(0, i * R - R):i * R + 2 * R]; s = np.abs(np.diff(w, axis=0)); out.append(r + [s[:, :2].mean(), np.abs(w[:, 0].mean()), w[:, 2].mean() * R])
    return np.array(out), np.array(keep)
if a.what == 'measure':
    from multiprocessing import Pool
    fs = sorted(glob.glob(a.p1 + '/p*.webm')); os.makedirs(a.p2, exist_ok=True)
    with Pool(4) as pool: r = pool.map(one, [(f, i * a.piece) for i, f in enumerate(fs)], chunksize=1)
    np.savez(a.p2 + '/scout.npz', m=np.concatenate([x[0] for x in r])); np.save(a.p2 + '/frames.npy', np.concatenate([x[1] for x in r])); print('seconds', sum(len(x[0]) for x in r)); sys.exit()
import torch
from transformers import CLIPModel, CLIPProcessor
torch.set_num_threads(4); M = CLIPModel.from_pretrained(CLIP).eval(); P = CLIPProcessor.from_pretrained(CLIP); nz = lambda x: x / x.norm(dim=-1, keepdim=True)
F = np.load(a.p1 + '/frames.npy', mmap_mode='r'); m = np.load(a.p1 + '/scout.npz')['m']; e = a.p1 + '/clip.npy'
def pooled(x): return x if torch.is_tensor(x) else x.pooler_output
if not os.path.exists(e):
    v = []
    with torch.inference_mode():
        for i in range(0, len(F), 64):
            x = P(images=[f[8:232, 101:325, ::-1] for f in F[i:i + 64]], return_tensors='pt', do_resize=False, do_center_crop=False); v.append(nz(pooled(M.get_image_features(**x))).numpy())
    np.save(e, np.concatenate(v))
V = np.load(e)
def text(ts):
    with torch.inference_mode(): return nz(pooled(M.get_text_features(**P(text=ts, return_tensors='pt', padding=True)))).numpy()
good, bad = text(['a beautiful cinematic travel photo of an old European town', 'stunning architecture, golden light', 'an award winning travel photograph']), text(['a boring empty wall', 'a blurry photo of the ground', 'a parked car', 'a construction site with fences', 'a crowd of people close to the camera', 'a shop advertisement sign'])
beauty = (V @ good.T).mean(1) - .6 * (V @ bad.T).max(1); z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
T, sharp, light, dark, burnt, colour, shake, turn, _ = m.T
bad = (sharp < np.percentile(sharp, 12)) | (light < 38) | (dark > .3) | (burnt > .25) | (shake > np.percentile(shake, 85)) | (turn > 9)
q = z(beauty) + .35 * z(np.log(sharp)) - .5 * z(shake) - .3 * z(turn) + .2 * z(colour); q = np.convolve(q, np.ones(3) / 3, 'same')
print(f'{len(T)} seconds, {bad.mean() * 100:.0f} % refused')
rows = []
for ask in a.ask or ['']:
    s = q + (2.2 * z((V @ text(['a photo of ' + ask]).T)[:, 0]) if ask else 0); s = np.where(bad | (T < a.a) | (T > a.b), -99, s); got = []
    for i in np.argsort(-s):
        if s[i] < -50 or len(got) == a.n: break
        if all(abs(T[i] - T[j]) > 9 and V[i] @ V[j] < .955 for j in got): got.append(i)
    print(f'{ask or "best"}:', ', '.join(f'{T[i]:.0f}s ({s[i]:.1f})' for i in got)); rows.append((ask, got))
if a.sheet:
    o = []
    for ask, got in rows:
        c = []
        for i in got: f = cv2.resize(F[i][:, 100:326], (226, 240)).copy(); cv2.putText(f, f'{T[i]:.0f}', (4, 234), 0, .7, (0, 255, 255), 2); c.append(f)
        while len(c) < a.n: c.append(np.zeros((240, 226, 3), np.uint8))
        b = np.hstack(c); cv2.putText(b, ask[:60], (4, 18), 0, .55, (80, 255, 80), 2); o.append(b)
    cv2.imwrite(a.sheet, np.vstack(o), [1, 85])
