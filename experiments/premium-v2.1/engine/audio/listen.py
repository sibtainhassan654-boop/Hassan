"""Is there speech or music in an ambience? Conversations and fairground music must not end up in a film.
python listen.py file.wav ..."""
import sys, librosa, numpy as np, torch
from transformers import pipeline
asr = pipeline('automatic-speech-recognition', 'openai/whisper-base.en', return_timestamps=True)
for f in sys.argv[1:]:
    y, _ = librosa.load(f, sr=16000); t = asr(y.copy(), generate_kwargs={'max_new_tokens': 100})
    # pure tones that stay on their pitch point to music
    S = np.abs(librosa.stft(y, n_fft=4096)); h = np.median(np.sort(S / (S.sum(0) + 1e-9), 0)[-12:].sum(0))
    print(f.split('/')[-1], 'tonal', round(float(h), 2), 'level curve', [int(v) for v in librosa.amplitude_to_db(librosa.feature.rms(y=y, frame_length=16000, hop_length=16000)[0])], '|', t['text'].strip()[:110], flush=True)
