---
name: manim-explainer
description: Animated data and process explainers with Manim Community Edition (the open-source library behind 3Blue1Brown-style animation) from a small JSON spec - big statement cards, animated bar charts with counting numbers, numbered step timelines - in brand colours, 9:16, 16:9 or 1:1, safe-zone aware. Use for report highlights, "how it works" clips, stat reels, and anything maths or diagram shaped.
---

# Manim explainer

```bash
# one-off setup (Linux needs Pango/Cairo headers: apt install libpango1.0-dev pkg-config; macOS: brew install pango)
uv venv -p 3.11 ~/.venvs/manim && VIRTUAL_ENV=~/.venvs/manim uv pip install manim==0.22.1
~/.venvs/manim/bin/python skills/manim-explainer/scripts/explainer.py examples/spec.json \
   --out renders/acme_q4_stats_v1.mp4 --aspect 9:16 --brand clients/acme/brand.json --quality h
```
Spec (`examples/spec.json`): `scenes` of type `statement` (text, sub), `bars` (heading, unit, items [[label, value]]), `steps` (heading, items). Colours come from brand.json (`bg`, `ink`, `accent_strong`, `muted`); font from `fonts.body` (must be installed). Hold times follow motion-craft (0.5 s + 0.3 s per word). Content stays above the bottom fifth in 9:16. Refuses to overwrite an existing render.

Then: add music/SFX with `audio-post`, captions if narrated, and `video-edit export --platform reels`.
For anything custom (equations, graphs of functions, geometry), write a Manim scene directly: docs at docs.manim.community. 3b1b's original `manimgl` (MIT) needs an OpenGL window, so use ManimCE for headless servers.

## Tested
0.22.1 on CPU (Ubuntu, Python 3.11): 3-scene spec renders 720x1280 in ~10 s; frames reviewed (labels enlarged after first review). LaTeX (`MathTex`) not installed/tested here; `Text` needs no LaTeX.
