"""Batch narration with Chatterbox TTS (Resemble AI, MIT licence).

Usage: python chatterbox_tts.py <jobs.json>
jobs.json: [{"text": ..., "file": ..., "ref": null | "voice.wav",
             "exaggeration": 0.5, "cfg_weight": 0.5}, ...]
Loads the model once (CPU or CUDA) and writes one WAV per job.
Chatterbox embeds Resemble's inaudible Perth watermark in every output; we keep it.
"""
import json
import sys

import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS

device = "cuda" if torch.cuda.is_available() else "cpu"
model = ChatterboxTTS.from_pretrained(device=device)
torch.manual_seed(7)  # repeatable takes
for job in json.load(open(sys.argv[1], encoding="utf-8")):
    wav = model.generate(
        job["text"],
        audio_prompt_path=job.get("ref"),
        exaggeration=job.get("exaggeration", 0.5),
        cfg_weight=job.get("cfg_weight", 0.5),
    )
    torchaudio.save(job["file"], wav, model.sr)
    print("done", job["file"], flush=True)
