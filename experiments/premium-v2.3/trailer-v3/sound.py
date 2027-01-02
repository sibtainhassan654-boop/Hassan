"""The sound of the cinema trailer. Drums, hits, braams and risers are made here from nothing, on the same beat grid as the cuts;
score: ACE-Step (own), voice: Ryan, real places: Freesound CC0. python trailer-v3/sound.py <work> <mix.json>"""
import json, sys
import librosa, numpy as np, soundfile as sf, subprocess
from scipy.signal import butter, sosfilt, fftconvolve
W, C = sys.argv[1], json.load(open(sys.argv[2])); SR = 48000; B = .5; P = json.load(open(W + '/plan.json')); N = int((P['beats'] * B + .05) * SR); r = np.random.default_rng(9); db = lambda x: 10 ** (x / 20); T = lambda d: np.arange(int(d * SR)) / SR
flt = lambda x, a, b=None, k='band', o=2: sosfilt(butter(o, [a, b] if k == 'band' else a, k, fs=SR, output='sos'), x, axis=0)
noise = lambda d: r.normal(0, 1, int(d * SR)); st = lambda x: np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x; pad = lambda x, n: np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]; norm = lambda x: x / (abs(x).max() + 1e-9)
def ir(d, lp, pre): x = r.normal(0, 1, (int(d * SR), 2)) * np.exp(-np.linspace(0, 7.5, int(d * SR)))[:, None]; x[:int(pre * SR)] = 0; x = flt(flt(x, lp, k='low'), 140, k='high'); return x / np.sqrt((x ** 2).sum(0))
ROOM, HALL = ir(1.1, 5200, .008), ir(4.2, 3600, .022)
def wet(x, h, g): x = st(x); n = len(x) + len(h); return pad(x, n) + g * pad(fftconvolve(x, h, axes=0), n)
def sweep(a, b, d, k): f = b + (a - b) * np.exp(-T(d) * k); return np.sin(2 * np.pi * np.cumsum(f) / SR)
def taiko(p=1.0, d=.9): x = sweep(128 * p, 56 * p, d, 26) * np.exp(-T(d) * 6.2) + .42 * sweep(210 * p, 92 * p, d, 30) * np.exp(-T(d) * 11) + .30 * flt(noise(d), 160, 1400) * np.exp(-T(d) * 34) + .10 * flt(noise(d), 1800, 6500) * np.exp(-T(d) * 75); return norm(np.tanh(1.7 * x))
def rim(d=.25): x = flt(noise(d), 1400, 5200) * np.exp(-T(d) * 60) + .4 * np.sin(2 * np.pi * 820 * T(d)) * np.exp(-T(d) * 70); return norm(x)
def boom(d=2.6): x = sweep(92, 30, d, 5.5) * np.exp(-T(d) * 1.75) + .5 * flt(noise(d), 40, 190) * np.exp(-T(d) * 4.5) + .22 * flt(noise(d), 400, 3800) * np.exp(-T(d) * 26); return norm(np.tanh(1.5 * x))
def braam(d=2.8, root=36.71, bright=1.0):
    t = T(d); x = 0
    for f, g in ((1, 1), (1.004, .9), (2, .8), (2.007, .7), (3, .5), (4.01, .42), (.5, .5)): x = x + g * (2 * ((t * root * f * (1 + .0009 * np.sin(2 * np.pi * 4.6 * t)) + r.random()) % 1) - 1)
    lo, hi = flt(x, 260, k='low', o=3), flt(x, 1500 * bright, k='low'); e = np.minimum(1, t / .03) * np.exp(-np.maximum(0, t - .5) * 1.5); m = np.exp(-t * 3.0) * np.minimum(1, t / .05); return norm(np.tanh(2.2 * norm(lo * (1 - .55 * m) + hi * m * 1.1)) * e)
def clang(d=2.0): x = sum(g * np.sin(2 * np.pi * f * T(d) + r.random() * 6) * np.exp(-T(d) * k) for f, g, k in ((417, 1, 3.4), (623, .8, 4), (1011, .7, 5), (1490, .5, 6.5), (2217, .35, 9), (3120, .2, 12))); return norm(x + .5 * flt(noise(d), 2500, 9000) * np.exp(-T(d) * 30))
def riser(d):
    t = T(d); u = t / d; n = noise(d); x = 0
    for i, c in enumerate((350, 800, 1700, 3600)): x = x + flt(n, c * .7, c * 1.4) * np.exp(-((u - (i + .8) / 4.2) / .33) ** 2) * (1 + i * .4)
    f = 73.4 * 2 ** (u ** 1.6 * 2); ph = np.cumsum(f) / SR; s = sum(2 * ((ph * k) % 1) - 1 for k in (1, 1.006, 2.01)); s = flt(s, 2600, k='low'); tr = .6 + .4 * np.sin(2 * np.pi * np.cumsum(4 + 12 * u ** 2) / SR); return norm((norm(x) * .8 + .55 * norm(s) * tr) * u ** 2.1) * np.minimum(1, (d - t) / .012)
suck = lambda d=1.0: norm(flt(HALL[:int(d * SR), 0][::-1] * np.linspace(0, 1, int(d * SR)) ** 2, 200, 6000))
def whoosh(d=.42): t = T(d) / d; e = np.exp(-((t - .5) / .19) ** 2); x = flt(noise(d), 300, 1500) * e + .7 * flt(noise(d), 1200, 6000) * np.exp(-((t - .55) / .13) ** 2); x = norm(x); q = t * .8 + .1; return np.stack([x * np.cos(q * np.pi / 2), x * np.sin(q * np.pi / 2)], 1)
def heart(): x = np.zeros(int(.7 * SR)); a = flt(taiko(.62, .5), 170, k='low'); x[:len(a)] += a; i = int(.19 * SR); x[i:i + len(a)] += .7 * a[:len(x) - i]; return norm(x)
V = dict(taiko=[wet(taiko(p), ROOM, .30) for p in (1, .94, 1.07)], low=[wet(taiko(.72, 1.2), HALL, .35)], rim=[wet(rim(), ROOM, .25)], boom=[wet(boom(), HALL, .22)], braam=[wet(braam(), HALL, .35)], braam2=[wet(braam(3.4, 29.14, .9), HALL, .4)], clang=[wet(clang(), HALL, .6)], whoosh=[whoosh(), whoosh(.36)], heart=[st(heart())], suck=[wet(suck(), ROOM, .1)])
bus = {k: np.zeros((N, 2)) for k in ('drums', 'hits', 'fx', 'score', 'voice', 'real')}
def put(b, x, beat, g, sync=0.):
    i = int((beat * B - sync) * SR); a = max(0, i); e = min(N, i + len(x))
    if e > a: bus[b][a:e] += st(x)[a - i:e - i] * db(g)
cnt = {}
def hit(name, beat, g, b='drums'): k = cnt.get(name, 0); cnt[name] = k + 1; put(b, V[name][k % len(V[name])], beat, g)
for q in C['hits']: hit(q[0], q[1], q[2], 'hits')
for a, d, g in C['risers']: put('fx', wet(riser(d * B), ROOM, .2), a, g)
for a, g in C['sucks']: put('fx', V['suck'][0], a, g, 1.0)
for a, g in C['whooshes']: hit('whoosh', a - .42, g, 'fx')
for q in C['drums']:
    a, e, st_, name, g0, g1 = q; z = np.arange(a, e - 1e-6, st_)
    for i, t in enumerate(z): hit(name, t, g0 + (g1 - g0) * (i / max(1, len(z) - 1)) + (0 if round((t - a) % 4, 3) == 0 else -2.5) + r.uniform(-.8, .8))
for q in C['real']:
    x, sr = sf.read(W + '/' + q['file'], always_2d=True); x = librosa.resample(x.T, orig_sr=sr, target_sr=SR).T if sr != SR else x; x = st(x[:, 0]) if x.shape[1] == 1 else x[:, :2]; x = x[int(q.get('start', 0) * SR):]; x = x[:int(q['dur'] * SR)] if 'dur' in q else x; x = norm(x.copy()); o = min(len(x), int(q.get('out', .02) * SR)); x[-o:] *= np.linspace(1, 0, o)[:, None]; i = int(q.get('in', .002) * SR); x[:i] *= np.linspace(0, 1, i)[:, None]
    if 'hp' in q: x = flt(x, q['hp'], k='high')
    if 'lp' in q: x = flt(x, q['lp'], k='low')
    put('real', wet(x, HALL if q.get('hall') else ROOM, q.get('wet', .15)), q['at'], q['g'])
for q in C['score']:  # a piece of the score: from its second a (a strong beat of the recording) to the beat at which it must fall
    x, sr = librosa.load(W + '/' + q['file'], sr=SR, mono=False); x = x.T; k = q.get('tempo', 1)
    if abs(k - 1) > .002: x = np.stack([librosa.effects.time_stretch(x[:, c], rate=k) for c in (0, 1)], 1)
    x = x[int(q['a'] * SR):int((q['a'] + (q['to'] - q['at']) * B) * SR)]; x = x / np.sqrt((x ** 2).mean()) * db(q['g']); i, o = int(q.get('in', .01) * SR), int(q.get('out', .05) * SR); x[:i] *= np.linspace(0, 1, i)[:, None]; x[-o:] *= np.linspace(1, 0, o)[:, None]; t = np.linspace(0, 1, len(x)); x *= np.interp(t, *zip(*q.get('arc', [[0, 1], [1, 1]])))[:, None]; i = int(q['at'] * B * SR); bus['score'][i:i + len(x)] += x[:N - i]
v, sr = sf.read(W + '/voice.wav'); v = flt(v, 65, k='high'); v = v + .10 * flt(v, 3000, 7000)  # the voice stays as it was spoken: no added bass, hardly any levelling, a little room
e = np.sqrt(fftconvolve(v ** 2, np.ones(4800) / 4800, 'same') + 1e-9); v = norm(v * np.minimum(1, (.09 / np.maximum(e, 1e-4)) ** .22)); bus['voice'][:len(v)] += wet(v, ROOM, .07)[:min(N, len(v))]
bus['voice'] += .05 * fftconvolve(bus['voice'], HALL, axes=0)[:N]; z = bus['voice']; bus['voice'] = z / np.sqrt((z[abs(z).max(1) > .02] ** 2).mean()) * db(C['voice'])
L = json.load(open(W + '/phrases.json')); s = np.zeros(N)
for l in L: s[int((l['start'] - .06) * SR):int((l['end'] + .10) * SR)] = 1
k = int(.09 * SR); s = np.clip(fftconvolve(s, np.ones(k) / k, 'same'), 0, 1)[:, None]
duck = dict(drums=C['duck'][0], hits=C['duck'][1], fx=C['duck'][2], score=C['duck'][3], real=3, voice=0)
g = C['bus']; mix = sum(bus[k] * db(g.get(k, 0)) * (1 - s * (1 - db(-duck[k]))) for k in bus)
for a, e in C['silence']:  # real silence: everything but the voice and the steps stops
    i, j = int(a * B * SR), int(e * B * SR); w = np.ones(N); w[i:j] = 0; f = int(.03 * SR); w = np.clip(fftconvolve(w, np.ones(f) / f, 'same'), 0, 1)[:, None]; keep = bus['voice'] + bus['real'] * db(g.get('real', 0)); mix = keep + (mix - keep) * w
mix = np.tanh(mix * 1.15) / 1.15; fo = int(.25 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]; sf.write(W + '/_m.wav', mix.astype(np.float32), SR, subtype='FLOAT')
p = subprocess.run(['ffmpeg', '-hide_banner', '-i', W + '/_m.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=14:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(p[p.rindex('{'):p.rindex('}') + 1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', W + '/_m.wav', '-af', f"volume={-14 - float(j['input_i']):.2f}dB,alimiter=limit=0.82:attack=3:release=70:level=disabled", '-ar', '48000', '-c:a', 'pcm_s16le', W + '/public/mix.wav'], check=True)
d = lambda x: round(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-7)); y = sf.read(W + '/public/mix.wav')[0]; print('gain', round(-14 - float(j['input_i']), 1)); print('beat  mix ', *bus)
for b in range(0, P['beats'], 4): q = slice(int(b * B * SR), int((b + 4) * B * SR)); print(b, d(y[q]), '|', *[d(bus[k][q] * db(g.get(k, 0))) for k in bus])
for l in L: q = slice(int(l['start'] * SR), int(l['end'] * SR)); rest = sum(bus[k][q] * db(g.get(k, 0)) * (1 - s[q] * (1 - db(-duck[k]))) for k in bus if k != 'voice'); print(l['id'], 'voice over the rest', d(bus['voice'][q]) - d(rest), 'dB')
