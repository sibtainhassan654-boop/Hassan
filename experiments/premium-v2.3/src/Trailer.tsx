import React from 'react';
import {AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Audio, Video} from '@remotion/media';
import {c, font} from './theme';
const serif = font.display, body = font.body;
/** The channel trailer: wide, for the front page of the channel. Every time and text comes from trailer/edit. */
export type TrailerEdit = {
  frames: number; shots: {id: string; from: number; dur: number; fade: number}[]; tags: {from: number; to: number; town: string; text: string}[];
  big: {from: number; to: number; text: string}[]; panels: {from: number; to: number; items: {file: string; at: number; label: string}[]} | null;
  cues: {from: number; to: number; text: string}[]; logo: {from: number; line: string; small: string}; bars: number;
};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const, out3 = Easing.out(Easing.cubic);
const Shot: React.FC<{id: string; fade: number}> = ({id, fade}) => <AbsoluteFill style={{opacity: fade ? interpolate(useCurrentFrame(), [0, fade], [0, 1], clamp) : 1}}><Video src={staticFile(`shots/${id}.mp4`)} muted style={{width: 1920, height: 1080}} /></AbsoluteFill>;
const Tag: React.FC<{town: string; text: string; dur: number}> = ({town, text, dur}) => {
  const f = useCurrentFrame(), a = interpolate(f, [2, 12], [0, 1], {...clamp, easing: out3}) * interpolate(f, [dur - 5, dur], [1, 0], clamp);
  return <><AbsoluteFill style={{opacity: a, background: 'radial-gradient(1000px 520px at 14% 24%,rgba(5,11,26,.78) 0,rgba(5,11,26,.5) 50%,rgba(5,11,26,0) 100%)'}} /><div style={{position: 'absolute', left: 120, top: 190, opacity: a, color: c.white, textShadow: '0 2px 10px rgba(5,9,17,.8), 0 0 40px rgba(5,9,17,.7)'}}>
    <div style={{width: 84 * interpolate(f, [2, 16], [0, 1], {...clamp, easing: out3}), height: 5, background: c.gold, marginBottom: 18}} />
    <div style={{fontFamily: body, fontWeight: 650, fontSize: 30, letterSpacing: '.22em', color: c.gold}}>{town.toUpperCase()}</div>
    <div style={{fontFamily: serif, fontWeight: 700, fontSize: 64, lineHeight: 1.15, marginTop: 6}}>{text}</div></div></>;
};
const Big: React.FC<{text: string; dur: number}> = ({text, dur}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 8], [0, 1], {...clamp, easing: out3}) * interpolate(f, [dur - 4, dur], [1, 0], clamp);
  return <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', background: `rgba(7,13,28,${0.34 * a})`}}><div style={{opacity: a, transform: `scale(${1.06 - 0.06 * a + f * 0.0006})`, fontFamily: serif, fontWeight: 700, fontSize: 190, letterSpacing: '-.02em', color: c.white, textShadow: '0 6px 50px rgba(5,9,17,.75)'}}>{text}</div></AbsoluteFill>;
};
const Panels: React.FC<{p: NonNullable<TrailerEdit['panels']>}> = ({p}) => {
  const f = useCurrentFrame(), dur = p.to - p.from, off = interpolate(f, [dur - 7, dur], [1, 0], clamp), w = 430, h = 764;
  return <AbsoluteFill style={{opacity: off, background: 'radial-gradient(1300px 800px at 50% 46%,#14284a 0,#0a1222 100%)'}}>
    {p.items.map((x, i) => { const g = f - (x.at - p.from), a = interpolate(g, [0, 14], [0, 1], {...clamp, easing: out3}); return g < 0 ? null : <div key={x.file} style={{position: 'absolute', left: 960 - w / 2 + (i - 1) * 520, top: 128 + (1 - a) * 90, opacity: a, textAlign: 'center'}}>
      <div style={{width: w, height: h, borderRadius: 30, overflow: 'hidden', border: '3px solid rgba(244,193,93,.75)', boxShadow: '0 26px 80px rgba(0,0,0,.6)'}}><Sequence from={x.at - p.from} layout="none"><Video src={staticFile(`shots/${x.file}.mp4`)} muted style={{width: w, height: h}} /></Sequence></div></div>; })}
  </AbsoluteFill>;
};
const Cue: React.FC<{text: string; dur: number}> = ({text, dur}) => { const f = useCurrentFrame(), a = interpolate(f, [0, 4], [0, 1], clamp) * interpolate(f, [dur - 3, dur], [1, 0], clamp); return <div style={{position: 'absolute', left: 0, right: 0, bottom: 42, textAlign: 'center', opacity: a, fontFamily: body, fontWeight: 600, fontSize: 42, color: c.white, letterSpacing: '-.01em', textShadow: '0 2px 6px rgba(5,9,17,.9)'}}>{text}</div>; };
const Logo: React.FC<{l: TrailerEdit['logo']}> = ({l}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 14], [0, 1], {...clamp, easing: out3}), p = interpolate(f, [6, 40], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)}), b = interpolate(f, [30, 44], [0, 1], clamp);
  return <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', background: `rgba(7,13,28,${0.58 * a})`}}>
    <div style={{opacity: a, transform: `translateY(${(1 - a) * 24}px)`, fontFamily: serif, fontWeight: 700, fontSize: 204, lineHeight: 1, letterSpacing: '-.02em', color: c.white, textShadow: '0 8px 60px rgba(5,9,17,.8)'}}>Stationwalk</div>
    <svg width={900} height={64} style={{marginTop: 26, overflow: 'visible'}}><path d="M10 40 H210 L262 14 H430 L486 50 H690 L740 24 H890" pathLength={1} fill="none" stroke={c.gold} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={1} strokeDashoffset={1 - p} /><circle cx={10} cy={40} r={14} fill="#fff" stroke={c.gold} strokeWidth={6} opacity={a} />{[[262, 14], [486, 50], [740, 24], [890, 24]].map(([x, y], i) => <circle key={x} cx={x} cy={y} r={12} fill={c.gold} opacity={p > (x - 10) / 880 ? 1 : 0} />)}</svg>
    <div style={{opacity: b, marginTop: 30, fontFamily: body, fontWeight: 600, fontSize: 46, color: c.white}}>{l.line}</div>
    <div style={{opacity: b, marginTop: 16, fontFamily: body, fontWeight: 600, fontSize: 32, letterSpacing: '.06em', color: c.gold}}>{l.small}</div>
  </AbsoluteFill>;
};
export const Trailer: React.FC<{edit: TrailerEdit}> = ({edit: e}) => {
  const f = useCurrentFrame(), end = interpolate(f, [e.frames - 18, e.frames - 2], [0, 1], clamp), bar = interpolate(f, [0, 20], [60, e.bars], {...clamp, easing: out3});
  return <AbsoluteFill style={{background: '#05090f'}}>
    {e.shots.map((s) => <Sequence key={s.id} from={s.from} durationInFrames={s.dur}><Shot id={s.id} fade={s.fade} /></Sequence>)}
    {e.panels ? <Sequence from={e.panels.from} durationInFrames={e.panels.to - e.panels.from}><Panels p={e.panels} /></Sequence> : null}
    {e.tags.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Tag {...t} dur={t.to - t.from} /></Sequence>)}
    {e.big.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Big text={t.text} dur={t.to - t.from} /></Sequence>)}
    <Sequence from={e.logo.from}><Logo l={e.logo} /></Sequence>
    {[0, 1].map((k) => <div key={k} style={{position: 'absolute', left: 0, right: 0, [k ? 'bottom' : 'top']: 0, height: bar, background: '#05090f'}} />)}
    {e.cues.map((q) => <Sequence key={q.from} from={q.from} durationInFrames={q.to - q.from}><Cue text={q.text} dur={q.to - q.from} /></Sequence>)}
    <AbsoluteFill style={{background: '#05090f', opacity: end}} /><Audio src={staticFile('mix.wav')} />
  </AbsoluteFill>;
};
