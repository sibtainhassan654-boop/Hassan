---
name: karachi-viral-comedy-and-voice-lab
description: EXPERIMENTAL research and voice casting for the Karachi comedy series. Not approved yet. Run only when the user types /karachi-viral-comedy-and-voice-lab or names it.
disable-model-invocation: true
---
# Karachi viral comedy and voice lab (experimental, off by default)
Work only in `karachi-voice-lab/`. Never edit `karachi-animation/`, `karachi-street-v3/` or `karachi-cinematic-v4/` from here. Publish nothing. Reply in simple Roman Urdu.

## A. Trend research (before a new episode)
1. Search the web for the last 30 days: Pakistani memes, Karachi news of the odd, Urdu and Hindi sketch formats, everyday problems (light, paani, kiraya, petrol, traffic, baarish).
2. Use public pages and articles. Do not bypass logins, scrape platforms or download other people's videos. If a clip was not actually watched, say so. The owner can supply a clip to analyse.
3. Add to `research/TRENDS.md` for each trend: source link, topic, why it is funny, comedy structure, original adaptation, characters, voice delivery.
4. Adapt the situation, not the script. No reused lines, no jokes about victims, faith, ethnicity or accent.

## B. Voices
- `library.py` holds the ten permanent voices. After the owner picks, set `DEFAULT` and never change it silently.
- `generate.py` makes three voices per character and eight emotions for the main five. `check.py 0 2` and `check.py 1 2` compare what Whisper hears with the script; rewrite or respell any line under 0.8. `player.py` builds the listening page.
- Emotion: the engine has no emotion control. Use words, commas, "..." and small changes of rate, pitch and volume.
- Cloning only from recordings the owner made or has written permission for, or that are licensed for cloning. Never imitate a comedian, actor or viral speaker. Keep the permission note in `voices-consent/`.
- Licences and model comparison: `docs/VOICE_MODELS.md`. The current voices have no clear commercial licence.
