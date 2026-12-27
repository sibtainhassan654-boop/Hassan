"""Final sound: voice, music that steps back for the voice, real ambience under the pictures, few effects.

python mix.py <timing.json> <sound.json> <work dir> <out.wav>
Six tracks: narration, music, ambience, footsteps (steps.py), sounds of the place, transitions. No file from the video sources is ever opened here;
the script stops if the plan names one.
Loudness -14 LUFS, true peak below -1.5 dB (what the short video apps expect)."""
import json, os, re, subprocess, sys
import librosa, numpy as np, soundfile as sf

T, C, work, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]
SR, N = 48000, int(T['total'] * 48000)
db = lambda x: 10 ** (x / 20)

def load(f, a=0, d=None, loop=False):
    cmd = ['ffmpeg', '-v', 'error'] + (['-stream_loop', '-1'] if loop else []) + ['-ss', str(a)] + (['-t', str(d)] if d else []) + ['-i', f, '-vn', '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).reshape(-1, 2).copy()

def filt(x, chain):
    sf.write(work + '/_x.wav', x, SR, subtype='FLOAT'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', work + '/_x.wav', '-af', chain, '-ar', str(SR), '-c:a', 'pcm_f32le', work + '/_y.wav'], check=True)
    return sf.read(work + '/_y.wav', dtype='float32', always_2d=True)[0]

def put(bus, x, t, gain=1.0):
    i = int(t * SR); a, b = max(0, i), min(N, i + len(x))
    if b > a: bus[a:b] += x[a - i:b - i] * gain

def fade(x, i, o):
    i, o = min(int(i * SR), len(x) // 2), min(int(o * SR), len(x) // 2)
    if i: x[:i] *= np.sin(np.linspace(0, np.pi / 2, i))[:, None] ** 2
    if o: x[-o:] *= np.cos(np.linspace(0, np.pi / 2, o))[:, None] ** 2
    return x

rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
L = {l['id']: l for l in T['lines']}
def when(a):
    if isinstance(a, (int, float)): return float(a)
    m = re.fullmatch(r"([\w]+)(\.end)?([+-][\d.]+)?", a); k = m[1]
    base = (L[k]["end"] if m[2] else L[k]["start"]) if k in L else T['total'] if k == 'total' else next(s['start'] / 30 + (s['frames'] / 30 if m[2] else 0) for s in T['shots'] if s['id'] == k)
    return base + float(m[3] or 0)

# voice: clean lows, a little presence, even level, a touch of room so it does not sound glued on
v = np.repeat(sf.read(work + '/voice.wav', dtype='float32')[0][:, None], 2, 1)
v = np.pad(v, ((0, max(0, N - len(v))), (0, 0)))[:N]
v = filt(v, 'highpass=f=75,equalizer=f=240:t=q:w=1.1:g=-1.8,equalizer=f=3400:t=q:w=1.2:g=2.2,deesser=i=0.25,acompressor=threshold=-22dB:ratio=2.6:attack=8:release=140:makeup=2.2')[:N]
v *= db(-19) / rms(v[np.abs(v).max(1) > .01])
rng = np.random.default_rng(1); ir = rng.normal(0, 1, (int(.5 * SR), 2)) * np.exp(-np.linspace(0, 9, int(.5 * SR)))[:, None]; ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
from scipy.signal import fftconvolve
v = v + db(-27) * fftconvolve(v, ir, axes=0)[:N].astype(np.float32)

# speech envelope: 1 while the voice speaks, opens slowly and closes gently
speak = np.zeros(N, np.float32)
for l in T['lines']:
    for w in l['words']: speak[int(max(0, w['a'] - .12) * SR):int(min(T['total'], w['b'] + .28) * SR)] = 1
def follow(x, attack, release):
    step = 480; s = x[::step]; y = np.zeros_like(s); a, r = np.exp(-step / SR / attack), np.exp(-step / SR / release)
    for i in range(1, len(s)): k = a if s[i] > y[i - 1] else r; y[i] = k * y[i - 1] + (1 - k) * s[i]
    return np.interp(np.arange(N), np.arange(len(s)) * step, y).astype(np.float32)
duck = follow(speak, .09, .55)[:, None]

m = np.zeros((N, 2), np.float32); mu = C['music']; x = load(os.path.join(work, mu['file']), mu.get('start', 0), T['total'] + .1)[:N]
x = filt(x, 'highpass=f=45,equalizer=f=2600:t=q:w=0.9:g=-2.5')[:N]; x *= db(mu['level']) / rms(x)
arc = np.interp(np.arange(N) / SR, [when(a) for a, _ in mu['arc']], [db(g) for _, g in mu['arc']]).astype(np.float32)[:, None]
m[:len(x)] = fade(x, mu.get('in', .4), mu.get('out', 1.6)); m *= arc * (1 - duck * (1 - db(-mu['duck'])))

for q in C['beds'] + C['sfx']:
    if re.search(r'\.(webm|mp4|mov|mkv|ogv)$', q['file']) or q['file'].startswith(('hi/', 'raw/')): sys.exit(f"sound of a video source is not allowed: {q['file']}")
a = np.zeros((N, 2), np.float32)
for b in C['beds']:
    t0, t1 = when(b['from']), when(b['to']); d = t1 - t0
    if d <= .1: sys.exit(f'bed without length: {b}')
    x = load(os.path.join(work, b['file']), b.get('start', 0), d, True); x = filt(x, b.get('eq', 'highpass=f=90,lowpass=f=9000')); x *= db(b['level']) / rms(x)
    put(a, fade(x, b.get('in', .5), b.get('out', .6)), t0)
a *= 1 - duck * (1 - db(-C.get('bedDuck', 3)))

e = {k: np.zeros((N, 2), np.float32) for k in ('places', 'transitions')}
st = np.zeros((N, 2), np.float32)
if os.path.exists(work + '/steps.wav'): z = sf.read(work + '/steps.wav', dtype='float32', always_2d=True)[0][:N]; st[:len(z)] = z
st *= 1 - duck * (1 - db(-C.get('stepDuck', 3)))
for s in C['sfx']:
    x = load(os.path.join(work, s['file'] if s['file'].endswith('.wav') else 'sfx/' + s['file'] + '.wav'), s.get('start', 0), s.get('dur'));
    if s.get('eq'): x = filt(x, s['eq'])
    x = fade(x, s.get('in', 0), s.get('out', 0)); x *= db(s['level']) / np.abs(x).max()
    if s.get('low'): x = filt(x, f"lowpass=f={s['low']}")
    if 'pan' in s:  # from one side to the other: [-1..1, -1..1]
        q = np.linspace(s['pan'][0], s['pan'][1], len(x)) * .5 + .5; m1 = x.mean(1); x = np.stack([m1 * np.cos(q * np.pi / 2), m1 * np.sin(q * np.pi / 2)], 1).astype(np.float32) * 1.414
    put(e['places' if s['file'].startswith('fsd/') else 'transitions'], x, when(s['at']) - s.get('sync', 0))
e['places'] *= 1 - duck * (1 - db(-2.5))

mix = v + m + a + st + e['places'] + e['transitions']
sf.write(work + '/_mix.wav', mix, SR, subtype='FLOAT')
p = subprocess.run(['ffmpeg', '-hide_banner', '-i', work + '/_mix.wav', '-af', 'loudnorm=I=-14:TP=-1.8:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(p[p.rindex('{'):p.rindex('}') + 1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', work + '/_mix.wav', '-af', f"volume={-14.0 - float(j['input_i']):.2f}dB,alimiter=limit=0.80:attack=4:release=60:level=disabled", '-ar', str(SR), '-c:a', 'pcm_s16le', out], check=True)
part = lambda x, on: round(20 * np.log10(rms(x[(speak > .5) == on])), 1)
print('while speaking  voice', part(v, True), 'music', part(m, True), 'ambience', part(a, True), 'steps', part(st, True), '| pauses  music', part(m, False), 'ambience', part(a, False), 'steps', part(st, False), 'peak of steps', round(20 * np.log10(np.abs(st).max() + 1e-9), 1), 'peak of voice', round(20 * np.log10(np.abs(v).max()), 1))
for k, z in dict(voice=v, music=m, ambience=a, steps=st, **e).items(): sf.write(f'{work}/stem_{k}.wav', z, SR)
