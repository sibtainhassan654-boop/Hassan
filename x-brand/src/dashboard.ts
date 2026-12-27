// Control page. Listens only on this computer. A server is reached through an SSH tunnel.
import {spawn} from 'node:child_process';
import {existsSync, readFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {join} from 'node:path';
import {actions, RECHECK} from './actions.ts';
import {redact, ROOT} from './config.ts';
import {mode, type Ctx} from './engine.ts';
import {PRICES} from './images/budget.ts';
import {provider} from './images/provider.ts';
import {groups, judgeExperiments, lookOf, measured, score, slotsFor} from './learn.ts';
import {NEEDS_OK} from './plan.ts';
import {thumbnail} from './render.ts';
import {altOf, MEDIA, roleOf, studioInfo} from './visuals.ts';
import {people, preparedToday} from './engage.ts';
import {CATEGORIES, news} from './news.ts';
import {VIDEO_CATEGORIES, videos} from './videos.ts';
import {profile} from './writer.ts';
import {berlinTime} from './time.ts';
import {xLength} from './text.ts';
import {likeLink, quoteLink, replyLink, xApiReady} from './xapi.ts';

export function state(c: Ctx, link: (file: string) => string = (f) => `/media/${f}`) {
  const {db, s} = c;
  const handle = db.get('channelName') ?? s.handle;
  const m = measured(db);
  const account = JSON.parse(db.get('account') ?? 'null');
  const pinned = db.get('channelId');
  const posts = db.posts("status <> 'rejected'").slice(-400).map((p) => {
    const visuals = p.visuals.map((v) => ({kind: v.kind, part: v.part ?? 0, template: v.template, aspect: v.aspect, data: v.data, style: v.style, alt: altOf(v), credit: v.credit, cost: v.costUsd, usedFallback: v.usedFallback, error: v.error, video: !!v.file?.endsWith('.mp4'), url: v.file && existsSync(join(MEDIA, v.file)) ? link(v.file) : null}));
    return {id: p.id, topic: p.topic, format: p.format, texts: p.texts, lengths: p.texts.map(xLength), hook: p.hook, sources: p.sources, status: p.status, dueAt: p.dueAt, sentAt: p.sentAt, link: p.link, error: p.error, metrics: p.metrics, score: score(p), problems: p.problems, note: p.note, verified: p.verified, visuals, role: roleOf(p), day: p.day, newsId: p.newsId, videoId: p.videoId, options: p.options, about: p.about && {...p.about, seen: undefined}, quoteId: p.quoteId, validUntil: p.validUntil, needsOk: p.problems.includes(NEEDS_OK) && p.problems.length === 1, experiment: p.experiment, variant: p.variant};
  });
  return {
    now: new Date().toISOString(), handle, mode: mode(db), approvedAt: db.get('approved'), lastRun: db.get('lastRun'),
    account, channel: account?.x?.find((x: any) => (pinned ? x.id === pinned : true)) ?? null, xApi: xApiReady(), writer: s.writer.enabled,
    topics: Object.fromEntries(Object.entries(s.topics).map(([k, v]) => [k, v.name])), slots: slotsFor(db, s), target: s.postsPerDay.target,
    dailyMix: s.dailyMix, shares: Object.fromEntries(Object.entries(s.topics).map(([k, v]) => [k, Math.round(v.share * 100)])), images: {...s.images, ready: provider(s.images.provider).ready(), prices: Object.fromEntries(Object.entries(PRICES).map(([k, p]) => [k, (p.imageTokens * p.imagePerM) / 1e6]))}, studio: studioInfo(db, s),
    spend: db.sql.prepare('SELECT at, model, purpose, status, estUsd, error FROM spend ORDER BY id DESC LIMIT 40').all(),
    gallery: (db.sql.prepare('SELECT * FROM media ORDER BY id DESC LIMIT 60').all() as any[]).filter((m) => existsSync(join(MEDIA, m.file))).map((m) => ({...m, url: link(m.file)})),
    posts, engagements: db.engagements("status <> 'found' OR kind <> 'outbound' OR source = 'added by hand'").slice(0, 200).map((e) => ({...e, link: e.action === 'like' ? likeLink(e.remoteId) : e.kind === 'outbound' && e.suggestion ? replyLink(e.remoteId, e.suggestion) : null, quote: e.action !== 'like' && e.kind === 'outbound' && e.suggestion ? quoteLink(e.url, e.suggestion) : null})),
    videos: videos(db).slice(0, 120), videoChannels: JSON.parse(db.get('videos:channels') ?? 'null'), videoCategories: VIDEO_CATEGORIES,
    news: news(db).slice(0, 120), newsFeeds: JSON.parse(db.get('news:feeds') ?? 'null'), categories: CATEGORIES,
    today: {comments: preparedToday(db), goal: 10}, people: people(db).slice(0, 12), profile: profile(true),
    found: db.engagements("kind = 'outbound' AND status = 'found'").length,
    followers: db.sql.prepare('SELECT * FROM followers ORDER BY date').all(),
    learned: {n: m.length, topics: groups(m, (p) => p.topic), formats: groups(m, (p) => p.format), looks: groups(m, lookOf), hooks: groups(m, (p) => p.hook), times: groups(m, (p) => `${berlinTime(new Date(p.sentAt!)).slice(0, 2)}:00`)},
    experiments: judgeExperiments(db), reports: db.sql.prepare('SELECT * FROM reports ORDER BY createdAt DESC LIMIT 20').all(),
    log: db.sql.prepare('SELECT at, level, message FROM log ORDER BY id DESC LIMIT 80').all(),
  };
}
const page = () => readFileSync(join(ROOT, 'src', 'dashboard.html'), 'utf8');
/** One file with everything in it, read only. For looking at the plan on a phone. */
export async function snapshot(c: Ctx): Promise<string> {
  const files = new Set<string>();
  state(c, (f) => { files.add(f); return f; });
  const small = new Map<string, string>();
  for (const f of files) {
    const bytes = readFileSync(join(MEDIA, f));
    small.set(f, f.endsWith('.mp4') ? `data:video/mp4;base64,${bytes.toString('base64')}` : await thumbnail(bytes, 900));
  }
  return page().replace('/*STATE*/null', () => JSON.stringify(state(c, (f) => small.get(f)!)).replace(/</g, '\\u003c'));
}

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
        const m = /^\/media\/([a-z0-9-]+\.(png|jpg|webp|mp4))$/.exec(path);
        const file = m && join(MEDIA, m[1]);
        if (file && existsSync(file)) return send(200, {png: 'image/png', jpg: 'image/jpeg', webp: 'image/webp', mp4: 'video/mp4'}[m[2]]!, readFileSync(file));
        return send(404, 'text/plain', 'not found');
      }
      if (req.method !== 'POST' || req.headers['x-xbrand'] !== '1' || (req.headers.origin && !names.has(new URL(req.headers.origin).host))) return send(403, 'text/plain', 'not allowed');
      let body = '';
      for await (const part of req) { body += part; if (body.length > 100_000) return json(413, {error: 'too long'}); }
      const name = path.replace('/api/', '');
      const start = (...args: string[]) => spawn(process.execPath, ['--disable-warning=ExperimentalWarning', join(ROOT, 'src', 'cli.ts'), ...args], {cwd: ROOT, detached: true, stdio: 'ignore', windowsHide: true}).unref();
      if (name === 'run') { start('run', '--light'); return json(200, {message: 'A run has started. New results appear here in a moment.'}); }
      if (name === 'newsRun') { start('news'); return json(200, {message: 'Looking for events and videos. They appear here in a few minutes.'}); }
      if (name === 'comment') {
        const {id: raw, kind} = JSON.parse(body || '{}'), id = Number(raw);
        if (!Number.isInteger(id)) return json(400, {error: 'unknown'});
        c.db.sql.prepare(kind === 'video' ? "UPDATE videos SET status = 'working', note = ? WHERE id = ? AND status = 'new'" : "UPDATE news SET status = 'drafting', note = ? WHERE id = ? AND status = 'new'").run(`since ${new Date().toISOString()}`, id);
        start(kind === 'video' ? 'comment-video' : 'comment-event', String(id));
        return json(200, {message: 'Three versions are being written and checked. They appear at the top in a few minutes. An edited clip takes longer.'});
      }
      if (name === 'writeTopic') {
        const topic = String(JSON.parse(body || '{}').topic);
        if (!Object.hasOwn(c.s.topics, topic)) return json(400, {error: 'Choose a topic.'});
        start('write', '--topic', topic);
        return json(200, {message: 'Three posts are being researched, written and checked. This takes a few minutes.'});
      }
      if (!Object.hasOwn(actions, name)) return json(404, {error: 'unknown'});
      const input = JSON.parse(body || '{}');
      const message = await actions[name](c, input);
      if (['editPost', 'editGraphic', 'recheckPost', 'acceptPost', 'urgentPost'].includes(name) && c.db.getPost(Number(input.id))?.note === RECHECK) start('recheck', String(Number(input.id)));
      if (message === 'open-x') { const e = c.db.engagements('id = ?', Number(JSON.parse(body).id))[0]; return json(200, {message: 'X opens with your reply filled in. Press "Reply" there.', open: replyLink(e.remoteId, e.suggestion)}); }
      return json(200, {message});
    } catch (e) { json(400, {error: redact((e as Error).message)}); }
  });
  server.listen(port, '127.0.0.1');
  return server;
}
