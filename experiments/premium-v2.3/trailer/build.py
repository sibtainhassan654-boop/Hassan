"""timing.json of the trailer -> edit.json. python trailer/build.py <work>"""
import json, sys
W = sys.argv[1]; T = json.load(open(W + '/timing.json')); S = {s['id']: s for s in T['shots']}; O = list(T['shots']); F = lambda t: round(t * 30)
dur = {s['id']: s['dur'] for s in json.load(open(W + '/shots.json'))['shots']}; words = {l['id']: l['words'] for l in T['lines']}
find = lambda l, w: next(x['a'] for x in words[l] if x['w'].lower().strip('.,:').startswith(w))
shots = []
for i, s in enumerate(O):
    if s['id'] == 'p_panels': continue
    n = O[i + 1]['start'] if i + 1 < len(O) else T['frames']; fade = 0 if s['id'] in ('a1_clock',) else 5; d = n - s['start'] + 6; assert d <= F(dur[s['id']]) + 1, (s['id'], d / 30, dur[s['id']]); shots.append(dict(id=s['id'], **{'from': s['start']}, dur=min(d, T['frames'] - s['start']), fade=fade))
end = lambda i: O[[x['id'] for x in O].index(i) + 1]['start']; tag = lambda i, a, b: dict(town=a, text=b, to=end(i), **{'from': S[i]['start'] + 2})
tags = [dict(tag('a1_clock', 'Nuremberg', 'Every day at noon'), to=end('a2_princes')), tag('c1_ship', 'Hamburg', 'A ship that never sails'), tag('c2_step', 'Munich', 'The devil’s footprint'), tag('c3_heads', 'Heidelberg', 'A prison for students')]
big = [dict(text='One town.', **{'from': S['e1_town']['start'] + 4}, to=end('e1_town')), dict(text='One day.', **{'from': S['e2_day']['start'] + 3}, to=end('e2_day')), dict(text='On foot.', **{'from': S['e4_front']['start'] + 3}, to=end('e4_front'))]
p0, p1 = S['p_panels']['start'], end('p_panels'); panels = dict(**{'from': p0}, to=p1 + 4, items=[dict(file='p_map', at=p0, label='map'), dict(file='p_card', at=F(find('tb', 'how')) - 5, label='stop'), dict(file='p_ticket', at=F(find('tb', 'what')) - 5, label='ticket')])
cues = []
for l in T['lines']:
    c = []
    for w in l['words']:
        c.append(w)
        if w['w'][-1] in '.:' or (w['w'][-1] == ',' and len(' '.join(x['w'] for x in c)) > 13) or len(' '.join(x['w'] for x in c)) > 52: cues.append(dict(text=' '.join(x['w'] for x in c).rstrip(','), **{'from': F(c[0]['a']) - 2}, to=F(c[-1]['b']) + 8)); c = []
for a, b in zip(cues, cues[1:]): a['to'] = min(a['to'], b['from'])
json.dump(dict(frames=T['frames'], shots=shots, tags=tags, big=big, panels=panels, cues=cues, logo=dict(line='One town. One day. On foot from the station.', small='New walks every week', **{'from': S['f1_wass']['start'] + 8}), bars=104), open(W + '/edit.json', 'w'), indent=1, ensure_ascii=False); print(T['total'], 's', len(shots), 'shots', [c['text'] for c in cues])
