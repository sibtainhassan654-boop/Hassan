"""plan.json + phrases.json -> edit.json, timing.json, sound.json and the captions. python trailer-v2/build.py <work> <out.srt>"""
import json, os, sys
import numpy as np
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(H + '/plan.json')); V = json.load(open(W + '/phrases.json')); F = lambda t: round(t * 30); N = F(P['total'])
dur = {s['id']: s['dur'] for s in json.load(open(H + '/shots.json'))['shots']}; dur['w_map'] = json.load(open(H + '/map.json'))['shots'][0]['dur']
C = P['cuts']; at = dict(C); end = {a[0]: b[1] for a, b in zip(C, C[1:] + [[None, P['total']]])}; shots = []
for k, t in C:
    d = F(end[k]) - F(t); soft = k == 'g1_canal'; assert d <= F(dur[k]), (k, d / 30, dur[k]); shots.append(dict(id=k, **{'from': F(t)}, dur=d, fade=0, **({'dim': .3} if soft else {})))
places = [dict(text=n, **{'from': F(at[k]) + 1}, to=F(end[last])) for k, (n, last) in P['places'].items()]
# one real stop of the Munich episode: every number comes from its own data
M = json.load(open(H + '/../munich/meta.json')); S = next(s for s in M['stops'] if s['name'] == 'Karlstor'); E = json.load(open(H + '/../../../public/episodes/muenchen/episode.json')); leg = E['legs'][0]; walk = round(leg.get('durationMin', leg.get('minutes', leg.get('durationS', 0) / 60)))
m0, m1 = F(at['w_map']), F(end['w_map']); mp = json.load(open(H + '/map.json'))['shots'][0]; arrive = m0 + round(mp['walkT'][1] * mp['dur'] * 30)
detail = dict(**{'from': arrive - 3}, to=m1, stop='Munich, stop 1', name=S['name'], rows=[['Walk from the station', f'{walk} min'], ['Time for the visit', f"{S['stay']} min"], [S['fact'][0], S['fact'][1]]], note='')
# the gold line: the whole Munich route from above, laid out wide, then flat under the name
xy = np.array([p for l in E['legs'] for p in l['coords']], float); xy[:, 0] *= np.cos(np.radians(48.14)); step = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]; u = np.linspace(0, step[-1], 220); xy = np.stack([np.interp(u, step, xy[:, 0]), np.interp(u, step, xy[:, 1])], 1)
k = min(1060 / np.ptp(xy[:, 0]), 520 / np.ptp(xy[:, 1])); x = (xy[:, 0] - xy[:, 0].min()) * k; y = (xy[:, 1].max() - xy[:, 1]) * k; x += 960 - np.ptp(x) / 2; y += 600 - np.ptp(y) / 2
logo = F(at['g1_canal']) + 6; line = dict(**{'from': F(at['f1_air'])}, route=[[round(a, 1), round(b, 1)] for a, b in zip(x, y)], flat=[F(at['g1_canal']) - 2, F(at['g1_canal']) + 20],
  beats=[dict(f=F(at['f1_air']), p=.02), dict(f=F(at['f2_gold']) - 3, p=.3), dict(f=F(at['f3_walk']) - 3, p=.62), dict(f=F(at['g1_canal']), p=.9), dict(f=F(at['g1_canal']) + 26, p=1)])
json.dump(dict(frames=N, shots=shots, places=places, detail=detail, credit=dict(text='Map © OpenStreetMap contributors, OpenMapTiles', **{'from': m0}, to=m1), line=line, logo=dict(line='Get off the train. Start walking.', **{'from': logo})), open(W + '/edit.json', 'w'), indent=1, ensure_ascii=False)
json.dump(dict(total=P['total'], frames=N, lines=V, shots=[dict(id=s['id'], start=s['from'], frames=s['dur']) for s in shots]), open(W + '/timing.json', 'w'), indent=1, ensure_ascii=False)
ts = lambda t: '%02d:%02d:%02d,%03d' % (t // 3600, t // 60 % 60, t % 60, round(t % 1 * 1000) % 1000)
open(sys.argv[2], 'w').write('\n'.join(f"{i + 1}\n{ts(l['start'])} --> {ts(min(l['end'] + .35, (V[i + 1]['start'] - .04) if i + 1 < len(V) else P['total']))}\n{l['text']}\n" for i, l in enumerate(V)))
print(N / 30, 's', len(shots), 'shots', detail['rows'], 'detail stays', round((m1 - arrive) / 30, 2), 's', 'walk', walk)
