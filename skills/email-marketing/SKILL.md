---
name: email-marketing
description: Branded marketing emails and pre-send checks. Builds promo, newsletter and welcome emails from a short YAML file plus the client's brand.json (MJML → bulletproof inlined HTML + plain-text part, UTM-tagged links, WCAG AA buttons), lints them (Gmail clipping, alt text, unsubscribe, postal address, broken links, spam phrases), screenshots desktop/mobile, and checks the sending domain's SPF/DKIM/DMARC against Gmail/Yahoo bulk-sender rules. Use for campaigns, newsletters, welcome/lifecycle flows, ESP templates (Mailchimp, Klaviyo, Brevo, Listmonk) and "why are our emails going to spam".
---

# Email marketing

```bash
E=skills/email-marketing/scripts
python3 $E/email_tool.py build campaigns/dec_promo.yaml --brand clients/acme/brand.json --out work/email   # .html .txt .mjml
python3 $E/email_tool.py lint work/email/dec_promo.html --site acme.com      # exit 1 on any FAIL
NODE_PATH=$(npm root -g) node $E/preview.mjs work/email/dec_promo.html work/email/shots   # desktop 640 + mobile 375
python3 $E/email_tool.py auth acme.com --selectors google,k1                  # sending-domain report
```
Content: copy `examples/promo.yaml`, `newsletter.yaml` or `welcome.yaml`. Required: `template`, `subject`, `preheader`, `from_name`, `headline`, `body`, `footer.reason/address/unsubscribe_url`. Optional: `logo_url`, `hero`, `kicker`, `cta`, `items` (1–3 columns in promo, stacked articles in newsletter, numbered steps in welcome), `fine_print`, `utm`, `site_domain`.
Images must be on public HTTPS URLs (client CDN, R2, the ESP's library), at 2x size (1200 px for full width) with real `alt` text. The preview swaps them for labelled grey boxes unless you pass `--real-images`.
Merge tags pass through untouched: put the ESP's tag in `unsubscribe_url` (Mailchimp `*|UNSUB|*`, Klaviyo `{% unsubscribe_url %}`, Brevo `{{ unsubscribe }}`, Listmonk `{{ UnsubscribeURL }}`).

## What build does
- MJML 4.18 (pinned, via npx) produces table-based, inlined, Outlook-safe HTML, 600 px wide and responsive (columns stack on mobile).
- Brand colours: page background from `bg`, white content cards. Buttons and links use the brand accent, darkened along the brand scale until it reaches 4.5:1 contrast. Brand fonts load from Google Fonts in Apple Mail and iOS, with a system stack fallback elsewhere.
- Plain-text part written from the content (not scraped from HTML). UTM tags added to links on `site_domain` only.
- Known MJML 4.18 bug, avoided: an inline `<mj-style inline="inline">` rule for `a` crashes the CSS inliner. Styles live in component attributes.

## Before anything is sent (CLAUDE.md: outward-facing, needs approval)
1. `lint` passes; previews checked by eye on desktop and mobile (score out of 10, fix anything under 8).
2. Send a test from the ESP to Gmail, Outlook and Apple Mail inboxes; check images, dark mode and links.
3. `auth` passes for the From domain; the ESP signs with DKIM aligned to that domain.
4. The list is opted in (UK/EU: PECR + UK GDPR / ePrivacy; the soft opt-in covers existing customers only); the client approves copy, offer terms and send time.
See `references/deliverability.md` for warm-up, bulk-sender rules, list hygiene and the ESP comparison.

## Tested
Ubuntu, Node 22, MJML 4.18.0: all three examples build (promo 22 KB), lint 0 fail / 0 warn, desktop and mobile previews reviewed. Fixed after review: headline size and footer colour (css-class didn't reach the text), column alignment, wrapped column titles, no gap between stacked columns. `auth` was tested on fixture records only (good domain: all PASS; broken domain: duplicate SPF FAIL, p=none and missing rua WARN). Live DNS needs dnspython, or cloudflare-dns.com allowed (blocked in this cloud environment).
