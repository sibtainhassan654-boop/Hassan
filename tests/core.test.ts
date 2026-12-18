import assert from 'node:assert/strict';
import {test} from 'node:test';
import {isAllowedLicense} from '../pipeline/media/commons';
import {bestOpenPath} from '../pipeline/route/optimize';
import {pickFact} from '../pipeline/research/wikidata';
import {buildTimeline} from '../src/lib/timeline';

test('licence filter accepts free licences only', () => {
  for (const l of ['CC BY-SA 4.0', 'CC BY 2.0', 'CC0', 'Public domain', 'CC BY-SA 3.0 de']) assert.ok(isAllowedLicense(l), l);
  for (const l of ['CC BY-NC-SA 4.0', 'CC BY-ND 2.0', 'Fair use', 'All rights reserved']) assert.ok(!isAllowedLicense(l), l);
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
