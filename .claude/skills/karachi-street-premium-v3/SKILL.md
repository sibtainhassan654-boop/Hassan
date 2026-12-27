---
name: karachi-street-premium-v3
description: EXPERIMENTAL Karachi street-life 3D comedy pipeline (V3). Not approved yet. Run only when the user types /karachi-street-premium-v3 or explicitly names V3.
disable-model-invocation: true
---
# Karachi Street Premium V3 (experimental, off by default)

**Status: waiting for the owner's approval of the pilot.** Until they approve in their own words, new episodes use the V2 workflow in `karachi-animation/`. Never edit V2 files. Never publish anything. Make one episode at a time. Talk to the owner in simple Roman Urdu.

All code and assets are in `karachi-street-v3/`. Read `docs/GUIDE.md` there before starting: it holds art direction, cast, voices, shots, lighting, sound, comedy and QC rules. Licences are in `docs/LICENSES.md`.

## New episode from a topic (e.g. "Karachi mein pehli baarish")
1. **Script** - copy `karachi-street-v3/` episode files (`script.py`, `timeline.py`, `episode.py`, `sound.py`) into `karachi-street-v3/episodes/<slug>/`; keep `lib/`, `textures/` shared. Write 12-16 short lines, whole sentences, following the comedy rules. Show the owner the script first.
2. **Voices** - `make_voices.py`, then `lipsync.py`. Transcribe every line locally with Whisper and compare to the script; fix spelling of any misheard word.
3. **Timing** - `timeline.py` derives every cut from the real voice lengths. Target 45-60 s.
4. **Set** - `python lib/kit.py env.blend` (about 90 s, once). Add new props to `lib/kit.py`, not to the episode.
5. **Direction** - in `episode.py` give each shot blocking, pose keys, emotion keys and a lens. Render one still per shot, look at every one, fix, repeat.
6. **Render** - two processes of `episode.py env.blend FRAMES 540 5 all`. It renders coarse-to-fine; review the first pass (every 8th frame) before letting it finish.
7. **Finish** - `sound.py mix.wav`, `finish.py FRAMES mix.wav out.mp4`, then the full QC list in the guide on the exported file.

## Setup
Python 3.13 venv with `bpy numpy pillow edge-tts`; `git clone https://github.com/makehumancommunity/mpfb2` and set `MPFB_DATA=<clone>/src/mpfb/data`; Node Playwright for `textures/make.js` and `textures/phone.js` with `FONTS=<node_modules>/@fontsource`.

## Switching versions
- V2 (default): `karachi-animation/` - `scene.py`, `finish.py`.
- V3 (this skill): only on explicit request. To make it default after approval, remove `disable-model-invocation: true` above.
