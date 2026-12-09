---
name: motion-craft
description: The agency's creative quality rules for any moving-image work (motion graphics, ads, social video, 3D animation, edits): numeric specs for timing, easing, typography, transitions, captions, sound and framing, the list of "looks AI-generated" defaults to avoid, and the review/scoring procedure before delivery. Read before planning or reviewing any video, whatever tool renders it.
---

# Motion craft

Tool-agnostic rules. A client's brand guidelines or an approved reference always win over these defaults.
Sources: distilled from the partner Motion-Studio workspace (`notes/craft.md`, `notes/checks.md`), which in turn measured HyperFrames' references (HeyGen, Apache-2.0), plus corrections from real client feedback.

## 1. Brief → spec (numbers, not adjectives)
Before building, ask: purpose, placement/format, length, exact words, feeling, sound? Then write a spec where every adjective becomes a number:
- *premium* → a material with numbers (roughness, highlight), slow arcs; *modern* → a camera move and a type system; *clean* → a grid, margins, one accent word per shot; *dynamic* → cuts on the beat; *playful* → springs with damping 0.45-0.6; *cinematic* → a lens, a key light, ~6% vignette, film grade.
- One line per shot: frame range, hero move, what's read, sound, hand-off to the next shot.
- Keep all words, colours, fonts and timings in one config file so a change is one line.
- From a style reference take the **grammar** (type, palette, pacing, how things enter/exit), never its content, logos or characters.
- Show 3 key stills for approval before rendering the full piece.

## 2. Timing and easing
- Fast moves 0.3-0.6 s. One move = one tween.
- Ease by role: arrivals ease-out with a long tail (expo/quart); camera moves and colour floods ease in-out; exits accelerate (ease-in). Linear only for rotation and progress bars. Using one ease-out on everything is what makes motion feel generated.
- Exits 40-50% shorter than entrances.
- Springs: damping 1.0 none, 0.7-0.85 premium, 0.4-0.6 playful, <0.3 cartoon. Position/scale may bounce, opacity/colour never.
- Overlap: start the next element when the previous is 30-50% done. Stagger letters 1 frame, words 60-120 ms, list items 40-80 ms.
- Secondary motion travels 50-70% as far as the hero move and starts 100-200 ms after it. One hero move per shot.
- Motion blur at the fastest frame: 6-12 px on text, 15-20 px full-frame.

## 3. Type and holds
- A landed title is dead still: no drifting, breathing or slow scaling.
- Hold a line 0.5 s + 0.3 s per word; the last line ≥ 2 s. Exit with a 0.13-0.25 s blur/fade.
- Titles 4-9% of frame height; secondary 2.5-4%; hero words can fill 60-90% of width. Readable text ≥ 28 px at 1080p. Too many words: cut words, never shrink type.
- One accent-coloured word per line, and it must carry meaning.
- Vary entrances within a film (per-word blur-in, grey→ink, per-letter for names, behind-subject, slot-machine).

## 4. Rhythm and transitions
- Something new every 2-4 s; >3 s with nothing changing is a dead stretch. Montages cut every 0.13-0.8 s; demos may hold a framing 7-10 s while the UI acts.
- Beat grid: frame = round(index × fps × 60 / BPM). Cut on beats, change layout on bars, land the payoff on a strong beat. Hold 0.3-0.75 s before a payoff.
- The first frame is the thumbnail: never empty.
- Use 3-5 transition kinds per film, each **caused** by something on screen (zoom through an element, object grows into the next scene, morph container, carried object, colour flood 0.4 s, whip 0.13-0.3 s, iris from a click, dip cut). At most a third of changes are hard cuts. Cut at the fastest frame with matched direction/speed.

## 5. Framing and formats
- The hero fills ≥ 40% of the frame. A small object centred in an empty frame is not a shot.
- 9:16: keep words and key visuals out of the bottom fifth and the right edge (platform UI). Re-compose for vertical; never squash or letterbox a wide master without design.
- Products: fill 60-80% of frame, low grazing angles, let parts crop past the edges, slow constant arcs, real materials (stitching, knit, foam, metal), not flat colour bands.
- 3D: designed camera moves, atmosphere (haze, volumetric light, dust), floor reflections, depth of field, film grade. Hide the lights (no visible hotspots or light shapes on the floor). Infinite cyclorama so there's no horizon line. Prefer a licensed real model over modelling a product from primitives.
- Real logo files only; never redraw a logo.

## 6. Captions
2-3 words per group for high energy, 3-5 conversational, 4-6 calm; break at sentence ends or pauses ≥150 ms; one group at a time; never over a face; portrait captions ~600-700 px from the bottom (1920 tall), landscape 80-120 px. Exact spoken words only. (Implemented in the `captions` skill.)

## 7. Sound
Anything over ~15 s that tells a story gets music and a few real (not synthesised) effects, each caused on screen; peaks land one frame after the picture; hits 3-6 dB over music; music under voice ≈ -17 dB; deliver -14 LUFS / ≤ -1 dBTP measured on the encoded file. (Implemented in `audio-post`.) If you can't listen, say "measured, not heard".

## 8. Defaults that look AI-generated (avoid unless the brand uses them)
Dark void with small floating things; glow, bloom, neon, lens flares and particles as decoration; purple/blue or mesh gradients; glass cards; everything centred; everything fading and sliding up; every scene entering the same way; text moving while being read; breathing/pulsing loops in place of motion; bounce on UI; click rings; HUD brackets and frame borders as decoration; the same whoosh on every cut; flat "PS2" real-time 3D for hero shots.

## 9. Review before delivery (mandatory)
1. Contact sheet of the whole piece + full-size stills at every cut and at the key moments (`video-edit thumbs`).
2. Describe each key frame in one sentence as a stranger would; anything needing explanation is P0.
3. Check: reads as what it is; subject separates from background; framing; timing for a first-time viewer; readable at 360 px width; loudness/peak measured.
4. Score layout, timing, readability, polish out of 10. Fix anything under 8 before calling it done.
5. Write issues as `t=4.2s · where · problem → exact change`, ranked P0 (breaks the read) / P1 (weakens) / P2 (polish). Fix P0 first: text, then timing, then detail. If it feels busy, remove a third of the motion.
6. Delivery note: creative calls made, what was measured vs only looked at, the weakest shot, what nobody checked.

## 10. Learning loop
- When a client or partner corrects something, add a DO/DON'T line to that client's `clients/<client>/checks.md` (or the project's `notes/checks.md`) and read it before every render.
- After each finished video add one line to the portfolio log: look, technique, best seconds, what to reuse, pitfalls.
- Never overwrite renders (v1, v2, v3); keep originals untouched.
