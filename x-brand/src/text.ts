// Text rules: X's own length count, duplicate detection, and the style checks every text must pass.
const seg = new Intl.Segmenter('en', {granularity: 'grapheme'});
const URL_RE = /https?:\/\/\S+/g;

/** Length as X counts it: links 23, emoji 2, most other letters 1 */
export function xLength(text: string): number {
  let n = 0;
  const rest = text.normalize('NFC').replace(URL_RE, () => { n += 23; return ''; });
  for (const {segment} of seg.segment(rest)) {
    if (/\p{Extended_Pictographic}|\p{Regional_Indicator}|\u20e3/u.test(segment)) { n += 2; continue; }
    for (const ch of segment) {
      const c = ch.codePointAt(0)!;
      n += c <= 0x10ff || (c >= 0x2000 && c <= 0x200d) || (c >= 0x2010 && c <= 0x201f) || (c >= 0x2032 && c <= 0x2037) ? 1 : 2;
    }
  }
  return n;
}

export const normal = (s: string) => s.toLowerCase().replace(URL_RE, ' ').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();

const STOP = new Set('a an the and or but of to in on at for with from by is are was were be been it its this that these those you your they their as not no if than then so do does can will just have has had what which who how when why about into more most one'.split(' '));
const words = (s: string) => normal(s).split(' ').filter((w) => w && !STOP.has(w));
function grams(s: string): Set<string> {
  const w = words(s);
  const out = new Set(w);
  for (let i = 0; i + 1 < w.length; i++) out.add(`${w[i]} ${w[i + 1]}`);
  return out;
}
/** 0 = nothing in common, 1 = the same text. Compares single words and word pairs. */
export function similarity(a: string, b: string): number {
  const [x, y] = [grams(a), grams(b)];
  if (!x.size || !y.size) return normal(a) === normal(b) ? 1 : 0;
  let hit = 0;
  for (const g of x) if (y.has(g)) hit++;
  return hit / (x.size + y.size - hit);
}
export const TOO_SIMILAR = 0.45;

const CLICHES: [RegExp, string][] = [
  [/\bgame[- ]?chang/i, 'game changer'], [/\bin today'?s (fast|digital|world)/i, "in today's world"], [/\bunlock(ing)? (your|the|new)/i, 'unlock your'],
  [/\bdelv(e|ing)\b/i, 'delve'], [/\blet that sink in\b/i, 'let that sink in'], [/\bhustle\b/i, 'hustle'], [/\b(dream big|believe in yourself|never give up|rise and grind)\b/i, 'motivational cliché'],
  [/\bfuture is (here|now)\b/i, 'the future is here'], [/\b(revolutioni[sz]|supercharge|skyrocket|elevate your|leverage)\w*/i, 'marketing word'],
  [/\bmost people don'?t (know|realize)/i, 'most people don\'t realize'], [/\b(it'?s|this is) not (just|only) [^.!?\n]{2,40}[.,;] ?(it'?s|but)\b/i, '"not just X, it\'s Y"'],
  [/\bhere'?s the (thing|kicker)\b/i, "here's the thing"], [/\u2014/, 'long dash'], [/\b(buckle up|mind[- ]?blow\w*|insane|wild ride)\b/i, 'hype word'], [/\b(testament to|tapestry|ever-evolving|seamless(ly)?)\b/i, 'AI-sounding phrase'],
];
// The account must not claim things that never happened to the owner.
const PERSONAL = [
  /\b(i|we)(?:'ve| have)? (?:just |once |recently |finally |accidentally |also |never |always )?(went|visited|built|learned|learnt|tried|spent|moved|worked|used|made|grew|earned|saved|lost|failed|met|asked|took|got|passed|studied|discovered|realized|started|quit|shipped|launched|tested|travell?ed|lived|been|done|seen|found|watched|saw|heard|attended|played|loved|cried|remembered|grew up)\b/i,
  /\bwhen (i|we) (was|were|first|moved|arrived|started)\b/i,
  /\bmy (first|last|trip|exam|professor|landlord|flatmate|roommate|friend|boss|client|startup|company|journey|semester|university|city|team|followers|morning|workflow|setup|job)\b/i,
  /\b(last (week|month|year|night)|yesterday),? (i|we)\b/i,
];

export function styleProblems(text: string, o: {personalOk?: boolean} = {}): string[] {
  const out: string[] = [];
  for (const [re, name] of CLICHES) if (re.test(text)) out.push(`worn-out phrase: ${name}`);
  if (!o.personalOk && PERSONAL.some((re) => re.test(text))) out.push('claims a personal experience that is not in your profile facts');
  if ((text.match(/(^|\s)#\w/g) ?? []).length > 1) out.push('more than one hashtag');
  if ((text.match(/\p{Extended_Pictographic}/gu) ?? []).length > 2) out.push('too many emoji');
  if (/(^|\s)@\w/.test(text)) out.push('mentions another account: not allowed in automatic posts');
  if (/\b(follow me|like and (retweet|repost)|rt if|comment ["“]?\w+["”]? (and|to)|link in bio)\b/i.test(text)) out.push('engagement bait');
  return out;
}

const GENERIC = /^(great|amazing|awesome|nice|love (this|it)|so true|well said|this|exactly|agreed?|totally|100%|absolutely|good point|interesting|thanks for sharing|fantastic|brilliant|spot on|couldn'?t agree)\b/i;
export function replyProblems(text: string, original: string, o: {personalOk?: boolean} = {}): string[] {
  const out = styleProblems(text, o).filter((p) => !p.startsWith('mentions another'));
  if (xLength(text) > 280) out.push(`too long (${xLength(text)}/280)`);
  if (GENERIC.test(text.trim())) out.push('opens like a generic comment');
  if (words(text).length < 7) out.push('too short to add anything');
  if (/https?:\/\//.test(text)) out.push('has a link');
  const shared = words(original).filter((w) => w.length > 3);
  if (shared.length && !shared.some((w) => normal(text).includes(w.slice(0, 5)))) out.push('does not refer to the post');
  return out;
}
