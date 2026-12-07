// Fonts are bundled from npm (@fontsource, SIL OFL) – no network needed at render time.
import '@fontsource-variable/inter/index.css';
import '@fontsource-variable/playfair-display/index.css';
import '@fontsource-variable/playfair-display/wght-italic.css';
import {continueRender, delayRender} from 'remotion';

const FACES = [
  '400 32px "Inter Variable"',
  '800 32px "Inter Variable"',
  '700 32px "Playfair Display Variable"',
  'italic 500 32px "Playfair Display Variable"',
];

if (typeof document !== 'undefined') {
  const h = delayRender('Loading fonts');
  Promise.all(FACES.map((f) => document.fonts.load(f, 'AaÄöü€0123')))
    .then(() => document.fonts.ready)
    .then(() => continueRender(h))
    .catch(() => continueRender(h));
}
