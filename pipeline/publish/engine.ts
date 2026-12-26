// One run: look at Buffer, remember what changed, fill the coming week.
// The order of the steps is what prevents double posts:
//   1. the state is saved as "submitting" before Buffer is asked to create a post
//   2. when the answer gets lost, the next run looks for the post in Buffer before it tries again
//   3. an episode that has a post on a platform, in any state but "cancelled", never gets a second one
import type {Platform} from '../social/types';
import type {Config} from './config';
import {overlap} from '../social/checks';
import type {Known, Prepared} from './content';
import type {Notify} from './notify';
import {plan} from './schedule';
import {addEvent, type Store} from './store';
import {local} from './time';
import {PublishError, type Post, type Publisher, type RemotePost, type State} from './types';

export const MAX_ATTEMPTS = 5;
export const TEST_POSTS = 1; // per platform, before the daily mode may be approved

export interface Deps {
  cfg: Config;
  store: Pick<Store, 'load' | 'save' | 'flag'>;
  publisher: Publisher;
  ready: () => string[];
  known: () => Known[];
  prepare: (episode: string, p: Platform) => Promise<Prepared>;
  notify: Notify;
  log: (s: string) => void;
  now: () => Date;
}

const same = (a: string, b: string) => a.replace(/\s+/g, ' ').trim() === b.replace(/\s+/g, ' ').trim();
const asError = (e: unknown) => (e instanceof PublishError ? e : new PublishError('invalid', e instanceof Error ? e.message : String(e)));

/** How many posts per platform may be sent with the approvals given so far */
export const allowance = (s: State) => (s.approvals.daily ? Infinity : s.approvals.test ? TEST_POSTS : 0);

export async function run(d: Deps): Promise<State> {
  const s = d.store.load();
  const say = async (level: 'info' | 'warn' | 'error', text: string, id?: string) => {
    const isNew = addEvent(s, {level, text, id}, d.now());
    d.log(`${level === 'info' ? ' ' : level === 'warn' ? '!' : '✖'} ${text}`);
    if (isNew && level !== 'info') await d.notify(level === 'error' ? 'Stationwalk: please check' : 'Stationwalk', text);
  };
  const finish = (ok: boolean, note: string) => {
    s.lastRun = {at: d.now().toISOString(), ok, note};
    d.store.save(s);
    return s;
  };

  // 1. accounts
  let remote: RemotePost[];
  try {
    const c = await d.publisher.channels();
    s.organizationId = c.organizationId;
    s.channels = {};
    for (const ch of c.channels) {
      const taken = s.channels[ch.platform];
      if (taken) await say('error', `Buffer has two ${ch.platform} accounts (${taken.name}, ${ch.name}). ${taken.name} is used.`, `two-${ch.platform}`);
      else s.channels[ch.platform] = ch;
    }
    for (const p of platforms(d.cfg)) {
      const ch = s.channels[p];
      if (!ch) await say('error', `No ${p} account found in Buffer. Connect it at https://publish.buffer.com`, `channel-${p}`);
      else if (!ch.connected || ch.problem) await say('error', `${p} (${ch.name}) cannot publish: ${ch.problem ?? 'the connection expired'}. Reconnect it at https://publish.buffer.com`, `channel-${p}`);
    }
    remote = await d.publisher.posts(Object.values(s.channels).map((x) => x.id));
  } catch (e) {
    const x = asError(e);
    await say('error', x.kind === 'auth' ? `Buffer does not accept the API key: ${x.message}` : `Buffer cannot be reached: ${x.message}`, `buffer-${x.kind}`);
    return finish(false, 'Buffer not reachable');
  }

  // 2. what happened since the last run
  for (const p of s.posts) await syncPost(p, remote, s, d, say);
  await adoptByHand(remote, s, d, say);
  d.store.save(s);

  // 3. pause: take everything that is not out yet back from Buffer
  if (d.store.flag('paused')) {
    let n = 0;
    for (const p of s.posts.filter((x) => x.status === 'scheduled' && !x.external && x.bufferId && Date.parse(x.dueAt) > d.now().getTime())) {
      try {
        await d.publisher.remove(p.bufferId!);
        Object.assign(p, {status: 'planned', bufferId: undefined, uploadId: undefined, attempts: 0});
        d.store.save(s);
        n++;
      } catch (e) {
        await say('error', `Paused, but ${name(p)} is still in the Buffer queue: ${asError(e).message}. Delete it there by hand.`, `pause-${p.key}`);
      }
    }
    if (n) await say('info', `Paused: ${n} posts taken back from Buffer.`);
    return finish(true, 'Paused');
  }

  // 4. fill the queue
  const ready = d.ready();
  const {added, missing} = plan(s, ready, d.cfg, d.now());
  if (added.length) await say('info', `${added.length} posts planned.`);
  if (missing.length) await say('warn', `No finished video left for ${missing[0].platform} from ${missing[0].date}. New episodes are needed.`, 'stock-empty');
  else {
    const left = Math.min(...platforms(d.cfg).map((p) => ready.filter((e) => !s.posts.some((x) => x.episode === e && x.platform === p && x.status !== 'cancelled')).length));
    if (left < d.cfg.lowStockDays) await say('warn', `Videos for ${left} more days after the days already planned. New episodes are needed soon.`, 'stock-low');
  }
  d.store.save(s);

  // 5. send
  const max = allowance(s);
  if (!max) await say('info', 'Nothing is sent: the public test post is not approved yet (npm run auto -- approve test).');
  let failed = 0;
  for (const p of s.posts.filter((x) => x.status === 'planned').sort((a, b) => a.dueAt.localeCompare(b.dueAt))) {
    const ch = s.channels[p.platform];
    if (!d.cfg.platforms[p.platform].enabled || !ch?.connected || ch.problem) continue;
    if (s.posts.filter((x) => x.platform === p.platform && !x.external && ['submitting', 'scheduled', 'published', 'failed'].includes(x.status)).length >= max) continue;
    if (p.notBefore && Date.parse(p.notBefore) > d.now().getTime()) continue;
    if (d.store.flag('paused')) break; // pressed while this run was working; the next run takes the queue back
    try {
      await submit(p, remote, s, d);
      await say('info', `${name(p)} is in the Buffer queue for ${p.date} ${p.time} (German time).`);
    } catch (e) {
      const x = asError(e);
      failed++;
      p.error = x.message;
      if (/^Asset /i.test(x.message) || x.kind === 'invalid') p.uploadId = undefined; // upload again next time
      if (x.kind === 'auth') {
        p.status = 'planned';
        await say('error', `Buffer refused the key while sending ${name(p)}: ${x.message}`, 'buffer-auth');
        break;
      }
      if (x.kind === 'unknown' && p.attempts < MAX_ATTEMPTS) {
        p.notBefore = later(d, 5);
        await say('warn', `The answer for ${name(p)} got lost. The next run looks in Buffer before trying again.`);
      } else if (x.kind === 'temporary' && p.attempts < MAX_ATTEMPTS) {
        p.status = 'planned';
        p.notBefore = later(d, x.retryAfterSeconds ? Math.ceil(x.retryAfterSeconds / 60) : 15 * 2 ** (p.attempts - 1));
        await say('warn', `${name(p)}: ${x.message}. Try ${p.attempts} of ${MAX_ATTEMPTS}, the next one follows automatically.`);
      } else {
        p.status = 'failed';
        await say('error', `${name(p)} was not sent: ${x.message}. After fixing it: npm run auto -- retry ${p.key}`);
      }
    }
    d.store.save(s);
  }
  return finish(!failed, failed ? `${failed} posts with problems` : 'OK');
}

export const platforms = (cfg: Config) => (Object.keys(cfg.platforms) as Platform[]).filter((p) => cfg.platforms[p].enabled);
const name = (p: Post) => `${p.episode} on ${p.platform}`;
const later = (d: Deps, minutes: number) => new Date(d.now().getTime() + minutes * 6e4).toISOString();

type Say = (level: 'info' | 'warn' | 'error', text: string, id?: string) => Promise<void>;

async function syncPost(p: Post, remote: RemotePost[], s: State, d: Deps, say: Say) {
  const channel = s.channels[p.platform]?.id;
  if (p.status === 'submitting') {
    const taken = new Set(s.posts.map((x) => x.bufferId).filter(Boolean));
    const hit = remote.find((r) => r.channelId === channel && !taken.has(r.id) && p.text && same(r.text, p.text));
    if (!hit) {
      if (channel && (!p.notBefore || Date.parse(p.notBefore) <= d.now().getTime())) p.status = 'planned';
      return;
    }
    Object.assign(p, {bufferId: hit.id, status: 'scheduled', error: undefined});
  }
  if (!p.bufferId || !['scheduled', 'published'].includes(p.status)) return;
  const r = remote.find((x) => x.id === p.bufferId);
  if (!r) {
    if (p.external && p.status === 'scheduled') p.status = 'cancelled'; // the owner took it back
    else if (p.status === 'scheduled' && channel) {
      p.status = 'failed';
      p.error = 'It is not in Buffer any more. Was it deleted there?';
      await say('warn', `${name(p)}: ${p.error} It is not sent again by itself (npm run auto -- retry ${p.key}).`);
    }
    return;
  }
  if (r.metrics) p.metrics = r.metrics;
  if (r.link) p.link = r.link;
  if (r.status === 'published' && p.status !== 'published') {
    Object.assign(p, {status: 'published', publishedAt: r.sentAt ?? r.dueAt ?? p.dueAt, error: undefined});
    await say('info', `${name(p)} is online${p.link ? `: ${p.link}` : ''}.`);
  } else if (r.status === 'failed') {
    Object.assign(p, {status: 'failed', error: r.error ?? 'Buffer gives no reason.'});
    await say('error', `${name(p)} was not published: ${p.error}`);
  } else if (r.status === 'scheduled' && r.dueAt && Math.abs(Date.parse(r.dueAt) - Date.parse(p.dueAt)) > 6e4) {
    // moved by hand in Buffer: that wins
    Object.assign(p, {dueAt: r.dueAt, ...local(new Date(r.dueAt), d.cfg.timezone)});
  }
}

/** Posts the owner made without this program. They count as done, so the same episode never goes out twice. */
async function adoptByHand(remote: RemotePost[], s: State, d: Deps, say: Say) {
  const ours = new Set(s.posts.map((p) => p.bufferId).filter(Boolean));
  const known = d.known();
  for (const r of remote) {
    // a failed post of this program is remembered too, so a fresh machine does not send it again by itself
    if (ours.has(r.id) || !(r.status === 'published' || r.status === 'scheduled' || (r.status === 'failed' && r.viaBuffer))) continue;
    const platform = (Object.keys(s.channels) as Platform[]).find((p) => s.channels[p]?.id === r.channelId);
    if (!platform) continue;
    const best = known.filter((k) => k.platform === platform).map((k) => ({k, o: overlap(k.text, r.text)})).sort((a, b) => b.o - a.o)[0];
    const tags: string[] = r.text.toLowerCase().match(/#[\p{L}\p{N}_]+/gu) ?? [];
    const k = best && best.o >= 0.5 ? best.k : known.find((x) => x.platform === platform && x.townTag && tags.includes(x.townTag));
    if (!k) continue;
    // our own posts count for the planned time, not for the minute the platform took
    const at = (r.viaBuffer ? r.dueAt : undefined) ?? r.sentAt ?? r.dueAt ?? d.now().toISOString();
    const mine = s.posts.find((p) => p.episode === k.episode && p.platform === platform && p.status !== 'cancelled');
    if (mine && r.status === 'failed') continue;
    if (mine) {
      // our own post is online or being checked: a second one by hand changes nothing any more
      if (mine.status === 'published' || mine.status === 'submitting') continue;
      if (mine.status === 'scheduled' && mine.bufferId) {
        try { await d.publisher.remove(mine.bufferId); } catch (e) {
          await say('error', `${name(mine)} was posted by hand, but it is still in the Buffer queue too. Delete it there: ${asError(e).message}`, `twice-${mine.key}`);
          continue;
        }
      }
      s.posts = s.posts.filter((p) => p !== mine);
    }
    s.posts.push({
      key: `${k.episode}:${platform}`, episode: k.episode, platform, ...local(new Date(at), d.cfg.timezone), dueAt: at, attempts: 0, external: !r.viaBuffer,
      status: r.status, publishedAt: r.status === 'published' ? r.sentAt ?? at : undefined, error: r.error, title: k.title, text: r.text, bufferId: r.id, link: r.link, metrics: r.metrics,
    });
    await say('info', r.viaBuffer ? `${k.episode} on ${platform} was found in Buffer again.` : `${k.episode} on ${platform} was posted by hand. It is not posted again.`);
  }
}

async function submit(p: Post, remote: RemotePost[], s: State, d: Deps) {
  const channel = s.channels[p.platform]!;
  p.attempts++;
  const c = await d.prepare(p.episode, p.platform);
  const twin = s.posts.find((x) => x !== p && x.platform === p.platform && x.videoHash === c.hash && x.status !== 'cancelled');
  if (twin) throw new PublishError('invalid', `the same video was already used for ${twin.episode}`);
  Object.assign(p, {title: c.title, text: c.text, hashtags: c.hashtags, videoHash: c.hash});
  // also catches a lost or restored state file
  const there = remote.find((r) => r.channelId === channel.id && (r.status === 'scheduled' || r.status === 'published') && same(r.text, c.text));
  if (there) {
    Object.assign(p, {bufferId: there.id, status: there.status === 'published' ? 'published' : 'scheduled', publishedAt: there.sentAt, link: there.link, error: undefined});
    if (there.dueAt) Object.assign(p, {dueAt: there.dueAt, ...local(new Date(there.dueAt), d.cfg.timezone)});
    return;
  }
  if (!p.uploadId) {
    p.uploadId = await d.publisher.upload(c.file);
    p.uploadedAt = d.now().toISOString();
    d.store.save(s); // a later retry uses this upload again
  }
  if (Date.parse(p.dueAt) <= d.now().getTime() + 60e3) throw new PublishError('temporary', 'the posting time went by during the upload');
  p.status = 'submitting';
  d.store.save(s);
  p.bufferId = await d.publisher.create({channel, title: c.title, text: c.text, dueAt: p.dueAt, uploadId: p.uploadId, coverMs: c.coverMs, aiLabel: c.aiLabel});
  Object.assign(p, {status: 'scheduled', error: undefined, notBefore: undefined});
  d.store.save(s);
}
