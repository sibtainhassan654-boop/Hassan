# Voice, music, ambience, mix

**Voice.** Ryan (Qwen3-TTS 1.7B, Apache-2.0), one file per line, three takes, the best is chosen by clear words, pace and lively intonation. "Brisk conversational pace" in the style keeps him from dragging. Serious lines get their own style.
Names: write how it sounds in `engine/audio/pronunciation.json`, record, then read what was really said with `engine/audio/phonemes.py`. Add every new name there.
Run the voice alone: next to a render it is ten times slower.

**Music.** ACE-Step 1.5 XL turbo (MIT), made for each film, so no other film has it and no claim can hit it. About 65 s of computing per version on 4 processor cores. Describe instruments, feeling and curve, always "instrumental". Make three, choose with `beats.py`: starts quietly, grows, ends by itself near the end of the film. Beats are a guide for reveals (Beat This, MIT): move a cut by up to 0.15 s when a beat is that close, never against the word.

**Ambience.** The best source is the footage itself: steps, water, a square, the echo of a nave. Listen by recogniser first: no recognisable conversations, no music from fairs or shops.

**Effects.** SFX Kit (CC0). Few and soft: air for the dive, a low breath into a ring, two rising notes as the Stationwalk signature on the first marker and at the end. Place them by their sync point.

**Mix** (`engine/audio/mix.py`). Voice in front, music 14 dB or more under it and up in the pauses, ambience under both. A breath of 1 to 2 s without words is worth more than another fact. Target -14.5 LUFS, true peak under -1 dB.
