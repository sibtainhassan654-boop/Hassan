"""Picks the take of every line that fits the others. The owner chose this sound on 31 December 2026 ("voice A").
python engine/choose.py <script.json> <voice dir>   takes come from narrate.py --takes 4 (or more)
Counts: every word heard, a calm pace (about 2.8 words a second), the pitch of the narrator (about 128 Hz), no jump between start and rest."""
import glob, json, re, shutil, sys
import librosa, numpy as np
from transformers import pipeline
S, V = json.load(open(sys.argv[1])), sys.argv[2]; asr = pipeline('automatic-speech-recognition', 'openai/whisper-base.en'); norm = lambda t: re.sub(r"[^a-z ]", ' ', t.lower().replace('-', ' ')).split()
for l in S['lines']:
    F = sorted(glob.glob(f"{V}/{l['id']}.take*.wav")); R = []
    if len(F) < 2: continue
    for f in F:
        y, sr = librosa.load(f, sr=16000); want, got = norm(l.get('spoken', l['text'])), norm(asr(y.copy(), generate_kwargs={'max_new_tokens': 120})['text']); hits = sum(w in got for w in want) / len(want)
        p = librosa.pyin(y, fmin=60, fmax=350, sr=sr)[0]; t = np.arange(len(p)) * 512 / sr; ok = ~np.isnan(p); m = np.median(p[ok]); cut = min(2.5, t[-1] / 2); a, b = p[ok & (t < cut)], p[ok & (t >= cut)]
        jump = abs(12 * np.log2(np.median(b) / np.median(a))) if len(a) > 5 and len(b) > 5 else 0; sp = librosa.effects.split(y, top_db=35); pace = len(l['text'].split()) / (sum(e - s for s, e in sp) / sr)
        R.append((hits * 12 - abs(12 * np.log2(m / 128)) * .45 - jump * .35 - abs(pace - 2.8) * 1.6, f, round(hits, 2), int(m), round(jump, 1), round(pace, 2)))
    R.sort(reverse=True); shutil.copy(R[0][1], f"{V}/{l['id']}.wav"); print(l['id'].ljust(8), *[f"{r[1][-5]}:{r[0]:.1f} (hits {r[2]}, {r[3]} Hz, jump {r[4]}, {r[5]} w/s)" for r in R], sep='  ', flush=True)
