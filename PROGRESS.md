# Progress tracker

## Status at a glance (2026-12-09)
- 18 skills built; 14 smoke tests pass (`bash tests/run_all.sh`).
- **Blocked: pushing to GitHub.** The Claude GitHub App isn't installed on `jaysamdigital-cmyk/Studio` (push returns 403). Commits are local in the session until it is installed: https://github.com/apps/claude/installations/select_target
- **Not yet studied: samxosa/Studio** (private or not accessible from this session). Start a session with that repo attached.

## Needs a human (authentication / installs / accounts)
| Item | Why | Unblocks |
|---|---|---|
| Install Claude GitHub App on the Studio repo | push access | everything being saved |
| Access to samxosa/Studio | private repo | learning its skills |
| Cloudflare account + API token (Pages, R2, D1, Workers edit) | live deploys | cloudflare-deploy, web-build go-live |
| Google Ads developer token + manager account; GA4 property access | API access | ads MCP, ga4_pull.py |
| Meta Business account | Ads MCP OAuth | Meta campaign pushes |
| Postiz (self-host via Docker, or cloud) + API key | scheduler | social-publishing live test |
| Local machine with Blender 4.2+/5.x (GPU) | EEVEE, Blender MCP, faster renders | blender-3d MCP workflow |
| Local machine with faster-whisper or whisper.cpp model | model downloads blocked in cloud | captions transcription |
| Remotion company licence if the agency grows past 3 people | licence | motion-graphics |
| Lawyer review of terms of business | legal | business-ops SOW |

## Session log
### Session 1 (2026-12-09)
- Researched the whole brief; read Motion-Studio (adopted its studio rules, flagged its no-redistribution folder); samxosa/Studio inaccessible.
- Built and tested: blender-3d, video-edit, captions, audio-post, motion-graphics, motion-craft, brand-kit, social-graphics, web-build, web-qa, seo-audit, cloudflare-deploy, ads-campaigns, analytics-report, social-publishing, lead-gen, business-ops, mcp-setup.
- Fixes found by testing (examples): slideshow duration, caption line breaking, BPM accuracy/phase, palette extraction, text auto-fit, WCAG contrast of buttons (added `accent_strong`/`accent_text` roles), sitemap leaking /thanks, ads keyword clustering, report pp changes, VAT formatting.
- Wrote catalogue, backlog, ecosystem registry, agency rules, marketplace, installer, dependency check, test runner.

## Next session: start here
1. Confirm push worked (or install the GitHub App, then `git push -u origin main`).
2. Attach samxosa/Studio; compare its skills with CATALOG.md; adopt what's missing (vet licences).
3. Top of BACKLOG.md: n8n workflow pack, email marketing (MJML), TTS voiceover, background removal, PageSpeed per lead.
