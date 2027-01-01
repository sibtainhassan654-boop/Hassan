// Stationwalk V2.3, experiment: departure board, gold ticket, mini map, tags, the finished ticket.
import {Audio, Video} from '@remotion/media';
import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {c, H, safe, W} from './theme';

export interface Cue {from: number; to: number; words: {text: string; gold?: boolean; from: number}[]}
export interface Shot {id: string; file: string; from: number; dur: number; enter?: 'cut' | 'fade' | 'ring' | 'push' | 'whip'; len?: number; map?: boolean}
/** what the ticket shows from this frame on */
export interface Stop {frame: number; n: number; time: string; name: string; kind?: string; text?: string; stay?: number; fact?: [string, string]; card?: number; file?: string}
export interface Edit {
  frames: number; audio: string; shots: Shot[]; cues: Cue[]; town: string; stops: number; route: [number, number][]; points: [number, number][];
  pill?: string; opening: {from?: number; map: number; to: number; small: string; count: string; line: string; walk: [number, number]; dur: number; style?: 'train' | 'numbers' | 'label' | 'credits' | 'glass' | 'route'; label?: string; facts?: [string, string][]; dive: {at: number; frames: string; veil?: number}}; words: {from: number; to: number; text: string; y?: number}[];
  hud: {from: number; to: number}; plan: Stop[]; legs: {from: number; dur: number; n: number; min: number; m: number}[]; walker: {frame: number; at: number}[];
  tags: {from: number; to: number; text: string; tone?: 'gold' | 'navy'}[]; mapCredit: string;
  ticket: {from: number; to: number; rows: {time: string; name: string; note: string}[]; totals: {v: string; l: string}[]; small: string[]};
  end: {from: number; lines: string[]; title?: string};
}
const last = (a: {frame: number}[], f: number) => a.reduce((k, x, i) => (f >= x.frame ? i : k), -1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const out3 = Easing.out(Easing.cubic), io = Easing.bezier(0.6, 0, 0.2, 1);
const body = '"Inter Variable", sans-serif';
const serif = '"Playfair Display Variable", Georgia, serif';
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

/** A small front view of a train; drawn here, not a sign of any railway. */
const TrainFront: React.FC<{size: number; color: string}> = ({size, color}) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" style={{display: 'block'}}><rect x="5" y="2.8" width="14" height="13.4" rx="3.2" /><path d="M5 10h14M9 19.4l-2.2 2.2M15 19.4l2.2 2.2M9 13.1v.01M15 13.1v.01" /></svg>;

/** Under the heading: the journey in one small picture. Complete and readable in frame 0, then it moves. */
const Journey: React.FC<{e: Edit; f: number}> = ({e, f}) => {
  const o = e.opening, n = e.stops, p = interpolate(f, [2, o.dive.at + 6], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const grow = interpolate(f, [0, 22], [0.45, 1], {...clamp, easing: out3}), glint = interpolate(f, [4, 40], [-55, 115], clamp);
  if (o.style === 'credits') return <div style={{width: 860, margin: '34px auto 0', fontFamily: body, textShadow: '0 1px 4px rgba(5,9,17,.9), 0 0 26px rgba(5,9,17,.85)'}}>
    <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 26}}>
      {[0, 1, 2].map((k) => k === 1 ? <div key={k} style={{fontWeight: 600, fontSize: 40, lineHeight: 1, letterSpacing: '.2em', marginRight: '-.2em', whiteSpace: 'nowrap', color: c.white}}>{(o.label ?? '').toUpperCase()}</div> : <div key={k} style={{flex: 1, height: 3, position: 'relative'}}><div style={{position: 'absolute', height: 3, width: `${100 * grow}%`, [k ? 'left' : 'right']: 0, background: k ? `linear-gradient(90deg,${c.gold},rgba(244,193,93,0))` : `linear-gradient(270deg,${c.gold},rgba(244,193,93,0))`}} /></div>)}
    </div></div>;
  if (o.style === 'glass') return <div style={{display: 'flex', justifyContent: 'center', marginTop: 36, textShadow: 'none'}}>
    <div style={{position: 'relative', overflow: 'hidden', display: 'flex', borderRadius: 30, padding: '24px 8px 25px', background: 'linear-gradient(180deg,rgba(24,38,66,.62),rgba(9,16,30,.74))', backdropFilter: 'blur(16px) saturate(1.3)', boxShadow: 'inset 0 0 0 2px rgba(255,255,255,.2), 0 18px 50px rgba(5,9,17,.45)', fontFamily: body}}>
      {(o.facts ?? []).map(([v, l], i) => <div key={l} style={{width: 226, borderLeft: i ? '2px solid rgba(255,255,255,.2)' : undefined}}><div style={{fontFamily: serif, fontWeight: 700, fontSize: 70, lineHeight: 1, color: c.gold, fontVariantNumeric: 'lining-nums'}}>{v}</div><div style={{fontWeight: 500, fontSize: 30, lineHeight: 1, marginTop: 13, color: c.white}}>{l}</div></div>)}
      <div style={{position: 'absolute', top: 0, bottom: 0, width: 300, left: `${glint}%`, transform: 'skewX(-14deg)', background: 'linear-gradient(90deg,rgba(255,244,214,0),rgba(255,244,214,.2),rgba(255,244,214,0))'}} />
    </div></div>;
  if (o.style === 'route') return <div style={{position: 'relative', width: 560, height: 230, margin: '26px auto 0', filter: 'drop-shadow(0 0 16px rgba(244,193,93,.75)) drop-shadow(0 3px 5px rgba(5,9,17,.8))'}}><Route e={e} x={0} y={0} w={560} h={230} p={interpolate(f, [0, o.dive.at], [0.3, 1], {...clamp, easing: Easing.inOut(Easing.quad)})} signature /></div>;
  if (o.style === 'label') return <div style={{display: 'flex', justifyContent: 'center', marginTop: 36, textShadow: 'none'}}>
    <div style={{position: 'relative', overflow: 'hidden', display: 'flex', alignItems: 'center', gap: 20, padding: '15px 38px 15px 22px', borderRadius: 60, background: 'rgba(11,19,34,.93)', border: `3px solid ${c.gold}`, fontFamily: body, fontWeight: 600, fontSize: 45, lineHeight: 1, letterSpacing: '-.015em', whiteSpace: 'nowrap'}}>
      <div style={{width: 64, height: 64, borderRadius: 32, background: c.gold, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><TrainFront size={42} color={c.navy} /></div>{o.label}
      <div style={{position: 'absolute', top: 0, bottom: 0, width: 130, left: `${-30 + 150 * p}%`, background: 'linear-gradient(100deg,rgba(244,193,93,0),rgba(255,240,205,.38),rgba(244,193,93,0))'}} />
    </div></div>;
  if (o.style === 'numbers') { const D = 62, gap = 34, W0 = (n + 1) * D + n * gap; return <div style={{position: 'relative', width: W0, height: D, margin: '40px auto 0', textShadow: 'none'}}>
    <div style={{position: 'absolute', left: D / 2, right: D / 2, top: D / 2 - 4, height: 8, background: '#16233c', boxShadow: '0 0 0 2px rgba(244,193,93,.75)'}} /><div style={{position: 'absolute', left: D / 2, width: (W0 - D) * p, top: D / 2 - 4, height: 8, background: c.gold}} />
    {Array.from({length: n + 1}, (_, i) => { const on = interpolate(p * n, [i - 0.12, i + 0.12], [0, 1], clamp), lit = i === 0 || on > 0.5, pop = i ? interpolate(p * n, [i - 0.12, i + 0.2, i + 0.75], [1, 1.24, 1], clamp) : 1; return <div key={i} style={{position: 'absolute', left: i * (D + gap), top: 0, width: D, height: D, borderRadius: D, boxSizing: 'border-box', border: `4px solid ${i ? c.gold : c.white}`, background: i === 0 ? c.white : lit ? c.gold : '#0f1a2e', color: lit ? c.navy : c.gold, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: body, fontWeight: 700, fontSize: 32, lineHeight: 1, transform: `scale(${pop})`, boxShadow: '0 4px 16px rgba(5,9,17,.5)'}}>{i ? i : <TrainFront size={36} color={c.navy} />}</div>; })}
  </div>; }
  const W0 = 700, T = 128, x = (W0 - T) * (0.02 + 0.98 * p); return <div style={{position: 'relative', width: W0, height: 84, margin: '34px auto 0', textShadow: 'none'}}>
    <svg width={W0} height={84} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', filter: 'drop-shadow(0 3px 8px rgba(5,9,17,.75))'}}>
      {Array.from({length: 36}, (_, i) => <rect key={i} x={6 + i * 19.5} y={66} width={7} height={15} rx={1.5} fill={6 + i * 19.5 < x + T / 2 ? c.gold : c.white} />)}
      <rect x={0} y={63} width={W0} height={6} rx={3} fill={c.white} /><rect x={0} y={63} width={x + T / 2} height={6} rx={3} fill={c.gold} />
      <g transform={`translate(${x} ${Math.sin(f * 0.9) * 0.7})`}>
        <path d="M10 14H88C110 14 124 34 127 50C128 56 124 60 118 60H10C5 60 2 57 2 52V22C2 17 5 14 10 14Z" fill={c.gold} stroke={c.navy} strokeWidth={3} />
        {[14, 36, 58].map((q) => <rect key={q} x={q} y={24} width={16} height={14} rx={3} fill={c.navy} />)}<path d="M82 24H92C102 24 109 32 112 38H82Z" fill={c.navy} />
        <rect x={2} y={46} width={124} height={5} fill={c.white} /><circle cx={26} cy={61} r={6} fill={c.navy} stroke={c.gold} strokeWidth={2.5} /><circle cx={96} cy={61} r={6} fill={c.navy} stroke={c.gold} strokeWidth={2.5} />
      </g>
    </svg>
  </div>;
};

/** The opening: the town and the promise stand on the real picture in frame 0; on the map the stops are counted as they light up. */
const Opening: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), o = e.opening, off = interpolate(f, [o.to - 5, o.to], [1, 0], clamp);
  const n = Math.round(o.dur * 30) - 1, t = (f - o.map) / n, legs = e.stops * Easing.inOut(Easing.quad)(Math.min(1, Math.max(0, (t - o.walk[0]) / (o.walk[1] - o.walk[0])))), k = Math.max(1, Math.min(e.stops, Math.floor(legs + 0.03)));
  const shade = '0 2px 6px rgba(5,9,17,.55), 0 0 60px rgba(5,9,17,.7)';
  // three layers: sky, the name of the town, then towers and roofs in front of it
  const v = o.dive, num = String(Math.min(f, o.map + 7)).padStart(3, '0'), dive = interpolate(f, [v.at, o.map + 6], [0, 1], clamp), gone = interpolate(f, [o.map, o.map + 6], [1, 0], clamp), slow = interpolate(f, [0, v.at], [0, 1], clamp);
  const full: React.CSSProperties = {position: 'absolute', left: 0, top: 0, width: W, height: H};
  return <AbsoluteFill style={{opacity: off, textAlign: 'center', color: c.white, fontFamily: serif}}>
    {gone > 0 ? <AbsoluteFill style={{opacity: gone, transform: `scale(${1 + 0.25 * (1 - gone)})`, overflow: 'hidden'}}>
      <Img src={staticFile(`${v.frames}/sky_${num}.jpg`)} style={full} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg,rgba(6,14,32,.86) 0,rgba(8,20,46,.66) 420px,rgba(12,30,62,.2) 800px,rgba(12,30,62,0) 1000px)'}} />
      <AbsoluteFill style={{background: `radial-gradient(900px 420px at ${20 + 26 * slow}% 1010px,rgba(255,196,110,.62),rgba(255,176,84,.2) 55%,rgba(255,176,84,0) 100%)`}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: 296, opacity: interpolate(dive, [0.45, 0.8], [1, 0], clamp), transform: `translateY(${-14 * slow - 260 * dive ** 2}px) scale(${1 + 0.035 * slow + 0.9 * dive ** 2})`, fontWeight: 700, fontSize: e.town.length > 9 ? 178 : 204, lineHeight: e.town.length > 9 ? '204px' : 1, letterSpacing: `${-0.012 - 0.01 * slow}em`, textShadow: '0 6px 40px rgba(5,9,17,.55)'}}>{e.town}</div>
      <Img src={staticFile(`${v.frames}/front_${num}.webp`)} style={full} />
      <AbsoluteFill style={{background: `radial-gradient(1000px 900px at ${18 + 26 * slow}% 820px,rgba(255,190,105,.24),rgba(255,176,84,0) 100%)`, mixBlendMode: 'screen'}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg,rgba(9,16,30,0) 1150px,rgba(9,16,30,.62) 1920px)'}} />
      {v.veil ? <AbsoluteFill style={{opacity: interpolate(dive, [0, 0.35], [1, 0], clamp), background: `radial-gradient(600px 280px at 50% 745px,rgba(5,11,26,${v.veil}) 0,rgba(5,11,26,${v.veil * 0.82}) 45%,rgba(5,11,26,0) 100%)`}} /> : null}
      <div style={{position: 'absolute', left: 0, right: 0, top: 508, opacity: interpolate(dive, [0, 0.3], [1, 0], clamp), textShadow: '0 2px 10px rgba(5,9,17,.8), 0 0 40px rgba(5,9,17,.7)'}}><div style={{fontStyle: 'italic', fontWeight: 500, fontSize: 88, lineHeight: 1.1, color: c.gold}}>{o.small}</div><Journey e={e} f={f} /></div>
    </AbsoluteFill> : null}
    <AbsoluteFill style={{opacity: 1 - gone, background: 'linear-gradient(180deg,rgba(9,16,30,.8) 0,rgba(9,16,30,.5) 520px,rgba(9,16,30,0) 900px)'}} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 316, opacity: interpolate(f, [o.map + 5, o.map + 12], [0, 1], clamp), transform: `translateY(${40 * (1 - interpolate(f, [o.map + 5, o.map + 14], [0, 1], {...clamp, easing: out3}))}px)`, textShadow: shade}}>
      <div style={{fontWeight: 700, fontSize: 168, lineHeight: 1, letterSpacing: '-.02em'}}><span style={{color: c.gold, fontVariantNumeric: 'lining-nums tabular-nums'}}>{k}</span> {k === 1 ? o.count.replace(/s$/, '') : o.count}</div>
      <div style={{fontFamily: body, fontWeight: 600, fontSize: 44, lineHeight: 1.2, marginTop: 26}}>{o.line}</div>
    </div>
  </AbsoluteFill>;
};

/** The true shape of the walk, north up, from the coordinates of the route. */
const Route: React.FC<{e: Edit; x: number; y: number; w: number; h: number; p: number; opacity?: number; big?: boolean; dot?: number; dark?: boolean; signature?: boolean}> = ({e, x, y, w, h, p, opacity = 1, big, dot, dark, signature}) => {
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
    <path d={d} fill="none" stroke={dark ? c.navy : c.gold} strokeWidth={big ? 11 : dark ? 8 : signature ? 9 : 6} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={total} strokeDashoffset={total * (1 - q)} />
    {big ? stops.map((z, i) => z.at <= q + 0.004 || i === 0 ? <g key={i}><circle cx={z.a[0]} cy={z.a[1]} r={i ? 27 : 31} fill={i ? c.gold : c.navy} stroke={i ? c.navy : c.gold} strokeWidth={6} /><text x={z.a[0]} y={z.a[1] + 13} textAnchor="middle" fontFamily={body} fontWeight={800} fontSize={i ? 38 : 30} fill={i ? c.navy : c.gold}>{i || 'Hbf'}</text></g> : null) : null}
    {signature ? stops.map((z, i) => <circle key={i} cx={z.a[0]} cy={z.a[1]} r={i ? 11 : 14} fill={z.at <= q + 0.004 || !i ? (i ? c.gold : c.white) : c.navy} stroke={i ? c.gold : c.navy} strokeWidth={4} />) : null}
    {dark ? null : <circle cx={head[0]} cy={head[1]} r={big ? 13 : 9} fill={c.white} stroke={c.navy} strokeWidth={3} />}
  </svg>;
};

/** Big single words that answer the voice in the hook. */
const Word: React.FC<{text: string; dur: number; town: string; y?: number; pill?: string}> = ({text, dur, town, y = 138, pill}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 8], [0, 1], {...clamp, easing: out3}), o = interpolate(f, [0, 5, dur - 5, dur], [0, 1, 1, 0], clamp);
  return <><AbsoluteFill style={{opacity: o, background: `linear-gradient(180deg,rgba(9,16,30,${y > 600 ? 0 : 0.74}) 0,rgba(9,16,30,${y > 600 ? 0 : 0.6}) 360px,rgba(9,16,30,0) 690px)`}} /><div style={{position: 'absolute', left: 80, right: 80, top: y, textAlign: 'center', opacity: o, transform: `translateY(${(1 - a) * 22}px)`, textShadow: '0 2px 8px rgba(5,9,17,.9), 0 0 44px rgba(5,9,17,.85)'}}>
    <div style={{display: 'inline-block', padding: '11px 24px 12px', borderRadius: 40, background: 'rgba(11,19,34,.82)', textShadow: 'none', fontFamily: body, fontWeight: 600, fontSize: 28, lineHeight: 1, letterSpacing: '.16em', color: c.gold}}>{pill ?? `${town.toUpperCase()} IN ONE DAY`}</div>
    <div style={{fontFamily: serif, fontWeight: 700, fontSize: 118, lineHeight: 1.06, marginTop: 14, color: c.white, letterSpacing: '-.015em', whiteSpace: 'pre-line'}}>{text}</div>
  </div></>;
};

/** The strip at the top: where we are, how long to stay, how far we have come. On the way it names the next stop. */
const Ticket: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), on = interpolate(f, [e.hud.from, e.hud.from + 10, e.hud.to - 8, e.hud.to], [0, 1, 1, 0], clamp); if (on <= 0) return null;
  const s = e.plan[Math.max(0, last(e.plan, f))], leg = e.legs.find((l) => f >= l.from && f < l.from + l.dur), t = leg ? e.plan[leg.n] : s, since = f - s.frame;
  const back = s.card && !leg ? interpolate(since, [s.card - 6, s.card + 4], [0, 1], {...clamp, easing: out3}) : 1, a = on * back; if (a <= 0) return null;
  const dot = interpolate(f, e.walker.map((q) => q.frame), e.walker.map((q) => q.at), clamp);
  return <div style={{position: 'absolute', left: 60, top: 230 - (1 - a) * 30, width: W - 120, height: 164, opacity: a, background: ink, borderRadius: 22, border: '2px solid rgba(244,193,93,.4)', boxSizing: 'border-box', boxShadow: '0 10px 40px rgba(5,9,17,.4)', overflow: 'hidden', fontFamily: body}}>
    <div style={{position: 'absolute', left: 0, width: 176, top: 24, textAlign: 'center', color: c.gold, fontWeight: 700, fontSize: leg || t.stay ? 70 : 50, lineHeight: '70px', letterSpacing: '-.03em', fontVariantNumeric: 'tabular-nums'}}>{leg ? leg.min : t.stay ?? t.time}</div>
    <div style={{position: 'absolute', left: 0, width: 176, top: 98, textAlign: 'center', color: 'rgba(245,241,232,.85)', fontWeight: 500, fontSize: 26, lineHeight: 1}}>{leg ? 'min walk' : t.stay ? 'min here' : 'start'}</div>
    <div style={{position: 'absolute', left: 176, top: 28, height: 98, width: 2, background: 'rgba(245,241,232,.2)'}} />
    <div style={{position: 'absolute', left: 206, top: 27, fontWeight: 600, fontSize: 25, lineHeight: 1, letterSpacing: '.1em', color: c.gold, whiteSpace: 'nowrap'}}>{leg ? `NEXT STOP · ${leg.n} OF ${e.stops}` : t.n ? `STOP ${t.n} OF ${e.stops}` : 'THE WALK BEGINS'}</div>
    <div style={{position: 'absolute', left: 205, top: 60, fontFamily: serif, fontWeight: 700, fontSize: t.name.length > 16 ? 50 : 56, lineHeight: '66px', letterSpacing: '-.01em', color: c.white, whiteSpace: 'nowrap'}}>{t.name}</div>
    <Route e={e} x={788} y={24} w={138} h={100} p={1} dot={Math.min(e.stops, dot)} />
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 9, display: 'flex', gap: 5}}>{Array.from({length: e.stops}, (_, k) => <div key={k} style={{flex: 1, background: 'rgba(245,241,232,.18)'}}><div style={{height: 9, background: c.gold, width: `${100 * Math.min(1, Math.max(0, dot - k))}%`}} /></div>)}</div>
  </div>;
};

/** Arrival: the card of the first Stationwalk films. Name, what it is, how long to stay; then the film opens to the full screen. */
const Card: React.FC<{s: Stop; stops: number}> = ({s, stops}) => {
  const f = useCurrentFrame(), D = s.card!, a = interpolate(f, [0, 11], [0, 1], {...clamp, easing: out3}), b = interpolate(f, [D - 10, D], [0, 1], {...clamp, easing: io}), line = (k: number) => interpolate(f, [4 + k * 3, 14 + k * 3], [0, 1], {...clamp, easing: out3});
  const row = (k: number): React.CSSProperties => ({opacity: line(k), transform: `translateY(${(1 - line(k)) * 18}px)`});
  const facts: [string, string][] = [['Arrive', s.time], ['Stay', `${s.stay} min`], ...(s.fact ? [s.fact] : [])];
  return <AbsoluteFill>
    <AbsoluteFill style={{background: 'rgba(8,14,26,.78)', opacity: a * (1 - b)}} />
    <div style={{position: 'absolute', left: 64, top: 230, width: 952, height: 1000, borderRadius: 34, overflow: 'hidden', background: 'linear-gradient(180deg,#13203A 45%,#0C1526 100%)', boxSizing: 'border-box', boxShadow: '0 30px 90px rgba(3,6,12,.75), 0 0 0 2px rgba(244,193,93,.5)', opacity: a * (1 - b), transform: `translateY(${(1 - a) * 70}px) scale(${1 + 0.06 * b})`, fontFamily: body, color: c.white}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 530, overflow: 'hidden'}}><Img src={staticFile(s.file!)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${1.02 + 0.0005 * f})`}} /><div style={{position: 'absolute', inset: 0, background: 'linear-gradient(180deg,rgba(12,21,38,.28) 0,rgba(12,21,38,0) 30%)'}} /></div>
      <div style={{position: 'absolute', left: 32, top: 32, padding: '12px 24px 13px', borderRadius: 40, background: 'rgba(11,19,34,.88)', fontWeight: 600, fontSize: 29, lineHeight: 1, letterSpacing: '.04em'}}><span style={{color: c.gold, fontWeight: 700}}>Stop {s.n}</span><span style={{opacity: 0.75}}> of {stops}</span></div>
      <div style={{position: 'absolute', left: 0, top: 527, height: 5, width: `${100 * line(1)}%`, background: c.gold}} />
      <div style={{position: 'absolute', left: 48, right: 44, top: 566}}>
        <div style={{...row(0), fontWeight: 600, fontSize: 27, lineHeight: 1, color: c.gold, letterSpacing: '.14em', whiteSpace: 'nowrap'}}>{s.kind!.toUpperCase()}</div>
        <div style={{...row(1), fontFamily: serif, fontWeight: 700, fontSize: s.name.length > 16 ? 80 : 88, lineHeight: 1.12, letterSpacing: '-.015em', marginTop: 12, whiteSpace: 'nowrap'}}>{s.name}</div>
        <div style={{...row(2), fontWeight: 400, fontSize: 37, lineHeight: 1.38, marginTop: 12, height: 104, color: 'rgba(245,241,232,.9)', textWrap: 'pretty'}}>{s.text}</div>
      </div>
      <div style={{...row(3), position: 'absolute', left: 48, right: 48, bottom: 36, paddingTop: 24, borderTop: '2px solid rgba(245,241,232,.18)', display: 'flex'}}>
        {facts.map(([k, v], i) => <div key={k} style={{flex: 1, paddingLeft: i ? 30 : 0, borderLeft: i ? '2px solid rgba(245,241,232,.18)' : undefined}}><div style={{fontWeight: 500, fontSize: 26, lineHeight: 1, color: 'rgba(245,241,232,.7)'}}>{k}</div><div style={{fontWeight: 700, fontSize: 46, lineHeight: 1, marginTop: 13, color: i === 1 ? c.gold : c.white, letterSpacing: '-.02em', whiteSpace: 'nowrap'}}>{v}</div></div>)}
      </div>
    </div>
  </AbsoluteFill>;
};

const Tag: React.FC<{text: string; dur: number; tone?: string}> = ({text, dur, tone}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 5], [0, 1], {...clamp, easing: out3}) * interpolate(f, [dur - 5, dur], [1, 0], clamp);
  return <div style={{position: 'absolute', left: 60, right: 60, bottom: 576, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 18}px)`}}><span style={{display: 'inline-block', padding: '11px 28px 13px', borderRadius: 40, background: tone === 'navy' ? ink : c.gold, color: tone === 'navy' ? c.gold : c.navy, fontFamily: body, fontWeight: 700, fontSize: 40, lineHeight: 1.15, letterSpacing: '-.01em'}}>{text}</span></div>;
};

const Subtitles: React.FC<{cues: Cue[]}> = ({cues}) => {
  const f = useCurrentFrame(), q = cues.find((x) => f >= x.from && f < x.to); if (!q) return null;
  const a = interpolate(f, [q.from, q.from + 5], [0, 1], {...clamp, easing: out3}) * interpolate(f, [q.to - 3, q.to], [1, 0], clamp), t = q.words.map((w) => w.text), size = (k: number) => Math.max(t.slice(0, k).join(' ').length, t.slice(k).join(' ').length);
  const br = t.join(' ').length > 26 ? t.reduce((b, _, k) => (k && size(k) < size(b) ? k : b), 1) : -1;  // two lines of similar length
  return <div style={{position: 'absolute', left: 0, right: 0, bottom: 326, height: 170, display: 'flex', alignItems: 'flex-end', justifyContent: 'center', opacity: a}}>
    <div style={{textAlign: 'center', whiteSpace: 'nowrap', fontFamily: body, fontWeight: 650, fontSize: 56, lineHeight: 1.24, letterSpacing: '-0.012em', color: c.white, transform: `translateY(${(1 - a) * 8}px)`, textShadow: '0 2px 3px rgba(8,14,26,.95), 0 0 10px rgba(8,14,26,.75), 0 0 34px rgba(8,14,26,.9), 0 0 60px rgba(8,14,26,.55)'}}>
      {q.words.map((w, i) => <React.Fragment key={i}>{i === br ? <br /> : i ? ' ' : ''}<span style={{color: w.gold ? c.gold : undefined}}>{w.text}</span></React.Fragment>)}
    </div>
  </div>;
};

/** The finished ticket: made to be saved. */
const Final: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), t = e.ticket, dur = t.to - t.from, a = interpolate(f, [0, 10], [0, 1], {...clamp, easing: out3}), o = interpolate(f, [dur - 5, dur], [1, 0], clamp);
  return <AbsoluteFill style={{opacity: o}}>
    <AbsoluteFill style={{background: 'rgba(11,19,34,.55)', opacity: a}} />
    <div style={{position: 'absolute', left: 60, right: 60, top: 226, height: 1196, background: '#0E182B', borderRadius: 20, boxShadow: '0 24px 90px rgba(5,9,17,.7)', transform: `translateY(${(1 - a) * 1300}px) rotate(${(1 - a) * 4}deg)`, overflow: 'hidden', fontFamily: body}}>
      <div style={{background: c.gold, color: c.navy, height: 206, padding: '26px 40px', boxSizing: 'border-box'}}>
        <div style={{fontFamily: serif, fontWeight: 800, fontSize: 94, lineHeight: 1, letterSpacing: '-.02em'}}>{e.town}</div><div style={{fontWeight: 600, fontSize: 33, lineHeight: 1, marginTop: 14}}>{(t as {sub?: string}).sub ?? 'One day on foot from the station'}</div>
      </div>
      <Route e={e} x={724} y={26} w={180} h={110} p={1} dark />
      <div style={{borderTop: `4px dotted ${c.gold}`, margin: '8px 20px 0'}} />
      <div style={{padding: '14px 34px 0'}}>
        {t.rows.map((r, i) => { const at = 8 + i * 4, p = interpolate(f, [at, at + 3, at + 8], [0, 1.4, 1], clamp); return <div key={i} style={{display: 'flex', alignItems: 'center', height: Math.min(83, Math.floor(584 / t.rows.length)), borderBottom: i < t.rows.length - 1 ? '2px solid rgba(245,241,232,.14)' : undefined}}>
          <div style={{width: 40, height: 40, borderRadius: 20, background: c.gold, transform: `scale(${p})`, marginRight: 22, textAlign: 'center', fontWeight: 700, fontSize: 24, lineHeight: '40px', color: c.navy}}>{i + 1}</div>
          <div style={{width: 136, fontWeight: 600, fontSize: 38, color: c.gold, fontVariantNumeric: 'tabular-nums'}}>{r.time}</div>
          <div style={{flex: 1, fontFamily: serif, fontWeight: 700, fontSize: 44, color: c.white, whiteSpace: 'nowrap'}}>{r.name}</div>
          <div style={{fontWeight: 500, fontSize: 31, color: 'rgba(245,241,232,.82)', whiteSpace: 'nowrap'}}>{r.note}</div>
        </div>; })}
      </div>
      <div style={{borderTop: `4px dotted ${c.gold}`, margin: '10px 20px 0'}} />
      <div style={{display: 'flex', justifyContent: 'space-between', padding: '16px 36px 0'}}>{t.totals.map((x) => <div key={x.l}><div style={{fontWeight: 700, fontSize: 58, lineHeight: 1.1, letterSpacing: '-.03em', color: c.gold}}>{x.v}</div><div style={{fontWeight: 500, fontSize: 29, lineHeight: 1.2, color: c.white}}>{x.l}</div></div>)}</div>
      <div style={{padding: '14px 36px 0', fontFamily: body, fontWeight: 500, fontSize: 25, lineHeight: 1.35, color: 'rgba(245,241,232,.8)'}}>{t.small.map((x) => <div key={x}>{x}</div>)}</div>
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 92, background: c.gold, color: c.navy, textAlign: 'center', fontWeight: 700, fontSize: 42, lineHeight: '90px'}}>Save this ticket</div>
    </div>
  </AbsoluteFill>;
};

const End: React.FC<{e: Edit}> = ({e}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 8], [0, 1], {...clamp, easing: out3});
  return <AbsoluteFill style={{opacity: a}}>
    <div style={{position: 'absolute', left: 60, right: 60, top: 300, textAlign: 'center', fontFamily: serif, fontWeight: 700, color: c.white, textShadow: '0 3px 10px rgba(5,9,17,.9), 0 0 50px rgba(5,9,17,.8)'}}><div style={{fontSize: 112, lineHeight: 1}}>{e.end.title ?? 'Look twice.'}</div><div style={{display: 'inline-block', marginTop: 22, padding: '12px 26px 14px', borderRadius: 40, background: 'rgba(11,19,34,.82)', textShadow: 'none', fontFamily: body, fontWeight: 600, fontSize: 33, lineHeight: 1, color: c.gold}}>Stationwalk · one town, one day, on foot</div></div>
    <div style={{position: 'absolute', left: 90, right: 120, bottom: safe.bottom + 14, padding: '16px 24px', borderRadius: 13, background: ink, fontFamily: body, fontWeight: 500, fontSize: 27, lineHeight: 1.45, textAlign: 'center', color: c.white}}>{e.end.lines.map((x) => <div key={x}>{x}</div>)}</div>
  </AbsoluteFill>;
};

export const Episode: React.FC<{edit: Edit}> = ({edit: e}) => <AbsoluteFill style={{backgroundColor: c.navy}}>
  {e.shots.map((s, i) => { const n = e.shots[i + 1], hold = n && n.enter && n.enter !== 'cut' ? (n.len ?? 8) + 1 : 0; return <Sequence key={s.id} from={s.from} durationInFrames={s.dur + hold} premountFor={20}><Picture s={s} /></Sequence>; })}
  <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(11,19,34,.22) 0, rgba(11,19,34,.05) 620px, rgba(11,19,34,0) 1100px, rgba(11,19,34,.3) 1500px, rgba(11,19,34,.3) 1920px)'}} />
  <Sequence from={e.opening.from ?? 0} durationInFrames={e.opening.to}><Opening e={e} /></Sequence>
  {e.words.map((w) => <Sequence key={w.from} from={w.from} durationInFrames={w.to - w.from}><Word text={w.text} dur={w.to - w.from} town={e.town} y={w.y} pill={e.pill} /></Sequence>)}
  <Ticket e={e} />
  {e.plan.filter((p) => p.card).map((p) => <Sequence key={p.n} from={p.frame} durationInFrames={p.card!} premountFor={20}><Card s={p} stops={e.stops} /></Sequence>)}
  {e.tags.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Tag text={t.text} dur={t.to - t.from} tone={t.tone} /></Sequence>)}
  <Sequence from={e.ticket.from} durationInFrames={e.ticket.to - e.ticket.from}><Final e={e} /></Sequence>
  <Sequence from={e.end.from}><End e={e} /></Sequence>
  <Subtitles cues={e.cues} />
  {e.shots.filter((x) => x.map).map((x) => <Sequence key={x.id} from={x.from} durationInFrames={x.dur}><div style={{position: 'absolute', left: 60, right: 60, top: 1664, textAlign: 'center', fontFamily: body, fontWeight: 500, fontSize: 22, color: 'rgba(245,241,232,.72)', textShadow: '0 1px 6px rgba(11,19,34,.9)'}}>{e.mapCredit}</div></Sequence>)}
  {e.audio ? <Audio src={staticFile(e.audio)} /> : null}
</AbsoluteFill>;
