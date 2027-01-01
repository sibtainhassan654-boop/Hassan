# Master: Munich V2.3, approved by the owner on 1 January 2027 (built on Frankfurt, 31 December 2026)

Every new town is made like this film. Change the design only when the owner asks for it.

| Part | Locked |
|---|---|
| Opening | flight through one real photo, name behind the towers, true route as a gold line, then the map counts the stops (`engine/dive.py`) |
| Before every stop | map, more than 4 s, both places in view, 1 s still on arrival |
| Arrival | card for 3.7 s: photo, name, two lines, arrive, stay, ticket or fact |
| Subtitles | Inter 650, 56 px, no box, soft shadow, centred, 326 px from the bottom; map credit well below |
| Voice | Qwen3-TTS Ryan, opening in one recording and never sped up, at least four takes per line, chosen with `engine/choose.py`; gap and pause 0.28 s |
| Music | deep and slow: cello, felt piano, strings, about 72 bpm, no plucked or bell sounds |
| End | gold ticket with times, distance, budget |
| Cover | the owner's own, `covers/final/` |

## Learned with Hamburg and Munich (1 January 2027)

- Compare every take with the approved narrator (`engine/match.py`), then write down its sounds (`premium-v2.2/engine/audio/phonemes.py`). A normal recogniser missed "Noonuck" for Munich and "build" for built. Always check the first word of the film.
- The name of the town must be readable in frame 0: towers may cover the lower edge of the letters, never whole letters. Over a busy building the route needs `opening.dive.veil` (about 0.7).
- The flight needs as many frames as the hook is long; `build.py` stops if there are too few.
- Every map 4.3 s. Eight stops fit on the ticket if the small text stays on one line.
- Headings over the first pictures stand at the very top (138 px, just below the app's own buttons), never on the thing the picture is about. Subtitles stand lower (326 px from the bottom), still above the app's text. Asked for by the owner on 1 January 2027.
- Hook, the owner's rule of 1 January 2027: within 3 seconds everybody must know which town the film is about. Frame 0 shows the big name and the small route, the first spoken word is the name ("Berlin in one day, part one."). A story never comes before the name; it is the first teaser after the map. Same order as Hamburg and Frankfurt.
- The lines are spoken in the Hamburg style, word for word ("in a low calm voice, ... like thinking aloud, never like reading"). "Awake and clear, in his normal deep voice" made Berlin sound like a machine.
- The first words must still not sound tired: take the liveliest of the takes, check with `engine/awake.py`: the first phrase higher and louder than the rest.
