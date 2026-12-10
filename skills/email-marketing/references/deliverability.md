# Deliverability and compliance notes

## Sending-domain setup (do once per client)
- **SPF**: exactly one `v=spf1` TXT record, ending in `~all` or `-all`, with 10 DNS lookups or fewer (`include`, `a`, `mx`, `exists`, `redirect` each count). Merge records when adding an ESP.
- **DKIM**: the ESP gives a selector (CNAME or TXT at `<selector>._domainkey`). Sign with the client's own domain, not the ESP's shared one.
- **DMARC**: start with `v=DMARC1; p=none; rua=mailto:dmarc@domain`. Read the reports (free tools: Postmark DMARC digests, dmarcian free tier). Move to `p=quarantine`, then `reject`, once every legitimate sender passes.
- **Gmail/Yahoo bulk-sender rules** (since Feb 2024; 5,000+ messages a day to Gmail): SPF and DKIM, DMARC (p=none at minimum) aligned with the From domain, one-click unsubscribe (RFC 8058 `List-Unsubscribe-Post`) honoured within 2 days, spam rate under 0.3% (aim for under 0.1%) in Google Postmaster Tools.
- Use a subdomain for marketing (`news.client.com`) so campaign reputation doesn't affect invoices and password resets.

## Warm-up and list hygiene
- New domain or IP: start with the most engaged subscribers and double the volume every few days over 2–4 weeks.
- Never buy lists. Remove hard bounces at once; sunset anyone who hasn't opened or clicked in 6 months (Apple Mail Privacy Protection inflates opens, so weight clicks).
- Use double opt-in for cold signup sources; it helps with consent records as well.

## Law (not legal advice; the client is the data controller)
- **UK/EU**: PECR + UK GDPR / ePrivacy. Consent for individuals, or the soft opt-in for existing customers buying similar products, with an opt-out at collection and in every email. Keep consent records.
- **US**: CAN-SPAM. Accurate From and subject lines, a physical postal address, a working unsubscribe honoured within 10 business days.
- **Canada**: CASL. Express consent, with records.

## Sending platforms (the client chooses and pays; we set up)
| Option | Licence / cost | Good for |
|---|---|---|
| Listmonk (self-hosted) + Amazon SES / Postmark | AGPL app; SES ~$0.10 per 1,000 | cheap high volume, technical clients |
| Mautic (self-hosted) | GPL | open-source automation |
| Brevo | freemium SaaS | small businesses, transactional + marketing |
| Mailchimp | freemium SaaS | familiarity, templates |
| Klaviyo | paid SaaS | e-commerce (Shopify) flows and segmentation |
All of them accept the HTML from `build`. For Klaviyo and Mailchimp, paste it as a custom HTML template and use their merge tags.

## Design rules that affect delivery
- Keep the text-to-image balance sensible, and never send a single-image email. Keep HTML under 102 KB (Gmail clips longer messages, hiding the unsubscribe link).
- Put the important message in live text, not in images (images are off by default in some Outlook setups).
- Dark mode: Gmail and Outlook apps invert colours on their own. Avoid transparent PNG logos with dark ink; add a light keyline or use a solid background.
