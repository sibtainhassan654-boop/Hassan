"""Narration with Qwen3-TTS (Ryan), one file per line, best of several takes.

python narrate.py <script.json> <out dir> [--takes 2] [--only id,id] [--pron pronunciation.json]
Every take is listened to by a speech recogniser: missing words, laughter and rushed takes lose points.
"""
import argparse, hashlib, json, os, re, sys, time
import librosa, numpy as np, soundfile as sf, torch
from qwen_tts import Qwen3TTSModel
from transformers import pipeline

ap = argparse.ArgumentParser()
ap.add_argument('script'); ap.add_argument('out'); ap.add_argument('--takes', type=int, default=2); ap.add_argument('--only'); ap.add_argument('--pron')
a = ap.parse_args()
torch.set_num_threads(4)
s = json.load(open(a.script, encoding='utf-8')); os.makedirs(a.out, exist_ok=True)
pron = json.load(open(a.pron, encoding='utf-8')) if a.pron else {}
model = Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', device_map='cpu', dtype=torch.bfloat16)
# keep the weights in memory instead of reading them from the disk again and again (30 times faster here)
for q in list(model.model.parameters()) + list(model.model.buffers()): q.data = q.data.clone()
asr = pipeline('automatic-speech-recognition', 'openai/whisper-base.en')
norm = lambda t: re.sub(r"[^a-z ]", ' ', t.lower().replace('-', ' ')).split()

def score(y, sr, text):
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000)
    heard = asr(y16.copy(), generate_kwargs={'max_new_tokens': 120})['text']
    want, got = norm(text), norm(heard)
    hits = sum(w in got for w in want) / len(want)
    voiced = librosa.effects.split(y, top_db=35)
    speech = sum(e - b for b, e in voiced) / sr
    wps = len(want) / max(.1, speech)
    f0 = librosa.pyin(y16, fmin=60, fmax=350, sr=16000, frame_length=1024)[0]; f0 = f0[~np.isnan(f0)]
    semis = float(np.std(12 * np.log2(f0 / np.median(f0)))) if len(f0) else 0
    # clear words first; then a natural pace (2.9 to 3.6 words a second) and lively intonation
    return hits * 10 - max(0, wps - 3.6) * 3 - max(0, 2.9 - wps) * 3 + min(semis, 5) * .25, dict(hits=round(hits, 2), wps=round(wps, 2), semis=round(semis, 1), heard=heard.strip())

for l in s['lines']:
    if a.only and l['id'] not in a.only.split(','): continue
    text = l.get('spoken', l['text'])
    for k, v in pron.items(): text = text.replace(k, v)
    style = l.get('style', s['style'])
    key = hashlib.sha1(json.dumps([text, style, a.takes]).encode()).hexdigest()[:10]
    f = f"{a.out}/{l['id']}.wav"; stamp = f + '.key'
    if os.path.exists(f) and os.path.exists(stamp) and open(stamp).read() == key: continue
    best = None
    for k in range(a.takes):
        torch.manual_seed(7 + k); t = time.time()
        w, sr = model.generate_custom_voice(text=text, language='English', speaker=s['voice'], instruct=style, max_new_tokens=int(12.5 * (len(text) / 6 + 5)))
        y = np.asarray(w[0], dtype=np.float32)
        y, _ = librosa.effects.trim(y, top_db=40)
        sc, info = score(y, sr, l.get('spoken', l['text']))
        print(l['id'], k, round(sc, 2), round(len(y) / sr, 1), 's in', round(time.time() - t), info, flush=True)
        sf.write(f"{a.out}/{l['id']}.take{k}.wav", y, sr)
        if best is None or sc > best[0]: best = (sc, y, sr)
    sf.write(f, best[1], best[2]); open(stamp, 'w').write(key)
