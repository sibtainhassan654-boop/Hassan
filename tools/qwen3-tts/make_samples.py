#!/usr/bin/env python3
"""Qwen3-TTS voice samples: one command, local and free (Windows, macOS, Linux).

    python make_samples.py

First run: creates a private environment (.venv next to this file), installs Qwen3-TTS,
detects the hardware, downloads the matching model once, and writes one WAV per
built-in voice into ./samples. Later runs skip what is already done.

Options:  --model 0.6B|1.7B   override the automatic choice
          --text "..."        speak something else
          --voices Ryan,Aiden only these voices
          --seed 8            a different take of the same voice (use with --force)
          --install-only      set up the environment, make no samples
          --force             make samples again that already exist
Messages about SoX or flash-attn can be ignored.
Needs Python 3.10-3.13 and about 10 GB of free disk space.
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENV = HERE / ".venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
READY = VENV / "installed-ok"
OUT = HERE / "samples"

TEXT = (
    "Only have one day in Germany? Follow this route. "
    "High above the old town stands a medieval castle, with one of the finest views in the city. "
    "Save this itinerary for your next trip."
)
# Descriptions from the official README. 1.7B also understands a style instruction.
VOICES = {
    "ryan": ("male", "dynamic, strong rhythm - native English"),
    "aiden": ("male", "sunny American, clear - native English"),
    "uncle_fu": ("male", "seasoned, low and mellow - native Chinese"),
    "dylan": ("male", "youthful, natural - native Chinese"),
    "eric": ("male", "lively, slightly husky - native Chinese"),
    "vivian": ("female", "bright, slightly edgy - native Chinese"),
    "serena": ("female", "warm, gentle - native Chinese"),
    "ono_anna": ("female", "playful, light - native Japanese"),
    "sohee": ("female", "warm, emotional - native Korean"),
}
STYLE = "Calm, warm and expressive, like the narrator of a cinematic travel documentary. Unhurried pace."


def install():
    if READY.exists():
        return
    if not (3, 10) <= sys.version_info[:2] <= (3, 13):
        sys.exit(f"Python 3.10-3.13 is needed, this is {platform.python_version()}. Get 3.12 from https://www.python.org")
    if shutil.disk_usage(HERE).free < 10e9:
        sys.exit("About 10 GB of free disk space is needed.")
    print("Installing Qwen3-TTS (first run only, several minutes)...", flush=True)
    if not VENV_PY.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
    pip = [str(VENV_PY), "-m", "pip", "install", "-q", "--disable-pip-version-check"]
    # On Windows the default PyTorch has no GPU support, so ask for it when an NVIDIA card is present.
    if os.name == "nt" and shutil.which("nvidia-smi"):
        subprocess.check_call(pip + ["torch", "torchaudio", "--index-url", "https://download.pytorch.org/whl/cu126"])
    subprocess.check_call(pip + ["qwen-tts"])
    READY.write_text("ok")


def ram_gb():
    import psutil

    return psutil.virtual_memory().total / 1e9


def choose():
    """(device, dtype, size, description) for this machine."""
    import torch

    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        gb = p.total_memory / 1e9
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        if gb >= 7.5:
            return "cuda:0", dtype, "1.7B", f"NVIDIA {p.name}, {gb:.0f} GB"
        if gb >= 3.5:
            return "cuda:0", dtype, "0.6B", f"NVIDIA {p.name}, {gb:.0f} GB"
    if torch.backends.mps.is_available():
        return "mps", torch.float32, "1.7B" if ram_gb() >= 24 else "0.6B", f"Apple GPU, {ram_gb():.0f} GB memory"
    return "cpu", torch.float32, "0.6B", f"{os.cpu_count()} CPU cores, {ram_gb():.0f} GB memory, no suitable GPU"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["0.6B", "1.7B"])
    ap.add_argument("--text", default=TEXT)
    ap.add_argument("--voices")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--install-only", action="store_true")
    a = ap.parse_args()
    if a.install_only:
        return install()

    if Path(sys.prefix).resolve() != VENV.resolve():
        install()
        sys.exit(subprocess.call([str(VENV_PY), str(Path(__file__).resolve()), *sys.argv[1:]]))

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # plain HTTPS download, works behind more networks
    import time

    import numpy as np
    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    device, dtype, size, hw = choose()
    size = a.model or size
    print(f"Hardware: {hw}\nModel:    Qwen3-TTS {size} CustomVoice on {device}", flush=True)
    model = Qwen3TTSModel.from_pretrained(f"Qwen/Qwen3-TTS-12Hz-{size}-CustomVoice", device_map=device, dtype=dtype)

    available = [s.lower() for s in model.get_supported_speakers()]
    wanted = [v.strip().lower() for v in a.voices.split(",")] if a.voices else sorted(available, key=lambda v: list(VOICES).index(v) if v in VOICES else 99)
    unknown = [v for v in wanted if v not in available]
    if unknown:
        sys.exit(f"Unknown voice: {', '.join(unknown)}. Available: {', '.join(available)}")
    OUT.mkdir(exist_ok=True)
    for i, v in enumerate(wanted, 1):
        sex, about = VOICES.get(v, ("voice", ""))
        file = OUT / f"{v}_{sex}.wav"
        if file.exists() and not a.force:
            print(f"[{i}/{len(wanted)}] {file.name} already exists", flush=True)
            continue
        torch.manual_seed(a.seed)
        t = time.time()
        extra = {"instruct": STYLE} if size == "1.7B" else {}
        wavs, sr = model.generate_custom_voice(text=a.text, language="English", speaker=v, **extra)
        w = np.asarray(wavs[0], dtype=np.float32)
        # Same loudness for every voice, so the comparison is fair
        w = w * (10 ** (-20 / 20) / max(1e-6, float(np.sqrt(np.mean(w**2)))))
        w = w / max(1.0, float(np.abs(w).max()) / 0.95)
        part = file.with_suffix(".part.wav")
        sf.write(part, w, sr)
        part.replace(file)
        print(f"[{i}/{len(wanted)}] {file.name}: {len(w) / sr:.1f} s audio in {time.time() - t:.0f} s  ({about})", flush=True)
    print(f"\nDone. Listen here: {OUT}")


if __name__ == "__main__":
    main()
