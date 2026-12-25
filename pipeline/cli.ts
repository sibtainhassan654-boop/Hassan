#!/usr/bin/env tsx
// npm run generate -- --city "Nürnberg" [--half-day|--one-day|--two-day]
//   [--christmas|--hidden-gems|--photography|--budget] [--lang en|de]
//   [--duration 75] [--preview] [--no-render] [--voiceover]
import * as turf from '@turf/turf';
import {Command} from 'commander';
import {existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import type {EpisodeData, Language, Stop, TourMode, TripLength} from '../src/types';
import {buildTimeline, FPS, MIN_SECONDS} from '../src/lib/timeline';
import {attributionMarkdown, caption, hashtags, narrationCues, scriptMarkdown, toSrt, toVtt} from './content/content';
import {buildStrings} from './content/i18n';
import {choosePhoto, defaultFocusY, downloadPhoto, photosOnDisk} from './media/commons';
import {cacheGlyphs, cacheTiles, padBbox, tilePadKm} from './map/tiles';
import {renderEpisode, renderPreviewFrames, renderThumbnail} from './render/render';
import {episodeId as episodeName} from './lib/episode';
import {forMode, loadOverrides, researchCity, slugify} from './research/itinerary';
import {synthesizeNarration} from './content/tts';
import {activeVoice, isKnownVoice} from './content/voices';
import {loadCopy, packageEpisode, publishedProblem} from './social/package';
import {applySpoken, finalRenderProblem} from './social/spoken';
import {attachClips} from './media/clips';

const program = new Command()
  .name('generate')
  .requiredOption('--city <name>', 'German city, town or village, e.g. "Nürnberg"')
  .option('--length <length>', 'half-day | one-day | two-day', 'one-day')
  .option('--half-day', 'half-day itinerary')
  .option('--one-day', 'one-day itinerary')
  .option('--two-day', 'two-day itinerary')
  .option('--mode <mode>', 'classic | hidden-gems | photography | christmas | budget', 'classic')
  .option('--christmas', 'Christmas markets focus')
  .option('--hidden-gems', 'hidden gems focus')
  .option('--photography', 'photography tour')
  .option('--budget', 'budget travel (free sights first)')
  .option('--lang <lang>', 'en | de', 'en')
  .option('--stops <n>', 'number of stops, 5 to 8: only as many as are really interesting (half-day and one-day)')
  .option('--duration <seconds>', 'target video length, 63–90 s (default 75, shorter with fewer stops)')
  .option('--preview', 'render a half-resolution preview MP4 + QA frames instead of the final video')
  .option('--preview-seconds <n>', 'with --preview: render only the first n seconds')
  .option('--frames', 'render QA still frames only')
  .option('--no-render', 'research + assets only, no video render')
  .option('--voiceover', 'add a TTS narration track (cloned voice or Kokoro for English, Piper for German; local and free, see README)')
  .option('--voice <voice>', 'English narration voice: qwen-ryan (or another Qwen voice), a cloned voice, a Kokoro voice (bm_daniel, …) or chatterbox; default: the narrator in voices/active.json', activeVoice())
  .option('--no-social', 'skip the Instagram / TikTok / YouTube packages')
  .option('--concurrency <n>', 'parallel browser tabs for rendering', '2')
  .parse();

const o = program.opts();
const length: TripLength = o.halfDay ? 'half-day' : o.twoDay ? 'two-day' : o.oneDay ? 'one-day' : o.length;
const mode: TourMode = o.christmas ? 'christmas' : o.hiddenGems ? 'hidden-gems' : o.photography ? 'photography' : o.budget ? 'budget' : o.mode;
const language: Language = o.lang === 'de' ? 'de' : 'en';
if (!['half-day', 'one-day', 'two-day'].includes(length)) throw new Error(`Unknown --length ${length}`);
if (!['classic', 'hidden-gems', 'photography', 'christmas', 'budget'].includes(mode)) throw new Error(`Unknown --mode ${mode}`);

const wantedStops = o.stops === undefined ? undefined : Number(o.stops);
if (wantedStops !== undefined && (!Number.isInteger(wantedStops) || wantedStops < 5 || wantedStops > 8)) throw new Error('--stops must be a whole number from 5 to 8.');
if (wantedStops !== undefined && length === 'two-day') throw new Error('--stops is for half-day and one-day tours. A two-day tour has 11 stops.');

const log = (s: string) => console.log(`\x1b[33m▸\x1b[0m ${s}`);
const ROOT = process.cwd();

async function main() {
  const t0 = Date.now();
  const citySlug = slugify(o.city);
  const episodeId = episodeName(o.city, mode, length, language);
  const isFinal = o.render !== false && !o.preview && !o.frames;
  if (isFinal) {
    // checked first: nothing is researched or recorded for a video that may not be finished
    const problem = publishedProblem(episodeId) ?? finalRenderProblem(episodeId, language, loadCopy(episodeId));
    if (problem) throw new Error(`Final render stopped. ${problem}`);
  }
  const pubRel = `episodes/${episodeId}`;
  const pubDir = join(ROOT, 'public', pubRel);
  const outDir = join(ROOT, 'output', episodeId);
  mkdirSync(pubDir, {recursive: true});
  mkdirSync(outDir, {recursive: true});
  const ov = forMode(loadOverrides(citySlug), mode);
  const stops = wantedStops ?? (length === 'one-day' ? ov.stopCount : undefined);
  // about 6 s per stop plus opening and ending
  const targetSeconds = Math.min(90, Math.max(MIN_SECONDS, Number(o.duration) || (stops ? 27 + 6 * stops : 75)));

  if (o.voiceover && language === 'en' && !isKnownVoice(o.voice)) throw new Error(`Voice "${o.voice}" not found. See: npm run voice -- list`);

  // 1) Research
  const r = await researchCity({city: o.city, mode, length, language, targetSeconds, stops, log});
  for (const w of r.warnings) console.warn(`  ⚠ ${w}`);

  // 2) Photos
  log('Sourcing licence-verified photos from Wikimedia Commons…');
  const before = join(pubDir, 'episode.json');
  const onDisk = photosOnDisk(join(ROOT, 'public'), existsSync(before) ? (JSON.parse(readFileSync(before, 'utf8')) as EpisodeData).stops : []);
  // collected in a new folder and swapped at the end, so an interrupted run never mixes up photos and credits
  const newPhotos = join(pubDir, 'photos.new');
  rmSync(newPhotos, {recursive: true, force: true});
  mkdirSync(newPhotos, {recursive: true});
  for (const s of r.stops) {
    if (s.kind === 'start') continue;
    const hints = (s as Stop & {_photo?: any})._photo;
    let info = null;
    try {
      const name = `${String(s.number).padStart(2, '0')}.jpg`;
      const rel = `${pubRel}/photos/${name}`;
      const have = hints?.override && onDisk.get(hints.override.replace(/_/g, ' '));
      if (have) {
        writeFileSync(join(newPhotos, name), have.bytes);
        const {focusY: _old, ...credit} = have.credit;
        const focusY = hints?.focusY ?? defaultFocusY(credit.width, credit.height);
        s.photo = {...credit, file: rel, ...(focusY === undefined ? {} : {focusY})};
        console.log(`  ✓ ${s.number}. ${s.name}: ${credit.title} (${credit.license}, already on disk)`);
        delete (s as Stop & {_photo?: unknown})._photo;
        continue;
      }
      info = await choosePhoto({
        override: hints?.override,
        p18: hints?.p18,
        category: hints?.category,
        coord: s.coord,
        nameHints: [s.name, ...(hints?.hints ?? [])].filter(Boolean),
        town: [o.city, r.displayName],
      });
      if (info) {
        s.photo = await downloadPhoto(info, join(newPhotos, name), rel);
        const focusY = hints?.focusY ?? defaultFocusY(s.photo.width, s.photo.height);
        if (focusY !== undefined) s.photo.focusY = focusY;
        console.log(`  ✓ ${s.number}. ${s.name}: ${info.title} (${info.license}, ${info.artist.slice(0, 40)})`);
      }
    } catch (e) {
      console.warn(`  ⚠ photo lookup failed for ${s.name}: ${String(e).slice(0, 120)}`);
      info = null;
    }
    if (!s.photo) {
      r.warnings.push(`No freely licensed photo found for "${s.name}" – card shows no photo.`);
      console.warn(`  ⚠ no licensed photo for ${s.name}`);
    }
    delete (s as Stop & {_photo?: unknown})._photo;
  }

  // 3) Map tiles + glyphs for offline, deterministic rendering
  log('Caching OpenFreeMap vector tiles for the route area…');
  const allCoords = r.legs.flatMap((l) => l.coords);
  const routeBbox = turf.bbox(turf.lineString(allCoords.length > 1 ? allCoords : [r.centre, r.centre])) as [number, number, number, number];
  const tiles = await cacheTiles({bbox: padBbox(routeBbox, tilePadKm(routeBbox)), outDir: join(pubDir, 'tiles')});
  await cacheGlyphs(join(ROOT, 'public', 'map-assets', 'fonts'));
  console.log(`  ✓ ${tiles.count} tiles (z9–${tiles.maxZoom})`);

  // 4) Totals
  const sights = r.stops.filter((s) => s.kind !== 'start');
  const distanceM = r.legs.reduce((a, l) => a + l.distanceM, 0);
  const walkMinutes = Math.round(r.legs.reduce((a, l) => a + l.durationS, 0) / 60);
  const visitMinutes = sights.reduce((a, s) => a + s.visitMinutes, 0);
  const lunch = r.schedule.find((x) => x.kind === 'food')?.minutes ?? 0;
  const paid = sights.filter((s) => s.entry?.status === 'paid');
  const foodDefault: Record<TripLength, [number, number]> = {'half-day': [10, 20], 'one-day': [20, 35], 'two-day': [45, 75]};

  const data: EpisodeData = {
    slug: episodeId,
    city: r.displayName,
    cityLocal: r.place.nameLocal,
    region: r.region,
    language,
    mode,
    length,
    center: r.centre,
    bbox: routeBbox,
    tilesPath: `${pubRel}/tiles`,
    tilesMaxZoom: tiles.maxZoom,
    glyphsPath: 'map-assets/fonts',
    stops: r.stops,
    legs: r.legs,
    totals: {
      stops: sights.length,
      distanceM,
      walkMinutes,
      visitMinutes,
      tripMinutes: walkMinutes + visitMinutes + lunch,
      entryFeesEur: paid.reduce((a, s) => a + (s.entry?.priceEur ?? 0), 0),
      unverifiedFees: sights.filter((s) => s.entry?.status === 'unknown' || (s.entry?.status === 'paid' && s.entry.priceEur === undefined)).length,
      foodEstimateEur: ov.foodEstimateEur?.[length] ?? foodDefault[length],
    },
    strings: buildStrings(language, mode, length, r.displayName),
    attribution: {
      map: '© OpenStreetMap contributors · OpenMapTiles · OpenFreeMap',
      routing: r.routingProvider.includes('openrouteservice') ? 'Routes: openrouteservice' : 'Routes: OSRM/FOSSGIS',
      photos: 'Photos: Wikimedia Commons',
    },
    targetSeconds,
    generatedAt: new Date().toISOString(),
  };

  // Own hook, overview and ending per episode (social/copy/<episode>.json)
  applySpoken(data, loadCopy(episodeId));

  // Own footage replaces the photo of its stop
  const clips = attachClips(data);
  if (clips) console.log(`  ✓ ${clips} own clip${clips === 1 ? '' : 's'} from public/${pubRel}/own`);

  // 5) Content files
  log('Writing research, route, script, subtitles, caption, hashtags, attribution…');
  let cues = narrationCues(data);
  if (o.voiceover) {
    const nar = await synthesizeNarration(data, join(pubDir, 'narration.wav'), o.voice);
    if (nar) {
      cues = nar.cues;
      data.speech = nar.speech; // from here on every scene is timed to the recorded voice
      data.narration = {file: `${pubRel}/narration.wav`, engine: nar.engine, segments: cues.map((c) => ({startFrame: Math.round(c.start * FPS), text: c.text}))};
    }
  }
  rmSync(join(pubDir, 'photos'), {recursive: true, force: true});
  renameSync(newPhotos, join(pubDir, 'photos'));
  writeFileSync(join(pubDir, 'episode.json'), JSON.stringify(data, null, 1));
  const routeGeo = {
    type: 'FeatureCollection',
    features: [
      ...r.legs.map((l, i) => ({
        type: 'Feature',
        properties: {leg: i + 1, from: r.stops[l.from].name, to: r.stops[l.to].name, distance_m: Math.round(l.distanceM), duration_s: Math.round(l.durationS), provider: l.provider},
        geometry: {type: 'LineString', coordinates: l.coords},
      })),
      ...r.stops.map((s) => ({type: 'Feature', properties: {number: s.number, name: s.name, kind: s.kind, visit_min: s.visitMinutes}, geometry: {type: 'Point', coordinates: s.coord}})),
    ],
  };
  writeFileSync(join(outDir, 'route.geojson'), JSON.stringify(routeGeo, null, 1));
  writeFileSync(join(outDir, 'research.json'), JSON.stringify({episode: data, research: {...r, place: r.place}}, null, 1));
  writeFileSync(join(outDir, 'script.md'), scriptMarkdown(data, cues));
  writeFileSync(join(outDir, 'subtitles.srt'), toSrt(cues));
  writeFileSync(join(outDir, 'subtitles.vtt'), toVtt(cues));
  writeFileSync(join(outDir, 'caption.txt'), caption(data, r));
  writeFileSync(join(outDir, 'hashtags.txt'), hashtags(data).join(' ') + '\n');
  writeFileSync(join(outDir, 'ATTRIBUTION.md'), attributionMarkdown(data, r));
  writeFileSync(
    join(outDir, 'itinerary.md'),
    [
      `# ${data.strings.summaryTitle}`,
      '',
      ...r.schedule.map((s) => `- **${s.time}** ${s.text} _(${s.minutes} min)_`),
      '',
      `Total: ${data.totals.stops} stops · ${(distanceM / 1000).toFixed(1)} km · ${walkMinutes} min walking · ${data.totals.tripMinutes} min incl. stops.`,
      ...(r.warnings.length ? ['', '## Warnings', ...r.warnings.map((w) => `- ${w}`)] : []),
    ].join('\n'),
  );

  // 6) Render
  if (o.render === false) {
    if (o.social !== false) await packageEpisode(episodeId, {video: false, covers: false, log});
    log(`Done (no render). Assets in output/${episodeId}`);
    return;
  }
  log('Rendering thumbnail…');
  await renderThumbnail(data, join(outDir, 'thumbnail.jpg'));
  const tl = buildTimeline(data);
  if (isFinal && tl.durationInFrames / FPS <= 62) throw new Error(`Final render stopped. The video would be ${(tl.durationInFrames / FPS).toFixed(1)} s long; it must be longer than 62 s. Raise --duration or --stops.`);
  if (o.frames || o.preview) {
    const picks = [
      Math.round(tl.segments[0].end * 0.3),
      tl.segments[0].end - 5,
      ...tl.segments.filter((s) => s.kind === 'travel').slice(0, 2).map((s) => Math.round((s.start + s.end) / 2)),
      ...tl.segments.filter((s) => s.kind === 'card').slice(0, 2).map((s) => s.start + 40),
      tl.segments.find((s) => s.kind === 'outro-stats')!.start + 60,
      tl.durationInFrames - 20,
    ];
    log(`Rendering ${picks.length} QA frames…`);
    mkdirSync(join(outDir, 'preview'), {recursive: true});
    await renderPreviewFrames(data, picks, join(outDir, 'preview'));
    if (o.frames) return;
  }
  const preview = Boolean(o.preview);
  const file = join(outDir, preview ? 'preview.mp4' : `${episodeId}.mp4`);
  log(`Rendering ${preview ? 'half-resolution preview' : 'final 1080×1920'} video (${(tl.durationInFrames / FPS).toFixed(1)} s, ${tl.durationInFrames} frames)…`);
  let last = -1;
  await renderEpisode({
    data,
    outFile: file,
    scale: preview ? 0.5 : 1,
    maxFrames: preview && o.previewSeconds ? Math.round(Number(o.previewSeconds) * FPS) : undefined,
    crf: preview ? 26 : 21, // 21 keeps a ~75 s 1080p episode well under GitHub's 100 MB file limit
    concurrency: Number(o.concurrency),
    audioFile: data.narration ? join(ROOT, 'public', data.narration.file) : undefined,
    onProgress: (p) => {
      const pct = Math.floor(p * 100);
      if (pct >= last + 5) {
        last = pct;
        process.stdout.write(`  ${pct}%\n`);
      }
    },
  });
  if (!preview && o.social !== false) {
    log('Preparing the Instagram, TikTok and YouTube packages…');
    await packageEpisode(episodeId, {log});
  }
  log(`Done in ${Math.round((Date.now() - t0) / 1000)} s → ${file}`);
}

main().catch((e) => {
  console.error('\n✖', e instanceof Error ? e.stack : e);
  process.exit(1);
});
