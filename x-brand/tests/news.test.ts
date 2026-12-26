import {ctx, drafts, fake} from './helpers.ts';
import assert from 'node:assert/strict';
import test, {after} from 'node:test';
const {closeBrowser} = await import('../src/render.ts');
after(closeBrowser);
const {actions, weakest} = await import('../src/actions.ts');
const {postInput} = await import('../src/buffer.ts');
const {run} = await import('../src/engine.ts');
const {checkMedia, draftNews, monitor, news, parseFeed, readFeeds, verification} = await import('../src/news.ts');
const {addDrafts, fillCalendar, NEEDS_OK} = await import('../src/plan.ts');
const {addDays, berlinDate} = await import('../src/time.ts');

const F = {name: 'A', publisher: 'A', lang: 'en', url: 'https://a.example/rss'};
const ago = (h: number) => new Date(Date.now() - h * 36e5).toUTCString();
const item = (t: string, h: number, host = 'www.a.example') => `<item><title><![CDATA[${t}]]></title><link>https://${host}/${encodeURIComponent(t)}?maca=rss&amp;x=1#omrss</link><description>Teaser &amp; more</description><pubDate>${ago(h)}</pubDate></item>`;
const xml = (...x: string[]) => `<rss>${x.join('')}</rss>`;
test('feeds: RSS and RDF, all scripts, tracking removed, undated items dropped', () => {
  const a = parseFeed(xml(item('Überschrift & mehr', 1), '<item><title>No date</title><link>https://a.example/x</link></item>', '<item><title>Bad</title><link>javascript:alert(1)</link><pubDate>' + ago(1) + '</pubDate></item>'), F);
  assert.equal(a.length, 1); assert.equal(a[0].title, 'Überschrift & mehr'); assert.ok(!a[0].url.includes('?')); assert.ok(!a[0].url.includes('#'));
  const b = parseFeed('<rdf:RDF><item rdf:about="x"><title>عراق میں سکیورٹی</title><link>https://www.dw.com/ur/a-1</link><dc:date>2026-12-26T16:05:00Z</dc:date></item></rdf:RDF>', F);
  assert.equal(b[0].at, '2026-12-26T16:05:00.000Z'); assert.equal(b[0].title, 'عراق میں سکیورٹی');
});
test('feeds: old news is left out, a broken feed does not stop the others', async () => {
  const {c} = ctx(fake().api);
  const r = await readFeeds(c.db, c.s, [F, {...F, name: 'B', url: 'https://b.example'}], async (u) => (String(u).includes('b.example') ? new Response('no', {status: 500}) : new Response(xml(item('New', 1), item('Old', 60)))));
  assert.deepEqual(r.fresh.map((h) => h.title), ['New']); assert.deepEqual(r.failed, ['B']);
});
test('confirmed means two different publishers, not two pages of one', () => {
  const v = (claim: any, ...urls: string[]) => verification({claim, sources: urls.map((url) => ({url, publisher: 'x', from: 'feed' as const}))});
  assert.match(v('fact', 'https://www.bbc.co.uk/a', 'https://www.bbc.com/urdu/b'), /one source/);
  assert.match(v('fact', 'https://www.bbc.co.uk/a', 'https://www.dw.com/b'), /2 publishers/);
  assert.match(v('allegation', 'https://a.example/a', 'https://b.example/b'), /^Allegation/);
});
const many = xml(...['Parliament votes on budget', 'Bridge reopens after repair', 'Cup final goes to penalties', 'Studio shows first trailer', 'Chip maker opens plant', 'Rain floods valley road'].map((t, i) => item(t, i + 1)));
const http = async (u: any) => new Response(String(u).includes('youtube') ? JSON.stringify({title: 'Official trailer', author_name: 'Studio'}) : many);
const answer = (x = {}) => JSON.stringify([{ids: [1], extra: [{url: 'https://www.dw.com/x', publisher: 'DW'}, {url: 'https://x.com/rumour', publisher: 'X'}], title: 'Parliament passes the budget', summary: 'It passed.', country: 'Germany', category: 'politics', claim: 'fact', importance: 5, commentary: 'c', format: 'text', video: [{url: 'https://www.youtube.com/watch?v=abcdefghijk'}, {url: 'https://pirate.example/clip.mp4'}], ...x}, {ids: [999], title: 'Invented', summary: 'x'}]);
test('news desk: invented items are dropped, social media is no source, the same event comes once', async () => {
  const {c} = ctx(fake().api);
  assert.equal(await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]}), 1);
  const [n] = news(c.db); assert.equal(n.sources.length, 2); assert.deepEqual(n.media.map((m) => m.kind), ['youtube']); assert.match(n.verification!, /2 publishers/);
  assert.equal(await monitor(c.db, c.s, () => {}, {ask: async () => { throw new Error('must not ask'); }, http, list: [F]}), 0, 'headlines already seen are not sent again');
});
const post = (x = {}) => JSON.stringify({format: 'short', texts: ['The budget passed after three rounds. What changes first is the money for schools. https://evil.example/x (DW)'], sources: [{url: 'https://www.dw.com/x', claim: 'passed'}], ...x});
async function drafted(c: any, x = {}, verdict = 'confirmed', cat = 'politics') {
  await monitor(c.db, c.s, () => {}, {ask: async () => answer({category: cat}), http, list: [F]});
  let k = 0;
  return draftNews(c.db, c.s, news(c.db)[0].id, async () => (k++ % 2 ? `[{"index":0,"verdict":"${verdict}"}]` : post(x)));
}
test('a news post never leaves without the owner, whatever its topic', async () => {
  for (const cat of ['politics', 'sport', 'film']) {
    const {f, api} = fake(); const {c} = ctx(api);
    const r = await drafted(c, {}, 'confirmed', cat); await actions.approve(c, {}); await run(c, {});
    assert.equal(f.remote.length, 0, cat);
    const p = c.db.getPost(r.postId!)!; assert.deepEqual(p.problems, [NEEDS_OK]); assert.ok(!p.texts[0].includes('evil.example')); assert.equal(p.validUntil, addDays(berlinDate(new Date()), cat === 'film' ? 2 : 1));
  }
});
test('unconfirmed news cannot simply be approved, old checks are repeated, old news expires', async () => {
  const {c} = ctx(fake().api);
  const r = await drafted(c, {}, 'wrong'); await assert.rejects(actions.acceptPost(c, {id: r.postId}), /not confirmed/);
  c.db.setPost(r.postId!, {verified: 'confirmed', problems: [NEEDS_OK], checkedAt: new Date(Date.now() - 9 * 36e5).toISOString()});
  assert.match(await actions.acceptPost(c, {id: r.postId}), /checked again/); assert.equal(c.db.getPost(r.postId!)!.status, 'review');
  c.db.setPost(r.postId!, {validUntil: '2020-01-01'}); fillCalendar(c.db, c.s); assert.equal(c.db.getPost(r.postId!)!.status, 'expired');
});
test('one correction after a failed check, then it stops', async () => {
  const {c} = ctx(fake().api); await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]});
  const asked: string[] = []; let k = 0;
  const r = await draftNews(c.db, c.s, news(c.db)[0].id, async (_s, p) => { asked.push(p); return [post(), '[{"index":0,"verdict":"wrong","reason":"it was four rounds"}]', post({texts: ['The budget passed after four rounds. Money for schools changes first. (DW)']}), '[{"index":0,"verdict":"confirmed"}]'][k++]; });
  assert.match(asked[2], /it was four rounds/); assert.equal(c.db.getPost(r.postId!)!.verified, 'confirmed'); assert.match(c.db.getPost(r.postId!)!.texts[0], /four rounds/);
});
test('a graphic that does not fit is shortened once, then left out', async () => {
  const {c} = ctx(fake().api); await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]});
  const bad = post({format: 'image', visuals: [{kind: 'graphic', template: 'timeline', aspect: '16:9', alt: 'x', data: {title: 'T', events: Array.from({length: 7}, () => ({when: 'a very long date with many words', text: 'far too many words for one line of this small picture '.repeat(6)}))}}]});
  const asked: string[] = [];
  const r = await draftNews(c.db, c.s, news(c.db)[0].id, async (_s, p) => { asked.push(p); return asked.length <= 2 ? bad : '[{"index":0,"verdict":"confirmed"}]'; });
  assert.match(asked[1], /fewer or shorter words/); const p = c.db.getPost(r.postId!)!; assert.equal(p.visuals.length, 0); assert.equal(p.format, 'short'); assert.equal(p.verified, 'confirmed');
});
test('no AI pictures for conflicts', async () => {
  const {c} = ctx(fake().api);
  const r = await drafted(c, {format: 'image', visuals: [{kind: 'ai', aspect: '16:9', style: 'print', prompt: 'x', alt: 'x', fallback: {template: 'poster', data: {title: 'x'}, alt: 'x'}}]}, 'confirmed', 'conflict');
  assert.equal(c.db.getPost(r.postId!)!.visuals.length, 0);
});
test('urgent news takes the place of a weaker post, without losing or doubling anything', async () => {
  const {f, api} = fake(); const {c} = ctx(api); delete c.now;
  addDrafts(c.db, c.s, drafts(24)); await actions.approve(c, {}); await run(c, {});
  assert.equal(f.remote.length, 10); const before = new Set(f.remote.map((r) => r.text));
  const r = await drafted(c); const m = await actions.urgentPost(c, {id: r.postId});
  assert.match(m, /It goes out at/); assert.equal(f.remote.length, 10, 'the limit of the plan is respected');
  const p = c.db.getPost(r.postId!)!; assert.equal(p.status, 'scheduled'); assert.ok(Date.parse(p.dueAt!) - Date.now() < 40 * 60000);
  const gone = [...before].filter((t) => !f.remote.some((x) => x.text === t)); assert.equal(gone.length, 1);
  assert.equal(c.db.posts().find((x) => x.texts[0] === gone[0])!.status, 'planned');
  await run(c, {}); assert.equal(new Set(f.remote.map((x) => x.text)).size, f.remote.length);
});
test('the weakest post is evergreen text, never a thread, politics or dated post', () => {
  const now = Date.now(), at = (h: number) => new Date(now + h * 36e5).toISOString(), b = {visuals: [], status: 'scheduled'};
  const list = [{...b, id: 1, topic: 'politics', format: 'short', dueAt: at(1)}, {...b, id: 2, topic: 'ai', format: 'thread', dueAt: at(2)}, {...b, id: 3, topic: 'ai', format: 'short', validUntil: '2027-01-01', dueAt: at(3)}, {...b, id: 4, topic: 'growth', format: 'short', dueAt: at(5)}] as any;
  assert.equal(weakest(list, now, true)!.id, 4);
});
test('quote posts carry the other post, and media are only linked', async () => {
  const i = postInput({channelId: 'x', texts: ['My thought'], dueAt: 'd', aiLabel: false, quoteId: '123'}) as any;
  assert.deepEqual(i.metadata.twitter.retweet, {id: '123', comment: 'My thought'}); assert.equal(i.assets.length, 0);
  assert.equal(await checkMedia('https://pirate.example/goal.mp4', new Date().toISOString(), http), null);
  assert.match((await checkMedia('https://youtu.be/abcdefghijk', new Date().toISOString(), http))!.note, /Link only/);
});
