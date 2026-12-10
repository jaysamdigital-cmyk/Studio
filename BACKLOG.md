# Research backlog

Priority: P1 next session · P2 soon · P3 later. Move items to CATALOG.md when shipped.

| P | Area | Item | Notes / candidate tools |
|---|---|---|---|
| P1 | Repos | Study samxosa/Studio skills | Needs repo access in a new session |
| P1 | 3D | blender-3d turntable/still: curved cyclorama backdrop so no horizon line shows (gallery turntable scored 6/10 for this); transparent + composite workaround works for stills | blender-3d `--floor` |
| P2 | Video | longform-to-shorts on real talking-head footage (face-track crop); gallery used a still + audio | needs a real clip |
| P3 | Automation | More n8n flows: invoice-overdue chaser (business-ops ledger), review-request after job, Error Trigger → #ops; Sheets/Postiz queue instead of Slack queue | n8n |
| P1 | Audio | AI music beds (local GPU) and licensing record | ACE-Step 1.5 (MIT), YuE (Apache-2.0, 24 GB) |
| P2 | Email | ESP push: create campaigns as drafts via Brevo/Mailchimp/Listmonk APIs from email-marketing output | needs client ESP key |
| P2 | Audio | Voice cloning / expressive TTS (consented voices only) | Qwen3-TTS, Voicebox (GPU); Kokoro covers drafts |
| P2 | 3D | Image-to-3D for props | TripoSR (MIT; weights on Hugging Face, blocked in sandbox) |
| P2 | Leads | PageSpeed Insights API per lead; Playwright mode for JS sites | free Google API key |
| P3 | Image gen | Live test one provider with a client key (gpt-image or Gemini) + c2patool signature check; ComfyUI workflow on a GPU box | needs keys / GPU / install approval |
| P2 | Adobe | Test Adobe MCP / adb-mcp with Photoshop + Premiere | needs CC subscription + desktop |
| P2 | Design | Figma MCP workflow: pull frames → social-graphics templates | figma-developer-mcp (MIT) |
| P2 | Video | GPU encode presets (NVENC/VideoToolbox); vid.stab stabilising on a full ffmpeg build | local machine |
| P2 | 3D | Geometry nodes recipes, Gaussian splats; multi-part configurator (KHR_materials_variants, part swaps) beyond colour swatches | model-viewer done in web-build |
| P2 | Video | Active-speaker detection for two-person shots (mouth movement + audio), split-screen layout | follows cutout/track.py |
| P2 | VFX | Planar/point tracking + screen replacement, Natron (GPL) vs Blender compositor (chroma key done in video-edit) | |
| P2 | CRM | Lightweight CRM: Twenty (AGPL), EspoCRM (AGPL), or Notion/Airtable | sync with `_pipeline.csv` |
| P2 | Business | Accounting: Invoice Ninja (self-host), FreeAgent/Xero APIs; e-sign: Docuseal (AGPL) | |
| P3 | SEO | Business Profile API (posts, reviews, insights: needs Google access approval + OAuth per client); keyword research data sources (free tiers) | local pack done in seo-audit |
| P3 | Social | Platform limit re-check (yearly), YouTube upload API, TikTok Content Posting API | |
| P3 | Agents | Agent SDK automations: scheduled reports, monitoring client sites, inbox triage | Claude Agent SDK, cloud scheduled tasks |
