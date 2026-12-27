"""What is this music like? Beats (Beat This, MIT), loudness curve, brightness, and whether somebody sings.
python beats.py <weights.safetensors> <config.json> file.wav ... -> <file>.beats.json"""
import json, sys, librosa, numpy as np, torch
from beat_this.inference import split_predict_aggregate
from beat_this.model.beat_tracker import BeatThis
from beat_this.model.postprocessor import Postprocessor
from beat_this.preprocessing import LogMelSpect
from safetensors.torch import load_file
net = BeatThis(); net.load_state_dict({k.removeprefix('model.'): v for k, v in load_file(sys.argv[1]).items()}, strict=False); net.eval()  # the missing entries are fixed position tables
mel, post = LogMelSpect(), Postprocessor(type='minimal', fps=50)
def f2b(f):
    y = torch.tensor(librosa.load(f, sr=22050)[0])
    with torch.no_grad(): r = split_predict_aggregate(mel(y), chunk_size=1500, border_size=6, overlap_mode='keep_first', model=net)
    return post(r['beat'], r['downbeat'])
for f in sys.argv[3:]:
    b, d = f2b(f); y, sr = librosa.load(f, sr=22050); iv = np.diff(b)
    db = librosa.amplitude_to_db(librosa.feature.rms(y=y, hop_length=sr // 2, frame_length=sr)[0], ref=1.0)
    print(f.split('/')[-1], 'beats', len(b), 'bpm', round(60 / np.median(iv), 1), 'steady', round(float(np.std(iv) / np.mean(iv)), 3), 'bright', int(librosa.feature.spectral_centroid(y=y, sr=sr).mean()), 'dB every 6 s', [int(round(v)) for v in db[::12]], flush=True)
    json.dump(dict(beats=[round(float(x), 3) for x in b], downbeats=[round(float(x), 3) for x in d]), open(f + '.beats.json', 'w'))
