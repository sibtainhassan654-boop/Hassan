# Voice models checked 27 Dec 2026
| Model | Urdu | Licence of weights | Fits 4-core CPU, no GPU | Verdict |
|---|---|---|---|---|
| edge-tts (used for the samples) | yes, 4 Urdu voices; 5 multilingual voices also read Urdu in our test | unofficial access to Microsoft voices, no written commercial licence | yes (online) | good for casting; unclear for monetising |
| Qwen3-TTS | no (10 languages, no Hindi either) | Apache-2.0 | slow | not suitable |
| Chatterbox Multilingual | not listed; Hindi yes | MIT; retired August 2026; adds a watermark | slow | Hindi voices, accent risk |
| XTTS-v2 | not official; a community Urdu fine-tune exists | original listed as "other" (Coqui licence); fine-tune tagged MIT, which may not override it | slow | not safe commercially |
| OpenVoice V2 | no; changes the colour of an existing voice | MIT | yes | useful with a consented recording |
| F5-TTS | not in base; Hindi variants exist | base CC BY-NC 4.0; Hindi variant CC BY 4.0; IndicF5 MIT, gated | slow | base not commercial |
| Fish Speech / OpenAudio | not verified | S1-mini CC BY-NC-SA; S2 research licence | too heavy | not commercial |
| Indic Parler-TTS | yes | Apache-2.0, gated | slow | best open candidate to test on a GPU |
| Libra-TTS | listed | Apache-2.0 | claims faster than real time | installation not permitted here; untested |
| Matcha Urdu | yes, one speaker | Apache-2.0 | yes | clear, but only one voice |
Only edge-tts was run here. Matcha was judged from its author's samples; the rest from model cards and public pages. Speed remarks are estimates.

## Test result (70 samples, Whisper small, automatic check)
Average match with the script: 0.83 at first, 0.92 after replacing weak voices. The multilingual voices (Brian, William, Hyunsu) read some long Urdu lines badly and dropped words (as low as 0.26), so native Urdu voices are now first for every main character. Most remaining misses are spelling, but listen to "Tip mein dua de gaya" (chaiwala, mayoosi). This measures clarity, not accent, emotion or humour: a person must judge those. Eight male characters share a few base voices with different size, pitch and speed, so some may sound related.
