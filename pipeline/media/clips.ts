// Own footage: public/episodes/<episode>/own/03.mp4 replaces the photo on the card of stop 3.
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync} from 'node:fs';
import {join} from 'node:path';
import type {EpisodeData} from '../../src/types';

const CLIP = /^(\d{1,2})\.(mp4|mov|m4v|webm|mkv)$/i;
/** Longer than any photo card, so the clip never runs out. Short clips repeat. */
const SECONDS = 15;

/** Clip files by stop number. Two files for one stop, or a stop that does not exist, is a mistake worth stopping for. */
export function matchClips(files: string[], stopNumbers: number[]): Map<number, string> {
  const out = new Map<number, string>();
  for (const f of files.filter((x) => !x.startsWith('.'))) {
    const n = Number(CLIP.exec(f)?.[1]);
    if (!n) throw new Error(`Own clip "${f}": name it by stop number, for example 03.mp4.`);
    if (!stopNumbers.includes(n)) throw new Error(`Own clip "${f}": this episode has no stop ${n}.`);
    if (out.has(n)) throw new Error(`Two own clips for stop ${n}: "${out.get(n)}" and "${f}".`);
    out.set(n, f);
  }
  return out;
}

/**
 * Attach own clips to their stops. Each clip is copied without sound and without metadata
 * (phones store the place of recording), as H.264 that every renderer can read.
 */
export function attachClips(data: EpisodeData, root = process.cwd()): number {
  for (const s of data.stops) delete s.clip;
  const base = join(root, 'public', 'episodes', data.slug);
  const own = join(base, 'own');
  if (!existsSync(own)) return 0;
  const sights = data.stops.filter((s) => s.kind !== 'start');
  const clips = matchClips(readdirSync(own), sights.map((s) => s.number));
  for (const [n, f] of clips) {
    const src = join(own, f);
    // the name follows the content, so a replaced clip is rendered again
    const name = `${String(n).padStart(2, '0')}-${createHash('sha256').update(readFileSync(src)).digest('hex').slice(0, 10)}.mp4`;
    const out = join(base, 'clips', name);
    if (!existsSync(out)) {
      mkdirSync(join(base, 'clips'), {recursive: true});
      const tmp = `${out}.part.mp4`;
      try {
        execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-stream_loop', '-1', '-i', src, '-t', String(SECONDS), '-an', '-sn', '-dn', '-map', '0:v:0', '-map_metadata', '-1', '-vf', 'scale=1080:1080:force_original_aspect_ratio=increase,scale=trunc(iw/2)*2:trunc(ih/2)*2,setsar=1,fps=30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]);
      } catch (e) {
        rmSync(tmp, {force: true});
        throw new Error(`Own clip "${f}" cannot be read as a video: ${String((e as Error).message).slice(0, 200)}`);
      }
      renameSync(tmp, out);
    }
    sights.find((s) => s.number === n)!.clip = {file: `episodes/${data.slug}/clips/${name}`};
  }
  return clips.size;
}
