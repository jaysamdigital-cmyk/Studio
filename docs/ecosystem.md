# External ecosystem registry

What we use from outside, how we vetted it, and how to wire it in. Status: ✅ adopted · 🟡 adopt with conditions · 🔍 evaluate (backlog) · ⛔ do not copy/use.
Last reviewed: 2026-12-09. Versions are those checked on that date.

## Reference repositories
| Repo | Licence | Status | Notes |
|---|---|---|---|
| JasonLP1994/Motion-Studio | mixed | 🟡 | Remotion production workspace with ~47 skills: the agency's **motion department** for larger jobs. Its MIT imports (iart-ai/*, ashad001/remotion-transitions, gokayfem/shader-skills, CloudAI-X/threejs-skills) can be reused with attribution. **`mia-motion-graphics/` and its templates are NO-REDISTRIBUTION: never copy into Studio.** Its studio rules (no media in git, versioned renders, score ≥8/10, checks.md, real CC0 SFX, 9:16 safe zones, ask before installs/paid generation) are adopted agency-wide (CLAUDE.md, motion-craft). |
| samxosa/Studio | ? | 🔍 | Not readable: private, and the session-creation access check failed (2026-12-09). Needs the Claude GitHub App to cover it or a collaborator invite, then a session started with it selected (it can't share a session with jaysamdigital-cmyk/Studio: same name). |
| anthropics/skills | Apache-2.0 (most) | ✅ | Format reference for SKILL.md and marketplace.json. Document skills (docx/pdf/pptx/xlsx) are source-available: use, don't copy. |
| iart-ai/tiktok-video-skills, motion-design-skills, kinetic-typography-skills, webgl-animation-skills | MIT | ✅ | Imported to third_party/skills (pinned commits). Repo-root `seek-shot.sh` not imported (downloads its own Chromium). |
| gokayfem/shader-skills | MIT | ✅ | `shader-art-coding` imported; `worlds/` game engine not. |
| CloudAI-X/threejs-skills | MIT | ✅ | 12 skills imported; its `threejs-animation` skipped (name clash; iart's frame-driven version kept). |
| ashad001/remotion-transitions | MIT | ✅ | Imported. |
| Motion-Studio custom skills (camera-cinematography, lighting, material-search, image-to-3d, object-separation, motion-stack, longform-to-shorts, explainer-*, sound-effects, eye-contact-correction, blender-farm-render) | no licence (all rights reserved) | 🟡 learn only | Not copied. Ideas re-implemented in our own words/code: camera-lighting reference + PBR loader (blender-3d), studio-router, longform-to-shorts. Its CC0 SFX files (Kenney/Freesound, every file checked against its CC0 list) are bundled in audio-post/sfx with credits. |
| HyperFrames motion guidance | Apache-2.0 | ✅ | Craft rules distilled into `motion-craft` with credit. |

## MCP servers
| Server | Licence | Status | Risk notes |
|---|---|---|---|
| ahujasid/blender-mcp (`mcp-for-blender` 2.5.2) | GPL-3.0 (separate process, use only) | 🟡 | `execute_blender_code` = arbitrary code; telemetry on unless `DISABLE_TELEMETRY=true`; use `BLENDER_MCP_SAFE_MODE=1`. Needs the Blender add-on installed in desktop Blender. Headless work uses our `blender-3d` scripts instead. |
| Cloudflare MCP (bindings/docs/observability, remote OAuth) | Apache-2.0 | ✅ | OAuth scoped to the account; deploy actions on ask. Skills: `/plugin marketplace add cloudflare/skills`. |
| googleads/google-ads-mcp 0.0.6 | Apache-2.0 | 🟡 | Mutations need Propose & Confirm; sends a telemetry header; needs developer token (approval from Google) + ADC. Early version. |
| Meta Ads MCP (`mcp.facebook.com/ads`) | proprietary service | 🟡 | Official; OAuth via Business account. Keep writes on ask; create ads PAUSED. `pipeboard-co/meta-ads-mcp` is source-available: don't vendor. |
| @playwright/mcp 0.0.86 | Apache-2.0 | ✅ | Browser automation; run `--isolated` so it doesn't reuse logged-in profiles. |
| n8n-mcp 2.106.0 (czlonkowski) | MIT | ✅ | Builds/validates n8n workflows; n8n itself is Sustainable Use Licence (self-host free for internal use, not resale as a service). |
| figma-developer-mcp 0.13.2 | MIT | ✅ | Read-only Figma file access via personal token; official Figma Dev Mode MCP needs a paid seat. |
| @notionhq/notion-mcp-server 2.6.1 | MIT | 🔍 | For client wikis/CRM if the agency adopts Notion. |
| Adobe (mikechambers/adb-mcp; adobe-mcp; @ajsmonty/adobe-mcp; adobe-mcp-rs) | MIT/varied | 🔍 | Community bridges to Photoshop/Premiere/Illustrator via UXP plugins; need the desktop apps + Creative Cloud subscription. Adobe announced an official MCP (unverified here). Free alternatives already covered: GIMP/Krita/Inkscape (backlog), ffmpeg, our HTML→PNG pipeline. |
| Postiz MCP / public API | AGPL-3.0 (self-host) | ✅ | `social-publishing` uses the public API (verified from source). Running Postiz unmodified for the agency is fine; modifying and offering it as a service triggers AGPL source obligations. |

## The "25 repos" video list (reviewed 2026-12-09)
Skill repos imported to third_party (see third_party/README.md wave 2): claude-animation-skills, stickman-video-director, hyperframes, pixelfx, claude-animated-shorts, video-shotcraft, earshot, rea-video, anatomy, srt-whiteboard-animation, openscreen, MoneyPrinterTurbo (skill only).

| Repo | Licence | Status | Notes |
|---|---|---|---|
| lemomo-ai/lemo-opuscar | Code MIT; **docs and skill text CC BY-NC 4.0**; films CC BY 4.0 | ⛔ for client work | Non-commercial docs: an agency can't use the skill without buying LemoLab's commercial licence. Not imported. |
| joeseesun/opus-video-prompts | none | 🟡 learn only | Prompt/case collection without a licence: read for ideas, don't copy. |
| yihui-dev/awesome-opus5-5-videos | MIT | 🔍 | Curated list of model-made video examples and prompts (reference, not a skill). |
| JohnHeibel/ClaudeAnimationBase | MIT | 🔍 | Small Node render base (`render.mjs`, `ANIMATION_GUIDE.md`); overlaps motion-graphics/HyperFrames. |
| fspecii/ace-step-ui | none | ⛔ | No licence: don't use the code. |
| ahujasid/mcp-for-blender | GPL-3.0 | 🟡 | Already registered above (telemetry off, safe mode). |
| mrdoob/three.js | MIT | ✅ | Covered by threejs-* skills. |
| pmndrs/react-three-rapier, react-postprocessing | MIT | ✅ | Physics and post effects for React Three Fiber scenes (web 3D, Remotion `@remotion/three`). Install per project with approval. |
| remotion-dev/remotion | Remotion licence | 🟡 | Free up to 3 employees; company licence beyond. Licence changes in Remotion 5.0 (see their LICENSE). |
| remotion-dev/skills | none | 🟡 install from source | `npx remotion skills add`. |
| 3b1b/manim | MIT | ✅ via ManimCE | `manimgl` needs OpenGL; our `manim-explainer` uses Manim Community 0.22.1 (MIT), tested headless. |
| heygen-com/hyperframes CLI (`hyperframes@0.10.29`) | Apache-2.0 | ✅ | Tested here: init/check/render on CPU with system Chromium. Telemetry opt-out `DO_NOT_TRACK=1`; `--skip-skills`. Desktop app and HyperFrames Pro templates are separate products. |
| jamiepine/voicebox | MIT | 🔍 local | Desktop voice cloning/TTS studio (macOS MLX, Windows/Linux CUDA, CPU builds). Models download on first use (blocked here). Voice cloning needs the speaker's written consent. |
| QwenLM/Qwen3-TTS | Apache-2.0 | 🔍 local GPU | High-quality multilingual TTS; GPU recommended; weights from Hugging Face. |
| multimodal-art-projection/YuE | Apache-2.0 | 🔍 local GPU | Full-song generation; NVIDIA 24 GB VRAM. Check model card terms and avoid imitating real artists. |
| ACE-Music/ACE-Step-1.5 | MIT | 🔍 local | Music generation; CUDA recommended (also MPS/ROCm/CPU, slow). Good candidate for royalty-free beds; record model + prompt in CREDITS.md. |
| harry0703/MoneyPrinterTurbo | MIT | 🔍 | Topic → stock-footage short pipeline (Docker/web UI). Needs LLM + Pexels keys. Quality is template-level: use for drafts. |
| getopenscreen/openscreen | MIT | 🔍 local | Screen-recording studio with MCP tools; desktop only. |

## Libraries and tools used by skills
| Tool | Licence | Used in | Notes |
|---|---|---|---|
| Blender 5.0 / `bpy` | GPL-3.0 | blender-3d | Outputs are not GPL. |
| FFmpeg 6.1 | LGPL/GPL build | video-edit, audio-post, captions | Use distro builds; don't redistribute binaries. |
| Remotion 4.0.542 | Remotion licence | motion-graphics | Free for individuals and companies ≤3 people; a company licence is needed past that. Check before hiring. |
| faster-whisper / whisper.cpp / openai-whisper | MIT | captions | Models download from Hugging Face/OpenAI CDN on first run (blocked in the cloud sandbox; works locally). |
| Playwright, axe-core | Apache-2.0 / MPL-2.0 | social-graphics, web-qa, PDF output | |
| Astro, @astrojs/sitemap | MIT | web-build | |
| wrangler, workers-types | MIT/Apache | cloudflare-deploy | |
| matplotlib, Jinja2, pandas, PyYAML, Pillow, BeautifulSoup | BSD/MIT-style | reports, docs, audits | |
| auto-editor | Unlicense | 🔍 jump-cut editing | |
| Demucs | MIT | 🔍 stem separation | Models from external CDN. |
| Piper TTS | MIT (voices vary) | 🔍 voiceover drafts | Check each voice's licence. |

## Marketing skill collections (reviewed, not vendored)
| Repo | Status | Notes |
|---|---|---|
| AgriciDaniel/claude-ads, claude-seo, claude-video | 🔍 | Useful checklists; read fully before installing (prompt-injection review). Our `ads-campaigns`, `seo-audit` cover the core. |
| thatrebeccarae/claude-marketing | 🔍 | Copywriting frameworks. |
| remotion-dev/skills (`npx remotion skills add`) | ✅ install from source | Official Remotion agent skills (commit 95b307d reviewed). No licence file: don't vendor. Best-practice rules applied to the motion-graphics template. |

## Network notes (cloud sandbox)
Reachable: PyPI, npm, GitHub raw/clone. Blocked: Hugging Face, blender.org downloads, OpenAI model CDN, docs.postiz.com, developers.cloudflare.com. Work needing these runs on a local machine.
