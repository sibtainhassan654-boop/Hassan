import React, {useMemo} from 'react';
import {AbsoluteFill, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Audio} from '@remotion/media';
import {AttributionBar, Hud, IntroTitle, Outro, StopCard, Vignette} from '../components/Overlays';
import {MapScene} from '../components/MapScene';
import {buildRouteGeometry} from '../lib/camera';
import {buildTimeline} from '../lib/timeline';
import type {EpisodeData} from '../types';

export type TravelEpisodeProps = {data: EpisodeData};

export const TravelEpisode: React.FC<TravelEpisodeProps> = ({data}) => {
  const frame = useCurrentFrame();
  const tl = useMemo(() => buildTimeline(data), [data]);
  const geo = useMemo(() => buildRouteGeometry(data), [data]);
  const cards = tl.segments.filter((s) => s.kind === 'card');
  const intro = tl.segments[0];
  return (
    <AbsoluteFill style={{backgroundColor: '#0A1120'}}>
      <MapScene data={data} />
      <Vignette />
      {frame < intro.end ? <IntroTitle data={data} seg={intro} /> : null}
      <Hud data={data} tl={tl} geo={geo} />
      {cards.map((seg) =>
        frame >= seg.start && frame < seg.end ? <StopCard key={seg.start} data={data} seg={seg} /> : null,
      )}
      {frame >= tl.segments.find((s) => s.kind === 'outro-overview')!.start ? <Outro data={data} tl={tl} /> : null}
      <AttributionBar data={data} />
      {data.narration ? (
        <Sequence from={0}>
          <Audio src={staticFile(data.narration.file)} />
        </Sequence>
      ) : null}
    </AbsoluteFill>
  );
};
