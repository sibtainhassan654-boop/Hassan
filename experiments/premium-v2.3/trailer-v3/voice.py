"""Cuts the two chosen recordings at their pauses and sets every phrase at its place. Nothing is sped up.
python trailer-v3/voice.py <work>   reads the recordings named in words.json -> phrases.json, voice.wav, and the same voice in phrases/"""
import json, os, sys
import librosa, numpy as np, soundfile as sf
from transformers import pipeline
W = sys.argv[1]; P = json.load(open(os.path.join(os.path.dirname(__file__), 'words.json'))); SR = 48000
asr = pipeline('automatic-speech-recognition', 'openai/whisper-base.en'); norm = lambda t: ''.join(c for c in t.lower() if c.isalnum()); os.makedirs(W + '/phrases', exist_ok=True)
out = np.zeros(int(P['total'] * SR), np.float32); lines = []; loud = lambda z: np.sqrt((z[abs(z) > .1 * abs(z).max()] ** 2).mean())
for rec in dict.fromkeys(l['rec'] for l in P['voice']):
    y, sr = librosa.load(f'{W}/rec/{rec}.wav', sr=SR); w = asr(librosa.resample(y, orig_sr=SR, target_sr=16000), return_timestamps='word')['chunks']; L = [l for l in P['voice'] if l['rec'] == rec]; i = 0; cuts = [0]; h = int(.01 * SR)
    e = np.array([np.sqrt(np.mean(y[k:k + h] ** 2)) for k in range(0, len(y) - h, h)]); q = e < .06 * np.quantile(e, .95)
    for a, b in zip(L, L[1:]):  # the longest silence close to the first word of the next phrase
        first = norm(b['text'].split()[0]); J = [j for j in range(i + max(1, len(a['text'].split()) - 3), len(w)) if norm(w[j]['text']) == first or (first == 'stationwalk' and norm(w[j]['text']).startswith('station'))]; j = J[-1] if first == 'stationwalk' else J[0]; lo, hi = int((w[j]['timestamp'][0] - .6) * 100), int((w[j]['timestamp'][0] + .35) * 100); best = (0, 0); k = max(lo, 0)
        while k < hi:
            m = k
            while m < len(q) and q[m]: m += 1
            best = max(best, (m - k, k)); k = max(m, k + 1)
        assert best[0] >= 6, (a['text'], best); cuts.append((best[1] + best[0] // 2) * h); i = j
    cuts.append(len(y))
    for l, a, b in zip(L, cuts, cuts[1:]):
        z, t = librosa.effects.trim(y[a:b], top_db=l.get('db', 38), hop_length=128, frame_length=512); z = z[:int(l.get('max', 99) * SR)]; z = np.concatenate([z, np.zeros(int(.05 * SR), np.float32)]); z[:240] *= np.linspace(0, 1, 240); z[-3600:] *= np.linspace(1, 0, 3600)
        z *= np.clip(.075 / loud(z), .8, 1.3); s = int(l['at'] * SR); out[s:s + len(z)] += z[:len(out) - s]; end = l['at'] + len(z) / SR; sf.write(f"{W}/phrases/{l['id']}.wav", z, SR); lines.append(dict(id=l['id'], text=l['text'], start=l['at'], end=round(end, 3), words=[dict(w=l['text'], a=l['at'], b=end)])); print(l['id'], l['at'], '-', round(end, 2), l['text'])
for a, b in zip(lines, lines[1:]):
    if a['end'] + .02 >= b['start']: print('TOO CLOSE', a['id'], b['id'], a['end'], b['start'])
sf.write(W + '/voice.wav', out, SR); json.dump(lines, open(W + '/phrases.json', 'w'), indent=1, ensure_ascii=False)
