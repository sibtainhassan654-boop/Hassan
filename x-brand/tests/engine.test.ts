import './helpers.ts';
import assert from 'node:assert/strict';
import test from 'node:test';
import {ctx, drafts, fake, NOW, text} from './helpers.ts';
const {BufferError, createBuffer, postInput} = await import('../src/buffer.ts');
const {emergencyStop, mode, run, withLock} = await import('../src/engine.ts');
const {actions} = await import('../src/actions.ts');
const {addDrafts} = await import('../src/plan.ts');
const {addByHand, approve, choose, discoverOnWeb, readInbox, suggest, voice} = await import('../src/engage.ts');
const {jsonFrom, writeMore, writerBrief} = await import('../src/writer.ts');
const {lookupPost} = await import('../src/xapi.ts');
const {serve} = await import('../src/dashboard.ts');

async function ready(n = 30, o = {}) {
  const x = fake(o); const y = ctx(x.api);
  addDrafts(y.c.db, y.c.s, drafts(n));
  await actions.approve(y.c, {});
  return {...x, ...y};
}
test('without approval nothing is ever sent', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  addDrafts(c.db, c.s, drafts(10));
  await run(c, {});
  assert.equal(f.log.length, 0); assert.equal(mode(c.db), 'waiting');
});
test('a dry run changes nothing in Buffer', async () => {
  const {f, c} = await ready();
  await run(c, {dry: true});
  assert.equal(f.log.length, 0);
  assert.equal(c.db.posts("status = 'scheduled'").length, 0);
});
test('fills Buffer to the limit of the plan, next posts first, and never twice', async () => {
  const {f, c} = await ready();
  await run(c, {}); await run(c, {}); await run(c, {});
  assert.equal(f.remote.length, 10);
  assert.equal(new Set(f.remote.map((r) => r.text)).size, 10);
  const planned = c.db.posts("status = 'planned' AND dueAt IS NOT NULL").map((p) => p.dueAt!);
  assert.ok(f.remote.every((r) => planned.every((d) => r.dueAt! < d)));
});
test('a lost answer does not lead to a second post', async () => {
  const {f, c, api} = await ready(3);
  const real = api.create; let lost = true;
  api.create = async (p) => { const id = await real(p); if (lost) { lost = false; throw new BufferError('unknown', 'no answer'); } return id; };
  await run(c, {});
  assert.equal(c.db.posts("status = 'sending'").length, 1);
  await run(c, {}); await run(c, {});
  assert.equal(f.remote.length, 3); assert.equal(new Set(f.remote.map((r) => r.text)).size, 3);
  assert.equal(c.db.posts("status = 'scheduled'").length, 3);
});
test('an older copy of the database never sends a post again', async () => {
  const {f, c, api} = await ready(12); await run(c, {});
  Object.assign(f.remote[0], {status: 'sent', sentAt: f.remote[0].dueAt});
  const {c: old} = ctx(api); addDrafts(old.db, old.s, drafts(12)); await actions.approve(old, {});
  await run(old, {}); await run(old, {});
  assert.equal(new Set(f.remote.map((r) => r.text)).size, f.remote.length); assert.equal(old.db.posts("status = 'published'").length, 1);
});
test('a request that never arrived is sent again', async () => {
  const {f, c, api} = await ready(1);
  const real = api.create; api.create = async () => { throw new BufferError('unknown', 'no answer'); };
  await run(c, {}); api.create = real; await run(c, {});
  assert.equal(f.remote.length, 1);
});
test('only one thread waits in Buffer on the free plan', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  const t = (a: string, i: number) => ({topic: 'ai', format: 'thread' as const, texts: [a, text(i), text(i + 1)], verified: 'opinion' as const});
  addDrafts(c.db, c.s, [t('Owls and moonlight, a thread', 3), t('Teapots versus gravity, a thread', 14), ...drafts(1)]);
  await actions.approve(c, {}); await run(c, {});
  assert.equal(f.remote.filter((r) => /thread$/.test(r.text)).length, 1); assert.equal(f.remote.length, 2);
});
test('emergency stop takes posts back and blocks sending, also in the middle of a run', async () => {
  const {f, c} = await ready();
  let n = 0;
  f.onCreate = () => { if (++n === 4) void emergencyStop(c); };
  await run(c, {});
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(mode(c.db), 'stopped'); assert.equal(f.remote.length, 0);
  f.onCreate = null; await run(c, {});
  assert.equal(f.remote.length, 0);
  await actions.resume(c, {}); await run(c, {});
  assert.equal(f.remote.length, 10);
});
test('pause sends nothing new but leaves waiting posts alone', async () => {
  const {f, c} = await ready(); await run(c, {});
  await actions.pause(c, {}); f.remote.splice(0, 2); await run(c, {});
  assert.equal(f.remote.length, 8);
});
test('an expired X connection sends nothing and tells the owner once', async () => {
  const x = fake({connected: false}); const {c, notes} = ctx(x.api);
  addDrafts(c.db, c.s, drafts(30)); c.db.set('approved', 'x');
  await run(c, {}); await run(c, {});
  assert.equal(x.f.log.length, 0); assert.equal(notes.length, 1); assert.match(notes[0], /expired/);
});
test('published posts bring their results, failures are reported', async () => {
  const {f, c, notes} = await ready(4); await run(c, {});
  Object.assign(f.remote[0], {status: 'sent', sentAt: f.remote[0].dueAt, link: 'https://x.com/me/status/1', metrics: {impressions: 120, reactions: 4}, metricsAt: NOW.toISOString()});
  Object.assign(f.remote[1], {status: 'error', error: 'X said no'});
  f.remote.push({id: 'hand', status: 'sent', text: 'Written by hand on the phone', dueAt: NOW.toISOString(), sentAt: NOW.toISOString(), link: null, error: null, metrics: null, metricsAt: null});
  await run(c, {});
  assert.equal(c.db.posts("status = 'published' AND metrics IS NOT NULL")[0].metrics!.impressions, 120);
  assert.equal(c.db.posts("status = 'failed'").length, 1);
  assert.ok(notes.some((n) => n.includes('X said no')));
  assert.equal(addDrafts(c.db, c.s, [{topic: 'ai', format: 'short', texts: ['Written by hand on the phone!'], verified: 'opinion'}]).refused.length, 1);
});
test('editing or removing a waiting post takes it out of Buffer first', async () => {
  const {f, c} = await ready(3); await run(c, {});
  const [a, b] = c.db.posts("status = 'scheduled'");
  await actions.rejectPost(c, {id: a.id});
  await actions.editPost(c, {id: b.id, texts: ['A completely fresh sentence about lighthouses and patience.']});
  assert.equal(f.remote.length, 1); await run(c, {});
  assert.equal(f.remote.length, 2); assert.ok(f.remote.some((r) => r.text.includes('lighthouses')));
});
test('two runs at once: the second one steps back', async () => {
  let inner: unknown = 'x';
  await withLock(async () => { inner = await withLock(async () => 1); });
  assert.equal(inner, undefined);
});

// ---- the real Buffer client, with a fake network
const answer = (data: unknown, status = 200) => new Response(JSON.stringify(data), {status});
const accountAnswer = {data: {account: {organizations: [{id: 'o', channelCount: 4, limits: {channels: 4, scheduledPosts: 10, scheduledThreadsPerChannel: 1}}]}}};
const channelsAnswer = {data: {channels: [{id: 'ig', name: 'station.walk', service: 'instagram', metadata: null}, {id: 'x1', name: 'me', service: 'twitter', metadata: null}]}};
test('the client refuses Stationwalk channels', async () => {
  let creates = 0;
  const b = createBuffer({key: 'k', waits: [], fetch: async (_, i) => { const q = String(i!.body); if (q.includes('createPost')) creates++; return answer(q.includes('channels(') ? channelsAnswer : accountAnswer); }});
  await assert.rejects(b.create({channelId: 'ig', texts: ['a'], dueAt: 'x', aiLabel: false}), /not a connected X channel/);
  await assert.rejects(b.posts('ig'), /not a connected X channel/);
  assert.equal(creates, 0);
});
test('reading is repeated after a short failure, creating is not', async () => {
  let reads = 0, creates = 0;
  const b = createBuffer({key: 'k', waits: [1, 1], fetch: async (_, i) => {
    const q = String(i!.body);
    if (q.includes('createPost')) { creates++; return new Response('down', {status: 503}); }
    if (q.includes('channels(')) return answer(channelsAnswer);
    return ++reads < 3 ? new Response('down', {status: 503}) : answer(accountAnswer);
  }});
  await assert.rejects(b.create({channelId: 'x1', texts: ['a'], dueAt: 'x', aiLabel: false}), (e: any) => e.kind === 'unknown');
  assert.equal(reads, 3); assert.equal(creates, 1);
});
test('threads carry every part, the first one also as text', () => {
  const i = postInput({channelId: 'x1', texts: ['one', 'two'], dueAt: 'd', media: [{part: 0, type: 'image', id: 'as', alt: 'alt'}, {part: 1, type: 'image', id: 'as2', alt: 'b'}], aiLabel: false}) as any;
  assert.equal(i.text, 'one'); assert.deepEqual(i.metadata.twitter.thread.map((t: any) => t.text), ['one', 'two']);
  assert.equal(i.metadata.twitter.thread[0].assets[0].image.id, 'as'); assert.equal(i.metadata.twitter.thread[1].assets[0].image.id, 'as2'); assert.equal(i.schedulingType, 'automatic');
});

// ---- replies
test('replies: drafted, checked, and sent only after a click, once', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  await readInbox(c.db, api, (await api.account()).x[0]);
  await addByHand(c.db, 'https://x.com/bob/status/2119794293376504149', 'Agents need reliable tool orchestration before production.', async () => null);
  const [bob, anna] = c.db.engagements();
  const r = await suggest(c.db, c.s, async (_s, prompt, web) => { assert.equal(web, false); assert.ok(prompt.includes('regional line')); return JSON.stringify([{id: anna.id, understanding: 'u', reply: 'For a first regional line in Bavaria, the one along the Alps towards Garmisch is hard to beat. Summer or winter?'}, {id: bob.id, understanding: 'u', reply: 'Great post!'}]); });
  assert.deepEqual(r, {made: 1, likes: 0, refused: 1}); assert.equal(f.replies.length, 0);
  const two = await Promise.allSettled([approve(c, anna.id, 'The line towards Garmisch, in winter.'), approve(c, anna.id, 'The line towards Garmisch, in winter.')]);
  assert.equal(two.filter((x) => x.status === 'fulfilled').length, 1); assert.equal(f.replies.length, 1);
  assert.equal(await approve(c, bob.id, 'How do you handle a timeout when the call may have gone through?'), 'open-x');
  assert.equal(f.replies.length, 1, 'posts of other people are never answered through the API');
  await assert.rejects(addByHand(c.db, 'https://evil.example/x.com/a/status/2119794293376504149', 'some long enough text'), /not a link/);
});
const idAt = (ms: number) => String(BigInt(ms - 1288834974657) << 22n);
test('web discovery: only posts that X confirms, fresh ones, nobody twice in a few days', async () => {
  const {c} = ctx(fake().api); const now = Date.now();
  const ids = [1, 2, 3, 4].map((h) => idAt(now - h * 36e5)), old = idAt(now - 40 * 864e5);
  c.db.addEngagement({kind: 'outbound', remoteId: '99', author: 'Busy', text: 'x', url: 'u', source: 's', status: 'sent'});
  const post = (id: string, author: string) => ({id, author, authorName: '', text: `A long thought about lenses and light by ${author}, what would you change?`, followers: -1, publishedAt: new Date(Number(BigInt(id) >> 22n) + 1288834974657).toISOString(), likes: 0, replies: 0, url: 'u'});
  const n = await discoverOnWeb(c.db, c.s, 'me', async () => JSON.stringify([`https://x.com/anna/status/${ids[0]}`, `https://x.com/gone/status/${ids[1]}`, `https://x.com/busy/status/${ids[2]}`, `https://x.com/old/status/${old}`, 'https://evil.example/status/1', `https://x.com/me/status/${ids[3]}`].map((url) => ({url}))), async (u) => { const [, a, id] = /com\/(\w+)\/status\/(\d+)/.exec(u)!; return a === 'gone' ? null : post(id, a); });
  assert.equal(n, 1); assert.equal(c.db.engagements("status = 'found'")[0].author, 'anna');
});
test('likes are only suggested, and the owner\'s changes become the voice', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  for (const [i, a] of ['ann', 'ben'].entries()) c.db.addEngagement({kind: 'outbound', remoteId: String(i), author: a, text: 'Handheld cameras make every kitchen look like a crime scene somehow.', url: 'u', source: 'x'});
  const [ben, ann] = c.db.engagements();
  const r = await suggest(c.db, c.s, async () => JSON.stringify([{id: ann.id, action: 'like', understanding: 'nice'}, {id: ben.id, action: 'reply', understanding: 'u', reply: 'Is it the handheld camera, or that kitchens are always lit from above in those scenes?'}]));
  assert.deepEqual(r, {made: 1, likes: 1, refused: 0}); await assert.rejects(approve(c, ann.id, 'hello there my friend'), /like/);
  await approve(c, ben.id, 'Could be the light though. Kitchens are always lit from above in those scenes.');
  assert.match(voice(c.db), /the owner made it: "Could be the light/); assert.equal(f.replies.length, 0);
});
test('X\'s own answer about a post is read correctly', async () => {
  const ok = await lookupPost('https://x.com/chrisrnj/status/2130855774960189781', async () => new Response(JSON.stringify({author_name: 'chris', author_url: 'https://x.com/chrisrnj', html: '<blockquote><p lang="en">If they&#39;re lit by candles &amp; more<br>where is <a href="https://x.com/hashtag/a">#this</a> from <a href="https://t.co/x">https://t.co/x</a></p>&mdash; chris</blockquote>'})));
  assert.equal(ok!.text, "If they're lit by candles & more\nwhere is #this from"); assert.equal(ok!.publishedAt.slice(0, 10), '2026-12-10');
  assert.equal(await lookupPost('https://x.com/a/status/2130855774960189781', async () => new Response('', {status: 404})), null);
});
test('search results: old, tiny, sensitive and repeated authors are left out', () => {
  const now = Date.now(); const {c} = ctx(fake().api);
  const p = (id: string, x = {}) => ({id, text: `A long enough post about building small automations with care, number ${id}, what do you think?`, author: `a${id}`, authorName: '', followers: 5000, publishedAt: new Date(now - 36e5).toISOString(), likes: 20, replies: 5, url: '', ...x});
  const got = choose([p('1'), p('2', {publishedAt: new Date(now - 90 * 36e5).toISOString()}), p('3', {followers: 3}), p('4', {text: 'The president and the war in this long post about something else entirely, sadly.'}), p('5', {author: 'a1'}), p('6'), p('7', {author: 'me'})], c.s, new Set(['6']), 'me', now);
  assert.deepEqual(got.map((x) => x.id), ['1']);
});

// ---- writer
test('the writer: a second check decides about facts, and wrong ones wait for the owner', async () => {
  const {c} = ctx(fake().api); let call = 0;
  await writeMore(c.db, c.s, () => {}, async (_s, prompt) => {
    if (!call++) { assert.ok(prompt.includes('No facts given yet')); assert.ok(!prompt.includes('{{')); return 'Here: ```json\n' + JSON.stringify([{...drafts(1)[0], verified: 'confirmed', sources: [{url: 'https://a.example', claim: 'x'}]}, {...drafts(2)[1], verified: 'confirmed'}]) + '\n```'; }
    return '[{"index":0,"verdict":"confirmed"},{"index":1,"verdict":"wrong","reason":"no"}]';
  });
  assert.equal(c.db.posts("status = 'planned'").length, 1); assert.equal(c.db.posts("status = 'review'").length, 1);
});
test('odd characters in posts do not break the prompt', () => {
  const {c} = ctx(fake().api);
  c.db.addPost({...drafts(1)[0], texts: ["costs $& and $' and {{PROFILE}}"], status: 'published'});
  assert.ok(writerBrief(c.db, c.s, 3).includes("costs $& and $' and {{PROFILE}}"));
  assert.deepEqual(jsonFrom('text [1, 2] end'), [1, 2]); assert.throws(() => jsonFrom('nothing'));
});

// ---- dashboard
test('the dashboard refuses other websites and unknown hosts', async () => {
  const {c} = ctx(fake().api); const port = 48500 + Math.floor(Math.random() * 900);
  const server = serve(c, port); await new Promise((r) => server.on('listening', r));
  const u = `http://127.0.0.1:${port}`;
  try {
    assert.equal((await fetch(`${u}/api/state`)).status, 200);
    assert.equal((await fetch(`${u}/api/pause`, {method: 'POST', body: '{}'})).status, 403);
    assert.equal((await fetch(`${u}/api/pause`, {method: 'POST', body: '{}', headers: {'x-xbrand': '1', origin: 'https://evil.example'}})).status, 403);
    assert.equal((await fetch(`${u}/img/..%2f..%2f.env`)).status, 404);
    assert.equal((await fetch(`${u}/api/constructor`, {method: 'POST', body: '{}', headers: {'x-xbrand': '1'}})).status, 404);
    assert.equal(mode(c.db), 'waiting');
    assert.equal((await fetch(`${u}/api/stop`, {method: 'POST', body: '{}', headers: {'x-xbrand': '1'}})).status, 200);
    assert.equal(mode(c.db), 'stopped');
  } finally { server.close(); server.closeAllConnections(); }
});
