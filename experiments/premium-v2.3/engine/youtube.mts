// YouTube through Buffer: puts the new film in first, takes the old waiting post out afterwards.
// npx tsx engine/youtube.mts <town> <id of the old post> [--send]
import '../../../pipeline/lib/http';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {bufferFromEnv, postInput} from '../../../pipeline/publish/buffer';
const [town, oldId, send] = process.argv.slice(2), root = resolve(import.meta.dirname, '..');
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const mine = JSON.parse(readFileSync(`${root}/${town}/post.json`, 'utf8')).platforms.youtube, b = bufferFromEnv(), channel = (await b.channels()).channels.find((c) => c.platform === 'youtube')!;
const old = (await b.posts([channel.id])).find((p) => p.id === oldId);
if (!old || old.status !== 'scheduled' || !old.text.toLowerCase().includes('#' + town)) throw new Error('old post not found, not waiting, or another town');
console.log('old', old.id, old.dueAt, old.text.slice(0, 60)); if (send !== '--send') process.exit();
const uploadId = await b.upload(`${root}/.work/posts/${town}-youtube.mp4`), base = postInput({channel, title: mine.title, text: mine.text, dueAt: old.dueAt!, uploadId, coverMs: 0, aiLabel: false});
let made = '';
for (const schedulingType of ['automatic', 'notification']) {
  const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query: 'mutation($input: CreatePostInput!) { createPost(input: $input) { __typename ... on PostActionSuccess { post { id status dueAt schedulingType } } ... on MutationError { message } } }', variables: {input: {...base, schedulingType}}})});
  const j = JSON.parse(await r.text()), x = j.data?.createPost; console.log(schedulingType, JSON.stringify(x ?? j.errors).slice(0, 400));
  if (x?.post) { made = schedulingType; break; }
}
if (!made) throw new Error('Buffer refused the new post, the old one stays');
await b.remove(oldId); console.log('old post deleted; new post:', made);
