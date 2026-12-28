// Reads the waiting posts of a town back from Buffer: what is really stored there. npx tsx engine/readback.mts <town>...
import '../../../pipeline/lib/http';
import {bufferFromEnv} from '../../../pipeline/publish/buffer';
process.env.BUFFER_API_KEY ??= 'proxy-injected';
const b = bufferFromEnv(), ch = (await b.channels()).channels, all = await b.posts(ch.map((c) => c.id));
for (const t of process.argv.slice(2)) for (const p of all.filter((p) => p.text.toLowerCase().includes('#' + t)).sort((x, y) => x.dueAt!.localeCompare(y.dueAt!))) {
  const r = await fetch('https://api.buffer.com', {method: 'POST', headers: {Authorization: `Bearer ${process.env.BUFFER_API_KEY}`, 'Content-Type': 'application/json'}, body: JSON.stringify({query: `query($i: PostId!){post(input:{id:$i}){status dueAt schedulingType assets{id type mimeType ... on VideoAsset{thumbnail video{durationMs width height fileSize thumbnailOffset}}} metadata{... on InstagramPostMetadata{type isAiGenerated} ... on TiktokPostMetadata{isAiGenerated} ... on YoutubePostMetadata{title type privacy isAiGenerated}}}}`, variables: {i: p.id}})});
  const j = JSON.parse(await r.text()), x = j.data?.post, a = x?.assets?.[0];
  if (!x) { console.log(p.id, JSON.stringify(j.errors).slice(0, 400)); continue; }
  console.log(ch.find((c) => c.id === p.channelId)!.platform.padEnd(9), new Date(x.dueAt).toLocaleString('de-DE', {timeZone: 'Europe/Berlin'}), x.status, x.schedulingType, a && `${(a.video?.durationMs / 1000).toFixed(1)} s ${a.video?.width}x${a.video?.height} ${Math.round(a.video?.fileSize / 1e6)} MB cover ${a.video?.thumbnailOffset}`, JSON.stringify(x.metadata), '|', p.text.slice(0, 50).replace(/\n/g, ' '), process.env.THUMB ? a?.thumbnail : '');
}
