"""Voice and plan -> exact timing. Everything on the timeline hangs on the spoken lines.

python timing.py <script.json> <plan.json> <voice dir> <work dir>
Writes: voice.wav (all lines, natural pauses), timing.json (lines, words, shots, maps)."""
import difflib, json, os, re, sys
import librosa, numpy as np, soundfile as sf
from transformers import pipeline

script, plan, vdir, work = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3], sys.argv[4]
FPS, SR = 30, 48000
_asr = None
def asr(*a, **k):  # loaded only when a line has changed
    global _asr
    if _asr is None: _asr = pipeline('automatic-speech-recognition', 'openai/whisper-base.en')
    return _asr(*a, **k)
norm = lambda w: re.sub(r"[^a-z0-9']", '', w.lower())

def tighten(y, sr, longest):
    """shorten pauses inside a line to `longest` seconds: only the middle of a pause is taken out"""
    h = int(.01 * sr); e = np.array([np.sqrt(np.mean(y[i:i + 2 * h] ** 2)) for i in range(0, len(y) - h, h)]); quiet = e < .07 * np.quantile(e, .9)
    out, pos, i = [], 0, 0; fade = int(.008 * sr)
    while i < len(quiet):
        if not quiet[i]: i += 1; continue
        j = i
        while j < len(quiet) and (quiet[j] or (j + 3 < len(quiet) and quiet[j + 1:j + 4].all())): j += 1
        if i > 0 and j < len(quiet) and (j - i) * h / sr > longest:
            a, b = i * h + int(longest * .55 * sr), j * h - int(longest * .45 * sr); x = y[pos:a].copy(); x[-fade:] *= np.linspace(1, 0, fade); out.append(x); pos = b
        i = j + 1
    out.append(y[pos:].copy()); return np.concatenate(out)

def align(y, sr, line):
    """start and end time of every written word"""
    spoken = line.get('spoken', line['text']).split(); written = line['text'].split()
    heard = asr(librosa.resample(y, orig_sr=sr, target_sr=16000), return_timestamps='word', generate_kwargs={'max_new_tokens': 160})['chunks']
    h = [(norm(c['text']), c['timestamp'][0], c['timestamp'][1] or c['timestamp'][0] + .3) for c in heard if norm(c['text'])]
    S = [norm(w) for w in spoken]; T = [None] * len(S)
    for tag, a, b, c, d in difflib.SequenceMatcher(None, S, [x[0] for x in h], autojunk=False).get_opcodes():
        if tag == 'equal':
            for k in range(b - a): T[a + k] = h[c + k][1:]
        elif tag == 'replace':  # names the recogniser spells differently: share the time by word length
            t0, t1 = h[c][1], h[d - 1][2]; n = [len(S[k]) + 1 for k in range(a, b)]; acc = 0
            for k in range(a, b): T[k] = (t0 + (t1 - t0) * acc / sum(n), t0 + (t1 - t0) * (acc + n[k - a]) / sum(n)); acc += n[k - a]
    end = len(y) / sr
    for k in range(len(T)):
        if T[k] is None:
            p = T[k - 1][1] if k else 0; q = next((x[0] for x in T[k:] if x), end); T[k] = (p, max(p + .05, q))
    out, W = [None] * len(written), [norm(w) for w in written]
    for tag, a, b, c, d in difflib.SequenceMatcher(None, W, S, autojunk=False).get_opcodes():
        for k in range(a, b): out[k] = T[c + k - a] if tag == 'equal' else (T[min(c, len(T) - 1)][0], T[max(c, d - 1)][1])
    return [(w, *t) for w, t in zip(written, out)]

lines, clips, t = [], [], plan.get('start', .35)
for l in script['lines']:
    y, sr = sf.read(f"{vdir}/{l['id']}.wav"); y = tighten(y.astype(np.float32), sr, plan.get('pause', .30))
    rate = plan.get('tempo', {}).get(l['id'], 1)
    if rate != 1:
        sf.write(work + '/_a.wav', y, sr); os.system(f'ffmpeg -v error -y -i {work}/_a.wav -af atempo={rate} {work}/_b.wav'); y, sr = sf.read(work + '/_b.wav')
    y = librosa.resample(np.asarray(y, np.float32), orig_sr=sr, target_sr=SR); y *= .1 / np.sqrt(np.mean(y[np.abs(y) > .02 * np.abs(y).max()] ** 2))
    t += plan.get('gaps', {}).get(l['id'], 0)
    import hashlib
    ck = f"{work}/align/{hashlib.sha1(y.tobytes() + (l['text'] + l.get('spoken', '')).encode()).hexdigest()}.json"; os.makedirs(work + '/align', exist_ok=True)
    if os.path.exists(ck): words = [tuple(w) for w in json.load(open(ck))]
    else: words = align(y, SR, l); json.dump(words, open(ck, 'w'))
    lines.append(dict(id=l['id'], start=t, end=t + len(y) / SR, words=[dict(w=w, a=t + a, b=t + b) for w, a, b in words], gold=l.get('gold', []))); clips.append((t, y)); t += len(y) / SR + plan.get('gap', .32)
total = round(lines[-1]['end'] + plan.get('tail', 1.2), 3)
v = np.zeros(int(total * SR) + 1, np.float32)
for s, y in clips: i = int(s * SR); v[i:i + len(y)] += y[:len(v) - i]
sf.write(work + '/voice.wav', v, SR)
L = {l['id']: l for l in lines}

def when(a):
    """'dom', 'dom+1.2', 'dom.end-0.3', 'dom:finish' (start of the first word that begins like that)"""
    if isinstance(a, (int, float)): return float(a)
    m = re.fullmatch(r"(\w+)(?:\.(end)|:([\w']+))?([+-][\d.]+)?", a); l = L[m[1]]
    base = l['end'] if m[2] else next(w['a'] for w in l['words'] if norm(w['w']).startswith(norm(m[3]))) if m[3] else l['start']
    return base + float(m[4] or 0)

shots = [dict(s, start=round(when(s['at']) * FPS)) for s in plan['shots']]
for a, b in zip(shots, shots[1:]): a['frames'] = b['start'] - a['start']
shots[-1]['frames'] = round(total * FPS) - shots[-1]['start']
bad = [s['id'] for s in shots if s['frames'] < 12]
if bad: sys.exit(f'too short: {bad}')
json.dump(dict(total=total, frames=round(total * FPS), lines=lines, shots=shots, titles=[dict(x, start=round(when(x['at']) * FPS), stop=round(when(x['until']) * FPS)) for x in plan['titles']], sfx=[dict(x, time=when(x['at'])) for x in plan['sfx']], beds=[dict(x, a=when(x['from']), b=when(x['to'])) for x in plan['beds']], marks={k: when(v) for k, v in plan['marks'].items()}), open(work + '/timing.json', 'w'), indent=1, ensure_ascii=False)
print('total', total); [print(l['id'], round(l['start'], 2), round(l['end'], 2)) for l in lines]
print(' '.join(f"{s['id']}={s['frames'] / FPS:.1f}" for s in shots))
