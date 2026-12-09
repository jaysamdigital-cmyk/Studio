# Outreach compliance notes (not legal advice)

Rules differ by country and change. Check with a qualified adviser before running campaigns at scale. Summary as researched Dec 2026:

| Region | Cold B2B email | Must include | Notes |
|---|---|---|---|
| UK (PECR + UK GDPR) | Allowed to **corporate** addresses (ltd, plc, LLP) under legitimate interests. Sole traders and partnerships count as individuals: need consent. | Who you are, valid contact address, easy opt-out | Keep a Legitimate Interests Assessment. Honour opt-outs; keep a suppression list. ICO enforces. |
| EU (GDPR + ePrivacy, national laws) | Varies: Germany and Austria effectively need prior consent even for B2B; France and Spain allow relevant B2B messages to professional addresses with opt-out. | Identity, opt-out, privacy notice link | Check the recipient's country. |
| US (CAN-SPAM) | Allowed (opt-out regime). | Accurate headers, non-deceptive subject, physical postal address, working opt-out honoured within 10 business days | State laws (e.g. California) add data-handling duties. |
| Canada (CASL) | Needs express or implied consent; implied if the address is **conspicuously published** and the message relates to the person's role. | Identity, contact info, unsubscribe | Strict, large fines. |
| Australia (Spam Act) | Consent needed; inferred consent if published + relevant to role. | Identity, unsubscribe | |

## Agency rules
1. Collect only business data the company published itself (website contact page, Companies House, Google Business Profile). No buying lists, no scraping LinkedIn (breaks its terms), no guessing personal emails.
2. One-to-one, personalised emails from a real mailbox. No bulk blasts from the agency's main domain; if sending volume, use a separate warmed domain with SPF/DKIM/DMARC.
3. Every message: who we are, why we're contacting them, a postal address, and a one-line opt-out. Record opt-outs in `suppression.csv` and check it before every send.
4. Max 3 touches (day 0, day 4, day 11), then stop.
5. Store leads in the CRM with source and date; delete data on non-responders after 12 months.
6. Phone: check the UK TPS/CTPS (or the national do-not-call list) before cold calls.

Sources to re-verify each year: ico.org.uk (PECR guidance), ftc.gov (CAN-SPAM guide), crtc.gc.ca (CASL), acma.gov.au.
