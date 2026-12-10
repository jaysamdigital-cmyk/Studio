---
name: print-ready
description: Make print-ready PDFs (business cards, flyers, leaflets, posters, roll-up banners) from HTML with exact trim size, bleed, crop marks, TrimBox/BleedBox and CMYK conversion, then preflight them (fonts embedded, image ppi, RGB objects, total ink). Use for "send to the printer", "print-ready", "CMYK", "bleed", "crop marks", business cards, flyers and posters.
---

# Print-ready PDFs

`scripts/printpdf.py` = Chromium (layout) + Ghostscript (CMYK, ink check) + pypdf (boxes) + poppler (fonts, images).
Needs: `node` + Playwright, `gs`, `pdffonts`/`pdfimages` (poppler-utils), Python `pypdf`, `numpy`, `Pillow`.
All free: Ghostscript is AGPL (used as a tool, not embedded), poppler is GPL, pypdf is BSD.

## Workflow
1. **Get the printer's spec sheet first**: trim size, bleed (usually 3 mm; banners 5–10 mm), safe margin, ICC profile,
   total ink limit, PDF version (PDF/X-1a or PDF/X-4), whether they want crop marks. Their spec wins over these defaults.
2. Design in HTML at **trim + bleed** (`templates/business-card.html` shows the pattern):
   - backgrounds and images run to the page edge (they go into the bleed);
   - put text and logos inside `<div class="safe">` (absolute box `--bleed + --safe` in from every edge);
   - CSS vars available: `--bleed --trim-w --trim-h --safe --page-w --page-h`. Use `mm`/`pt` units, not px.
   - Images at **300 ppi at print size** (85 mm wide ≈ 1004 px). Use real vector logos (SVG).
3. Build:
   ```bash
   python3 scripts/printpdf.py sizes
   python3 scripts/printpdf.py build card.html --size bc-uk --out card.pdf --marks --cmyk
   python3 scripts/printpdf.py build poster.html --size custom --w 500 --h 700 --bleed 5 --out poster.pdf
   ```
4. Preflight, then **look at it**:
   ```bash
   python3 scripts/printpdf.py check card.pdf --size bc-uk          # exit 1 on FAIL
   python3 scripts/printpdf.py preview card.pdf card.png --dpi 200
   ```
   Fix every FAIL. WARNs: low-ppi images (replace the image) and RGB objects (run `cmyk`, or confirm the printer takes RGB / PDF/X-4).
5. Separate files per side (`card_front.pdf`, `card_back.pdf`) unless the printer asks for a 2-page PDF.

## Commands
| Command | What it does |
|---|---|
| `build in.html --size S --out f.pdf [--bleed 3] [--safe 4] [--marks] [--cmyk] [--profile x.icc]` | HTML → PDF at trim+bleed; marks add an 8 mm slug with crop marks + job label; sets TrimBox/BleedBox |
| `cmyk in.pdf out.pdf [--profile x.icc]` | Ghostscript RGB→CMYK (keeps boxes, images lossless) |
| `check f.pdf --size S [--bleed 3] [--tac 300] [--min-ppi 300]` | Page size, TrimBox, fonts embedded, image ppi, RGB objects, total ink (99.9th percentile), CMYK coverage |
| `preview f.pdf out.png [--dpi]` | Render page 1 |

Sizes: bc-uk 85×55, bc-us 3.5×2 in, a6, a5, a4, a3, a2, dl 99×210, letter, postcard-us, rollup 850×2000, sq210, or `custom`.
Outputs are never overwritten (`_v2`).

## Colour notes
- Without `--profile` the conversion uses Ghostscript's generic `default_cmyk.icc`. For real jobs use the
  printer's profile: FOGRA39/FOGRA51 (coated, Europe) or GRACoL/SWOP (US) from ECI or IDEAlliance (free downloads; check
  their licence before committing them — keep profiles out of git and pass the path).
- Converted black text becomes 4-colour black. For small text printers prefer 100% K only: tell the printer, or design
  small text in a mid-grey/brand colour. A true 100% K / spot-colour workflow needs Scribus (GPL) or InDesign.
- Total ink over the limit (coated ~300%, uncoated ~260–280%) causes set-off and smudging: lighten deep shadows/rich blacks.
- Screen colours look brighter than CMYK print, especially saturated greens, oranges and blues. Warn the client and order a proof for brand-critical colours.
- This does not make certified PDF/X files. If the printer demands PDF/X-1a, run their preflight (or Acrobat) on our output.

## Tested (2026-12-10)
- UK business card with marks + CMYK: page 107×77 mm, TrimBox 85×55, BleedBox 91×61, fonts 4/4 embedded, no RGB, max ink 295%; preview reviewed (8/10).
- A5 flyer RGB: check WARNs 9 RGB objects and an 83 ppi image; after `cmyk` the RGB warning clears and the boxes are kept.
