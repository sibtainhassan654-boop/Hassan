// Puts the owner's cover on a post that waits in Buffer (Instagram, TikTok). Same film, same text, same time.
// The cover becomes the last 0.7 s of the film and Buffer is told to use that moment as the cover.
// npx tsx engine/cover.mts <slug> <tag> <instagram|tiktok> <film.mp4> [--send]
import '../../../pipeline/lib/http';
import {execFileSync} from 'node:child_process';
import {existsSync, mkdirSync, rmSync} from 'node:fs';
import {resolve} from 'node:path';
import {bufferFromEnv, postInput} from '../../../pipeline/publish/buffer';
import type {Platform} from '../../../pipeline/social/types';
const [slug, tag, platform, film, send] = process.argv.slice(2) as [string, string, Platform, string, string], root = resolve(import.meta.dirname, '..'), cover = `${root}/covers/final/${slug}.jpg`;
if (!existsSync(cover) || !existsSync(film)) throw new Error('cover or film is missing: ' + slug);
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const gql = async (query: string, variables: object) => { const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables}), signal: AbortSignal.timeout(90000)}); const j = JSON.parse(await r.text()); if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 500)); return j.data; };
const b = bufferFromEnv(), channel = (await b.channels()).channels.find((c) => c.platform === platform)!;
const mine = (await b.posts([channel.id])).filter((p) => p.status === 'scheduled' && (p.text.toLowerCase().match(/#[\p{L}\p{N}_]+/gu) ?? ([] as string[])).includes('#' + tag));
if (mine.length !== 1) throw new Error(`expected one waiting ${tag} post on ${platform}, found ${mine.length}`);
const o = mine[0]; if (Date.parse(o.dueAt!) < Date.now() + 15 * 6e4) throw new Error('due too soon, nothing changed');
const now = (await gql('query($i: PostId!) { post(input: {id: $i}) { assets { ... on VideoAsset { video { durationMs } } } metadata { ... on InstagramPostMetadata { isAiGenerated } ... on TiktokPostMetadata { isAiGenerated } } } }', {i: o.id})).post;
const sec = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', film]).toString()), live = now.assets[0].video.durationMs / 1000;
if (Math.abs(live - sec) > 1.2) throw new Error(`the film here (${sec} s) is not the one in Buffer (${live} s)`);
console.log(slug, platform, o.id, o.dueAt, `film ${sec.toFixed(1)} s, in Buffer ${live} s, AI label ${now.metadata.isAiGenerated}`); if (send !== '--send') process.exit();
mkdirSync(`${root}/.work/posts`, {recursive: true}); const out = `${root}/.work/posts/${slug}-${platform}-cover.mp4`;
execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', film, '-loop', '1', '-framerate', '30', '-t', '0.7', '-i', cover, '-f', 'lavfi', '-t', '0.7', '-i', 'anullsrc=r=48000:cl=stereo', '-filter_complex', '[1:v]scale=1080:1920:out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,fps=30[c];[0:v]setsar=1,fps=30,format=yuv420p[f];[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[f][a0][c][2:a]concat=n=2:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-maxrate', '12000k', '-bufsize', '18000k', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out]);
const total = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out]).toString()), coverMs = Math.round((total - 0.3) * 1000), uploadId = await b.upload(out);
const {channelId, needsApproval, ...input} = postInput({channel, title: '', text: o.text, dueAt: o.dueAt!, uploadId, coverMs, aiLabel: now.metadata.isAiGenerated}); void channelId; void needsApproval;
const r = (await gql('mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on PostActionSuccess { post { id status dueAt text } } ... on MutationError { message } } }', {i: {id: o.id, ...input}})).editPost;
if (!r.post) throw new Error(`not changed: ${r.__typename} ${r.message}`);
console.log('done', r.post.status, r.post.dueAt === o.dueAt || Date.parse(r.post.dueAt) === Date.parse(o.dueAt!) ? 'time same' : 'TIME CHANGED', r.post.text.trim() === o.text.trim() ? 'text same' : 'TEXT CHANGED', 'cover at', coverMs); rmSync(out);
