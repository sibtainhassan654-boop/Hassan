#!/usr/bin/env tsx
// npm run auto -- <command>     (npm run auto -- help)
import {Command} from 'commander';
import {appendFileSync} from 'node:fs';
import {join} from 'node:path';
import '../lib/http'; // proxy settings, when this computer uses a proxy
import {bufferFromEnv} from './buffer';
import {loadConfig, loadEnv, redact} from './config';
import {knownTexts, prepare, readyEpisodes} from './content';
import {serve, startRun, view} from './dashboard';
import {dryPublisher, dryStore} from './dry';
import {platforms, run, type Deps} from './engine';
import {notifier} from './notify';
import {produceNext} from './produce';
import {addEvent, Store} from './store';

loadEnv();
const cfg = loadConfig();
const store = new Store();
const log = (s: string) => {
  const line = redact(s);
  console.log(line);
  appendFileSync(join(store.dir, 'automation.log'), `${new Date().toISOString()} ${line}\n`);
};
const notify = notifier(store.dir);
const deps0 = (): Omit<Deps, 'publisher'> => ({cfg, store, ready: () => readyEpisodes(), known: () => knownTexts(), prepare: (e, p) => prepare(e, p, log), notify, log, now: () => new Date()});
const deps = (): Deps => ({...deps0(), publisher: bufferFromEnv()});
const locked = async (f: () => Promise<void> | void) => {
  const open = store.lock();
  if (!open) return log('Another run is active. Nothing to do.');
  process.once('exit', open); // also after an error
  try { await f(); } finally { open(); }
};

const cli = new Command().name('npm run auto --').description('Stationwalk: fills the Buffer queue and watches it');

cli.command('run').description('one full run: check, plan, send, and make a new episode when the stock is low')
  .option('--dry-run', 'show everything, change and send nothing')
  .option('--no-produce', 'do not render new episodes')
  .action((o) => locked(async () => {
    if (o.dryRun) {
      let real = null;
      try { real = bufferFromEnv(); } catch { log('No BUFFER_API_KEY: the dry run uses demo accounts.'); }
      const p = dryPublisher(real, log);
      await run({...deps0(), publisher: p, store: dryStore(store, true), notify: async () => {}});
      return log(`Dry run finished: ${p.created.length} posts would be sent. Nothing was changed.`);
    }
    const s = await run(deps());
    if (!o.produce || !cfg.producer.enabled || store.flag('paused')) return;
    const stock = () => readyEpisodes().filter((e) => !s.posts.some((p) => p.episode === e && p.status !== 'cancelled')).length;
    if (stock() >= cfg.producer.targetStockDays) return;
    const note = (level: 'info' | 'warn' | 'error', text: string, id: string) => {
      const now = store.load();
      const fresh = addEvent(now, {level, text, id});
      store.save(now);
      log(text);
      return fresh && level !== 'info' ? notify('Stationwalk: new episode', text) : undefined;
    };
    try {
      const r = await produceNext(cfg, log);
      if (r.done) await note('info', `New episode finished: ${r.done}`, `made-${r.done}`);
      if (r.todo) await note('warn', r.todo, 'produce-todo');
    } catch (e) {
      await note('error', `The next episode was not made: ${e instanceof Error ? e.message.slice(0, 400) : e}`, 'produce-failed');
    }
  }));

cli.command('channels').description('show the accounts connected to Buffer').action(async () => {
  const c = await bufferFromEnv().channels();
  for (const x of c.channels) log(`${x.platform.padEnd(10)} ${x.name}  ${x.connected && !x.problem ? 'connected' : `PROBLEM: ${x.problem ?? 'reconnect it in Buffer'}`}`);
  for (const p of platforms(cfg)) if (!c.channels.some((x) => x.platform === p)) log(`${p.padEnd(10)} NOT FOUND`);
});

cli.command('self-test').description('private test: upload one real video, make a draft per platform, delete the drafts').action(() => locked(async () => {
  const pub = bufferFromEnv();
  const {channels} = await pub.channels();
  const episode = readyEpisodes().at(-1);
  if (!episode) throw new Error('No finished episode to test with.');
  for (const channel of channels) {
    const c = await prepare(episode, channel.platform, log);
    const uploadId = await pub.upload(c.file);
    log(`${channel.platform}: uploaded ${c.file}`);
    log(`${channel.platform}: draft made and deleted (${await pub.selfTest!({...c, channel, uploadId, dueAt: new Date(Date.now() + 9 * 864e5).toISOString()})})`);
  }
  log('Self-test passed. Nothing was published.');
}));

cli.command('status').description('short overview').action(() => {
  const v = view(store, cfg);
  log(`${v.paused ? 'PAUSED' : v.approvals.daily ? 'DAILY PUBLISHING ON' : v.approvals.test ? 'TEST MODE' : 'NOT APPROVED, nothing is sent'} · ${v.stock} finished videos not used yet`);
  for (const p of [...v.posts].filter((x) => x.status !== 'cancelled').sort((a, b) => a.dueAt.localeCompare(b.dueAt))) log(`${p.date} ${p.time}  ${p.platform.padEnd(10)} ${p.status.padEnd(10)} ${p.place}${p.error ? `  (${p.error})` : ''}`);
});

cli.command('approve <what>').description('test = allow one public test post per platform; daily = publish every day').action((what: string) => locked(() => {
  const s = store.load();
  if (what === 'test') s.approvals.test ??= new Date().toISOString();
  else if (what === 'daily') {
    const open = platforms(cfg).filter((p) => !s.posts.some((x) => x.platform === p && x.status === 'published' && !x.external));
    if (open.length) throw new Error(`Not yet: the test post is not online on ${open.join(', ')}.`);
    s.approvals.daily ??= new Date().toISOString();
  } else throw new Error('Use: approve test, or: approve daily');
  addEvent(s, {level: 'info', text: `Approved: ${what}`});
  store.save(s);
  log(`Approved: ${what}. It starts with the next run (npm run auto -- run).`);
}));

cli.command('pause').description('stop publishing and take waiting posts back from Buffer').action(async () => {
  store.setFlag('paused', true);
  await locked(async () => void (await run(deps())));
});
cli.command('resume').description('publish again').action(() => { store.setFlag('paused', false); log('Publishing resumes with the next run.'); });

cli.command('retry <key>').description('send a failed post again, for example: retry bremen:tiktok').action((key: string) => locked(() => {
  const s = store.load();
  const p = s.posts.find((x) => x.key === key && x.status === 'failed');
  if (!p) throw new Error(`No failed post ${key}. See: npm run auto -- status`);
  // removed from the plan, so the next run gives it a free day; the check against Buffer stays
  s.posts = s.posts.filter((x) => x !== p);
  store.save(s);
  log(`${key} gets a new day with the next run.`);
}));

cli.command('dashboard').description('open the control page').action(() => {
  serve(store, cfg, startRun).on('listening', () => console.log(`Dashboard: http://localhost:${cfg.dashboardPort}  (stop with Ctrl+C)`))
    .on('error', (e: NodeJS.ErrnoException) => { console.error(e.code === 'EADDRINUSE' ? `The dashboard is already open: http://localhost:${cfg.dashboardPort}` : e.message); process.exit(1); });
});

cli.command('notify-test').description('send a test message to you').action(async () => { await notify('Stationwalk', 'This is a test. Messages arrive.'); log('Test message sent.'); });

cli.parseAsync().catch(async (e) => {
  const text = e instanceof Error ? e.message : String(e);
  log(`✖ ${text}`);
  if (process.argv[2] === 'run' && !process.argv.includes('--dry-run')) await notify('Stationwalk: the run stopped', text);
  process.exit(1);
});
