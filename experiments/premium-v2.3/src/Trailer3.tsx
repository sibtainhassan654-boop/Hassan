import React from 'react';
import {AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Audio, Video} from '@remotion/media';
import {c, font} from './theme';
/** The cinema trailer: the picture comes finished from trailer-v3/fx.py, here are the words, the light on them and the name. 24 pictures a second. */
export type Trailer3Edit = {
  frames: number; places: {from: number; to: number; text: string}[]; slams: {from: number; to: number; small?: string; text: string}[]; lower: {from: number; to: number; text: string}[];
  logo: {from: number; to: number; line: string; small: string}; credit: {from: number; to: number; text: string};
};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const, out4 = Easing.out(Easing.poly(4)), ivory = c.white;
/** the town, in wide small letters, coming out of the dark one after the other */
const Place: React.FC<{text: string; dur: number}> = ({text, dur}) => {
  const f = useCurrentFrame(), off = interpolate(f, [dur - 6, dur], [1, 0], clamp);
  return <><AbsoluteFill style={{opacity: off * interpolate(f, [0, 14], [0, 1], clamp), background: 'radial-gradient(900px 190px at 50% 826px,rgba(0,0,0,.86) 0,rgba(0,0,0,.6) 45%,rgba(0,0,0,0) 100%)'}} /><div style={{position: 'absolute', left: 0, right: 0, top: 792, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 34, opacity: off}}>
    <div style={{width: interpolate(f, [6, 26], [0, 120], {...clamp, easing: out4}), height: 2, background: c.gold}} />
    <div style={{display: 'flex', fontFamily: font.display, fontWeight: 600, fontSize: 56, color: ivory, textShadow: '0 0 30px rgba(0,0,0,.9), 0 2px 8px rgba(0,0,0,.8)'}}>{[...text.toUpperCase()].map((q, i) => { const a = interpolate(f, [4 + i * 1.3, 14 + i * 1.3], [0, 1], clamp); return <span key={i} style={{opacity: a, filter: `blur(${(1 - a) * 9}px)`, margin: '0 13px', transform: `translateY(${(1 - a) * 8}px)`}}>{q}</span>; })}</div>
    <div style={{width: interpolate(f, [6, 26], [0, 120], {...clamp, easing: out4}), height: 2, background: c.gold}} /></div></>;
};
const Slam: React.FC<{small?: string; text: string; dur: number}> = ({small, text, dur}) => {
  const f = useCurrentFrame(), a = interpolate(f, [0, 2], [0, 1], clamp), k = interpolate(f, [0, 5], [1.55, 1], {...clamp, easing: out4}) + f * 0.0022, b = interpolate(f, [0, 4], [20, 0], clamp), off = interpolate(f, [dur - 3, dur], [1, 0], clamp), jit = Math.exp(-f / 4) * 7;
  return <AbsoluteFill style={{alignItems: 'center', justifyContent: 'center', opacity: a * off, background: 'radial-gradient(1200px 420px at 50% 50%,rgba(3,6,14,.66) 0,rgba(3,6,14,.3) 60%,rgba(3,6,14,0) 100%)'}}>
    <div style={{transform: `translate(${Math.sin(f * 9) * jit}px,${Math.cos(f * 11) * jit}px) scale(${k})`, filter: b > 0.3 ? `blur(${b}px)` : undefined, textAlign: 'center', lineHeight: 1}}>
      {small ? <div style={{fontFamily: font.body, fontWeight: 750, fontSize: 58, letterSpacing: '.5em', marginRight: '-.5em', color: '#FFD98A', marginBottom: 14, textShadow: '0 2px 6px rgba(0,0,0,.95), 0 0 30px rgba(0,0,0,.9)'}}>{small}</div> : null}
      <div style={{fontFamily: font.display, fontWeight: 800, fontSize: small ? 268 : 252, letterSpacing: '-.005em', color: ivory, textShadow: '0 10px 60px rgba(0,0,0,.75), 0 2px 10px rgba(0,0,0,.5)'}}>{text}</div></div></AbsoluteFill>;
};
const Lower: React.FC<{text: string; dur: number}> = ({text, dur}) => { const f = useCurrentFrame(), a = interpolate(f, [0, 8], [0, 1], clamp) * interpolate(f, [dur - 4, dur], [1, 0], clamp); return <div style={{position: 'absolute', left: 0, right: 0, top: 838, textAlign: 'center', opacity: a, fontFamily: font.display, fontWeight: 600, fontSize: 50, letterSpacing: `${0.3 + f * 0.0012}em`, color: ivory, textShadow: '0 0 30px rgba(0,0,0,.95), 0 2px 8px rgba(0,0,0,.9)'}}>{text}</div>; };
/** the long thin light of a cinema lens */
const Flare: React.FC<{f: number}> = ({f}) => {
  const a = Math.exp(-Math.max(0, f) / 11) + 0.16 * interpolate(f, [30, 60, 110], [0, 1, 0], clamp), w = interpolate(f, [0, 7], [500, 2300], {...clamp, easing: out4}), x = interpolate(f, [0, 120], [0, 150], clamp);
  return <AbsoluteFill style={{mixBlendMode: 'screen', opacity: Math.min(1, a)}}><div style={{position: 'absolute', left: 960 - w / 2 + x, top: 531, width: w, height: 7, borderRadius: 9, filter: 'blur(3px)', background: 'linear-gradient(90deg,rgba(90,150,255,0),rgba(150,190,255,.9) 38%,#fff 50%,rgba(255,214,140,.9) 62%,rgba(244,160,60,0))'}} />
    <div style={{position: 'absolute', left: 960 - w / 2 + x, top: 455, width: w, height: 160, filter: 'blur(44px)', background: 'radial-gradient(50% 50% at 50% 50%,rgba(255,226,170,.75),rgba(110,150,255,.22) 45%,rgba(0,0,0,0))'}} /></AbsoluteFill>;
};
const Logo: React.FC<{l: Trailer3Edit['logo']}> = ({l}) => {
  const f = useCurrentFrame(), dur = l.to - l.from, a = interpolate(f, [0, 3], [0, 1], clamp), k = interpolate(f, [0, 9], [1.5, 1], {...clamp, easing: out4}) + f * 0.00032, tr = interpolate(f, [0, 60], [0.03, -0.006], {...clamp, easing: Easing.out(Easing.cubic)}), b = interpolate(f, [0, 7], [26, 0], clamp), shine = interpolate(f, [18, 62], [-30, 130], clamp), p = interpolate(f, [12, 44], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)}), q = interpolate(f, [58, 76], [0, 1], {...clamp, easing: out4}), r = interpolate(f, [82, 98], [0, 1], {...clamp, easing: out4}), off = interpolate(f, [dur - 16, dur - 2], [1, 0], clamp), jit = Math.exp(-f / 5) * 9;
  return <AbsoluteFill style={{opacity: a * off}}><AbsoluteFill style={{background: 'radial-gradient(1300px 430px at 50% 50%,rgba(3,6,14,.62) 0,rgba(3,6,14,.3) 60%,rgba(3,6,14,0) 100%)'}} /><Flare f={f} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 384, textAlign: 'center', transform: `translate(${Math.sin(f * 8) * jit}px,${Math.cos(f * 10) * jit}px) scale(${k})`, filter: b > 0.3 ? `blur(${b}px)` : undefined}}>
      <span style={{fontFamily: font.display, fontWeight: 800, fontSize: 286, lineHeight: '300px', letterSpacing: `${tr}em`, padding: '0 40px 30px', color: 'transparent', WebkitBackgroundClip: 'text', backgroundClip: 'text', backgroundImage: `linear-gradient(104deg,rgba(255,255,255,0) ${shine - 13}%,#fffdf4 ${shine}%,rgba(255,255,255,0) ${shine + 13}%),linear-gradient(180deg,#FBF6EA 0,#F5EBD2 46%,#DDB868 78%,#F3D48E 100%)`}}>Stationwalk</span></div>
    <svg width={1920} height={1080} style={{position: 'absolute'}}><path d="M210 716H1710" pathLength={1} stroke={c.gold} strokeWidth={5} strokeLinecap="round" strokeDasharray={1} strokeDashoffset={1 - p} /><circle cx={210} cy={716} r={10 * Math.min(1, p * 8)} fill={ivory} stroke={c.gold} strokeWidth={4} />{p > 0 && p < 1 ? <circle cx={210 + 1500 * p} cy={716} r={9} fill="#fff" style={{filter: 'drop-shadow(0 0 16px #F4C15D)'}} /> : null}</svg>
    <div style={{position: 'absolute', left: 0, right: 0, top: 752, textAlign: 'center', opacity: q, transform: `translateY(${(1 - q) * 14}px)`, fontFamily: font.display, fontStyle: 'italic', fontWeight: 500, fontSize: 56, color: ivory, textShadow: '0 2px 16px rgba(0,0,0,.9)'}}>{l.line}</div>
    <div style={{position: 'absolute', left: 0, right: 0, top: 846, textAlign: 'center', opacity: r, fontFamily: font.body, fontWeight: 650, fontSize: 30, letterSpacing: '.34em', color: c.gold, textShadow: '0 2px 12px rgba(0,0,0,.95)'}}>{l.small}</div></AbsoluteFill>;
};
export const Trailer3: React.FC<{edit: Trailer3Edit}> = ({edit: e}) => <AbsoluteFill style={{background: '#000'}}>
  <Video src={staticFile('picture.mp4')} muted style={{width: 1920, height: 1080}} />
  {e.places.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Place text={t.text} dur={t.to - t.from} /></Sequence>)}
  {e.slams.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Slam {...t} dur={t.to - t.from} /></Sequence>)}
  {e.lower.map((t) => <Sequence key={t.from} from={t.from} durationInFrames={t.to - t.from}><Lower text={t.text} dur={t.to - t.from} /></Sequence>)}
  <Sequence from={e.credit.from} durationInFrames={e.credit.to - e.credit.from}><div style={{position: 'absolute', left: 60, bottom: 46, fontFamily: font.body, fontWeight: 500, fontSize: 22, color: 'rgba(245,241,232,.6)'}}>{e.credit.text}</div></Sequence>
  <Sequence from={e.logo.from} durationInFrames={e.logo.to - e.logo.from}><Logo l={e.logo} /></Sequence>
  <Audio src={staticFile('mix.wav')} />
</AbsoluteFill>;
