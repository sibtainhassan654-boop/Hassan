// Local control page. It listens on this computer only and never shows or sends the API key.
import {spawn} from 'node:child_process';
import {existsSync, readFileSync} from 'node:fs';
import {createServer, type Server} from 'node:http';
import {join} from 'node:path';
import {loadCalendar} from '../social/package';
import {PLATFORMS, type Platform} from '../social/types';
import type {Config} from './config';
import {postText, readMeta, readyEpisodes} from './content';
import {timeStats} from './schedule';
import type {Store} from './store';
import {addDays, local} from './time';

const FONTS: Record<string, string> = {
  display: '@fontsource-variable/playfair-display/files/playfair-display-latin-wght-normal.woff2',
  body: '@fontsource-variable/inter/files/inter-latin-wght-normal.woff2',
};

export function view(store: Store, cfg: Config, root = process.cwd(), now = new Date()) {
  const s = store.load();
  const place = new Map(loadCalendar().episodes.map((e) => [e.episode, e.place]));
  const posts = s.posts.map((p) => {
    let t = {title: p.title, text: p.text};
    if (!t.text) try { t = postText(p.platform, readMeta(p.episode, p.platform, root)); } catch { /* package not built yet */ }
    return {...p, ...t, place: place.get(p.episode) ?? p.episode, uploadId: undefined, videoHash: undefined};
  });
  const today = local(now, cfg.timezone).date;
  return {
    paused: store.flag('paused'), running: store.busy(), approvals: s.approvals, lastRun: s.lastRun, posts,
    channels: Object.fromEntries(Object.entries(s.channels).map(([p, c]) => [p, {name: c!.name, connected: c!.connected, problem: c!.problem}])),
    days: Array.from({length: cfg.queueDays}, (_, i) => addDays(today, i)),
    times: Object.fromEntries(PLATFORMS.map((p) => [p, timeStats(s.posts, p, cfg)])),
    stock: readyEpisodes(root).filter((e) => !s.posts.some((p) => p.episode === e && p.status !== 'cancelled')).length,
    events: s.events.slice(-60),
  };
}

export function serve(store: Store, cfg: Config, startRun: () => void, port = cfg.dashboardPort, root = process.cwd()): Server {
  const html = readFileSync(join(root, 'pipeline', 'publish', 'dashboard.html'));
  const server = createServer((req, res) => {
    const send = (code: number, type: string, body: string | Buffer) => {
      res.writeHead(code, {'Content-Type': type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY', 'Referrer-Policy': 'no-referrer'});
      res.end(body);
    };
    try {
      // other websites must not be able to talk to this page through the browser
      const host = (req.headers.host ?? '').replace(/:\d+$/, '');
      if (host !== 'localhost' && host !== '127.0.0.1') return send(403, 'text/plain', 'Open this page as http://localhost');
      const path = new URL(req.url ?? '/', 'http://localhost').pathname;
      if (req.method === 'POST') {
        const origin = req.headers.origin;
        if (req.headers['x-stationwalk'] !== '1' || (origin && !/^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin))) return send(403, 'text/plain', 'Not allowed');
        let body = '';
        req.on('data', (c) => { body += c; if (body.length > 1000) req.destroy(); });
        req.on('end', () => {
          try {
            if (path === '/api/pause') store.setFlag('paused', JSON.parse(body).paused === true);
            else if (path !== '/api/run') return send(404, 'text/plain', 'Not found');
            startRun();
            send(200, 'application/json', '{"ok":true}');
          } catch { send(400, 'text/plain', 'Bad request'); }
        });
        return;
      }
      if (path === '/') return send(200, 'text/html; charset=utf-8', html);
      if (path === '/api/state') return send(200, 'application/json', JSON.stringify(view(store, cfg, root)));
      const font = /^\/font\/(display|body)$/.exec(path)?.[1];
      if (font) return send(200, 'font/woff2', readFileSync(join(root, 'node_modules', FONTS[font])));
      const cover = /^\/cover\/([a-z0-9-]+)\/(instagram|tiktok|youtube)$/.exec(path);
      const file = cover && join(root, 'social-output', cover[1], cover[2] as Platform, 'cover-a.jpg');
      if (file && existsSync(file)) return send(200, 'image/jpeg', readFileSync(file));
      send(404, 'text/plain', 'Not found');
    } catch (e) {
      send(500, 'text/plain', e instanceof Error ? e.message : 'Error');
    }
  });
  server.listen(port, '127.0.0.1');
  return server;
}

/** Starts a run as its own program, so a crash there never takes the page down. */
export function startRun(root = process.cwd()) {
  const p = spawn(process.execPath, [join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs'), join(root, 'pipeline', 'publish', 'cli.ts'), 'run', '--no-produce'], {cwd: root, stdio: 'ignore', windowsHide: true});
  p.on('error', () => {});
}
