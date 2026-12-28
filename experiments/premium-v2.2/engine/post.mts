// Puts a premium film into the Buffer queue as a new post. Shows everything first, sends only with --send.
// npx tsx engine/post.mts <town> <platform> <due, ISO with zone> [--send]
import '../../../pipeline/lib/http';
import {readFileSync, statSync} from 'node:fs';
import {resolve} from 'node:path';
import {bufferFromEnv} from '../../../pipeline/publish/buffer';
import type {Platform} from '../../../pipeline/social/types';

const [town, platform, when, ...rest] = process.argv.slice(2) as [string, Platform, string, ...string[]], root = resolve(import.meta.dirname, '..');
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const mine = JSON.parse(readFileSync(`${root}/destinations/${town}/post.json`, 'utf8')).platforms[platform], T = JSON.parse(readFileSync(`${root}/.work/${town}/timing.json`, 'utf8'));
const file = `${root}/.work/posts/${town}-${platform}.mp4`, dueAt = new Date(when).toISOString(), de = (d: string) => new Date(d).toLocaleString('de-DE', {timeZone: 'Europe/Berlin', dateStyle: 'short', timeStyle: 'short'});
const b = bufferFromEnv(), channel = (await b.channels()).channels.find((c) => c.platform === platform)!, all = await b.posts([channel.id]), waiting = all.filter((p) => p.status === 'scheduled'), same = (a: string) => a.replace(/\s+/g, ' ').trim();
if (!channel.connected || channel.problem) throw new Error(`${platform}: ${channel.problem ?? 'not connected'}`);
if (Date.parse(dueAt) < Date.now() + 10 * 6e4) throw new Error('that time is over or too close');
if (all.some((p) => same(p.text) === same(mine.text))) throw new Error('this text is already in Buffer: nothing sent');
const day = waiting.filter((p) => de(p.dueAt!).slice(0, 8) === de(dueAt).slice(0, 8));
console.log(`${town} on ${platform} at ${de(dueAt)} | ${Math.round(statSync(file).size / 1e6)} MB | "${mine.title ?? ''}" | text ${mine.text.length} signs | waiting now: ${waiting.length}, same day: ${day.length}`);
if (!rest.includes('--send')) process.exit();
const uploadId = await b.upload(file); console.log('uploaded', uploadId);
console.log('created', await b.create({channel, title: mine.title ?? '', text: mine.text, dueAt, uploadId, coverMs: Math.round((T.total + 0.4) * 1000), aiLabel: platform !== 'youtube'}));
