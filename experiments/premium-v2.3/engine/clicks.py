"""Own small sounds, made from noise (nothing downloaded): split flaps and a ticket punch. python engine/clicks.py <dir>"""
import os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR = 48000; d = sys.argv[1]; os.makedirs(d, exist_ok=True); r = np.random.default_rng(5)
band = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def click(n, dec, a, b): x = r.normal(0, 1, int(n * SR)) * np.exp(-np.arange(int(n * SR)) / SR / dec); return band(x, a, b)
def flaps(dur, name):
    y = np.zeros(int((dur + .2) * SR)); t = 0
    while t < dur:
        k = click(.03, .0035, 900 + r.uniform(0, 500), 5200) + .5 * click(.03, .007, 250, 900); i = int(t * SR); y[i:i + len(k)] += k * r.uniform(.45, 1) * (1 if t < dur - .1 else .8)
        t += r.uniform(.016, .034) * (1 + .8 * t / dur)
    k = click(.06, .01, 300, 2600) * 1.3; i = int(dur * SR); y[i:i + len(k)] += k; pan = np.stack([y, np.roll(y, int(.0006 * SR)) * .9], 1); sf.write(f'{d}/{name}.wav', (pan / np.abs(pan).max() * .8).astype(np.float32), SR)
flaps(.62, 'flaps'); flaps(.4, 'flaps2')
y = np.zeros(int(.3 * SR))
for t, k in ((0, click(.05, .004, 1500, 7000)), (.062, click(.09, .011, 500, 3800) * 1.6), (.075, click(.12, .02, 130, 500) * 2)): i = int(t * SR); y[i:i + len(k)] += k
sf.write(f'{d}/punch.wav', np.repeat((y / np.abs(y).max() * .8).astype(np.float32)[:, None], 2, 1), SR)
