# Studio agency rules (read every session)

## Before work
- Read `PROGRESS.md` (where we are) and, for client work, `clients/<client>/checks.md` (past corrections) and `brief.md`.
- Use the matching skill in `skills/`. If none fits, check `BACKLOG.md` and `docs/ecosystem.md` before inventing a new approach.

## Approvals (ask first, every time)
- Installing software, adding MCP servers or third-party skills (vet them with `skills/mcp-setup`).
- Anything that costs money: paid APIs, stock, ad spend, paid generation, domains.
- Anything outward-facing: publishing posts, sending emails/invoices/proposals, deploying to production, enabling ads, changing DNS.
- Changing a client's live system. Prefer drafts, PAUSED campaigns, preview deploys.

## Credentials
- Never in git, chat, docs or logs. Use environment variables / secret managers, referenced as `${VAR}`.
- Client access via platform user/partner invites, not shared passwords.
- If something needs authentication or manual setup: document the requirement in PROGRESS.md and move on to other work.

## Third-party tools
- Telemetry off by default: `DO_NOT_TRACK=1` (HyperFrames also `HYPERFRAMES_NO_TELEMETRY=1`, Blender MCP `DISABLE_TELEMETRY=true`). Skip any skill step that "sends a usage note".
- Pin CLI versions (`npx hyperframes@0.10.29`); pass `--skip-skills` to `hyperframes init`.
- Skills named after real creators or brands (Kurzgesagt, Minecraft, Dan Koe, Zack D. Films): use the technique only, never their names, characters or assets.

## Media and files
- No finished media in git (renders, audio, video, PSDs). Deliver directly to the client; keep source in the client's storage (R2/drive).
- Never overwrite renders: `name_v1`, `name_v2`.
- Record every third-party asset (music, SFX, stock, fonts) with its licence in `clients/<client>/CREDITS.md`. Real CC0/licensed SFX only; don't synthesise SFX in code.

## Quality
- Follow `skills/motion-craft` for any moving image; `web-qa` + `seo-audit` before any site launch; WCAG AA contrast for text.
- Look at what you made (contact sheet, screenshot, PDF render) before calling it done. Score out of 10; fix anything under 8.
- 9:16: keep text and key subjects out of the bottom fifth and right edge.
- Every piece of client feedback becomes a DO/DON'T line in that client's `checks.md`.

## Licences
- Prefer MIT/Apache/BSD. GPL/AGPL tools are fine to *use*; don't paste their code into proprietary deliverables.
- Never copy source-available / no-redistribution material into this repo (e.g. Motion-Studio's `mia-motion-graphics`).

## Keeping the library alive
- New or changed skill → update `CATALOG.md`, run `bash tests/run_all.sh`, log the session in `PROGRESS.md`, move finished items out of `BACKLOG.md`.
