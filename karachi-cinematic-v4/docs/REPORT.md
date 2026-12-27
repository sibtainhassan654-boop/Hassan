# V4 test episode report: "Karachi Ka Aam Din" (27 Dec 2026)

Status: ready, waiting for the owner's approval. The V4 skill is off. V2 stays the default. Nothing was published.

## Deliverables
| Item | File |
|---|---|
| Final episode | `karachi-ka-aam-din-v4.mp4` |
| Facial animation test | `tests/chacha-face-test.mp4` |
| Voice samples | `../karachi-voice-lab/` (70 samples, player page) |
| Before/after | `docs/v3-vs-v4.png` |
| Research | `docs/RESEARCH.md`, `../karachi-voice-lab/research/TRENDS.md` |
| Licences | `docs/LICENSES.md` |
| Experimental skill | `.claude/skills/karachi-cinematic-comedy-v4` (runs only when typed) |

Video: 1080x1920, 30 fps, 116.6 s, 3498 frames, 40 shots, H.264, AAC 48 kHz stereo, -14.1 LUFS, true peak -1.5 dBFS, 80 MB.

## What changed from V3
| Area | V3 | V4 |
|---|---|---|
| Faces | painted cartoon skin | photographic CC0 skin, natural eye size |
| Bodies | smooth clothes | faceted low-poly clothes |
| Length and cuts | 53.6 s, 18 shots | 116.6 s, 40 shots |
| Jokes | mostly dialogue | also signs, battery, tea register, a theft the audience sees first |
| Acting | constant gestures | long holds, silence, one honest emotional turn |
| Voices | first choices | the owner's picks from the voice lab |

## Quality check on the exported video
Method: contact sheets of every 42nd frame of the export, denser sheets of repaired shots, black/freeze detection, loudness meter, Whisper on each line in the final mix. Not every frame was looked at one by one, and nobody has judged the sound by ear.
- No black or frozen frames. No missing frames. Captions at most 2 lines.
- Whisper picked up all 36 lines in the mix. Some words come back misspelled, most often in Shani's lines and in short ones ("Umeed pe", "Naye hain", "Ab pi lo", "Chali gayi").
- Fixed during review: tear-wipe hand stopping at the throat, Shani missing from the "Ab pi lo" frame, fingers through the register, pen standing by itself while Chacha writes.
- V2 checksums match; V3 is unchanged.

## Tools actually used
Blender (bpy 5.3.1, Cycles), MakeHuman data and community skins, Poly Haven textures, edge-tts, FFmpeg, Playwright/Chromium (signs), Pillow, NumPy, faster-whisper (checking only), Noto Nastaliq/Poppins/Inter fonts.
Not used: FLAME, DECA, EMOCA, XTTS, Orpheus, Matcha, Libra-TTS (its installation was not permitted). Reasons: `docs/RESEARCH.md`.

## Hardware and time
4-core CPU, 15 GB RAM, no GPU. 540x960, 5 samples plus denoise, 2 processes, about 5-6 s per finished frame; export about 9 min. The container restarted once and the render resumed. Cost: 0.

## Not done, on purpose
- The supplied photograph of an elderly man is not on any character: it shows a real, recognisable person. Chacha is an original face.
- No comedian's or viral voice was cloned. Own recordings, or a consenting speaker, can be used instead.

## Remaining limitations
- Computer voices: they do not laugh, cry or pause like an actor. Shani's voice is a multilingual one, so his accent may not sound Pakistani.
- The voices have no clear commercial licence. Resolve this before monetising.
- Faces are photographic skin on a simple head shape: not a full match for the reference reel. Lip-sync is approximate.
- Rendered at 540x960 and enlarged, so fine detail is soft.
- Clothes have no cloth simulation. The edge of Shani's scarf cuts into his shirt when he bows his head (about 78 s).
- A small spot of light sits on the cheek in phone close-ups; it is light passing between hand and face.

## Switching
- V2 (default) and V3: unchanged.
- V4: type `/karachi-cinematic-comedy-v4`. After approval, remove `disable-model-invocation: true` from its SKILL.md.
- Rejected: do nothing; V2 continues.
