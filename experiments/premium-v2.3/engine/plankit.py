"""Small words for a shot plan, the same for every town from Berlin on. from plankit import *"""
import json, os
S = []; fade = lambda n=8: dict(enter='fade', len=n); push = dict(enter='push', len=6)
def ph(id, at, src, a, b, why, **k): S.append(dict(id=id, at=at, kind='photo', src=f'ph_{src}.jpg', **{'from': a, 'to': b}, exposure=k.pop('exposure', .5), why=why, **k))
def cl(id, at, clip, t, x, why, **k): S.append(dict(id=id, at=at, kind='clip', src=clip + '.webm', t=t, x=x, y=k.pop('y', .5), zoom=k.pop('zoom', [1.06, 1.1]), exposure=k.pop('exposure', .5), stab=k.pop('stab', 0), why=why, **k))
def mp(id, at, why): S.append(dict(id=id, at=at, kind='map', enter='push', len=6, why=why))
def save(f, gaps, **k):
    json.dump(dict(dict(sfx=[], beds=[], titles=[], marks={}, start=.6, gap=.28, pause=.28, tail=2.7, tempo={}, gaps=gaps, shots=S), **k), open(os.path.join(os.path.dirname(f), 'plan.json'), 'w'), indent=1, ensure_ascii=False); print(len(S), 'shots')
