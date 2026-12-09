# KARACHI MISSIONS: Desi Adventures

A 3D animated meme series in a nostalgic PS2-era open-world style, set in a
Karachi-inspired city. Built entirely with free tools: **Blender (Python),
Pillow, espeak-ng and FFmpeg**. No paid APIs.

The main character, **Chacha Jani**, is a fictional parody character: a
stylised low-poly uncle with glasses, a long white beard, a tall black cap and
a green shalwar kameez.

| Output | |
|---|---|
| Format | Vertical MP4, 1080 × 1920, 30 fps, H.264 + AAC |
| Episode 1 | `output/ep01_bun_kebab.mp4` (27 s) "Bun Kebab Heist" |

## Episode 1: Bun Kebab Heist (27 s)

1. **Hook (0–2 s):** NAYA MISSION drops while Chacha sips chai. He does a
   spit-take straight onto the camera lens. *"Abay bhai! Begum ka order hai... BHAAGO!"*
2. He sprints down the galli NPC-style. A decorated W-11 minibus overtakes him
   while the conductor yells *"Saddar Saddar Saddar! Aa jao jani, jagah hai!"*
   (it is not, people are riding on the roof).
3. A slow-mo pothole jump: STUNT BONUS! He lands... and steps straight into an
   open, overflowing gutter. *"Aik gutter se bacha... doosre mein gir gaya!"*
4. Burns Road: the last bun kebab. *"Lao lao! Yeh lo sau rupay!"*
5. **Twist:** a stray cat leaps in and steals it. Dun dun DUN.
   *"Billi bhai... scene kya hai?!"* — *"Meow." (Tarjuma: Pehle aao, pehle pao.)*
6. He chases, trips in a pothole, faceplants. **MISSION FAIL!**
   Punchline: *"Karachi mein billi bhi USTAAD hai!"*

## How to build

```bash
pip install bpy            # Blender 5.x as a Python module (needs Python 3.13)
apt-get install espeak-ng ffmpeg fonts-noto-core
python3 make_episode.py ep01_bun_kebab              # full episode (~10 min on 4 CPUs)
python3 make_episode.py ep01_bun_kebab --preview    # fast low-res check (~2 min)
python3 make_episode.py ep01_bun_kebab --stage post # re-run a single stage
```

Pipeline stages (each can be run alone with `--stage`):

| Stage | What it does |
|---|---|
| `voices` | Urdu TTS per dialogue line (espeak-ng + FFmpeg voice filters), measures each line and saves a per-frame loudness envelope for lip-sync |
| `scene` | Builds the set, rigs and animates every actor, vehicle and camera in Blender, exports minimap tracking data, renders 540×960 frames (Workbench engine) |
| `mix` | Synthesised SFX, desi chiptune music with ducking under dialogue, city ambience, footsteps, voices → `mix.wav` |
| `post` | Sky, colour grade, PS2-style nearest-neighbour upscale to 1080×1920, HUD (clock, health, money, "Begum ka gussa" stars, rotating minimap), mission banners, slow-mo, lens splat, flashes, mission-fail look, Roman Urdu subtitles, end card |
| `encode` | FFmpeg → MP4 |

## Reusable library (`lib/`)

| Module | Contents |
|---|---|
| `character.py` | `build_person(name, cfg)`: armature rig (hips, spine, neck, head, jaw, brows, arms, legs, feet) with low-poly parts bound to bones. `CHACHA` preset + any NPC from a colour/cap/beard config |
| `anim.py` | Pose library (idle, sip, shock, jump, sink, faceplant, ride, hang...), `locomote` run/walk cycles along paths, `talk` lip-sync from audio, `expression` (shock/angry/sad/happy) |
| `environment.py` | `build_street(seed, special=...)`: seeded Karachi street with buildings, Urdu shop signs, shutters with wall chalking, balconies, laundry, water tanks, galiyan, poles with tangled wires, potholes, trash |
| `props.py` | Electric poles, tangled wires, potholes, overflowing gutter, plastic chairs, chai tables, bun kebab + stall, stray cat |
| `vehicles.py` | Decorated minibus, rickshaw, motorbike + `drive()` (keys position and wheel spin) |
| `camera.py` | `ShotList.shot()`: one camera per shot bound to timeline markers; follow, track, dolly, zoom (lens keys), shake |
| `textures.py` | Procedural Urdu signs (Noto Nastaliq with proper shaping), original truck art, bus route panels, shutters, street signs |
| `audio.py` | TTS, envelopes, ~17 synthesised SFX (bus pressure horn, splash, dun-dun-dun, meow, mission jingles...), music, mixer |
| `post.py` | HUD, banners, subtitles, grade and upscale |
| `render.py` | Render settings (Workbench PS2 look, or EEVEE) |

## Making the next episode

1. Copy `episodes/ep01_bun_kebab/` to `episodes/ep02_<name>/`.
2. Edit `script.py`: dialogue lines (Urdu for the voice + Roman Urdu subtitle),
   SFX cues, HUD values, banners.
3. Edit `scene.py`: change the street seed/special shops, place props, block the
   action with `anim.locomote` / `anim.hold` / poses, and add shots.
4. `python3 make_episode.py ep02_<name> --preview`, then a full build.

Notes: the voices are robotic on purpose ("NPC voice"); espeak-ng is the only
free offline Urdu TTS available here. Swap `lib/audio.py:tts` for recorded
voice lines if you want real actors. All assets, HUD and music are original;
the series uses its own name and HUD design rather than any existing game's.
