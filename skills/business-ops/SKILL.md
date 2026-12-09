---
name: business-ops
description: Run the agency's paperwork and client admin. Generates branded quotes, invoices (sequential numbering, VAT, ledger with paid/overdue tracking) and proposals with good/better/best options as PDFs from YAML; scaffolds new client folders (brief, checks.md corrections log, credits, access checklist, status) and a sales pipeline CSV; includes SOW, terms-of-business checklist and pricing playbook. Use for quotes, invoices, proposals, SOWs, contracts, onboarding a client, tracking payments.
---

# Business ops

Needs: Python 3 with PyYAML + Jinja2, Node with Playwright (Chromium) for PDF output.
Set up once: copy `examples/agency.yaml` next to your documents and fill in the agency's real details (bank details live only in this local file; keep it out of public repos).

```bash
B="python3 scripts/bizdocs.py"
$B quote quote.yaml --out docs                 # Q-<date>.pdf with acceptance block; valid 30 days
$B proposal proposal.yaml --out docs --stem northfield-proposal
$B invoice invoice.yaml --out docs --ledger invoices.csv   # ES-2026-0001, never reused
$B ledger --ledger invoices.csv                # issued / paid / overdue totals
$B ledger --ledger invoices.csv --paid ES-2026-0001
$B client northfield --name "Northfield Coffee Ltd" --root clients
```
YAML fields: see `examples/`. Line items: `desc`, `detail`, `qty`, `unit`, `rate`; document: `currency` (GBP/USD/EUR/...), `vat_rate`, `discount`, `payment_days`, `po`.

## Client folder (`clients/<slug>/`)
`brief.md`, `brand.json` (fill with brand-kit), `checks.md` (every correction becomes a DO/DON'T rule; read before each job), `CREDITS.md` (third-party asset licences), `access.md` (access via platform partner/user invites, never passwords), `status.md`, `assets/`, `renders/` (git-ignored). `_pipeline.csv` tracks stage, value and next action.

## Rules
- Quote → signed SOW (`references/sow-template.md`) → deposit invoice → work → final invoice.
- Documents are drafts until a human checks figures and sends them. Claude never sends invoices or signs anything.
- Contract material is a template, not legal advice (`references/terms-checklist.md`).

## Tested
Invoice totals (Decimal, VAT 20%, fractional hours), sequential numbering, paid marking, quote with discount, two-page proposal with recommended option, client scaffold refuses to overwrite. PDFs checked visually.

## Limitations / backlog
- No accounting sync. Free/open options to evaluate: Invoice Ninja (self-hosted, AAL licence), Akaunting (GPL), or Xero/QuickBooks/FreeAgent APIs (paid, OAuth).
- No e-signature; use the client's preferred tool or Docuseal (AGPL, self-hostable): backlog.
- Making Tax Digital / e-invoicing formats (UBL, Peppol) not covered.
