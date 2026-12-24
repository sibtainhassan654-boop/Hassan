import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {theme} from '../theme';
import type {EpisodeData} from '../types';
import {country, fmtKm} from '../components/Overlays';

/** Static cover image: hero photo + title + route stats. */
export const Thumbnail: React.FC<{data: EpisodeData}> = ({data}) => {
  const hero = data.stops.find((s) => s.photo && s.kind === 'sight')?.photo;
  const lengthLabel =
    data.length === 'half-day'
      ? data.language === 'de' ? 'Ein halber Tag' : 'Half a day in'
      : data.length === 'two-day'
        ? data.language === 'de' ? '2 Tage in' : '2 days in'
        : data.language === 'de' ? 'Ein Tag in' : 'One day in';
  return (
    <AbsoluteFill style={{background: theme.ink}}>
      {hero ? <Img src={staticFile(hero.file)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : null}
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(7,11,20,0.15) 0%, rgba(7,11,20,0.25) 40%, rgba(7,11,20,0.96) 78%)'}} />
      <div style={{position: 'absolute', left: 80, right: 80, bottom: 260}}>
        <div style={{fontFamily: theme.fontBody, fontWeight: 700, fontSize: 34, letterSpacing: 9, color: theme.gold, textTransform: 'uppercase'}}>
          {lengthLabel}
        </div>
        <div style={{fontFamily: theme.fontDisplay, fontWeight: 800, fontSize: data.city.length > 14 ? 120 : 160, lineHeight: 0.98, color: theme.text, marginTop: 14}}>
          {data.city}
          <div style={{fontSize: 96, lineHeight: 1.1, marginTop: 12, color: theme.gold}}>{country(data)}</div>
        </div>
        <div style={{height: 6, width: 260, background: theme.gold, margin: '36px 0', borderRadius: 3}} />
        <div style={{fontFamily: theme.fontBody, fontWeight: 700, fontSize: 48, color: theme.text}}>
          {data.totals.stops} {data.language === 'de' ? 'Stopps' : 'stops'} · {fmtKm(data.totals.distanceM)} {data.language === 'de' ? 'zu Fuß' : 'on foot'}
        </div>
      </div>
      {hero ? (
        <div style={{position: 'absolute', bottom: 60, left: 60, right: 60, textAlign: 'center', fontFamily: theme.fontBody, fontSize: 20, color: 'rgba(255,255,255,0.6)'}}>
          Photo: {hero.artist} · {hero.license} · Wikimedia Commons
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
