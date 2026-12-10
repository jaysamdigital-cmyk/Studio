Source: https://github.com/leonxlnx/taste-skill
Path: skills/taste-skill (imported as design-taste-frontend, its skill name)
Commit: 952435f63acece7d2fcb4b4d3c1786c1c43603e0
Imported: 2026-12-10. Text and code copied unmodified; 104 media files left out (the bundled stock photos in assets/photos/img and renders over 150 KB). scripts/photos.mjs re-fetches photos from Wikimedia Commons / Picsum (Unsplash) with credits when needed (network).
Licence: MIT (see LICENSE). Photos it fetches carry their own licences (Unsplash, CC0, CC BY, CC BY-SA): keep the credit line it writes and record them in the client's CREDITS.md.
Cautions: the SKILL.md registers a Stop hook that runs scripts/gate.mjs (local browser check of the build). start.mjs deals Google Fonts pairings: self-host fonts for UK/EU clients (GDPR).
