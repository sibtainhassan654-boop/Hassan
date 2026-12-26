// Everything the owner can do, for the dashboard and the command line alike
import {mkdirSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {changeSettings, DATA} from './config.ts';
import {connect, emergencyStop, freshUploads, mode, push, sync, withLock, type Ctx} from './engine.ts';
import {addByHand, approve, setFollowers} from './engage.ts';
import {PRICES} from './images/budget.ts';
import {addFree} from './studio.ts';
import {addVideo, fromLink, VIDEO_CATEGORIES} from './videos.ts';
import {draftProblems, fillCalendar, NEEDS_OK} from './plan.ts';
import {generateImage, makeVisual, MEDIA, visualProblems} from './visuals.ts';
import type {Post, Visual} from './db.ts';
import {berlin, berlinDate, berlinTime} from './time.ts';

/** The post that can wait best: today or tonight, evergreen, not chosen by the owner, not a thread */
export function weakest(list: Post[], now: number, mustFree: boolean): Post | undefined {
  const cost = (p: Post) => (p.topic === 'politics' || p.newsId || p.videoId ? 100 : 0) + (p.format === 'thread' ? 60 : 0) + (p.validUntil ? 50 : 0) + (p.visuals.some((v) => v.kind === 'ai' && !v.usedFallback) ? 15 : 0) + (p.visuals.length ? 6 : 0) + (p.day ? 8 : 0) + (Date.parse(p.dueAt!) - now) / 36e5 / 2;
  const near = list.filter((p) => Date.parse(p.dueAt!) < now + 30 * 36e5 && (!mustFree || p.status === 'scheduled')).sort((a, b) => cost(a) - cost(b));
  return near[0] && cost(near[0]) < 60 ? near[0] : mustFree ? list.filter((p) => p.status === 'scheduled').sort((a, b) => Date.parse(b.dueAt!) - Date.parse(a.dueAt!))[0] : undefined;
}
const need = (c: Ctx, id: unknown): Post => {
  const p = c.db.getPost(Number(id));
  if (!p) throw new Error('This post does not exist.');
  return p;
};
async function outOfBuffer(c: Ctx, p: Post) {
  if (['published', 'sending'].includes(p.status)) throw new Error(p.status === 'published' ? 'This post is already online.' : 'This post is being sent right now. Try again in a minute.');
  if (p.status === 'scheduled' && p.bufferId) { await c.buffer.remove(p.bufferId); p.visuals = freshUploads(p.visuals); c.db.setPost(p.id, {visuals: p.visuals}); }
}
export const RECHECK = 'waiting for a new fact check';
const handleOf = (c: Ctx) => c.db.get('channelName') ?? c.s.handle;
/** Saves a change. If facts could have changed, the post leaves the calendar until they are checked again. */
function save(c: Ctx, p: Post, change: {texts?: string[]; visuals?: Visual[]}): string {
  const next = {...p, ...change, personal: true, ownerOk: false};
  const facts = p.sources?.length || p.verified === 'unverified' || !p.verified || /\d/.test([...next.texts, JSON.stringify(next.visuals.map((v) => v.data))].join(' '));
  const verified = facts ? 'unverified' as const : p.verified;
  const problems = draftProblems(c.db, c.s, {...next, verified}, p.id);
  c.db.setPost(p.id, {...change, personal: true, ownerOk: false, verified, problems, status: problems.length ? 'review' : 'planned', bufferId: null, error: null, ...(facts ? {note: RECHECK} : {}), ...(problems.length ? {dueAt: null} : {})});
  fillCalendar(c.db, c.s);
  return facts ? 'Saved. The facts are checked again now, then it returns to the calendar.' : problems.length ? `Saved, but it stays in review: ${problems.join(', ')}` : 'Saved.';
}

export const actions: Record<string, (c: Ctx, a: any) => Promise<string>> = {
  async approve(c) {
    const {channel} = await connect(c);
    if (!channel?.connected) throw new Error('X is not connected to Buffer yet. Connect it first, then approve.');
    c.db.set('channelId', channel.id); c.db.set('approved', new Date().toISOString());
    c.db.log('info', `publishing approved for @${channel.name}`);
    return `Approved. Posts will go out on @${channel.name}.`;
  },
  async pause(c) { c.db.set('paused', '1'); c.db.log('info', 'paused'); return 'Paused. Nothing new goes to Buffer. Posts that are already there still go out.'; },
  async resume(c) { c.db.set('paused', '0'); c.db.set('stopped', '0'); fillCalendar(c.db, c.s); c.db.log('info', 'resumed'); return mode(c.db) === 'on' ? 'Running again.' : 'The switches are off again. Publishing still needs your approval.'; },
  async stop(c) { const r = await emergencyStop(c); return `Stopped. ${r.back} posts were taken back from Buffer${r.failed ? `, ${r.failed} could NOT be taken back. Pause the queue in Buffer.` : '.'}`; },

  async editPost(c, a) {
    const p = need(c, a.id);
    const texts = (Array.isArray(a.texts) ? a.texts : [a.texts]).map((t: unknown) => String(t).trim()).filter(Boolean);
    const hard = draftProblems(c.db, c.s, {...p, texts, personal: true}, p.id).filter((x) => /too long|empty|too close|parts/.test(x));
    if (hard.length) throw new Error(hard.join(', '));
    await outOfBuffer(c, p);
    return save(c, p, {texts});
  },
  async acceptPost(c, a) {
    const p = need(c, a.id);
    if (p.status !== 'review') throw new Error('This post is not in review.');
    // a failed or missing fact check can only be overruled with the separate button "I checked the facts myself"
    if ((p.verified === 'unverified' || !p.verified) && a.checked !== true) throw new Error('Its facts are not confirmed. Check them again, edit the text, or confirm that you checked them yourself.');
    // news gets old quickly: a check from this morning is not enough in the evening
    if (p.newsId && a.checked !== true && Date.now() - Date.parse(p.checkedAt ?? p.createdAt) > 12 * 36e5) {
      c.db.setPost(p.id, {status: 'review', dueAt: null, verified: 'unverified', note: RECHECK, problems: ['its last fact check is more than twelve hours old']});
      return 'The facts were checked more than twelve hours ago. They are checked again now. Please approve it afterwards.';
    }
    const next = {...p, personal: true, ownerOk: true, verified: a.checked === true ? ((p.sources ?? []).length ? 'confirmed' as const : 'opinion' as const) : p.verified};
    const hard = draftProblems(c.db, c.s, next, p.id);
    if (hard.length) throw new Error(`Please edit it first: ${hard.join(', ')}`);
    c.db.log('info', `post ${p.id} accepted by the owner${a.checked === true ? ', facts confirmed by the owner' : ''}`);
    c.db.setPost(p.id, {status: 'planned', problems: [], verified: next.verified, personal: true, ownerOk: true, note: a.checked === true ? 'you confirmed the facts yourself' : p.problems.includes(NEEDS_OK) ? 'approved by you' : 'accepted by you'});
    fillCalendar(c.db, c.s);
    return 'Accepted.';
  },
  /** An approved news post goes out next. A less important post gives up its place and comes back later. */
  async urgentPost(c, a) {
    const p = need(c, a.id);
    if (!p.newsId && !p.videoId) throw new Error('Only commentary on current subjects can jump the queue.');
    if (p.status === 'review') { const m = await actions.acceptPost(c, a); if (c.db.getPost(p.id)!.status !== 'planned') return m; }
    if (c.db.getPost(p.id)!.status !== 'planned') throw new Error('This post is already on its way.');
    if (mode(c.db) !== 'on') throw new Error('Publishing is paused or stopped.');
    const done = await withLock(async () => {
      const {account, channel} = await connect(c);
      if (!channel?.connected || channel.problem) throw new Error(channel?.problem ?? 'X is not connected.');
      const remote = await sync(c, channel);
      const now = Date.now();
      const visuals: Visual[] = [];
      for (const [i, v] of c.db.getPost(p.id)!.visuals.entries()) visuals.push(await makeVisual({db: c.db, s: c.s, handle: channel.name, paid: true}, p, v, i));
      c.db.setPost(p.id, {visuals});
      const out = weakest(c.db.posts("status IN ('planned','scheduled') AND dueAt IS NOT NULL").filter((x) => x.id !== p.id && Date.parse(x.dueAt!) > now + 10 * 60000), now, remote.filter((r) => r.status === 'scheduled').length >= account.scheduledLimit);
      if (out) { await outOfBuffer(c, out); c.db.setPost(out.id, {status: 'planned', bufferId: null, dueAt: null, day: undefined, slot: undefined, note: `gave its place to commentary ${p.id}`}); }
      const others = c.db.posts("status IN ('planned','scheduled','sending','published') AND dueAt IS NOT NULL").filter((x) => x.id !== p.id).map((x) => Date.parse(x.sentAt ?? x.dueAt!));
      let due = now + 7 * 60000;
      while (others.some((t) => Math.abs(t - due) < 20 * 60000)) due += 60000;
      c.db.setPost(p.id, {dueAt: new Date(due).toISOString(), day: berlinDate(new Date(due)), slot: undefined});
      // only this one post, so that nothing else changes on the way
      const r = await push(c, {...account, scheduledLimit: Infinity}, channel, [], false, p.id);
      if (!r.sent) throw new Error(c.db.getPost(p.id)!.error ?? 'Buffer did not take the post.');
      c.db.log('info', `urgent commentary ${p.id} for ${berlinTime(new Date(due))}${out ? `, post ${out.id} moved back` : ''}`);
      return `It goes out at ${berlinTime(new Date(due))}.${out ? ` "${out.texts[0].slice(0, 50)}" moves to a later day.` : ''}`;
    });
    fillCalendar(c.db, c.s);
    return done ?? 'A run is working right now. Try again in a few minutes.';
  },
  /** The owner takes one of the versions. The fact check covered all of them. */
  async chooseOption(c, a) {
    const p = need(c, a.id), o = p.options?.[Number(a.index)];
    if (!o) throw new Error('This version does not exist.');
    if (p.status !== 'review') throw new Error('The choice is made before the approval.');
    c.db.setPost(p.id, {texts: [o.text]});
    return `Chosen: ${o.stance}.`;
  },
  /** A link to a video that the owner found */
  async addVideoLink(c, a) {
    const v = await fromLink(String(a.url ?? '').trim());
    const id = addVideo(c.db, {...v, category: VIDEO_CATEGORIES.includes(a.category) ? a.category : 'viral', description: `${v.description}${a.text ? `\nThe owner describes it: ${String(a.text).slice(0, 800)}` : ''}`.trim(), why: 'added by you'});
    return id ? `Added. ${v.verified.replace(/\.$/, "")}.` : 'This video is already in the studio.';
  },
  async findFree(c, a) { const q = String(a.query ?? '').trim(); if (q.length < 3) throw new Error('What should be in the footage?'); const n = (await addFree(c.db, a.source === 'nasa' ? 'nasa' : 'commons', q, {category: VIDEO_CATEGORIES.includes(a.category) ? a.category : 'film'})).length; return n ? `${n} free videos added.` : 'Nothing free was found for these words.'; },
  async dismissVideo(c, a) { c.db.sql.prepare("UPDATE videos SET status = 'dismissed' WHERE id = ? AND status <> 'drafted'").run(Number(a.id)); return 'Removed.'; },
  async dismissNews(c, a) { c.db.sql.prepare("UPDATE news SET status = 'dismissed' WHERE id = ? AND status <> 'drafted'").run(Number(a.id)); return 'Removed from the feed.'; },
  async rejectPost(c, a) { const p = need(c, a.id); await outOfBuffer(c, p); c.db.setPost(p.id, {status: 'rejected', bufferId: null, dueAt: null}); fillCalendar(c.db, c.s); return 'Removed.'; },
  async retryPost(c, a) { const p = need(c, a.id); if (p.status !== 'failed') throw new Error('Only failed posts can be tried again.'); c.db.setPost(p.id, {status: 'planned', dueAt: null, bufferId: null, error: null, attempts: 0}); fillCalendar(c.db, c.s); return 'It gets a new time.'; },
  async movePost(c, a) {
    const p = need(c, a.id);
    const m = /^(\d{4}-\d\d-\d\d)T(\d\d:\d\d)$/.exec(String(a.when));
    if (!m) throw new Error('Choose a day and a time.');
    const due = berlin(m[1], m[2]);
    if (due.getTime() < Date.now() + 15 * 60000) throw new Error('Choose a time at least 15 minutes from now.');
    if (!['planned', 'scheduled'].includes(p.status)) throw new Error('This post cannot be moved.');
    await outOfBuffer(c, p);
    c.db.setPost(p.id, {status: 'planned', bufferId: null, dueAt: due.toISOString(), day: m[1]});
    return 'Moved.';
  },

  async recheckPost(c, a) { const p = need(c, a.id); await outOfBuffer(c, p); c.db.setPost(p.id, {status: 'review', dueAt: null, bufferId: null, verified: 'unverified', note: RECHECK, problems: ['its facts are not confirmed yet']}); return 'The facts are being checked. This takes a minute or two.'; },

  // ---- studio
  /** One paid AI picture for the gallery */
  async makeImage(c, a) {
    if (!c.s.topics[a.topic]) throw new Error('Choose a topic.');
    if (String(a.idea ?? '').trim().length < 20) throw new Error('Describe the picture in one or two sentences.');
    const g = await generateImage({db: c.db, s: c.s, handle: handleOf(c), paid: true}, {idea: String(a.idea), style: String(a.style), aspect: a.aspect === '4:5' ? '4:5' : a.aspect === '1:1' ? '1:1' : '16:9', topic: a.topic, purpose: 'studio', postId: null, alt: String(a.idea).slice(0, 400)});
    return `Done, about $${g.usd.toFixed(3)}.${g.note ? ` Look closely: ${g.note}` : ''}`;
  },
  /** Draws the picture of a post again. AI pictures cost money and count for the daily limit. */
  async redraw(c, a) {
    const p = need(c, a.id), i = Number(a.index) || 0, v = p.visuals[i];
    if (!v) throw new Error('This post has no such picture.');
    const next = await makeVisual({db: c.db, s: c.s, handle: handleOf(c), paid: true}, p, {...v, file: undefined, usedFallback: undefined}, i);
    await outOfBuffer(c, p);
    const visuals = p.visuals.map((x, k) => (k === i ? next : x));
    c.db.setPost(p.id, {visuals, ...(p.status === 'scheduled' ? {status: 'planned' as const, bufferId: null} : {})});
    return next.usedFallback ? `A free graphic was made instead: ${next.error}` : 'New picture made.';
  },
  /** Changes the words inside a graphic */
  async editGraphic(c, a) {
    const p = need(c, a.id), i = Number(a.index) || 0, v = p.visuals[i];
    if (!v || !['graphic', 'video', 'photo'].includes(v.kind)) throw new Error('This picture has no text to change.');
    const draft: Visual = {...v, data: a.data, alt: String(a.alt || v.alt), file: undefined};
    const bad = visualProblems([draft], p.texts.length, p.topic);
    if (bad.length) throw new Error(bad.join(', '));
    const next = await makeVisual({db: c.db, s: c.s, handle: handleOf(c), paid: false}, p, draft, i);
    await outOfBuffer(c, p);
    return save(c, p, {visuals: p.visuals.map((x, k) => (k === i ? next : x))});
  },
  /** Puts an AI picture from the gallery on a post */
  async usePicture(c, a) {
    const p = need(c, a.id), m = c.db.sql.prepare('SELECT * FROM media WHERE id = ?').get(Number(a.media)) as any;
    if (!m) throw new Error('This picture does not exist.');
    if (p.texts.length > 1) throw new Error('Choose a single post, not a thread.');
    if (p.topic === 'politics' && m.topic !== 'politics') throw new Error('Political posts need a picture that was made for politics.');
    await outOfBuffer(c, p);
    const old = p.visuals[0];
    const fallback = old?.fallback ?? (old?.kind === 'graphic' ? {template: old.template!, data: old.data ?? {}, alt: old.alt} : {template: 'poster', data: {title: p.texts[0].split(/[.\n]/)[0].slice(0, 80)}, alt: p.texts[0].slice(0, 200)});
    const v: Visual = {kind: 'ai', aspect: m.aspect, prompt: m.prompt, style: m.style, alt: `AI-generated image: ${m.alt}`, fallback, file: m.file, provider: m.provider, model: m.model, costUsd: m.estUsd};
    c.db.setPost(p.id, {visuals: [v], format: 'image', ...(p.status === 'scheduled' ? {status: 'planned' as const, bufferId: null} : {})});
    return 'The picture is on the post.';
  },
  async settings(c, a) { c.s = Object.assign(c.s, changeSettings(c.s, a, Object.keys(PRICES))); c.db.log('info', 'settings changed'); return 'Saved. The next run uses the new settings.'; },

  async approveReply(c, a) { return (await approve(c, Number(a.id), String(a.text ?? ''))) === 'sent' ? 'Sent through Buffer.' : 'open-x'; },
  async rejectReply(c, a) { c.db.setEngagement(Number(a.id), {status: 'rejected'}); return 'Rejected.'; },
  async replyDone(c, a) { c.db.setEngagement(Number(a.id), {status: 'sent'}); return 'Marked as posted.'; },
  /** The like itself happens on X, with the owner's own click */
  async likeOpened(c, a) { const e = c.db.engagements('id = ?', Number(a.id))[0]; if (e?.action !== 'like') throw new Error('This is not a like.'); c.db.setEngagement(e.id, {status: 'sent'}); return 'X opens. Press "Like" there.'; },
  async saveProfile(c, a) { const t = String(a.text ?? '').trim(); if (t.length > 4000) throw new Error('Please keep it under 4000 letters.'); mkdirSync(DATA, {recursive: true}); if (t) writeFileSync(join(DATA, 'profile.md'), t + '\n'); else rmSync(join(DATA, 'profile.md'), {force: true}); return t ? 'Saved. New posts and comments may use these facts.' : 'Removed. No personal facts are used.'; },
  async addPost(c, a) { await addByHand(c.db, String(a.url ?? ''), String(a.text ?? '')); return 'Added. A reply is drafted in the next run.'; },
  async followers(c, a) { setFollowers(c.db, Number(a.count), 'entered by hand'); return 'Saved.'; },
};
