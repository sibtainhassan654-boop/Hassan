import {Composition, registerRoot} from 'remotion';
import {Explainer, frames, type ExplainerProps} from './Explainer.tsx';

const empty: ExplainerProps = {scene: 'steps', title: '', section: '', handle: '', steps: [], fonts: '', look: {bg: '#000', ink: '#fff', accent: '#fff', second: '#333', spine: '#fff', spineInk: '#000', display: 'gloock'}};
registerRoot(() => <Composition id="explainer" component={Explainer} width={1080} height={1350} fps={30} durationInFrames={300} defaultProps={empty} calculateMetadata={({props}) => ({durationInFrames: frames(props)})} />);
