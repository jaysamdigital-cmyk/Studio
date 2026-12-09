---
name: blender-3d
description: Create 3D renders and animations with Blender, headless or by live control. Use for 3D logo reveals, product turntables, hero product shots, converting/optimising 3D models to GLB for websites, and any custom bpy scripting (modelling, materials, lighting, camera moves, VFX passes). Also covers connecting Claude to a running Blender via Blender MCP.
---

# Blender 3D

Two ways to drive Blender:

| Mode | When | How |
|---|---|---|
| **Headless scripts** (this skill) | Repeatable deliverables: logo stings, turntables, packshots, batch renders, model conversion. Works on servers/CI, no GUI. | `scripts/blender_studio.py` + custom bpy |
| **Live control (Blender MCP)** | Interactive scene building on a partner's desktop, where a person watches and adjusts. | `claude mcp add blender uvx mcp-for-blender` + Blender add-on. See `references/blender-mcp.md` |

## Find Blender

Use the first that works:
1. `blender --version` (desktop install; run scripts as `blender -b -P script.py -- args`)
2. A Python 3.11 env with the `bpy` module: `uv venv -p 3.11 ~/.venvs/bpy && VIRTUAL_ENV=~/.venvs/bpy uv pip install bpy` (Blender 5.x as a pip module, ~400 MB, no GUI). Run scripts as `~/.venvs/bpy/bin/python script.py args`.

`scripts/find_blender.sh` prints the right launcher prefix.

## Ready-made commands

```bash
B=$(skills/blender-3d/scripts/find_blender.sh)   # e.g. "blender -b -P" or ".../python"
S=skills/blender-3d/scripts/blender_studio.py

# 3D extruded logo reveal with tagline, 1080p, 4 s -> MP4
$B $S logo --text "ACME" --tagline "Built to last" --color "#e9e4da" --accent "#ff5a36" --out acme_logo.mp4
# Product turntable (any .glb/.gltf/.obj/.fbx/.stl/.ply/.usd) - square for social
$B $S turntable --model shoe.glb --width 1080 --height 1080 --seconds 6 --out shoe_turntable.mp4
# Hero still on transparent background (for compositing in ads)
$B $S still --model bottle.glb --transparent --out bottle.png
# Web-ready GLB (optional decimation + Draco compression)
$B $S convert --model raw.fbx --decimate 0.5 --draco --out site/model.glb
```

Common options: `--width --height --fps --seconds --samples --engine --bg --floor --accent --light --lens --keep-frames`. With `python` + `bpy` invocation drop `--` before args; with `blender -b -P` put `--` between script and args.

## Render engine and time

- **Cycles on CPU** works everywhere (incl. this cloud container). Approx. cost on 4 cores: 1080p still at 64 samples ≈ 30-60 s; animation frames at 8-16 samples ≈ 1-2 s each at 640x360. Denoising (OpenImageDenoise) is on, so low samples look clean.
- **EEVEE** is 10-50x faster but needs a GPU/OpenGL context; use it on a desktop with a GPU (`--engine BLENDER_EEVEE`).
- Draft fast (`--samples 8 --width 640 --height 360`), review a contact sheet, then render finals.
- Animations render PNG frames, then encode H.264 with ffmpeg (`-crf 18 -pix_fmt yuv420p +faststart`), which is ready for social platforms.

## Writing custom bpy scripts

Import helpers from `scripts/bl_common.py`: `reset_scene`, `material(hex, metallic, roughness, emission)`, `three_point_lights`, `world_color`, `floor(shadow_catcher=)`, `add_camera(location, target)`, `import_model`, `normalize_objects`, `setup_render`, `ease_keyframes`. Patterns, Blender 5 API gotchas and recipes (particles, geometry nodes, compositing, VFX passes) live in `references/bpy-cookbook.md`.

Always check output: after rendering, build a contact sheet and look at it:
```bash
ffmpeg -i out.mp4 -vf "select='not(mod(n\,30))',scale=480:-1,tile=4x2" -frames:v 1 sheet.png
```

## Deliverable checklist
- Colours from the client brand kit (`brand-kit` skill), converted sRGB→linear (helpers do this).
- Social formats: 1920x1080 (YouTube), 1080x1920 (Reels/TikTok/Shorts), 1080x1080 / 1080x1350 (feed).
- Hand MP4 off to `video-edit` for music, captions, end cards and platform exports.
- Licensing: only use models/HDRIs/textures that are owned, CC0 (Poly Haven, ambientCG) or properly licensed; record sources in the project folder.

## Limits
- No GPU here, so heavy scenes (volumetrics, hair, 4K) are slow on CPU; render those on a partner workstation or a render farm.
- Text uses Blender's built-in font unless `--font` points to a .ttf/.otf.

## PBR materials (CC0)
```bash
python3 scripts/fetch_ambientcg.py search "brick"            # needs network access to ambientcg.com
python3 scripts/fetch_ambientcg.py get Bricks076C --res 2K --out textures/
$B $S pbr --maps textures/Bricks076C_2K-JPG --out bricks_preview_v1.png      # sphere preview
$B $S pbr --maps textures/Bricks076C_2K-JPG --model product.glb --out product_bricks_v1.png
```
Detects colour, OpenGL or DirectX normal (green channel flipped automatically), roughness, metalness and height maps by filename (ambientCG, Poly Haven and most libraries). Tested on a generated set; `fetch_ambientcg.py` untested from the sandbox (site blocked). Shot and light choices: `references/camera-lighting.md`.

