// Moves waiting posts of one platform by whole days, last one first. Nothing else about them may change.
// npx tsx engine/shift.mts <platform> <days> [--only <text in post>] [--before 2027-01-07] [--send]
import '../../../pipeline/lib/http';
import {bufferFromEnv} from '../../../pipeline/publish/buffer';
const [platform, days, ...rest] = process.argv.slice(2), only = rest.includes('--only') ? rest[rest.indexOf('--only') + 1] : '';
const before = rest.includes('--before') ? rest[rest.indexOf('--before') + 1] : '';
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const gql = async (query: string, variables = {}) => {
  const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query, variables}), signal: AbortSignal.timeout(60000)});
  const j = JSON.parse(await r.text()); if (j.errors) throw new Error(JSON.stringify(j.errors).slice(0, 500)); return j.data;
};
const F = 'id status dueAt schedulingType text assets { id mimeType ... on VideoAsset { video { durationMs fileSize thumbnailOffset } } } metadata { ... on YoutubePostMetadata { title type privacy madeForKids isAiGenerated category { categoryId title } } ... on InstagramPostMetadata { type shouldShareToFeed isAiGenerated } ... on TiktokPostMetadata { isAiGenerated } }';
const read = async (id: string) => (await gql(`query($i: PostId!) { post(input: {id: $i}) { ${F} } }`, {i: id})).post;
const rest_ = (p: any) => JSON.stringify({...p, dueAt: 0});
const b = bufferFromEnv(), ch = (await b.channels()).channels.find((c) => c.platform === platform)!;
const posts = (await b.posts([ch.id])).filter((p) => p.status === 'scheduled' && p.text.includes(only) && (!before || p.dueAt! < before)).sort((x, y) => y.dueAt!.localeCompare(x.dueAt!));
for (const p of posts) {
  const old = await read(p.id), due = new Date(Date.parse(old.dueAt) + Number(days) * 864e5).toISOString(), de = (d: string) => new Date(d).toLocaleString('de-DE', {timeZone: 'Europe/Berlin', dateStyle: 'short', timeStyle: 'short'});
  if (!rest.includes('--send')) { console.log('would move', de(old.dueAt), '->', de(due), old.metadata?.title ?? p.text.slice(0, 40)); continue; }
  const r = (await gql('mutation($i: EditPostInput!) { editPost(input: $i) { __typename ... on MutationError { message } } }', {i: {id: p.id, dueAt: due, mode: 'customScheduled', schedulingType: 'automatic'}})).editPost;
  if (r.__typename !== 'PostActionSuccess') throw new Error(`${p.id}: ${r.__typename} ${r.message}`);
  const now = await read(p.id), ok = Date.parse(now.dueAt) === Date.parse(due) && rest_(now) === rest_(old);
  console.log(ok ? 'moved ' : 'CHECK ', de(old.dueAt), '->', de(now.dueAt), now.metadata?.title ?? '', ok ? '' : `\n was ${rest_(old).slice(0, 700)}\n now ${rest_(now).slice(0, 700)}`);
  if (!ok) { console.log('stopped, the rest is untouched'); process.exit(1); }
}
