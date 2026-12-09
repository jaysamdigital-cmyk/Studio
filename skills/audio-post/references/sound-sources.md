# Sound effects and music sources (licence-checked)

| Source | Licence | Notes |
|---|---|---|
| Kenney audio packs (kenney.nl) | CC0 | UI clicks, impacts, interface sounds. No credit needed. |
| Freesound.org with the CC0 filter | CC0 per file | Check each file's licence; CC-BY needs credit; avoid CC-BY-NC for client work. |
| Sonniss GameAudioGDC bundles | Royalty-free, commercial use allowed | Large pro libraries released yearly; read the bundle EULA. No redistribution of raw files. |
| BBC Sound Effects | RemArc licence: personal/educational/research only | **Not for commercial client work** unless licensed via Pro Sound Effects. |
| YouTube Audio Library | Free for YouTube videos; some tracks need attribution | Check per track; usage outside YouTube is not guaranteed. |
| Pixabay Music/SFX | Pixabay Content License | Commercial OK, can't sell the audio as-is; Content ID claims are possible. |
| Epidemic Sound / Artlist / Musicbed | Paid subscription | Licence per plan; client-use rules differ. Record the licence ID per project. |

Rules
- Record every third-party audio file and its licence in the project's `CREDITS.md`.
- Never commit large audio libraries to the skills repo; keep them in a shared drive or R2 bucket (see `cloudflare-deploy`).
- The Motion-Studio repo ships a small CC0 SFX set in `.claude/skills/sound-effects/sfx/` (Kenney + Freesound CC0) organised by role (whoosh, impact, riser, pop, click, ui-blip, transition, ding).
