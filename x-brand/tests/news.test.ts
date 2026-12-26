import {ctx, drafts, fake} from './helpers.ts';
import assert from 'node:assert/strict';
import test, {after} from 'node:test';
const {closeBrowser} = await import('../src/render.ts');
after(closeBrowser);
const {actions, weakest} = await import('../src/actions.ts');
const {postInput} = await import('../src/buffer.ts');
const {run} = await import('../src/engine.ts');
const {checkMedia, monitor, news, parseFeed, readFeeds, verification} = await import('../src/news.ts');
const {commentNews, commentVideo, goodOptions} = await import('../src/studio.ts');
const {addVideo, download, fromLink, parseSrt, readChannels, searchCommons, searchNasa} = await import('../src/videos.ts');
const {checkEdit} = await import('../src/clip.ts');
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
const take = (x = {}) => JSON.stringify({angle: 'a', facts: 'f', speculation: 's', options: [{stance: 'Sceptical', text: 'Passing it was the easy half. I would watch which ministry quietly gives the money back in spring.'}, {stance: 'Hopeful', text: 'Three rounds of arguing is what a budget should look like. Boring would have worried me more.'}, {stance: 'Question', text: 'If schools get the money first, who decides which school? That fight could be louder than this one.'}], sources: [{url: 'https://www.dw.com/x', claim: 'passed'}], visuals: [], ...x});
async function drafted(c: any, x = {}, verdict = 'confirmed', cat = 'politics') {
  await monitor(c.db, c.s, () => {}, {ask: async () => answer({category: cat}), http, list: [F]});
  let k = 0;
  return commentNews(c.db, c.s, news(c.db)[0].id, async () => (k++ % 2 ? `[{"index":0,"verdict":"${verdict}"}]` : take(x)));
}
test('commentary never leaves without the owner, who chooses between versions', async () => {
  for (const cat of ['politics', 'sport', 'film']) {
    const {f, api} = fake(); const {c} = ctx(api);
    const r = await drafted(c, {}, 'confirmed', cat); await actions.approve(c, {}); await run(c, {});
    assert.equal(f.remote.length, 0, cat);
    const p = c.db.getPost(r.postId!)!; assert.deepEqual(p.problems, [NEEDS_OK]); assert.equal(p.options!.length, 3); assert.equal(p.about!.speculation, 's');
    await actions.chooseOption(c, {id: p.id, index: 2}); await actions.acceptPost(c, {id: p.id}); await run(c, {});
    assert.deepEqual(f.remote.map((x) => x.text), [p.options![2].text]);
    await assert.rejects(actions.chooseOption(c, {id: p.id, index: 0}), /before the approval/);
  }
});
test('versions with invented experience, clichés or foreign links are taken out', () => {
  const r = goodOptions([{stance: 'a', text: 'I watched this match in the stadium last night and it changed everything for me.'}, {stance: 'b', text: 'This is a game changer for everybody who likes football and tactics.'}, {stance: 'c', text: 'The press worked because nobody expected a full back to start it. https://evil.example/x'}], true);
  assert.equal(r.bad.length, 2); assert.equal(r.good.length, 1); assert.ok(!r.good[0].text.includes('http'));
});
test('one correction after a failed check, then it stays blocked', async () => {
  const {c} = ctx(fake().api); await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]});
  const asked: string[] = []; let k = 0;
  const r = await commentNews(c.db, c.s, news(c.db)[0].id, async (_s, p) => { asked.push(p); return [take(), '[{"index":0,"verdict":"wrong","reason":"it was four rounds"}]', take(), '[{"index":0,"verdict":"wrong","reason":"still"}]'][k++]; });
  assert.match(asked[2], /it was four rounds/); assert.match(asked[1], /guessesAndOpinions/);
  await assert.rejects(actions.acceptPost(c, {id: r.postId}), /not confirmed/);
});
test('a single wrong version is dropped, the confirmed ones stay', async () => {
  const {c} = ctx(fake().api); await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]}); let k = 0;
  const r = await commentNews(c.db, c.s, news(c.db)[0].id, async () => (k++ % 2 ? '[{"index":0,"verdict":"wrong","reason":"x","badVersions":["Sceptical"]}]' : take()));
  const p = c.db.getPost(r.postId!)!; assert.deepEqual(p.options!.map((o) => o.stance), ['Hopeful', 'Question']); assert.equal(p.texts[0], p.options![0].text); assert.equal(p.verified, 'confirmed');
  const {c: d} = ctx(fake().api); await monitor(d.db, d.s, () => {}, {ask: async () => answer(), http, list: [F]}); k = 0;
  const q = await commentNews(d.db, d.s, news(d.db)[0].id, async () => (k++ % 2 ? '[{"index":0,"verdict":"wrong","reason":"x","badVersions":["Nobody"]}]' : take()));
  assert.equal(d.db.getPost(q.postId!)!.verified, 'unverified', 'an unknown name proves nothing');
});
test('nothing to say is a valid answer', async () => {
  const {c} = ctx(fake().api); await monitor(c.db, c.s, () => {}, {ask: async () => answer(), http, list: [F]});
  const r = await commentNews(c.db, c.s, news(c.db)[0].id, async () => '{"skip":"only a headline"}'); assert.equal(r.postId, null); assert.match(r.note, /only a headline/); assert.equal(c.db.posts().length, 0);
});
test('old checks are repeated, old subjects expire', async () => {
  const {c} = ctx(fake().api); const r = await drafted(c);
  c.db.setPost(r.postId!, {checkedAt: new Date(Date.now() - 15 * 36e5).toISOString()});
  assert.match(await actions.acceptPost(c, {id: r.postId}), /checked again/); assert.equal(c.db.getPost(r.postId!)!.status, 'review');
  c.db.setPost(r.postId!, {validUntil: '2020-01-01'}); fillCalendar(c.db, c.s); assert.equal(c.db.getPost(r.postId!)!.status, 'expired');
});

// ---- videos
const json = (x: unknown) => new Response(JSON.stringify(x));
const base = {platform: 'commons', remoteId: 'File:A.webm', url: 'https://commons.wikimedia.org/wiki/File:A.webm', title: 'A', description: '', owner: 'B', publishedAt: null, category: 'film', country: 'World', licence: 'Public domain', rightsNote: '', captions: null, credit: 'B', verified: '', why: '', seconds: 20} as const;
test('rights: only footage with a free licence on record can ever be downloaded', async () => {
  const no = async () => { throw new Error('must not load'); };
  await assert.rejects(download({id: 1, rights: 'link only', download: 'https://upload.wikimedia.org/a.webm'}, 'x', no as any), /only be linked/);
  await assert.rejects(download({id: 1, rights: 'reusable', download: 'https://evil.example/a.webm'}, 'x', no as any), /not on the list/);
  await assert.rejects(download({id: 1, rights: 'reusable', download: null}, 'x', no as any), /only be linked/);
  const page = (l: string, a = 'Anna') => ({title: 'File:X.webm', index: 1, videoinfo: [{url: 'https://upload.wikimedia.org/x.webm', descriptionurl: 'https://commons.wikimedia.org/x', duration: 30, extmetadata: {LicenseShortName: {value: l}, Artist: {value: a}}}]});
  const r = await searchCommons('x', async () => json({query: {pages: [page('CC BY 4.0'), page('CC BY-NC 4.0'), page('CC BY-ND 4.0'), page('Fair use'), page('CC BY 4.0', ''), page('Public domain', '')]}}));
  assert.deepEqual(r.map((v) => v.licence), ['CC BY 4.0', 'Public domain']); assert.ok(r.every((v) => v.rights === 'reusable'));
});
test('rights: links from every platform stay links, and unconfirmed ones are refused', async () => {
  const ok = async () => json({title: 'T', author_name: 'Bundesliga', html: '<p lang="en">hello there</p>', author_url: 'https://x.com/a'});
  for (const u of ['https://www.youtube.com/watch?v=abcdefghijk', 'https://youtu.be/abcdefghijk', 'https://www.youtube.com/shorts/abcdefghijk', 'https://x.com/a/status/2130855774960189781', 'https://www.tiktok.com/@a.b/video/7300000000000000000', 'https://www.reddit.com/r/soccer/comments/abc12/x/', 'https://www.instagram.com/reel/Abc_12/']) { const v = await fromLink(u, ok); assert.equal(v.rights, 'link only', u); assert.equal(v.download, null); }
  assert.match((await fromLink('https://www.instagram.com/reel/Abc/', ok)).verified, /NOT confirmed/);
  await assert.rejects(fromLink('https://www.youtube.com/watch?v=abcdefghijk', async () => new Response('', {status: 404})), /does not confirm/);
  await assert.rejects(fromLink('https://pirate.example/goal.mp4', ok), /Use a link/);
});
test('NASA: footage that names another owner is not taken', async () => {
  const items = [['a', 'A calm walk outside the station.'], ['b', 'Launch. Courtesy of SpaceX.'], ['c', 'Music by Someone'], ['d', 'Image © Other']].map(([nasa_id, description]) => ({data: [{nasa_id, title: nasa_id, description}]}));
  const r = await searchNasa('x', async (u) => (String(u).includes('search?') ? json({collection: {items}}) : json(['http://images-assets.nasa.gov/video/a/a~orig.mp4', 'http://images-assets.nasa.gov/video/a/a~medium.mp4', 'http://images-assets.nasa.gov/video/a/a.srt'])));
  assert.deepEqual(r.map((v) => v.remoteId), ['a']); assert.match(r[0].download!, /^https:.*~medium\.mp4$/); assert.match(r[0].captions!, /\.srt$/);
});
test('official channels: feed is read, old videos are left out, one broken channel is no problem', async () => {
  const e = (id: string, h: number) => `<entry><yt:videoId>${id}</yt:videoId><title>Goal &amp; more</title><published>${new Date(Date.now() - h * 36e5).toISOString()}</published><media:description>d</media:description></entry>`;
  const L = [{id: 'c1', name: 'One', category: 'sport', country: 'Germany'}, {id: 'c2', name: 'Two', category: 'film', country: 'France'}];
  const r = await readChannels(4, L, async (u) => (String(u).endsWith('c2') ? new Response('', {status: 500}) : new Response(e('aaaaaaaaaaa', 5) + e('bbbbbbbbbbb', 500))));
  assert.deepEqual(r.videos.map((v) => v.title), ['Goal & more']); assert.deepEqual(r.failed, ['Two']);
});
test('a linked video keeps its original link, an X video becomes a quote', async () => {
  for (const [platform, remoteId, url] of [['youtube', 'abcdefghijk', 'https://www.youtube.com/watch?v=abcdefghijk'], ['x', '2130855774960189781', 'https://x.com/a/status/2130855774960189781']] as const) {
    const {c} = ctx(fake().api); const id = addVideo(c.db, {...base, platform, remoteId, url, rights: 'link only', download: null} as any)!; let k = 0;
    assert.equal(addVideo(c.db, {...base, platform, remoteId, url, rights: 'link only', download: null} as any), null, 'known already');
    const r = await commentVideo(c.db, c.s, id, {ask: async (_s, p) => { if (!k) assert.match(p, /YOU HAVE NOT SEEN THE VIDEO/); return k++ % 2 ? '[{"index":0,"verdict":"confirmed"}]' : take(); }});
    const p = c.db.getPost(r.postId!)!; assert.deepEqual(p.problems, [NEEDS_OK]);
    if (platform === 'x') { assert.equal(p.quoteId, remoteId); assert.ok(!p.texts[0].includes('http')); } else assert.ok(p.options!.every((o) => o.text.endsWith(url)));
  }
});
test('clip rules: own notes are a must, length and note size are limited, captions are read', () => {
  const e = {start: 10, end: 40, title: 'T', notes: [{from: 0, to: 5, text: 'Look at the hand.', x: 0.5, y: 0.5}, {from: 28, to: 50, text: 'Later.', x: 3, y: 0}]};
  const r = checkEdit(e, 100); assert.equal(r.notes[1].to, 30); assert.equal(r.notes[1].x, undefined); assert.equal(r.notes[0].x, 0.5);
  assert.throws(() => checkEdit({...e, notes: []}, 100), /only be a copy/); assert.throws(() => checkEdit({...e, end: 200}, 300), /longer than/); assert.throws(() => checkEdit({...e, start: 99}, 100), /shorter/);
  assert.deepEqual(parseSrt('1\r\n00:00:01,500 --> 00:00:03,000\r\nHello <i>there</i>\r\n\r\n2\n00:01:00,000 --> 00:01:02,000\nAgain'), [{from: 1.5, to: 3, text: 'Hello there'}, {from: 60, to: 62, text: 'Again'}]);
});
test('an urgent commentary takes the place of a weaker post, without losing or doubling anything', async () => {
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
