#!/usr/bin/env tsx
// npm run social -- --episode bamberg [--no-video] [--no-covers]
// npm run social -- --all          every episode that has a finished video
import {Command} from 'commander';
import {existsSync, readdirSync} from 'node:fs';
import {join} from 'node:path';
import {packageEpisode} from './package';

const o = new Command()
  .name('social')
  .option('--episode <id...>', 'episode folder name(s), e.g. bamberg')
  .option('--all', 'every episode with a finished video')
  .option('--no-video', 'texts and covers only')
  .option('--no-covers', 'texts only')
  .parse()
  .opts();

const ids: string[] = o.all
  ? readdirSync(join(process.cwd(), 'output')).filter((d) => existsSync(join(process.cwd(), 'output', d, `${d}.mp4`)))
  : (o.episode ?? []);
if (!ids.length) throw new Error('Use --episode <id> or --all');
for (const id of ids) await packageEpisode(id, {video: o.video, covers: o.covers});
