"""Says what can be heard in a sound file, so that no voice, music or car slips into the ambience.
python soundcheck.py <file> ...        Audio Spectrogram Transformer (BSD-3), 527 kinds of sound.
Prints the strongest labels and the highest value for speech, crowd and music in any 10 seconds."""
import subprocess, sys, numpy as np, torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification
torch.set_num_threads(4); N = 'MIT/ast-finetuned-audioset-10-10-0.4593'; X = ASTFeatureExtractor.from_pretrained(N); M = ASTForAudioClassification.from_pretrained(N).eval(); L = M.config.id2label
hum = [i for i, l in L.items() if any(k in l.lower() for k in ('speech', 'conversation', 'narration', 'babbl', 'chatter', 'crowd', 'shout', 'laugh', 'singing', 'child', 'whisper', 'hubbub', 'yell'))]; mus = [i for i, l in L.items() if l == 'Music']
def check(f):
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32); P = []
    for i in range(0, max(1, len(y) - 8000), 80000 if len(y) > 160000 else 160000):
        z = y[i:i + 160000]
        if np.abs(z).max() < 1e-5: continue
        z = z / np.abs(z).max() * .5
        with torch.inference_mode(): P.append(torch.sigmoid(M(**X(z, sampling_rate=16000, return_tensors='pt')).logits)[0].numpy())
    if not P: return None
    P = np.array(P); top = np.argsort(-P.mean(0))[:4]
    return dict(human=float(P[:, hum].max()), what=L[int(np.array(hum)[P[:, hum].max(0).argmax()])], music=float(P[:, mus].max()), top=[(L[int(i)], round(float(P.mean(0)[i]), 2)) for i in top], windows=[round(float(x), 2) for x in P[:, hum].max(1)])
if __name__ == '__main__':
    for f in sys.argv[1:]:
        r = check(f); print(f.split('/')[-1], 'silent' if r is None else f"human {r['human']:.2f} ({r['what']})  music {r['music']:.2f}  {r['top']}", flush=True)
