import {spawn} from 'node:child_process';
import {readFileSync, writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {actions} from './actions.ts';
import {bufferFromEnv, BufferError, type BufferApi} from './buffer.ts';
import {loadEnv, loadSettings, redact} from './config.ts';
import {serve, snapshot} from './dashboard.ts';
import {Db, type Draft} from './db.ts';
import {connect, mode, run, withLock, type Ctx} from './engine.ts';
import {quoteLink, replyLink} from './xapi.ts';
import {batch, engageRun} from './engage.ts';
import {notifier} from './notify.ts';
import {addDrafts, fillCalendar, missing} from './plan.ts';
import {research} from './news.ts';
import {addFree, commentNews, commentVideo, discoverVideos, discoverViral, studioRun} from './studio.ts';
import {makeReports} from './report.ts';
import {closeBrowser} from './render.ts';
import {prepareVisuals} from './visuals.ts';
import {provider} from './images/provider.ts';
import {budget, PRICES} from './images/budget.ts';
import {berlinDate, berlinTime} from './time.ts';
import {recheck, writeMore} from './writer.ts';

const HELP = `npm run xb -- <command>

  status              short overview
  channels            what is connected in Buffer (sends nothing)
  run --dry-run       shows what would be sent, sends nothing
  run                 full daily run        run --light   without writing new posts
  approve             allows publishing on the connected X account
  pause | resume      stop and restart sending to Buffer
  stop                emergency stop: also takes waiting posts back from Buffer
  dashboard           control page at http://localhost:4850
  add <file.json>     adds posts from a file        write   lets Claude write what is missing
  recheck [ids]       checks facts again      pictures   draws what is missing (--free: never spends money)
  images              image model, budget and spending (asks Gemini, free)
  backup              saves a copy of the database in data/backups
  news                researches events and videos, drafts at most two commentaries for your choice
  viral               looks for viral posts to quote
  videos              looks for new videos     free commons|nasa <words>   finds free footage
  comment-video <id> | comment-event <id>   writes three versions of a commentary
  batch               fresh posts of all kinds with an opinion and links (sends nothing)
  engage              finds posts, drafts comments and answers (sends nothing)
  report              makes the weekly and monthly reports that are due
  snapshot <file>     saves the dashboard as one read-only file
  export <file> | import <file>   moves everything to another computer
  notify-test         sends you a test message`;

loadEnv();
const [cmd, ...rest] = process.argv.slice(2);
const flag = (f: string) => rest.includes(f);
const db = new Db();
const s = loadSettings();
const say = (l: string) => { const t = redact(l); console.log(t); if (cmd === 'run' && !flag('--dry-run')) db.log('info', t); };
// the key is only asked for when Buffer is really needed
let real: BufferApi | undefined;
const buffer = new Proxy({} as BufferApi, {get: (_, k) => (...a: unknown[]) => ((real ??= bufferFromEnv()) as any)[k](...a)});
const c: Ctx = {db, s, buffer, notify: notifier(db), say};
const file = () => { const f = rest.find((x) => !x.startsWith('--')); if (!f) throw new Error('Which file? Write its name behind the command.'); return resolve(process.env.INIT_CWD ?? '.', f); };

async function main() {
  switch (cmd) {
    case 'status': {
      const n = (w: string) => db.posts(w).length;
      say(`Mode: ${{on: 'running', paused: 'paused', stopped: 'EMERGENCY STOP', waiting: 'waiting for your approval'}[mode(db)]}   Last run: ${db.get('lastRun') ?? 'never'}`);
      say(`In Buffer: ${n("status = 'scheduled'")}   Planned: ${n("status = 'planned'")}   For review: ${n("status = 'review'")}   Published: ${n("status = 'published'")}   Failed: ${n("status = 'failed'")}   Missing for ${s.queueDays} days: ${missing(db, s)}`);
      for (const p of db.posts("status IN ('planned','scheduled') AND dueAt IS NOT NULL").slice(0, 12)) say(`  ${berlinDate(new Date(p.dueAt!))} ${berlinTime(new Date(p.dueAt!))}  ${p.status === 'scheduled' ? 'Buffer ' : 'planned'}  [${p.format}] ${p.texts[0].replace(/\s+/g, ' ').slice(0, 80)}`);
      return;
    }
    case 'channels': {
      const {account, channel} = await connect({...c, notify: async () => {}});
      say(`Buffer plan: ${account.channelCount} of ${account.channelLimit} channels used, ${account.scheduledLimit} waiting posts and ${account.threadLimit} waiting thread(s) per channel`);
      say(`X: ${account.x.length ? account.x.map((x) => `@${x.name} (${x.problem ?? 'connected'})`).join(', ') : 'NOT CONNECTED'}${channel ? `   used by x-brand: @${channel.name}` : ''}`);
      say(`Never touched by x-brand: ${account.others.join(', ') || 'none'}`);
      return;
    }
    case 'run': {
      const [dry, light] = [flag('--dry-run'), flag('--light')];
      const done = await withLock(async () => { await run(c, {dry, light}, {recheck: async () => { const r = await recheck(db, s); if (r.passed + r.failed) say(`${r.passed} posts passed the fact check, ${r.failed} did not`); }, news: async () => { await research(db, s, say); await studioRun(db, s, say); }, write: () => writeMore(db, s, say), engage: (ch) => engageRun(c, ch, light), report: async () => { for (const r of makeReports(db, s)) await c.notify(r, 'It is in the dashboard under Results.'); }}); return true; });
      if (!done) say('Another run is still working. Nothing done.');
      return;
    }
    case 'approve': case 'pause': case 'resume': case 'stop': return say(await actions[cmd](c, {}));
    case 'recheck': {
      const ids = rest.map(Number).filter(Boolean);
      const r = await recheck(db, s, ids.length ? ids : undefined); fillCalendar(db, s);
      say(`${r.passed} passed, ${r.failed} did not`);
      return;
    }
    case 'pictures': { const r = await prepareVisuals({db, s, handle: db.get('channelName') ?? s.handle, paid: !flag('--free'), say}, new Date(), 9, flag('--free') ? -1 : 30); say(`${r.made} made, ${r.waiting} wait, ${r.failed} failed`); return; }
    case 'images': {
      const b = budget(db, s), p = PRICES[s.images.model];
      say(`Model: ${s.images.model}   Offered to your key: ${await provider(s.images.provider).available(s.images.model) ? 'yes' : 'NO'}   About $${p ? ((p.imageTokens * p.imagePerM) / 1e6).toFixed(4) : '?'} a picture`);
      say(`Estimated spending: today €${b.today.toFixed(3)} (${b.requestsToday} of ${s.images.perDay}), month €${b.month.toFixed(3)} of €${s.images.monthBudget}, total €${b.total.toFixed(3)} of €${s.images.totalBudget}${b.blocked ? `   Paused: ${b.blocked}` : ''}`);
      say('These are estimates. Your real balance is in Google AI Studio.');
      return;
    }
    case 'backup': { say(db.backup('by-hand')); return; }
    case 'write': { const topic = rest[rest.indexOf('--topic') + 1]; await writeMore(db, s, say, undefined, flag('--topic') ? topic : undefined); say(`${fillCalendar(db, s)} posts got a time`); return; }
    case 'add': {
      const r = addDrafts(db, s, JSON.parse(readFileSync(file(), 'utf8')) as Draft[]);
      say(`${r.added} good, ${r.review} for review, ${r.refused.length} refused`); r.refused.forEach((x) => say(`  ${x}`));
      for (const p of db.posts("status = 'review'")) say(`  review ${p.id}: ${p.problems.join(', ')} | ${p.texts[0].slice(0, 60)}`);
      say(`${fillCalendar(db, s)} posts got a time`);
      return;
    }
    case 'news': { await withLock(async () => { await research(db, s, say).catch((e) => say(e.message)); await studioRun(db, s, say); return true; }) ?? say('Another run is still working.'); return; }
    case 'comment-event': case 'comment-video': { const r = cmd === 'comment-event' ? await commentNews(db, s, Number(rest[0])) : await commentVideo(db, s, Number(rest[0]), {say}); say(r.postId ? `commentary ${r.postId} waits for your choice` : `no commentary: ${r.note}`); return; }
    case 'videos': { say(`${await discoverVideos(db, s, say)} new videos`); return; }
    case 'viral': { say(`${await discoverViral(db, s, {kinds: rest.length ? rest : undefined})} viral posts found`); return; }
    case 'free': { const ids = await addFree(db, rest[0], rest.slice(1).join(' '), {category: rest[0] === 'nasa' ? 'technology' : 'film'}); say(ids.length ? `added: ${ids.join(', ')}` : 'nothing free found'); return; }
    case 'batch': {
      for (const e of await batch(db, s, s.handle, say)) say(`\n#${e.id} @${e.author}, ${((Date.now() - Date.parse(e.publishedAt!)) / 36e5).toFixed(1)} hours old, ${e.reason}\nPOST: ${e.text.replace(/\s+/g, ' ').slice(0, 400)}\nTEXT: ${e.suggestion}\nREPLY: ${replyLink(e.remoteId, e.suggestion)}\nQUOTE: ${quoteLink(e.url!, e.suggestion)}`);
      return;
    }
    case 'engage': { const {channel} = await connect({...c, notify: async () => {}}); await engageRun(c, channel, flag('--light')); return; }
    case 'report': { const r = makeReports(db, s); say(r.length ? r.join(', ') : 'No report is due.'); return; }
    case 'snapshot': { writeFileSync(file(), await snapshot(c)); say('saved'); return; }
    case 'export': { db.export(file()); say('Saved. This file is private, do not put it on GitHub.'); return; }
    case 'import': { db.import(file()); say(`${db.posts().length} posts taken over`); return; }
    case 'notify-test': { await c.notify('x-brand test', 'Messages work.'); say('sent'); return; }
    case 'dashboard': {
      const server = serve(c, s.dashboardPort);
      await new Promise<void>((ok, bad) => { server.on('listening', ok); server.on('error', (e: NodeJS.ErrnoException) => bad(e.code === 'EADDRINUSE' ? new Error('The dashboard is already open.') : e)); });
      const url = `http://localhost:${s.dashboardPort}`;
      console.log(`Dashboard: ${url}   (Ctrl+C closes it)`);
      if (process.platform === 'win32' && !flag('--no-open')) spawn('cmd', ['/c', 'start', '', url], {stdio: 'ignore'});
      return new Promise<void>(() => {});
    }
    default: console.log(HELP); if (cmd) process.exitCode = 1;
  }
}
main().catch((e) => {
  console.error(redact((e as Error).message));
  db.log('error', `${cmd}: ${(e as Error).message}`);
  process.exitCode = e instanceof BufferError && e.kind === 'auth' ? 2 : 1;
}).finally(async () => { await closeBrowser(); if (cmd !== 'dashboard') db.close(); });
