"""Batch narration with Chatterbox TTS (Resemble AI, MIT licence). Runs locally, no API key.

  python chatterbox_tts.py probe           -> prints a JSON description of the hardware
  python chatterbox_tts.py run <jobs.json> -> renders lines

jobs.json: {"model": "turbo"|"standard", "device": "cpu"|"cuda"|"mps", "threads": 4,
            "ref": null | "reference.wav", "emotion": 0.5, "cfg": 0.5,
            "jobs": [{"text": ..., "file": ..., "seed": 7}, ...]}
Every output keeps Resemble's inaudible Perth watermark, which marks it as AI-generated.
"""
import json
import os
import re
import sys
import time

import torch


def probe():
    info = {"cuda": torch.cuda.is_available(), "mps": torch.backends.mps.is_available(), "gpu": None, "vramGb": 0}
    if info["cuda"]:
        p = torch.cuda.get_device_properties(0)
        info.update(gpu=p.name, vramGb=round(p.total_memory / 1e9, 1))
    print(json.dumps(info))


def load(model, device):
    if model == "standard":
        from chatterbox.tts import ChatterboxTTS
        return ChatterboxTTS.from_pretrained(device=device)
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    return ChatterboxTurboTTS.from_pretrained(device=device)


def plausible(text, seconds):
    """Speech models occasionally stop early or ramble; catch that by the speaking rate."""
    chars = len(re.sub(r"\s+", " ", text))
    return chars / 26 <= seconds <= chars / 7 + 2


def run(path):
    import torchaudio

    cfg = json.load(open(path, encoding="utf-8"))
    if cfg["device"] == "cpu":
        torch.set_num_threads(cfg["threads"])
    t0 = time.time()
    model = load(cfg["model"], cfg["device"])
    if cfg.get("ref"):
        # Analyse the reference once; every line then uses the identical voice.
        # voices.ts already normalised it to -27 LUFS; Turbo's own step breaks on float64 audio.
        opts = {"norm_loudness": False} if cfg["model"] == "turbo" else {}
        model.prepare_conditionals(cfg["ref"], **opts)
    print(f"model ready in {time.time() - t0:.1f} s", flush=True)
    # Turbo has no emotion/pacing controls
    style = {} if cfg["model"] == "turbo" else {"exaggeration": cfg["emotion"], "cfg_weight": cfg["cfg"]}
    for job in cfg["jobs"]:
        best = None
        for attempt in range(3):
            torch.manual_seed(job["seed"] + attempt)  # repeatable takes
            t = time.time()
            with torch.inference_mode():
                wav = model.generate(job["text"], **style)
            sec = wav.shape[-1] / model.sr
            print(f"{sec:.1f} s audio in {time.time() - t:.1f} s: {job['text'][:50]}", flush=True)
            best = wav if best is None else best
            if plausible(job["text"], sec):
                best = wav
                break
            print(f"  unusual length, retrying ({attempt + 1}/3)", flush=True)
        else:
            print(f"WARN: check this line by ear: {job['text'][:60]}", flush=True)
        tmp = job["file"] + ".part.wav"
        torchaudio.save(tmp, best, model.sr)
        os.replace(tmp, job["file"])


if __name__ == "__main__":
    probe() if sys.argv[1] == "probe" else run(sys.argv[2])
