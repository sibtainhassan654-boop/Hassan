// Stationwalk V2.3, experiment: departure board, gold ticket, mini map, tags, the finished ticket.
import {Audio, Video} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, random, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {c, H, safe, W} from './theme';

export interface Cue {from: number; to: number; words: {text: string; gold?: boolean; from: number}[]}
export interface Shot {id: string; file: string; from: number; dur: number; enter?: 'cut' | 'fade' | 'ring' | 'push' | 'whip'; len?: number; map?: boolean}
/** what the ticket shows from this frame on */
export interface Stop {frame: number; n: number; time: string; name: string; kind?: string; text?: string; stay?: number; chips?: string[]; card?: number; file?: string}
export interface Edit {
  frames: number; audio: string; shots: Shot[]; cues: Cue[]; town: string; stops: number; route: [number, number][]; points: [number, number][];
  board: {to: number; line: string; flips: {frame: number; text: string}[]}; words: {from: number; to: number; text: string; y?: number}[];
  hud: {from: number; to: number}; plan: Stop[]; legs: {from: number; dur: number; n: number; min: number; m: number}[]; walker: {frame: number; at: number}[];
  tags: {from: number; to: number; text: string; tone?: 'gold' | 'navy'}[]; mapCredit: string;
  ticket: {from: number; to: number; rows: {time: string; name: string; note: string}[]; totals: {v: string; l: string}[]; small: string[]};
  end: {from: number; lines: string[]};
}
const last = (a: {frame: number}[], f: number) => a.reduce((k, x, i) => (f >= x.frame ? i : k), -1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const out3 = Easing.out(Easing.cubic), io = Easing.bezier(0.6, 0, 0.2, 1);
const sign = '"Barlow Condensed", "Arial Narrow", sans-serif', body = '"Inter Variable", sans-serif';
const ink = 'rgba(11,19,34,.9)';

const Picture: React.FC<{s: Shot}> = ({s}) => {
  const f = useCurrentFrame(), L = s.len ?? 8, k = s.enter ?? 'cut', p = k === 'cut' ? 1 : interpolate(f, [0, L], [0, 1], clamp);
  const r = 46 + 2150 * io(p) ** 1.6;
  const style: React.CSSProperties = k === 'ring' ? {clipPath: `circle(${r}px at 50% 43%)`} : k === 'fade' ? {opacity: Easing.inOut(Easing.quad)(p)}
    : k === 'push' ? {opacity: interpolate(f, [0, 4], [0, 1], clamp), transform: `scale(${1.09 - 0.09 * out3(p)})`} : k === 'whip' ? {transform: `translateX(${(1 - out3(p)) * 100}%)`} : {};
  return <>
    <AbsoluteFill style={style}><Video src={staticFile(s.file)} muted objectFit="cover" style={{width: W, height: H, filter: s.map ? 'brightness(1.24)' : undefined}} /></AbsoluteFill>
    {k === 'ring' && p < 1 ? <div style={{position: 'absolute', left: W / 2 - r, top: H * 0.43 - r, width: 2 * r, height: 2 * r, boxSizing: 'border-box', borderRadius: '50%', border: `${interpolate(p, [0, 1], [5, 16])}px solid ${c.gold}`, opacity: interpolate(p, [0.7, 1], [1, 0], clamp)}} /> : null}
  </>;
};

/** One line of a split-flap board. Letters that change run through others and stop from left to right. */
const ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
const Flaps: React.FC<{text: string; prev?: string; at: number; size: number; color: string; cells: number}> = ({text, prev = '', at, size, color, cells}) => {
  const f = useCurrentFrame() - at, pad = (t: string) => t.padStart(Math.floor((cells + t.length) / 2)).padEnd(cells), T = pad(text), P = pad(prev);
  return <div style={{display: 'flex', justifyContent: 'center', gap: 4}}>
    {T.split('').map((x, i) => {
      const stop = 5 + i * 0.9, turning = f >= 0 && f < stop && x !== P[i], ch = f < 0 ? P[i] : turning ? ABC[Math.floor(random(`${text}${i}${Math.floor(f / 2)}`) * 36)] : x;
      const q = turning ? (f % 2) / 2 : interpolate(f - stop, [0, 3], [0.35, 0], clamp) * (x !== P[i] && f >= 0 ? 1 : 0);
      return <div key={i} style={{position: 'relative', width: size * 0.56, height: size * 1.16, background: 'linear-gradient(180deg,#17233a 0 49%,#0b1322 49% 51%,#121d31 51%)', borderRadius: 5, overflow: 'hidden', textAlign: 'center', fontFamily: sign, fontWeight: 800, fontSize: size, lineHeight: `${size * 1.13}px`, color}}>
        <span style={{display: 'block', transform: `scaleY(${1 - q})`}}>{ch}</span>
        <div style={{position: 'absolute', left: 0, right: 0, top: '49.4%', height: 2, background: 'rgba(5,9,17,.75)'}} />
      </div>;
    })}
  </div>;
};

/** The opening: city and promise are complete in frame 0, the third line keeps turning, the real route draws itself below. */
const Board: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), b = e.board, i = Math.max(0, last(b.flips, f)), now = b.flips[i], prev = b.flips[i - 1];
  const off = interpolate(f, [b.to - 7, b.to], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
  return <>
    <div style={{position: 'absolute', left: 50, right: 50, top: 372, padding: '26px 14px 24px', background: ink, borderRadius: 14, boxShadow: '0 18px 60px rgba(5,9,17,.55)', borderTop: `7px solid ${c.gold}`, transform: `translateY(${-off * 900}px)`}}>
      <Flaps text={e.town.toUpperCase()} at={-99} size={178} color={c.white} cells={e.town.length} />
      <div style={{height: 14}} />
      <Flaps text={b.line} at={-99} size={132} color={c.gold} cells={b.line.length} />
      <div style={{height: 16}} />
      <Flaps text={now.text} prev={prev?.text} at={i ? now.frame : -99} size={72} color={c.white} cells={19} />
    </div>
    <Route e={e} x={90} y={960} w={900} h={330} p={interpolate(f, [-6, b.to - 10], [0, 1], {...clamp, easing: Easing.out(Easing.quad)})} opacity={1 - off} big />
  </>;
};

/** The true shape of the walk, north up, from the coordinates of the route. */
const Route: React.FC<{e: Edit; x: number; y: number; w: number; h: number; p: number; opacity?: number; big?: boolean; dot?: number; dark?: boolean}> = ({e, x, y, w, h, p, opacity = 1, big, dot, dark}) => {
  const all = e.route, k = Math.cos((all[0][1] * Math.PI) / 180), X = all.map((q) => q[0] * k), Y = all.map((q) => -q[1]), x0 = Math.min(...X), y0 = Math.min(...Y), s = Math.min(w / (Math.max(...X) - x0), h / (Math.max(...Y) - y0));
  const ox = (w - s * (Math.max(...X) - x0)) / 2, oy = (h - s * (Math.max(...Y) - y0)) / 2, P = (q: [number, number]) => [ox + (q[0] * k - x0) * s, oy + (-q[1] - y0) * s] as const, pts = all.map(P);
  const len = [0]; for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = len[len.length - 1], d = pts.map((q, i) => `${i ? 'L' : 'M'}${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join(' ');
  const stops = e.points.map((q) => { const a = P(q); let b = 0, m = 1e9; pts.forEach((z, i) => { const t = Math.hypot(z[0] - a[0], z[1] - a[1]); if (t < m) { m = t; b = i; } }); return {at: len[b] / total, a}; });
  const at = (t: number) => { const g = t * total; let i = len.findIndex((z) => z >= g); if (i < 1) i = 1; const u = (g - len[i - 1]) / Math.max(1e-6, len[i] - len[i - 1]); return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * u, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * u]; };
  // stops lie in walking order: a later stop is never reached before an earlier one
  stops.forEach((q, i) => { if (i) q.at = Math.max(q.at, stops[i - 1].at + 0.01); }); const head = at(dot === undefined ? p : stops[Math.floor(dot)].at + ((stops[Math.min(stops.length - 1, Math.floor(dot) + 1)].at - stops[Math.floor(dot)].at) * (dot % 1)));
  const q = dot === undefined ? p : stops[Math.floor(dot)].at + ((stops[Math.min(stops.length - 1, Math.floor(dot) + 1)].at - stops[Math.floor(dot)].at) * (dot % 1));
  return <svg width={w} height={h} style={{position: 'absolute', left: x, top: y, overflow: 'visible', opacity}}>
    {big ? <path d={d} fill="none" stroke="rgba(11,19,34,.7)" strokeWidth={20} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={total} strokeDashoffset={total * (1 - q)} /> : <path d={d} fill="none" stroke="rgba(245,241,232,.38)" strokeWidth={4} strokeLinejoin="round" />}
    <path d={d} fill="none" stroke={dark ? c.navy : c.gold} strokeWidth={big ? 11 : dark ? 8 : 6} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={total} strokeDashoffset={total * (1 - q)} />
    {big ? stops.map((z, i) => z.at <= q + 0.004 || i === 0 ? <g key={i}><circle cx={z.a[0]} cy={z.a[1]} r={i ? 27 : 31} fill={i ? c.gold : c.navy} stroke={i ? c.navy : c.gold} strokeWidth={6} /><text x={z.a[0]} y={z.a[1] + 13} textAnchor="middle" fontFamily={sign} fontWeight={800} fontSize={i ? 38 : 30} fill={i ? c.navy : c.gold}>{i || 'Hbf'}</text></g> : null) : null}
    {dark ? null : <circle cx={head[0]} cy={head[1]} r={big ? 13 : 9} fill={c.white} stroke={c.navy} strokeWidth={3} />}
  </svg>;
};

/** Big single words that answer the voice in the hook. */
const Word: React.FC<{text: string; dur: number; town: string; y?: number}> = ({text, dur, town, y = 392}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 4], [0.86, 1], {...clamp, easing: out3}), o = interpolate(f, [0, 2, dur - 4, dur], [0, 1, 1, 0], clamp);
  return <div style={{position: 'absolute', left: 60, right: 60, top: y, textAlign: 'center', opacity: o, transform: `scale(${a})`}}>
    <div style={{display: 'inline-block', background: c.gold, color: c.navy, fontFamily: sign, fontWeight: 800, fontSize: 50, lineHeight: 1, padding: '9px 20px 11px', borderRadius: 7}}>{town.toUpperCase()} IN ONE DAY</div>
    <div style={{fontFamily: sign, fontWeight: 800, fontSize: 178, lineHeight: 0.94, marginTop: 18, color: c.white, textShadow: '0 4px 10px rgba(5,9,17,.85), 0 0 50px rgba(5,9,17,.8)', textWrap: 'balance'}}>{text}</div>
  </div>;
};

/** The strip at the top: where we are, how long to stay, how far we have come. On the way it names the next stop. */
const Ticket: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), on = interpolate(f, [e.hud.from, e.hud.from + 10, e.hud.to - 8, e.hud.to], [0, 1, 1, 0], clamp); if (on <= 0) return null;
  const s = e.plan[Math.max(0, last(e.plan, f))], leg = e.legs.find((l) => f >= l.from && f < l.from + l.dur), t = leg ? e.plan[leg.n] : s, since = f - s.frame;
  const back = s.card && !leg ? interpolate(since, [s.card - 6, s.card + 4], [0, 1], {...clamp, easing: out3}) : 1, a = on * back; if (a <= 0) return null;
  const dot = interpolate(f, e.walker.map((q) => q.frame), e.walker.map((q) => q.at), clamp), punch = s.card && !leg ? interpolate(since - s.card, [0, 4, 10], [1.8, 0.85, 1], clamp) : 1;
  return <div style={{position: 'absolute', left: 60, top: 226 - (1 - a) * 40, width: W - 120, height: 178, opacity: a, background: ink, borderRadius: 14, boxShadow: '0 8px 34px rgba(5,9,17,.45)', overflow: 'hidden', fontFamily: sign}}>
    <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: 190, background: c.gold}} /><div style={{position: 'absolute', left: 181, top: 6, bottom: 6, borderLeft: `6px dotted ${c.navy}`}} />
    <div style={{position: 'absolute', left: 0, width: 180, top: 18, textAlign: 'center', color: c.navy, fontWeight: 800, fontSize: leg ? 104 : t.stay ? 104 : 74, lineHeight: 0.92}}>{leg ? leg.min : t.stay ?? t.time}</div>
    <div style={{position: 'absolute', left: 0, width: 180, bottom: 18, textAlign: 'center', color: c.navy, fontWeight: 700, fontSize: 36, lineHeight: 1}}>{leg ? 'MIN WALK' : t.stay ? 'MIN HERE' : 'START'}</div>
    <div style={{position: 'absolute', left: 216, top: 16, fontWeight: 700, fontSize: 36, lineHeight: 1, color: c.gold, whiteSpace: 'nowrap'}}>{leg ? `NEXT · STOP ${leg.n} OF ${e.stops} · ${leg.m} M` : t.n ? `STOP ${t.n} OF ${e.stops} · ${t.time}` : 'THE WALK BEGINS'}</div>
    <div style={{position: 'absolute', left: 215, top: 54, fontWeight: 800, fontSize: t.name.length > 16 ? 60 : 68, lineHeight: '68px', color: c.white, whiteSpace: 'nowrap'}}>{t.name}</div>
    <div style={{position: 'absolute', left: 216, bottom: 15, display: 'flex', gap: 18}}>{Array.from({length: e.stops}, (_, k) => { const done = k < s.n; return <div key={k} style={{width: 28, height: 28, borderRadius: 14, boxSizing: 'border-box', transform: k + 1 === s.n ? `scale(${punch})` : undefined, border: `4px solid ${done ? c.gold : 'rgba(245,241,232,.45)'}`, background: done ? c.gold : 'transparent'}} />; })}</div>
    <Route e={e} x={770} y={24} w={164} h={128} p={1} dot={Math.min(e.stops, dot)} />
  </div>;
};

/** Arrival: the card of the first Stationwalk films. Name, what it is, how long to stay; then the film opens to the full screen. */
const Card: React.FC<{s: Stop}> = ({s}) => {
  const f = useCurrentFrame(), D = s.card!, a = interpolate(f, [0, 8], [0, 1], {...clamp, easing: out3}), b = interpolate(f, [D - 10, D], [0, 1], {...clamp, easing: io}), line = (k: number) => interpolate(f, [5 + k * 3, 12 + k * 3], [0, 1], {...clamp, easing: out3});
  const row = (k: number): React.CSSProperties => ({opacity: line(k), transform: `translateY(${(1 - line(k)) * 16}px)`});
  return <AbsoluteFill>
    <AbsoluteFill style={{background: 'rgba(11,19,34,.8)', opacity: a * (1 - b)}} />
    <div style={{position: 'absolute', left: 60, top: 236, width: 960, height: 992, borderRadius: 26, overflow: 'hidden', background: '#0E182B', border: '3px solid rgba(244,193,93,.75)', boxSizing: 'border-box', boxShadow: '0 24px 80px rgba(5,9,17,.7)', opacity: a * (1 - b), transform: `translateY(${(1 - a) * 90}px) scale(${0.94 + 0.06 * a + 0.12 * b})`}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 580, overflow: 'hidden'}}><Img src={staticFile(s.file!)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1.01 + 0.0006 * f})`}} /><div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg,rgba(14,24,43,0) 74%,#0E182B 100%)'}} /></div>
      <div style={{position: 'absolute', left: 30, top: 30, width: 112, height: 112, borderRadius: 56, background: c.gold, color: c.navy, textAlign: 'center', fontFamily: sign, fontWeight: 800, fontSize: 84, lineHeight: '108px', boxShadow: '0 6px 22px rgba(5,9,17,.5)', transform: `scale(${interpolate(f, [2, 7, 12], [0, 1.15, 1], clamp)})`}}>{s.n}</div>
      <div style={{position: 'absolute', left: 40, right: 36, top: 552, fontFamily: sign, color: c.white}}>
        <div style={{...row(0), fontWeight: 700, fontSize: 42, lineHeight: 1.1, color: c.gold, letterSpacing: '.04em', whiteSpace: 'nowrap'}}>{s.kind!.toUpperCase()}</div>
        <div style={{...row(1), fontWeight: 800, fontSize: 108, lineHeight: 1.04, whiteSpace: 'nowrap'}}>{s.name}</div>
        <div style={{...row(2), fontFamily: body, fontWeight: 500, fontSize: 40, lineHeight: 1.3, marginTop: 8, height: 108, color: 'rgba(245,241,232,.94)'}}>{s.text}</div>
        <div style={{...row(3), display: 'flex', gap: 16, marginTop: 22, whiteSpace: 'nowrap'}}>
          <div style={{background: c.gold, color: c.navy, fontWeight: 800, fontSize: 56, lineHeight: 1, padding: '10px 24px 14px', borderRadius: 40}}>STAY {s.stay} MIN</div>
          {s.chips!.map((x) => <div key={x} style={{border: `3px solid ${c.gold}`, color: c.gold, fontWeight: 700, fontSize: 50, lineHeight: 1, padding: '10px 22px 13px', borderRadius: 40}}>{x.toUpperCase()}</div>)}
        </div>
      </div>
    </div>
  </AbsoluteFill>;
};

const Tag: React.FC<{text: string; dur: number; tone?: string}> = ({text, dur, tone}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 5], [0, 1], {...clamp, easing: out3}) * interpolate(f, [dur - 5, dur], [1, 0], clamp);
  return <div style={{position: 'absolute', left: 60, right: 60, bottom: safe.bottom + 218, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 18}px)`}}><span style={{display: 'inline-block', padding: '10px 24px 13px', borderRadius: 9, background: tone === 'navy' ? ink : c.gold, color: tone === 'navy' ? c.gold : c.navy, fontFamily: sign, fontWeight: 800, fontSize: 62, lineHeight: 1}}>{text}</span></div>;
};

const Subtitles: React.FC<{cues: Cue[]}> = ({cues}) => {
  const f = useCurrentFrame(), q = cues.find((x) => f >= x.from && f < x.to); if (!q) return null;
  const a = interpolate(f, [q.from, q.from + 3], [0, 1], clamp), t = q.words.map((w) => w.text), size = (k: number) => Math.max(t.slice(0, k).join(' ').length, t.slice(k).join(' ').length);
  const br = t.join(' ').length > 31 ? t.reduce((b, _, k) => (k && size(k) < size(b) ? k : b), 1) : -1;  // two lines of similar length
  return <div style={{position: 'absolute', left: 70, right: 120, bottom: safe.bottom + 22, height: 170, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: a}}>
    <div style={{padding: '9px 24px 13px', borderRadius: 13, background: 'rgba(11,19,34,.74)', textAlign: 'center', whiteSpace: 'nowrap', fontFamily: body, fontWeight: 700, fontSize: 56, lineHeight: 1.2, letterSpacing: '-0.015em', color: c.white}}>
      {q.words.map((w, i) => <React.Fragment key={i}>{i === br ? <br /> : i ? ' ' : ''}<span style={{color: w.gold ? c.gold : undefined, opacity: f >= w.from - 2 ? 1 : 0.72}}>{w.text}</span></React.Fragment>)}
    </div>
  </div>;
};

/** The finished ticket: made to be saved. */
const Final: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), t = e.ticket, dur = t.to - t.from, a = interpolate(f, [0, 10], [0, 1], {...clamp, easing: out3}), o = interpolate(f, [dur - 5, dur], [1, 0], clamp);
  return <AbsoluteFill style={{opacity: o}}>
    <AbsoluteFill style={{background: 'rgba(11,19,34,.55)', opacity: a}} />
    <div style={{position: 'absolute', left: 60, right: 60, top: 226, height: 1196, background: '#0E182B', borderRadius: 20, boxShadow: '0 24px 90px rgba(5,9,17,.7)', transform: `translateY(${(1 - a) * 1300}px) rotate(${(1 - a) * 4}deg)`, overflow: 'hidden', fontFamily: sign}}>
      <div style={{background: c.gold, color: c.navy, height: 214, padding: '22px 34px', boxSizing: 'border-box'}}>
        <div style={{fontWeight: 800, fontSize: 116, lineHeight: 0.92}}>{e.town.toUpperCase()}</div><div style={{fontWeight: 800, fontSize: 62, lineHeight: 1}}>{e.board.line} · FROM THE STATION</div>
      </div>
      <Route e={e} x={724} y={26} w={180} h={110} p={1} dark />
      <div style={{borderTop: `7px dotted ${c.gold}`, margin: '8px 20px 0'}} />
      <div style={{padding: '14px 34px 0'}}>
        {t.rows.map((r, i) => { const at = 8 + i * 4, p = interpolate(f, [at, at + 3, at + 8], [0, 1.4, 1], clamp); return <div key={i} style={{display: 'flex', alignItems: 'center', height: 83, borderBottom: i < t.rows.length - 1 ? '2px solid rgba(245,241,232,.14)' : undefined}}>
          <div style={{width: 40, height: 40, borderRadius: 20, background: c.gold, transform: `scale(${p})`, marginRight: 22, textAlign: 'center', fontWeight: 800, fontSize: 32, lineHeight: '39px', color: c.navy}}>{i + 1}</div>
          <div style={{width: 134, fontWeight: 700, fontSize: 52, color: c.gold, fontVariantNumeric: 'tabular-nums'}}>{r.time}</div>
          <div style={{flex: 1, fontWeight: 700, fontSize: 54, color: c.white, whiteSpace: 'nowrap'}}>{r.name}</div>
          <div style={{fontWeight: 600, fontSize: 40, color: 'rgba(245,241,232,.82)', whiteSpace: 'nowrap'}}>{r.note}</div>
        </div>; })}
      </div>
      <div style={{borderTop: `7px dotted ${c.gold}`, margin: '10px 20px 0'}} />
      <div style={{display: 'flex', justifyContent: 'space-between', padding: '16px 36px 0'}}>{t.totals.map((x) => <div key={x.l}><div style={{fontWeight: 800, fontSize: 78, lineHeight: 1, color: c.gold}}>{x.v}</div><div style={{fontWeight: 600, fontSize: 36, lineHeight: 1.1, color: c.white}}>{x.l}</div></div>)}</div>
      <div style={{padding: '14px 36px 0', fontFamily: body, fontWeight: 500, fontSize: 25, lineHeight: 1.35, color: 'rgba(245,241,232,.8)'}}>{t.small.map((x) => <div key={x}>{x}</div>)}</div>
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 92, background: c.gold, color: c.navy, textAlign: 'center', fontWeight: 800, fontSize: 64, lineHeight: '86px'}}>SAVE THIS TICKET</div>
    </div>
  </AbsoluteFill>;
};

const End: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 8], [0, 1], {...clamp, easing: out3});
  return <AbsoluteFill style={{opacity: a}}>
    <div style={{position: 'absolute', left: 60, right: 60, top: 300, textAlign: 'center', fontFamily: sign, fontWeight: 800, color: c.white, textShadow: '0 3px 10px rgba(5,9,17,.9), 0 0 50px rgba(5,9,17,.8)'}}><div style={{fontSize: 118, lineHeight: 0.95}}>LOOK TWICE.</div><div style={{display: 'inline-block', marginTop: 20, padding: '8px 22px 11px', borderRadius: 7, background: c.gold, color: c.navy, fontSize: 52, lineHeight: 1, textShadow: 'none'}}>STATIONWALK · ONE TOWN, ONE DAY, ON FOOT</div></div>
    <div style={{position: 'absolute', left: 90, right: 120, bottom: safe.bottom + 14, padding: '16px 24px', borderRadius: 13, background: ink, fontFamily: body, fontWeight: 500, fontSize: 27, lineHeight: 1.45, textAlign: 'center', color: c.white}}>{e.end.lines.map((x) => <div key={x}>{x}</div>)}</div>
  </AbsoluteFill>;
};

export const Episode: React.FC<{edit: Edit}> = ({edit: e}) => <AbsoluteFill style={{backgroundColor: c.navy}}>
  {e.shots.map((s, i) => { const n = e.shots[i + 1], hold = n && n.enter && n.enter !== 'cut' ? (n.len ?? 8) + 1 : 0; return <Sequence key={s.id} from={s.from} durationInFrames={s.dur + hold} premountFor={20}><Picture s={s} /></Sequence>; })}
  <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(11,19,34,.22) 0, rgba(11,19,34,.05) 620px, rgba(11,19,34,0) 1100px, rgba(11,19,34,.3) 1500px, rgba(11,19,34,.3) 1920px)'}} />
  <Sequence durationInFrames={e.board.to}><Board e={e} /></Sequence>
  {e.words.map((w) => <Sequence key={w.from} from={w.from} durationInFrames={w.to - w.from}><Word text={w.text} dur={w.to - w.from} town={e.town} y={w.y} /></Sequence>)}
  <Ticket e={e} />
  {e.plan.filter((p) => p.card).map((p) => <Sequence key={p.n} from={p.frame} durationInFrames={p.card!} premountFor={20}><Card s={p} /></Sequence>)}
  {e.tags.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Tag text={t.text} dur={t.to - t.from} tone={t.tone} /></Sequence>)}
  <Sequence from={e.ticket.from} durationInFrames={e.ticket.to - e.ticket.from}><Final e={e} /></Sequence>
  <Sequence from={e.end.from}><End e={e} /></Sequence>
  <Subtitles cues={e.cues} />
  {e.shots.filter((x) => x.map).map((x) => <Sequence key={x.id} from={x.from} durationInFrames={x.dur}><div style={{position: 'absolute', left: 60, right: 60, top: H - safe.bottom + 8, textAlign: 'center', fontFamily: body, fontWeight: 500, fontSize: 24, color: 'rgba(245,241,232,.85)', textShadow: '0 1px 6px rgba(11,19,34,.9)'}}>{e.mapCredit}</div></Sequence>)}
  {e.audio ? <Audio src={staticFile(e.audio)} /> : null}
</AbsoluteFill>;
