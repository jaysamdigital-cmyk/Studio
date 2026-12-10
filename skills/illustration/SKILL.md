---
name: illustration
description: Paint original illustrations in code, with no image model and no licence questions - 83 procedural styles (ink wash, watercolour, ukiyo-e woodblock, Art Deco poster, flat vector, isometric 2.5D, risograph, impasto oil, stained glass, pixel art, clay, cyanotype, chalkboard, blueprint, mosaic and more) using numpy + Pillow on CPU, plus draw-on (stroke-by-stroke) frames for GIFs and reels. Use for blog/editorial headers, campaign key art, posters, social backgrounds, storyboard style frames and "draw it yourself" requests.
---

# Illustration (procedural painting)

Library: `third_party/vendor/claude-drawing/` (MIT, cloveric/claude-drawing-skill, vendored; see its `UPSTREAM.md`).
Needs `numpy` and `Pillow` only. 1920×1080 renders take 4–60 s on CPU. Output is original and deterministic (seeded).

## Workflow
1. **Pick the style** from `third_party/vendor/claude-drawing/docs/STYLES.md` (one table row per style:
   module, class and what makes it read as the real medium). Read `docs/PRINCIPLES.md` once (composition, values, the
   "it must read as the medium" rules).
2. **Start from the nearest example**: `examples/<style>_*.py` (88 of them). Copy it into the job folder, then change the
   subject, palette (brand colours), size and seed. Don't import the upstream SKILL.md: it is 724 KB.
   ```bash
   L=third_party/vendor/claude-drawing
   cp $L/examples/flatvector_night_camp.py jobs/acme/header.py   # then edit
   python3 jobs/acme/header.py jobs/acme/header_v1.png --stages jobs/acme/header_stages/
   ```
   Examples add `lib` to `sys.path` relative to their own file: after copying, set `sys.path.insert(0, "<repo>/third_party/vendor/claude-drawing/lib")`.
   Quick API (from `docs/USAGE.md`): `from watercolor import Watercolor` → `w.paper()`, `w.gradient_wash(...)`, `w.glaze(...)`, `w.save()`.
3. **Size for the channel**: render at the delivery size (e.g. 1200×630 OG image, 1080×1350 feed, 2480×3508 A4 at 300 dpi
   for print via `print-ready`). Keep text out of the painting; set titles in `social-graphics` / `print-ready` with brand fonts.
4. **Draw-on video**: `--stages DIR` writes one PNG per stage (sky, moon, mountains...). Turn them into a reel:
   ```bash
   ffmpeg -framerate 4 -pattern_type glob -i 'header_stages/*.png' -vf "scale=1080:-2,format=yuv420p" -c:v libx264 drawon.mp4
   ```
   Then hold the final frame and add music with `video-edit` / `audio-post`.
5. **Look at it**, score out of 10, fix anything under 8. Never overwrite: `_v1`, `_v2`.

## Fonts and text
Styles with titles (ukiyo-e cartouches, isometric labels, posters) look for system fonts; CJK text needs Noto CJK
(`INKPAINT_FONT=/path`). Without it, CJK glyphs render as boxes (seen in testing). For English work, set Latin fonts with
`INKPAINT_FONT_<STYLE>` or leave text out and add it afterwards.

## Rules
- Styles are techniques (ink wash, Art Deco). Don't name living artists or brands as "in the style of" in client copy.
- Record the library in the client's `CREDITS.md` ("illustration generated with claude-drawing, MIT").

## Tested (2026-12-10)
Ink wash 6 s, flat vector 4–13 s, ukiyo-e 29 s, watercolour 48 s, Art Deco 53 s at 1920×1080; outputs reviewed (strong:
8–9/10; ukiyo-e and isometric showed empty CJK title boxes without a CJK font). `--stages` → 10 frames → 2.5 s draw-on MP4.
