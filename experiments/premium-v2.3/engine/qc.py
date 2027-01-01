"""Checks a finished film. python qc.py <film.mp4> <timing.json> <edit.json>   Exit code 1 when something is wrong."""
import glob, json, os, re, subprocess, sys
import numpy as np
film, T, E = sys.argv[1], json.load(open(sys.argv[2])), json.load(open(sys.argv[3])); bad = []
def ok(name, good, info): print(('OK    ' if good else 'WRONG ') + name.ljust(26), info, flush=True); good or bad.append(name)
P = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', film], capture_output=True, text=True).stdout)
v = next(s for s in P['streams'] if s['codec_type'] == 'video'); a = next(s for s in P['streams'] if s['codec_type'] == 'audio'); D = float(P['format']['duration'])
ok('picture', (v['width'], v['height'], v['r_frame_rate'], v['codec_name'], v['pix_fmt']) == (1080, 1920, '30/1', 'h264', 'yuv420p'), f"{v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']} {v['pix_fmt']}, {int(P['format']['bit_rate']) / 1e6:.1f} Mbit/s, {int(P['format']['size']) / 1e6:.0f} MB")
ok('sound format', a['codec_name'] == 'aac' and a['sample_rate'] == '48000', f"{a['codec_name']} {a['sample_rate']} {a['channels']} channels")
mb = float(v.get('bit_rate') or 0) / 1e6; ok('bit rate', 13 <= mb <= 20.5 or '--copy' in sys.argv, f"picture {mb:.1f} Mbit/s, sound {int(a.get('bit_rate', 0)) // 1000} kbit/s")
W = os.path.dirname(sys.argv[2]); src = glob.glob(W + '/hi/*') + glob.glob(W + '/public/shots/*.mp4') + glob.glob(W + '/public/maps/*.mp4')
loud = [f for f in src if subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip()]
ok('source footage silent', src and not loud, loud or f'{len(src)} clips, none has a sound track')
ok('length', 85 <= D <= 178 and abs(D - T['total']) < .15, f'{D:.2f} s, planned {T["total"]:.2f} s')
log = subprocess.run(['ffmpeg', '-hide_banner', '-i', film, '-vf', 'blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.0004:d=0.5', '-af', 'ebur128=peak=true,silencedetect=n=-48dB:d=0.4', '-f', 'null', '-'], capture_output=True, text=True).stderr
ok('no black pictures', 'black_start' not in log, re.findall(r'black_start:[\d.]+', log) or 'none')
ok('no frozen pictures', 'freeze_start' not in log, re.findall(r'freeze_start: [\d.]+', log) or 'none')
sil = [float(x) for x in re.findall(r'silence_start: ([\d.-]+)', log) if float(x) < D - 1.2]; ok('no unintended silence', not sil, sil or 'none')
S = log[log.rindex('Summary:'):]; I = float(re.search(r'I:\s+(-[\d.]+)', S)[1]); R = float(re.search(r'LRA:\s+([\d.]+)', S)[1]); TP = float(re.search(r'Peak:\s+(-?[\d.]+)', S)[1])
ok('loudness', -15.5 <= I <= -13.5, f'{I} LUFS, range {R} LU'); ok('no clipping', TP <= -1, f'true peak {TP} dB')
C = E['cues']; words = ' '.join(w['text'] for c in C for w in c['words']); ok('subtitles complete', words == ' '.join(w['w'] for l in T['lines'] if l['id'] not in E.get('noSubtitles', []) for w in l['words']), f'{len(C)} phrases')
speed = [(len(' '.join(w['text'] for w in c['words'])) / ((c['to'] - c['from']) / 30), ' '.join(w['text'] for w in c['words'])) for c in C]; m = max(speed); ok('reading speed', m[0] < 24, f'fastest {m[0]:.0f} signs a second: "{m[1]}"')
ok('subtitles two lines', max(len(s[1]) for s in speed) <= 58, f'longest {max(len(s[1]) for s in speed)} signs')
ph = [t for t in json.dumps(E, ensure_ascii=False).split('"') if re.search(r'\bTODO|undefined', t)]; ok('no placeholder left', not ph, ph or 'none')
tk = E['ticket']; ok('ticket readable', (tk['to'] - tk['from']) / 30 >= 5.5, f"{(tk['to'] - tk['from']) / 30:.1f} s")
tg = E['tags']; ok('tags one at a time', all(x['to'] <= y['from'] for x, y in zip(tg, tg[1:])) and all(t['to'] - t['from'] >= 24 for t in tg), f"{len(tg)} tags, shortest {min(t['to'] - t['from'] for t in tg) / 30:.1f} s")
ok('stops in order', [p['n'] for p in E['plan']] == list(range(E['stops'] + 1)) and all(x['frame'] < y['frame'] for x, y in zip(E['plan'], E['plan'][1:])), f"{E['stops']} stops, {E['plan'][0]['time']} to {E['plan'][-1]['time']}")
ok('town in frame 0', E['shots'][0]['from'] == 0 and E['opening']['map'] > 30, E['town'] + ' ' + E['opening']['small'])
kind = {}
for s in T['shots']: kind[s['kind']] = kind.get(s['kind'], 0) + s['frames'] / T['frames'] * 100
ok('map share', kind.get('map', 0) <= 27, {'footage %': round(kind.get('clip', 0)), 'photos %': round(kind.get('photo', 0)), 'map %': round(kind.get('map', 0))})
for f in glob.glob(W + '/*.pins.json'):
    p = json.load(open(f)); l, t, r_, b = p['box']; out = [q[0] for q in p['pins'] if q[1] < l - 4 or q[2] < t - 4 or q[3] > r_ + 4 or q[4] > b + 4]; ok('all stops in the free area', not out, f"station and {len(p['pins']) - 1} stops, text ends above {t} px" if not out else f'outside: {out}')
if os.path.exists(W + '/quality.json'):
    q = json.load(open(W + '/quality.json')); cl = [x for x in q if x['kind'] == 'clip']; ok('calm camera', sum(x['shake'] > 2.4 for x in cl) <= 2, f"median {np.median([x['shake'] for x in cl]):.2f} px, highest {max((x['shake'], x['id']) for x in cl)}" if cl else 'no walking footage'); ok('no picture twice', not [x for x in q if x['twin'][1] > .97], 'only first and last picture are alike, on purpose' if any(x['twin'][1] > .955 for x in q) else 'none')
if os.path.exists(W + '/stem_steps.wav'):
    import soundfile as sf
    st, vo = (np.abs(sf.read(f'{W}/stem_{k}.wav', dtype='float32')[0]).max() for k in ('steps', 'voice')); d = 20 * np.log10(vo / max(st, 1e-9)); ok('footsteps behind the voice', 7 < d < 18 or (st == 0 and not os.path.exists(W + '/steps.wav')), f'{d:.1f} dB under it at their loudest' if st else 'no walking footage, so no footsteps')
from transformers import pipeline
y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', film, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32); heard = ' '.join(pipeline('automatic-speech-recognition', 'openai/whisper-base.en')(y[int(max(0, l['start'] - .2) * 16000):int((l['end'] + .3) * 16000)].copy(), generate_kwargs={'max_new_tokens': 120})['text'] for l in T['lines'])
n = lambda t: re.sub(r'[^a-z ]', ' ', t.lower()).split(); want, got = n(words), n(heard); hit = sum(w in got for w in want) / len(want)
ok('voice clear in the mix', hit > .88, f'{hit * 100:.0f} % of the words recognised over music and ambience')
print('\nRESULT', 'all checks passed' if not bad else 'look at: ' + ', '.join(bad)); sys.exit(bool(bad))
