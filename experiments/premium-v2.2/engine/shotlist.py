"""Writes SHOTS.md: the exact timeline of the finished cut. python shotlist.py <timing.json> <sound.json> <out file>"""
import json, sys
T, C = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); f = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
kind = {'clip': 'real footage', 'photo': 'photo', 'map': 'map', 'rack': 'two photos of the station in one view'}; join = {'cut': 'cut', 'fade': 'dissolve', 'ring': 'gold ring opens', 'push': 'push', 'strip': 'three panels slide in'}
def move(s):
    if s['kind'] == 'map': return 'camera follows the route'
    if s['kind'] == 'rack': return 'focus moves from the nameboard to the train'
    if s['kind'] == 'clip': return 'walking camera, ' + ('real speed' if s.get('speed', 1) == 1 else f"{int(s['speed'] * 100)} % speed") + ', stabilised'
    a, b = s['from'], s['to']; r = b[2] / a[2]
    m = 'push in' if r < .95 else 'pull back' if r > 1.05 else ''
    if abs(b[0] - a[0]) > .08: m += (' and ' if m else '') + 'pan ' + ('right' if b[0] > a[0] else 'left')
    if a[1] - b[1] > .2: m = 'tilt up'
    return (m or 'nearly still') + (', depth' if s.get('parallax') else '')
o = ['# Shot by shot', '', f"{T['total']:.1f} s, {len(T['shots'])} shots.", '', '| Time | Length | Picture | Kind | Camera | Comes in with | Voice at that moment | Why |', '|---|---|---|---|---|---|---|---|']
for s in T['shots']:
    a, b = s['start'] / 30, (s['start'] + s['frames']) / 30
    say = ' '.join(w['w'] for l in T['lines'] for w in l['words'] if a <= w['a'] < b)
    o.append(f"| {f(a)} | {b - a:.1f} s | `{s['id']}` | {kind[s['kind']]} | {move(s)} | {join[s.get('enter', 'cut')]} | {say or '(no words)'} | {s.get('why', '')} |")
o += ['', '## Titles', '', '| Time | Title | Note |', '|---|---|---|'] + [f"| {f(t['start'] / 30)} | {t['name']} | {t.get('note', '')} |" for t in T['titles']]
o += ['', '## Sound', '', 'Music starts softly, steps back for the voice, goes quiet for the Neupfarrkirche, breathes in the wordless moments, peaks at the bridge and ends by itself. No sound comes from the footage.', '', '| Ambience (Freesound number, CC0) | From | To |', '|---|---|---|'] + [f"| {b['file'].split('/')[-1][:-4]} | {b['from']} | {b['to']} |" for b in C['beds']]
o += ['', '| Footsteps, single recordings on the rhythm of the camera | Peak |', '|---|---|'] + [f"| {x['shot']} | {x['level']} dB |" for x in C.get('steps', [])]
o += ['', '| Effect | At |', '|---|---|'] + [f"| {x['file']} | {x['at']} |" for x in C['sfx']]
open(sys.argv[3], 'w').write('\n'.join(o) + '\n'); print('ok')
