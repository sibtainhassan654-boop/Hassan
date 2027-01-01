"""Own clock sounds (made from noise, nothing downloaded) and the two halves of the score with the breath before the step.
python trailer-v2/sound.py <work> <quiet.wav> <wide.wav>"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
W, A, B = sys.argv[1:4]; H = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(H + '/plan.json')); at = dict(P['cuts']); SR = 48000; r = np.random.default_rng(3); os.makedirs(W + '/clock', exist_ok=True)
band = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def click(n, dec, a, b): return band(r.normal(0, 1, int(n * SR)) * np.exp(-np.arange(int(n * SR)) / SR / dec), a, b)
def save(n, parts, d=.35):
    y = np.zeros(int(d * SR))
    for t, x in parts: i = int(t * SR); y[i:i + len(x)] += x[:len(y) - i]
    sf.write(f'{W}/clock/{n}.wav', np.repeat((y / abs(y).max() * .8).astype(np.float32)[:, None], 2, 1), SR)
ring = lambda f, n, dec: np.sin(2 * np.pi * f * np.arange(int(n * SR)) / SR) * np.exp(-np.arange(int(n * SR)) / SR / dec)
save('tick', [(0, click(.05, .003, 1800, 6500)), (0, .10 * ring(2350, .08, .012)), (.011, .6 * click(.06, .006, 500, 2200))])
save('tock', [(0, click(.05, .003, 1300, 5000)), (0, .10 * ring(1780, .08, .014)), (.012, .7 * click(.06, .007, 380, 1700))])
save('gear', [(0, click(.06, .005, 900, 5200)), (.05, 1.3 * click(.09, .012, 300, 2600)), (.062, 1.5 * click(.14, .03, 90, 420)), (.15, .35 * click(.05, .004, 1500, 6000))], .5)
fade = lambda x, i, o: x * np.minimum(1, np.minimum(np.arange(len(x)) / max(1, i * SR), (len(x) - np.arange(len(x))) / max(1, o * SR)))[:, None] ** 1.3
step = at['d1_shoe']; N = int((P['total'] + .2) * SR); y = np.zeros((N, 2)); q = sf.read(A, always_2d=True)[0]; w = sf.read(B, always_2d=True)[0]; rms = lambda x: np.sqrt((x ** 2).mean())
a0 = .9; n = int((step - .22 - a0) * SR); q = fade(q[int(float(os.environ.get('A0', 0)) * SR):][:n], 1.2, .16); y[int(a0 * SR):int(a0 * SR) + len(q)] += q / rms(q) * .05
b0 = step + .42; n = int((P['total'] - b0) * SR); w = fade(w[int(float(os.environ.get('B0', 0)) * SR):][:n], .9, 1.8); y[int(b0 * SR):int(b0 * SR) + len(w)] += w / rms(w) * .09
sf.write(W + '/score.wav', (y / abs(y).max() * .9).astype(np.float32), SR); print('score', N / SR, 's, step at', step)
