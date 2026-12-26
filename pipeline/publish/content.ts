// Which episodes are finished, and what each platform gets: file, title, text.
import {existsSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {isPublished, loadCalendar, loadCopy, packageEpisode} from '../social/package';
import {PLATFORMS, type Platform} from '../social/types';
import {hashFile, inspect, videoProblems} from './preflight';
import {PublishError} from './types';

interface Meta {
  title: string;
  caption: string;
  description: string;
  hashtags: string[];
  hook: string;
  pinned: string;
  durationSeconds: number;
  aiDisclosure: {required: boolean};
}
export interface Known {
  episode: string;
  platform: Platform;
  title: string;
  text: string;
  /** Only for the first episode of a town: its own hashtag is enough to recognise it */
  townTag?: string;
}
export interface Prepared {
  file: string;
  title: string;
  text: string;
  hashtags: string[];
  coverMs: number;
  aiLabel: boolean;
  hash: string;
}
const dirOf = (episode: string, p: Platform, root: string) => join(root, 'social-output', episode, p);
const sourceOf = (episode: string, root: string) => join(root, 'output', episode, `${episode}.mp4`);

/** Calendar order, only episodes with a finished video and a READY package, never one that is already online. */
export function readyEpisodes(root = process.cwd()): string[] {
  return loadCalendar().episodes.map((e) => e.episode).filter((id) => {
    if (isPublished(id) || !existsSync(sourceOf(id, root)) || loadCopy(id)?.draft) return false;
    const list = join(root, 'social-output', id, 'CHECKLIST.md');
    return existsSync(list) && /: READY$/m.test(readFileSync(list, 'utf8').split('\n')[0]);
  });
}

export function postText(p: Platform, m: Pick<Meta, 'title' | 'caption' | 'description'>) {
  return {title: m.title, text: (p === 'youtube' ? m.description : m.caption).trim()};
}

export function readMeta(episode: string, p: Platform, root = process.cwd()): Meta {
  return JSON.parse(readFileSync(join(dirOf(episode, p, root), 'metadata.json'), 'utf8')) as Meta;
}

const prepared = new Set<string>();
/** Runs the content checks again, builds the platform video when needed, and tests the file. */
export async function prepare(episode: string, p: Platform, log: (s: string) => void, root = process.cwd()): Promise<Prepared> {
  const src = sourceOf(episode, root);
  if (!existsSync(src)) throw new PublishError('invalid', `The video of ${episode} is not rendered yet.`);
  const file = join(dirOf(episode, p, root), `${episode}-${p}.mp4`);
  const stampFile = `${file}.src`;
  const srcHash = await hashFile(src);
  const stamp = () => PLATFORMS.map((x) => readMeta(episode, x, root).hook).join('|') + `|${srcHash}`;
  const fresh = () => existsSync(file) && existsSync(stampFile) && readFileSync(stampFile, 'utf8') === stamp();
  if (!prepared.has(episode)) {
    let r = await packageEpisode(episode, {video: false, covers: false, log: () => {}});
    if (r && !r.blocked && !fresh()) {
      log(`Building the platform videos of ${episode}…`);
      r = await packageEpisode(episode, {video: true, covers: false, log: () => {}});
      for (const x of PLATFORMS) writeFileSync(join(dirOf(episode, x, root), `${episode}-${x}.mp4.src`), stamp());
    }
    if (!r) throw new PublishError('invalid', `${episode} is already published or not in English.`);
    if (r.blocked) throw new PublishError('invalid', `${episode} is not ready: ${r.issues.filter((i) => i.level === 'block').map((i) => i.text).join(' ')}`);
    prepared.add(episode);
  }
  const m = readMeta(episode, p, root);
  // Buffer counts a line break as two characters on Instagram
  if (p === 'instagram' && m.caption.length + (m.caption.match(/\n/g)?.length ?? 0) > 2200) throw new PublishError('invalid', `The Instagram text of ${episode} is too long.`);
  const problems = videoProblems(await inspect(file), m.durationSeconds);
  if (problems.length) throw new PublishError('invalid', `Video check failed for ${episode} (${p}): ${problems.join('; ')}.`);
  return {
    file, ...postText(p, m), hashtags: m.hashtags,
    coverMs: 1000, // the opener shows the hook and the photo of this platform from the first second
    aiLabel: m.aiDisclosure.required,
    hash: srcHash,
  };
}

/** What every packaged episode says on each platform: used to recognise posts that were made by hand. */
export function knownTexts(root = process.cwd()): Known[] {
  const cal = loadCalendar().episodes;
  return cal.flatMap((e, i) => PLATFORMS.flatMap((platform) => {
    if (!existsSync(join(dirOf(e.episode, platform, root), 'metadata.json'))) return [];
    const m = readMeta(e.episode, platform, root);
    return [{episode: e.episode, platform, title: m.title, text: postText(platform, m).text, townTag: cal.findIndex((x) => x.place === e.place) === i ? m.hashtags[0] : undefined}];
  }));
}
