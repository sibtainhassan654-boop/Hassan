import React from 'react';
import {AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Audio, Video} from '@remotion/media';
import {c, font} from './theme';
/** Stationwalk v2: the channel trailer as a short documentary teaser. Every time and text comes from trailer-v2/build.py. */
export type Trailer2Edit = {
  frames: number; shots: {id: string; from: number; dur: number; fade: number; dim?: number}[]; places: {from: number; to: number; text: string}[];
  detail: {from: number; to: number; stop: string; name: string; rows: [string, string][]; note: string}; credit: {from: number; to: number; text: string};
  line: {from: number; beats: {f: number; p: number}[]; flat: [number, number]; route: [number, number][]}; logo: {from: number; line: string};
};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const, out3 = Easing.out(Easing.cubic), soft = Easing.inOut(Easing.cubic);
const shade = '0 2px 10px rgba(5,9,17,.75), 0 0 34px rgba(5,9,17,.55)';
const Shot: React.FC<{id: string; fade: number; dim?: number}> = ({id, fade, dim = 0}) => <AbsoluteFill style={{opacity: fade ? interpolate(useCurrentFrame(), [0, fade], [0, 1], clamp) : 1}}><Video src={staticFile(`shots/${id}.mp4`)} muted style={{width: 1920, height: 1080}} />{dim ? <AbsoluteFill style={{background: `rgba(7,13,28,${dim})`}} /> : null}</AbsoluteFill>;
/** a small label, so the towns read as different episodes */
const Place: React.FC<{text: string; dur: number}> = ({text, dur}) => {
  const f = useCurrentFrame(), a = interpolate(f, [3, 11], [0, 1], {...clamp, easing: out3}) * interpolate(f, [dur - 5, dur - 1], [1, 0], clamp);
  return <><AbsoluteFill style={{opacity: a, background: 'radial-gradient(900px 430px at 9% 9%,rgba(5,11,26,.6) 0,rgba(5,11,26,.34) 48%,rgba(5,11,26,0) 100%)'}} /><div style={{position: 'absolute', left: 96, top: 84, display: 'flex', alignItems: 'center', gap: 20, opacity: a}}><div style={{width: 46 * a, height: 4, background: c.gold, boxShadow: shade}} /><div style={{fontFamily: font.display, fontWeight: 600, fontSize: 50, color: c.white, textShadow: shade}}>{text}</div></div></>;
};
const Detail: React.FC<{d: Trailer2Edit['detail']}> = ({d}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 11], [0, 1], {...clamp, easing: out3});
  return <div style={{position: 'absolute', right: 110, top: 218, width: 620, opacity: a, transform: `translateX(${(1 - a) * 46}px)`, background: 'rgba(9,17,34,.93)', borderRadius: 26, borderTop: `5px solid ${c.gold}`, padding: '40px 50px 44px', boxShadow: '0 30px 90px rgba(0,0,0,.5)', boxSizing: 'border-box'}}>
    <div style={{fontFamily: font.body, fontWeight: 650, fontSize: 32, color: c.gold}}>{d.stop}</div>
    <div style={{fontFamily: font.display, fontWeight: 700, fontSize: 96, lineHeight: 1.12, color: c.white, marginBottom: 20}}>{d.name}</div>
    {d.rows.map(([k, v], i) => { const b = interpolate(f, [9 + i * 7, 19 + i * 7], [0, 1], {...clamp, easing: out3}); return <div key={k} style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', opacity: b, borderTop: '2px solid rgba(245,241,232,.14)', padding: '17px 0 15px', fontFamily: font.body, whiteSpace: 'nowrap'}}><span style={{fontWeight: 500, fontSize: 38, color: 'rgba(245,241,232,.78)'}}>{k}</span><span style={{fontWeight: 700, fontSize: 50, color: i ? c.white : c.gold}}>{v}</span></div>; })}
  </div>;
};
/** The gold line: the real route of one episode draws itself and becomes the line under the name. */
const Line: React.FC<{l: Trailer2Edit['line']; logo: number}> = ({l, logo}) => {
  const f = useCurrentFrame() + l.from, p = interpolate(f, l.beats.map((b) => b.f), l.beats.map((b) => b.p), {...clamp, easing: soft}), m = interpolate(f, l.flat, [0, 1], {...clamp, easing: soft}), n = l.route.length;
  const x0 = 430, x1 = 1490, y0 = 668, P = l.route.map(([x, y], i) => [x * (1 - m) + (x0 + ((x1 - x0) * i) / (n - 1)) * m, y * (1 - m) + y0 * m] as const), k = Math.max(0, p * (n - 1)), i = Math.min(n - 2, Math.floor(k)), t = k - i;
  const H = [P[i][0] + (P[i + 1][0] - P[i][0]) * t, P[i][1] + (P[i + 1][1] - P[i][1]) * t], d = 'M' + [...P.slice(0, i + 1), H].map((q) => q[0].toFixed(1) + ' ' + q[1].toFixed(1)).join('L'), a = interpolate(f, [l.from, l.from + 8], [0, 1], clamp), still = interpolate(f, [logo + 34, logo + 48], [1, 0], clamp);
  return <svg width={1920} height={1080} style={{position: 'absolute', opacity: a, overflow: 'visible'}}><path d={d} fill="none" stroke="rgba(5,9,17,.45)" strokeWidth={14} strokeLinecap="round" strokeLinejoin="round" /><path d={d} fill="none" stroke={c.gold} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round" />
    <circle cx={P[0][0]} cy={P[0][1]} r={12} fill={c.white} stroke={c.gold} strokeWidth={6} /><circle cx={H[0]} cy={H[1]} r={9 * still} fill="#FFF8E6" /></svg>;
};
const Logo: React.FC<{text: string}> = ({text}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 12], [0, 1], {...clamp, easing: out3}), b = interpolate(f, [22, 36], [0, 1], {...clamp, easing: out3});
  return <AbsoluteFill style={{alignItems: 'center'}}>
    <div style={{position: 'absolute', top: 414, opacity: a, fontFamily: font.display, fontWeight: 700, fontSize: 208, lineHeight: 1, letterSpacing: '-.02em', color: c.white, textShadow: '0 6px 46px rgba(5,9,17,.75)'}}>Stationwalk</div>
    <div style={{position: 'absolute', top: 726, opacity: b, fontFamily: font.body, fontWeight: 550, fontSize: 46, color: c.white, textShadow: shade}}>{text}</div></AbsoluteFill>;
};
export const Trailer2: React.FC<{edit: Trailer2Edit}> = ({edit: e}) => {
  const f = useCurrentFrame(), end = interpolate(f, [e.frames - 15, e.frames - 1], [0, 1], clamp), start = interpolate(f, [0, 5], [1, 0], clamp);
  return <AbsoluteFill style={{background: '#05090f'}}>
    {e.shots.map((s) => <Sequence key={s.id} from={s.from} durationInFrames={s.dur}><Shot id={s.id} fade={s.fade} dim={s.dim} /></Sequence>)}
    {e.places.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Place text={t.text} dur={t.to - t.from} /></Sequence>)}
    <Sequence from={e.detail.from} durationInFrames={e.detail.to - e.detail.from}><Detail d={e.detail} /></Sequence>
    <Sequence from={e.credit.from} durationInFrames={e.credit.to - e.credit.from}><div style={{position: 'absolute', left: 96, bottom: 30, fontFamily: font.body, fontWeight: 500, fontSize: 22, color: 'rgba(245,241,232,.75)', textShadow: shade}}>{e.credit.text}</div></Sequence>
    <Sequence from={e.line.from}><Line l={e.line} logo={e.logo.from} /></Sequence>
    <Sequence from={e.logo.from}><Logo text={e.logo.line} /></Sequence>
    <AbsoluteFill style={{background: '#05090f', opacity: Math.max(end, start)}} /><Audio src={staticFile('mix.wav')} />
  </AbsoluteFill>;
};
