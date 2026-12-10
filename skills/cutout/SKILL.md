---
name: cutout
description: Background removal for product photos, portraits and short video clips with rembg (MIT, local ONNX models, no API cost). Transparent PNGs, white e-commerce squares with a soft contact shadow, alpha masks for compositing, and per-frame video cutouts to WebM/ProRes with alpha or onto a brand colour. Use for product listings (Amazon/Etsy/Shopify), ad creatives, thumbnails with the person cut out, and quick "remove the background" requests.
---

# Cutout (background removal)

```bash
uv venv -p 3.12 ~/.venvs/vision && VIRTUAL_ENV=~/.venvs/vision uv pip install "rembg[cpu]==2.0.67"
PY=~/.venvs/vision/bin/python; C=skills/cutout/scripts/cutout.py
$PY $C image shots/*.jpg --out cutouts                                   # transparent PNGs, trimmed to the subject
$PY $C image shots/*.jpg --out listing --square --size 2000 --fill 0.85 --bg '#FFFFFF' --shadow --jpg   # marketplace main image
$PY $C image portrait.jpg --out thumb --model u2net_human_seg --matting  # people, hair edges
$PY $C mask product.jpg --out product_mask.png                          # alpha only, for Blender/AE/ffmpeg
$PY $C video clip.mp4 clip_alpha.webm                                    # VP9 + alpha (web, HyperFrames, Remotion)
$PY $C video clip.mp4 clip_alpha.mov                                     # ProRes 4444 + alpha (Premiere/Resolve/AE)
$PY $C video clip.mp4 clip_brand.mp4 --bg '#14213D'                       # flattened onto a colour
```

| Model | Use | Licence |
|---|---|---|
| `isnet-general-use` (default for images) | products, objects | Apache-2.0 |
| `u2net_human_seg` | people | Apache-2.0 |
| `u2netp` (default for video) | fast drafts | Apache-2.0 |
| `birefnet-general` | best edges (hair, glass); ~1 GB, slow on CPU | MIT |
| `bria-rmbg` | **blocked**: CC BY-NC weights, not for client work | — |

Models download once from the rembg GitHub releases to `~/.u2net/` (isnet 179 MB). Outputs never overwrite (`_v2`).

## Make it good
- Check edges at 100% on both a dark and a light background (fringes show on one of them). Use `--matting` or `birefnet-general` for hair, fur and glass.
- Marketplaces: Amazon main image = pure white (#FFFFFF), product fills ~85% of the frame, at least 1000 px (2000 px for zoom); no added text or logos. Etsy/Shopify are more relaxed, so match the store's style.
- Glass, liquids and shadows are partly transparent and models get them wrong. Shoot on a plain backdrop when you can; keep the real shadow with `mask` plus manual compositing.
- Video: trim first (CPU is about 4 fps at 640x360 with u2netp). For long clips or a real green screen, use chroma key (`video-edit`), which is faster and cleaner.
- Record source photos and their licences in `clients/<client>/CREDITS.md`.

## Tested
Ubuntu CPU, rembg 2.0.67 / onnxruntime 1.32: scikit-image sample photos (coffee cup: CC0; NASA portrait: public domain). Cup cut cleanly with the spoon and saucer rim intact, on a 1200 px white square with a contact shadow (~10 s including model load). Portrait with u2net_human_seg: clean edges. 45-frame video: VP9 alpha (`alpha_mode=1`, alpha 0–255 verified) and a colour-flattened MP4 both rendered correctly.
