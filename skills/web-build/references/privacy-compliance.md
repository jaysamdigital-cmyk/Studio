# Privacy, cookies and analytics for client sites (UK/EU focus; not legal advice)

The client is the **data controller**; the agency is usually a **processor** (we build and host on their behalf) and must have a written data processing agreement (DPA, UK/EU GDPR Art. 28) with them. Get a lawyer to review the policy text for regulated sectors (health, finance, children).

## Decision: which analytics?
| Option | Cookies / consent | Cost | Notes |
|---|---|---|---|
| Cloudflare Web Analytics | none / no banner | free | page views + Core Web Vitals; set `analytics.cloudflareBeacon` (or enable automatic injection in the Pages dashboard) |
| Plausible | none / no banner | from ~£9/mo, or self-host (AGPL) | EU-hosted; goals, UTM, revenue; `analytics.plausibleDomain` |
| Umami | none / no banner | free self-host (MIT) or cloud | `analytics.umami.websiteId` (+ `src` for self-hosted) |
| Google Analytics 4 | cookies / **consent required** | free | needed for Google Ads conversion import and audiences; loads only after opt-in |
| Meta Pixel | cookies / **consent required** | free | ad measurement/retargeting; loads only after opt-in; pair with the Conversions API server-side |
Default for new clients: a cookieless option (no banner, better UX, compliant). Add GA4 or Pixel only when paid ads need them, and explain to the client that consent rates (often 40–70%) mean under-reporting.

## What the starter does (web-build template)
- `src/lib/tracking.ts`: the single list of third parties, built from `site.json`. The banner, privacy notice and cookie policy all read from it, so they can't drift apart.
- `Consent.astro`: shown only if a consent-requiring tool is configured. Nothing non-essential loads before a choice; Reject and Accept look the same and sit side by side (ICO, CNIL and EDPB expect this); per-category choices; the choice is stored with a version (bump `legal.consentVersion` to ask again after adding a tool); footer "Cookie settings" reopens it; withdrawing consent reloads the page so loaded trackers stop. Google Consent Mode v2 defaults to denied.
- `/privacy/` and `/cookies/`: generated from site.json `legal` (entity, company number, ICO registration, privacy email, retention). A build warning appears until `legal.reviewed` is `true`.
- Tested: browser runs confirm no GA4/Meta requests before consent, none after Reject, only GA4 after "analytics only", both after Accept; the banner stays dismissed across pages and reopens from the footer.

## Launch checklist
- [ ] `site.json` `legal` filled in; client confirms the processors and retention, and sets `reviewed: true`.
- [ ] The client is registered with the ICO (UK data protection fee) if required; number in `legal.icoNumber`.
- [ ] Contact form: only collect what's needed, keep the retention period stated, and delete old D1 rows (scheduled Worker or manual).
- [ ] DPA signed between agency and client; sub-processors listed (Cloudflare, analytics, email provider).
- [ ] Sites in the EU/EEA: the complaint link goes to the local authority (template switches by `contact.address.country`).
- [ ] Re-test the banner after adding any script (chat widgets, embeds such as YouTube: use `youtube-nocookie.com` or click-to-load).

## DPA essentials (Art. 28): what our agreement with each client must cover
Subject matter and duration; nature and purpose; types of data and data subjects; act only on documented instructions; confidentiality of staff; security measures (Art. 32); sub-processors only with authorisation, with the same terms passed on; help with data-subject requests and breaches (notify the client without undue delay; aim for 24–48 h); delete or return data at the end; audits and information. Template: `skills/business-ops/templates/dpa.md`.
