---
name: captions
description: Transcribe speech with word-level timing and produce styled, burned-in or sidecar captions for social and web video. Use for TikTok/Reels/Shorts animated captions (pop, karaoke, word-by-word), clean corporate subtitles, SRT/VTT accessibility files, and fixing mis-heard words (brand names) before burning in.
---

# Captions

Pipeline: **transcribe → fix words → build captions → burn in (or ship sidecar) → check frames**.

```bash
CAP=skills/captions/scripts
python3 $CAP/transcribe.py interview.mp4 work/words.json             # word timings (+ words.srt for review)
python3 $CAP/captions.py fix work/words.json --replace "Cloud Code=Claude Code" --replace "acme=ACME"
python3 $CAP/captions.py build work/words.json work/caps.ass --style pop --aspect 9:16 --brand brand.json
python3 skills/video-edit/scripts/vid.py subs interview_vertical.mp4 work/caps.ass renders/interview_captions_v1.mp4
python3 $CAP/captions.py srt work/words.json renders/interview.srt   # sidecar for YouTube/LinkedIn upload
python3 $CAP/captions.py vtt work/words.json site/media/interview.vtt  # web <track>
```

## Styles
| style | look | use for |
|---|---|---|
| `pop` | 2-3 word groups, active word in accent colour and scaled up | TikTok / Reels / Shorts talking heads |
| `karaoke` | full line, words fill with accent as spoken | lyric videos, explainers |
| `clean` | 3-5 words on a soft box, gentle fade | LinkedIn, corporate, ads with lots of on-screen info |
| `word` | one big word at a time | hype edits, trailers |

`--brand brand.json` (from the `brand-kit` skill) supplies `colors.text`, `colors.accent`, `fonts.display`. Override with `--color --accent --font --size --upper --max-words`.

## Rules baked in (keep them when hand-editing)
- Groups break at sentence ends, pauses ≥150 ms, or the word/character limit; only one group on screen at a time.
- Portrait: captions sit ~34% up from the bottom, clear of TikTok/Reels UI (bottom fifth and right edge are covered by buttons). Landscape: ~9% from the bottom.
- Use the speaker's **exact words**. If a word is uncertain, ask; never guess. Remove retakes from both picture and captions.
- Whisper invents words over silence/music: delete words that fall inside long silences or music-only sections.
- Fix brand names, product names and jargon with `fix` before building, and keep a per-client replacements list in the client folder.
- Fonts: the font must be installed on the rendering machine (libass uses fontconfig). `fc-list | grep -i <font>` to check.

## Transcription backends
`transcribe.py` tries, in order: **faster-whisper** (`pip install faster-whisper`; best CPU speed/accuracy, `--model small` or `medium` for client work, `large-v3` for final accuracy), **openai-whisper**, **whisper.cpp** (`--backend whisper-cpp --model ggml-base.en.bin`, the route Remotion's `@remotion/install-whisper-cpp` uses).
All download a model on first run (75 MB – 3 GB) from Hugging Face or OpenAI. Cloud sessions with restricted networks can't do that, so run transcription on a partner machine, or allow `huggingface.co` in the environment.

## Check before delivering
```bash
ffmpeg -ss 3 -i renders/x_v1.mp4 -frames:v 1 check.png   # look at a few frames: readable at phone width? covering faces?
```
Captions must not cover the face, must be readable at 360 px wide, and must never contain a word that wasn't said.

## Alternatives
- Remotion `@remotion/captions` + `createTikTokStyleCaptions()` when the whole edit is a Remotion composition (see the Motion-Studio repo's `caption-animation` and `remotion-captions` skills).
- Hosted APIs (AssemblyAI, Deepgram, OpenAI transcription) are faster for long content but send client audio to a third party: get client consent first.

## Transcription tested
faster-whisper 1.2.1 (`small`, int8, CPU) in a cloud session once Hugging Face hosts were allowed (`huggingface.co`, `us.aws.cdn.hf.co` and the xethub hosts): an 11 s voiceover came back word for word in ~7 s. `transcribe.py` passes decoded samples to faster-whisper because PyAV 19 breaks its file decoder (`metadata_errors` error).
