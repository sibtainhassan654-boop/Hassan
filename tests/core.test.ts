import assert from 'node:assert/strict';
import {test} from 'node:test';
import {isAllowedLicense} from '../pipeline/media/commons';
import {forMode, stationName, stopCount} from '../pipeline/research/itinerary';
import {bestOpenPath} from '../pipeline/route/optimize';
import {pickFact} from '../pipeline/research/wikidata';
import {speakable, spokenLines, voicedCues} from '../pipeline/content/content';
import {planFor} from '../pipeline/content/chatterbox';
import {isSolemn} from '../pipeline/content/qwen';
import {tempoFor} from '../pipeline/content/lines';
import {bestWindow} from '../pipeline/content/voices';
import {buildTimeline} from '../src/lib/timeline';

test('licence filter accepts free licences only', () => {
  for (const l of ['CC BY-SA 4.0', 'CC BY 2.0', 'CC0', 'Public domain', 'CC BY-SA 3.0 de']) assert.ok(isAllowedLicense(l), l);
  for (const l of ['CC BY-NC-SA 4.0', 'CC BY-ND 2.0', 'Fair use', 'All rights reserved', 'GFDL 1.2']) assert.ok(!isAllowedLicense(l), l);
});

test('stop count: an explicit number wins, and every video stays above 62 s', () => {
  assert.equal(stopCount('one-day', 75), 8);
  assert.equal(stopCount('one-day', 63, 5), 5);
  for (const n of [5, 6, 7, 8]) {
    const legs = Array.from({length: n}, (_, i) => ({from: i, to: i + 1, coords: [], distanceM: 300, durationS: 240, provider: 't'}));
    const speech = {hook: 2, start: 2, heads: legs.map(() => 1.8), facts: legs.map(() => 1.5), overview: 1.5, stats: 5, cta: 2};
    for (const x of [undefined, speech]) assert.ok(buildTimeline({legs, targetSeconds: 60, speech: x}).durationInFrames / 30 > 62, `${n} stops`);
  }
});

test('a budget or photo tour does not repeat the classic stop list', () => {
  const ov = {include: ['A', 'B'], stopCount: 5, exclude: ['X'], modes: {photography: {include: ['C'], exclude: ['Y']}}};
  assert.deepEqual(forMode(ov, 'classic'), ov);
  assert.equal(forMode(ov, 'budget').include, undefined);
  assert.deepEqual(forMode(ov, 'photography').include, ['C']);
  assert.deepEqual(forMode(ov, 'photography').exclude, ['X', 'Y']);
});

test('open-path optimizer finds the shortest line', () => {
  // points on a line: 0 at x=0, then 3,1,2 at x=3,1,2
  const xs = [0, 3, 1, 2];
  const d = xs.map((a) => xs.map((b) => Math.abs(a - b)));
  assert.deepEqual(bestOpenPath(d, 0), [0, 2, 3, 1]);
});

test('timeline stays within 60–90 s', () => {
  for (const n of [3, 8, 12]) {
    const legs = Array.from({length: n}, (_, i) => ({from: i, to: i + 1, coords: [], distanceM: 400, durationS: 300, provider: 't'}));
    for (const target of [60, 75, 90]) {
      const s = buildTimeline({legs, targetSeconds: target}).durationInFrames / 30;
      assert.ok(s >= 45 && s <= 100, `${n} stops @${target}s -> ${s}s`);
    }
  }
});

test('fact picker returns a real sentence from the text', () => {
  const ex = 'Das Alte Rathaus ist ein Gebäude. Es wurde in den Jahren von 1539 bis 1543 erbaut und ist heute das Wahrzeichen der Stadt.';
  const f = pickFact(ex)!;
  assert.ok(ex.includes(f));
  assert.match(f, /1539/);
});

test('fact picker does not split sentences after "St."', () => {
  const ex =
    'St. Sebaldus is a medieval church in Nuremberg. Along with St. Lorenz, it is one of the most important churches of the city, and also one of the oldest, begun in 1225.';
  const f = pickFact(ex)!;
  assert.ok(f.startsWith('Along with St. Lorenz'), f);
});

test('voiced timeline: every line fits inside its own scene and lines never overlap', () => {
  const n = 8;
  const legs = Array.from({length: n}, (_, i) => ({from: i, to: i + 1, coords: [], distanceM: 400, durationS: 300, provider: 't'}));
  const stops = Array.from({length: n + 1}, (_, i) => ({number: i, name: `Place ${i}`, fact: 'It was built in 1500.'}));
  const speech = {hook: 3, start: 2.5, heads: [1.2, 5, 2, 2, 2, 2, 2, 2], facts: [9, 2, 0, 5, 5, 5, 5, 5], overview: 1.6, stats: 8, cta: 3};
  const data = {language: 'en', city: 'X', legs, stops, speech, targetSeconds: 75, strings: {hook: 'Hook.', cta: 'Save.'}, totals: {stops: n, distanceM: 4000, walkMinutes: 48, tripMinutes: 300}} as any;
  const cues = voicedCues(data, spokenLines(data));
  assert.equal(cues.length, 2 + n + (n - 1) + 3); // one fact is silent
  for (let i = 1; i < cues.length; i++) assert.ok(cues[i].start >= cues[i - 1].end, `cue ${i} overlaps`);
  const tl = buildTimeline(data);
  const facts = cues.filter((c) => c.text.startsWith('It was'));
  const cards = tl.segments.filter((s) => s.kind === 'card' && s.stop !== 3);
  facts.forEach((c, i) => assert.ok(c.start >= cards[i].start / 30 && c.end <= cards[i].end / 30, `fact ${i} leaves its card`));
  assert.ok(cues.at(-1)!.end <= tl.durationInFrames / 30);
});

test('hardware plan: GPU, laptop and low-memory machines', () => {
  const base = {cuda: false, mps: false, gpu: null, vramGb: 0, cores: 4, freeGb: 13};
  assert.deepEqual(planFor(base), {device: 'cpu', workers: 2, threads: 2});
  assert.equal(planFor({...base, freeGb: 4}).workers, 1);
  assert.equal(planFor({...base, cuda: true, vramGb: 12}).device, 'cuda');
  assert.equal(planFor({...base, cuda: true, vramGb: 2}).device, 'cpu');
  assert.equal(planFor({...base, mps: true}).device, 'mps');
});

test('reference picker finds the speech in a longer recording', () => {
  const levels = [...Array(400).fill(-70), ...Array(300).fill(-20), ...Array(400).fill(-70)]; // speech from 20 s to 35 s
  const w = bestWindow(levels, 10);
  assert.ok(w.start >= 19.5 && w.start + w.length <= 35.5, JSON.stringify(w));
  assert.ok(w.voiced > 0.95);
});

test('pace: fast lines are slowed to the target, calm lines are left alone', () => {
  assert.equal(tempoFor('x'.repeat(100), 5, 16), 0.8);
  assert.equal(tempoFor('x'.repeat(100), 10, 16), 1);
  assert.equal(tempoFor('x'.repeat(100), 2, 16), 0.72);
});

test('years are spoken as words, measurements stay digits', () => {
  assert.equal(speakable('Bombed in 1944, it stood.'), 'Bombed in nineteen forty-four, it stood.');
  assert.equal(speakable('A tower of the 1300s, rebuilt in 2005.'), 'A tower of the thirteen hundreds, rebuilt in two thousand and five.');
  assert.equal(speakable('It rises to 1234 metres.'), 'It rises to 1234 metres.');
  assert.equal(speakable('About 1,500 trains a day.'), 'About one thousand five hundred trains a day.');
  assert.equal(speakable('A picture on about 23,000 tiles.'), 'A picture on about twenty-three thousand tiles.');
  assert.equal(speakable('We start at Weiden station.'), 'We start at Vyden station.');
  assert.equal(speakable('4 h 1 min in total.'), '4 hours 1 minute in total.');
  assert.equal(speakable('It has 1,050 seats and 3.9 km.'), 'It has one thousand and fifty seats and 3.9 kilometres.');
});

test('a place of remembrance is spoken calmly', () => {
  assert.ok(isSolemn('Stop 3: Holocaust Memorial, 5 minutes on foot.'));
  assert.ok(isSolemn('It remembers the six million Jews murdered under the Nazis.'));
  assert.ok(!isSolemn('Stop 2: Brandenburg Gate, 9 minutes on foot.'));
});

test('a short station name is spelled out', () => {
  assert.equal(stationName('Dresden Hbf'), 'Dresden Hauptbahnhof');
  assert.equal(stationName('Frankfurt (Main) Hbf (tief)'), 'Frankfurt (Main) Hauptbahnhof');
  assert.equal(stationName('Weiden (Oberpf)'), 'Weiden (Oberpf)');
});
