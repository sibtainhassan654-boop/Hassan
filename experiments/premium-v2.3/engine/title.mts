// Changes only the title of a YouTube post that waits in Buffer; video, text and time stay. Reads the post back.
// npx tsx engine/title.mts <town> [--send]      the title comes from <town>/post.json
import '../../../pipeline/lib/http';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {bufferFromEnv, postInput} from '../../../pipeline/publish/buffer';
const [town, send] = process.argv.slice(2), root = resolve(import.meta.dirname, '..');
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const mine = JSON.parse(readFileSync(`${root}/${town}/post.json`, 'utf8')).platforms.youtube, b = bufferFromEnv(), channel = (await b.channels()).channels.find((c) => c.platform === 'youtube')!;
const gql = async (query: string, variables: object) => { const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables})}); const j = await r.json(); if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 500)); return j.data; };
const mineNow = (await b.posts([channel.id])).filter((p) => p.status === 'scheduled' && p.text.toLowerCase().includes('#' + town)); if (mineNow.length !== 1) throw new Error(`expected one waiting post, found ${mineNow.length}`);
const id = mineNow[0].id, read = async () => (await gql('query($i:PostId!){post(input:{id:$i}){status dueAt schedulingType text assets{source ... on VideoAsset{video{durationMs}}} metadata{... on YoutubePostMetadata{title privacy}}}}', {i: id})).post;
const before = await read(); console.log('before', before.metadata.title, '|', before.dueAt, before.schedulingType, before.assets[0]?.video?.durationMs, 'ms'); console.log('new   ', mine.title, mine.title.length, 'signs'); if (send !== '--send') process.exit();
const {metadata} = postInput({channel, title: mine.title, text: before.text, dueAt: before.dueAt, uploadId: '', coverMs: 0, aiLabel: false});
const r = (await gql('mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on MutationError { message } } }', {i: {id, text: before.text, schedulingType: before.schedulingType, mode: 'customScheduled', dueAt: before.dueAt, metadata}})).editPost;
console.log(r.__typename, r.message ?? ''); const after = await read();
console.log('after ', after.metadata.title, '|', after.dueAt, after.schedulingType, after.assets[0]?.video?.durationMs, 'ms', '| video', after.assets[0]?.source?.split('?')[0] === before.assets[0]?.source?.split('?')[0] ? 'same' : 'CHANGED', '| text', after.text === before.text ? 'same' : 'CHANGED');
