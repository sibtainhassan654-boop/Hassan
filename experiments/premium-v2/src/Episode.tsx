// Assembles one episode from an edit list: finished shots, map moves, titles, subtitles, sound.
import {Audio, Video} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {c, font, FPS, H, safe, W} from './theme';

export interface Cue {from: number; to: number; words: {text: string; gold?: boolean; from: number}[]}
export interface Shot {
  id: string; file: string; from: number; dur: number;
  /** how this shot comes in */
  enter?: 'cut' | 'fade' | 'ring' | 'push' | 'dip'; len?: number;
  /** centre of the ring, 0..1 */
  origin?: [number, number];
}
export interface Title {from: number; dur: number; kicker?: string; name: string; note?: string}
export interface Edit {
  frames: number; audio: string; shots: Shot[]; titles: Title[]; cues: Cue[]; place: {from: number; to: number; town: string; country: string}[];
  tagline?: {from: number; dur: number}; summary?: {from: number; dur: number; heading: string; rows: {label: string; value: string}[]; note: string};
  end?: {from: number; dur: number; ask: string}; progress: {frame: number; stop: number}[]; progressTo: number; credits: string;
}
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const out3 = Easing.out(Easing.cubic), io = Easing.bezier(0.6, 0, 0.2, 1);

const Picture: React.FC<{s: Shot; next?: Shot}> = ({s, next}) => {
  const f = useCurrentFrame(), L = s.len ?? 10, k = s.enter ?? 'cut';
  const p = k === 'cut' ? 1 : interpolate(f, [0, L], [0, 1], clamp);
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
      <AbsoluteFill style={style}><AbsoluteFill style={{transform: leave === 1 ? undefined : `scale(${leave})`}}><Video src={staticFile(s.file)} muted objectFit="cover" style={{width: W, height: H, filter: s.file.startsWith('maps/') ? 'brightness(1.24)' : undefined}} /></AbsoluteFill></AbsoluteFill>
      {ring && p < 1 ? <div style={{position: 'absolute', left: ox * W - r, top: oy * H - r, width: 2 * r, height: 2 * r, boxSizing: 'border-box', borderRadius: '50%', border: `${interpolate(p, [0, 1], [5, 16])}px solid ${c.gold}`, opacity: interpolate(p, [0.7, 1], [1, 0], clamp), boxShadow: '0 0 60px rgba(244,193,93,.45)'}} /> : null}
    </>
  );
};

const shade = 'linear-gradient(180deg, rgba(11,19,34,.40) 0px, rgba(11,19,34,.34) 480px, rgba(11,19,34,0) 760px, rgba(11,19,34,0) 1120px, rgba(11,19,34,.36) 1330px, rgba(11,19,34,.30) 1520px, rgba(11,19,34,.34) 1920px)';

/** Editorial location title: hairline draws, the name rises out of it. */
const Lower: React.FC<{t: Title}> = ({t}) => {
  const f = useCurrentFrame(), end = interpolate(f, [t.dur - 9, t.dur], [1, 0], clamp);
  const up = (d: number) => interpolate(f, [d, d + 13], [1, 0], {...clamp, easing: out3});
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 46, opacity: end}}>
      <div style={{overflow: 'hidden', paddingBottom: 14, marginTop: 8}}>
        <div style={{transform: `translateY(${up(4) * 110}%)`, fontFamily: font.display, fontWeight: 700, fontSize: t.name.length > 17 ? 78 : 88, lineHeight: 1.08, letterSpacing: '-0.01em', color: c.white, textShadow: '0 2px 6px rgba(11,19,34,.55), 0 2px 30px rgba(11,19,34,.8)', textWrap: 'balance'}}>{t.name}</div>
      </div>
      {t.note ? <div style={{opacity: 1 - up(13), fontFamily: font.body, fontWeight: 600, fontSize: 38, lineHeight: 1.3, color: c.white, textShadow: '0 1px 4px rgba(11,19,34,.8), 0 1px 18px rgba(11,19,34,.95)'}}>{t.note}</div> : null}
    </div>
  );
};

/** Subtitles in phrases, two lines at most. Words that carry the story are gold. */
const Subtitles: React.FC<{cues: Cue[]}> = ({cues}) => {
  const f = useCurrentFrame(), q = cues.find((x) => f >= x.from && f < x.to);
  if (!q) return null;
  const a = interpolate(f, [q.from, q.from + 5], [0, 1], {...clamp, easing: out3}) * interpolate(f, [q.to - 4, q.to], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, bottom: safe.bottom + 14, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 8}px)`, fontFamily: font.body, fontWeight: 650, fontSize: 51, lineHeight: 1.24, letterSpacing: '-0.012em', color: c.white, textShadow: '0 2px 4px rgba(11,19,34,.75), 0 0 24px rgba(11,19,34,.8)', textWrap: 'balance'}}>
      {q.words.map((w, i) => <React.Fragment key={i}>{i ? ' ' : ''}<span style={{color: w.gold ? c.gold : undefined}}>{w.text}</span></React.Fragment>)}
    </div>
  );
};

/** Town and country from the first frame, then the walk as a gold line with seven stations. */
const Header: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), p = e.place.find((x) => f >= x.from && f < x.to);
  const first = e.progress[0]?.frame ?? 0, on = interpolate(f, [first - 12, first, e.progressTo - 8, e.progressTo], [0, 1, 1, 0], clamp);
  const now = interpolate(f, e.progress.map((x) => x.frame), e.progress.map((x) => x.stop), {...clamp, easing: Easing.inOut(Easing.quad)});
  const w = W - safe.left - safe.right;
  return (
    <>
      {p ? <div style={{position: 'absolute', left: safe.left, top: safe.top - 6, opacity: interpolate(f, [p.from, p.from + (p.from ? 8 : 0.001), p.to - 8, p.to], [p.from ? 0 : 1, 1, 1, 0], clamp)}}>
        <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 92, lineHeight: 1, letterSpacing: '-0.015em', color: c.white, textShadow: '0 2px 30px rgba(11,19,34,.6)'}}>{p.town}</div>
        <div style={{fontFamily: font.body, fontWeight: 600, fontSize: 46, marginTop: 12, color: c.gold, textShadow: '0 1px 14px rgba(11,19,34,.8)'}}>{p.country}</div>
      </div> : null}
      <div style={{position: 'absolute', left: safe.left, top: safe.top + 12, width: w, height: 20, opacity: on}}>
        <div style={{position: 'absolute', top: 9, width: w, height: 3, background: 'rgba(245,241,232,.5)'}} />
        <div style={{position: 'absolute', top: 8, width: (w * now) / 7, height: 5, background: c.gold}} />
        {Array.from({length: 8}, (_, i) => <div key={i} style={{position: 'absolute', left: (w * i) / 7 - 9, top: 1, width: 19, height: 19, borderRadius: 10, boxSizing: 'border-box', border: `2.5px solid ${now >= i - 0.02 ? c.gold : 'rgba(245,241,232,.6)'}`, background: now >= i - 0.02 ? c.gold : c.navy}} />)}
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
  const f = useCurrentFrame(), off = interpolate(f, [s.dur - 9, s.dur], [1, 0], clamp);
  return (
    <AbsoluteFill style={{opacity: off}}>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(11,19,34,.86) 0px, rgba(11,19,34,.82) 690px, rgba(11,19,34,0) 880px)', opacity: interpolate(f, [0, 10], [0, 1], clamp)}} />
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top - 30}}>
      <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 70, lineHeight: 1.08, color: c.white, letterSpacing: '-0.012em', textShadow: '0 2px 24px rgba(11,19,34,.8)'}}>{s.heading}</div>
      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: 34, marginTop: 20}}>
        {s.rows.map((r, i) => { const p = interpolate(f, [8 + i * 6, 22 + i * 6], [0, 1], {...clamp, easing: out3}); return (
          <div key={r.label} style={{opacity: p, borderTop: '2px solid rgba(244,193,93,.55)', padding: '13px 0 17px'}}>
            <div style={{fontFamily: font.body, fontWeight: 500, fontSize: 31, color: c.white, opacity: 0.92}}>{r.label}</div>
            <div style={{fontFamily: font.body, fontWeight: 700, fontSize: 50, lineHeight: 1.2, color: c.gold, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{r.value}</div>
          </div>); })}
      </div>
      <div style={{fontFamily: font.body, fontWeight: 500, fontSize: 30, lineHeight: 1.35, color: c.white, opacity: 0.92 * interpolate(f, [44, 56], [0, 1], clamp)}}>{s.note}</div>
    </div></AbsoluteFill>
  );
};

/** Closing identity: the route becomes the line under the name. */
const End: React.FC<{e: NonNullable<Edit['end']>}> = ({e}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 12], [0, 1], {...clamp, easing: out3}) * interpolate(f, [e.dur - 7, e.dur - 1], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top + 20, opacity: a}}>
      <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 108, lineHeight: 1, color: c.white, letterSpacing: '-0.015em', textShadow: '0 2px 30px rgba(11,19,34,.65)'}}>Stationwalk</div>
      <svg width="560" height="34" viewBox="0 0 560 34" style={{display: 'block', marginTop: 16}}>
        <path d="M8 17 H552" stroke={c.gold} strokeWidth="4" strokeLinecap="round" strokeDasharray="544" strokeDashoffset={544 * (1 - interpolate(f, [6, 34], [0, 1], {...clamp, easing: io}))} />
        {Array.from({length: 8}, (_, i) => <circle key={i} cx={8 + (544 * i) / 7} cy="17" r={i === 0 || i === 7 ? 8 : 5.5} fill={c.gold} opacity={interpolate(f, [6 + i * 4, 9 + i * 4], [0, 1], clamp)} />)}
      </svg>
      <div style={{fontFamily: font.body, fontWeight: 600, fontSize: 37, marginTop: 18, color: c.white, textShadow: '0 1px 14px rgba(11,19,34,.85)', opacity: interpolate(f, [22, 34], [0, 1], clamp)}}>{e.ask}</div>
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
    {edit.summary ? <Sequence from={edit.summary.from} durationInFrames={edit.summary.dur}><Summary s={edit.summary} /></Sequence> : null}
    {edit.end ? <Sequence from={edit.end.from} durationInFrames={edit.end.dur}><End e={edit.end} /></Sequence> : null}
    <Subtitles cues={edit.cues} />
    <div style={{position: 'absolute', left: safe.left, right: safe.right, top: H - safe.bottom + 12, textAlign: 'center', whiteSpace: 'nowrap', fontFamily: font.body, fontWeight: 500, fontSize: 17, color: 'rgba(245,241,232,.72)', textShadow: '0 1px 6px rgba(11,19,34,.9)'}}>{edit.credits}</div>
    {edit.audio ? <Audio src={staticFile(edit.audio)} /> : null}
  </AbsoluteFill>
);
export const seconds = (s: number) => Math.round(s * FPS);
