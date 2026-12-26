// Short silent explainers. Everything on screen is drawn here, no film footage.
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';

export interface ExplainerProps {
  scene: 'dolly-zoom' | 'steps' | 'cinematic'; photo?: string; credit?: string; title: string; section: string; handle: string; source?: string;
  steps: {title: string; text: string}[];
  look: {bg: string; ink: string; accent: string; second: string; spine: string; spineInk: string; display: string};
  fonts: string;
  [key: string]: unknown;
}
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
export const INTRO = 75, STEP = 120, OUTRO = 45;
export const frames = (p: {scene: string; steps: unknown[]}) => INTRO + p.steps.length * STEP + OUTRO;

/** The person keeps the same size on screen while the room behind changes: the whole trick of the dolly zoom */
function DollyZoom({look, t}: {look: ExplainerProps['look']; t: number}) {
  // camera distance to the person, in metres. Focal length follows, so that the person keeps their size.
  const d = interpolate(t, [0, 1], [7, 1.6]), size = 330;
  const w = 960, h = 720, cx = w / 2, floor = 640;
  const at = (z: number) => (size * d) / (d + z); // how large 1.7 m is at z metres behind the person
  const head = floor - size;
  const eye = head + 40;
  const y = (z: number, height: number) => eye + ((1.55 - height) / 1.7) * at(z);
  const x = (z: number, side: number) => cx + (side / 1.7) * at(z);
  const depths = [0, 1.5, 3, 4.5, 6, 8, 10, 12];
  return (
    <svg viewBox={`0 0 ${w} ${h}`} style={{width: '100%', display: 'block', background: '#0d0b09'}}>
      <rect width={w} height={h} fill={look.second} />
      <path d={`M0 ${h}L${x(12, -1.9)} ${y(12, 0)}H${x(12, 1.9)}L${w} ${h}Z`} fill="#5a4630" />
      {depths.map((z) => <path key={z} d={`M${x(z, -1.9)} ${y(z, 0)}V${y(z, 2.9)}H${x(z, 1.9)}V${y(z, 0)}Z`} fill="none" stroke={look.ink} strokeOpacity={0.5} strokeWidth={2.5} />)}
      {[-1.9, 1.9].map((s) => <g key={s}><path d={`M${x(-1.2, s)} ${y(-1.2, 0)}L${x(12, s)} ${y(12, 0)}M${x(-1.2, s)} ${y(-1.2, 2.9)}L${x(12, s)} ${y(12, 2.9)}`} stroke={look.ink} strokeOpacity={0.5} strokeWidth={2.5} /></g>)}
      <rect x={x(12, 0.75)} y={y(12, 2.1)} width={x(12, 1.6) - x(12, 0.75)} height={y(12, 0) - y(12, 2.1)} fill={look.accent} />
      <g fill={look.ink}><circle cx={cx} cy={head + 40} r={40} /><path d={`M${cx - 66} ${floor}v-150a66 66 0 0 1 132 0v150z`} /></g>
      <path d={`M${cx - 130} ${head}h36M${cx - 130} ${floor}h36M${cx - 112} ${head}V${floor}`} stroke={look.accent} strokeWidth={5} fill="none" />
    </svg>
  );
}
function TopView({look, t}: {look: ExplainerProps['look']; t: number}) {
  const d = interpolate(t, [0, 1], [7, 1.6]), px = 760, cam = px - d * 88, half = (0.95 / d) * (px - cam);
  return (
    <svg viewBox="0 0 960 190" style={{width: '100%', display: 'block'}}>
      <path d={`M${cam} 95L${px} ${95 - half}V${95 + half}Z`} fill={look.accent} opacity={0.35} />
      <circle cx={px} cy={95} r={24} fill={look.ink} />
      <g transform={`translate(${cam} 95)`} fill={look.accent}><rect x={-62} y={-24} width={52} height={48} rx={6} /><path d="M-10 -11l24 -14v50l-24 -14z" /></g>
      <text x={px + 44} y={105} fontSize={30} fontWeight={650} fill={look.ink}>person</text>
      <text x={cam - 36} y={165} fontSize={30} fontWeight={650} fill={look.ink} textAnchor="middle">{`${d.toFixed(1)} m, ${Math.round(24 * (d / 1.6))} mm`}</text>
    </svg>
  );
}

/** Slow push into a still photo with one line of text at a time, in a wide film frame */
function Cinematic(p: ExplainerProps) {
  const f = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const zoom = interpolate(f, [0, durationInFrames], [1.04, 1.22]);
  const line = f < INTRO ? null : p.steps[Math.min(p.steps.length - 1, Math.floor((f - INTRO) / STEP))];
  const local = (f - INTRO) % STEP;
  const show = f >= INTRO + p.steps.length * STEP ? 1 : interpolate(local, [0, 14, STEP - 12, STEP], [0, 1, 1, 0], clamp);
  const gloock = p.look.display === 'gloock';
  return (
    <AbsoluteFill style={{background: '#0b0a09', color: '#f4ecdf', fontFamily: 'Archivo'}}>
      <style>{p.fonts}</style>
      <div style={{position: 'absolute', left: 0, right: 0, top: 190, height: 760, overflow: 'hidden'}}>
        <img src={p.photo} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${zoom}) translateX(${interpolate(f, [0, durationInFrames], [-1.5, 1.5])}%)`}} />
      </div>
      <div style={{position: 'absolute', left: 64, right: 64, top: 56, fontSize: 66, lineHeight: 1.05, fontFamily: gloock ? 'Gloock' : 'Archivo', fontWeight: gloock ? 400 : 850, fontStretch: gloock ? undefined : '76%', opacity: interpolate(f, [8, 28], [0, 1], clamp)}}>{p.title}</div>
      {line && <div style={{position: 'absolute', left: 64, right: 64, top: 1000, opacity: show}}><div style={{fontSize: 48, fontWeight: 800, fontStretch: '80%', color: '#f0b35a'}}>{line.title}</div><div style={{fontSize: 38, lineHeight: 1.3, marginTop: 8}}>{line.text}</div></div>}
      <div style={{position: 'absolute', left: 64, right: 64, bottom: 34, fontSize: 21, opacity: 0.75, display: 'flex', justifyContent: 'space-between', gap: 24}}><span>{[`Photo: ${p.credit}`, p.source && `Source: ${p.source}`].filter(Boolean).join('. ')}</span><span style={{whiteSpace: 'nowrap'}}>{p.handle ? `@${p.handle}` : ''}</span></div>
    </AbsoluteFill>
  );
}

export function Explainer(p: ExplainerProps) {
  return p.scene === 'cinematic' ? <Cinematic {...p} /> : <Page {...p} />;
}
function Page(p: ExplainerProps) {
  const f = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const {look} = p;
  const step = Math.floor((f - INTRO) / STEP), n = p.steps.length;
  const titleSize = interpolate(f, [INTRO - 25, INTRO], [132, 74], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const reveal = interpolate(f, [INTRO - 10, INTRO + 12], [0, 1], clamp);
  // forward during the first half of the steps, back in the second half
  const run = (f - INTRO) / (n * STEP);
  const t = interpolate(run, [0.08, 0.46, 0.56, 0.92], [0, 1, 1, 0], {...clamp, easing: Easing.inOut(Easing.sin)});
  const now = p.steps[Math.max(0, Math.min(n - 1, step))];
  const local = (f - INTRO) % STEP;
  const show = step < 0 ? 0 : step >= n ? 1 : interpolate(local, [0, 10], [0, 1], clamp);
  const gloock = look.display === 'gloock';
  return (
    <AbsoluteFill style={{background: look.bg, color: look.ink, fontFamily: 'Archivo', display: 'grid', gridTemplateColumns: '64px minmax(0,1fr)'}}>
      <style>{p.fonts}</style>
      <div style={{background: look.spine, color: look.spineInk, writingMode: 'vertical-rl', transform: 'rotate(180deg)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '40px 0', fontSize: 25, fontWeight: 650}}>
        <span>{p.section}</span><span>{p.handle ? `@${p.handle}` : ''}</span>
      </div>
      <div style={{padding: 56, display: 'flex', flexDirection: 'column', gap: 34, minWidth: 0}}>
        <div style={{fontFamily: gloock ? 'Gloock' : 'Archivo', fontWeight: gloock ? 400 : 850, fontStretch: gloock ? undefined : '76%', fontSize: titleSize, lineHeight: 1.03, letterSpacing: '-.008em'}}>{p.title}</div>
        {p.scene === 'dolly-zoom' ? (
          <div style={{opacity: reveal}}><DollyZoom look={look} t={t} /><TopView look={look} t={t} /></div>
        ) : (
          <div style={{flex: 1, display: 'flex', flexDirection: 'column', gap: 0, opacity: reveal, justifyContent: 'space-evenly'}}>
            {p.steps.map((s, i) => {
              const seen = interpolate(f, [INTRO + i * STEP, INTRO + i * STEP + 14], [0.16, 1], clamp);
              const w = interpolate(f, [INTRO + i * STEP, INTRO + (i + 1) * STEP], [0, 100], clamp);
              return (
                <div key={i} style={{opacity: seen, paddingTop: 22, position: 'relative', borderTop: `5px solid ${look.second}`}}>
                  <div style={{position: 'absolute', top: -5, left: 0, height: 5, width: `${w}%`, background: look.accent}} />
                  <div style={{fontSize: 54, fontWeight: 800, fontStretch: '80%', color: look.accent, lineHeight: 1.1}}>{s.title}</div>
                  <div style={{fontSize: 38, lineHeight: 1.3, marginTop: 8}}>{s.text}</div>
                </div>
              );
            })}
          </div>
        )}
        {p.scene === 'dolly-zoom' && <div style={{opacity: show, minHeight: 150}}><div style={{fontSize: 46, fontWeight: 800, fontStretch: '80%', color: look.accent}}>{now.title}</div><div style={{fontSize: 37, lineHeight: 1.3, marginTop: 6}}>{now.text}</div></div>}
        {p.source && <div style={{marginTop: 'auto', fontSize: 23, opacity: interpolate(f, [durationInFrames - 100, durationInFrames - 80], [0, 0.8], clamp)}}>Source: {p.source}</div>}
      </div>
    </AbsoluteFill>
  );
}
