"""The opening as a real camera move through one photo: sky, towers and roofs are separate layers.
python engine/dive.py <opening.json> <raw dir> <out dir> [frame,frame]
opening.json: photo, frames, dive (frame), focus [x, y], middle (what stands at 1010 px: [x, y] of the photo), scale (height of the photo in px), sky (blue or depth), horizon
Writes sky_###.jpg and front_###.webp (with transparency); the title stands between them in Remotion. Nothing is added to the picture, only moved and graded."""
import json, os, sys
import cv2, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
O = json.load(open(sys.argv[1])); src = f"{sys.argv[2]}/{O['photo']}.jpg"; dep = f"{sys.argv[2]}/depth/{O['photo']}.npy"; out = sys.argv[3]; N, dive = O['frames'], O['dive']; fx, fy = O['focus']; HZ = O.get('horizon', .47)
W, H = 1080, 1920; os.makedirs(out, exist_ok=True); cv2.setNumThreads(1)
im = cv2.imread(src).astype(np.float32) / 255; ih, iw = im.shape[:2]; D0 = np.load(dep); D = cv2.GaussianBlur(cv2.resize(D0, (iw, ih)), (0, 0), 9)
# sky mask: connected to the upper edge, smooth and blue; the edge follows the picture
small = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); u8 = (small * 255).astype(np.uint8); hsv = cv2.cvtColor(u8, cv2.COLOR_BGR2HSV)
col = cv2.GaussianBlur(small, (0, 0), 25); like = ((small[..., 0] > small[..., 2] + .06) & (hsv[..., 2] > 85)).astype(np.uint8)
edge = cv2.morphologyEx(cv2.cvtColor(u8, cv2.COLOR_BGR2GRAY), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); like[edge > 26] = 0; like[int(like.shape[0] * HZ):] = 0
if O.get('sky') == 'depth':  # clouds: far away and brighter than hills and stone
    ds = cv2.resize(D0, (small.shape[1], small.shape[0])); lum = cv2.cvtColor(u8, cv2.COLOR_BGR2GRAY); like = ((ds < O.get('far', .06)) & ((lum > O.get('light', 172)) | (small[..., 0] > small[..., 2] + .16))).astype(np.uint8); like[int(like.shape[0] * HZ):] = 0
_, lab = cv2.connectedComponents(like, connectivity=4); top = np.unique(lab[2]); top = top[top > 0]; big = max(top, key=lambda k: (lab == k).sum()); sky = np.isin(lab, [k for k in top if (lab == k).sum() > 4000] or [big]).astype(np.uint8)
sky = cv2.morphologyEx(sky, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); front = 1 - sky; rawf = cv2.resize(cv2.dilate(front, np.ones((5, 5), np.uint8)).astype(np.float32), (iw, ih)); rawf[int(ih * HZ):] = 1; n, lb, st, _ = cv2.connectedComponentsWithStats(front)
for k in range(1, n):
    if st[k, 4] < 900 and st[k, 1] + st[k, 3] < front.shape[0] * (HZ - .01): front[lb == k] = 0
A = cv2.resize(cv2.GaussianBlur(front.astype(np.float32), (0, 0), .8), (iw, ih)); A = np.clip((A - .35) / .4, 0, 1)
# the sky alone: filled behind the towers, longer to the top
QH = round(480 * ih / iw); q = cv2.resize(im, (480, QH)); m = cv2.dilate((cv2.resize(rawf, (480, QH), interpolation=cv2.INTER_AREA) > .02).astype(np.uint8), np.ones((9, 9))); hz = int(QH * HZ); s = cv2.inpaint((q[:hz] * 255).astype(np.uint8), m[:hz], 9, cv2.INPAINT_TELEA)
S = cv2.GaussianBlur(cv2.copyMakeBorder(s, 70, 40, 0, 0, cv2.BORDER_REPLICATE), (0, 0), 5); S = cv2.resize(S, (iw, int(S.shape[0] * iw / 480)), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255; sy0 = -70 * iw / 480
soft = cv2.GaussianBlur((1 - A)[..., None] * 1, (0, 0), 3); a0 = int(-sy0); hh = int(ih * HZ); w = np.clip(cv2.erode(1 - np.maximum(A, rawf), np.ones((17, 17)))[:hh], 0, 1); w = cv2.GaussianBlur(w, (0, 0), 6)[..., None]; S[a0:a0 + hh] = S[a0:a0 + hh] * (1 - w) + im[:hh] * w
def grade(x, warm=1.):
    y = x @ np.array([.0722, .7152, .2126], np.float32); x = np.clip((x - .5) * 1.13 + .5 - .015, 0, 1); t = np.clip((y - .35) / .5, 0, 1)[..., None]
    return np.clip(x * (1 + t * np.array([-.13, .02, .11], np.float32) * warm + (1 - t) * np.array([.07, .0, -.07], np.float32)), 0, 1)
im = grade(im); S = grade(S, .5) * np.array([1., .93, .86], np.float32); P = np.dstack([im * A[..., None], A])
base = O.get('scale', 1800) / ih; cx0, cy0 = O['middle'][0] * iw, (O['middle'][1] * ih if len(O['middle']) > 1 else ih - (1920 - 1010) / base)  # what stands at the middle of the picture (y 1010)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); io = lambda t: t * t * (3 - 2 * t)
def cam(f):
    a = f / dive; z = 1 + .075 * min(1, a) + .02 * max(0, a - 1); rise = 95 * min(1.3, a) ** 1.1; d = min(1.12, max(0, (f - dive) / (N - dive))); return z * np.exp(1.45 * d ** 2.1), rise, io(min(1, d * 1.15)), d
def layer(f):
    z, rise, g, d = cam(f); cx, cy = cx0 + (fx * iw - cx0) * g, cy0 + (fy * ih - cy0) * g; X, Y = xx - W / 2, yy - 1010
    dd = np.full((H, W), .5, np.float32)
    for _ in range(2):  # near things grow faster than far ones
        k = base * (1 + (z - 1) * (.5 + 1.0 * dd)); r = rise * (1 - g) * (.62 + .75 * dd); mx, my = cx + X / k, cy + (Y + r - rise * .0) / k; dd = cv2.remap(D, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    F = cv2.remap(P, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC if d < .2 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) * (my >= 0)[..., None]  # above the photo there is only sky
    ks = base * (1 + (z - 1) * .28); sx, syy = cx0 + 1.1 * f + (cx - cx0) * .3 + X / ks, cy0 + (cy - cy0) * .3 + (Y + rise * .18) / ks; B = cv2.remap(S, sx.astype(np.float32), (syy - sy0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return F, B
def one(f):
    n = 1 if f < dive else 15; F = B = 0
    for i in range(n): a, b = layer(f + (i / n - .5) * (1.0 if n > 1 else 0)); F, B = F + a / n, B + b / n
    al = np.clip(F[..., 3:], 0, 1); rgb = np.where(al > .003, F[..., :3] / np.maximum(al, .003), 0); v = 1 - .3 * np.clip(np.hypot((xx - 540) / 900, (yy - 900) / 1250) - .55, 0, 1)[..., None] ** 1.3
    if n == 1: rgb = rgb + .35 * (rgb - cv2.GaussianBlur(rgb, (0, 0), 1.5))
    Image.fromarray((np.clip(np.dstack([(rgb * v)[..., ::-1], al]), 0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{out}/front_{f:03d}.webp', quality=92, method=2)
    cv2.imwrite(f'{out}/sky_{f:03d}.jpg', (np.clip(B * v, 0, 1) * 255).astype(np.uint8), [1, 94])
F = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else range(N + 8)
with ThreadPoolExecutor(4) as ex: list(ex.map(one, F))
