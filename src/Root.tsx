import React from 'react';
import {Composition, Still, staticFile, type CalculateMetadataFunction} from 'remotion';
import {TravelEpisode, type TravelEpisodeProps} from './compositions/TravelEpisode';
import {Thumbnail} from './compositions/Thumbnail';
import {HookOpener, SocialCover} from './compositions/Social';
import type {CoverProps, OpenerProps} from '../pipeline/social/types';
import {buildTimeline, FPS, HEIGHT, WIDTH} from './lib/timeline';
import type {EpisodeData} from './types';

/** Props: either full `data`, or an `episode` slug whose JSON lives in public/episodes/<slug>/episode.json */
type RootProps = TravelEpisodeProps & {episode?: string};

const loadEpisode = async (props: RootProps): Promise<EpisodeData> => {
  if (props.data && props.data.stops?.length) return props.data;
  const slug = props.episode ?? 'weiden-in-der-oberpfalz';
  const res = await fetch(staticFile(`episodes/${slug}/episode.json`));
  if (!res.ok) throw new Error(`No episode data for "${slug}". Run: npm run generate -- --city "<name>"`);
  return (await res.json()) as EpisodeData;
};

const calcVideo: CalculateMetadataFunction<RootProps> = async ({props}) => {
  const data = await loadEpisode(props);
  return {durationInFrames: buildTimeline(data).durationInFrames, props: {...props, data}};
};
const calcStill: CalculateMetadataFunction<RootProps> = async ({props}) => {
  const data = await loadEpisode(props);
  return {props: {...props, data}};
};

const empty = {data: undefined as unknown as EpisodeData, episode: 'weiden-in-der-oberpfalz'};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="TravelEpisode"
      component={TravelEpisode as React.FC<RootProps>}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
      durationInFrames={FPS * 75}
      defaultProps={empty}
      calculateMetadata={calcVideo}
    />
    <Still id="Thumbnail" component={Thumbnail as React.FC<RootProps>} width={WIDTH} height={HEIGHT} defaultProps={empty} calculateMetadata={calcStill} />
    <Still
      id="SocialCover"
      component={SocialCover as unknown as React.FC<Record<string, unknown>>}
      width={WIDTH}
      height={HEIGHT}
      defaultProps={{photo: '', focus: '50%', credit: '', headline: '', eyebrow: '', brand: '', variant: 'A', platform: 'instagram'} as CoverProps}
      calculateMetadata={({props}) => (props.platform === 'landscape' ? {width: 1280, height: 720} : {})}
    />
    <Composition
      id="HookOpener"
      component={HookOpener as unknown as React.FC<Record<string, unknown>>}
      fps={FPS}
      width={WIDTH}
      height={HEIGHT}
      durationInFrames={120}
      defaultProps={{photos: [], hook: '', eyebrow: '', brand: '', frames: 120} as OpenerProps}
      calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Number(props.frames))})}
    />
  </>
);
