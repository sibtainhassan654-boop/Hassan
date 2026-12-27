# V3 pilot report: "Karachi Ka Ek Aam Din" (27 Dec 2026)

Status: pilot ready, waiting for the owner's approval. The V3 skill is off. V2 stays the default.

## Final file
`karachi-ka-aam-din-v3.mp4`: 1080x1920, 30 fps, 53.57 s, 1607 frames, H.264, AAC 48 kHz stereo, 76 MB, -14.2 LUFS, true peak -1.3 dBFS.

## V2 audit and what changed
| Area | V2 | V3 |
|---|---|---|
| Characters | simple shapes, mitten hands | human bodies with fingers, face expressions, hair, modelled clothes |
| Motion | 15 fps poses | 30 fps, planted feet, breathing, blinks, gaze |
| Dialogue | chopped phrases with vibrato | whole sentences, one fixed voice per character |
| Lips | simple mouth | mouth shapes from the text, timed by the loudness of the voice |
| Audio | true peak +3.6 dBFS (clipping), 44.1 kHz | -1.3 dBFS, 48 kHz, layered street sound |
| Power cut | the sky went dark too | only electric light goes out |
| Camera | mostly frontal | 18 shots with different lenses |
| Subtitles | up to 3 lines | at most 2 lines |

Comparison image: `docs/v2-vs-v3.png`.

## Quality check on the exported video
Found and fixed: camera inside a head (black frames, 25.7 s), phone glow too strong, odd hand at 41 s, contact photo cropped, fingers through the phone at 14 s and 39 s, bike flipping direction at 44.5 s (Chotu now sits on it during the celebration).
Checked by sampled frames, not by viewing every frame: all shots, faces, hands, feet, captions. Automatic checks: no black or frozen frames. Whisper recognised all 16 lines in the final mix, with small spelling differences.

## Tools actually used
Blender (bpy 5.3.1, Cycles), MakeHuman/MPFB2 data, 3 Poly Haven textures, edge-tts, FFmpeg, Playwright/Chromium (signs), Pillow, NumPy, faster-whisper (checking only), Noto Nastaliq/Poppins/Inter fonts.
Looked at but not used: blender-mcp, Rhubarb, FreeMoCap, BlenderProc, Remotion, blender-skills, Chatterbox, Indic Parler-TTS, OmniVoice. Libra-TTS was downloaded but never run, because its installation was not permitted. Licences: `docs/LICENSES.md`.

## Hardware and time
4-core Xeon 2.3 GHz, 15 GB RAM, no GPU. Cycles 540x960, 5 samples plus denoise, 2 processes, about 6-8 s per frame, about 2.9 GB RAM each. Rendering took about 3 h 45 min in total including re-rendered shots; export about 3.5 min. Cost: 0.

## Remaining limitations
- Computer voices. Nobody has judged them by ear yet; they were only measured and transcribed. Shani and Chacha use Indian voices, so the accent may not sound fully Pakistani.
- The voices have no clear commercial licence. Resolve this before monetising.
- Picture rendered at 540x960 and enlarged to 1080x1920, so fine detail is softer than a true 1080p render.
- Clothes follow the body; there is no cloth simulation. Lip-sync is approximate.
- Some over-the-shoulder shots show only a hand at the edge of the frame (12-14 s).
- The look is stylised and below big-studio animation.

## Switching
- V2 (default): `karachi-animation/`, unchanged (checksums match).
- V3: type `/karachi-street-premium-v3`. After approval, remove `disable-model-invocation: true` from its SKILL.md to make it the normal choice.
- Rejected: do nothing; V2 continues.
