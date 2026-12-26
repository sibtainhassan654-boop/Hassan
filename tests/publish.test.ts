import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {mkdtempSync, readFileSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {test} from 'node:test';
import {createBuffer, postInput} from '../pipeline/publish/buffer';
import {loadConfig, redact} from '../pipeline/publish/config';
import {knownTexts, type Known} from '../pipeline/publish/content';
import {serve} from '../pipeline/publish/dashboard';
import {MAX_ATTEMPTS, run, type Deps} from '../pipeline/publish/engine';
import {inspect, videoProblems, type VideoInfo} from '../pipeline/publish/preflight';
import {pickTime, plan} from '../pipeline/publish/schedule';
import {emptyState, Store} from '../pipeline/publish/store';
import {local, toUtc} from '../pipeline/publish/time';
import {PublishError, type NewPost, type Post, type RemotePost, type State} from '../pipeline/publish/types';
import {overlap} from '../pipeline/social/checks';
import {PLATFORMS, type Platform} from '../pipeline/social/types';

const cfg = {...loadConfig(), queueDays: 7};
const TOWNS = ['aa', 'bb', 'cc', 'dd', 'ee', 'ff', 'gg', 'hh', 'ii', 'jj'];
const LETTERS = 'abcdefghij';
const textOf = (e: string, p: string) => Array.from({length: 12}, (_, i) => `${e}${p}${LETTERS[i % 10]}${i}`).join(' ');

/** A Buffer account in memory */
class Fake {
  remote: RemotePost[] = [];
  uploads = 0;
  creates: NewPost[] = [];
  onCreate?: (p: NewPost) => void;
  onUpload?: () => void;
  disconnected?: Platform;
  async channels() {
    return {organizationId: 'org', channels: PLATFORMS.map((platform) => ({id: `ch-${platform}`, platform, name: 'x', connected: platform !== this.disconnected}))};
  }
  async upload() { this.onUpload?.(); return `up-${++this.uploads}`; }
  async create(p: NewPost) {
    this.creates.push(p);
    const id = `post-${this.creates.length}`;
    this.remote.push({id, channelId: p.channel.id, status: 'scheduled', text: p.text, dueAt: p.dueAt});
    this.onCreate?.(p);
    return id;
  }
  async posts() { return structuredClone(this.remote); }
  async remove(id: string) { this.remote = this.remote.filter((r) => r.id !== id); }
}

function setup(opts: {approve?: 'test' | 'daily'; ready?: string[]; known?: Known[]} = {}) {
  let state: State = emptyState();
  if (opts.approve) state.approvals = {test: 'x', ...(opts.approve === 'daily' ? {daily: 'x'} : {})};
  const clock = {now: new Date('2027-01-04T06:00:00Z')};
  const sent: string[] = [];
  const flags = {paused: false};
  const fake = new Fake();
  const deps: Deps = {
    cfg, publisher: fake, now: () => clock.now, log: () => {}, notify: async (_t, b) => void sent.push(b),
    ready: () => opts.ready ?? TOWNS, known: () => opts.known ?? [],
    // saving copies, like a file: what is not saved is lost
    store: {load: () => structuredClone(state), save: (s) => void (state = structuredClone(s)), flag: () => flags.paused},
    prepare: async (e, p) => ({file: `${e}.mp4`, title: `Title ${e}`, text: textOf(e, p), hashtags: [], coverMs: 1000, aiLabel: p !== 'youtube', hash: e}),
  };
  return {fake, deps, clock, sent, flags, get state() { return state; }, set state(s: State) { state = s; }};
}
const active = (s: State, status: string) => s.posts.filter((p) => p.status === status).length;

test('German time is right in winter, in summer and on the days the clock changes', () => {
  assert.equal(toUtc('2027-01-15', '18:00', 'Europe/Berlin').toISOString(), '2027-01-15T17:00:00.000Z');
  assert.equal(toUtc('2027-07-15', '18:00', 'Europe/Berlin').toISOString(), '2027-07-15T16:00:00.000Z');
  assert.equal(toUtc('2027-03-28', '09:00', 'Europe/Berlin').toISOString(), '2027-03-28T07:00:00.000Z');
  assert.equal(toUtc('2027-10-31', '09:00', 'Europe/Berlin').toISOString(), '2027-10-31T08:00:00.000Z');
  assert.deepEqual(local(new Date('2027-01-15T23:30:00Z'), 'Europe/Berlin'), {date: '2027-01-16', time: '00:30'});
});

test('the plan gives every platform one new episode a day for seven days', () => {
  const s = emptyState();
  plan(s, TOWNS, cfg, new Date('2027-01-04T06:00:00Z'));
  assert.equal(s.posts.length, 21);
  for (const p of PLATFORMS) {
    const mine = s.posts.filter((x) => x.platform === p);
    assert.equal(new Set(mine.map((x) => x.date)).size, 7);
    assert.deepEqual(mine.map((x) => x.episode), TOWNS.slice(0, 7));
  }
  plan(s, TOWNS, cfg, new Date('2027-01-04T06:05:00Z'));
  assert.equal(s.posts.length, 21, 'a second run adds nothing');
});

test('an episode whose time passed unsent moves to a free day, and missing videos are reported', () => {
  const s = emptyState();
  plan(s, ['aa'], cfg, new Date('2027-01-04T06:00:00Z'));
  const r = plan(s, ['aa'], cfg, new Date('2027-01-06T06:00:00Z'));
  assert.deepEqual(s.posts.map((p) => p.date), ['2027-01-06', '2027-01-06', '2027-01-06']);
  assert.ok(r.missing.some((m) => m.platform === 'tiktok' && m.date === '2027-01-07'));
});

test('posting times: all are tried equally first, then the best one wins, with a regular retry', () => {
  const posts: Post[] = [];
  const views: Record<string, number> = {'19:00': 100, '18:00': 900, '21:00': 300};
  for (let i = 0; i < 12; i++) {
    const time = pickTime(posts, 'tiktok', cfg);
    posts.push({key: `${i}`, episode: `${i}`, platform: 'tiktok', date: '2027-01-01', time, dueAt: '', status: 'published', attempts: 1, publishedAt: '2027-01-01T18:00:00Z', metrics: {at: '2027-01-05T18:00:00Z', views: views[time], all: {}}});
  }
  for (const t of Object.keys(views)) assert.equal(posts.filter((p) => p.time === t).length, 4);
  const next: string[] = [];
  for (let i = 0; i < 10; i++) {
    const time = pickTime(posts, 'tiktok', cfg);
    next.push(time);
    posts.push({...posts[0], key: `n${i}`, time, status: 'planned', metrics: undefined});
  }
  assert.equal(next.filter((t) => t === '18:00').length, 8);
});

test('nothing is sent before the approval; the test approval sends one post per platform; daily sends the week', async () => {
  const t = setup();
  await run(t.deps);
  assert.equal(t.fake.uploads, 0);
  assert.equal(active(t.state, 'planned'), 21);
  t.state = {...t.state, approvals: {test: 'x'}};
  await run(t.deps);
  await run(t.deps);
  assert.equal(t.fake.creates.length, 3);
  assert.deepEqual(new Set(t.fake.creates.map((c) => c.channel.platform)), new Set(PLATFORMS));
  t.state = {...t.state, approvals: {test: 'x', daily: 'x'}};
  await run(t.deps);
  assert.equal(t.fake.creates.length, 21);
  await run(t.deps);
  assert.equal(t.fake.creates.length, 21, 'no post is created twice');
});

test('a lost answer never leads to a double post', async () => {
  const t = setup({approve: 'test'});
  t.fake.onCreate = () => { throw new PublishError('unknown', 'no answer'); }; // Buffer made the post, the answer got lost
  await run(t.deps);
  assert.equal(active(t.state, 'submitting'), 3);
  t.fake.onCreate = undefined;
  t.clock.now = new Date('2027-01-04T07:00:00Z');
  await run(t.deps);
  assert.equal(t.fake.creates.length, 3);
  assert.equal(active(t.state, 'scheduled'), 3);
});

test('a crash right after Buffer made the post does not lead to a double post either', async () => {
  const t = setup({approve: 'test'});
  let n = 0;
  const real = t.deps.store.save;
  t.fake.onCreate = () => { n++; t.deps.store.save = () => { throw new Error('power cut'); }; };
  await assert.rejects(run(t.deps));
  t.deps.store.save = real;
  t.fake.onCreate = undefined;
  assert.equal(n, 1);
  await run(t.deps);
  assert.equal(t.fake.creates.length, 3);
  assert.equal(new Set(t.fake.creates.map((c) => c.text)).size, 3);
});

test('when the state file is lost, posts that are already in Buffer are found again', async () => {
  const t = setup({approve: 'test'});
  await run(t.deps);
  t.state = {...emptyState(), approvals: {test: 'x'}};
  await run(t.deps);
  assert.equal(t.fake.creates.length, 3);
});

test('ten posts are waiting on every platform, never more than the free plan of Buffer holds', () => {
  const towns = Array.from({length: 14}, (_, i) => `town${i}`);
  const ten = {...cfg, queueDays: 10};
  const s = emptyState();
  const waiting = () => PLATFORMS.map((p) => s.posts.filter((x) => x.platform === p && x.status === 'planned').length);
  plan(s, towns, ten, new Date('2027-01-04T04:33:00Z'));
  assert.deepEqual(waiting(), [10, 10, 10]);
  plan(s, towns, ten, new Date('2027-01-04T04:40:00Z'));
  assert.deepEqual(waiting(), [10, 10, 10]);
  for (const p of s.posts) if (p.date === '2027-01-04') p.status = 'published';
  plan(s, towns, ten, new Date('2027-01-04T21:30:00Z'));
  assert.deepEqual(waiting(), [10, 10, 10]);
  assert.equal(new Set(s.posts.map((p) => `${p.platform} ${p.date}`)).size, 33);
});

test('a fresh machine with no memory takes over from Buffer: nothing twice, failed posts stay failed', async () => {
  const known = TOWNS.flatMap((e) => PLATFORMS.map((platform) => ({episode: e, platform, title: e, text: textOf(e, platform)})));
  const t = setup({approve: 'daily', known});
  await run(t.deps);
  for (const r of t.fake.remote) r.viaBuffer = true;
  Object.assign(t.fake.remote[0], {status: 'failed', error: 'x'});
  Object.assign(t.fake.remote[1], {status: 'published', sentAt: new Date(Date.parse(t.fake.remote[1].dueAt!) + 9e4).toISOString()});
  const before = t.state.posts.map((p) => `${p.key} ${p.date} ${p.time}`).sort();
  t.state = {...emptyState(), approvals: {test: 'x', daily: 'x'}};
  await run(t.deps);
  // today is done on two platforms, so each of them gets one new day at the end
  assert.equal(t.fake.creates.length, 23);
  const after = t.state.posts.map((p) => `${p.key} ${p.date} ${p.time}`);
  assert.deepEqual(before.filter((x) => !after.includes(x)), []);
  assert.equal(new Set(t.state.posts.map((p) => p.key)).size, 23);
  assert.equal(active(t.state, 'failed'), 1);
  assert.ok(t.state.posts.every((p) => !p.external));
});

test('temporary failures are tried again later with the same upload, then a person is told', async () => {
  const t = setup({approve: 'test', ready: ['aa']});
  t.deps.publisher.create = async () => { throw new PublishError('temporary', 'HTTP 503'); };
  await run(t.deps);
  assert.equal(t.state.posts[0].status, 'planned');
  await run(t.deps);
  assert.equal(t.state.posts[0].attempts, 1, 'waits before the next try');
  for (let i = 0; i < 8; i++) {
    t.clock.now = new Date(t.clock.now.getTime() + 45 * 6e4 * (i < 3 ? 1 : 3) / 3);
    for (const p of t.state.posts) p.notBefore = undefined;
    await run(t.deps);
  }
  assert.equal(t.fake.uploads, 3, 'each file is uploaded once');
  assert.ok(t.state.posts.every((p) => p.status === 'failed' && p.attempts === MAX_ATTEMPTS));
  assert.ok(t.sent.some((x) => x.includes('retry aa:')));
});

test('posts made by hand are recognised and not repeated, also when ours was waiting', async () => {
  const known = TOWNS.flatMap((e) => PLATFORMS.map((platform) => ({episode: e, platform, title: e, text: textOf(e, platform), townTag: `#${e}`})));
  const t = setup({approve: 'daily', known});
  t.fake.remote.push({id: 'hand', channelId: 'ch-tiktok', status: 'published', text: textOf('aa', 'tiktok') + ' extra words', sentAt: '2027-01-03T10:00:00Z', dueAt: '2027-01-03T10:00:00Z'});
  await run(t.deps);
  assert.ok(!t.fake.creates.some((c) => c.text === textOf('aa', 'tiktok')));
  assert.ok(t.fake.creates.some((c) => c.text === textOf('aa', 'instagram')));
  // bb waits in the queue, the owner posts it with other words but the town's hashtag
  t.fake.remote.push({id: 'hand2', channelId: 'ch-tiktok', status: 'published', text: 'Completely different #bb', sentAt: '2027-01-04T06:30:00Z', dueAt: '2027-01-04T06:30:00Z'});
  await run(t.deps);
  assert.equal(t.fake.remote.filter((r) => r.channelId === 'ch-tiktok' && r.text === textOf('bb', 'tiktok')).length, 0);
  assert.equal(t.state.posts.filter((p) => p.key === 'bb:tiktok').length, 1);
});

test('pause takes waiting posts back, resume schedules them again', async () => {
  const t = setup({approve: 'daily'});
  await run(t.deps);
  t.flags.paused = true;
  await run(t.deps);
  assert.equal(t.fake.remote.length, 0);
  t.flags.paused = false;
  await run(t.deps);
  assert.equal(t.fake.remote.length, 21);
});

test('results, failures and removed posts are taken over from Buffer', async () => {
  const t = setup({approve: 'test'});
  await run(t.deps);
  const [a, b, c] = t.fake.remote;
  Object.assign(a, {status: 'published', sentAt: a.dueAt, link: 'https://x.test/1', metrics: {at: '2027-01-08T00:00:00Z', views: 50, all: {views: 50}}});
  Object.assign(b, {status: 'failed', error: 'token expired'});
  t.fake.remote = [a, b];
  await run(t.deps);
  const by = (r: RemotePost) => t.state.posts.find((p) => p.bufferId === r.id)!;
  assert.equal(by(a).metrics?.views, 50);
  assert.equal(by(b).status, 'failed');
  assert.match(by(c).error!, /deleted/);
  assert.equal(t.fake.creates.length, 3, 'failed and deleted posts are not sent again without a person');
});

test('a disconnected account is reported once a day and the others go on', async () => {
  const t = setup({approve: 'daily'});
  t.fake.disconnected = 'tiktok';
  await run(t.deps);
  await run(t.deps);
  assert.equal(t.fake.creates.length, 14);
  assert.equal(t.sent.filter((x) => x.includes('tiktok') && x.includes('Reconnect')).length, 1);
});

test('the video check finds wrong size, length, sound and damage', () => {
  const ok: VideoInfo = {sizeMB: 70, seconds: 75, width: 1080, height: 1920, fps: 30, video: 'h264', pixels: 'yuv420p', audio: 'aac', audioSeconds: 75, peakDb: -4, decodeErrors: ''};
  assert.deepEqual(videoProblems(ok, 75), []);
  for (const bad of [{width: 540}, {seconds: 50}, {seconds: 120}, {audio: undefined}, {audioSeconds: 40}, {peakDb: -91}, {video: 'hevc'}, {fps: 25}, {decodeErrors: 'x'}, {sizeMB: 900}]) assert.ok(videoProblems({...ok, ...bad}).length, JSON.stringify(bad));
  assert.ok(videoProblems(ok, 80).length);
});

test('the video check reads real files', async () => {
  const f = join(mkdtempSync(join(tmpdir(), 'sw-')), 'a.mp4');
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=108x192:r=30:d=1', '-f', 'lavfi', '-i', 'anullsrc=d=1', '-pix_fmt', 'yuv420p', '-shortest', f]);
  const i = await inspect(f);
  assert.equal(i.width, 108);
  assert.ok(i.peakDb < -60);
  writeFileSync(f, readFileSync(f).subarray(0, 3000));
  await assert.rejects(inspect(f));
});

test('Buffer: posts are automatic, labelled per platform, and never a reminder', () => {
  const base = {title: 'T', text: 'x', dueAt: '2027-01-05T17:00:00.000Z', uploadId: 'a', coverMs: 1000};
  const input = (platform: Platform, aiLabel: boolean) => postInput({...base, aiLabel, channel: {id: 'c', platform, name: 'n', connected: true}}) as any;
  for (const p of PLATFORMS) assert.deepEqual([input(p, true).schedulingType, input(p, true).mode], ['automatic', 'customScheduled']);
  assert.equal(input('instagram', true).metadata.instagram.isAiGenerated, true);
  assert.equal(input('instagram', true).metadata.instagram.type, 'reel');
  assert.equal(input('tiktok', true).metadata.tiktok.isAiGenerated, true);
  assert.deepEqual([input('youtube', false).metadata.youtube.categoryId, input('youtube', false).metadata.youtube.title], ['19', 'T']);
});

/** Answers like api.buffer.com and uploads.buffer.com */
function fakeHttp(o: {dropPart?: boolean; create?: () => Response | Error; location?: string} = {}) {
  const got: Buffer[] = [];
  let dropped = false;
  let size = 0;
  const calls: string[] = [];
  const f = (async (url: string | URL, init: any) => {
    const u = String(url);
    calls.push(`${init.method} ${u}`);
    if (u.includes('uploads.')) {
      const have = Buffer.concat(got).length;
      if (init.method === 'POST') { size = Number(init.headers['Upload-Length']); return new Response('', {status: 201, headers: {location: o.location ?? 'https://uploads.buffer.com/uploads/1'}}); }
      if (init.method === 'HEAD') return new Response(null, {status: 200, headers: {'upload-offset': String(have)}});
      assert.equal(Number(init.headers['Upload-Offset']), have);
      got.push(Buffer.from(init.body));
      if (o.dropPart && !dropped) { dropped = true; throw new Error('socket hang up'); } // it arrived, but the answer did not
      const now = Buffer.concat(got).length;
      return now === size ? Response.json({id: 'asset', status: 'ready', video: {width: 1080, height: 1920}}) : new Response(null, {status: 204, headers: {'upload-offset': String(now)}});
    }
    if (init.body.includes('organizations')) return Response.json({data: {account: {organizations: [{id: 'org', channelCount: 3}]}}});
    const r = o.create!();
    if (r instanceof Error) throw r;
    return r;
  }) as unknown as typeof fetch;
  return {f, got, calls};
}

test('Buffer: an interrupted upload continues where it stopped', async () => {
  const file = join(mkdtempSync(join(tmpdir(), 'sw-')), 'v.mp4');
  const data = Buffer.alloc(50 * 1024 * 1024, 'abcdefg');
  writeFileSync(file, data);
  const h = fakeHttp({dropPart: true});
  assert.equal(await createBuffer({key: 'secret-key', fetch: h.f, waits: [1, 1]}).upload(file), 'asset');
  assert.ok(Buffer.concat(h.got).equals(data));
  const evil = fakeHttp({location: 'https://example.com/steal'});
  await assert.rejects(createBuffer({key: 'secret-key', fetch: evil.f, waits: []}).upload(file), /unexpected upload address/);
  assert.ok(!evil.calls.some((c) => c.includes('example.com')));
});

test('Buffer: answers become the right kind of error, and a create call is never repeated by itself', async () => {
  const p: NewPost = {channel: {id: 'c', platform: 'tiktok', name: 'n', connected: true}, title: 't', text: 'x', dueAt: '', uploadId: 'a', coverMs: 0, aiLabel: true};
  const typed = (t: string) => () => Response.json({data: {createPost: {__typename: t, message: 'm'}}});
  const cases: [() => Response | Error, string][] = [
    [() => new Error('ECONNRESET'), 'unknown'], [() => new Response('oops', {status: 502}), 'unknown'], [typed('UnexpectedError'), 'unknown'],
    [() => new Response('', {status: 429, headers: {'retry-after': '60'}}), 'temporary'], [typed('LimitReachedError'), 'temporary'],
    [() => new Response('', {status: 401}), 'auth'], [typed('UnauthorizedError'), 'auth'], [typed('InvalidInputError'), 'invalid'],
    [() => Response.json({data: null, errors: [{message: 'no', extensions: {code: 'UNAUTHORIZED'}}]}), 'auth'],
  ];
  for (const [create, kind] of cases) {
    const h = fakeHttp({create});
    await assert.rejects(createBuffer({key: 'k', fetch: h.f, waits: [1]}).create(p), (e: PublishError) => e.kind === kind);
    assert.equal(h.calls.length, 1);
  }
});

test('texts of different episodes are never mistaken for each other', () => {
  const k = knownTexts();
  assert.ok(k.length > 50);
  for (const a of k) for (const b of k) if (a.platform === b.platform && a.episode !== b.episode) assert.ok(overlap(a.text, b.text) < 0.5, `${a.episode} / ${b.episode} on ${a.platform}`);
});

test('the key never reaches the state file or a log line', () => {
  process.env.BUFFER_API_KEY = 'buf_super_secret_123';
  const dir = mkdtempSync(join(tmpdir(), 'sw-'));
  const store = new Store(dir);
  store.save({...emptyState(), events: [{at: 'x', level: 'error', text: 'bad key buf_super_secret_123'}]});
  assert.ok(!readFileSync(join(dir, '.automation', 'state.json'), 'utf8').includes('super_secret'));
  assert.ok(!redact('Authorization: Bearer abcdefghijkl').includes('abcdefghijkl'));
  delete process.env.BUFFER_API_KEY;
});

test('two runs cannot work at the same time, and a damaged state file stops the run', () => {
  const dir = mkdtempSync(join(tmpdir(), 'sw-'));
  const store = new Store(dir);
  const open = store.lock()!;
  assert.equal(store.lock(), null);
  open();
  store.lock()!();
  writeFileSync(join(dir, '.automation', 'run.lock'), '99999999');
  assert.ok(store.lock(), 'a lock left by a crash is opened');
  writeFileSync(join(dir, '.automation', 'state.json'), '{"posts": [');
  assert.throws(() => store.load(), /backup/);
});

test('the dashboard answers this computer only, and other websites cannot press its buttons', async () => {
  const store = new Store(mkdtempSync(join(tmpdir(), 'sw-')));
  let runs = 0;
  const server = serve(store, cfg, () => void runs++, 0);
  await new Promise((r) => server.on('listening', r));
  const port = (server.address() as {port: number}).port;
  const u = `http://127.0.0.1:${port}`;
  const post = (headers: Record<string, string>) => fetch(`${u}/api/pause`, {method: 'POST', headers, body: '{"paused":true}'}).then((r) => r.status);
  try {
    assert.equal((await fetch(u)).status, 200);
    const s = await (await fetch(`${u}/api/state`)).json() as {paused: boolean; days: string[]};
    assert.equal(s.days.length, 7);
    assert.equal(await post({}), 403);
    assert.equal(await post({'X-Stationwalk': '1', Origin: 'https://evil.example'}), 403);
    assert.equal(store.flag('paused'), false);
    assert.equal(await post({'X-Stationwalk': '1'}), 200);
    assert.equal(store.flag('paused'), true);
    assert.equal(runs, 1);
    assert.equal((await fetch(`${u}/cover/..%2f..%2f.env/tiktok`)).status, 404);
  } finally { server.close(); }
});
