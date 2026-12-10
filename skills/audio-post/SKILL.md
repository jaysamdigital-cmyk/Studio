---
name: audio-post
description: Audio post-production for video, podcasts and ads. Clean voice recordings, master to platform loudness (social -14 LUFS, podcast -16, broadcast -23), measure LUFS/true peak, cut silences from talking heads, estimate BPM/beat grids to cut video on the beat, duck music under voice, and place real sound effects at cue times. Use whenever audio is recorded, mixed, measured or delivered.
---

# Audio post

```bash
A="python3 skills/audio-post/scripts/audio.py"
$A voice raw_vo.wav vo_clean.wav                     # HPF, denoise, de-ess, EQ, compression, -18 LUFS
$A silence talking_head.mp4 --out tight.mp4 --json cuts.json   # jump-cut silences >0.45 s
$A beats music.mp3 --out beats.json --fps 30          # BPM + beat times + beat frames for editing
$A duck vo_clean.wav music.mp3 mix.wav --music-db -12 # music dips under speech
$A sfx cues.json sfx_mix.wav --bed mix.wav --frame-late   # real SFX, peaks aligned to cue times
$A master final.mp4 final_master.mp4 --target social  # two-pass loudnorm + true-peak limiter
$A measure final_master.mp4 --target social           # verify on the ENCODED file
~/.venvs/stems/bin/python skills/audio-post/scripts/stems.py split song.mp3 --out stems      # vocals/drums/bass/other
~/.venvs/stems/bin/python skills/audio-post/scripts/stems.py split interview.mp4 --two vocals # voice vs everything else
```

## Stem separation (`scripts/stems.py`, Demucs v4)
Setup: `uv venv -p 3.12 ~/.venvs/stems && VIRTUAL_ENV=~/.venvs/stems uv pip install demucs==4.0.1 soundfile` (pulls PyTorch; on a laptop prefer the CPU build: `uv pip install torch --index-url https://download.pytorch.org/whl/cpu`, ~10x smaller). Weights come from dl.fbaipublicfiles.com on first run.
The wrapper reads audio with ffmpeg and writes with soundfile, so the `demucs` CLI's broken torchaudio save (needs torchcodec) doesn't matter. Uses: isolate dialogue from a music bed, make instrumentals, drums for beat cutting. Only process audio the client has rights to.
Tested: voice + CC0 room tone/typing at equal loudness, 10 s → vocals 15.5 dB SDR (raw mix -7.6 dB), background 20.8 dB, ~8 s on CPU.

## Delivery targets
| target | LUFS | true peak | use |
|---|---|---|---|
| social / youtube | -14 | -1 dBTP | Reels, TikTok, Shorts, YouTube |
| podcast / web | -16 | -1 dBTP | Spotify/Apple podcasts, site video |
| voiceover | -18 | -2 dBTP | stems handed to an editor |
| broadcast | -23 | -2 dBTP | EBU R128 TV (US ATSC A/85 is -24) |

Always measure the **encoded** deliverable: AAC/MP3 add ~0.5-1 dB of peak. `master` puts a limiter 1 dB under the ceiling for this reason.

## Craft rules (learned from real edits; see also the `motion-craft` skill)
- Don't synthesise sound effects with sine/noise in code for client work: it sounds cheap. Use real recordings from CC0/royalty-free libraries (see `references/sound-sources.md`).
- Few, exact effects, each caused by something on screen: whoosh on a fast move/cut, click on a real click, pop on a badge, one riser→impact per film. Rotate takes of repeated sounds.
- Land each SFX peak one frame after its picture (`--frame-late`). Hits sit 3-6 dB over music.
- Biggest moment = contrast: a few frames of near-silence before it, long tail after.
- Music under a voice: around -12 to -18 dB relative (≈0.14 linear), or use `duck`.
- Beat grid: frame = round(beat_time × fps), computed from the beat index; never accumulate rounded beats (drift). Cut on beats, change layout on bars (every 4 beats).
- Denoise gently (`--denoise 8-15`). Heavy denoise makes voices watery; re-record if the source is bad.
- `beats` is a lightweight estimator (spectral flux + autocorrelation, tested on click tracks to ±0.1 BPM / ±10 ms). For songs with weak percussion, check against the music's stated BPM and pass `--bpm` to only fit the phase.

## Silence cutting
`silence` keeps 0.12 s padding around speech so cuts don't clip words. Tune `--db` (room noise floor, -35 to -45) and `--min` (shortest pause removed). Review `cuts.json` before cutting client interviews, and keep the original. For heavier jump-cut editing, [auto-editor](https://github.com/WyattBlue/auto-editor) (Unlicense, `pip install auto-editor`) exports cut lists to Premiere/Resolve/FCP XML.

## Not covered here (use other tools)
- Voice cloning/TTS: ElevenLabs (paid API) or local Piper TTS (MIT; models on Hugging Face). Get written consent before cloning anyone's voice.
- Music generation (Suno, Udio, Stable Audio): check each service's commercial licence per plan before using in client work.
- Stem separation: Demucs (MIT, `pip install demucs`, downloads models).

## Bundled CC0 sound effects (`sfx/`)
109 CC0 sounds (Kenney + Freesound) in 12 categories: whoosh, pop, click, ding, impact, riser, transition, glitch, tick, typing, ui-blip, ambience. `sfx/kit/` holds the default pick per category; `sfx/library.json` lists every file with author and source; `sfx/CREDITS.md` is ready to paste into a client's CREDITS.md.
Cue by category instead of path: `[{"t": 0.5, "sfx": "whoosh"}, {"t": 1.5, "sfx": "pop", "gain_db": -4}]` → `$A sfx cues.json out.wav`. Previews are compressed OGG: for hero work download the original from the source page.

