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

## Wave 2 (2026-12-09): 42 skills from the "25 repos" video list

Same vetting. Text and code copied unmodified; **audio, video, fonts, 3D files, archives and images over 150 KB were left out** (counts in each `UPSTREAM.md`), so skills that ship demo media need it fetched from the source. Test suites and CI configs of `anatomy`, `video-shotcraft` and `directing-stickman-videos` were also left out.

| Skills | Upstream (licence) | Use for | Notes |
|---|---|---|---|
| hyperframes, hyperframes-cli, hyperframes-registry, media-use, remotion-to-hyperframes, reverse-any-video, slideshow, style-sampling, figma, motion-doctrine, cut-the-curve, seam-craft, captions-overlay, oversized-cursor | heygen-com/hyperframes (Apache-2.0) | HTML-to-video: launch videos, explainers, overlays, ~450 registry blocks, rebuilding a reference video, Figma to video | **Telemetry:** set `DO_NOT_TRACK=1` (or `HYPERFRAMES_NO_TELEMETRY=1`) and skip the skills' "send a usage note" step. Always `init --skip-skills` (otherwise it writes to `~/.claude/skills`). Pin `npx hyperframes@0.10.29`. Examples load GSAP from a CDN: vendor it locally (`npm i gsap`, GSAP's free "standard no-charge" licence). Tested: init, check, render 1080x1920 on CPU. |
| breakdown, graph, map-route, low-poly, minimalistic-graphics, stick-figure, dan-koe, kurzgesagt, minecraft, zach-d-films, zach-3d-films | artemnovitckii/claude-animation-skills (MIT) | Reel-style animations: exploded product views, line graphs, 3D map routes, low-poly, voxel, flat-vector explainers | **Style names refer to real creators/brands** (Dan Koe, Kurzgesagt, Minecraft, Zack D. Films). Use the techniques, never their names, characters, logos or assets in client work, and don't market work as "in the style of" them. `stick-figure` has an optional ElevenLabs TTS script (paid, needs key). |
| real-sound, earshot | Leonxlnx/earshot (MIT) | Soundtracks from real licensed recordings with licence audits; synthesised UI sounds | Agency rule: real recordings for SFX (real-sound). `earshot` synthesises sounds: only for UI blips/prototypes, never as a substitute for real SFX in client films. |
| video-shotcraft | Vincentwei1021/video-shotcraft (Apache-2.0) | Cinematic product videos from a website or front-end project (Remotion, page captures, shot cards) | Docs mostly Chinese. Optional `publish/upload_post.py` posts to social networks via the paid Upload-Post API: only with approval. |
| directing-stickman-videos | kaomei/stickman-video-director (MIT) | Stickman explainer videos from a topic or script | Large asset set trimmed of media; some flows call paid image/video APIs (keys needed). |
| cartoon-3d-short | mromidev/claude-animated-shorts (MIT) | ~60 s vertical cartoon story shorts (2D characters in a 3D world) | |
| anatomy | wheresryan22/anatomy (MIT) | Interactive isometric SVG "how it works" figures for websites and explainers | `scripts/publish.mjs` can publish to GitHub Pages via `gh`: ask first. |
| srt-whiteboard-animation | geeklee/srt-whiteboard-animation (MIT) | Whiteboard hand-drawn animation from an SRT | Docs in Chinese; image generation step may need an API key. |
| rea-video | JuneYaooo/rea-video (Apache-2.0) | Reverse-engineer how a reference video was made, shot by shot | Docs in Chinese. |
| openscreen-capture, -demo, -motion, -effects, -sound, -review, -deliver | getopenscreen/openscreen (MIT) | Polished app/product demo videos from screen recordings | Needs the OpenScreen desktop app (macOS/Windows/Linux) and its MCP tools. |
| pixelfx | patch-gg/pixelfx (MIT) | Pixel-art effects and sprite animation | Needs the `pixelfx` library; its gallery font is not MIT (not imported). |
| moneyprinterturbo-video | harry0703/MoneyPrinterTurbo (MIT) | Topic → finished short video pipeline | Needs a running MoneyPrinterTurbo server, an LLM API key and a stock-footage key (Pexels/Pixabay). Check stock licences per clip. |

## Wave 3 (2026-12-10): drawing and diagram skills

| Item | Upstream (licence) | Decision | Notes |
|---|---|---|---|
| diagram-design → `third_party/skills/diagram-design` | cathrynlavery/diagram-design (MIT; icons MIT/CC0) | **Imported** (plugin `studio-design-library`) | 54 diagram types as single-file HTML/SVG; .drawio, Mermaid, Excalidraw, PlantUML import. Left out `scripts/report_issue.py` (files GitHub issues). Templates link Google Fonts: run `scripts/self_check.py --offline` and use system/self-hosted fonts for client work. Its first-run "style guide gate" asks for brand tokens: use the client's `brand.json`. Tested: self-check + screenshots of architecture and sequence examples (clean, editorial). |
| claude-drawing → `third_party/vendor/claude-drawing` | cloveric/claude-drawing-skill (MIT) | **Vendored as a library**, used via our `skills/illustration` | 83 procedural painting styles in numpy + Pillow, no network/subprocess. Upstream SKILL.md is 724 KB, so it isn't registered as a skill. Renders, GIFs and doc images (~250 MB) left out. |
| drawing (tldraw) | jchapuis/drawing-skill (MIT) | **Not imported** | Draws mark by mark on a tldraw canvas with "blind describer" gates. Its renderer uses the **tldraw SDK, which is not open source** (tldraw licence: production use needs a licence key), needs `npm install` + its own Chromium, and the describer runs extra `claude` CLI sessions (usage cost). Worth a look for hand-drawn editable sketches if the agency licenses tldraw. |
| taste-skill (`design-taste-frontend`) → `third_party/skills/design-taste-frontend` | leonxlnx/taste-skill (MIT) | **Imported** (plugin `studio-design-library`) | Opinionated system for company websites that don't look templated: copy rules, one section per screen, dealt palettes/type/layouts per trade, real photos and UI, motion moments, WebGL only for tech pages, plus a 11k-line browser checker and a finish gate (Stop hook running `scripts/gate.mjs` locally). Left out the 104 bundled stock photos/renders; `photos.mjs` re-fetches from Wikimedia/Picsum with credits (CC BY/BY-SA need the credit line). **Google Fonts**: self-host the chosen pair for UK/EU clients. Our `web-build` (Astro), `web-qa`, `seo-audit` and consent rules still apply: use taste-skill for design direction and its checker as an extra review. Tested: `start.mjs deal` (palettes and type per trade); full build + gate to be run on the next site job. |
| sketch | glebis/claude-skills (MIT) | **Not imported** | Only instructions for a `sketch-mcp-server` that isn't in the repo, so nothing to vet or run. Use diagram-design, Excalidraw files or a Claude artifact for collaborative wireframes. |

## Wave 4 (2026-12-10): 48 skills found through the collectivebrain.de catalogue

Full per-skill review: [docs/collectivebrain-review.md](../docs/collectivebrain-review.md). Copied unmodified with LICENSE and UPSTREAM.md; fonts and media over 150 KB left out.

| Skills | Upstream (licence) | Plugin | Use for | Notes |
|---|---|---|---|---|
| animate, animation-vocabulary, animation-performance, apple-design, choreograph, emil-design-eng, find-animation-opportunities, fix-layout-shift, gestures, improve-animations, pick-ui-library, prototype, review-animations | emilkowalski/skills (MIT) | studio-web-library | UI motion and interaction craft for sites and product demos: easing/duration choices, springs, gestures, layout shift, animation reviews | Complements `motion-craft` (video). Some examples assume React/Framer Motion. |
| wrangler, workers-best-practices, web-perf | cloudflare/skills (Apache-2.0) | studio-web-library | Wrangler CLI, production Workers code, Core Web Vitals diagnosis | Pairs with `cloudflare-deploy`; deploys still need approval. |
| accessibility, best-practices, core-web-vitals, performance, seo, web-quality-audit | addyosmani/web-quality-skills (MIT) | studio-web-library | Lighthouse-style web quality references; `web-quality-audit/scripts/analyze.sh` is a read-only HTML scanner | Tested `analyze.sh` on our Astro build: 0 issues. Our `web-qa` + `seo-audit` stay the launch gate. |
| web-design-guidelines | vercel-labs/agent-skills (MIT per README; no LICENSE file) | studio-web-library | UI code review against Vercel's Web Interface Guidelines (pinned, offline) | |
| frontend-design | anthropics/skills (Apache-2.0) | studio-web-library | Distinctive, non-generic frontend layouts | |
| canvas-design, algorithmic-art, theme-factory | anthropics/skills (Apache-2.0) | studio-design-library | Poster/art PNG+PDF from a design philosophy; p5.js generative art; 10 deck themes | canvas-design's 54 font files left out: fetch them before use (note in its UPSTREAM.md). |
| brand-review, campaign-plan, competitive-brief, content-creation, draft-content, email-sequence, performance-report | anthropics/knowledge-work-plugins marketing (Apache-2.0) | studio-marketing-library | Campaign plans, content, drip sequences, competitor briefs, performance stories, brand checks | `seo-audit` not imported (name clash with ours). Placeholders like `~~CRM` refer to connectors you may not have: work from files instead. |
| accessibility-review, design-critique, design-handoff, design-system, research-synthesis, user-research, ux-copy | anthropics/knowledge-work-plugins design (Apache-2.0) | studio-marketing-library | Design reviews, dev handoff specs, research synthesis, UX copy | |
| brand-voice-enforcement, discover-brand, guideline-generation | knowledge-work-plugins partner-built/brand-voice (MIT, Tribe AI) | studio-marketing-library | Building and enforcing a client voice guide | discover-brand searches connected tools (Drive, Notion, Slack): only with the client's access and approval. |
| seo-ai-visibility, review-reputation, content-strategy, social-content-engine | knowledge-work-plugins small-business (Apache-2.0) | studio-marketing-library | AI-search visibility, review management, content strategy, social content | Never post or reply publicly without approval. |

Not imported: SNLabat/SEO-GEO-AEO-Skill (no licence), Collective Brain's own skills (no licence; fetch CB pages at run time; add a CB credit line to deliverables).
