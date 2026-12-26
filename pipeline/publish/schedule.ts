// Which episode goes out on which day and at what time.
import {PLATFORMS, type Platform} from '../social/types';
import type {Config} from './config';
import {addDays, local, toUtc} from './time';
import type {Post, State} from './types';

const used = (p: Post) => p.status !== 'cancelled';
const median = (x: number[]) => {
  const s = [...x].sort((a, b) => a - b);
  return s.length ? (s[(s.length - 1) >> 1] + s[s.length >> 1]) / 2 : 0;
};

/** Average views per posting time, only from posts old enough to compare */
export function timeStats(posts: Post[], platform: Platform, cfg: Config) {
  const old = posts.filter((p) => p.platform === platform && p.status === 'published' && p.publishedAt && p.metrics?.views !== undefined && Date.parse(p.metrics.at) - Date.parse(p.publishedAt) >= cfg.learning.metricAgeHours * 36e5);
  return cfg.platforms[platform].times.map((time) => {
    const v = old.filter((p) => p.time === time).map((p) => p.metrics!.views!);
    return {time, posts: v.length, medianViews: median(v)};
  });
}

/**
 * First every time gets the same number of posts. When all have enough results, the best time wins,
 * and every few posts another one gets a new chance, because audiences change.
 */
export function pickTime(posts: Post[], platform: Platform, cfg: Config): string {
  const mine = posts.filter((p) => p.platform === platform && used(p));
  const count = (t: string) => mine.filter((p) => p.time === t).length;
  const rarest = (times: string[]) => times.reduce((a, b) => (count(b) < count(a) ? b : a));
  const stats = timeStats(posts, platform, cfg);
  if (stats.some((s) => s.posts < cfg.learning.minSamplesPerTime)) return rarest(cfg.platforms[platform].times);
  const best = stats.reduce((a, b) => (b.medianViews > a.medianViews ? b : a)).time;
  const rest = cfg.platforms[platform].times.filter((t) => t !== best);
  return rest.length && (mine.length + 1) % cfg.learning.exploreEvery === 0 ? rarest(rest) : best;
}

/** Fills every free day, so that `queueDays` posts are waiting on each platform. `ready` is in publishing order. Changes `state.posts`. */
export function plan(state: State, ready: string[], cfg: Config, now: Date): {added: Post[]; missing: {platform: Platform; date: string}[]} {
  const soonest = now.getTime() + cfg.minLeadMinutes * 6e4;
  // a planned post whose time went by while the computer was off was never sent: give the episode a new day
  state.posts = state.posts.filter((p) => !(p.status === 'planned' && Date.parse(p.dueAt) < soonest));
  const added: Post[] = [];
  const missing: {platform: Platform; date: string}[] = [];
  const today = local(now, cfg.timezone).date;
  for (const platform of PLATFORMS) {
    if (!cfg.platforms[platform].enabled) continue;
    // once today's post is out (or it is too late for one), the queue starts tomorrow
    const waiting = state.posts.some((p) => p.platform === platform && p.date === today && ['planned', 'submitting', 'scheduled'].includes(p.status));
    const taken = state.posts.some((p) => p.platform === platform && p.date === today && used(p));
    const late = cfg.platforms[platform].times.every((t) => toUtc(today, t, cfg.timezone).getTime() < soonest);
    const first = !waiting && (taken || late) ? 1 : 0;
    for (let i = first; i < first + cfg.queueDays; i++) {
      const date = addDays(today, i);
      if (state.posts.some((p) => p.platform === platform && p.date === date && used(p))) continue;
      const time = pickTime(state.posts, platform, cfg);
      const due = toUtc(date, time, cfg.timezone);
      if (due.getTime() < soonest) continue; // too late for today
      const episode = ready.find((e) => !state.posts.some((p) => p.episode === e && p.platform === platform && used(p)));
      if (!episode) {
        missing.push({platform, date});
        continue;
      }
      const post: Post = {key: `${episode}:${platform}`, episode, platform, date, time, dueAt: due.toISOString(), status: 'planned', attempts: 0};
      state.posts.push(post);
      added.push(post);
    }
  }
  return {added, missing};
}
