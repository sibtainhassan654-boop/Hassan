import '../../../src/fonts';
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Episode, type Edit} from './Episode';
import {Trailer, type TrailerEdit} from './Trailer';
const Root: React.FC = () => <><Composition id="StationwalkV23" component={Episode as never} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Edit | null}).edit?.frames ?? 30})} />
  <Composition id="StationwalkTrailer" component={Trailer as never} width={1920} height={1080} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: TrailerEdit | null}).edit?.frames ?? 30})} /></>;
registerRoot(Root);
