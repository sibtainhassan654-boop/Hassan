import assert from 'node:assert/strict';
import {existsSync, readdirSync, readFileSync} from 'node:fs';
import {test} from 'node:test';
import type {EpisodeData} from '../src/types';
import {checkLayout, checkNumbers, checkPackage, checkSpoken, checkVideoLength, similarity} from '../pipeline/social/checks';
import {applySpoken, finalRenderProblem} from '../pipeline/social/spoken';
import {photosOnDisk} from '../pipeline/media/commons';
import {matchClips} from '../pipeline/media/clips';
import {episodeIdOf} from '../pipeline/lib/episode';
import {draftCopy} from '../pipeline/social/draft';
import {buildTimeline} from '../src/lib/timeline';
import {layoutTag} from '../src/theme';
import {loadCalendar, loadCopy, publishedProblem, openerSeconds, placeNames} from '../pipeline/social/package';
import {buildText} from '../pipeline/social/text';
import {PLATFORMS, type EpisodeCopy, type PackageText, type Platform} from '../pipeline/social/types';

const load = (id: string) => JSON.parse(readFileSync(`public/episodes/${id}/episode.json`, 'utf8')) as EpisodeData;
const texts = (d: EpisodeData, c: EpisodeCopy) => Object.fromEntries(PLATFORMS.map((p) => [p, buildText(d, c, p, null)])) as Record<Platform, PackageText>;
const copies = Object.fromEntries(readdirSync('social/copy').map((f) => [f.slice(0, -5), loadCopy(f.slice(0, -5))!]));

/** The episode as it is after a render with its own lines */
const rendered = (id: string) => applySpoken(load(id), copies[id]);
const blocks = (d: EpisodeData, c: EpisodeCopy, others = copies) => checkPackage(d, c, texts(d, c), others, placeNames()).filter((i) => i.level === 'block').map((i) => i.text);

test('a finished episode passes, and GFDL photos are blocked', () => {
  const d = rendered('bamberg');
  assert.deepEqual(blocks(d, copies.bamberg), []);
  d.stops[1].photo!.license = 'GFDL 1.2';
  const f = blocks(d, copies.bamberg);
  assert.equal(f.length, 1);
  assert.match(f[0], /GFDL/);
});

test('a video that still says the old lines is blocked', () => {
  const d = rendered('bamberg');
  d.strings.hook = 'Only have one day in Bamberg? Follow this route.';
  assert.ok(blocks(d, copies.bamberg).some((t) => t.includes('Render it again')));
});

test('final render needs a finished copy with a hook; German does not', () => {
  assert.match(finalRenderProblem('x', 'en', null)!, /missing/);
  assert.match(finalRenderProblem('x', 'en', {draft: true, spokenHook: 'A hook.'})!, /draft/);
  assert.match(finalRenderProblem('x', 'en', {})!, /spokenHook/);
  assert.equal(finalRenderProblem('x', 'en', {spokenHook: 'A hook.'}), null);
  assert.equal(finalRenderProblem('x', 'de', null), null);
});

test('own lines reach the episode; without them the standard lines stay', () => {
  const d = applySpoken(load('bamberg'), {spokenHook: 'H.', spokenOverview: 'O.', spokenCta: 'C?'});
  assert.deepEqual([d.strings.hook, d.strings.overview, d.strings.cta], ['H.', 'O.', 'C?']);
  const plain = applySpoken(d, {spokenHook: 'H.'});
  assert.equal(plain.strings.overview, undefined);
  assert.match(plain.strings.cta, /^Save this itinerary/);
});

test('similarity: swapping the city or one word is not a new line', () => {
  const P = placeNames();
  assert.equal(similarity('Only have one day in Bamberg? Follow this route.', 'Only have one day in Nuremberg? Follow this route.', P), 1);
  assert.ok(similarity('Would you climb the 544 steps of this tower?', 'Would you climb the 300 steps of that tower?', P) >= 0.7);
  assert.ok(similarity('They built this town hall in the middle of a river.', 'There is a Roman tower in the middle of Cologne.', P) < 0.7);
});

test('a reused ending, overview or hook blocks the package', () => {
  const a = {...copies.bamberg, spokenHook: 'One.', spokenOverview: 'Fishermen and bishops share this walk.', spokenCta: 'Which bridge would you cross first in Bamberg?'};
  const run = (b: Partial<EpisodeCopy>) => checkSpoken('bamberg', a, {bamberg: a, other: {...copies.regensburg, spokenHook: 'Something else entirely.', spokenOverview: 'A gate and a palace.', spokenCta: 'See you there.', ...b}}, placeNames()).map((i) => i.text);
  assert.deepEqual(run({}), []);
  assert.match(run({spokenCta: 'Which bridge would you cross first in Regensburg?'})[0], /^Ending .* the same as/);
  assert.match(run({spokenOverview: 'Fishermen and bishops share this short walk.'})[0], /^Overview line .* nearly the same as/);
  // the standard ending counts too when two episodes keep it
  assert.ok(checkSpoken('a', {...a, spokenCta: undefined}, {b: {...copies.regensburg, spokenCta: undefined}}).some((i) => i.text.startsWith('Ending')));
});

test('all copy files: hook, overview and ending are their own', () => {
  for (const [id, c] of Object.entries(copies)) assert.deepEqual(checkSpoken(id, c, copies, placeNames()), [], id);
});

test('numbers in the texts must match the route', () => {
  const d = {...load('bamberg'), totals: {...load('bamberg').totals, stops: 6, distanceM: 2900}};
  const c = {...copies.bamberg, tiktok: {...copies.bamberg.tiktok, lead: 'It is stop 5 of 8.'}, youtube: {...copies.bamberg.youtube, title: 'Bamberg: 6 Stops, 3.4 km Walk'}};
  const t = checkNumbers(d, c).map((i) => i.text).join(' ');
  assert.match(t, /tiktok lead says "stop 5 of 8"/);
  assert.match(t, /youtube title says "3.4 km"/);
  assert.doesNotMatch(t, /6 Stops"/);
});

test('own clips are matched by stop number', () => {
  assert.deepEqual([...matchClips(['03.mp4', '5.MOV', '.gitkeep'], [1, 2, 3, 4, 5])], [[3, '03.mp4'], [5, '5.MOV']]);
  assert.throws(() => matchClips(['cathedral.mp4'], [1]), /stop number/);
  assert.throws(() => matchClips(['09.mp4'], [1, 2]), /no stop 9/);
  assert.throws(() => matchClips(['03.mp4', '3.mov'], [3]), /Two own clips/);
});

test('calendar flags produce the episode names they belong to', () => {
  for (const e of loadCalendar().episodes) assert.equal(episodeIdOf(e.place, e.flags.split(' ').filter(Boolean)), e.episode);
});

test('an automatic draft and a copied caption never pass', () => {
  const d = rendered('bamberg');
  const draft = draftCopy(d);
  assert.ok(checkPackage(d, draft, texts(d, draft)).some((i) => i.text.includes('draft')));
  const c = copies.bamberg;
  const same = {...c, tiktok: {...c.tiktok, title: c.instagram.title, lead: c.instagram.lead, hook: c.instagram.hook}};
  assert.ok(checkPackage(d, same, texts(d, same)).some((i) => i.level === 'block' && i.text.includes('instagram and tiktok')));
});

test('every hook is used once', () => {
  const all = Object.values(copies).flatMap((c) => PLATFORMS.map((p) => c[p].hook));
  assert.equal(new Set(all).size, all.length);
});

test('calendar: one post per platform and day', () => {
  const eps = loadCalendar().episodes;
  for (const p of PLATFORMS) assert.equal(new Set(eps.map((e) => e.posts[p].date)).size, eps.length, p);
});

test('opener ends inside the intro', () => {
  for (const id of ['bamberg', 'nuernberg'].filter((x) => existsSync(`public/episodes/${x}/episode.json`))) {
    // a longer spoken hook makes a longer intro, so compare with the intro itself
    const s = openerSeconds(load(id));
    const intro = buildTimeline(load(id)).segments[0];
    assert.ok(s > 2.5 && s < (intro.end - intro.start) / 30 - 1, `${id}: ${s}`);
  }
});

test('an old video next to new data is blocked', () => {
  assert.deepEqual(checkVideoLength(74.3, 74.33), []);
  assert.match(checkVideoLength(89.5, 74.3)[0].text, /Render it again/);
});

test('a video without the current safe area is blocked', () => {
  assert.deepEqual(checkLayout(`${layoutTag}\n`, layoutTag), []);
  assert.equal(checkLayout('', layoutTag)[0].level, 'block');
  assert.equal(checkLayout('safe-area 0/0/0/0', layoutTag)[0].level, 'block');
});

test('a published episode is never rendered again', () => {
  assert.match(publishedProblem('bamberg')!, /already published/);
  assert.equal(publishedProblem('regensburg'), null);
});

test('photos already on disk are reused, but never with a licence we do not accept', () => {
  const file = 'episodes/bamberg/photos/01.jpg';
  const stop = (license: string) => ({photo: {file, title: 'File:Some_house.jpg', license} as never});
  assert.ok(photosOnDisk('public', [stop('CC BY-SA 4.0')]).has('File:Some house.jpg'));
  assert.equal(photosOnDisk('public', [stop('GFDL')]).size, 0);
  assert.equal(photosOnDisk('nowhere', [stop('CC0')]).size, 0);
});
