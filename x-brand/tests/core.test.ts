import './helpers.ts';
import assert from 'node:assert/strict';
import test from 'node:test';
import {ctx, drafts, fake, NOW} from './helpers.ts';
const {xLength, similarity, styleProblems, replyProblems, TOO_SIMILAR} = await import('../src/text.ts');
const {berlin, berlinDate, berlinTime, addDays} = await import('../src/time.ts');
const {addDrafts, draftProblems, fillCalendar, missing} = await import('../src/plan.ts');
const {slotsFor, luck, judgeExperiments} = await import('../src/learn.ts');
const {redact} = await import('../src/config.ts');
const {timeOfId, replyLink} = await import('../src/xapi.ts');
const {buildReport, makeReports} = await import('../src/report.ts');

test('length is counted as X does it', () => {
  assert.equal(xLength('hello'), 5);
  assert.equal(xLength('see https://example.com/a/very/long/path/that/goes/on'), 27);
  assert.equal(xLength('👨‍👩‍👧 ok'), 5);
  assert.equal(xLength('€ “ü” …'), 9); // € and … count 2
});
test('German time, summer and winter', () => {
  assert.equal(berlin('2026-12-27', '07:40').toISOString(), '2026-12-27T06:40:00.000Z');
  assert.equal(berlin('2026-07-01', '07:40').toISOString(), '2026-07-01T05:40:00.000Z');
  assert.equal(berlinTime(berlin('2027-03-28', '12:00')), '12:00');
  assert.equal(addDays('2026-12-31', 1), '2027-01-01');
});
test('near copies are found, different thoughts are not', () => {
  const a = 'An automation you check every hour is a second job with extra steps.';
  assert.ok(similarity(a, 'An automation that you check every hour is just a second job with extra steps') >= TOO_SIMILAR);
  assert.ok(similarity(a, 'Before you automate a task, do it by hand three times and write down every step.') < 0.2);
});
test('style: clichés, invented experiences, bait and mentions are caught', () => {
  assert.ok(styleProblems('This tool is a game changer.').length);
  assert.ok(styleProblems('I moved to Berlin last year and learned this.').some((p) => p.includes('personal')));
  assert.equal(styleProblems('I moved to Berlin last year.', {personalOk: true}).length, 0);
  assert.ok(styleProblems('Hello @someone').length);
  assert.ok(styleProblems('RT if you agree').length);
  assert.equal(styleProblems("I think trains are better than planes for short trips.").length, 0);
});
test('generic replies are refused, specific ones pass', () => {
  const post = 'Agents need reliable tool orchestration before production.';
  assert.ok(replyProblems('Great post!', post).length);
  assert.ok(replyProblems('Amazing insight about agents, thanks for sharing this with everyone', post).length);
  assert.ok(replyProblems('Bananas are yellow because of carotenoid pigments that show after chlorophyll fades', post).length);
  assert.deepEqual(replyProblems('On tool orchestration: how do you handle a timeout when the call may already have gone through?', post), []);
});
test('facts need sources and confirmation', () => {
  const {c} = ctx(fake().api);
  const d = {topic: 'ai', format: 'fact' as const, texts: ['About 45% of all things are blue, says somebody.']};
  assert.ok(draftProblems(c.db, c.s, {...d, verified: 'unverified'}).some((p) => p.includes('not confirmed')));
  assert.ok(draftProblems(c.db, c.s, {...d, verified: 'confirmed'}).some((p) => p.includes('no source')));
  assert.ok(draftProblems(c.db, c.s, {...d, verified: 'opinion'}).some((p) => p.includes('no source')));
  assert.deepEqual(draftProblems(c.db, c.s, {...d, verified: 'confirmed', sources: [{url: 'https://a.example/x', claim: 'x'}]}), []);
});
test('calendar: right number per day, gaps, one thread a day, fixed days, no double times', () => {
  const {c} = ctx(fake().api);
  const day3 = addDays(berlinDate(NOW), 3);
  const r = addDrafts(c.db, c.s, [...drafts(40), {topic: 'ai', format: 'thread', texts: ['Alpha thread about owls and moonlight', 'Second part here', 'Third part here'], verified: 'opinion', day: day3}, {topic: 'film', format: 'thread', texts: ['Beta thread about teapots and gravity', 'Another part two', 'Another part three'], verified: 'opinion', day: day3}]);
  assert.equal(r.refused.length + r.review, 0, r.refused.join());
  fillCalendar(c.db, c.s, NOW);
  const p = c.db.posts('dueAt IS NOT NULL');
  const per = Map.groupBy(p, (x) => berlinDate(new Date(x.dueAt!)));
  for (const [, v] of per) assert.ok(v.length <= c.s.postsPerDay.target);
  assert.equal(per.get(berlinDate(NOW))!.length, c.s.postsPerDay.target);
  const t = p.map((x) => Date.parse(x.dueAt!)).sort((a, b) => a - b);
  for (let i = 1; i < t.length; i++) assert.ok(t[i] - t[i - 1] > 45 * 60000);
  assert.equal(per.get(day3)!.filter((x) => x.format === 'thread').length, 1);
  const before = JSON.stringify(c.db.posts().map((x) => x.dueAt));
  fillCalendar(c.db, c.s, NOW);
  assert.equal(JSON.stringify(c.db.posts().map((x) => x.dueAt)), before, 'a second run must not move anything');
  assert.ok(missing(c.db, c.s, NOW) <= 12);
});
test('missed posts get a new time, outdated ones are dropped', () => {
  const {c} = ctx(fake().api);
  addDrafts(c.db, c.s, [drafts(1)[0], {...drafts(2)[1], validUntil: addDays(berlinDate(NOW), -1)}]);
  const [a, b] = c.db.posts();
  c.db.setPost(a.id, {dueAt: new Date(NOW.getTime() - 36e5).toISOString()});
  fillCalendar(c.db, c.s, NOW);
  assert.ok(Date.parse(c.db.getPost(a.id)!.dueAt!) > NOW.getTime());
  assert.equal(c.db.getPost(b.id)!.status, 'expired');
});
test('the same text cannot get in twice', () => {
  const {c} = ctx(fake().api);
  assert.equal(addDrafts(c.db, c.s, [drafts(1)[0], drafts(1)[0]]).refused.length, 1);
});
function results(c: any, list: {time: string; likes: number; variant?: string}[]) {
  list.forEach((x, i) => {
    const id = c.db.addPost({...drafts(1)[0], texts: [`result ${i} ${x.time} ${Math.random()}`], status: 'published', experiment: x.variant && 'e', variant: x.variant});
    const at = berlin(addDays('2026-11-01', i % 28), x.time);
    c.db.setPost(id, {sentAt: at.toISOString(), metrics: {impressions: 100, reactions: x.likes}, metricsAt: new Date(at.getTime() + 72 * 36e5).toISOString()});
  });
}
test('posting times only change with enough results, and better times win', () => {
  const {c} = ctx(fake().api);
  results(c, [{time: '18:50', likes: 50}]);
  assert.deepEqual(slotsFor(c.db, c.s), c.s.slots);
  for (const t of c.s.slots) results(c, Array.from({length: 9}, () => ({time: t, likes: t === '18:50' ? 40 : t === '07:40' ? 0 : 5})));
  const s = slotsFor(c.db, c.s);
  assert.equal(s.length, c.s.slots.length); assert.ok(s.includes('18:50')); assert.ok(!s.includes('07:40'), s.join());
});
test('experiments: no winner by luck, a clear winner is named', () => {
  assert.ok(luck([1, 2, 3, 4, 5, 6], [2, 1, 4, 3, 6, 5]) > 0.5);
  const {c} = ctx(fake().api);
  c.db.sql.prepare('INSERT INTO experiments VALUES (?,?,?,?,NULL,NULL)').run('e', 'A or B?', '["A","B"]', 'x');
  results(c, Array.from({length: 24}, (_, i) => ({time: '12:45', likes: i % 2 ? 60 + i : i % 5, variant: i % 2 ? 'A' : 'B'})));
  assert.match(judgeExperiments(c.db)[0].result!, /"A" works better/);
});
test('reports never invent numbers', () => {
  const {c} = ctx(fake().api);
  assert.deepEqual(makeReports(c.db, c.s), []);
  assert.match(buildReport(c.db, c.s, '2026-11-01', '2026-11-07', 'x'), /Impressions: not available[\s\S]*Followers: not available/);
});
test('keys never appear in texts', () => {
  process.env.BUFFER_API_KEY = 'secret-key-123456';
  assert.equal(redact('Bearer abc.def and secret-key-123456').includes('secret-key'), false);
  delete process.env.BUFFER_API_KEY;
});
test('post IDs carry their date, reply links are the official ones', () => {
  assert.equal(timeOfId('1212092628029698048').getUTCFullYear(), 2019);
  assert.equal(replyLink('12', 'a & b?'), 'https://x.com/intent/post?in_reply_to=12&text=a+%26+b%3F');
});
