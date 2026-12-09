# Third-party skills (MIT)

Imported unmodified from upstream on 2026-12-09, each with its `LICENSE` and an `UPSTREAM.md` (repo, path, commit). Vetted with the `mcp-setup` checklist: Markdown + reference code only; no install-on-load, no network calls, no prompt-injection text. Scripts included: After Effects ExtendScript (`after-effects/scripts/*.jsx`, run inside AE), `shader-art-coding/scripts/*.py` (local tools; `glsl_tools.py` calls `glslangValidator` if installed).

How they fit our skills: our `motion-craft` rules and client `checks.md` take priority; these are deep references. Many examples assume Remotion and React (`motion-graphics` template) or a three.js page. Ask before installing packages they mention (`three`, `@remotion/three`, `@remotion/transitions`).

| Skill | Upstream | Use for |
|---|---|---|
| short-form-video, caption-animation, lower-thirds, countdown-video | iart-ai/tiktok-video-skills | TikTok/Reels/Shorts structure, animated captions, lower thirds, countdowns |
| motion-art-direction, animation-principles, shot-composition, beat-sync-editing, color-motion, logo-animation, motion-background, remotion-video | iart-ai/motion-design-skills | Art direction, the 12 principles, framing, cutting to music, colour, logo stings, backgrounds, Remotion patterns |
| after-effects | iart-ai/motion-design-skills | Expressions, rigs, MOGRTs, export recipes, performance triage, ExtendScript (Adobe coverage) |
| kinetic-typography | iart-ai/kinetic-typography-skills | Moving type |
| threejs-animation, particle-system, shader-glsl | iart-ai/webgl-animation-skills | Deterministic (frame-driven) WebGL for video renders |
| shader-art-coding | gokayfem/shader-skills | Shader art: SDFs, raymarching, noise, terrain, multipass |
| threejs-fundamentals, -geometry, -materials, -lighting, -textures, -loaders, -shaders, -postprocessing, -interaction, -performance, -asset-pipeline, -react-three-fiber | CloudAI-X/threejs-skills | Interactive 3D on websites (product viewers, configurators, hero scenes) |
| remotion-transitions | ashad001/remotion-transitions | Six custom Remotion transitions |

Not imported: CloudAI-X `threejs-animation` (name clash; iart's frame-driven version kept), upstream repo-root helper scripts (`seek-shot.sh` downloads its own Chromium), gokayfem's `worlds/` game engine.
Update: re-clone upstream, diff against the commit in `UPSTREAM.md`, re-vet, then copy.
