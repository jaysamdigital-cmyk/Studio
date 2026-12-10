---
name: longform-to-shorts
description: Turn long-form video (podcasts, webinars, YouTube videos, talks, interviews) into vertical Shorts, Reels and TikToks. Ranks candidate clips from a word-timed transcript (complete sentences, strong hooks, no filler or sign-offs, no back-references), then trims, reframes to 9:16, burns styled captions, normalises loudness and makes review contact sheets, versioned. Use for clipping, repurposing, "make shorts from this video".
---

# Long-form to Shorts

Pipeline: **transcribe → find → human picks → make → review → polish → deliver**.

```bash
CAP=skills/captions/scripts; SH=skills/longform-to-shorts/scripts/shorts.py
python3 $CAP/transcribe.py episode.mp4 --out work/words.json                # word timings (run where Whisper models are available)
python3 $SH find work/words.json --count 5 --min 15 --max 55 --out work/moments.json   # + moments.md to read
# Read moments.md: drop clips that need earlier context, are inaccurate out of context, or have a weak first line. Edit start/end if needed.
python3 $SH make episode.mp4 work/words.json work/moments.json --name acme_ep12 --outdir renders/acme --brand clients/acme/brand.json
python3 $SH make episode.mp4 work/words.json work/moments.json --only clip02 --mode blur   # wide shots / two-person framing
VISION_PYTHON=~/.venvs/vision/bin/python python3 $SH make ... --mode track          # crop follows the speaker's face
```
Outputs `renders/<name>_clipNN_v1.mp4` (never overwritten; reruns become `_v2`), plus `_work/clipNN_review/contact_sheet.jpg`. Look at every sheet before delivering.

## How clips are ranked (`find`)
Candidates are runs of whole sentences of the target length, scored on: hook words or a question in the first line; a short first line; words per second (pace); concrete numbers; a clean ending. Penalised: opening on filler ("so", "and", "um") or a back-reference ("this", "that", "it"), and any filler or sign-off sentence inside ("let me grab...", "that's it", "thanks for watching"). Non-overlapping, at least 5 s apart. Scores rank; a person decides.

## Make it good (after `make`)
- First 1–2 s must work muted: hook line on screen, face or product visible. Add a text hook with `video-edit text` if the spoken one is weak.
- Talking head: `--mode track` (crop follows the main face; needs `opencv-python-headless` in `VISION_PYTHON`), or `--mode crop` (centre) when the speaker never moves. Two people both on screen: `--mode blur` or split-screen (backlog).

## Speaker tracking (`scripts/track.py`)
```bash
uv venv -p 3.12 ~/.venvs/vision && VIRTUAL_ENV=~/.venvs/vision uv pip install opencv-python-headless
~/.venvs/vision/bin/python skills/longform-to-shorts/scripts/track.py auto clip.mp4 clip_916.mp4 [--aspect 9:16|4:5|1:1]
# or: track clip.mp4 --out track.json  (inspect/edit cx values)  then  render clip.mp4 track.json out.mp4
```
OpenCV YuNet face detector (MIT, ~230 KB, downloaded once to `~/.cache/studio/`, sha256-checked). A virtual camera with a dead zone (face may move within the middle 30% of the crop without a pan), eased follow (`--follow 0.35` s), snap on shot cuts and on the first face, and a 1.5 s rule before switching to a different, bigger face. No face → the camera holds. Coverage under 50% prints a warning: use `--mode blur` for that clip. Moving crop applied with ffmpeg `sendcmd` (one value per frame), audio copied.
- Captions: `pop` for energetic, `clean` for corporate; edit `words.json` with `captions fix` for names and brand terms before `make`.
- Add SFX on cuts and emphasis (`audio-post sfx` with the CC0 library) and a music bed under speech (`video-edit music --duck`).
- Keep meaning intact: never cut a sentence so it says something the speaker didn't mean. Get client approval for claims.
- 9:16 safe zones (motion-craft): nothing important in the bottom fifth or right edge.

## Tested
Synthetic 65 s talk with planted filler and outro: `find` chose the three real points and skipped filler/sign-offs; `make` produced 1080x1920, -14 LUFS, captions with no overlaps, review sheet checked visually (this test also found and fixed a 50 ms caption overlap in `captions`).

Tracking: synthetic 9 s 1920x1080 clip (public-domain NASA portrait sliding 1200 px, then a hard cut to a new background with the face on the other side): face found in 100% of samples, camera eased with the face, snapped at the cut; face in frame in all reviewed frames.

## Limitations / backlog
- Tracking follows the biggest face, not the one talking: two-person shots that alternate need active-speaker detection (mouth movement / audio, backlog) or `--mode blur`.
- Ranking is text-only (no audio energy or visual interest yet).
- Transcription needs Whisper models (blocked in the cloud sandbox; run locally).
