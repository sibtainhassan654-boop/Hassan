"""The cut of the cinema trailer, in beats (120 a minute, one beat = 0.5 s = 12 pictures). python trailer-v3/plan.py <out.json>"""
import json, sys
S = []; ph = lambda t, n: f'{t}/raw/ph_{n}'; N, HH, D, M, B, WU, FR = 'nuernberg', 'hamburg', 'heidelberg', 'muenchen', 'berlin', 'wuerzburg', 'frankfurt-am-main'
def s(id, at, len, src, a, b=None, look='epic', **k): S.append(dict(id=id, at=at, len=len, src=src, a=a, b=b or a, look=look, **k))
# 1. the question, in the dark
s('a1', 2, 5, 'hbf.webm', [.42, .54, .74], [.44, .56, .66], 'dark', t=.4, speed=[.55, .55], fade=[1.3, .12], gain=1.1)
s('a2', 8.5, 5, 'r_couple2.webm', [.5, .7, .62], [.5, .74, .5], 'dark', t=7.0, speed=[.5, .5], fade=[.35, .12], gain=1.05)
# 2. four secrets: a light in the dark, three flashes, black
s('m1', 15, 3.5, ph(M, 'step'), [.5, .5, .74], [.5, .5, .58], 'dark', spot=[.5, .5, .08, .62], shake=.7, flash=.35, deep=0, gain=1.25)
s('m2', 18.5, .5, ph(M, 'lionmask'), [.5, .45, .8], [.5, .45, .7], 'night', **{'in': 'punch'}); s('m3', 19, .5, ph(M, 'stairs'), [.5, .4, .5], [.5, .4, .44], 'night'); s('m4', 19.5, 1, ph(M, 'step'), [.5, .45, .42], [.5, .45, .34], 'dark', deep=0, out='zoom', gain=1.2)
s('h1', 21, 3.5, ph(D, 'bed'), [.5, .42, .42], [.5, .34, .36], 'dark', spot=[.5, .45, .08, .66], shake=.7, flash=.35, gain=1.25)
s('h2', 24.5, .5, ph(D, 'face'), [.5, .6, .5], [.5, .6, .42], 'night', **{'in': 'punch'}); s('h3', 25, .5, ph(D, 'cell'), [.5, .4, .45], [.5, .36, .4], 'night'); s('h4', 25.5, 1, ph(D, 'heads'), [.45, .5, .8], [.55, .5, .66], 'dark', out='zoom', gain=1.2)
s('s1', 27, 3.5, ph(HH, 'tip'), [.5, .62, .6], [.5, .42, .5], 'dark', spot=[.5, .5, .08, .7], shake=.7, flash=.35, gain=1.2)
s('s2', 30.5, .5, ph(HH, 'night'), [.5, .5, .8], [.5, .5, .7], 'night', **{'in': 'punch'}); s('s3', 31, .5, ph(HH, 'kondor'), [.5, .5, .55], [.5, .45, .5], 'night'); s('s4', 31.5, 1, ph(HH, 'tip2'), [.5, .5, .36], [.5, .3, .3], 'dark', out='zoom', gain=1.25)
s('b1', 33, 3.5, ph(B, 'libfar'), [.5, .62, .62], [.5, .68, .46], 'dark', shake=.7, flash=.3, gain=1.25, fade=[.1, 0])
s('b2', 36.5, .5, ph(B, 'lib'), [.5, .62, .36], [.5, .66, .32], 'night', **{'in': 'punch'}); s('b3', 37, 1.5, ph(B, 'libnight'), [.5, .5, .85], [.5, .5, .58], 'dark', out='zoom', gain=1.3)
# every town has one
s('c1', 39, 3, ph(M, 'city'), [.46, .5, .82], [.52, .47, .7], 'gold', gain=.74, fade=[.5, 0], par=[-1, 1]); s('c2', 42, 2, ph(FR, 'aerial'), [.55, .5, .8], [.5, .48, .62], 'cold', gain=.8); s('c3', 44, 1, ph(D, 'air'), [.5, .5, .8], [.5, .5, .66], 'cold', gain=.85); s('c4', 45, 1, ph(N, 'roofs'), [.5, .5, .8], [.5, .5, .64], 'cold', gain=.9); s('c5', 46, 1, ph(B, 'skyline'), [.5, .5, .8], [.6, .48, .55], 'gold', out='zoom')
# silence, and three steps
s('d1', 51, 3, 'ruin.webm', [.545, .79, .40], [.52, .8, .34], 'dark', t=8.30, speed=[1.04, 1.04], gain=1.35)
# 3. the music opens
s('e1', 54, 1, ph(M, 'ice2'), [.45, .52, .66], [.4, .52, .74], flash=1.0, shake=1.2, **{'in': 'pull'}); s('e2', 55, 1, 'hamburg/hi/ice.webm', [.55, .5, .72], [.5, .55, .6], t=4.2, speed=[2.2, 2.2], **{'in': 'left'}, out='left'); s('e3', 56, 1, ph(N, 'front'), [.5, .42, .66], [.5, .44, .55], shake=.6, **{'in': 'punch'}); s('e4', 57, 1, ph(FR, 'front'), [.5, .4, .6], [.5, .42, .7], 'gold', out='zoom')
s('e5', 58, 2, ph(B, 'gateblue'), [.5, .4, .46], [.5, .46, .74], 'epic', shake=.8, e='out', roll=[-1.2, .4], **{'in': 'pull'})
s('f1', 60, 1, ph(M, 'domroof'), [.5, .42, .8], [.48, .4, .68], 'gold', shake=.8, flash=.25, **{'in': 'punch'}); s('f2', 61, 1, ph(D, 'pano'), [.45, .5, .8], [.52, .5, .7], 'gold', out='up')
s('f3', 62, 2, 'r_gold', [.5, .5, .78], [.56, .44, .58], 'gold', shake=.8, flash=.25, **{'in': 'up'}, out='zoom')
s('f4', 64, 2, 'steingasse.webm', [.5, .6, .62], [.5, .58, .7], t=15.3, speed=[2.6, .9], shake=.8, flash=.25, **{'in': 'punch'})
s('g1', 66, 4, 'w_all.mp4', [.5, .5, .74], [.5, .5, .70], 'map', t=0, speed=[1, 1], flash=.2, out='zoom')
s('i1', 70, 1, 'nuernberg/hi/clock.webm', [.5, .78, .34], [.5, .78, .30], t=88.3, speed=[2, 2], shake=.7, **{'in': 'punch'}); s('i2', 71, 1, ph(B, 'quad'), [.5, .4, .62], [.5, .42, .52], **{'in': 'left'}, out='left'); s('i3', 72, 1, ph(B, 'kiss'), [.58, .4, .62], [.6, .42, .5], shake=.7, **{'in': 'left'}); s('i4', 73, 1, ph(B, 'nefer'), [.5, .44, .31], [.5, .45, .24], 'night', gain=1.3, **{'in': 'punch'}, out='up')
s('i5', 74, 1, ph(HH, 'elphi'), [.5, .5, .74], [.46, .46, .56], 'gold', shake=.7, **{'in': 'up'}); s('i6', 75, 1, ph(WU, 'stairs'), [.5, .5, .8], [.5, .45, .62], 'gold', **{'in': 'pull'}); s('i7', 76, 1, ph(M, 'antiq'), [.5, .5, .6], [.5, .5, .42], 'gold', shake=.7, **{'in': 'punch'}); s('i8', 77, 1, ph(D, 'vault'), [.5, .5, .8], [.5, .5, .6], roll=[0, 24], **{'in': 'spin'}, out='zoom')
s('j1', 78, 2, ph(WU, 'res'), [.5, .5, .8], [.5, .46, .62], 'gold', shake=.9, flash=.3, **{'in': 'punch'}); s('j2', 80, 2, 'nuernberg/hi/clock.webm', [.52, .25, .52], [.52, .24, .40], t=84, speed=[1, 1], shake=.9, flash=.3, **{'in': 'punch'}); s('j3', 82, 2, ph(M, 'cheese'), [.45, .5, .66], [.55, .5, .56], 'gold', shake=.9, flash=.3, **{'in': 'punch'})
for i, (t, n, x, k) in enumerate([(HH, 'wass', .8, 'epic'), (FR, 'opnight', .8, 'epic'), (WU, 'bridge3', .8, 'gold'), (M, 'glock2', .34, 'epic')]): s(f'k{i + 1}', 84 + i * .5, .5, ph(t, n), [.5, .48, x], [.5, .47, x * .85], k, **{'in': 'punch'}, shake=.4)
for i, (t, n, x, y) in enumerate([(N, 'duerer', .36, .3), (FR, 'roemer', .7, .45), (HH, 'fleet', .8, .5), (B, 'ober', .8, .5), (M, 'rathaus', .7, .4), (D, 'bridge', .8, .45), (WU, 'mar', .4, .35), (B, 'syndome', .8, .45)]): s(f'l{i + 1}', 86 + i * .25, .25, ph(t, n), [.5, y, x], [.5, y, x * .8], flash=.18)
# 4. the name, and a word of advice
s('t1', 90, 11, ph(HH, 'wass'), [.5, .5, .84], [.5, .48, .66], 'night', gain=.62, flash=.5, shake=1.0, fade=[0, .6], e='out'); s('t2', 102, 4.5, 'ruin.webm', [.5, .83, .33], [.47, .84, .30], 'gold', t=9.80, speed=[1.04, 1.04], gain=.95)
S.sort(key=lambda q: q['at'])
for p, q in zip(S, S[1:]): assert p['at'] + p['len'] <= q['at'] + 1e-6, (p['id'], q['id'])
json.dump(dict(beats=108, shots=S), open(sys.argv[1], 'w'), indent=0); print(len(S), 'shots', 108 * .5, 's')
