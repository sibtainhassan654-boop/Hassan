// Control page. Listens only on this computer. A server is reached through an SSH tunnel.
import {spawn} from 'node:child_process';
import {existsSync, readFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {join} from 'node:path';
import {actions} from './actions.ts';
import {drawCard} from './cards.ts';
import {DATA, redact, ROOT} from './config.ts';
import {mode, type Ctx} from './engine.ts';
import {groups, judgeExperiments, measured, score, slotsFor} from './learn.ts';
import {berlinTime} from './time.ts';
import {xLength} from './text.ts';
import {replyLink, xApiReady} from './xapi.ts';

export function state(c: Ctx, embedImages = false) {
  const {db, s} = c;
  const handle = db.get('channelName') ?? s.handle;
  const m = measured(db);
  const account = JSON.parse(db.get('account') ?? 'null');
  const pinned = db.get('channelId');
  const posts = db.posts("status <> 'rejected'").slice(-400).map((p) => {
    let image: string | null = null;
    if (p.card) {
      const f = join(DATA, 'images', `post-${p.id}.png`);
      try { if (!existsSync(f)) drawCard(p.card, p.topic, handle, p.id); image = embedImages ? `data:image/png;base64,${readFileSync(f).toString('base64')}` : `/img/post-${p.id}.png`; } catch (e) { p.problems.push((e as Error).message); }
    }
    return {id: p.id, topic: p.topic, format: p.format, texts: p.texts, lengths: p.texts.map(xLength), hook: p.hook, sources: p.sources, status: p.status, dueAt: p.dueAt, sentAt: p.sentAt, link: p.link, error: p.error, metrics: p.metrics, score: score(p), problems: p.problems, note: p.note, verified: p.verified, image, alt: p.card?.alt, experiment: p.experiment, variant: p.variant};
  });
  return {
    now: new Date().toISOString(), handle, mode: mode(db), approvedAt: db.get('approved'), lastRun: db.get('lastRun'),
    account, channel: account?.x?.find((x: any) => (pinned ? x.id === pinned : true)) ?? null, xApi: xApiReady(), writer: s.writer.enabled,
    topics: Object.fromEntries(Object.entries(s.topics).map(([k, v]) => [k, v.name])), slots: slotsFor(db, s), target: s.postsPerDay.target,
    posts, engagements: db.engagements("status <> 'found' OR kind <> 'outbound' OR source = 'added by hand'").slice(0, 200).map((e) => ({...e, link: e.kind === 'outbound' && e.suggestion ? replyLink(e.remoteId, e.suggestion) : null})),
    found: db.engagements("kind = 'outbound' AND status = 'found'").length,
    followers: db.sql.prepare('SELECT * FROM followers ORDER BY date').all(),
    learned: {n: m.length, topics: groups(m, (p) => p.topic), formats: groups(m, (p) => p.format), hooks: groups(m, (p) => p.hook), times: groups(m, (p) => `${berlinTime(new Date(p.sentAt!)).slice(0, 2)}:00`)},
    experiments: judgeExperiments(db), reports: db.sql.prepare('SELECT * FROM reports ORDER BY createdAt DESC LIMIT 20').all(),
    log: db.sql.prepare('SELECT at, level, message FROM log ORDER BY id DESC LIMIT 80').all(),
  };
}
const page = () => readFileSync(join(ROOT, 'src', 'dashboard.html'), 'utf8');
/** One file with everything in it, read only. For looking at the plan on a phone. */
export const snapshot = (c: Ctx) => page().replace('/*STATE*/null', () => JSON.stringify(state(c, true)).replace(/</g, '\\u003c'));

export function serve(c: Ctx, port: number) {
  const names = new Set([`localhost:${port}`, `127.0.0.1:${port}`]);
  const server = createServer(async (req, res) => {
    const send = (code: number, type: string, body: string | Buffer) => { res.writeHead(code, {'Content-Type': type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer'}); res.end(body); };
    const json = (code: number, x: unknown) => send(code, 'application/json', JSON.stringify(x));
    try {
      // other websites in the same browser must not be able to use this page
      if (!names.has(req.headers.host ?? '')) return send(403, 'text/plain', 'wrong address');
      const path = new URL(req.url ?? '/', 'http://x').pathname;
      if (req.method === 'GET') {
        if (path === '/') return send(200, 'text/html; charset=utf-8', page());
        if (path === '/api/state') return json(200, state(c));
        const img = /^\/img\/(post-\d+\.png)$/.exec(path);
        const file = img && join(DATA, 'images', img[1]);
        if (file && existsSync(file)) return send(200, 'image/png', readFileSync(file));
        return send(404, 'text/plain', 'not found');
      }
      if (req.method !== 'POST' || req.headers['x-xbrand'] !== '1' || (req.headers.origin && !names.has(new URL(req.headers.origin).host))) return send(403, 'text/plain', 'not allowed');
      let body = '';
      for await (const part of req) { body += part; if (body.length > 100_000) return json(413, {error: 'too long'}); }
      const name = path.replace('/api/', '');
      if (name === 'run') {
        spawn(process.execPath, ['--disable-warning=ExperimentalWarning', join(ROOT, 'src', 'cli.ts'), 'run', '--light'], {cwd: ROOT, detached: true, stdio: 'ignore', windowsHide: true}).unref();
        return json(200, {message: 'A run has started. New results appear here in a moment.'});
      }
      if (!Object.hasOwn(actions, name)) return json(404, {error: 'unknown'});
      const message = await actions[name](c, JSON.parse(body || '{}'));
      if (message === 'open-x') { const e = c.db.engagements('id = ?', Number(JSON.parse(body).id))[0]; return json(200, {message: 'X opens with your reply filled in. Press "Reply" there.', open: replyLink(e.remoteId, e.suggestion)}); }
      return json(200, {message});
    } catch (e) { json(400, {error: redact((e as Error).message)}); }
  });
  server.listen(port, '127.0.0.1');
  return server;
}
