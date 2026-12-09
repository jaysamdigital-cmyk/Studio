import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(false); // never overwrite a render: name outputs v1, v2...
// In sandboxes without Remotion's own browser download, point at an existing Chromium headless shell:
if (process.env.REMOTION_BROWSER) {
  Config.setBrowserExecutable(process.env.REMOTION_BROWSER);
}
