"""Audio toolkit: offline Urdu TTS (espeak-ng), procedurally synthesised
sound effects, a desi chiptune beat, and a simple mixer. All free, no APIs.

Everything works on mono float32 numpy arrays at SR Hz.
"""
import json
import math
import os
import subprocess
import wave

import numpy as np

SR = 44100
FPS = 30
_rng = np.random.default_rng(7)

VOICES = {
    # speaker: (espeak voice, pitch 0-99, speed wpm, ffmpeg post filter)
    'chacha': ('ur+m3', 32, 150, 'asetrate=44100*0.94,aresample=44100,atempo=1.06,equalizer=f=2500:t=q:w=1:g=4'),
    'vendor': ('ur+m1', 58, 170, 'equalizer=f=3000:t=q:w=1:g=3'),
    'rickshawala': ('ur+m1', 44, 178, 'asetrate=44100*1.02,aresample=44100,equalizer=f=1800:t=q:w=1:g=3,volume=1.2'),
    'conductor': ('ur+m7', 70, 205, 'asetrate=44100*1.06,aresample=44100,atempo=0.95,highpass=f=300,lowpass=f=5000,volume=1.4'),
}


# ----------------------------------------------------------------------------- io
def read_wav(path):
    with wave.open(path) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        data = data.reshape(-1, 2).mean(axis=1)
    assert sr == SR, sr
    return data


def write_wav(path, data, stereo=None):
    with wave.open(path, 'wb') as w:
        if stereo is not None:
            st = np.clip(stereo, -1, 1)
            w.setnchannels(2)
            pcm = (st * 32767).astype(np.int16)
        else:
            w.setnchannels(1)
            pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def tts(text, speaker, out_path):
    voice, pitch, speed, post = VOICES[speaker]
    raw = out_path + '.raw.wav'
    subprocess.run(['espeak-ng', '-v', voice, '-p', str(pitch), '-s', str(speed), '-a', '160', '-w', raw, text], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', raw, '-af',
                    f'{post},aresample={SR},silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                    f'silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-16:TP=-1.5',
                    '-ar', str(SR), '-ac', '1', out_path], check=True)
    os.remove(raw)
    return read_wav(out_path)


def envelope(sig, fps=FPS):
    """Per-video-frame loudness 0..1 (drives jaw / mouth animation)."""
    hop = SR // fps
    n = int(math.ceil(len(sig) / hop))
    env = np.array([np.sqrt(np.mean(sig[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    if env.max() > 0:
        env = env / env.max()
    return env.tolist()


# ----------------------------------------------------------------------------- synth helpers
def t_(dur):
    return np.arange(int(dur * SR)) / SR


def adsr(n, a=0.01, d=0.05, s=0.7, r=0.1):
    a_, d_, r_ = int(a * SR), int(d * SR), int(r * SR)
    s_ = max(0, n - a_ - d_ - r_)
    env = np.concatenate([np.linspace(0, 1, a_, endpoint=False), np.linspace(1, s, d_, endpoint=False),
                          np.full(s_, s), np.linspace(s, 0, r_)])
    return np.pad(env, (0, max(0, n - len(env))))[:n]


def osc(freq, dur, kind='sine'):
    t = t_(dur)
    if callable(freq):
        ph = 2 * np.pi * np.cumsum(freq(t)) / SR
    else:
        ph = 2 * np.pi * freq * t
    if kind == 'sine':
        return np.sin(ph)
    if kind == 'square':
        return np.sign(np.sin(ph)) * 0.6
    if kind == 'saw':
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if kind == 'tri':
        return 2 * np.abs(2 * ((ph / (2 * np.pi)) % 1) - 1) - 1
    raise ValueError(kind)


def noise(dur):
    return _rng.uniform(-1, 1, int(dur * SR))


def lowpass(x, cutoff):
    """One-pole low-pass (cutoff Hz, or array per sample)."""
    y = np.zeros_like(x)
    c = np.broadcast_to(np.asarray(cutoff, dtype=np.float32), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    a = 1 - math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


# ----------------------------------------------------------------------------- sound effects
def sfx_whoosh(dur=0.5):
    n = noise(dur)
    t = t_(dur)
    sweep = 400 + 3500 * np.sin(np.pi * t / dur)
    return lowpass(n, sweep) * np.sin(np.pi * t / dur) ** 2 * 0.9


def sfx_bus_horn(dur=1.4):
    """Musical 'pressure horn' that Karachi buses love: three tone melody."""
    out = []
    for f, d in ((523, 0.35), (659, 0.35), (784, 0.7)):
        tone = sum(osc(f * k, d, 'saw') / k for k in (1, 1.5, 2))
        out.append(tone * adsr(len(tone), 0.02, 0.05, 0.8, 0.06) * 0.35)
    return np.concatenate(out)[:int(dur * SR)]


def sfx_car_horn(dur=0.7, double=True):
    """Small-car horn: two detuned square tones, 'peep-peeeep'."""
    def peep(d):
        tone = osc(420, d, 'square') * 0.5 + osc(505, d, 'square') * 0.5
        return lowpass(tone, 2500) * adsr(len(tone), 0.01, 0.03, 0.9, 0.04) * 0.45
    if not double:
        return peep(dur)
    return np.concatenate([peep(0.16), np.zeros(int(0.07 * SR)), peep(dur)])


def sfx_car_pass(dur=1.2):
    """A car zooming past close by: engine + tyre noise with a doppler-ish sweep."""
    t = t_(dur)
    env = np.exp(-((t - dur * 0.45) / (dur * 0.18)) ** 2)
    f = lambda tt: 140 - 50 * np.tanh((tt - dur * 0.45) * 8)
    eng = osc(f, dur, 'saw') * 0.25
    return (lowpass(noise(dur), 1800) * 0.8 + eng) * env


def sfx_rickshaw(dur=2.0):
    t = t_(dur)
    pulses = (np.sin(2 * np.pi * 22 * t) > 0.6).astype(np.float32)
    eng = lowpass(noise(dur) * pulses, 900) * 2.0 + osc(44, dur, 'saw') * 0.15
    return eng * adsr(len(t), 0.2, 0.1, 0.9, 0.4) * 0.6


def sfx_bike(dur=1.5):
    t = t_(dur)
    f = lambda tt: 90 + 40 * tt / dur
    return (osc(f, dur, 'saw') * 0.3 + lowpass(noise(dur), 1500) * 0.3) * adsr(len(t), 0.2, 0.1, 0.8, 0.5)


def sfx_boing(dur=0.6):
    f = lambda t: 180 + 260 * np.exp(-t * 6) * np.cos(t * 40) ** 2
    return osc(f, dur, 'sine') * np.exp(-t_(dur) * 4) * 0.8


def sfx_splash(dur=1.0):
    t = t_(dur)
    body = lowpass(noise(dur), 2500 * np.exp(-t * 3) + 200) * np.exp(-t * 4) * 2.2
    plop = osc(lambda tt: 300 * np.exp(-tt * 9) + 80, dur, 'sine') * np.exp(-t * 10)
    return body + plop * 0.8


def sfx_dun_dun_dun():
    out = []
    for f, d in ((110, 0.32), (103.8, 0.32), (82.4, 1.4)):
        tone = sum(osc(f * k, d, 'saw') * (0.6 / k) for k in (1, 2, 3)) + osc(f / 2, d, 'sine') * 0.6
        tone = lowpass(tone, 1400)
        out.append(tone * adsr(len(tone), 0.01, 0.1, 0.7, 0.15 if d < 1 else 0.9) * 0.55)
        out.append(np.zeros(int(0.06 * SR)))
    return np.concatenate(out)


def sfx_mission_start():
    notes = (523, 659, 784, 1046)
    out = [osc(f, 0.09, 'square') * adsr(int(0.09 * SR), 0.005, 0.02, 0.6, 0.02) for f in notes]
    tail = osc(1046, 0.5, 'square') * adsr(int(0.5 * SR), 0.005, 0.1, 0.5, 0.3)
    return np.concatenate(out + [tail]) * 0.35


def sfx_mission_fail():
    out = []
    for f, d in ((392, 0.25), (370, 0.25), (349, 0.25), (330, 1.2)):
        v = osc(lambda t: f * (1 + 0.01 * np.sin(2 * np.pi * 6 * t)), d, 'saw')
        v = lowpass(v, 1800)
        out.append(v * adsr(len(v), 0.01, 0.05, 0.8, 0.2 if d < 1 else 0.8) * 0.45)
    return np.concatenate(out)


def sfx_bonus():
    return np.concatenate([osc(f, 0.08, 'square') * 0.3 for f in (988, 1319, 1568, 2093)] +
                          [osc(2093, 0.3, 'square') * np.exp(-t_(0.3) * 8) * 0.3])


def sfx_meow(dur=0.75, pitch=1.0):
    t = t_(dur)
    f0 = lambda tt: pitch * (520 + 260 * np.sin(np.pi * np.clip(tt / dur, 0, 1)) - 140 * (tt / dur) ** 2) * (1 + 0.02 * np.sin(2 * np.pi * 7 * tt))
    v = sum(osc(lambda tt, k=k: f0(tt) * k, dur, 'sine') / k ** 1.2 for k in (1, 2, 3, 4))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    form = 0.6 + 0.4 * np.sin(np.pi * t / dur)  # "m-eee-ow" brightness
    return v * env * form * 0.45


def sfx_cup_crash():
    t = t_(0.7)
    crash = lowpass(noise(0.7), 6000) * np.exp(-t * 9)
    ring = sum(osc(f, 0.7, 'sine') for f in (2200, 3100, 4300)) * np.exp(-t * 6) * 0.15
    return crash + ring


def sfx_zap(dur=0.5):
    t = t_(dur)
    buzz = osc(lambda tt: 60 + 2000 * (_rng.random(len(tt)) > 0.97), dur, 'square') * 0.3
    return (buzz + noise(dur) * 0.4 * (np.sin(2 * np.pi * 30 * t) > 0)) * np.exp(-t * 3)


def sfx_thud():
    t = t_(0.4)
    return (osc(lambda tt: 120 * np.exp(-tt * 8) + 40, 0.4, 'sine') + lowpass(noise(0.4), 500) * 0.8) * np.exp(-t * 9)


def sfx_scratch(dur=0.35):
    """record scratch for 'freeze-frame' moments"""
    t = t_(dur)
    f = lambda tt: 300 + 900 * np.abs(np.sin(2 * np.pi * 5 * tt))
    return (osc(f, dur, 'saw') * 0.3 + lowpass(noise(dur), 3000) * 0.4) * adsr(len(t), 0.005, 0.05, 0.7, 0.1)


def sfx_step():
    t = t_(0.08)
    return lowpass(noise(0.08), 900) * np.exp(-t * 60) * 0.6


def sfx_coin():
    return np.concatenate([osc(1318, 0.07, 'square'), osc(1760, 0.25, 'square') * np.exp(-t_(0.25) * 10)]) * 0.25


def ambience(dur):
    """City bed: traffic rumble, distant horns, chatter-like blips, crows."""
    n = int(dur * SR)
    rumble = lp_fast(noise(dur), 180) * 1.2
    chatter = np.zeros(n)
    rnd = np.random.default_rng(3)
    for _ in range(int(dur * 2.5)):
        s = rnd.integers(0, n - SR)
        d = rnd.uniform(0.1, 0.35)
        f = rnd.uniform(140, 260)
        seg = osc(lambda tt: f * (1 + 0.15 * np.sin(2 * np.pi * rnd.uniform(3, 7) * tt)), d, 'saw') * adsr(int(d * SR), 0.02, 0.05, 0.6, 0.05)
        chatter[s:s + len(seg)] += lowpass(seg, 900)[:n - s] * 0.05
    for _ in range(int(dur / 4)):  # distant horns
        s = rnd.integers(0, n - SR)
        h = osc(rnd.uniform(380, 520), 0.3, 'saw') * adsr(int(0.3 * SR), 0.02, 0.05, 0.8, 0.05) * 0.03
        chatter[s:s + len(h)] += h
    return rumble * 0.25 + chatter


def music(dur, bpm=118, seed=2):
    """Original desi chiptune groove: dholak-style drums, bass, raag-ish lead."""
    n = int(dur * SR)
    out = np.zeros(n)
    beat = 60 / bpm
    step = beat / 2
    # Bhairav-flavoured scale (C Db E F G Ab B) around A3
    scale = [0, 1, 4, 5, 7, 8, 11, 12]
    root = 196.0  # G3
    rnd = np.random.default_rng(seed)
    dha = lambda: osc(lambda t: 90 * np.exp(-t * 14) + 55, 0.25, 'sine') * np.exp(-t_(0.25) * 9) * 0.9
    na = lambda: (lowpass(noise(0.06), 5000) * 0.6 + osc(1800, 0.06, 'sine') * 0.3) * np.exp(-t_(0.06) * 60)
    ge = lambda: osc(lambda t: 130 + 40 * np.exp(-t * 4), 0.3, 'sine') * np.exp(-t_(0.3) * 6) * 0.5
    pattern = ['D', 'n', 'n', 'D', 'G', 'n', 'D', 'n']  # kehrwa-ish
    melody = [0, 2, 3, 4, 3, 2, 1, 0, 4, 5, 4, 3, 2, 3, 1, 0]
    i = 0
    t = 0.0
    while t < dur:
        s = int(t * SR)
        p = pattern[i % 8]
        snd = dha() if p == 'D' else ge() if p == 'G' else na()
        out[s:s + len(snd)] += snd[:n - s] * 0.5
        if i % 2 == 0:  # bass on beats
            deg = melody[(i // 8) % len(melody)]
            f = root / 2 * 2 ** (scale[deg % 8] / 12)
            b = osc(f, step * 1.8, 'tri') * adsr(int(step * 1.8 * SR), 0.01, 0.1, 0.6, 0.1)
            out[s:s + len(b)] += b[:n - s] * 0.28
        if i % 2 == 0 and (i // 16) % 2 == 1:  # lead every other bar
            deg = melody[(i // 2) % len(melody)]
            f = root * 2 * 2 ** (scale[deg % 8] / 12)
            ld = osc(lambda tt: f * (1 + 0.012 * np.sin(2 * np.pi * 6 * tt)), step * 1.9, 'square')
            ld = ld * adsr(len(ld), 0.01, 0.05, 0.6, 0.08)
            out[s:s + len(ld)] += ld[:n - s] * 0.09
        t += step
        i += 1
    return out


SFX = {
    'whoosh': sfx_whoosh, 'bus_horn': sfx_bus_horn, 'rickshaw': sfx_rickshaw, 'bike': sfx_bike,
    'boing': sfx_boing, 'splash': sfx_splash, 'dun_dun_dun': sfx_dun_dun_dun,
    'mission_start': sfx_mission_start, 'mission_fail': sfx_mission_fail, 'bonus': sfx_bonus,
    'meow': sfx_meow, 'cup_crash': sfx_cup_crash, 'zap': sfx_zap, 'thud': sfx_thud,
    'scratch': sfx_scratch, 'step': sfx_step, 'coin': sfx_coin,
    'car_horn': sfx_car_horn, 'car_pass': sfx_car_pass,
}


# ----------------------------------------------------------------------------- mixing
class Mix:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.L = np.zeros(self.n, dtype=np.float32)
        self.R = np.zeros(self.n, dtype=np.float32)

    def add(self, sig, frame, gain=1.0, pan=0.0):
        s = int(frame / FPS * SR)
        if s >= self.n:
            return
        e = min(self.n, s + len(sig))
        seg = sig[:e - s] * gain
        self.L[s:e] += seg * math.sqrt((1 - pan) / 2) * 1.414
        self.R[s:e] += seg * math.sqrt((1 + pan) / 2) * 1.414

    def duck(self, intervals, amount=0.4, target=None):
        """Return a gain curve that is `amount` during intervals (frames)."""
        g = np.ones(self.n, dtype=np.float32)
        for f0, f1 in intervals:
            s, e = int(f0 / FPS * SR), int(f1 / FPS * SR)
            g[max(0, s):min(self.n, e)] = amount
        k = int(0.08 * SR)
        g = np.convolve(g, np.ones(k) / k, mode='same')
        return g

    def write(self, path):
        st = np.stack([self.L, self.R], axis=1)
        peak = np.abs(st).max()
        if peak > 0.98:
            st = st / peak * 0.98
        write_wav(path, None, stereo=st)
