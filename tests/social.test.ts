import assert from 'node:assert/strict';
import {existsSync, readdirSync, readFileSync} from 'node:fs';
import {test} from 'node:test';
import type {EpisodeData} from '../src/types';
import {checkPackage} from '../pipeline/social/checks';
import {draftCopy} from '../pipeline/social/draft';
import {loadCalendar, loadCopy, openerSeconds} from '../pipeline/social/package';
import {buildText} from '../pipeline/social/text';
import {PLATFORMS, type EpisodeCopy, type PackageText, type Platform} from '../pipeline/social/types';

const load = (id: string) => JSON.parse(readFileSync(`public/episodes/${id}/episode.json`, 'utf8')) as EpisodeData;
const texts = (d: EpisodeData, c: EpisodeCopy) => Object.fromEntries(PLATFORMS.map((p) => [p, buildText(d, c, p, null)])) as Record<Platform, PackageText>;
const copies = Object.fromEntries(readdirSync('social/copy').map((f) => [f.slice(0, -5), loadCopy(f.slice(0, -5))!]));

test('finished episodes pass, and GFDL photos are blocked', () => {
  const run = (id: string) => checkPackage(load(id), copies[id], texts(load(id), copies[id]), copies).filter((i) => i.level === 'block');
  for (const id of ['bamberg', 'regensburg', 'nuernberg', 'weiden-in-der-oberpfalz']) assert.deepEqual(run(id), [], id);
  const f = run('frankfurt-am-main');
  assert.equal(f.length, 4);
  assert.ok(f.every((i) => i.text.includes('GFDL')));
});

test('an automatic draft and a copied caption never pass', () => {
  const d = load('bamberg');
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
    const s = openerSeconds(load(id));
    assert.ok(s > 2.5 && s < 7, `${id}: ${s}`);
  }
});
