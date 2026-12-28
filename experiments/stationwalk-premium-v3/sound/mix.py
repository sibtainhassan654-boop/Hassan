"""Sound for the 3D test film. Everything is synthesised here except two CC0 recordings (FSD50K): wind 180328, church bell 426216.
python sound/mix.py <well-track.json> <sfx dir> <out dir>"""
import json, sys, subprocess, os
import numpy as np
SR = 48000; rng = np.random.default_rng(11); trk, sfx, out = sys.argv[1:4]
A, B, C, E = 6.5, 6.0, 6.0, 1.5; TOTAL = A + B + C + E; N = int(TOTAL * SR)
def T(d): return np.arange(int(d * SR)) / SR
def band(x, lo, hi, order=4):
    f = np.fft.rfftfreq(len(x), 1 / SR); g = 1 / np.sqrt(1 + (np.maximum(lo, 1e-6) / np.maximum(f, 1e-3)) ** (2 * order)) / np.sqrt(1 + (f / hi) ** (2 * order)); return np.fft.irfft(np.fft.rfft(x) * g, len(x))
def noise(d, lo, hi): x = band(rng.standard_normal(int(d * SR)), lo, hi); return x / (np.abs(x).max() + 1e-9)
def swell(d, peak, p=2.0): t = T(d) / d; return np.where(t < peak, (t / peak) ** p, ((1 - t) / (1 - peak)) ** 1.6)
class Bus:
    def __init__(s): s.x = np.zeros((N + SR * 6, 2))
    def add(s, at, y, gain, pan=0.0):
        i = int(at * SR); y = y[:len(s.x) - i]; a = (pan + 1) * np.pi / 4
        s.x[i:i + len(y)] += (y[:, None] if y.ndim == 1 else y) * gain * np.array([np.cos(a), np.sin(a)]) * 1.41
dry, wet, cave = Bus(), Bus(), Bus()
def tone(f, d, a=.01, r=1.0, harm=(1, .35, .12), det=.0): t = T(d); return sum(h * np.sin(2 * np.pi * f * (k + 1) * (1 + det * k) * t + k) for k, h in enumerate(harm)) * np.minimum(1, t / a) * np.exp(-t / r)
def boom(at, g, f=46): t = T(2.6); dry.add(at, np.sin(2 * np.pi * (f * t + 26 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * 2.1) * np.minimum(1, t * 300), g); wet.add(at, noise(.5, 60, 420) * np.exp(-T(.5) * 14), g * .5)
def whoosh(at, d, g, lo=250, hi=2600, peak=.6, pan=(-.5, .5)):
    x = noise(d, lo, hi) * swell(d, peak); p = np.linspace(*pan, len(x)); y = np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * 1.2; dry.add(at, y, g); wet.add(at, y, g * .5)
def pad(at, d, notes, g, up=1.0, down=1.2):
    t = T(d); y = np.zeros((len(t), 2)); env = np.minimum(1, t / up) * np.minimum(1, (d - t) / down)
    for f in notes:
        for ch in (0, 1):
            for det in (-.0022, .0009, .0025): ph = rng.uniform(0, 6.28); y[:, ch] += np.sin(2 * np.pi * f * (1 + det) * t + ph) + .28 * np.sin(4 * np.pi * f * (1 - det) * t + ph) * (.6 + .4 * np.sin(.9 * t + ch)) + .08 * np.sin(6 * np.pi * f * (1 + det) * t)
    y *= env[:, None] ** 1.3 / len(notes) / 3; dry.add(at, y, g); wet.add(at, y, g * .6)
def sample(name): r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{sfx}/{name}.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True); x = np.frombuffer(r.stdout, 'f4').astype(float); return x / np.abs(x).max()
n = lambda s: 440 * 2 ** ((s - 69) / 12)
# music bed: D minor in the city, low in the well, opening to D major for the gate
pad(0, 7.2, [n(38), n(45), n(53), n(57), n(64)], .34, .5); pad(6.2, 3.4, [n(34), n(41), n(50), n(53)], .32); pad(8.8, 4.2, [n(26), n(38), n(39), n(45)], .36, 1.4, .8)
pad(12.4, 2.6, [n(43), n(50), n(58), n(62)], .30, .7); pad(14.4, 3.4, [n(38), n(50), n(54), n(57), n(62), n(66)], .42, .8, .9); pad(17.2, 2.8, [n(38), n(45), n(50), n(57), n(64)], .34, .6, 1.4)
w = sample('180328'); w = np.tile(w, 1 + int(9 * SR / len(w)))[:int(8.2 * SR)]; dry.add(0, w * np.minimum(1, T(8.2) / 1) * np.minimum(1, (8.2 - T(8.2)) / 1.4), .13)
# A: flight
whoosh(0, 1.6, .16, 180, 1500, .35); boom(.05, .42)
for at, k in ((1.0, 69), (2.2, 72)): wet.add(at, tone(n(k + 5), 1.4, .004, .3), .10, .2); dry.add(at, tone(n(k + 5), 1, .004, .16), .06, .2)
whoosh(2.9, 1.1, .13, 400, 5200, .7); boom(3.55, .34); 
for i, k in enumerate((74, 77, 81, 86)): wet.add(3.5 + i * .09, tone(n(k), 2, .004, .55, (1, .2, .05)), .085, -.4 + i * .27)
b = sample('426216')[:int(3.2 * SR)]; wet.add(3.7, b * np.minimum(1, (3.2 - T(len(b) / SR)) / 1.5), .10, -.3)
whoosh(4.5, 1.9, .24, 150, 1900, .62, (.4, -.2)); whoosh(6.1, .8, .20, 200, 3000, .5)
# B: the ground opens, the lantern goes down
o = A; r = noise(2.6, 24, 130) * swell(2.6, .62, 1.6); dry.add(o + .9, r, .62); g = noise(2.0, 180, 900) * swell(2.0, .55) * (.55 + .45 * np.abs(noise(2.0, 4, 24))); wet.add(o + 1.05, g, .24); dry.add(o + 1.05, g, .12)
boom(o + 2.62, .55, 40); whoosh(o + 3.05, 1.6, .26, 140, 1400, .5, (-.3, .3))
tr = [q['depth'] for q in json.load(open(trk))]
for m in (10, 20, 30, 40, 49): 
    i = next((k for k, d in enumerate(tr) if d >= m), None)
    if i is not None: cave.add(o + i / 30, tone(n(74 - m // 10 * 2), 1.2, .003, .22, (1, .5, .3), .004), .11, (-1) ** (m // 10) * .25)
def drip(at, g, f, pan): t = T(.16); cave.add(at, np.sin(2 * np.pi * (f * t + 2600 * t * t)) * np.exp(-t * 42) * np.minimum(1, t * 900), g, pan)
for at, g, f, p in ((4.5, .10, 1100, -.5), (4.95, .13, 900, .4), (5.42, .22, 700, 0), (5.75, .12, 1250, -.3)): drip(o + at, g, f, p)
cave.add(o + 4.0, noise(2.4, 50, 260) * swell(2.4, .6), .10)
# C: the stones fly in
o = A + B; whoosh(o + .75, 1.2, .20, 300, 4200, .6); t = T(1.2); wet.add(o + 1.1, np.sin(2 * np.pi * (330 * t + 180 * t * t)) * swell(1.2, .8), .05)
times = np.sort(2.35 + 1.75 * rng.uniform(0, 1, 120) ** .85)
for at in times:
    d = .16; f = rng.uniform(170, 420); x = noise(d, f * .5, f * 2.4) * np.exp(-T(d) * rng.uniform(32, 60)); lift = .5 + .5 * (at - 2.35) / 1.75; dry.add(o + at, x, .115 * lift, rng.uniform(-.7, .7)); wet.add(o + at, x, .05, rng.uniform(-.7, .7))
boom(o + 4.1, .62, 44)
for i, k in enumerate((62, 69, 74, 78)): wet.add(o + 4.1 + i * .03, tone(n(k), 2.4, .01, .8, (1, .4, .2, .1)), .075, -.3 + i * .2)
whoosh(o + 4.75, 1.1, .22, 250, 3600, .45, (.4, -.4)); boom(o + 5.7, .22); boom(A + B + C + .05, .30)
# rooms
def room(x, d, hi, pre=.02): t = T(d); ir = np.stack([band(rng.standard_normal(len(t)), 120, hi) * np.exp(-t * 6.9 / d) * (t > pre) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); L = len(x) + len(ir); return np.fft.irfft(np.fft.rfft(x, L, axis=0) * np.fft.rfft(ir, L, axis=0), L, axis=0)[:len(x)]
mix = dry.x + room(wet.x, 2.2, 5200) * .8 + cave.x * .7 + room(cave.x, 3.6, 3800, .035) * 1.1; mix = mix[:N]
f = int(.02 * SR); mix[:f] *= np.linspace(0, 1, f)[:, None]; f = int(.7 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.9) * .8)
os.makedirs(out, exist_ok=True)
def save(name, x):
    raw = f'{out}/{name}.raw'; x.astype('f4').tofile(raw); inp = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw]; ln = 'loudnorm=I=-14:TP=-1.5:LRA=11'
    r = subprocess.run(['ffmpeg', '-hide_banner', *inp, '-af', ln + ':print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; m = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    gain = -14 - float(m['input_i']); subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-af', f'volume={gain}dB,alimiter=limit=0.8:level=false:attack=3:release=60', '-c:a', 'pcm_s16le', f'{out}/{name}.wav'], check=True); os.remove(raw)
    q = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{out}/{name}.wav', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr.split('Summary')[-1]; print(name, [l.strip() for l in q.splitlines() if 'I:' in l or 'Peak:' in l])
def cut(a, d): x = mix[int(a * SR):int((a + d) * SR)].copy(); k = int(.03 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.35 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; return x
save('demo', mix); save('test-a', cut(0, A)); save('test-b', cut(A, B)); save('test-c', cut(A + B, C))
