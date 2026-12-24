// Quality gate: a package is READY only when every rule below holds.
import type {EpisodeData} from '../../src/types';
import type {EpisodeCopy, PackageText, Platform} from './types';

export interface Issue {
  level: 'block' | 'warn';
  text: string;
}

const words = (s: string) => new Set(s.toLowerCase().match(/[\p{L}\p{N}]{3,}/gu) ?? []);
/** Jaccard overlap of the words of two texts, 0..1 */
export const overlap = (a: string, b: string) => {
  const [x, y] = [words(a), words(b)];
  const inter = [...x].filter((w) => y.has(w)).length;
  return inter / Math.max(1, x.size + y.size - inter);
};

export function checkPackage(d: EpisodeData, c: EpisodeCopy & {draft?: boolean}, t: Record<Platform, PackageText>, others: Record<string, EpisodeCopy> = {}): Issue[] {
  const out: Issue[] = [];
  const block = (text: string) => out.push({level: 'block', text});
  const warn = (text: string) => out.push({level: 'warn', text});

  if (c.draft) block(`Copy is an automatic draft. Rewrite social/copy/${d.slug}.json, then delete "draft".`);
  if (!d.narration) warn('No narration track recorded in the episode data. If the video has an AI voice, keep the AI labels on.');

  // platform limits
  if (t.instagram.hashtags.length > 5) block(`Instagram allows 5 hashtags, found ${t.instagram.hashtags.length}.`);
  if (t.instagram.caption.length > 2200) block(`Instagram caption is ${t.instagram.caption.length} characters (limit 2,200).`);
  if (t.tiktok.caption.length > 2200) block(`TikTok caption is ${t.tiktok.caption.length} characters (limit 2,200 through the API).`);
  for (const title of [t.youtube.title, t.youtube.titleB ?? '']) {
    if (title.length > 100) block(`YouTube title over 100 characters: "${title}"`);
    else if (title.length > 65) warn(`YouTube title will be cut on phones (${title.length} characters): "${title}"`);
  }
  if (t.youtube.description.length > 5000) block(`YouTube description is ${t.youtube.description.length} characters (limit 5,000).`);
  if (/[<>]/.test(t.youtube.title + t.youtube.description)) block('YouTube rejects < and > in titles and descriptions.');

  // hooks have to be read in about two seconds
  for (const p of ['instagram', 'tiktok', 'youtube'] as Platform[]) if (t[p].hook.split(/\s+/).length > 13) warn(`${p} hook has more than 13 words: "${t[p].hook}"`);

  // each platform gets its own wording
  const lead = (p: Platform) => `${c[p].title} ${c[p].lead} ${c[p].hook}`;
  for (const [a, b] of [['instagram', 'tiktok'], ['instagram', 'youtube'], ['tiktok', 'youtube']] as [Platform, Platform][]) {
    const o = overlap(lead(a), lead(b));
    if (o > 0.6) block(`${a} and ${b} texts are ${Math.round(o * 100)}% the same words. Rewrite one.`);
    if (c[a].hook === c[b].hook) block(`${a} and ${b} use the same hook.`);
  }
  // and each episode its own hook
  for (const [id, o] of Object.entries(others)) {
    if (id === d.slug) continue;
    for (const p of ['instagram', 'tiktok', 'youtube'] as Platform[]) {
      const strip = (s: string, city: string) => s.replaceAll(city, '');
      if (overlap(strip(c[p].hook, d.city), o[p].hook) > 0.75) block(`${p} hook repeats the one of ${id}.`);
    }
  }

  // licences
  for (const s of d.stops) {
    if (!s.photo) continue;
    if (/gfdl/i.test(s.photo.license)) block(`Stop ${s.number} "${s.name}": photo is ${s.photo.license}. GFDL asks for the full licence text with every copy, which a short video cannot carry. Pick a CC or public-domain photo and render again.`);
    if (!s.photo.artist || !s.photo.sourceUrl) block(`Stop ${s.number} "${s.name}": photo credit is incomplete.`);
  }
  for (const s of d.stops) if (s.kind === 'sight' && s.fact && !s.factSource) block(`Stop ${s.number} "${s.name}": fact without a source.`);
  for (const n of new Set([...c.photos, c.instagram.photo, c.tiktok.photo, c.youtube.photo])) if (!d.stops.some((s) => s.name === n && s.photo)) block(`Copy names the photo "${n}", but no stop has it.`);
  return out;
}
