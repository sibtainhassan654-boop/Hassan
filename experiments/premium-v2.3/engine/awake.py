"""How awake the first words of an opening sound. python engine/awake.py <seconds> file.wav ...
A tired start is low, flat, soft and dull. Measures the first phrase: pitch, pitch range, loudness against the rest, brightness, words heard."""
import sys, os, librosa, numpy as np
from transformers import pipeline
a = pipeline('automatic-speech-recognition', 'openai/whisper-base.en'); n = float(sys.argv[1])
def m(y):
    p = librosa.pyin(y, fmin=60, fmax=350, sr=16000)[0]; p = p[~np.isnan(p)]; e = librosa.feature.rms(y=y)[0]; v = e > .2 * e.max(); S = np.abs(librosa.stft(y, n_fft=1024, hop_length=512)) ** 2; F = librosa.fft_frequencies(sr=16000, n_fft=1024); S = S[:, :len(v)][:, v[:S.shape[1]]]
    return np.median(p), 12 * np.log2(np.percentile(p, 92) / np.percentile(p, 8)), 20 * np.log10(e[v].mean() + 1e-9), 10 * np.log10(S[F > 1500].sum() / S[F < 1500].sum())
for f in sys.argv[2:]:
    y = librosa.effects.trim(librosa.load(f, sr=16000)[0], top_db=35)[0]; x, r = m(y[:int(n * 16000)]), m(y[int(n * 16000):])
    print(os.path.basename(f)[:-4].ljust(14), f'{len(y) / 16000:5.1f} s  start {x[0]:4.0f} Hz range {x[1]:4.1f}  louder than rest {x[2] - r[2]:+5.1f} dB  bright {x[3]:6.1f}  | rest {r[0]:4.0f} Hz', '|', a(y.copy(), generate_kwargs={'max_new_tokens': 120})['text'][:200], flush=True)
