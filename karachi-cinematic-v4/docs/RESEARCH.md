# V4 phase 1-3 notes (27 Dec 2026)

## Reference reel (German, 178.6 s, 720x1280, 30 fps)
- About 65 detected cuts: a new picture every 2-3 seconds. Most lines are 2-6 words.
- Photographic faces on faceted bodies; flat, soft light; plain backgrounds; almost no camera movement.
- Jokes are told by objects (signs, cards, a schedule on the wall) as often as by speech.
- Deadpan faces, a pause after each line, a repeated phrase that closes the film where it opened.
- Subtitles: serif, 1-2 lines, pale colours, no boxes.

V3 against it: fewer cuts (18 shots in 53 s), cartoon faces, dialogue-only jokes, more expressive acting. V4 borrows the method, not the characters, story or design.

## Faces
Supplied photograph: not used. It shows a real, recognisable person, and the video would show them in a place, saying things they never said. Chacha is an original character: own head shape, topi, glasses, white beard.
Skins: MakeHuman Community packs "makehuman_system_assets" and "skins02", listed as CC0 on static.makehumancommunity.org. `textures/make_skins.py` blends and retints them. They map onto the UVs of the same mesh that carries the 34 facial shapes, so the skin moves with the face.
FLAME, DECA and EMOCA reconstruct a specific person from a photograph; not needed here and not installed.

## Voices
| Option | Result |
|---|---|
| edge-tts multilingual voices (Brian, Andrew, William, Emma) | tested; all recognised as Urdu by Whisper (0.94-0.98 match); in the casting |
| edge-tts multilingual Ava | tested; failed on Urdu (0.50) |
| edge-tts ur-PK Asad/Uzma, ur-IN Salman/Gul | tested; 0.94-0.96 |
| Matcha Urdu (Apache-2.0) | author's samples transcribe well; one speaker only |
| XTTS-v2 Urdu fine-tune | repo says MIT; licence of the original XTTS-v2 weights must be checked first |
| Orpheus Urdu (tagged MIT) | 3B parameters: too heavy for this CPU |
| MMS Urdu | CC BY-NC: no commercial use |
| Indic Parler-TTS | Apache-2.0, gated download |
| Qwen3-TTS | 10 languages, no Urdu or Hindi |
| Libra-TTS | Apache-2.0, lists Urdu; installation not permitted here, so not tested |
The match score measures clarity only, not accent or acting. Voice licence for edge-tts remains unclear for monetised use.
No voice of a comedian or any other person is cloned without their permission.

Update: later tests with 70 longer samples showed that the multilingual voices sometimes drop Urdu words. Use `karachi-voice-lab/` for final casting instead of `voices/bilal-1` and `bilal-3`.
