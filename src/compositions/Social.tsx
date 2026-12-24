import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {safe, theme} from '../theme';
import type {CoverProps, OpenerProps} from '../../pipeline/social/types';

const Eyebrow: React.FC<{children: React.ReactNode; size?: number}> = ({children, size = 32}) => (
  <div style={{fontFamily: theme.fontBody, fontWeight: 700, fontSize: size, letterSpacing: size / 5, textTransform: 'uppercase', color: theme.gold}}>{children}</div>
);
const Credit: React.FC<{children: string; style?: React.CSSProperties}> = ({children, style}) => (
  <div style={{position: 'absolute', fontFamily: theme.fontBody, fontSize: 20, color: 'rgba(255,255,255,0.78)', textShadow: '0 1px 6px rgba(0,0,0,0.9)', ...style}}>{children}</div>
);
const sizeFor = (t: string, big: number) => Math.round(big * (t.length > 34 ? 0.66 : t.length > 24 ? 0.78 : t.length > 16 ? 0.9 : 1));

/** Cover image. A: photo on top, headline on navy. B: full-bleed photo, headline above. */
export const SocialCover: React.FC<CoverProps> = ({photo, focus, credit, headline, eyebrow, brand, variant, platform}) => {
  const img = (style: React.CSSProperties) => <Img src={staticFile(photo)} style={{position: 'absolute', objectFit: 'cover', objectPosition: `${focus} 50%`, ...style}} />;
  const title = (big: number) => (
    <div style={{fontFamily: theme.fontDisplay, fontWeight: 800, fontSize: sizeFor(headline, big), lineHeight: 1.02, color: theme.text, marginTop: 20, textWrap: 'balance' as never}}>{headline}</div>
  );
  if (platform === 'landscape') {
    return (
      <AbsoluteFill style={{background: theme.navy}}>
        {img({right: 0, top: 0, width: 760, height: 720})}
        <div style={{position: 'absolute', left: 520, top: 0, width: 160, height: 720, background: `linear-gradient(90deg, ${theme.navy}, rgba(11,19,34,0))`}} />
        <div style={{position: 'absolute', left: 56, top: 0, bottom: 0, width: 520, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
          <Eyebrow size={26}>{eyebrow}</Eyebrow>
          {title(104)}
        </div>
        <Credit style={{right: 20, bottom: 14, fontSize: 15}}>{credit}</Credit>
      </AbsoluteFill>
    );
  }
  if (variant === 'B') {
    return (
      <AbsoluteFill style={{background: theme.navy}}>
        {img({inset: 0, width: '100%', height: '100%'})}
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(7,11,20,0.9) 0%, rgba(7,11,20,0.74) 30%, rgba(7,11,20,0) 52%)'}} />
        <div style={{position: 'absolute', left: 80, right: 80, top: 300}}>
          <Eyebrow>{eyebrow}</Eyebrow>
          {title(150)}
        </div>
        <Credit style={{left: 80, bottom: platform === 'tiktok' ? 330 : 270}}>{credit}</Credit>
      </AbsoluteFill>
    );
  }
  // the photo runs to y = 1130; everything readable sits between y = 240 and y = 1680 (3:4 crop)
  return (
    <AbsoluteFill style={{background: theme.navy}}>
      {img({left: 0, top: 0, width: 1080, height: 1130})}
      <div style={{position: 'absolute', left: 0, right: 0, top: 1130, height: 8, background: theme.gold}} />
      <Credit style={{right: 28, top: 1090}}>{credit}</Credit>
      <div style={{position: 'absolute', left: 80, right: 80, top: 1200}}>
        <Eyebrow>{eyebrow}</Eyebrow>
        {title(148)}
      </div>
      {brand ? (
        <div style={{position: 'absolute', left: 80, top: 1610, fontFamily: theme.fontBody, fontWeight: 600, fontSize: 30, color: theme.textDim}}>{brand}</div>
      ) : null}
    </AbsoluteFill>
  );
};

/** Photo-first opening: replaces the dark map in the first seconds of the finished video. */
export const HookOpener: React.FC<OpenerProps> = ({photos, hook, eyebrow, brand, frames}) => {
  const f = useCurrentFrame();
  // the hook stays on the photo it talks about; the other stops follow with their own names
  const first = photos.length > 1 ? Math.round(frames * 0.6) : frames;
  const each = (frames - first) / Math.max(1, photos.length - 1);
  const i = f < first ? 0 : Math.min(photos.length - 1, 1 + Math.floor((f - first) / each));
  const local = i === 0 ? f : f - first - (i - 1) * each;
  const zoom = interpolate(local, [0, i === 0 ? first : each], [1.02, 1.08]);
  const p = photos[i];
  const line = i === 0 ? hook : p.name;
  return (
    <AbsoluteFill style={{background: theme.navy}}>
      <Img src={staticFile(p.file)} style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${p.focus} 50%`, transform: `scale(${zoom})`}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(7,11,20,0.88) 0%, rgba(7,11,20,0.7) 26%, rgba(7,11,20,0) 46%)'}} />
      <div style={{position: 'absolute', left: safe.left, right: safe.right, top: safe.top}}>
        <Eyebrow>{eyebrow}</Eyebrow>
        <div style={{fontFamily: theme.fontDisplay, fontWeight: 800, fontSize: sizeFor(line, 124), lineHeight: 1.06, color: theme.text, marginTop: 18, textWrap: 'balance' as never, textShadow: '0 4px 30px rgba(0,0,0,0.6)'}}>{line}</div>
      </div>
      {brand ? <div style={{position: 'absolute', left: safe.left, top: 1360, fontFamily: theme.fontBody, fontWeight: 700, fontSize: 28, color: theme.text, textShadow: '0 1px 8px rgba(0,0,0,0.9)'}}>{brand}</div> : null}
      <Credit style={{left: safe.left, top: 1402}}>{p.credit}</Credit>
    </AbsoluteFill>
  );
};
