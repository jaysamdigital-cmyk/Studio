# Skills catalogue

Status: ✅ tested and ready · 🟡 works, part untested (needs accounts/hardware) · 🔍 research only.
Tested = run end-to-end in the build container (Ubuntu, Python 3.13, Node 22, ffmpeg 6.1, Chromium, no GPU) on 2026-12-09. `bash tests/run_all.sh` re-checks.

| Skill | Plugin | What it does | Status | Tested | Needs | Limitations |
|---|---|---|---|---|---|---|
| [blender-3d](skills/blender-3d/SKILL.md) | creative | Headless 3D: logo stings, product turntables, packshot stills, CC0 PBR materials (ambientCG), model conversion (GLB/Draco); camera and lighting reference; live control via Blender MCP | ✅ | Still, logo animation, turntable, PBR set (DirectX normal flip) rendered (Cycles CPU, OIDN) | Blender 4.2+/5.x or `pip install bpy` (Py 3.11), ffmpeg | No GPU in build env (EEVEE untested); MCP needs desktop Blender |
| [studio-router](skills/studio-router/SKILL.md) | business | Start here: maps a brief and its assets to a stack of skills in layer order, approvals and quality gates | ✅ | n/a (routing guidance) | none | |
| [longform-to-shorts](skills/longform-to-shorts/SKILL.md) | creative | Rank clip moments from a transcript (hooks, no filler/sign-offs), then trim, 9:16, captions, loudness, review sheets | ✅ | Synthetic talk: right clips chosen, 1080x1920 -14 LUFS output, sheet checked; face tracking with a cut, frames checked | ffmpeg, words.json from captions; OpenCV for `--mode track` | Tracks biggest face, not active speaker; text-only ranking |
| [manim-explainer](skills/manim-explainer/SKILL.md) | creative | JSON → animated statement cards, bar charts with counting numbers, step timelines in brand colours (ManimCE) | ✅ | 3-scene 9:16 render, frames reviewed | Manim 0.22.1 (+ Pango/Cairo headers) | No LaTeX installed here |
| [hyperframes-house](skills/hyperframes-house/SKILL.md) | creative | promo.json + brand.json → branded HyperFrames (HTML/GSAP) promo, 4 formats, editable copy variables, versioned render + review sheet; `ui` product-demo scene (device frame, camera pushes, cursor clicks, typing, spotlight; HTML-rebuilt UI with CSS-selector targets or screenshots) | ✅ | 9:16 + 16:9 renders reviewed, variable override render | hyperframes CLI 0.10.29 (npx), Chromium | Telemetry off by env; GSAP vendored locally |
| [motion-graphics](skills/motion-graphics/SKILL.md) | creative | Remotion promo template driven by JSON: hook/points/stat/CTA scenes in 9:16, 16:9, 1:1, 4:5 | ✅ | Rendered all aspects; self-scored 7.5/10 after fixes | Node, Remotion 4 (licence: free ≤3 staff) | Bigger jobs → Motion-Studio |
| [motion-craft](skills/motion-craft/SKILL.md) | creative | Agency craft rules: timing, type, rhythm, safe zones, captions, sound, review scoring, learning loop | ✅ | n/a (guidance) | none | |
| [video-edit](skills/video-edit/SKILL.md) | creative | ffmpeg toolkit: reformat, trim, concat+xfade, slideshow, text, logo, subs, music ducking, loudnorm, platform export, end card, thumbs, GIF, speed, colour looks + .cube LUT apply/export, green-screen key, stabilise; auto-editor jump cuts → Premiere/Resolve/FCP timelines | ✅ | `tests/test_video_edit.sh` all pass; looks, LUT round trip, key, stabilise, auto-editor reviewed | ffmpeg; auto-editor (optional) | CPU encode only; deshake is light (no vid.stab in this build) |
| [captions](skills/captions/SKILL.md) | creative | Word-timed transcription → styled ASS (pop, karaoke, clean, word), SRT, VTT, fixes | ✅ | Styling/grouping on fixture; faster-whisper `small` transcribed an 11 s VO word for word | faster-whisper / whisper.cpp / openai-whisper | Needs Hugging Face hosts allowed in cloud envs |
| [audio-post](skills/audio-post/SKILL.md) | creative | Voice clean-up, mastering to delivery LUFS, silence cutting, beat detection, SFX placement by category from a bundled 109-sound CC0 library, ducking | ✅ | BPM 120.05/98.03 on test tracks, loudness targets met; stems: vocals 15.5 dB SDR | ffmpeg, numpy; Demucs 4.0.1 + PyTorch for `stems.py` | Stems tested on speech + ambience, not yet on a full song |
| [voiceover](skills/voiceover/SKILL.md) | creative | Local AI voiceover (Kokoro-82M, 54 voices, 8 languages): script → paced take at -18 LUFS, voice samples, words.json for captions | ✅ | 11 s promo VO, Whisper round trip word for word | kokoro-onnx 0.6.1, ~350 MB model from GitHub releases | Synthetic voice: disclose; no cloning |
| [brand-kit](skills/brand-kit/SKILL.md) | design | brand.json from logo/hex: palette extraction, roles, WCAG checks, CSS/Tailwind/tokens export, HTML guide | ✅ | Extraction, contrast-safe roles, exports | Pillow, numpy | Fonts picked manually |
| [social-graphics](skills/social-graphics/SKILL.md) | design | HTML templates → PNG/JPG in every social and IAB ad size with auto-fit text; image crop/optimise/favicons | ✅ | 4 templates × many sizes, visual check | Node + Playwright | |
| [cutout](skills/cutout/SKILL.md) | design | Background removal: transparent PNGs, white marketplace squares with shadow, masks, video with alpha (rembg) | ✅ | product + portrait photos, 45-frame alpha video | rembg 2.0.67 (+ onnxruntime), models from GitHub releases | bria-rmbg blocked (non-commercial) |
| [print-ready](skills/print-ready/SKILL.md) | design | Print-ready PDFs from HTML: trim + bleed, crop marks, TrimBox/BleedBox, CMYK (Ghostscript), preflight (fonts, ppi, RGB, total ink) | ✅ | business card with marks + CMYK, A5 flyer RGB→CMYK, previews reviewed | Node + Playwright, ghostscript, poppler-utils, pypdf | Printer ICC profile per job; not certified PDF/X |
| [illustration](skills/illustration/SKILL.md) | design | Original illustrations painted in code (83 styles: ink wash, watercolour, ukiyo-e, Art Deco, flat vector, isometric, risograph, oil…) + draw-on frames for reels; no image model | ✅ | 6 styles rendered + reviewed; stages → draw-on MP4 | numpy, Pillow; vendored claude-drawing (MIT) | CJK titles need Noto CJK |
| [web-build](skills/web-build/SKILL.md) | web | Astro marketing site template: SEO meta, JSON-LD, sitemap, contact form function (honeypot, Turnstile, D1, webhook); cookieless analytics or consent-gated GA4/Meta Pixel, generated privacy + cookie pages, consent checker; 3D ProductViewer (model-viewer, AR, hotspots, colour swatches) | ✅ | Built, QA'd and SEO-audited (98/100 with legal pages); consent browser test; 3D viewer rendered + swatch test | Node, Astro 7 | Production deploy needs Cloudflare account |
| [web-qa](skills/web-qa/SKILL.md) | web | Playwright crawler: axe accessibility, console/network errors, LCP/CLS, broken links, 3-viewport screenshots, overflow | ✅ | Found and verified fixes for real contrast issues | Node + Playwright, axe-core | |
| [seo-audit](skills/seo-audit/SKILL.md) | web | Technical/on-page SEO crawl with health score, CSV issue lists, local-build mode; local SEO pack (NAP consistency, LocalBusiness schema per location, location/doorway page checks, six-pillar scorecard with GBP checklist and review plan) | ✅ | Found all 19 planted issues | Python, requests, bs4 | No Core Web Vitals field data (PSI API backlog) |
| [cloudflare-deploy](skills/cloudflare-deploy/SKILL.md) | web | Pages deploy, R2 media gateway Worker (range, caching, auth uploads), D1 leads, Turnstile | 🟡 | Worker + R2 tested locally with wrangler dev | Cloudflare account, wrangler | Live deploy untested (no account) |
| [ads-campaigns](skills/ads-campaigns/SKILL.md) | marketing | Google/Meta campaign plans in YAML: validation (limits, policy flags), Google Ads Editor CSV, Meta bulk CSV, keyword clustering, UTMs, budget maths; Google Ads scripts (pacing, anomalies, broken URLs, negative suggestions); Meta Conversions API Worker (consent-gated, hashed, deduplicated) | 🟡 | Validator + exports tested on good and bad plans | Python | API pushing via MCP needs dev token / Business account |
| [analytics-report](skills/analytics-report/SKILL.md) | marketing | Branded KPI report (HTML+PDF) from CSV exports: cards, charts, commentary | 🟡 | Report rendered from sample data | matplotlib, Jinja2, Playwright | `ga4_pull.py` untested (needs GA4 access) |
| [social-publishing](skills/social-publishing/SKILL.md) | marketing | Content calendar (CSV+ICS), caption linter, push approved posts to Postiz as drafts | 🟡 | Calendar, lint, dry-run payload | Postiz instance + API key | Not run against live Postiz |
| [email-marketing](skills/email-marketing/SKILL.md) | marketing | YAML + brand.json → MJML promo/newsletter/welcome emails (HTML + text, UTM, AA buttons), lint, desktop/mobile previews, SPF/DKIM/DMARC check | ✅ | 3 examples built, linted, previews reviewed; auth on fixtures | MJML 4.18 (npx), Jinja2, PyYAML, Playwright | Live DNS needs dnspython or DoH host; no sending (approval) |
| [lead-gen](skills/lead-gen/SKILL.md) | marketing | Prospect website audits → scored leads.csv; outreach drafts; compliance and freelance-platform guides; Upwork/Fiverr/Contra gig pack generator with field-limit lint | ✅ | Audit on bad/clean/unreachable sites; drafts; 7-gig pack lints clean | Python, requests, bs4 | No JS rendering; not run on live third-party sites |
| [business-ops](skills/business-ops/SKILL.md) | business | Quotes, invoices (numbering, VAT, ledger), proposals → PDF; client folder scaffold; SOW/terms/pricing references | ✅ | PDFs checked visually, totals verified | Python, Jinja2, Playwright | No accounting sync / e-sign |
| [mcp-setup](skills/mcp-setup/SKILL.md) | business | Pinned secret-free `.mcp.json` template, config linter, vetting checklist | ✅ | Linter catches inline secrets, unpinned packages, plain HTTP | Python | Servers need their apps/accounts |

## Third-party library (`third_party/skills/`, plugin `studio-motion-library`)
31 MIT skills imported unmodified from upstream with LICENSE and UPSTREAM.md (commit pinned); vetted, reference-only. See [third_party/README.md](third_party/README.md).
- Short-form and broadcast graphics: short-form-video, caption-animation, lower-thirds, countdown-video (iart-ai)
- Motion design: motion-art-direction, animation-principles, shot-composition, beat-sync-editing, color-motion, logo-animation, motion-background, remotion-video, kinetic-typography (iart-ai); remotion-transitions (ashad001)
- Adobe: after-effects (expressions, MOGRTs, export recipes, performance, ExtendScript) (iart-ai)
- WebGL and shaders: threejs-animation, particle-system, shader-glsl (iart-ai); shader-art-coding (gokayfem)
- Interactive 3D for the web: 12 threejs-* skills (CloudAI-X)

## Third-party library, wave 4 (`studio-web-library`, `studio-marketing-library`)
48 MIT/Apache skills found via the collectivebrain.de catalogue: Emil Kowalski UI motion (13), Cloudflare wrangler/workers/web-perf, Addy Osmani web quality (6), Vercel interface guidelines, Anthropic frontend-design/canvas-design/algorithmic-art/theme-factory, Anthropic knowledge-work marketing (7) + design (7) + brand voice (3) + small-business (4). Review of all 128: [docs/collectivebrain-review.md](docs/collectivebrain-review.md).

## Third-party library, wave 3 (`studio-design-library` plugin)
taste-skill (MIT): anti-generic website design direction with a browser checker and finish gate. diagram-design (MIT): architecture, flow, sequence, journey, Sankey, Wardley and 48 more diagram types as branded HTML/SVG/PNG. claude-drawing vendored behind `illustration`. jchapuis/drawing (tldraw licence) and glebis/sketch (server missing) evaluated, not imported. See [third_party/README.md](third_party/README.md).

## Third-party library, wave 2 (`studio-video-library` plugin)
42 MIT/Apache skills from the "25 repos" list: HyperFrames suite (14, CLI tested here), reel animation styles (11), OpenScreen (7), real-sound + earshot, video-shotcraft, stickman, cartoon shorts, anatomy figures, whiteboard, rea-video, pixelfx, MoneyPrinterTurbo. Details and cautions: [third_party/README.md](third_party/README.md).

## Coverage map (brief → skills)
- Blender/3D/animation/rendering/VFX → blender-3d (+ Blender MCP), motion-graphics. VFX compositing beyond ffmpeg: backlog.
- Motion graphics & ads → motion-graphics, motion-craft, video-edit, social-graphics (static ads).
- Video & audio editing → video-edit, captions, audio-post, longform-to-shorts.
- Not sure which? → studio-router.
- Adobe → after-effects (third_party) for expressions/MOGRT/export/ExtendScript; Adobe MCP evaluated (docs/ecosystem.md), backlog (needs CC subscription).
- Graphic design & branding → brand-kit, social-graphics.
- Web & full-stack → web-build, web-qa, seo-audit, cloudflare-deploy.
- Cloudflare, hosting, media storage → cloudflare-deploy (Pages, Workers, R2, D1, Turnstile).
- Social media & automated publishing → social-publishing (Postiz), social-graphics, captions.
- Google Ads, Meta Ads, SEO, analytics → ads-campaigns, seo-audit, analytics-report, mcp-setup.
- Lead generation & freelance platforms → lead-gen.
- Business management & automation → business-ops; n8n via mcp-setup (workflows backlog).
- AI agents, MCP, APIs → mcp-setup, docs/ecosystem.md.
