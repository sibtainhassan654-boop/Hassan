"""timing.json -> shots.json, maps.json, edit.json for the V2.3 design. python engine/build.py <timing> <maps> <meta> <episode> <work>
Every number on the screen comes from meta.json or episode.json, never from this file."""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
T, maps, M, EP, work = (*[json.load(open(f)) for f in sys.argv[1:5]], sys.argv[5])
FPS = 30; S = T['shots']; L = {l['id']: l for l in T['lines']}; norm = lambda w: re.sub(r"[^a-z0-9ö]", '', w.lower())
def F(a):
    if isinstance(a, (int, float)): return round(a * FPS)
    m = re.fullmatch(r"(\w+)(?:\.(end)|:(\w+))?([+-][\d.]+)?", a); k = m[1]
    if k == 'total': b = T['total']
    elif k in L: b = L[k]['end'] if m[2] else next(w['a'] for w in L[k]['words'] if norm(w['w']).startswith(m[3])) if m[3] else L[k]['start']
    else: s = next(s for s in S if s['id'] == k); b = (s['start'] + (s['frames'] if m[2] else 0)) / FPS
    return round((b + float(m[4] or 0)) * FPS)
handle = lambda i: (S[i + 1].get('len', 8) + 2 if i + 1 < len(S) and S[i + 1].get('enter', 'cut') != 'cut' else 1)
KEYS = 'id kind src t x y zoom from to parallax axis speed stab turn exposure match lift sat sharp ease soft'.split()
json.dump(dict(shots=[{**{k: s[k] for k in KEYS if k in s}, 'dur': (s['frames'] + handle(i)) / FPS} for i, s in enumerate(S) if s['kind'] != 'map']), open(work + '/shots.json', 'w'), indent=1)
by = {m['id']: m for m in maps['shots']}; mm = []
for i, s in enumerate(S):
    if s['kind'] == 'map':
        d = (s['frames'] + handle(i)) / FPS; m = dict(by[s['id']], dur=round(d, 4))
        if 'walkT' in m and 'focus' in m: m['walkT'] = [.35 / d, (s['frames'] / FPS - .95) / d]  # arrives, then stands still for a moment
        mm.append(m)
json.dump(dict(shots=mm), open(work + '/maps.json', 'w'), indent=1)
# the phrases of the subtitles are cut by the V2.2 code (read only)
src = open(os.path.join(os.path.dirname(__file__), '../../premium-v2.2/engine/build.py')).read(); a = src.index('cues = []'); b = src.index("k = T['marks']"); env = dict(T=T, meta=M, re=re, norm=lambda w: re.sub(r"[^a-z0-9]", '', w.lower()), F=lambda t: round(t * FPS), FPS=FPS); exec(src[a:b], env); cues = env['cues']
stops = EP['stops']; route = [tuple(c) for l in EP['legs'] for c in l['coords']]; route = [c for i, c in enumerate(route) if not i or c != route[i - 1]]
plan = [dict(frame=F(p['at']), n=p['n'], time=p['time'], name=p['name'], **({k: p[k] for k in ('kind', 'text', 'stay', 'fact')} if p['n'] else {}), **({'card': round(M['card'] * FPS), 'file': f"cards/{p['n']}.jpg"} if p['n'] else {})) for p in M['stops']]
for p, q in zip(M['stops'], plan):  # the first shot of a stop lasts longer than the card in front of it
    if p['n'] and next(s['frames'] for s in S if s['id'] == p['at']) < q['card'] + 6: sys.exit(f"{p['at']}: shorter than its card")
legs = [{'from': F(l['from']), 'dur': F(l['to']) - F(l['from']), 'n': l['n'], 'min': l['min'], 'm': l['m']} for l in M['legs']]
walker = [dict(frame=0, at=0)]
for p in plan[1:]:
    l = next((l for l in legs if l['n'] == p['n']), None); f0 = l['from'] if l else p['frame'] - 24
    walker += [dict(frame=max(f0, walker[-1]['frame'] + 1), at=p['n'] - 1), dict(frame=max(p['frame'], walker[-1]['frame'] + 2), at=p['n'])]
rng = lambda x: {'from': F(x['from']), 'to': F(x['to']), 'text': x['text'], **{k: x[k] for k in ('tone', 'y') if k in x}}
t = M['ticket']
E = dict(frames=T['frames'], audio='mix.wav', town=M['town'], **({'pill': M['pill']} if 'pill' in M else {}), stops=len(plan) - 1, route=route, points=[s['coord'] for s in stops],
    shots=[{k: v for k, v in dict(id=s['id'], file=f"{'maps' if s['kind'] == 'map' else 'shots'}/{s['id']}.mp4", dur=s['frames'], enter=s.get('enter', 'cut'), len=s.get('len', 8), map=s['kind'] == 'map' or None, **{'from': s['start']}).items() if v is not None} for s in S],
    cues=cues, noSubtitles=M.get('noSubtitles', []), opening=dict(**({'from': F(M['opening']['from'])} if 'from' in M['opening'] else {}), map=F(M['opening']['map']) - F(M['opening'].get('from', 0)), to=F(M['opening']['to']) - F(M['opening'].get('from', 0)), **{k: M['opening'][k] for k in ('small', 'count', 'line', 'style', 'label', 'facts', 'dive') if k in M['opening']}, walk=next(x['walkT'] for x in mm if x['id'] == M['opening']['map']), dur=next(x['dur'] for x in mm if x['id'] == M['opening']['map'])),
    words=[rng(x) for x in M['words']], tags=[rng(x) for x in M['tags']], hud={'from': F(M['hud']['from']), 'to': F(M['hud']['to'])}, plan=plan, legs=legs, walker=walker, mapCredit=M['mapCredit'],
    ticket=dict(t, **{'from': F(t['from']), 'to': F(t['to'])}), end=dict(lines=M['end']['lines'], **({'title': M['end']['title']} if 'title' in M['end'] else {}), **{'from': F(M['end']['from'])}))
op = os.path.join(os.path.dirname(os.path.abspath(sys.argv[3])), 'opening.json')
if os.path.exists(op) and json.load(open(op))['frames'] < E['opening']['map'] + 1: sys.exit(f"opening.json: the flight needs {E['opening']['map'] + 1} frames or more")
json.dump(E, open(work + '/edit.json', 'w'), indent=1, ensure_ascii=False)
kind = {}
for s in S: kind[s['kind']] = kind.get(s['kind'], 0) + s['frames']
print({a: f"{b / FPS:.1f}s {100 * b / T['frames']:.0f}%" for a, b in kind.items()}, 'total', T['total'], 'cues', len(cues), 'shortest shot', min((s['frames'] / FPS, s['id']) for s in S))
