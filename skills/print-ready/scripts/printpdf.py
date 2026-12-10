#!/usr/bin/env python3
"""printpdf.py - print-ready PDFs: exact trim + bleed, crop marks, Trim/BleedBox, CMYK conversion, printer preflight.

  sizes                                         list presets (mm)
  build design.html --size bc-uk --out card.pdf [--bleed 3] [--marks] [--cmyk] [--profile x.icc]
        HTML is laid out at trim + bleed (backgrounds must run to the edge); the page gets CSS vars
        --bleed, --trim-w, --trim-h, --safe and a .safe box. --marks adds crop marks in an 8 mm slug.
  cmyk  in.pdf out.pdf [--profile coated.icc]   RGB -> CMYK with Ghostscript (default: Ghostscript's CMYK profile)
  check in.pdf --size bc-uk [--bleed 3] [--tac 300]   size, boxes, embedded fonts, image ppi, colour space, max ink (TAC)
  preview in.pdf out.png                        render page 1 for a visual check (shows the trim line)

Never overwrites: existing outputs get _v2. Print shops differ: always read the printer's spec sheet (bleed, profile,
TAC limit, PDF/X version) and use their ICC profile when they supply one (e.g. FOGRA39/51 coated in Europe, GRACoL in the US).
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MM = 72 / 25.4
SIZES = {   # trim sizes in mm
    "bc-uk": (85, 55, "business card (UK/EU)"), "bc-us": (88.9, 50.8, "business card (US 3.5x2 in)"),
    "a6": (105, 148, "postcard / flyer A6"), "a5": (148, 210, "flyer A5"), "a4": (210, 297, "flyer / letterhead A4"),
    "a3": (297, 420, "poster A3"), "a2": (420, 594, "poster A2"), "dl": (99, 210, "DL leaflet / compliments slip"),
    "letter": (215.9, 279.4, "US letter"), "postcard-us": (152.4, 101.6, "US postcard 6x4 in"),
    "rollup": (850, 2000, "roll-up banner 850x2000 (check printer: often 5-10 mm bleed)"), "sq210": (210, 210, "square brochure 210"),
}
SLUG = 8.0


def versioned(p: Path) -> Path:
    if not p.exists():
        return p
    v = 2
    while p.with_name(f"{p.stem}_v{v}{p.suffix}").exists():
        v += 1
    return p.with_name(f"{p.stem}_v{v}{p.suffix}")


def size_of(name, w=None, h=None):
    if name == "custom":
        return float(w), float(h)
    if name not in SIZES:
        sys.exit(f"unknown size {name}; see `printpdf.py sizes` or use --size custom --w --h")
    return SIZES[name][0], SIZES[name][1]


def set_boxes(pdf: Path, trim_w, trim_h, bleed, offset):
    """TrimBox/BleedBox (points) relative to a media box that may include a slug of `offset` mm."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import RectangleObject
    r = PdfReader(str(pdf)); w = PdfWriter()
    for pg in r.pages:
        o, b = offset * MM, bleed * MM
        pg.trimbox = RectangleObject([o + b, o + b, o + b + trim_w * MM, o + b + trim_h * MM])
        pg.bleedbox = RectangleObject([o, o, o + 2 * b + trim_w * MM, o + 2 * b + trim_h * MM])
        w.add_page(pg)
    tmp = pdf.with_suffix(".boxes.pdf"); w.write(str(tmp)); tmp.replace(pdf)


def marks_pdf(path: Path, tw, th, bleed, label):
    W, H = tw + 2 * (bleed + SLUG), th + 2 * (bleed + SLUG)
    x0, y0, x1, y1 = SLUG + bleed, SLUG + bleed, SLUG + bleed + tw, SLUG + bleed + th
    lines = []
    for x in (x0, x1):
        lines += [(x, 0, x, SLUG - 1), (x, H - SLUG + 1, x, H)]
    for y in (y0, y1):
        lines += [(0, y, SLUG - 1, y), (W - SLUG + 1, y, W, y)]
    svg = "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="black" stroke-width="0.1"/>' for a, b, c, d in lines)
    html = (f'<html><head><style>@page{{size:{W}mm {H}mm;margin:0}}html,body{{margin:0}}</style></head><body>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}">{svg}'
            f'<text x="{x0 + 3}" y="{H - 2.5}" font-size="2.2" font-family="sans-serif">{label}</text></svg></body></html>')
    hp = path.with_suffix(".html"); hp.write_text(html)
    subprocess.run(["node", str(HERE / "render_pdf.mjs"), str(hp), str(path), str(W), str(H)], check=True)
    return W, H


def c_build(a):
    tw, th = size_of(a.size, a.w, a.h)
    W, H = tw + 2 * a.bleed, th + 2 * a.bleed
    src = Path(a.html).resolve()
    out = versioned(Path(a.out))
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        css = (f"<style>@page{{size:{W}mm {H}mm;margin:0}}:root{{--bleed:{a.bleed}mm;--trim-w:{tw}mm;--trim-h:{th}mm;--safe:{a.safe}mm;"
               f"--page-w:{W}mm;--page-h:{H}mm}}html,body{{margin:0;width:{W}mm;height:{H}mm}}"
               f".safe{{position:absolute;inset:calc(var(--bleed) + var(--safe))}}</style>")
        html = src.read_text()
        html = html.replace("<head>", f'<head><base href="{src.parent.as_uri()}/">' + css, 1) if "<head>" in html else css + html
        page = td / "page.html"; page.write_text(html)
        art = td / "art.pdf"
        subprocess.run(["node", str(HERE / "render_pdf.mjs"), str(page), str(art), str(W), str(H)], check=True)
        cur = art
        if a.cmyk:
            cm = td / "art_cmyk.pdf"; to_cmyk(art, cm, a.profile); cur = cm
        if a.marks:
            from pypdf import PdfReader, PdfWriter, Transformation
            mp = td / "marks.pdf"
            MW, MH = marks_pdf(mp, tw, th, a.bleed, f"{src.name}  {tw}x{th} mm  bleed {a.bleed} mm")
            art_r = PdfReader(str(cur)); w = PdfWriter()
            for pg in art_r.pages:
                base = PdfReader(str(mp)).pages[0]
                base.merge_transformed_page(pg, Transformation().translate(SLUG * MM, SLUG * MM))
                w.add_page(base)
            merged = td / "merged.pdf"; w.write(str(merged)); cur = merged
            if a.cmyk:   # marks page came from Chromium in RGB: convert the composed file
                m2 = td / "merged_cmyk.pdf"; to_cmyk(merged, m2, a.profile); cur = m2
        shutil.copy(cur, out)
    set_boxes(out, tw, th, a.bleed, SLUG if a.marks else 0)
    print(f"built {out}  trim {tw}x{th} mm, bleed {a.bleed} mm{', crop marks' if a.marks else ''}{', CMYK' if a.cmyk else ', RGB (run cmyk or --cmyk for offset print)'}")


def to_cmyk(src, dst, profile=None):
    prof = profile or next(iter(sorted(Path("/usr/share/color/icc/ghostscript").glob("default_cmyk.icc"))), None)
    cmd = ["gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6",
           "-sColorConversionStrategy=CMYK", "-dProcessColorModel=/DeviceCMYK", "-dOverrideICC=true",
           "-dDownsampleColorImages=false", "-dAutoFilterColorImages=false", "-dColorImageFilter=/FlateEncode",
           "-dEmbedAllFonts=true", "-dSubsetFonts=true"]
    if prof:
        cmd.append(f"-sOutputICCProfile={prof}")
    subprocess.run(cmd + [f"-sOutputFile={dst}", str(src)], check=True)


def c_cmyk(a):
    out = versioned(Path(a.output))
    from pypdf import PdfReader
    boxes = [(p.trimbox, p.bleedbox) for p in PdfReader(a.input).pages]
    to_cmyk(a.input, out, a.profile)
    from pypdf import PdfWriter
    r = PdfReader(str(out)); w = PdfWriter()
    for pg, (t, b) in zip(r.pages, boxes):
        pg.trimbox, pg.bleedbox = t, b; w.add_page(pg)
    w.write(str(out))
    print(f"CMYK -> {out} (profile: {a.profile or 'Ghostscript default_cmyk.icc'})")


def _is_rgb(cs):
    cs = cs.get_object() if hasattr(cs, "get_object") else cs
    if cs in ("/DeviceRGB", "/CalRGB"):
        return True
    if isinstance(cs, list) and cs:
        kind = cs[0]
        if kind == "/ICCBased":
            return int(cs[1].get_object().get("/N", 0)) == 3
        if kind == "/CalRGB":
            return True
        if kind in ("/Indexed",):
            return _is_rgb(cs[1])
        if kind in ("/Separation", "/DeviceN"):
            return _is_rgb(cs[2])
    return False


def rgb_objects(pdf):
    """Count RGB usage: rg/RG operators, RGB colour spaces, RGB images (incl. sRGB ICC, which is what Chromium writes)."""
    import re as _re
    from pypdf import PdfReader
    n = 0

    def walk(res, seen):
        nonlocal n
        if not res:
            return
        res = res.get_object()
        for cs in (res.get("/ColorSpace") or {}).values():
            n += _is_rgb(cs)
        for xo in (res.get("/XObject") or {}).values():
            xo = xo.get_object()
            if id(xo) in seen:
                continue
            seen.add(id(xo))
            if xo.get("/Subtype") == "/Image":
                n += _is_rgb(xo.get("/ColorSpace", ""))
            elif xo.get("/Subtype") == "/Form":
                n += len(_re.findall(rb"(?<![A-Za-z])(rg|RG)(?![A-Za-z])", xo.get_data()))
                walk(xo.get("/Resources"), seen)
    for pg in PdfReader(str(pdf)).pages:
        c = pg.get_contents()
        if c is not None:
            n += len(_re.findall(rb"(?<![A-Za-z])(rg|RG)(?![A-Za-z])", c.get_data()))
        walk(pg.get("/Resources"), set())
    return n


def tac_max(pdf, dpi=72):
    """Highest total ink (C+M+Y+K %) on page 1, from a CMYK rasterisation."""
    import numpy as np
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "p.tif"
        subprocess.run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=tiff32nc", f"-r{dpi}", "-dFirstPage=1", "-dLastPage=1",
                        f"-sOutputFile={t}", str(pdf)], check=True)
        a = np.asarray(Image.open(t), dtype=np.float32) / 255 * 100
    s = a.sum(axis=2)
    return float(np.percentile(s, 99.9)), float(s.max())


def c_check(a):
    from pypdf import PdfReader
    tw, th = size_of(a.size, a.w, a.h)
    r = PdfReader(a.input); pg = r.pages[0]; res = []

    def out(level, msg):
        res.append((level, msg))
    mw, mh = float(pg.mediabox.width) / MM, float(pg.mediabox.height) / MM
    exp = [(tw + 2 * a.bleed, th + 2 * a.bleed), (tw + 2 * (a.bleed + SLUG), th + 2 * (a.bleed + SLUG))]
    ok = any(abs(mw - x) < 0.6 and abs(mh - y) < 0.6 for x, y in exp)
    out("PASS" if ok else "FAIL", f"page {mw:.1f} x {mh:.1f} mm (expected {exp[0][0]:.1f} x {exp[0][1]:.1f}, or {exp[1][0]:.1f} x {exp[1][1]:.1f} with marks)")
    t = pg.trimbox
    tbw, tbh = float(t.width) / MM, float(t.height) / MM
    out("PASS" if abs(tbw - tw) < 0.6 and abs(tbh - th) < 0.6 else "FAIL", f"TrimBox {tbw:.1f} x {tbh:.1f} mm (trim {tw} x {th})")
    fonts = subprocess.run(["pdffonts", a.input], capture_output=True, text=True).stdout.splitlines()[2:]
    not_emb = [l.split()[0] for l in fonts if len(l.split()) > 5 and l.split()[-5] != "yes"]
    out("FAIL" if not_emb else "PASS", f"fonts embedded: {len(fonts) - len(not_emb)}/{len(fonts)}" + (f" missing: {', '.join(not_emb)}" if not_emb else ""))
    imgs = subprocess.run(["pdfimages", "-list", a.input], capture_output=True, text=True).stdout.splitlines()[2:]
    low, rgb = [], 0
    for l in imgs:
        c = l.split()
        if len(c) > 13:
            rgb += c[5] == "rgb"
            try:
                if min(int(c[12]), int(c[13])) < a.min_ppi:
                    low.append(f"#{c[1]} {c[12]}ppi")
            except ValueError:
                pass
    out("WARN" if low else "PASS", f"images: {len(imgs)}, under {a.min_ppi} ppi: {', '.join(low) or 'none'}")
    gsout = subprocess.run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=inkcov", "-dFirstPage=1", "-dLastPage=1", "-o", "-", a.input],
                           capture_output=True, text=True).stdout
    n_rgb = rgb_objects(a.input) + rgb
    out("WARN" if n_rgb else "PASS", f"colour: {n_rgb} RGB objects (convert with `cmyk` unless the printer accepts RGB / PDF/X-4)" if n_rgb else "colour: no RGB objects (CMYK/grey only)")
    p999, pmax = tac_max(a.input)
    out("FAIL" if p999 > a.tac + 5 else "PASS", f"total ink: {p999:.0f}% (99.9th pct), max {pmax:.0f}% (limit {a.tac}%; coated ~300-320, uncoated ~260-280)")
    print(f"Preflight {a.input}  ({gsout.strip().splitlines()[0] if gsout.strip() else ''} = C M Y K coverage page 1)")
    for lvl, msg in res:
        print(f"{lvl:4}  {msg}")
    sys.exit(1 if any(l == "FAIL" for l, _ in res) else 0)


def c_preview(a):
    subprocess.run(["gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=png16m", f"-r{a.dpi}", "-dFirstPage=1", "-dLastPage=1",
                    "-dUseCropBox=false", f"-sOutputFile={a.output}", a.input], check=True)
    print(f"preview -> {a.output}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("sizes").set_defaults(fn=lambda a: [print(f"{k:12} {v[0]} x {v[1]} mm  {v[2]}") for k, v in SIZES.items()])

    def sz(x):
        x.add_argument("--size", required=True); x.add_argument("--w", type=float); x.add_argument("--h", type=float)
        x.add_argument("--bleed", type=float, default=3.0)
    x = s.add_parser("build"); x.add_argument("html"); x.add_argument("--out", required=True); sz(x)
    x.add_argument("--safe", type=float, default=4.0, help="safe margin inside the trim (mm)"); x.add_argument("--marks", action="store_true")
    x.add_argument("--cmyk", action="store_true"); x.add_argument("--profile"); x.set_defaults(fn=c_build)
    x = s.add_parser("cmyk"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--profile"); x.set_defaults(fn=c_cmyk)
    x = s.add_parser("check"); x.add_argument("input"); sz(x); x.add_argument("--tac", type=float, default=300); x.add_argument("--min-ppi", type=int, default=300)
    x.set_defaults(fn=c_check)
    x = s.add_parser("preview"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--dpi", type=int, default=150); x.set_defaults(fn=c_preview)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
