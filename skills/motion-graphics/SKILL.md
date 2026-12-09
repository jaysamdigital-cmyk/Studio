---
name: motion-graphics
description: Make code-driven motion graphics and short promo videos (ads, social promos, stat callouts, kinetic type, CTAs) with Remotion, rendered to MP4 in any aspect ratio from a single JSON brief. Use for quick branded promos and animated ads; routes bigger motion projects (explainers, B-roll over talking heads, 3D/shader pieces, logo stings) to the Motion-Studio workspace.
---

# Motion graphics (Remotion)

Read `skills/motion-craft/SKILL.md` before planning any motion piece: it holds the timing, easing, typography and review rules.

## Quick promo from a JSON brief (this skill)
`template/` is a tested Remotion 4 project. One JSON file = one video; change words/colours/format without touching code.

```bash
cp skills/motion-graphics/template/src/promo.json work/acme_promo.json   # edit brand + scenes
skills/motion-graphics/scripts/render_promo.sh work/acme_promo.json renders/acme_promo_9x16.mp4
# same brief, other placements: set "format" to 16:9, 1:1 or 4:5 and render again
```
Scene types: `hook` (big statement, last word in accent), `points` (title + up to 4 bullets), `stat` (count-up number + label), `cta` (offer + URL, optional `brand.logo` from `template/public/`).
Brand: `colors.bg / ink / accent / alt`, `font` (installed family) or `fontFile` (in `template/public/`), `logo`.
Timing is automatic: each scene holds 0.5 s + 0.3 s per word after a 0.7 s entrance, the last scene ≥ 2.8 s, and a 0.4 s colour-flood wipe motivates each cut.

Preview interactively: `cd skills/motion-graphics/template && npx remotion studio`.
Then add music/SFX and loudness with `audio-post` / `video-edit music`, and captions with `captions`.

Tested: 12.4 s 1080x1920 promo renders in ~40 s on 4 CPU cores (cloud container) using the preinstalled Chromium headless shell. On a normal machine Remotion downloads its own browser on first run.

## Bigger motion projects: the Motion-Studio workspace
Partner repo **JasonLP1994/Motion-Studio** is the agency's dedicated Remotion workspace (13 style templates, 47 skills). Clone it and work inside it for:
| Need | Motion-Studio skill |
|---|---|
| Choosing a stack of techniques for an uploaded video | `motion-stack` (start here) |
| Product demo / explainer videos | `explainer-default` (45-90 s), `explainer-engaging` (one-take), `explainer-high-energy` (hype 12-20 s) |
| Motion graphics B-roll over a talking head | `motion-broll` |
| Long-form → Shorts | `longform-to-shorts`, `short-form-video` |
| Logo stings / reveals | `logo-animation` |
| Kinetic type, captions, transitions | `kinetic-typography`, `caption-animation`, `remotion-transitions` |
| 3D, shaders, particles | `threejs-*`, `shader-art-coding`, `shader-glsl`, `particle-system`, `blender-farm-render` |
| Sound pass with a CC0 SFX library | `sound-effects` |
Its rules (CLAUDE.md, `notes/checks.md`, `notes/craft.md`) apply inside it. Note: `mia-motion-graphics/` and its templates are under a no-redistribution licence: use, but never copy them into this repo.

## Official Remotion skills
`npx remotion skills add` inside a Remotion project, or `/plugin marketplace add remotion-dev/claude-code-plugin` then `/plugin install remotion@remotion`. They cover rendering, captions, maps, Studio, upgrades and licensing.

## Licensing: Remotion is not MIT
Remotion is free for individuals and companies with **up to 3 employees**; larger companies need a paid company licence (see remotion.dev/license). Our agency qualifies for the free tier while we stay ≤3 people; re-check when hiring. Rendered videos are ours/the client's either way.

## Rules
- Never overwrite a render: version outputs `_v1`, `_v2` (the render script does this).
- After every render: build a contact sheet, score layout / timing / readability / polish out of 10, fix anything under 8 (see `motion-craft` review).
- Rendered media never goes into git; deliver files directly (see repo CLAUDE.md).
- Transparent overlays for editors: `--codec=prores --prores-profile=4444 --pixel-format=yuva444p10le --image-format=png`.

## Official Remotion agent skills
Remotion publishes its own agent skills (remotion-dev/skills: best practices, captions, render, maps, multimedia, interactivity, SaaS, upgrade). The repo has no licence file, so they are not copied here. Inside a Remotion project, install them from the source when needed: `npx remotion skills add` (ask first, per CLAUDE.md). Rules adopted from them into this template: drive all motion with `useCurrentFrame()` + `interpolate()`/`spring()` (no CSS transitions), seconds × `fps` from `useVideoConfig()`, `translate`/`scale` style props instead of `transform` strings (editable in Studio), assets via `staticFile()`, and only render on an explicit request (otherwise preview in `npx remotion studio`).
Template fix from review: stat numbers are sized to the frame width so they stay inside the 9:16 right-edge safe zone.

