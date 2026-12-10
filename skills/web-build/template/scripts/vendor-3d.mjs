// Copies the Draco mesh decoder from three.js into public/vendor/draco/ so <ProductViewer> never calls Google's CDN
// (privacy: no third-party request; works offline/behind strict CSP). Runs before dev/build.
import {cpSync, existsSync, mkdirSync} from 'node:fs';
const src = 'node_modules/three/examples/jsm/libs/draco/gltf/';
if (!existsSync(src)) process.exit(0);           // model-viewer not installed: nothing to do
mkdirSync('public/vendor/draco', {recursive: true});
for (const f of ['draco_decoder.js', 'draco_decoder.wasm', 'draco_wasm_wrapper.js']) cpSync(src + f, 'public/vendor/draco/' + f);
