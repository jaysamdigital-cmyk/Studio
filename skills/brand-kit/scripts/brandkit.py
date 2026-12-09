#!/usr/bin/env python3
"""brandkit.py - build and check a client brand kit.

  init      Create brand.json from a name + colours (or extract colours from a logo image)
  extract   Print dominant colours of an image (k-means in Lab-ish space)
  check     WCAG contrast matrix of the palette (AA/AAA for text pairs)
  export    CSS variables, Tailwind theme, ASS caption colours, Figma-style tokens JSON
  guide     One-page HTML brand guide (+ PNG via Playwright if available)

brand.json is the contract every other skill reads (captions, motion-graphics, social-graphics, web).
"""
import argparse
import colorsys
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(c):
    return "#{:02X}{:02X}{:02X}".format(*[int(max(0, min(255, round(v)))) for v in c])


def lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex2rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(a, b, t):
    ra, rb = hex2rgb(a), hex2rgb(b)
    return rgb2hex([ra[i] + (rb[i] - ra[i]) * t for i in range(3)])


def scale(h):
    """Tints/shades 50..900 (Tailwind-style) around the base colour at 500."""
    steps = {50: 0.95, 100: 0.88, 200: 0.74, 300: 0.55, 400: 0.3, 500: 0, 600: 0.15, 700: 0.32, 800: 0.5, 900: 0.66}
    return {k: (mix(h, "#FFFFFF", t) if k < 500 else mix(h, "#0B0B0C", t) if k > 500 else h.upper()) for k, t in steps.items()}


def extract(path, k=6):
    """Dominant colours via median-cut quantisation (keeps small but distinct brand colours apart)."""
    im = Image.open(path).convert("RGBA")
    im.thumbnail((300, 300), Image.NEAREST)  # NEAREST avoids inventing anti-aliased in-between colours
    a = np.array(im)
    rgb = a[..., :3][a[..., 3] > 200]
    if len(rgb) == 0:
        raise SystemExit("image has no opaque pixels")
    strip = Image.fromarray(rgb.reshape(1, -1, 3).astype("uint8"), "RGB")
    q = strip.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: k * 3]
    counts = np.bincount(np.array(q).ravel(), minlength=k)
    out = [(rgb2hex(pal[i * 3:i * 3 + 3]), counts[i] / counts.sum()) for i in counts.argsort()[::-1] if counts[i]]
    # merge near-duplicates (distance < 18 in RGB)
    merged = []
    for h, sh in out:
        for j, (h2, sh2) in enumerate(merged):
            if sum((x - y) ** 2 for x, y in zip(hex2rgb(h), hex2rgb(h2))) ** 0.5 < 18:
                merged[j] = (h2, sh2 + sh); break
        else:
            merged.append((h, sh))
    return merged


def pick_roles(cols):
    """From extracted colours choose bg/ink/accent heuristically."""
    hexes = [c for c, _ in cols]
    def sat(h):
        r, g, b = [v / 255 for v in hex2rgb(h)]
        return colorsys.rgb_to_hsv(r, g, b)[1]
    accent = max(hexes, key=lambda h: sat(h) * (0.3 + min(lum(h), 0.6)))
    darkest = min(hexes, key=lum)
    lightest = max(hexes, key=lum)
    ink = darkest if lum(darkest) < 0.08 else "#141414"
    bg = lightest if lum(lightest) > 0.75 else "#FAFAF7"
    alt = next((h for h in hexes if h not in (accent, ink, bg) and sat(h) > 0.2), mix(accent, ink, 0.5))
    return {"bg": bg, "ink": ink, "accent": accent, "alt": alt}


def c_init(a):
    if a.logo:
        roles = pick_roles(extract(a.logo))
    else:
        roles = {"bg": "#FAFAF7", "ink": "#141414", "accent": a.accent or "#E4572E", "alt": a.alt or "#2E4057"}
        if a.primary:
            roles["accent"] = a.primary
    for k in ("bg", "ink", "accent", "alt"):
        if getattr(a, k, None):
            roles[k] = getattr(a, k).upper()
    roles["text"] = roles["ink"] if contrast(roles["ink"], roles["bg"]) >= 4.5 else "#000000"
    roles["on_accent"] = "#FFFFFF" if contrast("#FFFFFF", roles["accent"]) >= contrast("#111111", roles["accent"]) else "#111111"
    # accent_strong: the accent, darkened/lightened just enough that on_accent text passes WCAG AA (4.5:1) on buttons
    strong, t = roles["accent"], 0.0
    toward = "#000000" if roles["on_accent"] == "#FFFFFF" else "#FFFFFF"
    while contrast(roles["on_accent"], strong) < 4.5 and t < 0.9:
        t += 0.02
        strong = mix(roles["accent"], toward, t)
    roles["accent_strong"] = strong
    # accent_text: accent usable as text colour on bg (links, eyebrows) at 4.5:1
    at, t = roles["accent"], 0.0
    toward = "#000000" if lum(roles["bg"]) > 0.5 else "#FFFFFF"
    while contrast(at, roles["bg"]) < 4.5 and t < 0.9:
        t += 0.02
        at = mix(roles["accent"], toward, t)
    roles["accent_text"] = at
    brand = {
        "name": a.name,
        "tagline": a.tagline or "",
        "voice": {"adjectives": a.voice.split(",") if a.voice else ["clear", "confident", "warm"],
                  "avoid": ["jargon", "exclamation marks in headlines", "unverifiable superlatives"]},
        "colors": roles,
        "scales": {"accent": scale(roles["accent"]), "alt": scale(roles["alt"])},
        "fonts": {"display": a.display, "body": a.body, "mono": "JetBrains Mono",
                  "source": "Google Fonts / OFL unless noted - check licence before use"},
        "type_scale": {"ratio": 1.25, "base_px": 16,
                       "steps": {k: round(16 * 1.25 ** i, 1) for k, i in
                                 {"xs": -2, "sm": -1, "base": 0, "lg": 1, "xl": 2, "2xl": 3, "3xl": 4, "4xl": 5, "5xl": 6}.items()}},
        "logo": {"primary": a.logo or None, "clearspace": "height of the logo's x-height on all sides", "min_px": 24},
        "radius": a.radius, "spacing_unit": 8,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(brand, open(a.out, "w"), indent=2)
    print(f"Wrote {a.out}: {roles}")
    check(brand)


def check(brand):
    c = brand["colors"]
    pairs = [("text", "bg"), ("ink", "bg"), ("on_accent", "accent"), ("on_accent", "accent_strong"), ("bg", "alt"), ("accent", "bg"), ("accent_text", "bg"), ("ink", "accent")]
    print(f"{'pair':<22}{'ratio':>7}  AA-text AA-large AAA")
    bad = 0
    for fg, bg in pairs:
        if fg in c and bg in c:
            r = contrast(c[fg], c[bg])
            aa, aal, aaa = r >= 4.5, r >= 3, r >= 7
            bad += not aal
            print(f"{fg+' on '+bg:<22}{r:7.2f}  {'yes' if aa else 'NO':<7} {'yes' if aal else 'NO':<8} {'yes' if aaa else 'no'}")
    if bad:
        print("WARNING: some pairs fail even large-text AA (3:1); don't use them for text.")
    return bad


def c_check(a):
    sys.exit(1 if check(json.load(open(a.brand))) and a.strict else 0)


def c_extract(a):
    for h, share in extract(a.image, a.k):
        print(f"{h}  {share*100:5.1f}%  lum={lum(h):.2f}")


def c_export(a):
    b = json.load(open(a.brand))
    c = b["colors"]
    os.makedirs(a.outdir, exist_ok=True)
    css = [":root {"] + [f"  --color-{k.replace('_','-')}: {v};" for k, v in c.items()]
    for name, sc in b["scales"].items():
        css += [f"  --{name}-{k}: {v};" for k, v in sc.items()]
    css += [f"  --font-display: '{b['fonts']['display']}', system-ui, sans-serif;",
            f"  --font-body: '{b['fonts']['body']}', system-ui, sans-serif;",
            f"  --radius: {b['radius']}px;"]
    css += [f"  --text-{k}: {v/16:.3f}rem;" for k, v in b["type_scale"]["steps"].items()] + ["}"]
    open(os.path.join(a.outdir, "brand.css"), "w").write("\n".join(css) + "\n")
    tw = {"theme": {"extend": {"colors": {**{k.replace("_", "-"): v for k, v in c.items()}, **b["scales"]},
                               "fontFamily": {"display": [b["fonts"]["display"], "sans-serif"], "body": [b["fonts"]["body"], "sans-serif"]},
                               "borderRadius": {"brand": f"{b['radius']}px"}}}}
    open(os.path.join(a.outdir, "tailwind.brand.js"), "w").write("module.exports = " + json.dumps(tw, indent=2) + ";\n")
    tokens = {"color": {k: {"value": v, "type": "color"} for k, v in c.items()},
              "font": {k: {"value": v, "type": "fontFamily"} for k, v in b["fonts"].items() if k != "source"}}
    json.dump(tokens, open(os.path.join(a.outdir, "tokens.json"), "w"), indent=2)
    print(f"Wrote brand.css, tailwind.brand.js, tokens.json to {a.outdir}")


GUIDE = """<!doctype html><html><head><meta charset="utf-8"><title>{name} brand guide</title>
<style>{css}
body{{margin:0;font-family:var(--font-body);background:var(--color-bg);color:var(--color-text)}}
.wrap{{max-width:1100px;margin:0 auto;padding:72px 56px}}
h1{{font-family:var(--font-display);font-size:72px;letter-spacing:-.03em;margin:0 0 8px;line-height:1}}
h2{{font-family:var(--font-display);font-size:28px;margin:64px 0 20px;letter-spacing:-.01em}}
.tag{{font-size:22px;opacity:.75;margin:0}}
.sw{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:16px}}
.c{{border-radius:var(--radius);overflow:hidden;border:1px solid rgba(0,0,0,.08)}}
.c div:first-child{{height:120px}} .c div:last-child{{padding:12px 14px;font-size:14px;background:#fff;color:#111}}
.scale{{display:flex;border-radius:var(--radius);overflow:hidden;margin:8px 0}} .scale div{{flex:1;height:44px;font-size:11px;display:flex;align-items:flex-end;padding:4px}}
.pairs{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}}
.pair{{padding:22px;border-radius:var(--radius);font-size:20px;font-weight:600}} .pair small{{display:block;font-size:13px;font-weight:400;margin-top:8px;opacity:.85}}
.type p{{margin:6px 0;font-family:var(--font-display);line-height:1.1}}
ul{{line-height:1.7}}
</style></head><body><div class="wrap">
<h1>{name}</h1><p class="tag">{tagline}</p>
<h2>Colour</h2><div class="sw">{swatches}</div>
{scales}
<h2>Accessible pairings</h2><div class="pairs">{pairs}</div>
<h2>Typography</h2><div class="type">{type}</div>
<p>Display: <b>{display}</b> · Body: <b>{body}</b></p>
<h2>Voice</h2><ul><li>We are: {voice}</li><li>We avoid: {avoid}</li></ul>
</div></body></html>"""


def c_guide(a):
    b = json.load(open(a.brand))
    c = b["colors"]
    tmp = os.path.join(a.outdir, "_tmp")
    os.makedirs(a.outdir, exist_ok=True)
    ns = argparse.Namespace(brand=a.brand, outdir=tmp)
    c_export(ns)
    css = open(os.path.join(tmp, "brand.css")).read()
    sw = "".join(f'<div class="c"><div style="background:{v}"></div><div><b>{k}</b><br>{v}<br>RGB {",".join(map(str, hex2rgb(v)))}</div></div>'
                 for k, v in c.items())
    scales = "".join(f"<p><b>{n}</b></p><div class='scale'>" + "".join(
        f"<div style='background:{v};color:{'#000' if lum(v) > 0.4 else '#fff'}'>{k}</div>" for k, v in s.items()) + "</div>"
        for n, s in b["scales"].items())
    pairs = ""
    for fg, bg in [("text", "bg"), ("on_accent", "accent"), ("bg", "alt"), ("bg", "ink")]:
        r = contrast(c[fg], c[bg])
        pairs += f"<div class='pair' style='background:{c[bg]};color:{c[fg]}'>{fg} on {bg}<small>{r:.1f}:1 · {'AA' if r >= 4.5 else 'large text only' if r >= 3 else 'decorative only'}</small></div>"
    steps = b["type_scale"]["steps"]
    typ = "".join(f"<p style='font-size:{steps[k]}px'>{k} · {steps[k]}px · {b['name']}</p>" for k in ["5xl", "4xl", "2xl", "xl", "base", "sm"])
    html = GUIDE.format(name=b["name"], tagline=b.get("tagline", ""), css=css, swatches=sw, scales=scales, pairs=pairs, type=typ,
                        display=b["fonts"]["display"], body=b["fonts"]["body"], voice=", ".join(b["voice"]["adjectives"]),
                        avoid=", ".join(b["voice"]["avoid"]))
    out = os.path.join(a.outdir, "brand-guide.html")
    open(out, "w").write(html)
    import shutil
    shutil.rmtree(tmp)
    print(f"Wrote {out}")
    shot = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "social-graphics", "scripts", "shot.mjs")
    if a.png and os.path.exists(shot):
        subprocess.run(["node", shot, out, os.path.join(a.outdir, "brand-guide.png"), "1200", "0"], check=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("init"); x.add_argument("--name", required=True); x.add_argument("--out", default="brand.json")
    x.add_argument("--logo"); x.add_argument("--primary"); x.add_argument("--accent"); x.add_argument("--alt"); x.add_argument("--bg"); x.add_argument("--ink")
    x.add_argument("--display", default="Inter"); x.add_argument("--body", default="Inter"); x.add_argument("--tagline"); x.add_argument("--voice")
    x.add_argument("--radius", type=int, default=12); x.set_defaults(fn=c_init)
    x = s.add_parser("extract"); x.add_argument("image"); x.add_argument("-k", type=int, default=6); x.set_defaults(fn=c_extract)
    x = s.add_parser("check"); x.add_argument("brand"); x.add_argument("--strict", action="store_true"); x.set_defaults(fn=c_check)
    x = s.add_parser("export"); x.add_argument("brand"); x.add_argument("--outdir", default="brand"); x.set_defaults(fn=c_export)
    x = s.add_parser("guide"); x.add_argument("brand"); x.add_argument("--outdir", default="brand"); x.add_argument("--png", action="store_true"); x.set_defaults(fn=c_guide)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
