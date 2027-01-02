"""Words of the trailer and the joined picture. python trailer-v3/words.py <plan.json> <work>"""
import json, os, subprocess, sys
P = json.load(open(sys.argv[1])); W = sys.argv[2]; B = 12; F = lambda b: round(b * B); S = {s['id']: s for s in P['shots']}; n = lambda a, b, **k: dict(**{'from': F(a)}, to=F(b), **k)
E = dict(frames=F(P['beats']), places=[n(15.3, 18.5, text='Munich'), n(21.3, 24.5, text='Heidelberg'), n(27.3, 30.5, text='Hamburg'), n(33.3, 36.5, text='Berlin')],
  slams=[n(60, 62, text='ONE TOWN.'), n(62, 64, text='ONE DAY.'), n(64, 66, text='ON FOOT.'), n(78, 80, small='EVERY', text='STOP.'), n(80, 82, small='EVERY', text='MINUTE.'), n(82, 84, small='EVERY', text='EURO.')],
  lower=[n(66.2, 69.9, text='FROM THE STATION')], credit=n(66, 70, text='Map © OpenStreetMap contributors, OpenMapTiles'), logo=n(90, 101, line='Get off the train. Start walking.', small='NEW WALKS EVERY WEEK'))
json.dump(E, open(W + '/edit.json', 'w'), indent=1, ensure_ascii=False)
L, at = [], 0
for s in P['shots'] + [dict(id=None, at=P['beats'], len=0)]:
    gap = F(s['at']) - at
    if gap > 0: L.append(('black', gap))
    if s['id']: L.append((s['id'], F(s['len']))); at = F(s['at']) + F(s['len'])
if '--picture' in sys.argv:
    args, fl = [], ''
    for i, (k, d) in enumerate(L):
        args += ['-f', 'lavfi', '-t', str(d / 24), '-i', 'color=black:s=1920x1080:r=24'] if k == 'black' else ['-i', f'{W}/fx/{k}.mp4']; fl += f'[{i}:v]format=yuv420p,setpts=PTS-STARTPTS,trim=end_frame={d},setsar=1[v{i}];'
    fl += ''.join(f'[v{i}]' for i in range(len(L))) + f'concat=n={len(L)}:v=1:a=0[o]'; subprocess.run(['ffmpeg', '-v', 'error', '-y', *args, '-filter_complex', fl, '-map', '[o]', '-r', '24', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-g', '12', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', W + '/public/picture.mp4'], check=True)
print(E['frames'], 'frames', len(L), 'parts')
