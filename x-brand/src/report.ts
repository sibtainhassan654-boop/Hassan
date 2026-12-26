import type {Settings} from './config.ts';
import type {Db, Post} from './db.ts';
import {engagementOf, groups, judgeExperiments, measured, score, slotsFor} from './learn.ts';
import {addDays, berlin, berlinDate, weekday} from './time.ts';

/** Only measured numbers. What is not known is called "not available". */
export function buildReport(db: Db, s: Settings, from: string, to: string, title: string): string {
  const inRange = (iso: string | null) => !!iso && berlinDate(new Date(iso)) >= from && berlinDate(new Date(iso)) <= to;
  const posts = db.posts("status = 'published'").filter((p) => inRange(p.sentAt));
  const withNumbers = posts.filter((p) => p.metrics);
  const failed = db.posts("status = 'failed'").filter((p) => inRange(p.dueAt)).length;
  const sum = (k: string) => (withNumbers.some((p) => p.metrics![k] !== undefined) ? withNumbers.reduce((a, p) => a + (p.metrics![k] ?? 0), 0).toLocaleString('en-GB') : 'not available');
  const f = db.sql.prepare('SELECT * FROM followers WHERE date <= ? ORDER BY date DESC').all(to) as {date: string; count: number}[];
  const start = f.find((x) => x.date <= from) ?? f.at(-1);
  const e = db.engagements().filter((x) => inRange(x.createdAt));
  const table = (g: ReturnType<typeof groups>) => (g.length ? ['| | Posts | Score |', '|---|---|---|', ...g.map((x) => `| ${s.topics[x.name]?.name ?? x.name} | ${x.n} | ${x.adjusted.toFixed(2)} |`)].join('\n') : 'Not enough results yet.');
  const all = measured(db);
  const best = posts.filter((p): p is Post => score(p) !== null).sort((a, b) => score(b)! - score(a)!).slice(0, 3);
  const g = groups(all, (p) => p.topic).filter((x) => x.n >= 5);
  const next: string[] = [];
  if (all.length < 20) next.push(`Only ${all.length} posts have results after 48 hours. Keep the mix as it is until there are at least 20.`);
  else {
    if (g.length > 1) next.push(`Strongest topic so far: ${s.topics[g[0].name]?.name ?? g[0].name}. Weakest: ${s.topics[g.at(-1)!.name]?.name ?? g.at(-1)!.name}. The writer sees these numbers.`);
    next.push(`Posting times for the coming days: ${slotsFor(db, s).join(', ')}.`);
  }
  if (failed) next.push(`${failed} posts failed. See the log in the dashboard.`);
  return [`# ${title}`, `${from} to ${to}`, '', `- Posts published: ${posts.length} (${posts.filter((p) => p.format === 'thread').length} threads, ${posts.filter((p) => p.card).length} with image)`,
    `- Impressions: ${sum('impressions')}`, `- Likes: ${sum('reactions')}`, `- Replies received: ${sum('comments')}`, `- Reposts: ${sum('reposts')}`,
    `- Followers: ${f[0] ? `${f[0].count.toLocaleString('en-GB')}${start && start.date !== f[0].date ? ` (${f[0].count - start.count >= 0 ? '+' : ''}${f[0].count - start.count} since ${start.date})` : ''}` : 'not available'}`,
    `- Replies approved by you: ${e.filter((x) => ['approved', 'sent'].includes(x.status)).length} of ${e.filter((x) => x.suggestion).length} suggested`, '',
    '## Best posts', ...(best.length ? best.map((p) => `- ${p.texts[0].replace(/\s+/g, ' ').slice(0, 140)} (${p.metrics!.impressions ?? 0} impressions, ${engagementOf(p.metrics!)} engagement points)`) : ['Not enough results yet.']), '',
    '## Topics, all time', table(groups(all, (p) => p.topic)), '', '## Formats, all time', table(groups(all, (p) => p.format)), '', '## Hooks, all time', table(groups(all, (p) => p.hook)), '',
    '## Experiments', ...(judgeExperiments(db).map((x) => `- ${x.question} ${x.result ?? `Still running (${Object.entries(x.counts).map(([k, n]) => `${k}: ${n}`).join(', ')} results).`}`)), '',
    '## Next', ...next.map((x) => `- ${x}`)].join('\n');
}
export function makeReports(db: Db, s: Settings, now = new Date()): string[] {
  const today = berlinDate(now);
  const first = (db.sql.prepare("SELECT min(sentAt) d FROM posts WHERE status = 'published'").get() as {d: string | null}).d;
  if (!first) return [];
  const made: string[] = [];
  const add = (id: string, kind: string, from: string, to: string, title: string) => {
    if (berlinDate(new Date(first)) > to || db.sql.prepare('SELECT 1 FROM reports WHERE id = ?').get(id)) return;
    db.sql.prepare('INSERT INTO reports VALUES (?, ?, ?, ?)').run(id, kind, new Date().toISOString(), buildReport(db, s, from, to, title));
    made.push(title);
  };
  const sunday = addDays(today, -(weekday(today) || 7));
  add(`week-${sunday}`, 'week', addDays(sunday, -6), sunday, 'Weekly report');
  const lastOfMonth = addDays(`${today.slice(0, 7)}-01`, -1);
  add(`month-${lastOfMonth.slice(0, 7)}`, 'month', `${lastOfMonth.slice(0, 7)}-01`, lastOfMonth, 'Monthly report');
  return made;
}
