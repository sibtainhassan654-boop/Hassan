// npm run fish-samples: list licensed English voices and record one narration sample per chosen voice.
//   npm run fish-samples -- --list                     show candidate voices, record nothing
//   npm run fish-samples -- --voices <id>,<id>,...     record these voices
import {execFileSync} from 'node:child_process';
import {mkdirSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {Command} from 'commander';
import {FISH_MODEL, fishClient, fishSpeak} from '../../pipeline/lib/fish';

const o = new Command()
  .option('--list', 'only list voices')
  .option('--voices <ids>', 'comma-separated voice ids')
  .option('--text <text>', 'text to speak', "Only have one day in Germany? Follow this route. High above the old town stands a medieval castle, with one of the finest views in the city. Save this itinerary for your next trip.")
  .parse()
  .opts();

const client = fishClient();
if (o.list || !o.voices) {
  // Licensed = Fish Audio holds the rights from the voice owner. Community clones are left out on purpose.
  const r = await client.voices.search({licensed: true, language: 'en', page_size: 100, sort_by: 'task_count'});
  for (const v of r.items) console.log([v._id, v.title, v.tags.join(','), v.author.nickname, v.description.replace(/\s+/g, ' ').slice(0, 110)].join(' | '));
  console.log(`${r.items.length} licensed English voices`);
} else {
  const out = join(process.cwd(), 'output', 'voice-samples', 'fish-audio');
  mkdirSync(out, {recursive: true});
  console.log(`model: ${FISH_MODEL}`);
  for (const id of (o.voices as string).split(',')) {
    const v = await client.voices.get(id.trim());
    const sex = v.tags.find((t) => /^(fe)?male$/i.test(t))?.toLowerCase() ?? 'voice';
    const base = join(out, `${v.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}_${sex}`);
    writeFileSync(`${base}.raw.wav`, await fishSpeak(client, o.text, v._id));
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${base}.raw.wav`, '-af', 'loudnorm=I=-16:TP=-1.5', '-ar', '48000', `${base}.wav`]);
    rmSync(`${base}.raw.wav`);
    console.log(`✓ ${v.title} (${v._id}) → ${base}.wav`);
  }
}
