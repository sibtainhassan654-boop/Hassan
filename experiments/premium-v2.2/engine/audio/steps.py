"""Footsteps that belong to the picture: single real steps, never the same one twice, placed on the walker's own rhythm.

python steps.py bank <out dir> <recording.wav> ...        cuts clean recordings into single steps
python steps.py walk <bank dir> <timing.json> <sound.json> <shots.json> <raw dir> <out.wav>
The rhythm comes from the footage: a hand-held camera sinks a little at every step. Levels are set in sound.json, "steps"."""
import glob, json, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, find_peaks, resample_poly
SR = 48000; hp = butter(2, 95, 'highpass', fs=SR, output='sos')
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
if sys.argv[1] == 'bank':
    out = sys.argv[2]; os.makedirs(out, exist_ok=True); n = 0
    for f in sys.argv[3:]:
        y = sosfilt(hp, load(f)).astype(np.float32); h = 240; e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, 'same')[::h]); fl = np.quantile(e, .15)
        p, _ = find_peaks(e, height=e.max() * .12, distance=int(.28 * SR / h))
        if len(p) == 0: p = [int(e.argmax())]
        for k in p:
            a = k
            while a > 0 and e[a] > e[k] * .12 and k - a < 14: a -= 1
            x = y[max(0, a * h - 240):a * h + int(.26 * SR)].copy()
            if len(x) < .1 * SR or e[k] < fl * 12: continue  # a step must stand clear of the noise around it
            i = np.arange(len(x)) / SR; x *= np.minimum(1, i / .004) * np.exp(-np.maximum(0, i - .11) / .05); x /= np.abs(x).max()
            S = np.abs(np.fft.rfft(x)) ** 2; c = (S * np.fft.rfftfreq(len(x), 1 / SR)).sum() / S.sum()
            if c > 1900: continue  # crackle, gravel, leaves
            sf.write(f'{out}/{n:03d}.wav', x, SR); n += 1
    print('steps in the bank:', n); sys.exit()
import cv2
bank, T, C, Q, raw, out = sys.argv[2], json.load(open(sys.argv[3])), json.load(open(sys.argv[4])), {s['id']: s for s in json.load(open(sys.argv[5]))['shots']}, sys.argv[6], sys.argv[7]
rng = np.random.default_rng(22); B = [sf.read(f, dtype='float32')[0] for f in sorted(glob.glob(bank + '/*.wav'))]; order = list(rng.permutation(len(B))); used = 0
N = int(T['total'] * SR); bus = np.zeros((N, 2), np.float32); S = {s['id']: s for s in T['shots']}; info = []; last = -9; foot = 1; count = 0
def rhythm(q, d):
    """moments in seconds at which the camera sinks"""
    w = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(q['t']), '-i', f"{raw}/../hi/{q['src']}", '-t', str(d * q.get('speed', 1)), '-vf', 'fps=30,scale=480:270,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    g = np.frombuffer(w, np.uint8).reshape(-1, 270, 480); y = [0.]
    for a, b in zip(g, g[1:]):
        p = cv2.goodFeaturesToTrack(a, 200, .01, 8)
        if p is None: y.append(y[-1]); continue
        r, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None); k = st[:, 0] == 1; y.append(y[-1] + (float(np.median((r - p)[k][:, 0, 1])) if k.sum() > 8 else 0))
    y = np.array(y); k = np.ones(23) / 23; y = y - np.convolve(np.pad(y, 11, 'edge'), k, 'valid'); y = np.convolve(np.pad(y, 2, 'edge'), np.ones(5) / 5, 'valid')
    F = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1024)); f = np.fft.rfftfreq(1024, 1 / 30); m = (f > 1.35) & (f < 2.3); hz = float(f[m][F[m].argmax()]); clear = float(F[m].max() / (F[(f > .8) & (f < 6)].mean() + 1e-9))
    ph = np.angle(np.sum(y * np.exp(-2j * np.pi * hz * np.arange(len(y)) / 30))); first = (-ph / (2 * np.pi * hz)) % (1 / hz)
    return hz, clear, first
for w in C['steps']:
    s = S[w['shot']]; t0 = s['start'] / 30; d = s['frames'] / 30; hz, clear, first = rhythm(Q[w['shot']], d) if 'src' in Q.get(w['shot'], {}) and Q[w['shot']]['kind'] == 'clip' and not w.get('hz') else (w.get('hz', 1.75), 0, .1)
    if clear < 2.2: hz, first = w.get('hz', 1.75), .12
    tm = t0 + first
    while tm < t0 + d - .05:
        at = tm + rng.normal(0, .012)
        if at - last > .36:
            x = B[order[used % len(B)]]; used += 1; r = int(rng.integers(96, 105)); x = resample_poly(x, 100, r)[:int(.3 * SR)]; lp = butter(2, w.get('low', 4200), 'lowpass', fs=SR, output='sos'); x = sosfilt(lp, x)
            edge = min(1, (tm - t0 + .35) / .7, (t0 + d - tm + .1) / .8); g = 10 ** ((w['level'] + rng.normal(0, 1.3)) / 20) * max(.25, edge) / (np.abs(x).max() + 1e-9); foot = -foot; pan = .5 + foot * .07 + w.get('pan', 0)
            i = int(at * SR); j = min(N, i + len(x))
            if i >= 0 and j > i: bus[i:j, 0] += x[:j - i] * g * np.cos(pan * np.pi / 2) * 1.414; bus[i:j, 1] += x[:j - i] * g * np.sin(pan * np.pi / 2) * 1.414
            last = at; count += 1
        tm += 1 / hz
    if w.get('room'):
        from scipy.signal import fftconvolve
        L = int(w['room'] * SR); ir = rng.normal(0, 1, (L, 2)) * np.exp(-np.linspace(0, 7, L))[:, None]; ir[:int(.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); a, b = int(t0 * SR), min(N, int((t0 + d) * SR)); wet = fftconvolve(bus[a:b], ir, axes=0)[:min(N - a, b - a + L)]; bus[a:a + len(wet)] += .5 * wet.astype(np.float32)
    info.append(f"{w['shot']} {hz:.2f}/s{'' if clear >= 2.2 else ' (assumed)'}")
sf.write(out, bus, SR); print(count, 'steps from', len(B), 'recordings, none used twice' if count <= len(B) else f'recordings, {count - len(B)} used again'); print(', '.join(info))
