import '../../../src/fonts';
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Episode, type Edit} from './Episode';
import {Trailer, type TrailerEdit} from './Trailer';
import {Trailer2, type Trailer2Edit} from './Trailer2';
import {Trailer3, type Trailer3Edit} from './Trailer3';
import {MapShot, type MapShotProps} from './WideMap';
const Root: React.FC = () => <><Composition id="StationwalkV23" component={Episode as never} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Edit | null}).edit?.frames ?? 30})} />
  <Composition id="StationwalkTrailer" component={Trailer as never} width={1920} height={1080} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: TrailerEdit | null}).edit?.frames ?? 30})} />
  <Composition id="StationwalkV2" component={Trailer2 as never} width={1920} height={1080} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Trailer2Edit | null}).edit?.frames ?? 30})} />
  <Composition id="StationwalkCinema" component={Trailer3 as never} width={1920} height={1080} fps={24} durationInFrames={24} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Trailer3Edit | null}).edit?.frames ?? 24})} />
  <Composition id="WideMap" component={MapShot as never} width={1920} height={1080} fps={30} durationInFrames={30} defaultProps={{} as never} calculateMetadata={({props}) => ({durationInFrames: Math.round((props as unknown as MapShotProps).shot?.dur * 30) || 30})} /></>;
registerRoot(Root);
