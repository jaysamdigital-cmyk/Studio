---
name: brand-kit
description: Create, extract and check a client's brand kit as brand.json (colours, roles, tint scales, fonts, type scale, voice), extract a palette from a logo, check WCAG contrast of colour pairs, export CSS variables / Tailwind theme / design tokens, and generate a one-page HTML brand guide. Use at the start of every client project and whenever another skill needs brand colours or fonts.
---

# Brand kit

`brand.json` is the contract the other skills read (`captions --brand`, `social-graphics --brand`, the motion promo, web projects). Keep one per client at `clients/<client>/brand.json`.

```bash
BK="python3 skills/brand-kit/scripts/brandkit.py"
$BK extract client_logo.png                       # dominant colours (median-cut)
$BK init --name "Acme" --logo client_logo.png --display "Fraunces" --body "Inter" --tagline "Built to last" --out clients/acme/brand.json
$BK init --name "Acme" --accent "#E4572E" --alt "#2E4057" --out clients/acme/brand.json   # from known hex values
$BK check clients/acme/brand.json                 # WCAG matrix: which pairs are safe for text
$BK export clients/acme/brand.json --outdir clients/acme/brand   # brand.css, tailwind.brand.js, tokens.json
$BK guide clients/acme/brand.json --outdir clients/acme/brand    # brand-guide.html (screenshot with social-graphics/scripts/shot.mjs)
```

## Roles
`bg` (canvas), `ink` (darkest), `text` (body text; guaranteed ≥4.5:1 on bg), `accent` (CTAs, highlights), `alt` (secondary surfaces), `on_accent` (text on accent buttons, auto black/white), `accent_strong` (button fill that passes AA with `on_accent`), `accent_text` (accent usable as text on `bg`). Scales 50-900 are generated for `accent` and `alt`.

## Rules
- Always confirm extracted colours with the client's official guidelines; extraction is a starting point (anti-aliasing and photos skew results).
- Text must pass WCAG AA (4.5:1 body, 3:1 for ≥24 px or bold ≥18.7 px). Use `check` and don't put text on failing pairs.
- Fonts: prefer the client's licensed fonts; otherwise Google Fonts (OFL). Record the licence in brand.json `fonts.source`.
- Logo: always the real file (SVG preferred), never redrawn. Store originals untouched in `clients/<client>/assets/`.
- Voice: fill `voice.adjectives` and `voice.avoid` from the brief; copywriting skills read them.

## Going further
- Logo/identity design from scratch: sketch directions as SVG in code (simple geometric marks), present 3 routes as a board via `social-graphics`, then refine in Illustrator/Figma by a human designer. AI image models can explore moodboards, but final logos need vector work and trademark checks.
- Figma: tokens.json follows the W3C design-tokens shape and imports via the Tokens Studio plugin. The official Figma MCP server (Dev Mode) can read designs into code; see `docs/ecosystem.md`.
