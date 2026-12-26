import {ctx, drafts, fake, NOW} from './helpers.ts';
import assert from 'node:assert/strict';
import {existsSync, mkdirSync, mkdtempSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import test, {after} from 'node:test';
import type {Draft, Visual} from '../src/db.ts';
const {Db} = await import('../src/db.ts');
const {actions} = await import('../src/actions.ts');
const {run} = await import('../src/engine.ts');
const {book, budget, budgetAlert, BudgetError, settle} = await import('../src/images/budget.ts');
const {gemini} = await import('../src/images/gemini.ts');
const {buildPrompt} = await import('../src/images/prompt.ts');
const {ImageError} = await import('../src/images/provider.ts');
const {commonsPhoto} = await import('../src/photo.ts');
const {addDrafts, draftProblems, fillCalendar, NEEDS_OK} = await import('../src/plan.ts');
const {closeBrowser, screenshot} = await import('../src/render.ts');
const {pageHtml} = await import('../src/templates.ts');
const {altOf, makeVisual, MEDIA, prepareVisuals, roleOf} = await import('../src/visuals.ts');
const {recheck} = await import('../src/writer.ts');
const {berlinDate} = await import('../src/time.ts');
after(closeBrowser);

const PIXEL = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
const poster = {template: 'poster', data: {title: 'Look twice.'}, alt: 'Poster: Look twice.'};
const picture: Visual = {kind: 'graphic', template: 'poster', aspect: '4:5', data: poster.data, alt: poster.alt};
const aiPicture: Visual = {kind: 'ai', aspect: '16:9', prompt: 'An empty cinema at night with one lamp.', style: 'tungsten', alt: 'An empty cinema', fallback: poster};
const good = {name: 'fake', ready: () => true, available: async () => true, generate: async () => ({bytes: PIXEL, mime: 'image/png', tokensIn: 50, tokensOut: 1120, usd: 0.034})};
const fine = async () => ({ok: true, reason: ''});
const make = (c: any, x = {}) => ({db: c.db, s: c.s, handle: 'me', paid: true, images: good, inspect: fine, ...x});
const image = (o: Partial<Draft> = {}): Draft => ({...drafts(1)[0], format: 'image', visuals: [picture], ...o});

// ---- money
test('budget: two paid images a day, then stop, also when a request crashed', () => {
  const {c} = ctx(fake().api);
  book(c.db, c.s, 'a', null); settle(c.db, book(c.db, c.s, 'b', null), {status: 'ok', usd: 0.03});
  assert.throws(() => book(c.db, c.s, 'c', null), BudgetError);
  assert.equal(budget(c.db, c.s).requestsToday, 2);
  assert.ok(budget(c.db, c.s).today >= 0.08 - 1e-9, 'a request without an answer counts with its full estimate');
});
test('budget: a refused request costs nothing and does not count', () => {
  const {c} = ctx(fake().api);
  for (let i = 0; i < 5; i++) settle(c.db, book(c.db, c.s, 'x', null), {status: 'refused', error: 'bad key'});
  assert.equal(budget(c.db, c.s).requestsToday, 0); assert.equal(budget(c.db, c.s).total, 0);
});
test('budget: month and total limits stop, warnings come once per step, unknown prices are refused', () => {
  const {c} = ctx(fake().api);
  const spend = (usd: number) => c.db.sql.prepare("INSERT INTO spend (at, day, provider, model, purpose, status, estUsd) VALUES ('x', '2020-01-01', 'g', 'm', 'p', 'ok', ?)").run(usd);
  spend(2.3); assert.match(budgetAlert(c.db, c.s)!, /51%/); assert.equal(budgetAlert(c.db, c.s), null);
  spend(2.18); assert.match(budget(c.db, c.s).blocked!, /total budget/); assert.match(budgetAlert(c.db, c.s)!, /Free graphics/);
  c.s.images.model = 'some-expensive-model'; assert.match(budget(c.db, c.s).blocked!, /price .* not known/);
});

// ---- image service
const reply = (x: unknown, status = 200) => async () => new Response(JSON.stringify(x), {status});
test('gemini: sends the right request, reads the picture, counts the cost', async () => {
  process.env.GEMINI_API_KEY = 'test-key-1234567'; let sent: any, url = '', head: any;
  const r = await gemini.generate({model: 'gemini-3.1-flash-lite-image', prompt: 'x', aspect: '16:9'}, async (u, i) => { url = String(u); head = i!.headers; sent = JSON.parse(String(i!.body)); return new Response(JSON.stringify({candidates: [{content: {parts: [{thought: true, inlineData: {mimeType: 'image/png', data: 'AA=='}}, {inlineData: {mimeType: 'image/png', data: PIXEL.toString('base64')}}]}}], usageMetadata: {promptTokenCount: 100, candidatesTokenCount: 1120, thoughtsTokenCount: 200}})); });
  assert.ok(r.bytes.equals(PIXEL)); assert.ok(Math.abs(r.usd! - (100 * 0.25 + 1120 * 30 + 200 * 1.5) / 1e6) < 1e-9);
  assert.deepEqual(sent.generationConfig, {responseModalities: ['IMAGE'], imageConfig: {aspectRatio: '16:9', imageSize: '1K'}});
  assert.ok(!url.includes('test-key')); assert.equal(head['x-goog-api-key'], 'test-key-1234567');
});
test('gemini: refused requests are free, lost answers are not, keys stay out of messages', async () => {
  const ask = (f: any) => gemini.generate({model: 'm', prompt: 'x', aspect: '1:1'}, f);
  await assert.rejects(ask(reply({error: {message: 'bad key test-key-1234567'}}, 400)), (e: any) => e instanceof ImageError && !e.charged && !e.message.includes('test-key'));
  await assert.rejects(ask(async () => { throw new Error('net'); }), (e: any) => e.charged);
  await assert.rejects(ask(reply({candidates: [{finishReason: 'IMAGE_SAFETY'}]})), (e: any) => e.charged && /IMAGE_SAFETY/.test(e.message));
});
test('prompts forbid text and real people, and politics can never look like a photo', () => {
  assert.match(buildPrompt('An idea', 'tungsten'), /no text[\s\S]*No recognisable real person/i);
  assert.throws(() => buildPrompt('An idea', 'tungsten', {topic: 'politics'}), /clearly drawn/);
  assert.match(buildPrompt('An idea', 'print', {topic: 'politics'}), /risograph/);
});

// ---- pictures
test('graphics: text that does not fit is refused, the page loads nothing from outside', async () => {
  const f = join(MEDIA, '..', 'x.png');
  await screenshot(pageHtml({template: 'poster', data: {title: 'Short.'}, topic: 'ai', aspect: '4:5', handle: 'me'}), '4:5', f); assert.ok(existsSync(f));
  await assert.rejects(screenshot(pageHtml({template: 'stat', data: {title: 'T', big: 'far too long for one single line of a very big number indeed '.repeat(4)}, topic: 'ai', aspect: '4:5', handle: ''}), '4:5', f), /does not fit/);
  assert.ok(!pageHtml({template: 'poster', data: {title: '<img src=x onerror=1>'}, topic: 'ai', aspect: '4:5', handle: ''}).includes('<img src=x'));
});
test('an AI picture is labelled, and the free graphic steps in when it is rejected or the money is gone', async () => {
  const {c} = ctx(fake().api);
  const a = await makeVisual(make(c), {id: 1, topic: 'film'}, aiPicture, 0);
  assert.match(a.alt, /^AI-generated/); assert.equal(a.usedFallback, undefined); assert.ok(existsSync(join(MEDIA, a.file!)));
  const b = await makeVisual(make(c, {inspect: async () => ({ok: false, reason: 'six fingers'})}), {id: 2, topic: 'film'}, aiPicture, 0);
  assert.equal(b.usedFallback, true); assert.match(b.error!, /six fingers/); assert.equal(altOf(b), poster.alt);
  const d = await makeVisual(make(c), {id: 3, topic: 'film'}, aiPicture, 0);
  assert.equal(d.usedFallback, true); assert.match(d.error!, /limit of 2/);
  assert.equal(c.db.sql.prepare('SELECT count(*) n FROM spend').get()!.n, 2);
});
test('an AI picture waits for the budget of another day, but not when its post is nearly due', async () => {
  const {c} = ctx(fake().api); c.s.images.perDay = 0;
  addDrafts(c.db, c.s, [image({visuals: [aiPicture]}), image({texts: ['Another thought about lanterns and rivers in autumn.'], visuals: [aiPicture]})]);
  const [a, b] = c.db.posts();
  c.db.setPost(a.id, {dueAt: new Date(NOW.getTime() + 5 * 36e5).toISOString()}); c.db.setPost(b.id, {dueAt: new Date(NOW.getTime() + 90 * 36e5).toISOString()});
  const r = await prepareVisuals(make(c), NOW);
  assert.deepEqual([r.made, r.waiting], [1, 1]); assert.equal(c.db.getPost(a.id)!.visuals[0].usedFallback, true); assert.equal(c.db.getPost(b.id)!.visuals[0].file, undefined);
  // later the budget is back and there is time: the AI picture is made after all
  c.s.images.perDay = 5; c.db.setPost(a.id, {dueAt: new Date(NOW.getTime() + 80 * 36e5).toISOString()});
  await prepareVisuals(make(c), NOW); assert.equal(c.db.getPost(a.id)!.visuals[0].usedFallback, undefined);
});
test('photos: only free licences, and the credit is on record', async () => {
  const answer = (lic: string) => async (u: any) => (String(u).includes('commons.wikimedia') ? new Response(JSON.stringify({query: {pages: [{imageinfo: [{url: 'https://upload.wikimedia.org/a.jpg', extmetadata: {LicenseShortName: {value: lic}, Artist: {value: '<a href="x">Anna B.</a>'}}}]}]}})) : new Response(PIXEL, {headers: {'content-type': 'image/png'}})) as any;
  assert.equal((await commonsPhoto('A.jpg', answer('CC BY-SA 4.0'))).credit, 'Anna B., CC BY-SA 4.0, Wikimedia Commons');
  for (const l of ['CC BY-NC 2.0', 'CC BY-ND 4.0', 'Fair use', '']) await assert.rejects(commonsPhoto('A.jpg', answer(l)), /licence/);
});

// ---- rules
test('politics never publishes without the owner, and a failed fact check needs its own confirmation', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  addDrafts(c.db, c.s, [{topic: 'politics', format: 'short', texts: ['A calm sentence about how parliaments vote.'], verified: 'opinion'}, {topic: 'ai', format: 'short', texts: ['A strange claim about kettles that nobody confirmed.'], verified: 'unverified'}]);
  await actions.approve(c, {}); await run(c, {}, {visuals: make(c)});
  assert.equal(f.remote.length, 0);
  const [pol, wrong] = c.db.posts(); assert.deepEqual(pol.problems, [NEEDS_OK]);
  await assert.rejects(actions.acceptPost(c, {id: wrong.id}), /not confirmed/);
  await actions.acceptPost(c, {id: pol.id}); await run(c, {}, {visuals: make(c)});
  assert.deepEqual(f.remote.map((r) => r.text), [pol.texts[0]]);
  await actions.acceptPost(c, {id: wrong.id, checked: true}); assert.equal(c.db.getPost(wrong.id)!.status, 'planned');
});
test('changing a fact takes the post out of the calendar until it is checked again', async () => {
  const {f, api} = fake(); const {c} = ctx(api);
  addDrafts(c.db, c.s, [{topic: 'ai', format: 'fact', texts: ['The bridge is 300 metres long.'], verified: 'confirmed', sources: [{url: 'https://a.example', claim: 'length'}]}]);
  await actions.approve(c, {}); await run(c, {}); assert.equal(f.remote.length, 1);
  const id = c.db.posts()[0].id;
  await actions.editPost(c, {id, texts: ['The bridge is 900 metres long.']});
  assert.equal(f.remote.length, 0); assert.equal(c.db.getPost(id)!.status, 'review'); await run(c, {}); assert.equal(f.remote.length, 0);
  assert.deepEqual(await recheck(c.db, c.s, undefined, async () => '[{"index":0,"verdict":"wrong","reason":"it is 300"}]'), {passed: 0, failed: 1});
  assert.equal(c.db.getPost(id)!.status, 'review');
  await recheck(c.db, c.s, [id], async () => '[{"index":0,"verdict":"confirmed"}]'); assert.equal(c.db.getPost(id)!.status, 'planned');
});
test('pictures reach Buffer with description and AI label, and are uploaded again after an emergency stop', async () => {
  const {f, api} = fake(); const {c} = ctx(api); const seen: any[] = [];
  f.onCreate = (p) => seen.push(p);
  addDrafts(c.db, c.s, [image({visuals: [aiPicture]}), image({texts: ['A quiet remark about drawers.'], visuals: [picture]})]);
  await actions.approve(c, {}); await run(c, {}, {visuals: make(c)});
  assert.equal(seen.length, 2); assert.equal(f.log.filter((l) => l.startsWith('upload')).length, 2);
  const ai = seen.find((p) => p.media[0].alt.startsWith('AI-generated')), plain = seen.find((p) => p !== ai);
  assert.equal(ai.aiLabel, true); assert.equal(plain.aiLabel, false);
  await actions.stop(c, {}); assert.ok(c.db.posts().every((p) => !p.visuals[0].assetId));
  await actions.resume(c, {}); await run(c, {}, {visuals: make(c)});
  assert.equal(f.log.filter((l) => l.startsWith('upload')).length, 4);
});
test('the daily mix: three texts, two graphics, one AI picture, one analysis', () => {
  const {c} = ctx(fake().api);
  const palette: Visual = {kind: 'graphic', template: 'palette', aspect: '16:9', alt: 'x', data: {title: 'T', colors: [1, 2, 3].map((i) => ({hex: '#11223' + i, name: 'n', use: 'u'}))}};
  const kinds = [undefined, undefined, undefined, undefined, undefined, undefined, [picture], [picture], [picture], [picture], [aiPicture], [aiPicture], [palette], [palette]] as (Visual[] | undefined)[];
  const r = addDrafts(c.db, c.s, drafts(14).map((d, i) => ({...d, format: kinds[i] ? 'image' : 'short', visuals: kinds[i]})));
  assert.equal(r.added, 14, r.refused.join()); fillCalendar(c.db, c.s, NOW);
  for (const day of new Set(c.db.posts().map((p) => berlinDate(new Date(p.dueAt!))))) {
    const n = Object.groupBy(c.db.posts().filter((p) => berlinDate(new Date(p.dueAt!)) === day).map(roleOf), (x) => x);
    assert.deepEqual([n.text?.length, n.graphic?.length, n.cinematic?.length, n.analysis?.length], [3, 2, 1, 1], day);
  }
});
test('an old database is copied and brought up to date without losing anything', () => {
  const dir = mkdtempSync(join(tmpdir(), 'xb-')), file = join(dir, 'x.db');
  const old = new DatabaseSync(file);
  old.exec(`CREATE TABLE posts (id INTEGER PRIMARY KEY, topic TEXT NOT NULL, format TEXT NOT NULL, texts TEXT NOT NULL, hook TEXT, sources TEXT NOT NULL DEFAULT '[]', card TEXT, personal INTEGER NOT NULL DEFAULT 0, validUntil TEXT, day TEXT, slot TEXT, experiment TEXT, variant TEXT, verified TEXT, note TEXT, fingerprint TEXT NOT NULL UNIQUE, status TEXT NOT NULL, dueAt TEXT, bufferId TEXT UNIQUE, assetId TEXT, channelId TEXT, link TEXT, error TEXT, attempts INTEGER NOT NULL DEFAULT 0, sentAt TEXT, metrics TEXT, metricsAt TEXT, problems TEXT NOT NULL DEFAULT '[]', createdAt TEXT NOT NULL);
INSERT INTO posts (id, topic, format, texts, card, fingerprint, status, createdAt) VALUES (7, 'tools', 'image', '["hello"]', '{"kind":"idea","title":"T","alt":"A"}', 'hello', 'published', 'x');`);
  old.close();
  const db = new Db(file), p = db.getPost(7)!;
  assert.equal(p.topic, 'ai'); assert.deepEqual(p.visuals[0], {kind: 'graphic', template: 'idea', aspect: '16:9', data: {title: 'T'}, alt: 'A'}); assert.equal(p.status, 'published');
  assert.ok(existsSync(join(dir, 'backups'))); db.close(); new Db(file).close();
});
test('moving to another computer keeps posts and paid pictures', async () => {
  const a = mkdtempSync(join(tmpdir(), 'xb-')), b = mkdtempSync(join(tmpdir(), 'xb-'));
  const one = new Db(join(a, 'x.db')); one.addPost({...image({visuals: [{...aiPicture, file: 'ai-9.png'}]}), status: 'planned'});
  mkdirSync(join(a, 'media')); writeFileSync(join(a, 'media', 'ai-9.png'), PIXEL); writeFileSync(join(a, 'media', 'post-1.png'), PIXEL);
  one.export(join(a, 'e.json')); one.close();
  const two = new Db(join(b, 'x.db')); two.import(join(a, 'e.json'));
  assert.equal(two.posts().length, 1); assert.ok(existsSync(join(b, 'media', 'ai-9.png'))); assert.ok(!existsSync(join(b, 'media', 'post-1.png'))); two.close();
});
test('settings from the dashboard are checked', async () => {
  const {c} = ctx(fake().api);
  await assert.rejects(actions.settings(c, {model: 'unknown'}), /no known price/);
  await assert.rejects(actions.settings(c, {perDay: 99}), /between/);
  await assert.rejects(actions.settings(c, {shares: {ai: 50, film: 20, news: 5, sport: 5, politics: 20, germany: 20, growth: 5, facts: 5}}), /add up to 100/);
});
