// Turns one finished episode into three platform packages:
//   social-output/<episode>/{instagram,tiktok,youtube}/ + shared files.
// Nothing here talks to a platform. Publishing is pipeline/publish.
import {execFileSync} from 'node:child_process';
import {copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import type {EpisodeData, Stop} from '../../src/types';
import {buildTimeline, FPS} from '../../src/lib/timeline';
import {layoutTag} from '../../src/theme';
import {renderCover, renderOpener} from '../render/render';
import {checkLayout, checkVideoLength, checkPackage, type Issue} from './checks';
import {draftCopy} from './draft';
import {buildText, photoCredit} from './text';
import {PLATFORMS, type Brand, type CalendarEntry, type EpisodeCopy, type PackageText, type Platform} from './types';

const ROOT = process.cwd();
const readJson = <T>(f: string) => JSON.parse(readFileSync(f, 'utf8')) as T;
const COPY_DIR = join(ROOT, 'social', 'copy');
const copyFile = (id: string) => join(COPY_DIR, `${id}.json`);

export const loadCopy = (id: string): (EpisodeCopy & {draft?: boolean}) | null => (existsSync(copyFile(id)) ? readJson(copyFile(id)) : null);
const loadAllCopy = (): Record<string, EpisodeCopy> =>
  existsSync(COPY_DIR) ? Object.fromEntries(readdirSync(COPY_DIR).filter((f) => f.endsWith('.json')).map((f) => [f.slice(0, -5), readJson<EpisodeCopy>(join(COPY_DIR, f))])) : {};
/** English names that differ from the ones in calendar.json, and rivers and regions used in the lines */
const MORE_PLACES = ['Munich', 'Nuremberg', 'Cologne', 'Hanover', 'Frankfurt', 'Weiden', 'Freiburg', 'Bernkastel', 'Rothenburg', 'Germany', 'German', 'Bavaria', 'Bavarian'];
/** Every place name the similarity check ignores, so swapping the town does not make a line new */
export const placeNames = () => [...new Set([...loadCalendar().episodes.map((e) => e.place), ...MORE_PLACES])];
export const loadCalendar = () => readJson<{timezone: string; episodes: CalendarEntry[]}>(join(ROOT, 'social', 'calendar.json'));

export const isPublished = (id: string) => loadCalendar().episodes.some((e) => e.episode === id && e.published);
/** Why an episode must not be rendered again, or null */
export const publishedProblem = (id: string) => (isPublished(id) ? `${id} is already published ("published" in social/calendar.json). It is not rendered again.` : null);

/** Seconds the opener covers: until the map title underneath has faded out (70% of the intro, see IntroTitle). */
export function openerSeconds(d: Pick<EpisodeData, 'legs' | 'targetSeconds' | 'speech'>): number {
  const intro = buildTimeline(d).segments[0];
  return Math.round((intro.end - intro.start) * 0.74) / FPS;
}

const FADE = 0.2;
function buildVideo(src: string, opener: string, sec: number, out: string) {
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', src, '-i', opener,
    '-filter_complex', `[1:v]format=yuva420p,fade=t=out:st=${(sec - FADE).toFixed(3)}:d=${FADE}:alpha=1[o];[0:v][o]overlay=eof_action=pass:format=auto,format=yuv420p[v]`,
    '-map', '[v]', '-map', '0:a?', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-maxrate', '9M', '-bufsize', '18M', '-c:a', 'copy', '-movflags', '+faststart', out,
  ]);
}

const NICE: Record<Platform, string> = {instagram: 'Instagram Reels', tiktok: 'TikTok', youtube: 'YouTube Shorts'};
const when = (t: PackageText) => (t.slot ? `${new Date(`${t.slot.date}T12:00:00Z`).toLocaleDateString('en-GB', {weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'})}, ${t.slot.time} (German time)` : 'not in the calendar yet');

/** AI labels per platform for a video with a realistic AI narrator and real photos. */
const disclosure = (p: Platform, voice: boolean) =>
  !voice
    ? {required: false, how: 'No AI voice in this episode.'}
    : p === 'instagram'
      ? {required: true, how: 'Turn on "AI info" before posting. Meta names reels with a realistic AI voice-over as content that needs it; unlabelled posts lose recommendations.', apiField: {is_ai_generated: true}}
      : p === 'tiktok'
        ? {required: true, how: 'Turn on "AI-generated content" in the posting screen. TikTok asks for it on realistic AI audio.'}
        : {required: false, how: 'YouTube\'s list does not mention a narrator voice that copies nobody. The description says it is an AI voice. Read the "AI use" question at upload and answer for the finished video.', apiField: {'status.containsSyntheticMedia': 'your decision'}};

function platformMarkdown(p: Platform, t: PackageText, voice: boolean): string {
  const block = (h: string, body: string) => `## ${h}\n\n${body}\n`;
  return [
    `# ${NICE[p]}\n`,
    `**Post on:** ${when(t)}\n`,
    block('On-screen hook (first 3 seconds)', t.hook),
    block(p === 'youtube' ? 'Title' : 'Headline (first line of the caption)', t.title),
    ...(t.titleB ? [block('Title B', `${t.titleB}\n\nShorts have no built-in A/B test. Swap the title by hand if views from search and channel pages stay flat after 7 days.`)] : []),
    ...(p === 'youtube' ? [block('Description', `See description.txt`)] : [block('Caption', 'See caption.txt'), block(p === 'instagram' ? 'Video description' : 'Search phrases', t.description)]),
    block('Hashtags', t.hashtags.join(' ')),
    block('Search keywords', t.keywords.join(', ')),
    block('Call to action', t.cta),
    block('Pinned comment', t.pinned),
    block('AI label', disclosure(p, voice).how),
  ].join('\n');
}

export async function packageEpisode(id: string, opts: {video?: boolean; covers?: boolean; log?: (s: string) => void} = {}) {
  const log = opts.log ?? console.log;
  if (isPublished(id)) {
    log(`Already published, left as it is: ${id}`);
    return null;
  }
  const data = readJson<EpisodeData>(join(ROOT, 'public', 'episodes', id, 'episode.json'));
  if (data.language !== 'en') {
    log(`Social package skipped: ${id} is ${data.language}, the copy templates are English.`);
    return null;
  }
  const src = join(ROOT, 'output', id, `${id}.mp4`);
  const entry = loadCalendar().episodes.find((e) => e.episode === id) ?? null;
  const brand = readJson<Brand>(join(ROOT, 'social', 'brand.json'));
  let copy = loadCopy(id);
  if (!copy) {
    copy = draftCopy(data, entry?.angle);
    mkdirSync(COPY_DIR, {recursive: true});
    writeFileSync(copyFile(id), JSON.stringify(copy, null, 1) + '\n');
    log(`New draft: social/copy/${id}.json (rewrite it before posting)`);
  }
  const text = Object.fromEntries(PLATFORMS.map((p) => [p, buildText(data, copy, p, entry)])) as Record<Platform, PackageText>;
  const issues: Issue[] = checkPackage(data, copy, text, loadAllCopy(), placeNames());
  const hasVideo = existsSync(src);
  if (!hasVideo) issues.push({level: 'block', text: `Final video not rendered yet (output/${id}/${id}.mp4).`});
  else {
    const probe = (what: string) => execFileSync('ffprobe', ['-v', 'error', '-show_entries', what, '-of', 'default=nw=1:nk=1', src]).toString();
    issues.push(...checkVideoLength(Number(probe('format=duration')), buildTimeline(data).durationInFrames / FPS), ...checkLayout(probe('format_tags=comment'), layoutTag));
  }

  const out = join(ROOT, 'social-output', id);
  const voice = Boolean(data.narration);
  const byName = (n?: string): Stop | undefined => data.stops.find((s) => s.name === n && s.photo);
  const photos = copy.photos.map(byName).filter((s): s is Stop => Boolean(s));
  const eyebrow = `${data.city} · Germany`;
  const sec = openerSeconds(data);

  for (const p of PLATFORMS) {
    const dir = join(out, p);
    mkdirSync(dir, {recursive: true});
    const t = text[p];
    writeFileSync(join(dir, p === 'youtube' ? 'description.txt' : 'caption.txt'), (p === 'youtube' ? t.description : t.caption) + '\n');
    if (p === 'youtube') writeFileSync(join(dir, 'title.txt'), `${t.title}\n`);
    writeFileSync(join(dir, 'pinned-comment.txt'), t.pinned + '\n');
    writeFileSync(join(dir, 'post.md'), platformMarkdown(p, t, voice));
    writeFileSync(
      join(dir, 'metadata.json'),
      JSON.stringify({episode: id, platform: p, video: `${id}-${p}.mp4`, covers: ['cover-a.jpg', 'cover-b.jpg'], ...t, timezone: 'Europe/Berlin', durationSeconds: Number((buildTimeline(data).durationInFrames / FPS).toFixed(1)), aiDisclosure: disclosure(p, voice), madeForKids: false}, null, 1) + '\n',
    );
    // brand line stays off TikTok: its sharing rules ask for no added names or logos
    const brandLine = p === 'tiktok' ? '' : brand.name;
    const hero = byName(copy[p].photo) ?? photos[0];
    const focus = (x: Stop) => copy.focus?.[x.name] ?? '50%';
    if (opts.covers !== false && hero) {
      // A and B show the same photo and headline, so a test compares the layout only
      const mk = (variant: 'A' | 'B', platform: Platform | 'landscape') => ({photo: hero.photo!.file, focus: focus(hero), credit: photoCredit(hero), headline: copy[p].cover, eyebrow, brand: brandLine, variant, platform});
      await renderCover(mk('A', p), join(dir, 'cover-a.jpg'));
      await renderCover(mk('B', p), join(dir, 'cover-b.jpg'));
      if (p === 'youtube') await renderCover(mk('A', 'landscape'), join(dir, 'thumbnail-longform-1280x720.jpg'));
    }
    if (opts.video !== false && hasVideo && hero) {
      log(`${NICE[p]}: opener + video…`);
      const tmp = join(dir, 'opener.tmp.mp4');
      const order = [hero, ...photos.filter((x) => x !== hero)].slice(0, 3);
      await renderOpener({photos: order.map((x) => ({file: x.photo!.file, credit: photoCredit(x), focus: focus(x), name: x.name})), hook: t.hook, eyebrow, brand: brandLine, frames: Math.round(sec * FPS)}, tmp);
      buildVideo(src, tmp, sec, join(dir, `${id}-${p}.mp4`));
      rmSync(tmp);
    }
  }
  for (const f of ['ATTRIBUTION.md', 'subtitles.srt']) {
    const from = join(ROOT, 'output', id, f);
    if (existsSync(from)) copyFileSync(from, f === 'subtitles.srt' ? join(out, 'youtube', f) : join(out, f));
  }
  const blocked = issues.some((i) => i.level === 'block');
  writeFileSync(
    join(out, 'CHECKLIST.md'),
    [
      `# ${data.city}: ${blocked ? 'NOT READY' : 'READY'}`, '',
      ...(issues.length ? ['## Found by the checks', '', ...issues.map((i) => `- ${i.level === 'block' ? '**Fix first:**' : 'Note:'} ${i.text}`), ''] : []),
      '## When', '', ...PLATFORMS.map((p) => `- ${NICE[p]}: ${when(text[p])}`), '',
      '## Before each post', '',
      '- [ ] Watched the video once with sound',
      '- [ ] AI label set as written in post.md',
      '- [ ] Cover chosen (A first, B is the test)',
      '- [ ] Comment pinned',
      '- [ ] First 60 minutes: answered every comment',
      '- [ ] Numbers entered in the tracker after 72 hours and after 7 days', '',
    ].join('\n'),
  );
  log(`${blocked ? 'NOT READY' : 'READY'}: social-output/${id}`);
  for (const i of issues) log(`  ${i.level === 'block' ? '✖' : '•'} ${i.text}`);
  return {blocked, issues, out};
}
