// Everything the owner can do, for the dashboard and the command line alike
import {connect, emergencyStop, mode, type Ctx} from './engine.ts';
import {addByHand, approve, setFollowers} from './engage.ts';
import {draftProblems, fillCalendar} from './plan.ts';
import type {Post} from './db.ts';
import {berlin} from './time.ts';

const need = (c: Ctx, id: unknown): Post => {
  const p = c.db.getPost(Number(id));
  if (!p) throw new Error('This post does not exist.');
  return p;
};
async function outOfBuffer(c: Ctx, p: Post) {
  if (['published', 'sending'].includes(p.status)) throw new Error(p.status === 'published' ? 'This post is already online.' : 'This post is being sent right now. Try again in a minute.');
  if (p.status === 'scheduled' && p.bufferId) await c.buffer.remove(p.bufferId);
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
    // the owner's own edit may be personal; a changed fact is now the owner's responsibility
    const next = {...p, texts, personal: true, verified: p.verified === 'unverified' || !p.verified ? 'unverified' as const : p.verified};
    const problems = draftProblems(c.db, c.s, next, p.id);
    if (problems.some((x) => /too long|empty|too close|parts/.test(x))) throw new Error(problems.join(', '));
    await outOfBuffer(c, p);
    c.db.setPost(p.id, {texts, personal: true, problems, status: problems.length ? 'review' : 'planned', bufferId: null, error: null, ...(problems.length ? {dueAt: null} : {})});
    fillCalendar(c.db, c.s);
    return problems.length ? `Saved, but it stays in review: ${problems.join(', ')}` : 'Saved.';
  },
  async acceptPost(c, a) {
    const p = need(c, a.id);
    if (p.status !== 'review') throw new Error('This post is not in review.');
    const next = {...p, personal: true, verified: (p.sources ?? []).length ? 'confirmed' as const : 'opinion' as const};
    const hard = draftProblems(c.db, c.s, next, p.id);
    if (hard.length) throw new Error(`Please edit it first: ${hard.join(', ')}`);
    c.db.setPost(p.id, {status: 'planned', problems: [], verified: next.verified, personal: true, note: 'accepted by you'});
    fillCalendar(c.db, c.s);
    return 'Accepted.';
  },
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

  async approveReply(c, a) { return (await approve(c, Number(a.id), String(a.text ?? ''))) === 'sent' ? 'Sent through Buffer.' : 'open-x'; },
  async rejectReply(c, a) { c.db.setEngagement(Number(a.id), {status: 'rejected'}); return 'Rejected.'; },
  async replyDone(c, a) { c.db.setEngagement(Number(a.id), {status: 'sent'}); return 'Marked as posted.'; },
  async addPost(c, a) { addByHand(c.db, String(a.url ?? ''), String(a.text ?? '')); return 'Added. A reply is drafted in the next run.'; },
  async followers(c, a) { setFollowers(c.db, Number(a.count), 'entered by hand'); return 'Saved.'; },
};
