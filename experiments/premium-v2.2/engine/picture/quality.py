"""Marks every finished shot, so weak pictures are found by number and not by chance.
python quality.py <shots.json> <raw dir> <shots dir> <report.json>
  pixels   source pixels per output pixel (1 = truly sharp, under .5 = too much zoom)
  detail   fine contrast that is really there; low = blurred
  shake    fast camera movement left after stabilising, in px per frame
  light    middle brightness; crushed / burnt = share of black and white
  blocks   compression blocks compared with their surroundings (1 = none)
  twin     the most similar other shot (CLIP, 1 = the same picture)
Weak shots are listed. Whether the place is right is checked by eye and noted in the plan ("why") and in ASSETS.md."""
import json, os, subprocess, sys
import cv2, numpy as np
Q, raw, out, rep = json.load(open(sys.argv[1]))['shots'], *sys.argv[2:5]; R, thumbs = [], []
for s in Q:
    f = f"{out}/{s['id']}.mp4"; c = cv2.VideoCapture(f); n, w, h = (int(c.get(k)) for k in (7, 3, 4)); fr = []
    for i in range(n):
        ok, x = c.read()
        if ok and i % max(1, n // 8) == 0: fr.append(x)
    src = next((p for p in (f"{raw}/{s.get('src')}", f"{raw}/../hi/{s.get('src')}") if os.path.exists(p)), None)
    if s['kind'] == 'clip': px = 1080 / (1920 * max(s.get('zoom', [1, 1])))
    else: H0 = cv2.imread(src).shape; px = min(min(s['from'][2], s['to'][2]) * H0[0], H0[1] / 1080 * 1920) / h
    g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) for x in fr]; m = g[len(g) // 2]
    det = float(np.mean([(cv2.GaussianBlur(x, (0, 0), 1) - cv2.GaussianBlur(x, (0, 0), 3)).std() / (x.std() + 8) for x in g])); dx = np.abs(np.diff(m, axis=1)).mean(0)
    k = 8 / px if px < 1 else 8; idx = np.round(np.arange(1, int(len(dx) / k)) * k).astype(int); idx = idx[idx < len(dx) - 2]; bl = float(dx[idx].mean() / (np.delete(dx, idx).mean() + 1e-6))
    c = cv2.VideoCapture(f); pv = None; mv = []
    for i in range(min(n, 45)):
        ok, x = c.read()
        if not ok: break
        y = cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (270, h * 270 // w)).astype(np.float32)
        if pv is not None: mv.append(cv2.phaseCorrelate(pv, y)[0])
        pv = y
    mv = np.array(mv); sh = float(np.abs(np.diff(mv, axis=0)).mean() * 4) if len(mv) > 2 else 0
    R.append(dict(id=s['id'], kind=s['kind'], pixels=round(px, 2), detail=round(det * 100, 1), shake=round(sh, 2), light=round(float(np.median(m)) / 255, 2), crushed=round(float((m < 8).mean()), 3), burnt=round(float((m > 250).mean()), 3), blocks=round(bl, 2))); thumbs.append(cv2.resize(fr[len(fr) // 2][:, :, ::-1], (224, 224)))
import torch
from transformers import CLIPModel, CLIPProcessor
torch.set_num_threads(4); M = CLIPModel.from_pretrained('openai/clip-vit-base-patch32').eval(); P = CLIPProcessor.from_pretrained('openai/clip-vit-base-patch32')
with torch.inference_mode(): v = M.get_image_features(**P(images=thumbs, return_tensors='pt')); v = v if torch.is_tensor(v) else v.pooler_output; v = (v / v.norm(dim=-1, keepdim=True)).numpy()
C = v @ v.T; np.fill_diagonal(C, 0)
weak = []
for r, c in zip(R, C):
    j = int(c.argmax()); r['twin'] = [R[j]['id'], round(float(c[j]), 2)]; b = [k for k, t in dict(pixels=r['pixels'] < .48, detail=r['detail'] < 5, shake=r['shake'] > 2.2, dark=r['light'] < .14 or r['crushed'] > .2, burnt=r['burnt'] > .3, blocks=r['blocks'] > 1.35, twin=c[j] > .96).items() if t]; r['weak'] = b
    if b: weak.append(f"{r['id']}: {', '.join(b)}")
json.dump(R, open(rep, 'w'), indent=1); K = lambda k, kind: np.round(np.median([r[k] for r in R if r['kind'] == kind]), 2)
print(len(R), 'shots; footage: pixels', K('pixels', 'clip'), 'detail', K('detail', 'clip'), '| photos: pixels', K('pixels', 'photo'), 'detail', K('detail', 'photo')); print('weak:', *(weak or ['none']), sep='\n  ')
