// Makes the pictures and videos of a post. Order: free graphics are drawn here, AI images only within the budget, and a free graphic steps in when one fails.
import {existsSync, mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {basename, join} from 'node:path';
import {cardVisual} from './db.ts';
import type {Card, Db, Post, Visual} from './db.ts';
import {drawCard} from './cards.ts';
import {DATA, type Role, type Settings} from './config.ts';
import {book, budget, BudgetError, settle} from './images/budget.ts';
import {buildPrompt, DRAWN_ONLY, STYLES} from './images/prompt.ts';
import {ImageError, provider, type ImageProvider} from './images/provider.ts';
import {commonsPhoto} from './photo.ts';
import {browserPath, screenshot, shrink} from './render.ts';
import {framedHtml, pageHtml, TEMPLATE_INFO} from './templates.ts';
import {berlinDate} from './time.ts';
import {NEEDS_OK} from './plan.ts';
import {inspectImage} from './writer.ts';

export const MEDIA = join(DATA, 'media');
const MAX_IMAGE = 4.8 * 1024 * 1024; // X takes 5 MB
export {cardVisual};

/** Which of the daily roles a post fills */
export function roleOf(p: {visuals?: Visual[]; videoId?: number | null}): Role {
  const v = p.visuals?.[0];
  if (p.videoId) return 'analysis';
  if (!v) return 'text';
  if (v.kind === 'ai') return 'cinematic';
  if (v.kind === 'photo' || v.kind === 'video' || v.template === 'palette' || v.template === 'camera') return 'analysis';
  return 'graphic';
}
export const usesAi = (visuals: Visual[]) => visuals.some((v) => v.kind === 'ai' && !v.usedFallback);

/** The description that fits what is really shown */
export const altOf = (v: Visual) => (v.usedFallback && v.fallback ? v.fallback.alt : v.alt);
/** Everything that can be checked without making the picture */
export function visualProblems(visuals: Visual[], parts: number, topic: string): string[] {
  const out: string[] = [];
  const per = new Map<number, Visual[]>();
  for (const v of visuals) {
    const n = v.part ?? 0;
    per.set(n, [...(per.get(n) ?? []), v]);
    if (n >= parts) out.push(`a picture belongs to part ${n + 1}, which does not exist`);
    if (!v.alt?.trim()) out.push('a picture has no description for blind readers');
    if (!['16:9', '4:5', '1:1'].includes(v.aspect)) out.push(`unknown format "${v.aspect}"`);
    try {
      if (v.kind === 'graphic') pageHtml({template: v.template ?? '', data: v.data ?? {}, topic, aspect: v.aspect, handle: ''});
      else if (v.kind === 'ai') {
        if (!v.prompt?.trim()) throw new Error('the AI image has no idea to draw');
        buildPrompt(v.prompt, v.style ?? '', {topic});
        if (!v.fallback) throw new Error('the AI image has no free replacement');
        pageHtml({template: v.fallback.template, data: v.fallback.data, topic, aspect: v.aspect, handle: ''});
      } else if (v.kind === 'photo') { if (!v.commons) throw new Error('the photo has no file name'); } else if (v.kind !== 'video') throw new Error(`unknown kind of picture "${v.kind}"`);
    } catch (e) { out.push((e as Error).message); }
  }
  for (const list of per.values()) if (list.length > 4 || (list.some((v) => v.kind === 'video') && list.length > 1)) out.push('X takes up to four pictures or one video per post');
  return out;
}

export interface MakeOptions {
  db: Db; s: Settings; handle: string;
  /** false = never spend money, use the free graphic instead */ paid: boolean;
  images?: ImageProvider; inspect?: typeof inspectImage; http?: typeof fetch; say?: (l: string) => void;
}
const ext = (mime: string) => ({'image/png': 'png', 'image/webp': 'webp'}[mime] ?? 'jpg');

/** Draws a free graphic. Without a browser, the simple cards of the first version still work. */
async function graphic(template: string, data: Record<string, any>, topic: string, aspect: Visual['aspect'], handle: string, file: string) {
  if (browserPath()) return screenshot(pageHtml({template, data, topic, aspect, handle}), aspect, file);
  if (!['stat', 'list', 'idea'].includes(template)) throw new Error('No browser found. Install Edge or Chrome.');
  const name = basename(file, '.png');
  writeFileSync(file, readFileSync(drawCard({kind: template as Card['kind'], title: data.title, alt: '', ...data} as Card, topic, handle, name)));
}

/** One paid request. Booked before it is sent, settled afterwards. Throws BudgetError when a limit is reached. */
export async function generateImage(o: MakeOptions, r: {idea: string; style: string; aspect: Visual['aspect']; topic: string; purpose: string; postId: number | null; alt: string}): Promise<{file: string; usd: number; note: string}> {
  const {db, s} = o;
  const images = o.images ?? provider(s.images.provider);
  if (!images.ready()) throw new BudgetError('no key for the image service');
  const prompt = buildPrompt(r.idea, r.style, {topic: r.topic, aspect: r.aspect});
  const id = book(db, s, r.purpose, r.postId);
  mkdirSync(MEDIA, {recursive: true});
  try {
    const a = await images.generate({model: s.images.model, prompt, aspect: r.aspect}, o.http);
    settle(db, id, {status: 'ok', tokensIn: a.tokensIn, tokensOut: a.tokensOut, usd: a.usd});
    // the original file stays untouched: it carries the provider's own AI marks
    const file = join(MEDIA, `ai-${id}.${ext(a.mime)}`);
    writeFileSync(file, a.bytes);
    const usd = (db.sql.prepare('SELECT estUsd x FROM spend WHERE id = ?').get(id) as {x: number}).x;
    let note = '';
    if (s.images.inspect) {
      const seen = await (o.inspect ?? inspectImage)(s, file, r.idea).catch((e) => ({ok: false, reason: `could not be inspected: ${(e as Error).message}`}));
      if (!seen.ok) note = seen.reason;
    }
    db.sql.prepare('INSERT INTO media (at, file, kind, topic, aspect, prompt, style, provider, model, estUsd, alt, postId, note) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)')
      .run(new Date().toISOString(), basename(file), 'ai', r.topic, r.aspect, r.idea, r.style, images.name, s.images.model, usd, r.alt, r.postId, note || null);
    return {file: basename(file), usd, note};
  } catch (e) {
    if (e instanceof ImageError) settle(db, id, {status: e.charged ? 'failed' : 'refused', error: e.message});
    throw e;
  }
}

export async function makeVisual(o: MakeOptions, post: {id: number | string; topic: string}, v: Visual, index: number): Promise<Visual> {
  if (v.file && existsSync(join(MEDIA, v.file))) return v;
  if (v.template === 'clip') throw new Error('the edited clip is missing. Make the commentary on this video again');
  mkdirSync(MEDIA, {recursive: true});
  const name = `post-${post.id}-${index}-${Date.now().toString(36)}`;
  const out: Visual = {...v, assetId: undefined, error: undefined};
  if (v.kind === 'graphic') { out.file = `${name}.png`; await graphic(v.template!, v.data ?? {}, post.topic, v.aspect, o.handle, join(MEDIA, out.file)); return out; }
  if (v.kind === 'photo') {
    const p = await commonsPhoto(v.commons!, o.http);
    out.file = `${name}.png`; out.credit = p.credit;
    await screenshot(framedHtml({image: `data:${p.mime};base64,${p.bytes.toString('base64')}`, topic: post.topic, aspect: v.aspect, handle: o.handle, caption: v.data?.caption, note: `Photo: ${p.credit}`}), v.aspect, join(MEDIA, out.file));
    return out;
  }
  if (v.kind === 'video') {
    if (!o.s.video.enabled) throw new Error('animations are switched off');
    const {renderVideo} = await import('./video/render.ts');
    out.file = `${name}.mp4`; out.aspect = '4:5';
    // an own edit with a freely licensed photo: slow camera move, short lines of text, printed credit
    let photo: string | undefined;
    if (v.template === 'cinematic') {
      if (!v.commons) throw new Error('the cinematic edit has no photo');
      const p = await commonsPhoto(v.commons, o.http);
      photo = `data:${p.mime};base64,${p.bytes.toString('base64')}`; out.credit = p.credit;
    }
    await renderVideo({scene: v.template ?? 'steps', photo, credit: out.credit, data: v.data ?? {}, topic: post.topic, handle: o.handle, file: join(MEDIA, out.file)});
    return out;
  }
  // AI image
  try {
    if (!o.paid) throw new BudgetError('paid images are off for this step');
    const g = await generateImage(o, {idea: v.prompt!, style: v.style!, aspect: v.aspect, topic: post.topic, purpose: `post ${post.id}`, postId: Number(post.id) || null, alt: v.alt});
    if (g.note) throw new Error(`the picture did not pass the inspection: ${g.note}`);
    Object.assign(out, {file: g.file, provider: o.s.images.provider, model: o.s.images.model, costUsd: g.usd});
    const bytes = readFileSync(join(MEDIA, g.file)), mime = `image/${g.file.endsWith('png') ? 'png' : g.file.endsWith('webp') ? 'webp' : 'jpeg'}`;
    if (DRAWN_ONLY.includes(post.topic)) {
      // politics: the note is part of the picture, so that it survives screenshots
      out.file = `${name}.png`;
      await screenshot(framedHtml({image: `data:${mime};base64,${bytes.toString('base64')}`, topic: post.topic, aspect: v.aspect, handle: o.handle, caption: v.data?.caption, note: 'AI-generated illustration, not a photo'}), v.aspect, join(MEDIA, out.file));
    } else if (bytes.length > MAX_IMAGE) { out.file = `${name}.jpg`; writeFileSync(join(MEDIA, out.file), await shrink(bytes, mime, MAX_IMAGE)); }
    if (!/^AI-generated/i.test(out.alt)) out.alt = `AI-generated image: ${out.alt}`;
    return out;
  } catch (e) {
    if (!v.fallback) throw e;
    o.say?.(`post ${post.id}: free graphic instead of an AI image (${(e as Error).message})`);
    out.file = `${name}.png`; out.usedFallback = true; out.error = (e as Error).message.slice(0, 200);
    await graphic(v.fallback.template, v.fallback.data, post.topic, v.aspect, o.handle, join(MEDIA, out.file));
    return out;
  }
}

/** Prepares the pictures of the next posts. AI images: nearest posts first, as many as the budget allows today.
    A post whose AI image has to wait keeps waiting, unless it is due within "hurry" hours: then the free graphic is used. */
export async function prepareVisuals(o: MakeOptions, now = new Date(), days = 8, hurry = 30): Promise<{made: number; waiting: number; failed: number}> {
  const r = {made: 0, waiting: 0, failed: 0};
  const list = o.db.posts("status = 'planned' AND dueAt IS NOT NULL AND visuals <> '[]'").filter((p) => Date.parse(p.dueAt!) < now.getTime() + days * 864e5);
  // a graphic only stood in because the budget was used up: try the AI picture again while there is time
  for (const p of list) {
    if (!o.paid || Date.parse(p.dueAt!) < now.getTime() + hurry * 36e5 || !p.visuals.some((v) => v.usedFallback && !v.assetId && /limit of|budget/.test(v.error ?? ''))) continue;
    p.visuals = p.visuals.map((v) => (v.usedFallback && /limit of|budget/.test(v.error ?? '') ? {kind: v.kind, part: v.part, aspect: v.aspect, data: v.data, prompt: v.prompt, style: v.style, alt: v.alt, fallback: v.fallback} : v));
    o.db.setPost(p.id, {visuals: p.visuals});
  }
  // the owner should see the graphic of a political post before deciding. AI pictures for them are only made after the approval.
  for (const p of o.db.posts("status = 'review' AND visuals <> '[]'")) if (p.problems.length === 1 && p.problems[0] === NEEDS_OK && p.visuals.every((v) => v.kind !== 'ai')) list.push(p);
  for (const p of list) {
    if (p.visuals.every((v) => v.file && existsSync(join(MEDIA, v.file)))) continue;
    const ai = p.visuals.some((v) => v.kind === 'ai' && !v.file);
    if (ai && (!o.paid || budget(o.db, o.s, undefined, now).blocked) && Date.parse(p.dueAt!) > now.getTime() + hurry * 36e5) { r.waiting++; continue; }
    try {
      const visuals: Visual[] = [];
      for (const [i, v] of p.visuals.entries()) visuals.push(await makeVisual(o, p, v, i));
      o.db.setPost(p.id, {visuals, error: null}); r.made++;
    } catch (e) {
      r.failed++;
      o.db.setPost(p.id, {status: 'review', dueAt: null, problems: [`its picture could not be made: ${(e as Error).message}`]});
      o.db.log('error', `post ${p.id}: ${(e as Error).message}`);
    }
  }
  return r;
}
export const studioInfo = (db: Db, s: Settings) => ({styles: Object.fromEntries(Object.entries(STYLES).map(([k, v]) => [k, v.name])), templates: TEMPLATE_INFO, budget: budget(db, s), today: berlinDate(new Date())});
