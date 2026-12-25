// Quality gate: a package is READY only when every rule below holds.
import type {EpisodeData} from '../../src/types';
import {applySpoken, SPOKEN_LABEL, spokenOf, type SpokenKey} from './spoken';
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

const NUMBER_WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
const fold = (s: string) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ß/g, 'ss');
/** The sentence pattern of a line: no place names, no figures, no punctuation. Swapping the city must not count as a new line. */
export function skeleton(line: string, places: string[]): string {
  let s = fold(line).replace(/['’]s\b/g, '');
  for (const p of [...places].map(fold).sort((a, b) => b.length - a.length)) if (p.length > 2) s = s.replace(new RegExp(`\\b${p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'g'), ' ');
  return s.replace(/\d+/g, ' ').replace(/[^a-z ]/g, ' ').split(' ').filter((w) => w && !NUMBER_WORDS.includes(w)).join(' ');
}
/** 0..1: how much two lines share, by words and by letter pairs (catches small rewordings). */
export function similarity(a: string, b: string, places: string[] = []): number {
  const [x, y] = [skeleton(a, places), skeleton(b, places)];
  if (x === y) return 1;
  const dice = (p: string[], q: string[]) => {
    const rest = [...q];
    const hit = p.filter((v) => {
      const i = rest.indexOf(v);
      if (i >= 0) rest.splice(i, 1);
      return i >= 0;
    }).length;
    return (2 * hit) / Math.max(1, p.length + q.length);
  };
  const pairs = (s: string) => s.split(' ').flatMap((w) => Array.from({length: Math.max(1, w.length - 1)}, (_, i) => w.slice(i, i + 2)));
  return Math.max(dice(x.split(' '), y.split(' ')), dice(pairs(x), pairs(y)) - 0.1);
}
export const SAME_LINE = 0.7;

/** Hook, overview and ending must differ from every other episode, whatever they are used for there. */
export function checkSpoken(id: string, c: EpisodeCopy, others: Record<string, EpisodeCopy>, places: string[] = []): Issue[] {
  const out: Issue[] = [];
  const mine = spokenOf(c);
  for (const key of Object.keys(mine) as SpokenKey[]) {
    const line = mine[key];
    if (!line) {
      out.push({level: 'block', text: `No own spoken hook in social/copy/${id}.json.`});
      continue;
    }
    const clash = Object.entries(others)
      .filter(([o]) => o !== id)
      .flatMap(([o, oc]) => Object.values(spokenOf(oc)).filter((l): l is string => Boolean(l)).map((l) => ({o, l, s: similarity(line, l, places)})))
      .filter((x) => x.s >= SAME_LINE)
      .sort((a, b) => b.s - a.s);
    if (clash[0]) out.push({level: 'block', text: `${SPOKEN_LABEL[key]} "${line}" is ${clash[0].s >= 0.99 ? 'the same as' : 'nearly the same as'} "${clash[0].l}" in ${clash[0].o}${clash.length > 1 ? ` (and ${new Set(clash.map((x) => x.o)).size - 1} more)` : ''}. Write a new one.`});
  }
  return out;
}

/** Numbers written by hand in titles and texts must match the route of this episode. */
export function checkNumbers(d: EpisodeData, c: EpisodeCopy): Issue[] {
  const out: Issue[] = [];
  const km = (d.totals.distanceM / 1000).toFixed(1);
  for (const p of ['instagram', 'tiktok', 'youtube'] as Platform[])
    for (const [field, v] of Object.entries(c[p])) {
      if (typeof v !== 'string') continue;
      for (const m of v.matchAll(/\b(\d+) stops\b|\bstop \d+ of (\d+)\b/gi)) if (Number(m[1] ?? m[2]) !== d.totals.stops) out.push({level: 'block', text: `${p} ${field} says "${m[0]}", but the route has ${d.totals.stops} stops.`});
      for (const m of v.matchAll(/(\d+(?:\.\d+)?) km\b/g)) if (Number(m[1]).toFixed(1) !== km) out.push({level: 'block', text: `${p} ${field} says "${m[0]}", but the route is ${km} km long.`});
    }
  return out;
}

/** After new data the finished video can still be the old one. A new voice or stop always changes the length. */
export function checkVideoLength(videoSeconds: number, plannedSeconds: number): Issue[] {
  if (Math.abs(videoSeconds - plannedSeconds) <= 0.5) return [];
  return [{level: 'block', text: `The video is ${videoSeconds.toFixed(1)} s long, but the current episode needs ${plannedSeconds.toFixed(1)} s: it was made from older data. Render it again.`}];
}

/** Videos made before the current safe area have text under the buttons of the apps. */
export function checkLayout(tagInVideo: string, current: string): Issue[] {
  return tagInVideo.trim() === current ? [] : [{level: 'block', text: 'The video was rendered before the current safe area (src/theme.ts). It needs a new full render before posting.'}];
}

export function checkPackage(d: EpisodeData, c: EpisodeCopy & {draft?: boolean}, t: Record<Platform, PackageText>, others: Record<string, EpisodeCopy> = {}, places: string[] = []): Issue[] {
  const out: Issue[] = [];
  const block = (text: string) => out.push({level: 'block', text});
  const warn = (text: string) => out.push({level: 'warn', text});

  if (c.draft) block(`Copy is an automatic draft. Rewrite social/copy/${d.slug}.json, then delete "draft".`);
  if (!d.narration) warn('No narration track recorded in the episode data. If the video has an AI voice, keep the AI labels on.');

  if (!/german/i.test(c.spokenHook ?? '')) warn('The spoken hook does not say that this is in Germany. Someone scrolling should know after the first sentence.');
  if (!/german|bavaria/i.test(t.youtube.title)) warn(`YouTube title does not name Germany: "${t.youtube.title}"`);
  // the video, not only the copy file, has to say its own lines
  out.push(...checkSpoken(d.slug, c, others, [d.city, d.cityLocal, ...places]), ...checkNumbers(d, c));
  const want = applySpoken(structuredClone(d), c).strings;
  if (d.strings.hook !== want.hook || d.strings.cta !== want.cta || d.strings.overview !== want.overview) block(`The video still says other lines than social/copy/${d.slug}.json (it starts with "${d.strings.hook}"). Render it again.`);

  for (const s of d.stops) {
    const said = s.spokenFact ?? s.fact?.split(/(?<=[.!?])\s/)[0];
    if (said && c.spokenHook && similarity(said, c.spokenHook, [d.city, ...places]) >= 0.6) warn(`Stop ${s.number} "${s.name}" says the hook again ("${said}"). Give it another "spokenFact" in the city file.`);
  }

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
