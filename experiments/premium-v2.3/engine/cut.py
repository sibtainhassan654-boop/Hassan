"""Cuts one recording into two lines at its longest pause near a word, so both parts keep the same voice.
python engine/cut.py <recording.wav> <word after the pause, one:2 = its second place> <first.wav> <second.wav>"""
import sys, librosa, numpy as np, soundfile as sf
from transformers import pipeline
y, sr = sf.read(sys.argv[1]); w = pipeline('automatic-speech-recognition', 'openai/whisper-base.en')(librosa.resample(y.astype('float32'), orig_sr=sr, target_sr=16000), return_timestamps='word')['chunks']
word, _, nth = sys.argv[2].partition(':'); i = [i for i, x in enumerate(w) if i and x['text'].strip().lower().startswith(word)][int(nth or 1) - 1]; a, b = w[i - 1]['timestamp'][0], w[i]['timestamp'][1]; h = int(.01 * sr)
e = np.array([np.sqrt(np.mean(y[k:k + 2 * h] ** 2)) for k in range(int(a * sr), int(b * sr), h)]); q = e < .12 * np.quantile(np.abs(y), .95); best, k = (0, 0), 0
while k < len(q):
    j = k
    while j < len(q) and q[j]: j += 1
    best = max(best, (j - k, k)); k = max(j, k + 1)
c = int(a * sr) + (best[1] + best[0] // 2) * h; T = lambda z: librosa.effects.trim(z, top_db=40)[0]; sf.write(sys.argv[3], T(y[:c]), sr); sf.write(sys.argv[4], T(y[c:]), sr); print('pause', best[0] * 10, 'ms at', round(c / sr, 2), 'of', round(len(y) / sr, 2))
