---
name: image-gen
description: When and how to use AI image generation (OpenAI gpt-image, Google Gemini image/Imagen, Adobe Firefly, FLUX, Stable Diffusion via ComfyUI) for client work. Covers choosing between AI, photography, 3D and stock, matching provider to job, the brief and prompt pattern, costs, model licences, ownership, EU AI Act labelling and client disclosure. Includes a tool that logs every AI asset, decides whether a label is needed, checks delivery folders for unlogged AI images and provenance metadata, and estimates cost. Use before generating, quoting or delivering any AI image.
---

# Image generation

Every API here is **paid** and needs the client's or agency's approval for the spend, plus their account (CLAUDE.md). Nothing in this skill calls a paid API. Licence, ownership and labelling details, with sources, are in `references/legal.md`.

## Should this be AI at all?
| Job | Use | Why |
|---|---|---|
| Real product, food, property, before/after, team photos | **Photography**, or a 3D render from real CAD (`blender-3d`) | An AI image of the real thing can mislead (ASA/FTC) and may need a label in the EU |
| Logo, brand mark, icon set | **Human vector design** (`brand-kit`). AI for mood boards only | Raw AI output may not be ownable and is hard to trademark |
| Concepts, mood boards, storyboards, pitch visuals | **AI**, cheapest tier | Fast and disposable. Mark them "concept" |
| Backgrounds, textures, abstract or illustrative scenes, ad variations | **AI** plus human finishing | Low risk when clearly illustrative |
| Packshot on a new background | Real packshot → `cutout` → AI or 3D background | The product stays real. Log it as partially AI-modified |
| People in ads | Licensed stock or a shoot. AI people only if clearly illustrative, never a real person or public figure | Likeness rights; realistic people need a label in the EU |

## Picking a model (prices are indicative, as of 2026-12-10; see `examples/prices.yaml`)
- **Text in the image, layouts, edits from reference images:** OpenAI gpt-image or Google Gemini image. These follow instructions best, but small type still needs checking.
- **Client wants legal cover:** Firefly on an **enterprise** plan (Adobe-trained models only), Gemini or Imagen on **Vertex AI** (generally available models), or the OpenAI API with Copyright Shield. Check the current exclusions in each provider's terms.
- **High volume and cheap, or local and private:** FLUX.1 [schnell] or FLUX.2 [klein] (Apache-2.0) in ComfyUI on a GPU machine. ComfyUI is GPL, but your images aren't. FLUX.2 [dev] needs a paid BFL licence for business use. Stable Diffusion 3.5 is free below $1M organisation revenue.
- **No GPU in this cloud container:** local generation means the client's or agency's GPU box (install approval) or a hosted API.

## Workflow
1. **Brief:** goal, format and size (`social-graphics sizes`), brand colours and type from `brand.json`, markets (EU?), AI allowed? (yes, concepts only, or no). Record it in `clients/<c>/brief.md`.
2. **Estimate and approve:** `python3 scripts/ai_asset_log.py estimate gpt-image-high --images 6 --variants 4`. Get approval for the spend.
3. **Prompt pattern:** subject, setting, composition and camera, light, style, brand colours (hex), what to leave out, aspect ratio. Keep a seed or reference image so you can regenerate. Don't use living artists' names or brand or IP names; describe the technique instead.
4. **Finish by hand:** retouch, real typography (never rely on AI text in finals), composite onto real product shots, and resize with `social-graphics`. Human work makes the asset stronger and easier to own.
5. **Log every kept asset:**
   `python3 scripts/ai_asset_log.py add final.png --log clients/<c>/AI-LOG.csv --client <c> --provider openai --model gpt-image --plan API --prompt "..." --human-edits "retouch, type" [--realistic --real-person --real-place --partial --no-eu]`
   The log records whether a label is needed and suggests the disclosure text.
6. **Before delivery:** `python3 scripts/ai_asset_log.py check deliver/ --log clients/<c>/AI-LOG.csv` fails on AI images that aren't logged (it detects C2PA or IPTC AI markers). Add `--strict` to require every image to be logged. Keep C2PA/IPTC metadata. Don't strip it. Add the visible label where the log says `required`, and use the platform's AI disclosure setting in ads.
7. **Look at it** (CLAUDE.md): check hands, text, product accuracy and brand colours. Score it out of 10 and redo anything under 8.

## Client disclosure
Put the AI clause from `references/legal.md` §4 in the SOW. Share the AI log on request. Never present AI output as photography of the real product, place or person.

## Tested
- `ai_asset_log.py` add, label, check (`--strict`) and estimate, run on fixtures: a plain PNG, a PNG with the IPTC `trainedAlgorithmicMedia` marker, and a JPEG with C2PA/JUMBF bytes.
- The provenance check is a byte-marker heuristic, not a C2PA signature check. Use `c2patool` (MIT/Apache) for that, which needs install approval.
- No paid API was called.
- **Prices and terms are from third-party trackers and need checking** on provider pages before quoting.
