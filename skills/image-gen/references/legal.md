# AI images: licensing, ownership, disclosure (as of 2026-12-10)

Decision support for account managers, **not legal advice**. Most sources below are secondary (law-firm notes, trackers,
vendor blogs) and some disagree; the primary text to check is linked where we have it. Re-verify before a contract.

## 1. Can we use the output commercially? (model licence)
| Route | Weights / service licence | Outputs | Agency notes |
|---|---|---|---|
| OpenAI gpt-image (API) | OpenAI terms | Assigned to the customer by the terms | Copyright Shield covers API customers (check current exclusions) |
| Google Gemini image / Imagen on Vertex AI | Google Cloud terms | Customer's | Generated-output indemnity for GA models on Vertex; not for free tiers. Imagen 4 reported deprecated on the Gemini API in Aug 2026: use the current Gemini image models |
| Adobe Firefly | Creative Cloud / enterprise terms | Customer's | IP indemnity only on eligible **enterprise** plans and only for Adobe-trained Firefly models (partner models in Firefly are excluded) |
| FLUX.2 [pro]/API (Black Forest Labs) | BFL API terms | Usable commercially | Paid per image |
| FLUX.2 [dev] self-hosted | FLUX Non-Commercial Licence | Model card says outputs may be used commercially, but **running** it for a business needs a paid BFL licence | Don't self-host [dev] for client work without the BFL licence |
| FLUX.2 [klein] 4B, FLUX.1 [schnell] | Apache-2.0 | Free commercial use | Best free/local option |
| Stable Diffusion 3.5 | Stability Community Licence | Commercial OK under $1M annual revenue (whole organisation); Enterprise licence above | Revocable on breach |
| SDXL | CreativeML Open RAIL++-M | Commercial OK, with use restrictions | Restrictions travel with derivatives |
| ComfyUI (the app) | GPL-3.0 | GPL doesn't cover images you make | Fine to use; don't paste its code into client deliverables |

Rule: the **model's** licence decides, not the UI. A LoRA/checkpoint from a community site carries its own licence; log it.

## 2. Who owns it? (copyright)
- **US:** purely AI-generated images are not protected by copyright (human authorship required; *Thaler v. Perlmutter*;
  US Copyright Office guidance). Human selection/arrangement and substantial human edits can be protected; the raw AI part cannot.
- **UK:** CDPA s.9(3) protects "computer-generated works" (author = the person who made the arrangements), but this is under government review.
- **So in contracts:** don't promise exclusive copyright in raw AI output. Assign "whatever rights we hold", list AI-made elements,
  and add human work (layout, retouching, typography, compositing) where ownership matters (logos, brand marks → avoid AI-only).
- **Trademarks/logos:** never deliver a raw AI logo as a brand mark; redraw it (vector, human-designed) so the client can register and own it.

## 3. Do we have to label it?
- **EU AI Act Art. 50(4)** (applies from **2 Aug 2026**) puts the duty on *deployers* (that includes agencies and clients publishing to an EU
  audience): disclose realistic AI images that resemble existing people, objects, places or events and could falsely appear authentic ("deep fakes").
  Clearly artistic/satirical work gets a lighter, non-intrusive disclosure. Light/colour correction is generally out of scope. A Commission
  Code of Practice on marking/labelling and EU icons ("AI-generated", "partially AI-modified") were reported in June 2026: check the Commission site.
  Art. 50(2) machine-readable marking is a *provider* duty (the generator), so keep provenance metadata (C2PA/IPTC) instead of stripping it.
- **Ads platforms:** Google (July 2026 update) auto-labels its own generative tools and asks advertisers to self-declare third-party AI;
  Meta applies "AI info" labels and requires disclosure for political/social-issue ads. Platforms' rules change often: check
  Google Ads policy and Meta Business Help Center before launch.
- **UK (ASA/CAP) and US (FTC):** no AI-specific label rule found, but misleading-advertising rules apply: an AI image must not exaggerate
  a product's real look or results (food, cosmetics, before/after, property). Beauty/cosmetic before-after: never AI.
- **Real people:** written consent/model release for any likeness; never generate public figures or celebrities.

## 4. Client disclosure (contract + brief)
Put in the SOW (business-ops `references/sow-template.md`):
> We may use generative AI tools for concepts and some final assets. We record each AI-generated asset (tool, model, date) and give you the log
> on request. AI-only elements may not be protected by copyright in some countries; we add human design work where ownership matters. We will
> label AI images where the law or the platform requires it. Tell us if you prefer no AI use.
Ask in the brief: allowed / concepts only / not allowed; markets (EU?); sector restrictions (health, finance, political).

## Sources
- EU AI Act text: Regulation (EU) 2024/1689, Article 50 (eur-lex.europa.eu); summaries: Lexology "Made with AI? The new labelling obligation from August 2026"; edenai.co; aiimagelabel.eu
- FLUX licences: huggingface.co/black-forest-labs/FLUX.2-dev (LICENSE.md, model card); help.bfl.ai licensing overview
- Stability: stability.ai/license
- Copyright: Penningtons Manches Cooper on *Thaler v Perlmutter* cert denial (Mar 2026); copyrightinformation.org summary of US Copyright Office guidance
- Indemnity: aiinsurancetracker.com/ai-vendor-indemnities; beri.net Firefly/Vertex/OpenAI comparison (verify against Adobe, Google Cloud, OpenAI terms)
- Ads: digitalapplied.com AI content labelling reference 2026; orisu.ai disclosure rules (verify against Google Ads and Meta help pages)
