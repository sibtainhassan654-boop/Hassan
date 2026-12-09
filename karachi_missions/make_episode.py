#!/usr/bin/env python3
"""Build an episode end-to-end.

    python3 make_episode.py ep01_bun_kebab                # everything
    python3 make_episode.py ep01_bun_kebab --stage voices  # one stage
    python3 make_episode.py ep01_bun_kebab --preview       # quick low-res every-3rd-frame test

Stages: voices -> scene (Blender build + render frames) -> mix (sfx/music/voices)
        -> post (sky, grade, HUD, subtitles, upscale) -> encode (FFmpeg MP4)
"""
import argparse
import importlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def load_script(ep):
    return importlib.import_module(f'episodes.{ep}.script')


def build_dir(ep):
    d = os.path.join(ROOT, 'build', ep)
    os.makedirs(os.path.join(d, 'voices'), exist_ok=True)
    os.makedirs(os.path.join(d, 'frames'), exist_ok=True)
    os.makedirs(os.path.join(d, 'final'), exist_ok=True)
    return d


def stage_voices(ep, S, d):
    from lib import audio as A
    timing = {}
    for lid, spk, start, urdu, roman in S.LINES:
        path = os.path.join(d, 'voices', f'{lid}.wav')
        sig = A.tts(urdu, spk, path)
        env = A.envelope(sig, S.FPS)
        timing[lid] = dict(speaker=spk, start=start, frames=len(env), end=start + len(env),
                           env=env, roman=roman, path=path)
        print(f'  {lid} {spk:9s} start {start:4d}  dur {len(env):3d}f  end {start + len(env):4d}  {roman}')
    with open(os.path.join(d, 'timing.json'), 'w') as f:
        json.dump(timing, f)


def stage_scene(ep, S, d, preview=False, frames=None):
    scene_py = os.path.join(ROOT, 'episodes', ep, 'scene.py')
    cmd = [sys.executable, scene_py, '--build', d]
    if preview:
        cmd.append('--preview')
    if frames:
        cmd += ['--frames', frames]
    subprocess.run(cmd, check=True)


def stage_mix(ep, S, d):
    import numpy as np
    from lib import audio as A
    timing = json.load(open(os.path.join(d, 'timing.json')))
    events = json.load(open(os.path.join(d, 'events.json')))
    dur = S.FRAMES / S.FPS
    mix = A.Mix(dur + 0.5)
    speech = [(t['start'], t['end']) for t in timing.values()]
    # music bed with ducking under dialogue, gated by MUSIC ranges
    mus = A.music(dur + 0.5)
    gate = np.zeros_like(mus)
    for f0, f1, g in S.MUSIC:
        s, e = int(f0 / S.FPS * A.SR), int(f1 / S.FPS * A.SR)
        gate[s:e] = g
    k = int(0.05 * A.SR)
    gate = np.convolve(gate, np.ones(k) / k, mode='same')
    duck = mix.duck(speech, 0.35)[:len(mus)]
    mix.add(mus * gate * duck, 0, 1.0)
    amb = A.ambience(dur + 0.5)
    mix.add(amb * mix.duck([S.FREEZE_DESAT], 0.25)[:len(amb)], 0, 0.8)
    for name, frame, gain, pan in S.SFX:
        mix.add(A.SFX[name](), frame, gain, pan)
    step = A.sfx_step()
    for f in events.get('steps', []):
        mix.add(step, f, 0.35)
    for lid, t in timing.items():
        sig = A.read_wav(t['path'])
        mix.add(sig, t['start'], 1.0, 0.0)
    mix.write(os.path.join(d, 'mix.wav'))
    print('  mix written', round(dur, 2), 's')


def stage_post(ep, S, d, preview=False):
    from lib import post
    post.composite(S, d, preview=preview)


def stage_encode(ep, S, d, preview=False):
    out_dir = os.path.join(ROOT, 'output')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f'{ep}{"_preview" if preview else ""}.mp4')
    fps = S.FPS / 3 if preview else S.FPS
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(d, 'final', '%04d.png'),
           '-i', os.path.join(d, 'mix.wav'), '-map', '0:v', '-map', '1:a',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-r', str(S.FPS),
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]
    subprocess.run(cmd, check=True)
    print('  wrote', out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('episode')
    ap.add_argument('--stage', default='all', choices=['all', 'voices', 'scene', 'mix', 'post', 'encode'])
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--frames', help='render only a frame range a:b (scene stage)')
    a = ap.parse_args()
    S = load_script(a.episode)
    d = build_dir(a.episode)
    stages = ['voices', 'scene', 'mix', 'post', 'encode'] if a.stage == 'all' else [a.stage]
    for st in stages:
        t = time.time()
        print(f'== {st}')
        if st == 'voices':
            stage_voices(a.episode, S, d)
        elif st == 'scene':
            stage_scene(a.episode, S, d, a.preview, a.frames)
        elif st == 'mix':
            stage_mix(a.episode, S, d)
        elif st == 'post':
            stage_post(a.episode, S, d, a.preview)
        elif st == 'encode':
            stage_encode(a.episode, S, d, a.preview)
        print(f'   ({time.time() - t:.1f}s)')


if __name__ == '__main__':
    main()
