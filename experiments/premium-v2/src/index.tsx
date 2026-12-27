import '../../../src/fonts';
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Episode, type Edit} from './Episode';
import {MapShot, type MapShotProps} from './MapShot';

const empty: Edit = {frames: 30, audio: '', shots: [], titles: [], cues: [], place: [], progress: [{frame: 0, stop: 0}, {frame: 1, stop: 0}], progressTo: 1, credits: ''};
const Root: React.FC = () => (
  <>
    <Composition id="StationwalkPremiumV2Regensburg" component={Episode as never} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{edit: empty}} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Edit}).edit.frames})} />
    <Composition id="V2Map" component={MapShot as never} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{} as never} calculateMetadata={({props}) => ({durationInFrames: Math.round((props as unknown as MapShotProps).shot?.dur * 30) || 30})} />
  </>
);
registerRoot(Root);
