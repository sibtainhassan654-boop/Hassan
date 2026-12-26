// Someone else's free footage inside the magazine page: visible credit, own title, own notes. The picture itself is never altered.
import {AbsoluteFill, Freeze, interpolate, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

export interface Note {from: number; to: number; text: string; /** a ring on the picture, 0 to 1 */ x?: number; y?: number}
/** Wide footage gets a square page, so that no large empty space stays below it */
export const pageHeight = (ratio: number) => (ratio > 1.5 ? 1080 : 1350);
export interface ClipProps {file: string; start: number; end: number; title: string; notes: Note[]; subtitles: Note[]; credit: string; section: string; handle: string; ratio: number; mute: boolean; fonts: string; look: {bg: string; ink: string; accent: string; second: string; spine: string; spineInk: string; display: string}; [k: string]: unknown}
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export function Clip(p: ClipProps) {
  const f = useCurrentFrame(), {fps} = useVideoConfig(), t = f / fps, {look} = p;
  const W = 1016, H = Math.min(760, Math.round(W / p.ratio));
  const now = (l: Note[]) => l.find((n) => t >= n.from && t < n.to);
  const note = now(p.notes), sub = now(p.subtitles), g = look.display === 'gloock';
  const fade = note ? interpolate(t, [note.from, note.from + 0.25, note.to - 0.25, note.to], [0, 1, 1, 0], clamp) : 0;
  return (
    <AbsoluteFill style={{background: look.bg, color: look.ink, fontFamily: 'Archivo'}}>
      <style>{p.fonts}</style>
      <div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: 64, background: look.spine, color: look.spineInk, writingMode: 'vertical-rl', transform: 'rotate(180deg)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '40px 0', fontSize: 25, fontWeight: 650}}><span>{p.section}</span><span>{p.handle ? `@${p.handle}` : ''}</span></div>
      <div style={{position: 'absolute', left: 64, right: 0, top: 0, bottom: 0, display: 'flex', flexDirection: 'column'}}>
        <div style={{padding: '38px 48px 26px', fontFamily: g ? 'Gloock' : 'Archivo', fontWeight: g ? 400 : 850, fontStretch: g ? undefined : '76%', fontSize: p.title.length > 34 ? 60 : 74, lineHeight: 1.05}}>{p.title}</div>
        <div style={{position: 'relative', width: W, height: H, background: '#000', overflow: 'hidden', flex: 'none'}}>
          <OffthreadVideo src={staticFile(p.file)} startFrom={Math.round(p.start * fps)} endAt={Math.round(p.end * fps) + 2} muted={p.mute} style={{width: '100%', height: '100%', objectFit: 'contain'}} />
          {note?.x !== undefined && note.y !== undefined && <div style={{position: 'absolute', left: note.x * W - 70, top: note.y * H - 70, width: 140, height: 140, borderRadius: '50%', border: `7px solid ${look.accent}`, boxShadow: '0 0 0 2px rgba(0,0,0,.55), inset 0 0 0 2px rgba(0,0,0,.55)', opacity: fade}} />}
          {sub && <div style={{position: 'absolute', left: 40, right: 40, bottom: 22, textAlign: 'center'}}><span style={{background: 'rgba(0,0,0,.78)', color: '#fff', fontSize: 32, lineHeight: 1.35, padding: '6px 14px', boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone'}}>{sub.text}</span></div>}
        </div>
        <div style={{height: 9, width: `${interpolate(t, [0, p.end - p.start], [0, 100], clamp)}%`, background: look.accent}} />
        <div style={{flex: 1, padding: '30px 48px', fontSize: 46, lineHeight: 1.24, fontWeight: 550, opacity: fade}}>{note?.text}</div>
        <div style={{padding: '0 48px 34px', fontSize: 22, opacity: 0.8}}>Footage: {p.credit}. Title and notes added.</div>
      </div>
    </AbsoluteFill>
  );
}
/** Nine moments of a video on one sheet, so that Claude can look at it */
export function Sheet({file, times, ratio}: {file: string; times: number[]; ratio: number; [k: string]: unknown}) {
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: '#222', display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 8, padding: 8, alignContent: 'start', fontFamily: 'sans-serif'}}>
      {times.map((t) => <div key={t} style={{position: 'relative', aspectRatio: String(ratio), background: '#000'}}><Freeze frame={0}><OffthreadVideo src={staticFile(file)} startFrom={Math.round(t * fps)} muted style={{width: '100%', height: '100%', objectFit: 'contain'}} /></Freeze><b style={{position: 'absolute', left: 6, top: 6, background: '#000', color: '#ff0', fontSize: 26, padding: '2px 8px'}}>{t.toFixed(1)} s</b></div>)}
    </AbsoluteFill>
  );
}
