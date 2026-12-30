import '../../../src/fonts';
import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {Episode, type Edit} from './Episode';
const Root: React.FC = () => <Composition id="StationwalkV23" component={Episode as never} width={1080} height={1920} fps={30} durationInFrames={30} defaultProps={{edit: null} as never} calculateMetadata={({props}) => ({durationInFrames: (props as unknown as {edit: Edit | null}).edit?.frames ?? 30})} />;
registerRoot(Root);
