// Technical check of a finished file before it leaves this computer.
import {execFile} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createReadStream, existsSync, statSync} from 'node:fs';
import {promisify} from 'node:util';

const run = promisify(execFile);

export interface VideoInfo {
  sizeMB: number;
  seconds: number;
  width: number;
  height: number;
  fps: number;
  video: string;
  pixels: string;
  audio?: string;
  audioSeconds: number;
  peakDb: number;
  decodeErrors: string;
}

export async function inspect(file: string): Promise<VideoInfo> {
  const {stdout} = await run('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', file]);
  const j = JSON.parse(stdout) as {streams: any[]; format: any};
  const v = j.streams.find((s) => s.codec_type === 'video');
  const a = j.streams.find((s) => s.codec_type === 'audio');
  const [n, d] = String(v?.avg_frame_rate ?? '0/1').split('/').map(Number);
  // reads every frame once: finds cut-off files and silent sound tracks
  const full = await run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'volumedetect', '-f', 'null', '-'], {maxBuffer: 1 << 26});
  const bad = await run('ffmpeg', ['-v', 'error', '-i', file, '-map', '0:v:0', '-f', 'null', '-'], {maxBuffer: 1 << 26});
  return {
    sizeMB: statSync(file).size / 1e6,
    seconds: Number(j.format.duration),
    width: v?.width ?? 0,
    height: v?.height ?? 0,
    fps: n / (d || 1),
    video: v?.codec_name ?? 'none',
    pixels: v?.pix_fmt ?? '',
    audio: a?.codec_name,
    audioSeconds: Number(a?.duration ?? 0),
    peakDb: Number(/max_volume: (-?[\d.]+) dB/.exec(full.stderr)?.[1] ?? -91),
    decodeErrors: bad.stderr.trim().slice(0, 200),
  };
}

export function videoProblems(i: VideoInfo, plannedSeconds?: number): string[] {
  const out: string[] = [];
  if (i.video !== 'h264') out.push(`video codec is ${i.video}, not h264`);
  if (i.pixels !== 'yuv420p') out.push(`pixel format is ${i.pixels}, not yuv420p`);
  if (i.width !== 1080 || i.height !== 1920) out.push(`size is ${i.width}×${i.height}, not 1080×1920`);
  if (Math.abs(i.fps - 30) > 0.1) out.push(`${i.fps.toFixed(2)} frames per second, not 30`);
  if (!(i.seconds > 62 && i.seconds <= 90.5)) out.push(`length is ${i.seconds.toFixed(1)} s, allowed are 62 to 90 s`);
  if (plannedSeconds && Math.abs(i.seconds - plannedSeconds) > 0.5) out.push(`length is ${i.seconds.toFixed(1)} s, planned were ${plannedSeconds.toFixed(1)} s`);
  if (i.audio !== 'aac') out.push(i.audio ? `sound codec is ${i.audio}, not aac` : 'no sound track');
  else if (Math.abs(i.audioSeconds - i.seconds) > 1) out.push(`the sound is ${i.audioSeconds.toFixed(1)} s long, the picture ${i.seconds.toFixed(1)} s`);
  if (i.peakDb < -30) out.push(`the sound is almost silent (peak ${i.peakDb} dB)`);
  if (i.sizeMB > 250) out.push(`the file is ${Math.round(i.sizeMB)} MB, more than 250 MB`);
  if (i.decodeErrors) out.push(`damaged file: ${i.decodeErrors}`);
  return out;
}

export async function hashFile(file: string): Promise<string> {
  if (!existsSync(file)) throw new Error(`${file} does not exist`);
  const h = createHash('sha256');
  for await (const c of createReadStream(file)) h.update(c as Buffer);
  return h.digest('hex');
}
