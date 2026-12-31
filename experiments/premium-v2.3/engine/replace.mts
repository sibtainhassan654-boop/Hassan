// Puts a premium film into a post that already waits in Buffer: same day, same time, new video, text and cover.
// npx tsx engine/replace.mts <folder of the town> <platform> [--send]      without --send it only shows what would change
import '../../../pipeline/lib/http';
import {readFileSync, statSync} from 'node:fs';
import {resolve} from 'node:path';
import {bufferFromEnv, postInput} from '../../../pipeline/publish/buffer';
import type {Platform} from '../../../pipeline/social/types';

const [town, platform, ...rest] = process.argv.slice(2) as [string, Platform, ...string[]], root = resolve(import.meta.dirname, '..');
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const post = JSON.parse(readFileSync(`${root}/${town}/post.json`, 'utf8')), mine = post.platforms[platform], tag = mine.text.match(/#\w+/)[0].toLowerCase();
const file = `${root}/.work/posts/${town}-${platform}.mp4`, T = JSON.parse(readFileSync(`${root}/.work/${town === "frankfurt" ? "" : town + "/"}timing.json`, 'utf8'));
const gql = async (query: string, variables = {}) => {
  const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables}), signal: AbortSignal.timeout(90000)});
  const j = JSON.parse(await r.text()); if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 600)); return j.data;
};
const b = bufferFromEnv(), channel = (await b.channels()).channels.find((c) => c.platform === platform)!;
const old = (await b.posts([channel.id])).filter((p) => p.text.toLowerCase().match(/#[\p{L}\p{N}_]+/gu)?.includes(tag));
if (old.length !== 1) throw new Error(`expected one ${town} post on ${platform}, found ${old.length}`);
const o = old[0];
if (o.status !== 'scheduled' || Date.parse(o.dueAt!) < Date.now() + 10 * 6e4) throw new Error(`${o.id} is ${o.status}, due ${o.dueAt}: nothing changed`);
const coverMs = Math.round((T.total + 0.4) * 1000);
console.log(town, platform, 'post', o.id, 'due', o.dueAt, '| file', Math.round(statSync(file).size / 1e6), 'MB | cover at', coverMs, 'ms | text', mine.text.length, 'signs');
if (!rest.includes('--send')) process.exit();
const uploadId = await b.upload(file); console.log('uploaded', uploadId);
const {channelId, needsApproval, ...input} = postInput({channel, title: mine.title ?? '', text: mine.text, dueAt: o.dueAt!, uploadId, coverMs, aiLabel: platform !== 'youtube'}); void channelId; void needsApproval;
const r = (await gql('mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on PostActionSuccess { post { id status dueAt schedulingType text assets { id type mimeType } } } ... on MutationError { message } } }', {i: {id: o.id, ...input}})).editPost;
if (!r.post) throw new Error(`Buffer did not change the post: ${r.__typename} ${r.message}`);
const same = r.post.text.replace(/\s+/g, ' ').trim() === mine.text.replace(/\s+/g, ' ').trim();
console.log(r.post.id, r.post.status, r.post.dueAt, r.post.schedulingType, r.post.assets.map((a: any) => a.mimeType).join(), 'text', same ? 'as planned' : 'DIFFERENT', 'time', Date.parse(r.post.dueAt) === Date.parse(o.dueAt!) ? 'unchanged' : 'CHANGED');
