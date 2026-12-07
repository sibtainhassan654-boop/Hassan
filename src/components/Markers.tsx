import React from 'react';
import {Easing, interpolate} from 'remotion';
import type {Timeline} from '../lib/timeline';
import {theme} from '../theme';
import type {EpisodeData, LngLat} from '../types';

type Project = (ll: LngLat) => {x: number; y: number};

/** Frame at which each stop's marker appears. */
const revealFrames = (data: EpisodeData, tl: Timeline): number[] =>
  data.stops.map((_, i) => {
    if (i === 0) {
      const intro = tl.segments[0];
      return intro.start + Math.round((intro.end - intro.start) * 0.62);
    }
    const arrive = tl.segments.find((s) => s.kind === 'arrive' && s.stop === i);
    return arrive ? arrive.start - 6 : 0;
  });

export const MarkerLayer: React.FC<{
  data: EpisodeData;
  tl: Timeline;
  frame: number;
  project: Project;
  zoom: number;
  head: {x: number; y: number} | null;
}> = ({data, tl, frame, project, zoom, head}) => {
  const reveals = revealFrames(data, tl);
  const current = tl.segments.find((s) => frame >= s.start && frame < s.end);
  const focusStop = current && (current.kind === 'arrive' || current.kind === 'card') ? current.stop : undefined;
  const scaleZ = interpolate(zoom, [13, 17.5], [0.62, 1.05], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <div style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}>
      {data.stops.map((s, i) => {
        const t = frame - reveals[i];
        if (t < 0) return null;
        const pop = interpolate(t, [0, 10, 16], [0, 1.18, 1], {
          extrapolateRight: 'clamp',
          easing: Easing.out(Easing.quad),
        });
        const p = project(s.coord);
        const isFocus = focusStop === i;
        const size = (s.kind === 'start' ? 64 : 76) * scaleZ * (isFocus ? 1.15 : 1);
        const pulse = isFocus ? (Math.sin(frame / 6) + 1) / 2 : 0;
        return (
          <div
            key={s.id}
            style={{
              position: 'absolute',
              left: p.x,
              top: p.y,
              transform: `translate(-50%, -100%) scale(${pop})`,
              transformOrigin: '50% 100%',
            }}
          >
            {/* pin */}
            <div style={{position: 'relative', width: size, height: size * 1.32}}>
              {isFocus ? (
                <div
                  style={{
                    position: 'absolute',
                    left: size / 2 - size * (0.9 + pulse * 0.5),
                    top: size * 1.32 - size * (0.45 + pulse * 0.25),
                    width: size * (1.8 + pulse),
                    height: size * (0.9 + pulse * 0.5),
                    borderRadius: '50%',
                    border: `3px solid ${theme.gold}`,
                    opacity: 0.7 - pulse * 0.6,
                  }}
                />
              ) : null}
              <svg width={size} height={size * 1.32} viewBox="0 0 100 132" style={{position: 'absolute', overflow: 'visible'}}>
                <defs>
                  <linearGradient id={`g${i}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0" stopColor={theme.goldBright} />
                    <stop offset="1" stopColor={theme.goldDeep} />
                  </linearGradient>
                  <filter id={`s${i}`} x="-50%" y="-50%" width="200%" height="200%">
                    <feDropShadow dx="0" dy="6" stdDeviation="7" floodColor="#000" floodOpacity="0.65" />
                  </filter>
                </defs>
                <ellipse cx="50" cy="128" rx="20" ry="6" fill="#000" opacity="0.45" />
                <path
                  d="M50 130 C 34 104, 4 84, 4 50 A 46 46 0 1 1 96 50 C 96 84, 66 104, 50 130 Z"
                  fill={s.kind === 'start' ? theme.navy : `url(#g${i})`}
                  stroke={s.kind === 'start' ? theme.gold : '#FFF3D0'}
                  strokeWidth={s.kind === 'start' ? 6 : 3}
                  filter={`url(#s${i})`}
                />
              </svg>
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  width: size,
                  height: size,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontFamily: theme.fontBody,
                  fontWeight: 800,
                  fontSize: size * (s.kind === 'start' ? 0.36 : 0.46),
                  color: s.kind === 'start' ? theme.gold : theme.ink,
                  letterSpacing: s.kind === 'start' ? 1 : 0,
                }}
              >
                {s.kind === 'start' ? <TrainIcon size={size * 0.5} /> : s.number}
              </div>
            </div>
          </div>
        );
      })}
      {head ? (
        <div
          style={{
            position: 'absolute',
            left: head.x,
            top: head.y,
            width: 30,
            height: 30,
            marginLeft: -15,
            marginTop: -15,
            borderRadius: '50%',
            background: '#FFF6DA',
            boxShadow: `0 0 0 6px ${theme.gold}88, 0 0 40px 18px ${theme.gold}AA`,
          }}
        />
      ) : null}
    </div>
  );
};

export const TrainIcon: React.FC<{size: number; color?: string}> = ({size, color = theme.gold}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round">
    <rect x="5" y="3" width="14" height="13" rx="3" />
    <path d="M5 10h14M9 20l-2 2M15 20l2 2M9 16v.01M15 16v.01" />
  </svg>
);
