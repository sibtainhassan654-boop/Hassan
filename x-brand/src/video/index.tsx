import {Composition, registerRoot} from 'remotion';
import {Clip, pageHeight, Sheet, type ClipProps} from './Clip.tsx';
import {Explainer, frames, type ExplainerProps} from './Explainer.tsx';

const empty: ExplainerProps = {scene: 'steps', title: '', section: '', handle: '', steps: [], fonts: '', look: {bg: '#000', ink: '#fff', accent: '#fff', second: '#333', spine: '#fff', spineInk: '#000', display: 'gloock'}};
const noClip: ClipProps = {file: '', start: 0, end: 5, title: '', notes: [], subtitles: [], credit: '', section: '', handle: '', ratio: 16 / 9, mute: true, fonts: '', look: empty.look};
registerRoot(() => (
  <>
    <Composition id="explainer" component={Explainer} width={1080} height={1350} fps={30} durationInFrames={300} defaultProps={empty} calculateMetadata={({props}) => ({durationInFrames: frames(props)})} />
    <Composition id="clip" component={Clip} width={1080} height={1350} fps={30} durationInFrames={150} defaultProps={noClip} calculateMetadata={({props}) => ({height: pageHeight(props.ratio), durationInFrames: Math.max(30, Math.round((props.end - props.start) * 30))})} />
    <Composition id="sheet" component={Sheet} width={1600} height={1000} fps={30} durationInFrames={1} defaultProps={{file: '', times: [0], ratio: 16 / 9}} calculateMetadata={({props}) => ({height: Math.round((1600 / 3 / props.ratio + 8) * Math.ceil(props.times.length / 3)) + 8})} />
  </>
));
