"""How close every take is to the narrator the owner approved. python engine/match.py <approved voice dir> <takes dir>
Compares the colour of the voice (mel cepstrum), its pitch and pitch range. It is a measurement, not an ear."""
import glob, os, sys
import librosa, numpy as np
from concurrent.futures import ProcessPoolExecutor
def feat(f):
    y, sr = librosa.load(f, sr=16000); m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)[1:]; e = librosa.feature.rms(y=y)[0]; n = min(m.shape[1], len(e)); m = m[:, :n][:, e[:n] > .15 * e.max()]
    p = librosa.pyin(y, fmin=60, fmax=350, sr=sr)[0]; p = p[~np.isnan(p)]; return f, m.mean(1), np.median(p), 12 * np.log2(np.percentile(p, 90) / np.percentile(p, 10))
if __name__ == '__main__':
    A = [f for f in sorted(glob.glob(sys.argv[1] + '/*.wav')) if '.take' not in f]; B = sorted(glob.glob(sys.argv[2] + '/*.take*.wav'))
    with ProcessPoolExecutor(3) as x: R = list(x.map(feat, A + B))
    a = np.array([r[1] for r in R[:len(A)]]); mu, sd = a.mean(0), a.std(0) + 1; base = [np.sqrt((((v - mu) / sd) ** 2).mean()) for v in a]
    print('approved: pitch', *[int(r[2]) for r in R[:len(A)]], '| colour', round(np.mean(base), 2), 'worst', round(max(base), 2))
    for r in R[len(A):]: print(os.path.basename(r[0])[:-4].ljust(16), 'colour', round(float(np.sqrt((((r[1] - mu) / sd) ** 2).mean())), 2), ' pitch', int(r[2]), ' range', round(float(r[3]), 1))
