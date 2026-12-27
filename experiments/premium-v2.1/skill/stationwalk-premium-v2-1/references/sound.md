# Sound: four tracks, nothing else

**1 Narration.** Ryan (Qwen3-TTS 1.7B, Apache-2.0), one file per line, two or three takes. Style: warm local telling a friend a story. Run it alone, next to other work it is ten times slower.
Check: a second recogniser reads every line (a voice model sometimes says a similar sentence). `phonemes.py` shows the real speech sounds of names.
Names: `pronunciation.json` first. If a name still sounds English, let the same voice say it in its own language (`names.py`, language German, French ...) at the end of a short sentence and join it with `splice.py`. So write lines in which the difficult name closes the sentence. Regensburg: "Steinerne Brücke" became ʃtaɪnənə bɾykə.

**2 Music.** ACE-Step 1.5 XL turbo (MIT), new for every film: soft piano, guitar, strings, light percussion. Curiosity, discovery, reward, rest. A few seconds longer than the film. Beats (`beats.py`) guide the reveals.

**3 Ambience.** Never from the footage. FSD50K (Freesound) has labelled real recordings; take only files with the CC0 licence. Every file goes through `soundcheck.py`: refuse anything with `human` above 0.15. Five of 25 good looking files had voices in them. Steps on stone, birds, water, wind, a distant bell, a train.

**4 Effects.** SFX Kit (CC0) and single CC0 sounds. Few, soft, placed by their sync point.

**Mix** (`mix.py`): voice in front, music 12 dB or more under it and up in the pauses, ambience under both, fades between places. Target -14 LUFS, true peak under -1 dB. Afterwards `soundcheck.py` on everything except the voice: no speech may be found.
