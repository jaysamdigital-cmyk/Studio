---
name: web-build
description: Build fast, accessible, SEO-ready marketing websites and landing pages for clients with Astro (static HTML, tiny JS), driven by a content file and the client's brand kit, with a working contact form (Cloudflare Pages Function), JSON-LD schema, Open Graph, sitemap, robots and security headers. Use for brochure sites, landing pages, campaign microsites and portfolio sites.
---

# Web build

```bash
skills/web-build/scripts/new_site.sh clients/acme/site clients/acme/brand.json
cd clients/acme/site && npm install && npm run dev        # http://localhost:4321
# edit src/site.json (all copy, contact details, FAQ, schema type), replace images in public/
npm run build                                               # static output in dist/
node ../../../skills/web-qa/scripts/qa.mjs dist             # QA gate (a11y, links, layout, perf)
python3 ../../../skills/seo-audit/scripts/seo_audit.py dist --site-url https://acme.com
skills/cloudflare-deploy/scripts/deploy_pages.sh clients/acme/site acme-site --branch preview
```

## What the starter includes (tested: builds, QA 0 serious issues, SEO 99/100, form validated locally)
- `src/site.json`: one content file (name, URL, tagline, hero, features, testimonials, FAQ, contact, analytics IDs, Turnstile key).
- `src/layouts/Base.astro`: title template, description, canonical, OG/Twitter tags, `LocalBusiness`/`Organization` + `FAQPage` JSON-LD, favicons, skip link, footer links to privacy/cookies.
- Analytics and consent (`site.json` `analytics` + `legal`): cookieless Plausible / Umami / Cloudflare Web Analytics load directly; GA4 and Meta Pixel load **only after opt-in** through `Consent.astro` (equal Accept/Reject, per-category, Consent Mode v2, reopen from the footer). `/privacy/` and `/cookies/` are generated from the same tool list. See `references/privacy-compliance.md`.
- `src/pages/index.astro`: hero, features, testimonial band, FAQ (`<details>`), contact form with honeypot and optional Turnstile; `404.astro`, `thanks.astro` (noindex, excluded from sitemap).
- `src/styles/brand.css` (from `brand-kit export`) + `global.css` (fluid type, responsive grid, focus states, reduced motion). Buttons use `accent_strong` and eyebrows `accent_text`, so WCAG AA holds for any brand.
- `functions/api/contact.ts`: validation, honeypot, Turnstile check, D1 insert and webhook forward.
- `public/_headers` (security + immutable asset caching), `robots.txt`, `@astrojs/sitemap`.

## Design quality
Follow Anthropic's `frontend-design` skill principles (install from `anthropics/skills`): give each client a distinctive direction from their subject matter; avoid templated defaults (purple gradients, generic hero stats, glass cards). The starter is a neutral skeleton: restyle per client.

## Adding pages
Create `src/pages/<slug>.astro` using `<Base title="..." description="...">`. One `<h1>` per page, descriptive title (≤60 chars) and description (70-155 chars), images with `alt`, `width`, `height`. Blogs: Astro content collections (`src/content/blog/*.md`) + `Article` JSON-LD.

## Interactive / 3D
- 3D product viewer / configurator: `src/components/ProductViewer.astro` (Google `<model-viewer>` 4.4, Apache-2.0). Rotate/zoom, AR ("View in your room": WebXR, Android Scene Viewer, iOS Quick Look with auto-generated USDZ), hotspots, and colour swatches that recolour a named material live. The Draco decoder is self-hosted (`scripts/vendor-3d.mjs` copies it from three.js before dev/build), so there are no Google CDN requests.
  ```astro
  <ProductViewer src="/mug.glb" poster="/mug-poster.webp" alt="Terracotta glazed mug"
    swatches={[{name: 'Terracotta', hex: '#C8553D'}, {name: 'Forest', hex: '#2F5D46'}]} material="Glaze"
    hotspots={[{position: '0.05m 0.075m 0m', label: 'Comfort handle'}]} />
  ```
  Model: `blender-3d convert --model product.fbx --draco` (keep it under 2 MB; a demo mug is 9 KB). Poster: `blender-3d still --transparent` → WebP. The viewer script is about 1 MB raw (roughly 250 KB gzipped) and loads only on pages that use it. Tested: model loaded and decoded locally in Chromium (SwiftShader), hotspots placed, swatch click recoloured the mug.
- WebGL scenes/animation: Three.js / React Three Fiber (see Motion-Studio `threejs-*` skills).
- Scroll animation: CSS scroll-driven animations first; GSAP (free incl. plugins since 2025) when needed. Respect `prefers-reduced-motion`.

## Full-stack apps
For client portals, dashboards or SaaS-like builds, use Astro/Next.js/SvelteKit with Cloudflare Workers + D1/R2, or Supabase (Postgres + auth). Scope these as separate projects with their own repo, tests and security review.

## Privacy and analytics (tested)
Default to a cookieless option (no banner). If ads need GA4 or a Pixel, set the IDs and the banner appears by itself. Fill in `legal`, have the client check `/privacy/` and `/cookies/`, then set `legal.reviewed: true` (the build warns until you do). Before launch, and after adding any script: `NODE_PATH=$(npm root -g) node skills/web-build/scripts/consent_check.cjs dist` (fails if GA/Meta/TikTok/LinkedIn/Hotjar/Clarity load before consent or after Reject). Browser test: no tracker requests before consent or after Reject; GA4 only after "analytics only"; GA4 + Pixel after Accept. The banner was reviewed at 390 px and 1280 px, and SEO scored 98/100 with the new pages.

## Rules
- Run `web-qa` and `seo-audit` before every client handoff; fix all critical/serious issues.
- Never put API keys in `site.json` or client-side code (site keys for Turnstile/analytics are public by design).
- Compress images (`social-graphics img.py web`), keep hero images ≤ 250 KB, and set `fetchpriority="high"` on the LCP image only.

## Design direction
For bespoke marketing sites, use `third_party/skills/design-taste-frontend` for layout, copy and motion direction (dealt palette, type and hero per trade; no captions under images; one section per screen) and run its checker as an extra review. Self-host its Google Fonts pairing and keep this template's consent, SEO and QA steps.
