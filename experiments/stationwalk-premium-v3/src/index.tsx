import '@fontsource-variable/playfair-display'; import '@fontsource-variable/inter';
import React from 'react';
import {AbsoluteFill, Audio, Composition, Img, registerRoot, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {MapFlight} from './three/MapFlight'; import {GateThree} from './three/GateThree';
import {ease} from './three/path'; import {nuernberg} from './flights'; import {c, font, safe} from './theme';
type Track = Record<string, number[] & number>[];
type Props = {city: any; well: Track; gate: Track; blocks?: any; sound?: string; mapFrames?: boolean};
const A = 195, B = 180, C = 180, END = 45;
/** All sizes are written for 1080 x 1920 and scale with the picture. */
const Stage: React.FC<{children: React.ReactNode}> = ({children}) => { const {width} = useVideoConfig(); return <div style={{position: 'absolute', width: 1080, height: 1920, transform: `scale(${width / 1080})`, transformOrigin: '0 0', color: c.white, fontFamily: font.body}}>{children}</div>; };
const shade = '0 2px 22px rgba(5,10,20,.95), 0 0 5px rgba(5,10,20,.8)';
/** Rendered picture sequence with a soft glow round bright parts and darker corners. */
const Frames: React.FC<{name: string; glow?: number}> = ({name, glow = 0.3}) => { const f = useCurrentFrame(), src = staticFile(`seq/${name}/${String(f).padStart(4, '0')}.jpg`), s: React.CSSProperties = {position: 'absolute', width: '100%', height: '100%', objectFit: 'cover'};
  return <AbsoluteFill style={{background: c.navy}}><Img src={src} style={s} /><Img src={src} style={{...s, filter: 'brightness(.8) contrast(2.1) blur(14px)', mixBlendMode: 'screen', opacity: glow}} /></AbsoluteFill>; };
const Vignette = () => <AbsoluteFill style={{background: 'radial-gradient(ellipse 75% 62% at 50% 46%, transparent 55%, rgba(5,9,18,.55) 100%), linear-gradient(rgba(8,14,27,.55), transparent 24%, transparent 72%, rgba(8,14,27,.6))'}} />;
const Tag: React.FC<{children: React.ReactNode}> = ({children}) => <div style={{position: 'absolute', left: safe.left, bottom: safe.bottom, fontSize: 27, fontWeight: 560, letterSpacing: 0.3, textShadow: shade, opacity: 0.94, lineHeight: 1.4, maxWidth: 1080 - safe.left - safe.right}}>{children}</div>;
const Title: React.FC<{over: string; main: React.ReactNode; from: number; to: number}> = ({over, main, from, to}) => { const t = useCurrentFrame() / 30, a = ease(t, from, from + 0.5), o = a * (1 - ease(t, to - 0.35, to)); return o < 0.01 ? null : <div style={{position: 'absolute', left: safe.left, top: safe.top - 40, opacity: o, transform: `translateY(${(1 - a) * 26}px)`, textShadow: shade}}>
  <div style={{fontSize: 34, fontWeight: 600, color: c.gold, marginBottom: 6}}>{over}</div><div style={{fontFamily: font.display, fontWeight: 650, fontSize: 88, lineHeight: 1.04, maxWidth: 800}}>{main}</div></div>; };
const MapPart: React.FC<Props> = p => <AbsoluteFill><MapFlight city={p.city} flight={nuernberg} /><Vignette /><Stage><Title over="Nuremberg" main="From the station to the castle" from={0.1} to={1.9} /><Tag>Simplified 3D city model<br />Map © OpenStreetMap contributors, OpenMapTiles</Tag></Stage></AbsoluteFill>;
const at = (q: number[]): React.CSSProperties => ({position: 'absolute', left: q[0] * 1080, top: q[1] * 1920});
const WellPart: React.FC<Props> = ({well}) => { const f = useCurrentFrame(), t = f / 30, k = well[Math.min(f, well.length - 1)] as any; if (!k) return null; const wide = ease(t, 2.45, 2.8) * (1 - ease(t, 3.35, 3.7)), run = ease(t, 2.9, 3.4), done = ease(t, 5.3, 5.6), d = k.depth;
  return <AbsoluteFill><Frames name="well" /><Vignette /><Stage>
    <Title over="Nuremberg Castle" main={<>The Deep<br />Well</>} from={0.1} to={2.1} />
    {[10, 20, 30, 40, 50].map(m => <div key={m} style={{...at(k[`m${m}`]), opacity: wide, transform: 'translate(10px,-50%)', fontSize: 30, fontWeight: 650, color: c.gold, textShadow: shade}}>{m === 50 ? 'about 50 m' : `${m} m`}</div>)}
    <div style={{...at(k.top), opacity: wide, transform: 'translate(-50%,-150%)', fontSize: 32, fontWeight: 650, whiteSpace: 'nowrap', textShadow: shade}}>Sinwell Tower, 41 m</div>
    <div style={{position: 'absolute', left: safe.left, top: safe.top - 40, opacity: run, textShadow: shade}}><div style={{fontSize: 34, fontWeight: 600, color: c.gold}}>Depth</div>
      <div style={{fontFamily: font.body, fontVariantNumeric: 'tabular-nums', fontWeight: 720, fontSize: 132, lineHeight: 1.05}}>{done > 0.5 ? <><span style={{fontSize: 64, fontWeight: 600}}>about </span>50 m</> : `${Math.round(d)} m`}</div></div>
    <Tag>3D reconstruction<br />Rock layers illustrative</Tag></Stage></AbsoluteFill>; };
const GatePart: React.FC = () => { const t = useCurrentFrame() / 30, then = ease(t, 1.1, 1.4) * (1 - ease(t, 5.35, 5.65)); return <AbsoluteFill><Frames name="gate" glow={0.22} /><Vignette /><Stage>
  <Title over="Regensburg today" main="Porta Praetoria" from={0.1} to={1.8} /><Title over="Around AD 179" main={<>The Roman<br />north gate</>} from={2.0} to={4.9} /><Title over="Regensburg today" main="Porta Praetoria" from={5.2} to={9} />
  <Tag>{then > 0.5 ? <>Illustrative 3D reconstruction<br />Upper floors and total height are assumed</> : <>Simplified 3D model of the remains</>}</Tag></Stage></AbsoluteFill>; };
const Dip: React.FC<{n: number; first?: boolean}> = ({n, first}) => { const f = useCurrentFrame(); return <AbsoluteFill style={{background: '#070d18', opacity: Math.max(0, first ? 0 : 1 - f / 7, 1 - (n - 1 - f) / 6)}} />; };
const End = () => { const t = useCurrentFrame() / 30; return <AbsoluteFill style={{background: c.navy}}><Stage><div style={{position: 'absolute', left: safe.left, right: safe.right, top: 760, opacity: ease(t, 0, 0.5)}}><div style={{fontFamily: font.display, fontSize: 104, fontWeight: 650, color: c.gold}}>Stationwalk</div><div style={{fontSize: 36, marginTop: 18, lineHeight: 1.4}}>3D test film. All scenes are computer models.<br />Map © OpenStreetMap contributors, OpenMapTiles</div></div></Stage></AbsoluteFill>; };
const Demo: React.FC<Props> = p => { let s = 0; const part = (n: number, e: React.ReactNode) => { const r = <Sequence from={s} durationInFrames={n}>{e}<Dip n={n} first={s === 0} /></Sequence>; s += n; return r; }; return <AbsoluteFill style={{background: c.navy}}>{part(A, <MapPart {...p} />)}{part(B, <WellPart {...p} />)}{part(C, <GatePart />)}{part(END, <End />)}</AbsoluteFill>; };
const wrap = (X: React.FC<any>) => (p: Props) => <AbsoluteFill><X {...p} />{p.sound && <Audio src={staticFile(p.sound)} />}</AbsoluteFill>;
const load = (...k: string[]) => async ({props}: any) => { const r: any = {...props}; const j = async (f: string) => { const x = await fetch(staticFile(f)); return x.ok ? x.json() : null; }; for (const n of k) r[n] = await j({city: 'nuernberg.json', well: 'well-track.json', blocks: 'gate-blocks.json'}[n]!); return {props: r}; };
const size = {fps: 30, width: 720, height: 1280, defaultProps: {city: null, well: [], gate: []} as any};
registerRoot(() => <>
  <Composition id="TestA" component={wrap(MapPart)} durationInFrames={A} {...size} calculateMetadata={load('city')} />
  <Composition id="TestB" component={wrap(WellPart)} durationInFrames={B} {...size} calculateMetadata={load('well')} />
  <Composition id="TestC" component={wrap(GatePart)} durationInFrames={C} {...size} />
  <Composition id="Demo" component={wrap(Demo)} durationInFrames={A + B + C + END} {...size} calculateMetadata={load('city', 'well')} />
  <Composition id="GateThree" component={GateThree} durationInFrames={C} {...size} calculateMetadata={load('blocks')} />
</>);
