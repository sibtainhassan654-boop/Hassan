// Assembles one episode from an edit list: finished shots, map moves, titles, subtitles, sound.
import {Audio, Video} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {c, font, FPS, H, safe, W} from './theme';

export interface Cue {from: number; to: number; words: {text: string; gold?: boolean; from: number}[]}
export interface Shot {
  id: string; file: string; from: number; dur: number;
  /** how this shot comes in */
  enter?: 'cut' | 'strip' | 'fade' | 'ring' | 'push' | 'dip'; len?: number;
  /** centre of the ring, 0..1 */
  origin?: [number, number];
  map?: boolean;
  /** three pictures above each other: the station signature */
  panels?: {file: string; h: number}[];
}
export interface Title {from: number; dur: number; kicker?: string; name: string; note?: string}
export interface Edit {
  frames: number; audio: string; shots: Shot[]; titles: Title[]; cues: Cue[]; place: {from: number; to: number; town: string; country: string}[];
  tagline?: {from: number; dur: number}; summary?: {from: number; dur: number; heading: string; rows: {label: string; value: string}[]; entry: {k: string; v: string}[]};
  end?: {from: number; dur: number; ask: string; credits: string[]; creditsAt: number}; progress: {frame: number; stop: number}[]; progressTo: number; mapCredit: string; legs?: {from: number; dur: number; min: number; m: number; to: string}[];
}
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const out3 = Easing.out(Easing.cubic), io = Easing.bezier(0.6, 0, 0.2, 1);

/** Station signature: train, nameboard, station house. Each slides in from its own side, thin gold lines between them. */
const Strip: React.FC<{panels: {file: string; h: number}[]}> = ({panels}) => {
  const f = useCurrentFrame(); let y = 0;
  return (
    <AbsoluteFill>
      {panels.map((p, i) => {
        const top = y; y += p.h; const q = 1 - interpolate(f, [i * 5, i * 5 + 15], [0, 1], {...clamp, easing: out3});
        return <div key={p.file} style={{position: 'absolute', top, left: 0, width: W, height: p.h, overflow: 'hidden', transform: `translateX(${q * (i % 2 ? -100 : 100)}%)`, boxShadow: i ? `inset 0 4px 0 ${c.gold}` : undefined}}>
          <Video src={staticFile(p.file)} muted objectFit="cover" style={{width: W, height: p.h}} />
          {i ? <div style={{position: 'absolute', top: 0, left: 0, right: 0, height: 4, background: c.gold}} /> : null}
        </div>;
      })}
    </AbsoluteFill>
  );
};

const Picture: React.FC<{s: Shot; next?: Shot}> = ({s, next}) => {
  const f = useCurrentFrame(), L = s.len ?? 10, k = s.enter ?? 'cut';
  const p = k === 'cut' || k === 'strip' ? 1 : interpolate(f, [0, L], [0, 1], clamp);
  const [ox, oy] = s.origin ?? [0.5, 0.43];
  const ring = k === 'ring', r = ring ? 46 + 2150 * io(p) ** 1.6 : 0;
  const style: React.CSSProperties = ring ? {clipPath: `circle(${r}px at ${ox * W}px ${oy * H}px)`}
    : k === 'fade' ? {opacity: Easing.inOut(Easing.quad)(p)}
    : k === 'push' ? {opacity: interpolate(f, [0, 5], [0, 1], clamp), transform: `scale(${1.09 - 0.09 * out3(p)})`}
    : k === 'dip' ? {opacity: p} : {};
  // the picture leans in a little while the next one takes over, so the two moves join
  const leave = next && next.enter === 'push' ? interpolate(f, [next.from - s.from, next.from - s.from + 6], [1, 1.05], {...clamp, easing: Easing.in(Easing.quad)}) : 1;
  return (
    <>
      <AbsoluteFill style={style}><AbsoluteFill style={{transform: leave === 1 ? undefined : `scale(${leave})`}}>{s.panels ? <Strip panels={s.panels} /> : <Video src={staticFile(s.file)} muted objectFit="cover" style={{width: W, height: H, filter: s.map ? 'brightness(1.24)' : undefined}} />}</AbsoluteFill></AbsoluteFill>
      {ring && p < 1 ? <div style={{position: 'absolute', left: ox * W - r, top: oy * H - r, width: 2 * r, height: 2 * r, boxSizing: 'border-box', borderRadius: '50%', border: `${interpolate(p, [0, 1], [5, 16])}px solid ${c.gold}`, opacity: interpolate(p, [0.7, 1], [1, 0], clamp), boxShadow: '0 0 60px rgba(244,193,93,.45)'}} /> : null}
    </>
  );
};

const shade = 'linear-gradient(180deg, rgba(11,19,34,.16) 0px, rgba(11,19,34,.17) 480px, rgba(11,19,34,0) 760px, rgba(11,19,34,0) 1120px, rgba(11,19,34,.40) 1330px, rgba(11,19,34,.24) 1520px, rgba(11,19,34,.20) 1920px)';

/** Editorial location title: hairline draws, the name rises out of it. */
const Lower: React.FC<{t: Title}> = ({t}) => {
  const f = useCurrentFrame(), end = interpolate(f, [t.dur - 9, t.dur], [1, 0], clamp);
  const up = (d: number) => interpolate(f, [d, d + 13], [1, 0], {...clamp, easing: out3});
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 46, opacity: end}}>
      {t.name ? <div style={{overflow: 'hidden', paddingBottom: 14, marginTop: 8}}>
        <div style={{transform: `translateY(${up(4) * 110}%)`, fontFamily: font.display, fontWeight: 700, fontSize: t.name.length > 17 ? 78 : 88, lineHeight: 1.08, letterSpacing: '-0.01em', color: c.white, textShadow: '0 2px 5px rgba(11,19,34,.7), 0 0 34px rgba(11,19,34,.75), 0 0 70px rgba(11,19,34,.5)', textWrap: 'balance'}}>{t.name}</div>
      </div> : null}
      {t.note ? <div style={{opacity: 1 - up(13), fontFamily: font.body, fontWeight: 650, marginTop: t.name ? 0 : 34, fontSize: t.name ? 40 : 50, lineHeight: 1.26, textWrap: 'balance', color: c.white, textShadow: '0 1px 4px rgba(11,19,34,.9), 0 0 16px rgba(11,19,34,.9), 0 0 44px rgba(11,19,34,.7)'}}>{t.note}</div> : null}
    </div>
  );
};

/** Subtitles in phrases, two lines at most. Words that carry the story are gold. */
const Subtitles: React.FC<{cues: Cue[]}> = ({cues}) => {
  const f = useCurrentFrame(), q = cues.find((x) => f >= x.from && f < x.to);
  if (!q) return null;
  const a = interpolate(f, [q.from, q.from + 5], [0, 1], {...clamp, easing: out3}) * interpolate(f, [q.to - 4, q.to], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, bottom: safe.bottom + 14, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 8}px)`, fontFamily: font.body, fontWeight: 650, fontSize: 54, lineHeight: 1.24, letterSpacing: '-0.012em', color: c.white, textShadow: '0 2px 4px rgba(11,19,34,.75), 0 0 24px rgba(11,19,34,.8)', textWrap: 'balance'}}>
      {q.words.map((w, i) => <React.Fragment key={i}>{i ? ' ' : ''}<span style={{color: w.gold ? c.gold : undefined}}>{w.text}</span></React.Fragment>)}
    </div>
  );
};

/** Town and country from the first frame, then the walk as a gold line with seven stations. */
const Header: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), p = e.place.find((x) => f >= x.from && f < x.to);
  const first = e.progress[0]?.frame ?? 0, on = interpolate(f, [first - 12, first, e.progressTo - 8, e.progressTo], [0, 1, 1, 0], clamp);
  const now = interpolate(f, e.progress.map((x) => x.frame), e.progress.map((x) => x.stop), {...clamp, easing: Easing.inOut(Easing.quad)});
  const w = W - safe.left - safe.right, last = e.progress[e.progress.length - 1]?.stop ?? 7;  // as many dots as the town has stops
  return (
    <>
      {p ? <div style={{position: 'absolute', left: safe.left, top: safe.top - 6, opacity: interpolate(f, [p.from, p.from + (p.from ? 8 : 0.001), p.to - 8, p.to], [p.from ? 0 : 1, 1, 1, 0], clamp)}}>
        <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 92, lineHeight: 1, letterSpacing: '-0.015em', color: c.white, textShadow: '0 2px 6px rgba(11,19,34,.6), 0 0 40px rgba(11,19,34,.7)'}}>{p.town}</div>
        <div style={{fontFamily: font.body, fontWeight: 600, fontSize: 46, marginTop: 12, color: c.gold, textShadow: '0 1px 4px rgba(11,19,34,.9), 0 0 18px rgba(11,19,34,.9)'}}>{p.country}</div>
      </div> : null}
      <div style={{position: 'absolute', left: safe.left, top: safe.top + 12, width: w, height: 20, opacity: on}}>
        <div style={{position: 'absolute', top: 9, width: w, height: 3, background: 'rgba(245,241,232,.75)', boxShadow: '0 0 10px rgba(11,19,34,.65)'}} />
        <div style={{position: 'absolute', top: 8, width: (w * now) / last, height: 5, background: c.gold, boxShadow: '0 0 10px rgba(11,19,34,.6)'}} />
        {Array.from({length: last + 1}, (_, i) => <div key={i} style={{position: 'absolute', left: (w * i) / last - 9, top: 1, width: 19, height: 19, borderRadius: 10, boxSizing: 'border-box', border: `2.5px solid ${now >= i - 0.02 ? c.gold : 'rgba(245,241,232,.6)'}`, background: now >= i - 0.02 ? c.gold : c.navy}} />)}
      </div>
    </>
  );
};

const Tagline: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 20, opacity: interpolate(f, [dur - 8, dur], [1, 0], clamp), fontFamily: font.display, fontWeight: 700, fontSize: 71, lineHeight: 1.16, letterSpacing: '-0.015em', whiteSpace: 'nowrap', color: c.white, textShadow: '0 2px 6px rgba(11,19,34,.5), 0 2px 26px rgba(11,19,34,.8)'}}>
      {['One town. One day.', 'On foot from the station.'].map((x, i) => { const p = interpolate(f, [i * 56, i * 56 + 14], [0, 1], {...clamp, easing: out3}); return <div key={x} style={{opacity: p, transform: `translateY(${(1 - p) * 26}px)`, color: i === 1 ? c.gold : undefined}}>{x}</div>; })}
    </div>
  );
};

const Summary: React.FC<{s: NonNullable<Edit['summary']>}> = ({s}) => {
  const f = useCurrentFrame(), off = interpolate(f, [s.dur - 9, s.dur], [1, 0], clamp), p = (i: number) => interpolate(f, [8 + i * 7, 24 + i * 7], [0, 1], {...clamp, easing: out3});
  const cell = (r: {label: string; value: string}, i: number, size: number) => (
    <div key={r.label} style={{opacity: p(i), transform: `translateY(${(1 - p(i)) * 14}px)`}}>
      <div style={{fontFamily: font.body, fontWeight: 700, fontSize: size, lineHeight: 1.12, letterSpacing: '-0.02em', color: c.gold, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{r.value}</div>
      <div style={{fontFamily: font.body, fontWeight: 600, fontSize: 33, lineHeight: 1.3, color: c.white, whiteSpace: 'nowrap'}}>{r.label}</div>
    </div>);
  const rule = {borderTop: '2px solid rgba(244,193,93,.55)', marginTop: 20, paddingTop: 18} as const;
  return (
    <AbsoluteFill style={{opacity: off}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(11,19,34,.92) 0px, rgba(11,19,34,.9) 700px, rgba(11,19,34,0) 800px)', opacity: interpolate(f, [0, 10], [0, 1], clamp)}} />
      <div style={{position: 'absolute', left: safe.left, right: safe.right, top: 176}}>
        <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 80, lineHeight: 1.08, color: c.white, letterSpacing: '-0.012em'}}>{s.heading}</div>
        <div style={{...rule, display: 'grid', gridTemplateColumns: '.8fr 1.1fr 1.1fr', columnGap: 20}}>{s.rows.slice(0, 3).map((r, i) => cell(r, i, 68))}</div>
        <div style={{...rule, display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 20}}>{s.rows.slice(3, 5).map((r, i) => cell(r, i + 3, 54))}</div>
        <div style={{...rule, opacity: p(6)}}>{s.entry.map((x) => <div key={x.k} style={{fontFamily: font.body, fontWeight: 500, fontSize: 32, lineHeight: 1.38, color: c.white}}><span style={{color: c.gold, fontWeight: 700}}>{x.k}</span> {x.v}</div>)}</div>
      </div>
    </AbsoluteFill>
  );
};

/** Closing identity: the route becomes the line under the name, then the people whose pictures made the film. */
const End: React.FC<{e: NonNullable<Edit['end']>; stops: number}> = ({e, stops}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 12], [0, 1], {...clamp, easing: out3}) * interpolate(f, [e.dur - 7, e.dur - 1], [1, 0], clamp);
  const cr = interpolate(f, [e.creditsAt, e.creditsAt + 10], [0, 1], {...clamp, easing: out3});
  return (
    <AbsoluteFill style={{opacity: a}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(11,19,34,.55) 0px, rgba(11,19,34,.30) 700px, rgba(11,19,34,.10) 800px, rgba(11,19,34,.80) 1000px, rgba(11,19,34,.80) 1430px, rgba(11,19,34,.2) 1650px)', opacity: cr}} />
      <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 20}}>
        <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 124, lineHeight: 1, color: c.white, letterSpacing: '-0.015em', textShadow: '0 2px 30px rgba(11,19,34,.65)'}}>Stationwalk</div>
        <svg width="660" height="34" viewBox="0 0 660 34" style={{display: 'block', marginTop: 20}}>
          <path d="M8 17 H652" stroke={c.gold} strokeWidth="4" strokeLinecap="round" strokeDasharray="644" strokeDashoffset={644 * (1 - interpolate(f, [6, 34], [0, 1], {...clamp, easing: io}))} />
          {Array.from({length: stops + 1}, (_, i) => <circle key={i} cx={8 + (644 * i) / stops} cy="17" r={i === 0 || i === stops ? 9 : 6} fill={c.gold} opacity={interpolate(f, [6 + i * 4, 9 + i * 4], [0, 1], clamp)} />)}
        </svg>
        <div style={{fontFamily: font.body, fontWeight: 600, fontSize: 46, lineHeight: 1.3, marginTop: 22, color: c.white, textShadow: '0 1px 14px rgba(11,19,34,.85)', opacity: interpolate(f, [22, 34], [0, 1], clamp)}}>{e.ask.split('|').map((x, i) => <div key={i}>{x}</div>)}</div>
      </div>
      <div style={{position: 'absolute', left: safe.left, right: safe.right, bottom: safe.bottom + 6, opacity: cr, fontFamily: font.body, fontWeight: 500, fontSize: 27, lineHeight: 1.42, color: c.white}}>{e.credits.map((x, i) => <div key={i} style={i ? undefined : {fontWeight: 700, color: c.gold}}>{x}</div>)}</div>
    </AbsoluteFill>
  );
};

/** While the map shows a leg: how long, how far, where to. */
const Leg: React.FC<{l: NonNullable<Edit['legs']>[number]}> = ({l}) => {
  const f = useCurrentFrame(), o = interpolate(f, [8, 18, l.dur - 7, l.dur], [0, 1, 1, 0], clamp), y = (1 - interpolate(f, [8, 22], [0, 1], {...clamp, easing: out3})) * 16;
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 58, opacity: o, transform: `translateY(${y}px)`, fontFamily: font.body, color: c.white, textShadow: '0 1px 4px rgba(11,19,34,.9), 0 0 24px rgba(11,19,34,.9)'}}>
      <span style={{fontWeight: 700, fontSize: 76, letterSpacing: '-0.02em', color: c.gold, fontVariantNumeric: 'tabular-nums'}}>{l.min} min</span>
      <span style={{fontWeight: 600, fontSize: 44, marginLeft: 22, fontVariantNumeric: 'tabular-nums'}}>{l.m} m</span>
      <div style={{fontWeight: 600, fontSize: 40, lineHeight: 1.2}}>to {l.to}</div>
    </div>
  );
};

export const Episode: React.FC<{edit: Edit}> = ({edit}) => (
  <AbsoluteFill style={{backgroundColor: c.navy}}>
    {edit.shots.map((s, i) => {
      const next = edit.shots[i + 1];
      // a shot stays under the next one until that has fully arrived
      const hold = next && next.enter && next.enter !== 'cut' ? (next.len ?? 10) + 1 : 0;
      return <Sequence key={s.id} from={s.from} durationInFrames={s.dur + hold} premountFor={20}><Picture s={s} next={next} /></Sequence>;
    })}
    <AbsoluteFill style={{background: shade}} />
    <Header e={edit} />
    {edit.tagline ? <Sequence from={edit.tagline.from} durationInFrames={edit.tagline.dur}><Tagline dur={edit.tagline.dur} /></Sequence> : null}
    {edit.titles.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.dur}><Lower t={t} /></Sequence>)}
    {(edit.legs ?? []).map((l) => <Sequence key={l.from} from={l.from} durationInFrames={l.dur}><Leg l={l} /></Sequence>)}
    {edit.summary ? <Sequence from={edit.summary.from} durationInFrames={edit.summary.dur}><Summary s={edit.summary} /></Sequence> : null}
    {edit.end ? <Sequence from={edit.end.from} durationInFrames={edit.end.dur}><End e={edit.end} stops={edit.progress[edit.progress.length - 1]?.stop ?? 7} /></Sequence> : null}
    <Subtitles cues={edit.cues} />
    {/* the map data must be named while the map is on screen; everything else is named at the end */}
    {edit.shots.filter((x) => x.map).map((x) => <Sequence key={x.id} from={x.from} durationInFrames={x.dur}><div style={{position: 'absolute', left: safe.left, right: safe.right, top: H - safe.bottom + 16, textAlign: 'center', fontFamily: font.body, fontWeight: 500, fontSize: 24, color: 'rgba(245,241,232,.82)', textShadow: '0 1px 6px rgba(11,19,34,.9)'}}>{edit.mapCredit}</div></Sequence>)}
    {edit.audio ? <Audio src={staticFile(edit.audio)} /> : null}
  </AbsoluteFill>
);
export const seconds = (s: number) => Math.round(s * FPS);
