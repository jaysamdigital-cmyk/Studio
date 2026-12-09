#!/usr/bin/env python3
"""img.py - photo prep for social, ads and web (Pillow only).

  crop      Smart-crop one image to many sizes (focus = detail/entropy centre, or --focus x,y in 0-1)
  web       Resize + compress to WebP/AVIF/JPEG with a max width, strip metadata (privacy + size)
  favicon   favicon.ico + apple-touch-icon + PWA icons + manifest snippet from a square logo
  sheet     Contact sheet of images for review
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageFilter, ImageOps

SIZES = {"ig-portrait": (1080, 1350), "ig-square": (1080, 1080), "story": (1080, 1920), "linkedin": (1200, 627),
         "x": (1600, 900), "og": (1200, 630), "youtube-thumb": (1280, 720), "pinterest": (1000, 1500),
         "facebook": (1200, 630), "mrec": (300, 250), "hero": (2400, 1200), "web-16x9": (1920, 1080)}


def focus_point(im):
    g = np.asarray(ImageOps.grayscale(im).resize((160, int(160 * im.height / im.width))).filter(ImageFilter.FIND_EDGES), float)
    g[g < g.mean()] = 0
    if g.sum() == 0:
        return 0.5, 0.5
    ys, xs = np.indices(g.shape)
    return float((xs * g).sum() / g.sum() / g.shape[1]), float((ys * g).sum() / g.sum() / g.shape[0])


def crop_to(im, w, h, fx, fy):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = min(max(0, round(fx * r.width - w / 2)), r.width - w)
    y = min(max(0, round(fy * r.height - h / 2)), r.height - h)
    return r.crop((x, y, x + w, y + h))


def c_crop(a):
    im = ImageOps.exif_transpose(Image.open(a.input)).convert("RGB")
    fx, fy = map(float, a.focus.split(",")) if a.focus else focus_point(im)
    os.makedirs(a.outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(a.input))[0]
    for name in a.sizes.split(","):
        w, h = SIZES[name] if name in SIZES else map(int, name.split("x"))
        if im.width < w * 0.75 or im.height < h * 0.75:
            print(f"WARN {name}: source {im.width}x{im.height} is being upscaled >33% - request a larger original")
        out = os.path.join(a.outdir, f"{base}_{name}.jpg")
        crop_to(im, w, h, fx, fy).save(out, quality=90, optimize=True, progressive=True)
        print(out)
    print(f"focus point used: {fx:.2f},{fy:.2f}")


def c_web(a):
    os.makedirs(a.outdir, exist_ok=True)
    for f in a.inputs:
        im = ImageOps.exif_transpose(Image.open(f))
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        if im.width > a.max_width:
            im = im.resize((a.max_width, round(im.height * a.max_width / im.width)), Image.LANCZOS)
        base = os.path.splitext(os.path.basename(f))[0]
        for fmt in a.formats.split(","):
            out = os.path.join(a.outdir, f"{base}.{fmt}")
            kw = {"webp": dict(quality=a.quality, method=6), "avif": dict(quality=a.quality - 20),
                  "jpg": dict(quality=a.quality, optimize=True, progressive=True), "png": dict(optimize=True)}[fmt]
            (im.convert("RGB") if fmt == "jpg" else im).save(out, **kw)  # metadata (EXIF/GPS) is not copied
            print(f"{out}  {os.path.getsize(out)/1024:.0f} KB  {im.width}x{im.height}")


def c_favicon(a):
    im = Image.open(a.logo).convert("RGBA")
    side = max(im.size)
    sq = Image.new("RGBA", (side, side), a.bg if a.bg else (0, 0, 0, 0))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    os.makedirs(a.outdir, exist_ok=True)
    sq.resize((48, 48), Image.LANCZOS).save(os.path.join(a.outdir, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    for n, s in {"apple-touch-icon.png": 180, "icon-192.png": 192, "icon-512.png": 512}.items():
        bgim = Image.new("RGBA", (s, s), a.bg or "#FFFFFF") if n.startswith("apple") else Image.new("RGBA", (s, s), (0, 0, 0, 0))
        bgim.alpha_composite(sq.resize((s, s), Image.LANCZOS))
        bgim.save(os.path.join(a.outdir, n))
    manifest = {"icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}
    json.dump(manifest, open(os.path.join(a.outdir, "manifest-icons.json"), "w"), indent=2)
    print(f"Wrote favicon set to {a.outdir}. <head>: <link rel=\"icon\" href=\"/favicon.ico\" sizes=\"any\">"
          f" <link rel=\"apple-touch-icon\" href=\"/apple-touch-icon.png\">")


def c_sheet(a):
    ims = [Image.open(f).convert("RGB") for f in a.inputs]
    ims = [i.resize((max(1, int(i.width * a.height / i.height)), a.height)) for i in ims]
    W = sum(i.width for i in ims) + 12 * (len(ims) + 1)
    S = Image.new("RGB", (W, a.height + 24), (210, 210, 210))
    x = 12
    for i in ims:
        S.paste(i, (x, 12)); x += i.width + 12
    S.save(a.out); print(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("crop"); x.add_argument("input"); x.add_argument("--sizes", default="ig-portrait,ig-square,story,linkedin,og")
    x.add_argument("--focus"); x.add_argument("--outdir", default="out"); x.set_defaults(fn=c_crop)
    x = s.add_parser("web"); x.add_argument("inputs", nargs="+"); x.add_argument("--max-width", type=int, default=2000)
    x.add_argument("--formats", default="webp,jpg"); x.add_argument("--quality", type=int, default=80); x.add_argument("--outdir", default="web")
    x.set_defaults(fn=c_web)
    x = s.add_parser("favicon"); x.add_argument("logo"); x.add_argument("--bg"); x.add_argument("--outdir", default="icons"); x.set_defaults(fn=c_favicon)
    x = s.add_parser("sheet"); x.add_argument("inputs", nargs="+"); x.add_argument("--out", default="sheet.png"); x.add_argument("--height", type=int, default=400)
    x.set_defaults(fn=c_sheet)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
