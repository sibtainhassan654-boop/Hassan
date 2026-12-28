"""timing.json -> shots.json (picture), maps.json (map lengths) and edit.json (Remotion)."""
import json, re, sys
T, maps, meta, work = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4]
FPS = 30; F = lambda t: round(t * FPS); S = T['shots']
norm = lambda w: re.sub(r"[^a-z0-9]", '', w.lower())
handle = lambda i: (S[i + 1].get('len', 10) + 2 if i + 1 < len(S) and S[i + 1].get('enter', 'cut') != 'cut' else 1)
# "sec" is a second of the long source video; pieces.json says which small file holds it
import os
PCS = json.load(open(os.path.join(os.path.dirname(sys.argv[3]), 'pieces.json'))) if os.path.exists(os.path.join(os.path.dirname(sys.argv[3]), 'pieces.json')) else {}
for i, s in enumerate(S):
    if 'sec' not in s: continue
    need = (s['frames'] + handle(i)) / FPS * s.get('speed', 1); fit = [(b - s['sec'], n) for n, (a, b) in PCS.items() if a <= s['sec'] and b >= s['sec'] + need + .1]
    if not fit: sys.exit(f"{s['id']}: no piece holds {s['sec']} to {s['sec'] + need:.1f}")
    n = max(fit)[1]; s['src'], s['t'] = n + '.webm', round(s['sec'] - PCS[n][0], 2)
# a strip (three pictures above each other) is three photos with their own size
PIC = []
for i, s in enumerate(S):
    if s['kind'] == 'map': continue
    if s['kind'] == 'strip': PIC += [dict(p, id=f"{s['id']}_{n}", kind='photo', frames=s['frames'] + handle(i) - 1, whole=True) for n, p in enumerate(s['panels'])]
    else: PIC.append(dict(s, frames=s['frames'] + handle(i) - 1))
json.dump(dict(shots=[{**{k: v for k, v in s.items() if k in ('id', 'kind', 'size', 'board', 'quad', 'boardWidth', 'boardRatio', 'boardY', 'rack', 'boardLight', 'src', 't', 'x', 'y', 'zoom', 'from', 'to', 'parallax', 'axis', 'speed', 'stab', 'turn', 'exposure', 'match', 'lift', 'sat', 'sharp', 'ease', 'soft', 'rotate')}, 'dur': (s['frames'] + 1) / FPS} for i, s in enumerate(PIC)]), open(work + '/shots.json', 'w'), indent=1)
M = {m['id']: m for m in maps['shots']}; mm = []
for i, s in enumerate(S):
    if s['kind'] != 'map': continue
    d = (s['frames'] + handle(i)) / FPS; m = dict(M[s['id']], dur=round(d, 4))
    # the walk has to arrive before the ring opens
    if 'walkT' in m and 'focus' in m: m['walkT'] = [m['walkT'][0], (s['frames'] / FPS - .16) / d]
    mm.append(m)
json.dump(dict(shots=mm), open(work + '/maps.json', 'w'), indent=1)

cues = []
for l in T['lines']:
    if l['id'] in meta.get('noSubtitles', []): continue  # the same words already stand on the picture as a title
    gold = [[norm(w) for w in g.split()] for g in l['gold']]; W = l['words']; n = [norm(w['w']) for w in W]; mark = [False] * len(W)
    for g in gold:
        for i in range(len(W) - len(g) + 1):
            if n[i:i + len(g)] == g:
                for k in range(len(g)): mark[i + k] = True
    # phrases: whole sentences first; long ones are cut into parts of similar length, at a comma if there is one near
    stop = lambda w: re.search(r'[.!?:]$', w) and w not in ('St.', 'Dr.')
    sent, cur, groups = [], [], []
    for i, w in enumerate(W):
        cur.append(i)
        if stop(w['w']): sent.append(cur); cur = []
    if cur: sent.append(cur)
    size = lambda g: len(' '.join(W[k]['w'] for k in g))
    def cut(g):
        if size(g) <= 40: groups.append(g); return
        def cost(m): x, y = size(g[:m]), size(g[m:]); return abs(x - y) - (16 if W[g[m - 1]]['w'].endswith(',') else 0) + (12 if W[g[m - 1]]['w'].lower() in ('the', 'a', 'an', 'of', 'to', 'in', 'for', 'this') else 0) + sum(25 for q in range(m - 1, m + 1) if mark[g[m - 1]] and mark[g[m]] and q == m)
        m = min(range(1, len(g)), key=cost); cut(g[:m]); cut(g[m:])
    for g in sent: cut(g)
    # a very short sentence joins its neighbour
    i = 0
    while i + 1 < len(groups):
        if size(groups[i]) + size(groups[i + 1]) < 26 and W[groups[i + 1][0]]['a'] - W[groups[i][-1]]['b'] < .5: groups[i] += groups.pop(i + 1)
        else: i += 1
    for i, g in enumerate(groups):
        a = W[g[0]]['a'] - .06; b = W[groups[i + 1][0]]['a'] - .06 if i + 1 < len(groups) else l['end'] + .28
        cues.append(dict(**{'from': F(a), 'to': F(b)}, words=[dict(text=W[k]['w'], gold=mark[k] or None, **{'from': F(W[k]['a'])}) for k in g]))
for a, b in zip(cues, cues[1:]): a['to'] = min(a['to'], b['from'])
for a, b in zip(cues, cues[1:]):  # nobody reads faster than about 22 signs a second: a quick phrase borrows from the next one
    need = max(21, round(len(' '.join(w['text'] for w in a['words'])) / 22 * FPS)); lack = need - (a['to'] - a['from'])
    if lack > 0:
        room = min(lack, max(0, b['from'] - a['to']) + min(12, max(0, (b['to'] - b['from']) - 40))); a['to'] += room; b['from'] = max(b['from'], a['to'])

k = T['marks']; loc = [t['start'] for t in T['titles']]
arrive = [(F(k['walk1']), 0)] + [(next(s['start'] for s in S if s['id'] == i), n) for i, n in meta['arrive']]
prog = [dict(frame=0, stop=0), dict(frame=max(1, arrive[0][0]), stop=0)]
for (f, n) in arrive[1:]: prog += [dict(frame=max(prog[-1]['frame'] + 1, f - 36), stop=n - 1), dict(frame=f + 2, stop=n)]
edit = dict(frames=T['frames'], audio='mix.wav', shots=[dict(id=s['id'], file=f"{'maps' if s['kind'] == 'map' else 'shots'}/{s['id']}.mp4", dur=s['frames'], map=(s['kind'] == 'map') or None, panels=[dict(file=f"shots/{s['id']}_{n}.mp4", h=p['size'][1]) for n, p in enumerate(s['panels'])] if s['kind'] == 'strip' else None, enter=s.get('enter', 'cut'), len=s.get('len', 10), origin=s.get('origin'), **{'from': s['start']}) for s in S],
    titles=[dict(dur=t['stop'] - t['start'], kicker=t.get('kicker'), name=t['name'], note=t.get('note'), **{'from': t['start']}) for t in T['titles']], cues=cues,
    place=[dict(to=F(k['place_end']), town=meta['town'], country=meta['country'], **{'from': 0})], tagline=dict(dur=F(k['tag_end']) - F(k['tag']), **{'from': F(k['tag'])}),
    summary=dict(meta['summary'], dur=F(k['sum_end']) - F(k['sum']), **{'from': F(k['sum'])}), end=dict(dur=T['frames'] - F(k['end']), ask=meta['ask'], credits=meta['credits'], creditsAt=F(k['credits']) - F(k['end']), **{'from': F(k['end'])}),
    progress=prog[1:], progressTo=F(k.get('walk_end', k['sum'])) - 4, mapCredit=meta['mapCredit'], noSubtitles=meta.get('noSubtitles', []), legs=[dict(dur=s['frames'], min=meta['legs'][s['id']][0], m=meta['legs'][s['id']][1], to=meta['legs'][s['id']][2], **{'from': s['start']}) for s in S if s['id'] in meta.get('legs', {})])
clean = lambda x: {a: clean(b) for a, b in x.items() if b is not None} if isinstance(x, dict) else [clean(b) for b in x] if isinstance(x, list) else x
json.dump(clean(edit), open(work + '/edit.json', 'w'), indent=1, ensure_ascii=False)
kind = {}
for s in S: kind[s['kind']] = kind.get(s['kind'], 0) + s['frames']
print({a: f"{b / FPS:.1f}s {100 * b / T['frames']:.0f}%" for a, b in kind.items()}, 'total', T['total'], 'cues', len(cues), 'longest', max(len(' '.join(w['text'] for w in c['words'])) for c in cues))
