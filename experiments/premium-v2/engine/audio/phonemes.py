"""Writes down what was really said, in phonetic script, to check names a normal recogniser does not know.
python phonemes.py <model dir> file.wav ..."""
import json, sys, librosa, torch
from transformers import Wav2Vec2ForCTC
m = Wav2Vec2ForCTC.from_pretrained(sys.argv[1]).eval(); v = {i: t for t, i in json.load(open(sys.argv[1] + '/vocab.json')).items()}
for f in sys.argv[2:]:
    y, _ = librosa.load(f, sr=16000); x = torch.tensor((y - y.mean()) / (y.std() + 1e-7))[None]
    with torch.no_grad(): ids = m(x).logits[0].argmax(-1).tolist()
    out = [v[i] for k, i in enumerate(ids) if (k == 0 or i != ids[k - 1]) and not v[i].startswith('<')]
    print(f.split('/')[-1], ' '.join(out), flush=True)
