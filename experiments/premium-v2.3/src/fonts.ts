// Barlow Condensed (OFL): the letters of station signs. Only V2.3 uses it.
import '../../../src/fonts';
import {continueRender, delayRender, staticFile} from 'remotion';
const h = delayRender('barlow');
Promise.all([600, 700, 800].map((w) => new FontFace('Barlow Condensed', `url(${staticFile(`fonts/barlow-condensed-latin-${w}-normal.woff2`)}) format('woff2')`, {weight: String(w)}).load().then((f) => document.fonts.add(f)))).then(() => continueRender(h));
