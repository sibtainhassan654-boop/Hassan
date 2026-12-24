"""Batch narration with Qwen3-TTS 1.7B CustomVoice (Apache-2.0). Local, no API key.

Usage: python qwen_narrate.py <jobs.json>   (environment: tools/qwen3-tts/.venv)
jobs.json: {"speaker": "ryan", "style": "Speak with ...", "jobs": [{"text": ..., "file": ..., "seed": 7}, ...]}
"""
import json
import os
import sys
import time

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
if torch.cuda.is_available() and torch.cuda.get_device_properties(0).total_memory >= 7.5e9:
    device, dtype = "cuda:0", torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
elif torch.backends.mps.is_available():
    device, dtype = "mps", torch.float32
else:
    device, dtype = "cpu", torch.float32
print(f"INFO Qwen3-TTS 1.7B on {device}", flush=True)
# Only the 1.7B model follows a written style, so it is used on every machine.
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", device_map=device, dtype=dtype)

for job in cfg["jobs"]:
    n = len(job["text"])
    best = None
    for attempt in range(3):
        torch.manual_seed(job["seed"] + attempt)
        t = time.time()
        # 12 audio tokens per second; the cap stops a runaway take early
        wavs, sr = model.generate_custom_voice(text=job["text"], language="English", speaker=cfg["speaker"], instruct=cfg["style"], max_new_tokens=int(12.5 * (n / 6 + 4)))
        w = np.asarray(wavs[0], dtype=np.float32)
        # Length of the spoken part only (20 ms frames above -40 dB of the peak)
        f = w[: len(w) // (sr // 50) * (sr // 50)].reshape(-1, sr // 50)
        loud = np.flatnonzero(np.sqrt((f**2).mean(1)) > 0.01 * np.abs(w).max())
        sec = (loud[-1] - loud[0] + 1) / 50 if len(loud) else 0
        print(f"{sec:.1f} s speech in {time.time() - t:.1f} s: {job['text'][:50]}", flush=True)
        ok = n / 26 <= sec <= n / 8 + 2
        if best is None or ok:
            best = w
        if ok:
            break
        print(f"  unusual length, retrying ({attempt + 1}/3)", flush=True)
    else:
        print(f"WARN check this line by ear: {job['text'][:60]}", flush=True)
    # Even loudness from line to line
    voiced = best[np.abs(best) > 0.02 * np.abs(best).max()]
    best = best * (0.12 / max(1e-6, float(np.sqrt(np.mean(voiced**2)))))
    best = best / max(1.0, float(np.abs(best).max()) / 0.95)
    part = job["file"] + ".part.wav"
    sf.write(part, best, sr)
    os.replace(part, job["file"])
