"""Joins a name in its own language to the end of an English phrase of the same narrator.
python splice.py <line.wav> <phrase end in s> <rest start in s> <name.wav> <name start in s> <out.wav> [pause before the rest]"""
import sys, numpy as np, soundfile as sf, librosa
f, a, b, n, c, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), sys.argv[6]; gap = float(sys.argv[7]) if len(sys.argv) > 7 else .38
y, sr = sf.read(f, dtype='float32'); z, s2 = sf.read(n, dtype='float32'); z = librosa.resample(z, orig_sr=s2, target_sr=sr) if s2 != sr else z
z = z[int(c * sr):]; r = lambda x: np.sqrt(np.mean(x[np.abs(x) > .05 * np.abs(x).max()] ** 2)); head = y[:int(a * sr)].copy(); z = z * min(1.6, r(head) / r(z)) * .97
k = int(.012 * sr); w = np.linspace(0, 1, k, dtype=np.float32); head[-k:] = head[-k:] * w[::-1] + z[:k] * w; o = [head, z[k:]]
if b > 0: x = y[int(b * sr):].copy(); x[:k] *= w; o += [np.zeros(int(gap * sr), np.float32), x]
sf.write(out, np.concatenate(o), sr); print(out, round(len(np.concatenate(o)) / sr, 2))
