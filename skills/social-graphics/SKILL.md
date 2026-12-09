---
name: social-graphics
description: Produce on-brand static graphics in every platform size from one design - social posts (Instagram, LinkedIn, X, Facebook, Pinterest, Stories), carousels, quote/testimonial cards, stat cards, OG images, YouTube thumbnails, email headers and IAB display ads (300x250, 728x90, 160x600, 320x50, 970x250, 300x600). Also smart-crops photos to all sizes, compresses images for the web and builds favicon sets. Use for any static image deliverable.
---

# Social & ad graphics

Designs are HTML/CSS templates rendered by headless Chromium (Playwright), so typography, layout and brand fonts are exact, and one design reflows to every size. Text with class `fit` auto-shrinks until nothing overflows; a `WARN overflow` or `fit: shrank` line means the copy is too long for that format (cut words; don't accept tiny type).

```bash
G=skills/social-graphics
node $G/scripts/render.mjs --template $G/templates/announce.html --data post.json --brand clients/acme/brand.json \
     --sizes ig-portrait,ig-square,story,linkedin,og --out renders/acme/launch
node $G/scripts/render.mjs --template $G/templates/display-ad.html --data ad.json --brand brand.json \
     --sizes mrec,leaderboard,skyscraper,half-page,mobile-banner,billboard --out renders/acme/ads/spring --format png
python3 $G/scripts/img.py crop hero.jpg --sizes ig-portrait,story,linkedin,og --outdir renders/acme/crops
python3 $G/scripts/img.py web photos/*.jpg --formats webp,avif,jpg --max-width 2000 --outdir site/img
python3 $G/scripts/img.py favicon logo.png --bg "#ffffff" --outdir site/public
python3 $G/scripts/img.py sheet renders/acme/launch_*.png --out review.png      # look at it before delivering
```

## Templates (`templates/`)
| template | data keys | notes |
|---|---|---|
| `announce.html` | eyebrow?, headline (may contain `<span class='accent'>`), sub?, cta?, image? | photo + copy; stacks in portrait/square, side-by-side in landscape |
| `quote.html` | quote, author, role?, stars? | testimonial card on brand `alt` colour |
| `stat.html` | value, label, kicker?, source? | big number; always cite a source |
| `carousel.html` | n, total, title, body?, cover?, swipe?, pct | render once per slide (loop), progress bar per slide |
| `display-ad.html` | headline, cta | one design from 970x250 down to 320x50 |

Size names: `ig-portrait 1080x1350, ig-square, story/reel-cover/tiktok-cover 1080x1920, linkedin 1200x627, linkedin-square, x 1600x900, facebook/og 1200x630, youtube-thumb 1280x720, pinterest 1000x1500, mrec 300x250, large-rect 336x280, leaderboard 728x90, skyscraper 160x600, half-page 300x600, mobile-banner 320x50, billboard 970x250, email-header 1200x400, a4-portrait` or any `WxH`.

Placeholders: `{{key}}` (escaped), `{{{key}}}` (raw HTML), `{{#if key}}...{{/if}}`, `{{#each list}}...{{item}}...{{/each}}`. CSS variables from brand.json: `--bg --ink --accent --alt --text --on-accent --font-display --font-body --radius`, plus `--w --h --u` (1% of the short side). Body classes: `portrait|square|landscape`, `size-<name>`, `w-<W> h-<H>` for per-size tweaks.

Carousel loop:
```bash
for i in $(seq 1 5); do node $G/scripts/render.mjs --template $G/templates/carousel.html --data slides/$i.json --brand brand.json --sizes ig-portrait --out renders/carousel/slide$i; done
```

## New templates
Copy one, keep `_base.css`, size everything in `--u` units, use `.fit` on the main text, test at the extremes (story, billboard, mobile-banner) and look at a contact sheet. Ask the `frontend-design` / `motion-craft` principles: one accent word with meaning, real hierarchy, no default gradients or glass cards.

## Platform rules to remember
- Meta: keep key text/logos out of the outer ~14% top/bottom of Stories/Reels (UI overlays). Text-heavy images are no longer penalised, but tighter copy still performs better.
- Google Display: max 150 KB per static file (use `--format jpeg` or compress), no blank/white-edge ambiguity: keep a visible border on white ads.
- LinkedIn single image 1200x627 or 1200x1200; carousels upload as a PDF document (combine PNGs with the `pdf` skill or `img2pdf`).
- Fonts: confirm the brand font is installed (`fc-list | grep -i name`) or put the .woff2 next to the template and add `@font-face`. Check every font's licence (Google Fonts = OFL, OK for commercial use).
- Photos: only owned, client-supplied, or licensed stock (Unsplash/Pexels licences allow commercial use; no model-release guarantees). Record sources.

## Requirements
Node 18+ with `playwright` (`npm i -D playwright && npx playwright install chromium` on a new machine; preinstalled in cloud sessions). Python 3 + Pillow + numpy for `img.py`.
