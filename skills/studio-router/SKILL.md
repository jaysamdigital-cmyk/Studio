---
name: studio-router
description: Start here for any agency job described in plain words ("make an ad for...", "edit this video", "launch a site", "monthly report", "win this client"). Reads the brief and the assets, then picks and orders the Studio skills to stack (production layers from bottom to top), the approvals needed, and the quality gates, and shows that plan before work starts. Use when a request spans several skills or it's unclear which skill applies.
---

# Studio router

1. **Read the brief and the assets first.** Watch/listen to any supplied video (contact sheet via `video-edit thumbs`, loudness via `video-edit probe`, transcript via `captions`). Open the client folder (`clients/<client>/brief.md`, `checks.md`, `brand.json`). Missing brand → `brand-kit` first.
2. **Pick every row that applies** below, then **stack in layer order** (lower layers first; later layers must not fight earlier ones).
3. **Show the plan** (skills in order, deliverables with sizes/durations, approvals, what you need from the client) and wait for a go-ahead when it costs money, publishes, or changes a live system (CLAUDE.md).

## Signals → skills
| Brief / asset signal | Skills |
|---|---|
| Long recording (podcast, webinar, YouTube, talk) | longform-to-shorts (`--mode track` follows the speaker) → captions → audio-post → video-edit |
| Script but no voice (narration, explainer, ad variants) | voiceover (Kokoro; samples for the client to pick) → captions → audio-post duck/master |
| Music bed we can't use / need the voice alone / instrumental | audio-post stems.py (Demucs) |
| Green screen, colour look, client LUT, shaky footage | video-edit key / grade / lut / stabilize |
| Raw talking head / voiceover | auto-editor jump cuts (timeline for an editor) or audio-post silence → audio-post voice → captions → video-edit (music --duck) |
| Product photos only | cutout (clean/white/transparent) → video-edit slideshow or motion-graphics → social-graphics (static ads) |
| "Remove the background" / marketplace listing images / person cut-out thumbnail | cutout → social-graphics |
| Business cards, flyers, posters, banners for a printer ("print-ready", CMYK, bleed) | brand-kit → print-ready |
| Product demo / app walkthrough / SaaS explainer showing the UI | hyperframes-house `ui` scene (rebuild the UI in HTML) → voiceover → audio-post |
| Illustration / key art / blog header / "draw it" without an image model | illustration → social-graphics or print-ready for text |
| Diagram: architecture, flowchart, sequence, journey map, funnel, org chart, Sankey | diagram-design (third_party) with the client's brand tokens |
| "Site looks generic / AI-made", premium redesign, landing page polish | taste-skill (third_party) direction → web-build → web-qa + seo-audit |
| UI/website animation, hover, gestures, layout shift | emil-design-eng, animate, review-animations (third_party) |
| Campaign plan, content calendar, drip sequence, competitor brief, brand voice guide | campaign-plan, content-creation, email-sequence, competitive-brief, guideline-generation (third_party) → email-marketing / social-publishing to produce |
| Design critique, dev handoff, UX copy, research synthesis | design-critique, design-handoff, ux-copy, research-synthesis (third_party) |
| 3D product / logo / packaging | blender-3d (+ references/camera-lighting.md, pbr) → video-edit export |
| Promo / ad / explainer from scratch | motion-craft → motion-graphics (React) or hyperframes-house (HTML, swappable copy per render) (+ third_party: short-form-video, kinetic-typography, remotion-transitions, logo-animation) → audio-post sfx/beats |
| Product / SaaS launch or demo video | hyperframes (+ motion-doctrine, cut-the-curve, oversized-cursor) or video-shotcraft (from a website) or openscreen-demo (from a screen recording) |
| Reference video to match ("make it like this") | rea-video or reverse-any-video → hyperframes / motion-graphics |
| Stats, charts, process or maths explainer | manim-explainer; data-heavy reels: graph, map-route (third_party) |
| Cartoon / stickman / whiteboard explainer | cartoon-3d-short, directing-stickman-videos, stick-figure, srt-whiteboard-animation |
| 3D product exploded view / low-poly / voxel reel | breakdown, low-poly, minecraft (voxel technique only) (third_party) or blender-3d |
| "How it works" figure for a website | anatomy |
| Soundtrack for a code-made video | real-sound (third_party) + audio-post |
| Interactive 3D on a website | product: blender-3d convert → web-build ProductViewer (AR, swatches); custom scenes: third_party threejs-* → web-build → web-qa |
| After Effects project or request | third_party after-effects |
| Brand new client / rebrand | business-ops client → brand-kit → social-graphics templates |
| Website / landing page | web-build → seo-audit → web-qa → cloudflare-deploy (preview first) |
| Paid ads | ads-campaigns (validate, PAUSED) → social-graphics / motion-graphics creatives → analytics-report |
| Email campaign / newsletter / welcome flow / "emails go to spam" | email-marketing (build → lint → preview; auth for the domain) → ESP draft (approval to send) |
| Organic social | social-publishing calendar → social-graphics / longform-to-shorts → lint → Postiz drafts |
| Reporting | analytics-report (+ seo-audit for SEO clients) |
| AI image / "generate an image" | image-gen (should it be AI? → estimate + approval → generate → finish → log → check) |
| New business | lead-gen → business-ops proposal/quote |
| Automation: leads → CRM/Slack, scheduled reports, approvals | n8n-workflows (import → credentials → lint --ready → Test URL → publish) |
| New tool / MCP / third-party skill | mcp-setup vetting first |

## Layer order for video (bottom → top)
1. Edit: selects, trims, order, pacing (longform-to-shorts, video-edit)
2. Picture: reformat/reframe, colour, 3D or motion plates (blender-3d, motion-graphics)
3. Graphics: titles, lower thirds, kinetic type, logos (motion-graphics, third_party skills)
4. Captions (captions): above graphics, inside safe zones, never covered
5. Sound: voice clean, music bed, SFX on cuts and emphasis, loudness last (audio-post, video-edit export)
6. Review: contact sheet + listen through, score /10, fix < 8, log lessons in `checks.md`

## Coherence rules
- One idea per shot; one hero motion per moment. Graphics support what's said, never compete with the face or product.
- One typeface pair and the brand palette (brand.json) across every layer; one caption style per video.
- Transitions need a reason (motion-craft); default to cuts.
- Every third-party asset → client `CREDITS.md`.
