import {Config} from '@remotion/cli/config';
import {existsSync} from 'node:fs';

// WebGL (MapLibre) needs a GL backend in headless Chromium.
// "swangle" = SwiftShader via ANGLE: works on servers without a GPU.
// On a machine with a GPU, "angle" is much faster: REMOTION_GL=angle npm run studio
Config.setChromiumOpenGlRenderer((process.env.REMOTION_GL as 'angle' | 'swangle') ?? 'swangle');
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);

// Use a pre-installed Chromium headless shell when present (sandboxed CI/cloud).
const preinstalled = '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
if (process.env.REMOTION_BROWSER) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER);
} else if (existsSync(preinstalled)) {
  Config.setBrowserExecutable(preinstalled);
}
