---
name: voiceover
description: Local AI voiceover with Kokoro-82M (Apache-2.0), with no API cost and no cloud upload. 54 voices (US/UK English plus Spanish, French, Italian, Portuguese, Hindi, Japanese, Mandarin). Turns a script into one take with natural pauses, loudness-normalised as a VO stem, optionally transcribed to words.json for captions. Use for promo/explainer narration, ad variants, scratch VO for timing before a human read, and voice samples for a client to pick from.
---

# Voiceover (Kokoro TTS)

```bash
uv venv -p 3.12 ~/.venvs/audio && VIRTUAL_ENV=~/.venvs/audio uv pip install kokoro-onnx soundfile faster-whisper
PY=~/.venvs/audio/bin/python; T=skills/voiceover/scripts/tts.py
$PY $T voices                                              # list voice ids
$PY $T sample --out work/voices --prefixes ab              # one line per US/UK voice: let the client choose
$PY $T script work/vo_script.txt --out work/acme_vo.wav --voice bf_emma --words   # + acme_vo.words.json for captions
$PY $T say "Your first bag is free." --out work/tag.wav --voice am_michael --speed 1.05
```
Script file: paragraphs separated by blank lines (0.45 s gap, `--gap`), `[pause 0.6]` anywhere for a beat, `#` lines ignored.
Write numbers, URLs and brand names the way they should be said ("forty-eight hours", "northfield dot coffee"), then check them in the words.json.
Output: 24 kHz mono WAV, trimmed, -18 LUFS / -2 dBTP (a VO stem). Then: `audio-post duck` under music → `audio-post master --target social`.
Model files (~350 MB) download once from the kokoro-onnx GitHub releases to `~/.cache/studio/kokoro` and are sha256-checked.

## Rules
- AI voices are synthetic: say so where the platform or client requires it (TikTok/Meta AI-content labels, broadcast). Get client sign-off on the voice.
- No voice cloning of real people without their written consent (Kokoro doesn't clone; cloning tools such as Voicebox or Qwen3-TTS run on a local GPU and need that consent first).
- Pick from samples rather than describing: US `af_heart`, `af_bella`, `am_michael`; UK `bf_emma`, `bm_george` are good starting points.
- For hero spots, a human voice actor still wins. Use Kokoro for drafts, variants, explainers and internal videos.

## Tested
CPU (Ubuntu, kokoro-onnx 0.6.1, model v1.0): a 3-paragraph, 11 s promo script with a `[pause]` tag synthesised in ~6 s with `bf_emma`, measured -18.4 LUFS. Round trip through faster-whisper `small` gave back the script word for word (27 words, "48 hours" as digits).
