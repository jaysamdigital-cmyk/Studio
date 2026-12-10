# Progress tracker

## Status at a glance (2026-12-09)
- 21 own skills + 73 vetted MIT/Apache third-party skills; `bash tests/run_all.sh --full` passes 20/20.
- Pushed to GitHub `main` on 2026-12-09 after the Claude GitHub App was installed.
- **Not yet studied: samxosa/Studio.** GitHub access check fails for it (private / not in the Claude GitHub App's repo selection). Fix access, then start a new session with only that repo selected.

## Needs a human (authentication / installs / accounts)
| Item | Why | Unblocks |
|---|---|---|
| Access to samxosa/Studio (GitHub App repo selection or collaborator invite) | private repo | learning its skills |
| Cloudflare account + API token (Pages, R2, D1, Workers edit) | live deploys | cloudflare-deploy, web-build go-live |
| Google Ads developer token + manager account; GA4 property access | API access | ads MCP, ga4_pull.py |
| Meta Business account | Ads MCP OAuth | Meta campaign pushes |
| Postiz (self-host via Docker, or cloud) + API key | scheduler | social-publishing live test |
| Local machine with Blender 4.2+/5.x (GPU) | EEVEE, Blender MCP, faster renders | blender-3d MCP workflow |
| Local GPU machine (NVIDIA 12–24 GB or Apple Silicon) | music models and voice cloning (ACE-Step, YuE, Qwen3-TTS, Voicebox) | AI music beds, cloned/expressive voices (Kokoro voiceover already works on CPU) |
| Remotion company licence if the agency grows past 3 people | licence | motion-graphics |
| Lawyer review of terms of business | legal | business-ops SOW |

## Session log
### Session 1 (2026-12-09)
- Researched the whole brief; read Motion-Studio (adopted its studio rules, flagged its no-redistribution folder); samxosa/Studio inaccessible.
- Built and tested: blender-3d, video-edit, captions, audio-post, motion-graphics, motion-craft, brand-kit, social-graphics, web-build, web-qa, seo-audit, cloudflare-deploy, ads-campaigns, analytics-report, social-publishing, lead-gen, business-ops, mcp-setup.
- Fixes found by testing (examples): slideshow duration, caption line breaking, BPM accuracy/phase, palette extraction, text auto-fit, WCAG contrast of buttons (added `accent_strong`/`accent_text` roles), sitemap leaking /thanks, ads keyword clustering, report pp changes, VAT formatting.
- Wrote catalogue, backlog, ecosystem registry, agency rules, marketplace, installer, dependency check, test runner.

### Session 1, part 2 (2026-12-09)
- Pushed to GitHub. samxosa/Studio still inaccessible (access check failed).
- Motion-Studio deep pass: imported 31 MIT skills from their upstream repos (pinned, licences kept) into third_party/skills; bundled its 109 CC0 SFX into audio-post (category cues); learned from its unlicensed skills without copying.
- New: studio-router, longform-to-shorts, blender-3d `pbr` + `fetch_ambientcg.py` + camera/lighting reference.
- Testing caught a 50 ms caption-group overlap in captions (fixed) and filler/sign-off clips in shorts ranking (fixed).

- Uploaded Motion-Studio-main.zip: identical to the GitHub version (nothing new). Reviewed official Remotion skills; applied their markup rules to the promo template and fixed stat text crossing the 9:16 safe zone.

### Session 1, part 3 (2026-12-09)
- samxosa/Studio: still fails GitHub's access check after access was granted (session creation refused).
- "25 repos" video list: all 28 repos checked (exist, licence). Imported 42 skills (HyperFrames, claude-animation-skills, OpenScreen, earshot, video-shotcraft, stickman, cartoon shorts, anatomy, whiteboard, rea-video, pixelfx, MoneyPrinterTurbo) without media. Lemo-Opuscar rejected (CC BY-NC docs); unlicensed repos learn-only.
- Tested HyperFrames CLI 0.10.29 (render 1080x1920 on CPU; found telemetry, global skill install and CDN GSAP issues, documented fixes). Built `manim-explainer` (ManimCE 0.22.1, tested).
- GPU/model-download tools (Qwen3-TTS, YuE, ACE-Step, Voicebox) logged for a local machine.

### Session 2 (2026-12-10)
- New "Studio" cloud environment (personal) allows Hugging Face, dl.fbaipublicfiles.com and ambientcg.com; tested downloads from all three.
- `hyperframes-house` finished: review found and fixed duplicated hook text, CLI variable overrides not reaching scene scripts, double word gaps, small landscape list. 9:16 + 16:9 + override renders reviewed (8/10).
- New `cutout` skill (rembg 2.0.67, MIT): product squares with shadow, portraits, masks, video with alpha. Tested on CC0/public-domain samples.
- New `print-ready` skill: HTML → PDF at trim + bleed with crop marks, TrimBox/BleedBox, Ghostscript CMYK and a preflight (fonts, ppi, RGB objects, total ink). Tested on a business card and an A5 flyer. Needs `ghostscript` + `poppler-utils` on the machine (installed in the sandbox only). Real jobs need the printer's ICC profile.
- Freelance gig pack (`lead-gen/scripts/gigpack.py` + `examples/gigs.yaml`): Upwork profile, 7 offers (3D logo, product renders, shorts, motion ad, landing page, SEO audit, print) as Fiverr/Upwork/Contra copy with 3 packages each, linted against field limits. **Needs you:** make the 5 portfolio pieces, check prices and claims, paste into the platforms (manual only).
- Product-demo template: new `ui` scene in `hyperframes-house` (device frame, camera push-ins, cursor clicks, typing, spotlight, captions; steps target CSS selectors in an HTML-rebuilt UI, measured at build time). Example fictional invoicing app, 16:9 + 9:16 renders reviewed, `hyperframes check` clean.
- Drawing and diagram skills (your list): imported **diagram-design** (MIT, 54 diagram types) and vendored **claude-drawing** (MIT, 83 code-painted styles) behind a new `illustration` skill. Not imported: jchapuis/drawing (needs a commercial tldraw licence for production use) and glebis/sketch (its MCP server isn't published in the repo). Details in third_party/README.md.
- taste-skill (MIT) imported into `studio-design-library` for website design direction; bundled stock photos left out (re-fetched with credits when used); Google Fonts must be self-hosted for UK/EU. Token dealing tested; full build + gate pending on the next real site.
- collectivebrain.de catalogue (128 skills) reviewed: 48 MIT/Apache agency skills imported (two new library plugins, `studio-web-library` and `studio-marketing-library`); Collective Brain's own 18 skills not adopted (no licence, they fetch CB pages at run time and add a CB credit line to deliverables). Network: added collectivebrain.de to the Studio environment. Review table in docs/collectivebrain-review.md.
- Local SEO pack (`seo-audit/scripts/local_seo.py`): NAP check, LocalBusiness schema, location-page and doorway checks, six-pillar report. Tested on a fictional two-location plumber. **Needs you per client:** Manager access to their Business Profile to fill the `gbp:` facts; GBP API automation is backlog (Google approval).
- Ads: 4 read-only Google Ads scripts with a mock test harness, and a Meta Conversions API Worker (consent-gated, hashed, deduplicated with the pixel) tested against a mock Graph API and dry-run bundled. **Needs you:** paste scripts into a client account and authorise; for CAPI a client's pixel ID + CAPI token (as a Worker secret) and approval to deploy.
- n8n workflow pack (`skills/n8n-workflows`): lead intake, weekly GA4 draft report, Slack social approval. Code nodes unit-tested, linted, clean against n8n's own node schemas, and run end to end in a throwaway n8n 2.50.9 with mocked HubSpot/Slack/SMTP/GA4 (the test waits for each webhook to answer: n8n reports ready before published webhooks are registered and returns 500 in between). **Needs you:** an n8n instance (self-host via Docker = install approval), then HubSpot/Slack/SMTP/GA credentials in n8n and a real test with the Test URL.
- Image generation guide (`skills/image-gen`): AI vs photo/3D/stock, provider choice, prompt pattern, model licences, ownership (US/UK), EU AI Act Art. 50 labels (from 2 Aug 2026), ad-platform labels, SOW clause; `ai_asset_log.py` (log, label decision, delivery check with C2PA/IPTC detection, cost estimate). **Needs you:** check prices/terms on provider pages (sources disagree), an API key + spend approval to live-test one provider.
- `longform-to-shorts` speaker tracking: `scripts/track.py` (OpenCV YuNet face detector, dead-zone virtual camera, snaps on cuts) + `make --mode track`. Tested on a synthetic moving-face clip with a hard cut.
- Studio environment also allows us.aws.cdn.hf.co (Hugging Face file CDN) and download.pytorch.org. download-r2.pytorch.org is still blocked (CPU torch wheels redirect there); the PyPI CUDA build of torch works on CPU but is 5 GB.
- New `voiceover` skill (Kokoro-82M via kokoro-onnx, CPU). Transcription now works in the cloud: fixed faster-whisper + PyAV 19 incompatibility in `captions/transcribe.py` (samples passed directly). `audio-post/stems.py` (Demucs v4) tested: vocals 15.5 dB SDR.
- New `email-marketing` skill: MJML promo/newsletter/welcome templates from YAML + brand.json, lint, Playwright previews, SPF/DKIM/DMARC checker (fixture-tested; live DNS blocked here). Found and avoided an MJML 4.18 inliner crash.
- `video-edit`: `grade` (8 own looks or a .cube LUT, strength mix), `lut` (export a look as .cube), `key` (green/blue screen), `stabilize` (deshake); auto-editor 31.12 documented with timeline exports. All tested on CC0/public-domain material.
- `web-build` privacy kit: Analytics component (Plausible, Umami, Cloudflare WA cookieless; GA4 + Meta Pixel consent-gated), own consent banner (equal Accept/Reject, Consent Mode v2), generated /privacy/ and /cookies/, `consent_check.cjs`; DPA template in business-ops. Browser-tested in four consent scenarios.
- `web-build` ProductViewer: model-viewer 4.4 with self-hosted Draco decoder, AR, hotspots, colour swatches; tested with a Blender-made demo mug (`blender-3d/examples/demo_mug.py`).

### Session 3: visual gallery (2026-12-10)
- Made one real output for each of the 29 own skills for a fictional client (Northfield Coffee), looked at every one and scored it, and published them as a private gallery artifact. Media stays out of git (CLAUDE.md).
- Bugs found by making real outputs, all fixed and covered by tests where practical:
  - `manim-explainer`: odd frame width at 480p 16:9 (853 px) broke libx264; widths now rounded to even.
  - `captions`: fill used the brand text colour (near-black, invisible on dark video); now white with a dark outline. Lines are now capped by what fits the frame (pop 9:16 fits about 15 characters, the old limit of 24 + 30% ran off both edges). Whisper fragments such as "pre" + "-ground" are rejoined. New test `captions-fit`.
  - `voiceover`: a bare `[pause]` was read aloud as the word "pause" (only `[pause 0.8]` matched); a bare tag is now 0.8 s of silence. New test `tts-pause-tag`.
  - `motion-graphics` `render_promo.sh`: absolute output paths landed inside `template/tmp/...`, and the never-overwrite check looked in the wrong folder; both fixed.
  - `hyperframes-house`: the opening hook faded in from nothing, so frame 0 (the feed thumbnail) was blank; the first hook is now set from frame 0. Test extended.
  - `analytics-report`: a zero change showed as red "-0.00 pp"; it now shows a neutral "0.00 pp" / "0.0%".
  - `audio-post` `master`: short clips landed under target (a 6.8 s VO at -15.3 for -14) because linear loudnorm had no headroom and ffmpeg fell back to dynamic mode. Gain now goes through a limiter first; measured -13.9 (6.8 s VO), -14.0 (94 s talk), -14.0 on encoded AAC, true peak under -1 dBTP.
  - `lead-gen` `prospect.py`: the docstring said /contact pages were fetched; only the homepage is. Docstring corrected.
- Checked locally only: Cloudflare Pages + Functions + D1 (`wrangler pages dev`): the form stores a lead and rejects a bad email and the honeypot bot. A real deploy still needs a Cloudflare login (see table above).
- Gallery artifact (private): https://claude.ai/artifact/NfJjUnZy2VkR4Yzj2ejvGs
- Test suite: 33 passed, 1 skipped (n8n-live). One run out of four had a single failure that did not repeat in three later runs; its log was not kept. If it happens again, keep the work dir and note which test it was.

## Next session: start here
1. Attach samxosa/Studio; compare its skills with CATALOG.md; adopt what's missing (vet licences).
2. Top of BACKLOG.md: n8n workflow pack, email marketing (MJML), TTS voiceover, background removal, PageSpeed per lead.
