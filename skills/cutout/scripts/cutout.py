#!/usr/bin/env python3
"""cutout.py - background removal for product shots, portraits and short clips (rembg, MIT).

  image  IN [IN ...] --out DIR    transparent PNGs (or flattened JPG/PNG with --bg)
         [--square --size 2000 --fill 0.85]   centred e-commerce square (marketplace style)
         [--shadow]                            soft contact shadow under the product
  mask   IN --out mask.png        just the alpha mask (for compositing in Blender/AE/ffmpeg)
  video  IN OUT                   per-frame removal: OUT.webm/.mov keeps alpha, .mp4 needs --bg
                                  (CPU: ~0.1-0.5 s per frame; trim first, keep clips short)

Models (downloaded once from github.com/danielgatis/rembg releases to ~/.u2net):
  isnet-general-use (default, products/objects), u2net_human_seg (people), u2netp (fast, video drafts),
  birefnet-general (best edges, ~1 GB, slow on CPU).
Not allowed for client work: bria-rmbg (CC BY-NC weights).
Never overwrites: existing outputs get _v2, _v3.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ALLOWED = {"isnet-general-use", "u2net", "u2netp", "u2net_human_seg", "silueta", "birefnet-general",
           "birefnet-general-lite", "birefnet-portrait", "isnet-anime"}


def versioned(p: Path) -> Path:
    if not p.exists():
        return p
    v = 2
    while p.with_name(f"{p.stem}_v{v}{p.suffix}").exists():
        v += 1
    return p.with_name(f"{p.stem}_v{v}{p.suffix}")


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def session(name):
    if name not in ALLOWED:
        sys.exit(f"model {name!r} not in the allowed list ({', '.join(sorted(ALLOWED))})")
    from rembg import new_session
    return new_session(name)


def cut(img, sess, matting=False):
    from rembg import remove
    return remove(img.convert("RGB"), session=sess, alpha_matting=matting, post_process_mask=True)


def place(rgba, a):
    """Crop to the subject, optionally centre it on a square canvas, add shadow and background."""
    from PIL import Image, ImageFilter
    box = rgba.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if box:
        rgba = rgba.crop(box)
    if a.square:
        S = a.size
        k = a.fill * S / max(rgba.size)
        rgba = rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.LANCZOS)
        canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        x, y = (S - rgba.width) // 2, (S - rgba.height) // 2
        if a.shadow:   # soft elliptical contact shadow, just under the subject
            sh = Image.new("L", (S, S), 0)
            from PIL import ImageDraw
            w = rgba.width * 0.8
            cy = y + rgba.height
            ImageDraw.Draw(sh).ellipse([S / 2 - w / 2, cy - S * 0.018, S / 2 + w / 2, cy + S * 0.018], fill=110)
            sh = sh.filter(ImageFilter.GaussianBlur(S * 0.015))
            canvas.paste(Image.new("RGBA", (S, S), (0, 0, 0, 255)), (0, 0), sh)
        canvas.alpha_composite(rgba, (x, y))
        rgba = canvas
    elif a.margin:
        m = round(max(rgba.size) * a.margin)
        c = Image.new("RGBA", (rgba.width + 2 * m, rgba.height + 2 * m), (0, 0, 0, 0))
        c.alpha_composite(rgba, (m, m))
        rgba = c
    if a.bg:
        bg = Image.new("RGBA", rgba.size, hex_rgb(a.bg) + (255,))
        bg.alpha_composite(rgba)
        rgba = bg.convert("RGB")
    return rgba


def c_image(a):
    from PIL import Image
    sess = session(a.model)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for f in a.inputs:
        src = Image.open(f)
        res = place(cut(src, sess, a.matting), a)
        ext = ".jpg" if (a.bg and a.jpg) else ".png"
        dst = versioned(out / f"{Path(f).stem}_cutout{ext}")
        res.save(dst, quality=92) if ext == ".jpg" else res.save(dst, optimize=True)
        print(f"{f} -> {dst} ({res.size[0]}x{res.size[1]})")


def c_mask(a):
    from PIL import Image
    from rembg import remove
    m = remove(Image.open(a.input).convert("RGB"), session=session(a.model), only_mask=True, post_process_mask=True)
    dst = versioned(Path(a.out)); m.save(dst); print(f"mask -> {dst}")


def c_video(a):
    import json
    import numpy as np
    from PIL import Image
    from rembg import remove
    out = Path(a.output)
    alpha = out.suffix.lower() in (".webm", ".mov")
    if not alpha and not a.bg:
        sys.exit("an .mp4 cannot hold transparency: pass --bg '#RRGGBB' or use .webm/.mov")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                                    "-of", "json", a.input], capture_output=True, text=True, check=True).stdout)["streams"][0]
    W, H, fr = pr["width"], pr["height"], pr["r_frame_rate"]
    sess = session(a.model)
    out = versioned(out)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.input, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    if out.suffix.lower() == ".webm":
        venc = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30"]
    elif out.suffix.lower() == ".mov":
        venc = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
    else:
        venc = ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", fr, "-i", "-",
                            "-i", a.input, "-map", "0:v", "-map", "1:a?", "-c:a", "copy" if alpha is False else ("libopus" if out.suffix == ".webm" else "pcm_s16le"),
                            *venc, "-shortest", str(out)], stdin=subprocess.PIPE)
    bg = np.array(hex_rgb(a.bg), dtype=np.float32) if a.bg else None
    n = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        frame = Image.frombytes("RGB", (W, H), buf)
        rgba = np.asarray(remove(frame, session=sess, post_process_mask=True)).astype(np.float32)
        if bg is not None and not alpha:
            k = rgba[..., 3:4] / 255.0
            rgba[..., :3] = rgba[..., :3] * k + bg * (1 - k)
            rgba[..., 3] = 255
        enc.stdin.write(rgba.astype(np.uint8).tobytes())
        n += 1
        if n % 25 == 0:
            print(f"  {n} frames", file=sys.stderr)
    enc.stdin.close(); enc.wait(); dec.wait()
    if enc.returncode:
        sys.exit("ffmpeg encode failed")
    print(f"{n} frames -> {out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("image"); x.add_argument("inputs", nargs="+"); x.add_argument("--out", default="cutouts")
    x.add_argument("--model", default="isnet-general-use"); x.add_argument("--matting", action="store_true", help="alpha matting for hair/fur (slower)")
    x.add_argument("--bg", help="flatten onto a colour, e.g. '#FFFFFF'"); x.add_argument("--jpg", action="store_true", help="save flattened result as JPG")
    x.add_argument("--square", action="store_true"); x.add_argument("--size", type=int, default=2000)
    x.add_argument("--fill", type=float, default=0.85, help="subject's longest side as a fraction of the square")
    x.add_argument("--margin", type=float, default=0.0, help="transparent margin around the trimmed subject (fraction)")
    x.add_argument("--shadow", action="store_true"); x.set_defaults(fn=c_image)
    x = s.add_parser("mask"); x.add_argument("input"); x.add_argument("--out", default="mask.png")
    x.add_argument("--model", default="isnet-general-use"); x.set_defaults(fn=c_mask)
    x = s.add_parser("video"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--bg")
    x.add_argument("--model", default="u2netp"); x.set_defaults(fn=c_video)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
