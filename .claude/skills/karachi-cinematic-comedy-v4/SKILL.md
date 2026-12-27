---
name: karachi-cinematic-comedy-v4
description: EXPERIMENTAL Karachi comedy pipeline with photographic CC0 skins on low-poly bodies (V4). Not approved yet. Run only when the user types /karachi-cinematic-comedy-v4 or names V4.
disable-model-invocation: true
---
# Karachi cinematic comedy V4 (experimental, off by default)
Work in `karachi-cinematic-v4/`. Never edit V2 (`karachi-animation/`) or V3 (`karachi-street-v3/`). One episode at a time. Publish nothing. Talk to the owner in simple Roman Urdu. V4 becomes the default only after the owner approves it in their own words.

1. **Script** (`script.py`): lines of 2-10 words in Urdu script plus Roman Urdu. One joke per line, a silence before the driest one, one honest emotional turn, one background crime the audience sees first, last line answers the first. Jokes may live on objects (signs, register, phone). No victims, faith, ethnicity or accents as targets. Show the owner the script first.
2. **Voices** (`make_voices.py`): owner's chosen voices from `karachi-voice-lab/library.py`. Shani's voice drops words in Urdu script: spell his lines in Devanagari in `spoken.py` (same words). Check with `check_voices.py`.
3. **Cuts** (`timeline.py`): built from real voice lengths; a new shot every 2-4 seconds; mostly locked cameras.
4. **Faces** (`lib/cast.py`, `textures/make_skins.py`): original people only: CC0 skin blends, own head shape, natural eye size, faceted clothes. Never put a real person's photograph or likeness on a character. Mouth from `lipmake.py`.
5. **Set** (`lib/kit.py`): `python lib/kit.py env4.blend` once. Joke props in `textures/props.js`.
6. **Direction** (`episode.py`): pose keys, emotion keys and camera per shot. Few moves, long holds, eyes on the speaker. Look at one still per shot before rendering.
7. **Render**: two processes of `episode.py env4.blend FRAMES 540 5 all`; coarse to fine and resumable. After a restart delete `.claim` files without a png.
8. **Sound** (`sound.py`): foley on visible actions, power hum and fan stop with the lights, music only under the emotional turn.
9. **Finish** (`finish.py`) and QC on the exported file: all shots, hands, phone contact, eyes, captions, Whisper on the mix, loudness, black or frozen frames, V2/V3 checksums.
