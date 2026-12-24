import React from 'react';
import {AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import type {RouteGeometry} from '../lib/camera';
import {travelledKm} from '../lib/camera';
import type {Segment, Timeline} from '../lib/timeline';
import {theme} from '../theme';
import type {EpisodeData, Stop} from '../types';
import {TrainIcon} from './Markers';


const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const easeOut = Easing.bezier(0.16, 1, 0.3, 1);

export const fmtKm = (m: number) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`);
export const fmtDuration = (min: number, lang: 'en' | 'de') => {
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  if (h === 0) return `${m} min`;
  return lang === 'de' ? `${h} Std ${m ? `${m} min` : ''}`.trim() : `${h} h ${m ? `${m} min` : ''}`.trim();
};

/** Vignette + top/bottom gradients so typography stays readable over the map. */
export const Vignette: React.FC<{strength?: number}> = ({strength = 1}) => (
  <AbsoluteFill
    style={{
      background: `linear-gradient(180deg, rgba(7,11,20,${0.85 * strength}) 0%, rgba(7,11,20,0) 22%, rgba(7,11,20,0) 72%, rgba(7,11,20,${0.9 * strength}) 100%),
        radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,${0.55 * strength}) 100%)`,
    }}
  />
);

const Eyebrow: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div
    style={{
      fontFamily: theme.fontBody,
      fontWeight: 700,
      fontSize: 26,
      letterSpacing: 7,
      textTransform: 'uppercase',
      color: theme.gold,
      ...style,
    }}
  >
    {children}
  </div>
);

export const country = (data: EpisodeData) => (data.language === 'de' ? 'Deutschland' : 'Germany');

export const IntroTitle: React.FC<{data: EpisodeData; seg: Segment}> = ({data, seg}) => {
  const frame = useCurrentFrame() - seg.start;
  const len = seg.end - seg.start;
  // the place is readable from the first frame: that frame decides whether someone stops scrolling
  const inP = interpolate(frame, [0, 14], [0.75, 1], {...clamp, easing: easeOut});
  const hookP = interpolate(frame, [26, 50], [0, 1], {...clamp, easing: easeOut});
  const out = interpolate(frame, [len * 0.55, len * 0.7], [1, 0], clamp);
  const startP = interpolate(frame, [len * 0.66, len * 0.78], [0, 1], {...clamp, easing: easeOut});
  const startOut = interpolate(frame, [len - 8, len], [1, 0], clamp);
  const lineW = interpolate(frame, [10, 44], [0, 320], {...clamp, easing: easeOut});
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 250, left: 80, right: 80, opacity: out}}>
        <Eyebrow style={{opacity: inP, transform: `translateY(${(1 - inP) * 20}px)`}}>
          {data.region.replace(/ · Germany$/, '')}
        </Eyebrow>
        <div
          style={{
            fontFamily: theme.fontDisplay,
            fontWeight: 800,
            fontSize: data.city.length > 14 ? 104 : 132,
            lineHeight: 1.0,
            color: theme.text,
            marginTop: 18,
            opacity: inP,
            transform: `translateY(${(1 - inP) * 40}px)`,
            textShadow: '0 8px 40px rgba(0,0,0,0.6)',
          }}
        >
          {data.city}
          <div style={{fontSize: 84, lineHeight: 1.1, marginTop: 10, color: theme.gold}}>{country(data)}</div>
        </div>
        <div style={{height: 4, width: lineW, background: theme.gold, marginTop: 30, borderRadius: 2}} />
        <div
          style={{
            fontFamily: theme.fontDisplay,
            fontStyle: 'italic',
            fontWeight: 500,
            fontSize: 56,
            lineHeight: 1.22,
            color: theme.text,
            marginTop: 34,
            opacity: hookP,
            transform: `translateY(${(1 - hookP) * 24}px)`,
            textShadow: '0 4px 24px rgba(0,0,0,0.8)',
          }}
        >
          {data.strings.hook}
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          bottom: 330,
          left: 0,
          right: 0,
          display: 'flex',
          justifyContent: 'center',
          opacity: startP * startOut,
          transform: `translateY(${(1 - startP) * 30}px)`,
        }}
      >
        <Pill>
          <TrainIcon size={40} />
          <span style={{marginLeft: 16}}>
            <span style={{color: theme.gold}}>{data.strings.start}</span> · {data.stops[0].name}
          </span>
        </Pill>
      </div>
    </AbsoluteFill>
  );
};

const Pill: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div
    style={{
      display: 'flex',
      alignItems: 'center',
      padding: '20px 34px',
      borderRadius: 999,
      background: theme.panel,
      border: `2px solid ${theme.panelBorder}`,
      fontFamily: theme.fontBody,
      fontWeight: 600,
      fontSize: 36,
      color: theme.text,
      boxShadow: '0 20px 60px rgba(0,0,0,0.5)',
      ...style,
    }}
  >
    {children}
  </div>
);

/** Top bar: series label + stop progress dots. Bottom: live counters. */
export const Hud: React.FC<{data: EpisodeData; tl: Timeline; geo: RouteGeometry}> = ({data, tl, geo}) => {
  const frame = useCurrentFrame();
  const introEnd = tl.segments[0].end;
  const outroStart = tl.segments.find((s) => s.kind === 'outro-overview')!.start;
  const vis =
    interpolate(frame, [introEnd - 20, introEnd], [0, 1], clamp) *
    interpolate(frame, [outroStart, outroStart + 15], [1, 0], clamp);
  if (vis <= 0) return null;
  const sights = data.stops.filter((s) => s.kind !== 'start');
  const reached = tl.segments.filter((s) => s.kind === 'arrive' && s.start <= frame).length;
  const km = travelledKm(tl, geo, frame);
  // scale km of geometry to provider distance for display consistency
  const scale = geo.fullKm > 0 ? data.totals.distanceM / 1000 / geo.fullKm : 1;
  const shownM = km * scale * 1000;
  return (
    <AbsoluteFill style={{opacity: vis}}>
      <div style={{position: 'absolute', top: 96, left: 70, right: 70, display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div>
          <Eyebrow style={{fontSize: 22, letterSpacing: 6}}>{data.strings.title}</Eyebrow>
          <div style={{fontFamily: theme.fontDisplay, fontWeight: 700, fontSize: 50, color: theme.text, marginTop: 4}}>{data.city}, {country(data)}</div>
        </div>
        <div style={{display: 'flex', gap: 10}}>
          {sights.map((s, i) => (
            <div
              key={s.id}
              style={{
                width: i < reached ? 30 : 14,
                height: 14,
                borderRadius: 7,
                background: i < reached ? theme.gold : 'rgba(255,255,255,0.22)',
              }}
            />
          ))}
        </div>
      </div>
      <div style={{position: 'absolute', bottom: 150, left: 70, right: 70, display: 'flex', gap: 22}}>
        <Counter label={data.strings.walked} value={fmtKm(shownM)} />
        <Counter label={data.strings.stop} value={`${reached} / ${sights.length}`} />
      </div>
    </AbsoluteFill>
  );
};

const Counter: React.FC<{label: string; value: string}> = ({label, value}) => (
  <div
    style={{
      padding: '18px 28px',
      borderRadius: 22,
      background: theme.panel,
      border: `1.5px solid ${theme.panelBorder}`,
      minWidth: 220,
    }}
  >
    <div style={{fontFamily: theme.fontBody, fontWeight: 600, fontSize: 20, letterSpacing: 4, textTransform: 'uppercase', color: theme.textDim}}>{label}</div>
    <div style={{fontFamily: theme.fontBody, fontWeight: 800, fontSize: 46, color: theme.text, fontVariantNumeric: 'tabular-nums'}}>{value}</div>
  </div>
);

export const EntryChip: React.FC<{stop: Stop; data: EpisodeData}> = ({stop, data}) => {
  const e = stop.entry;
  if (!e || e.status === 'unknown') return null;
  const txt = e.status === 'free' ? data.strings.free : `${data.strings.paid}${e.price ? ` · ${e.price}` : ''}`;
  return <Chip icon="€" text={txt} />;
};

const Chip: React.FC<{icon: string; text: string}> = ({icon, text}) => (
  <div
    style={{
      display: 'flex',
      alignItems: 'center',
      gap: 12,
      padding: '12px 22px',
      borderRadius: 999,
      border: `2px solid ${theme.panelBorder}`,
      background: 'rgba(244,193,93,0.10)',
      fontFamily: theme.fontBody,
      fontWeight: 600,
      fontSize: 30,
      color: theme.text,
    }}
  >
    <span style={{color: theme.gold, fontWeight: 800}}>{icon}</span>
    {text}
  </div>
);

/** Attraction card: real photo with Ken Burns, name, fact, visit time, entry. */
export const StopCard: React.FC<{data: EpisodeData; seg: Segment}> = ({data, seg}) => {
  const frame = useCurrentFrame() - seg.start;
  const len = seg.end - seg.start;
  const stop = data.stops[seg.stop!];
  const enter = interpolate(frame, [0, 16], [0, 1], {...clamp, easing: easeOut});
  const exit = interpolate(frame, [len - 12, len], [1, 0], {...clamp, easing: Easing.in(Easing.quad)});
  const vis = enter * exit;
  const kb = interpolate(frame, [0, len], [1.04, 1.16], clamp);
  const panX = interpolate(frame, [0, len], [-14, 14], clamp) * (stop.number % 2 ? 1 : -1);
  const textP = (d: number) => interpolate(frame, [8 + d, 24 + d], [0, 1], {...clamp, easing: easeOut});
  const photoH = 820;
  return (
    <AbsoluteFill style={{opacity: vis}}>
      <AbsoluteFill style={{background: 'rgba(5,8,15,0.55)'}} />
      <div
        style={{
          position: 'absolute',
          top: 230,
          left: 60,
          right: 60,
          borderRadius: 40,
          overflow: 'hidden',
          background: theme.navy,
          border: `2px solid ${theme.panelBorder}`,
          boxShadow: '0 40px 120px rgba(0,0,0,0.7)',
          transform: `translateY(${(1 - enter) * 120}px) scale(${0.94 + 0.06 * enter})`,
        }}
      >
        <div style={{position: 'relative', height: photoH, overflow: 'hidden'}}>
          {stop.clip ? (
            <Sequence from={seg.start} layout="none">
              <OffthreadVideo muted src={staticFile(stop.clip.file)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
            </Sequence>
          ) : stop.photo ? (
            <Img
              src={staticFile(stop.photo.file)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
                objectPosition: `50% ${stop.photo.focusY ?? 50}%`,
                transform: `scale(${kb}) translateX(${panX}px)`,
              }}
            />
          ) : (
            <AbsoluteFill style={{background: `linear-gradient(160deg, ${theme.navy}, #1b2740)`}} />
          )}
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 55%, rgba(11,19,34,0.95) 100%)'}} />
          <div
            style={{
              position: 'absolute',
              top: 34,
              left: 34,
              width: 108,
              height: 108,
              borderRadius: 54,
              background: `linear-gradient(180deg, ${theme.goldBright}, ${theme.goldDeep})`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: theme.fontBody,
              fontWeight: 800,
              fontSize: 52,
              color: theme.ink,
              boxShadow: '0 10px 30px rgba(0,0,0,0.5)',
            }}
          >
            {stop.number}
          </div>
          {stop.photo && !stop.clip ? (
            <div
              style={{
                position: 'absolute',
                right: 22,
                bottom: 16,
                maxWidth: 700,
                textAlign: 'right',
                fontFamily: theme.fontBody,
                fontSize: 19,
                color: 'rgba(255,255,255,0.78)',
                textShadow: '0 1px 4px #000',
              }}
            >
              Photo: {stop.photo.artist} · {stop.photo.license} · Wikimedia Commons
            </div>
          ) : null}
        </div>
        <div style={{padding: '30px 50px 50px'}}>
          <Eyebrow style={{opacity: textP(0), fontSize: 24}}>{stop.category}</Eyebrow>
          <div
            style={{
              fontFamily: theme.fontDisplay,
              fontWeight: 700,
              fontSize: stop.name.length > 26 ? 62 : 74,
              lineHeight: 1.06,
              color: theme.text,
              marginTop: 12,
              opacity: textP(3),
              transform: `translateY(${(1 - textP(3)) * 20}px)`,
            }}
          >
            {stop.name}
          </div>
          {stop.fact ? (
            <div
              style={{
                fontFamily: theme.fontBody,
                fontWeight: 400,
                fontSize: 35,
                lineHeight: 1.38,
                color: '#D9DDE6',
                marginTop: 20,
                opacity: textP(8),
                transform: `translateY(${(1 - textP(8)) * 20}px)`,
              }}
            >
              {stop.fact}
            </div>
          ) : null}
          <div style={{display: 'flex', flexWrap: 'wrap', gap: 16, marginTop: 30, opacity: textP(14)}}>
            <Chip icon="◷" text={`${data.strings.visit} ${stop.visitMinutes} min`} />
            <EntryChip stop={stop} data={data} />
            {stop.photoSpot ? <Chip icon="◉" text={data.language === 'de' ? 'Fotospot' : 'Photo spot'} /> : null}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** End: summary stats + photo spots + CTA. */
export const Outro: React.FC<{data: EpisodeData; tl: Timeline}> = ({data, tl}) => {
  const frame = useCurrentFrame();
  const statsSeg = tl.segments.find((s) => s.kind === 'outro-stats')!;
  const ctaSeg = tl.segments.find((s) => s.kind === 'outro-cta')!;
  const ovSeg = tl.segments.find((s) => s.kind === 'outro-overview')!;
  const f = frame - statsSeg.start;
  const t = data.totals;
  const lang = data.language;
  const count = (to: number, d = 0) => interpolate(f, [6 + d, 40 + d], [0, to], {...clamp, easing: easeOut});
  const statsIn = interpolate(f, [0, 18], [0, 1], {...clamp, easing: easeOut});
  const ctaP = interpolate(frame - ctaSeg.start, [0, 18], [0, 1], {...clamp, easing: easeOut});
  const titleP = interpolate(frame - ovSeg.start, [10, 34], [0, 1], {...clamp, easing: easeOut});
  const statsOut = interpolate(frame - ctaSeg.start, [0, 12], [1, 0.0], clamp);

  const budgetText = (() => {
    const fees = t.entryFeesEur;
    const food = t.foodEstimateEur;
    const unchecked = t.unverifiedFees ?? 0;
    // Never show "€0" when some stops charge entry but their price is unverified.
    const base =
      fees === 0
        ? unchecked
          ? lang === 'de' ? 'Eintritt vor Ort prüfen' : 'Entry: check on site'
          : lang === 'de' ? '€0 Eintritt' : '€0 entry'
        : `€${Math.round(count(fees, 24))}${unchecked ? '+' : ''}`;
    return food ? `${base} + ~€${food[0]}–${food[1]}` : base;
  })();

  const spots = data.stops.filter((s) => s.photoSpot).slice(0, 3);

  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 110, left: 70, right: 70, opacity: titleP}}>
        <Eyebrow>{data.strings.overview ? data.strings.summaryTitle : data.strings.routeOverview}</Eyebrow>
        <div style={{fontFamily: theme.fontDisplay, fontWeight: 800, fontSize: data.strings.overview ? (data.strings.overview.length > 40 ? 62 : 72) : 84, color: theme.text, lineHeight: 1.08, marginTop: 8, textWrap: 'balance' as never}}>
          {data.strings.overview ?? data.strings.summaryTitle}
        </div>
      </div>
      {f >= 0 ? (
        <div
          style={{
            position: 'absolute',
            left: 60,
            right: 60,
            bottom: 120,
            padding: '40px 44px 36px',
            borderRadius: 36,
            background: 'rgba(8,13,25,0.9)',
            border: `2px solid ${theme.panelBorder}`,
            boxShadow: '0 30px 90px rgba(0,0,0,0.6)',
            opacity: statsIn * statsOut,
            transform: `translateY(${(1 - statsIn) * 80}px)`,
          }}
        >
          <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', rowGap: 30, columnGap: 30}}>
            <Stat label={data.strings.totalStops} value={`${Math.round(count(t.stops))}`} />
            <Stat label={data.strings.totalDistance} value={`${(count(t.distanceM / 1000, 4)).toFixed(1)} km`} />
            <Stat label={data.strings.walkingTime} value={fmtDuration(count(t.walkMinutes, 8), lang)} />
            <Stat label={data.strings.tripDuration} value={fmtDuration(count(t.tripMinutes, 12), lang)} />
          </div>
          <div style={{height: 1.5, background: theme.panelBorder, margin: '30px 0 24px'}} />
          <Stat label={data.strings.budget} value={budgetText} small note={`${data.strings.feesNote}${t.foodEstimateEur ? ` ${data.strings.foodNote}` : ''}`} />
          {spots.length ? (
            <>
              <div style={{height: 1.5, background: theme.panelBorder, margin: '24px 0 20px'}} />
              <div style={{fontFamily: theme.fontBody, fontWeight: 600, fontSize: 22, letterSpacing: 4, textTransform: 'uppercase', color: theme.textDim}}>
                {data.strings.photoSpots}
              </div>
              <div style={{display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12}}>
                {spots.map((s) => (
                  <div key={s.id} style={{fontFamily: theme.fontBody, fontWeight: 600, fontSize: 32, color: theme.text}}>
                    <span style={{color: theme.gold, marginRight: 14}}>◉ {s.number}</span>
                    {s.name}
                  </div>
                ))}
              </div>
            </>
          ) : null}
        </div>
      ) : null}
      {frame >= ctaSeg.start ? (
        <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 300, opacity: ctaP}}>
          <div
            style={{
              margin: '0 70px',
              padding: '46px 50px',
              borderRadius: 36,
              background: `linear-gradient(180deg, ${theme.goldBright}, ${theme.gold})`,
              boxShadow: `0 30px 90px rgba(0,0,0,0.6), 0 0 80px ${theme.gold}55`,
              transform: `scale(${0.9 + 0.1 * ctaP})`,
              display: 'flex',
              alignItems: 'center',
              gap: 34,
            }}
          >
            <svg width="86" height="110" viewBox="0 0 24 30" style={{flexShrink: 0}}>
              <path d="M3 2h18v26l-9-6-9 6z" fill={theme.ink} />
            </svg>
            <div style={{fontFamily: theme.fontDisplay, fontWeight: 800, fontSize: data.strings.cta.length > 70 ? 50 : 58, lineHeight: 1.12, color: theme.ink}}>{data.strings.cta}</div>
          </div>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};

const Stat: React.FC<{label: string; value: string; small?: boolean; note?: string}> = ({label, value, small, note}) => (
  <div>
    <div style={{fontFamily: theme.fontBody, fontWeight: 600, fontSize: 22, letterSpacing: 4, textTransform: 'uppercase', color: theme.textDim}}>{label}</div>
    <div style={{fontFamily: theme.fontBody, fontWeight: 800, fontSize: small ? 50 : 64, color: theme.gold, fontVariantNumeric: 'tabular-nums', marginTop: 4}}>{value}</div>
    {note ? <div style={{fontFamily: theme.fontBody, fontSize: 22, color: theme.textDim, marginTop: 6}}>{note}</div> : null}
  </div>
);

export const AttributionBar: React.FC<{data: EpisodeData}> = ({data}) => (
  <div
    style={{
      position: 'absolute',
      bottom: 46,
      left: 40,
      right: 40,
      textAlign: 'center',
      fontFamily: theme.fontBody,
      fontSize: 19,
      color: 'rgba(220,226,240,0.62)',
      textShadow: '0 1px 3px #000',
    }}
  >
    {data.attribution.map} · {data.attribution.routing}
  </div>
);

export {Img};
