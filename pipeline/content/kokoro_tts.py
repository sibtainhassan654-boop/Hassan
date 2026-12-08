"""Batch narration with Kokoro-82M (Apache-2.0) via kokoro-onnx.

Usage: python3 kokoro_tts.py <model_dir> <jobs.json>
jobs.json: [{"text": ..., "file": ..., "voice": "am_onyx", "lang": "en-us", "speed": 0.95}, ...]
Loads the model once and writes one WAV per job.
"""
import json
import sys

import soundfile as sf
from kokoro_onnx import Kokoro

model_dir, jobs_file = sys.argv[1], sys.argv[2]
k = Kokoro(f"{model_dir}/kokoro-v1.0.onnx", f"{model_dir}/voices-v1.0.bin")
for job in json.load(open(jobs_file, encoding="utf-8")):
    samples, sr = k.create(job["text"], voice=job["voice"], speed=job.get("speed", 1.0), lang=job["lang"])
    sf.write(job["file"], samples, sr)
print("ok")
