---
name: video-edit
description: Edit and deliver video with ffmpeg - reformat for any platform (9:16, 1:1, 4:5, 16:9 with blur-pad/crop/pad), trim, join with crossfades, Ken Burns slideshows from product photos, text overlays and CTAs, logos, burned subtitles, music beds with auto-ducking, two-pass loudness normalisation, platform export presets (Reels, TikTok, Shorts, YouTube, LinkedIn, X, broadcast), end cards, thumbnails/contact sheets, GIFs and speed changes, colour looks and LUTs (apply and export .cube), green-screen keying, stabilising, and auto-editor jump cuts with Premiere/Resolve/FCP timeline export. Use for any cutting, versioning, resizing or delivery of video.
---

# Video edit

One script, ffmpeg only: `python3 scripts/vid.py <command> -h`. Every command prints the ffmpeg line it runs; `--dry-run` prints without running.

| Task | Command |
|---|---|
| Inspect | `vid.py probe in.mp4` (duration, size, fps, codecs, integrated loudness) |
| Resize for a platform | `vid.py reformat in.mp4 out.mp4 --platform reels --mode blur` |
| Cut | `vid.py trim in.mp4 out.mp4 --start 3.2 --end 18` |
| Join | `vid.py concat a.mp4 b.mp4 c.mp4 --out joined.mp4 --xfade 0.5 --transition fade` |
| Photos → ad | `vid.py slideshow p1.jpg p2.jpg p3.jpg --out ad.mp4 --platform reels --per 2.5` |
| Title / CTA | `vid.py text in.mp4 out.mp4 --text "Order today" --start 8 --position lower-third --box black@0.5` |
| Logo | `vid.py overlay in.mp4 logo.png out.mp4 --position tr --scale 0.12` |
| Subtitles | `vid.py subs in.mp4 captions.srt out.mp4 --boxed` (styled `.ass` from the `captions` skill is better) |
| Music bed | `vid.py music in.mp4 track.mp3 out.mp4 --duck` |
| Loudness | `vid.py loudnorm in.mp4 out.mp4 --lufs -14` |
| Deliver | `vid.py export master.mp4 final_reels_v1.mp4 --platform reels` |
| End card | `vid.py endcard in.mp4 card.png out.mp4 --seconds 3` |
| Review | `vid.py thumbs in.mp4 review/ --count 9` then look at the contact sheet |
| GIF / speed | `vid.py gif in.mp4 out.gif --width 600`; `vid.py speed in.mp4 out.mp4 --factor 1.5` |
| Colour look | `vid.py grade in.mp4 out.mp4 --look film --strength 0.7` (clean, warm, cool, teal-orange, film, punchy, muted, bw) |
| Client / camera LUT | `vid.py grade in.mp4 out.mp4 --lut slog3_to_709.cube` (log footage: apply the maker's conversion LUT first) |
| Give an editor our look | `vid.py lut acme_film.cube --look film` (33-point .cube for Premiere/Resolve/FCP) |
| Green screen | `vid.py key talent.mp4 out.mp4 --bg set.jpg` (or a video, or `--bg '#14213D'`; `--screen blue`) |
| Handheld shake | `vid.py stabilize in.mp4 out.mp4` (light shake only) |
| Jump cuts + editable timeline | auto-editor (below) |

Presets (`PLATFORMS`): youtube, youtube4k, reels, tiktok, shorts, story, feed (1:1), feed45 (4:5), linkedin, x, web (-16 LUFS), broadcast (25 fps, -23 LUFS). Exports are H.264 high, yuv420p, +faststart, AAC 48 kHz, loudness measured on the encoded file.

## Jump cuts with auto-editor (Unlicense)
```bash
uv tool install auto-editor        # or: uv venv ... && uv pip install auto-editor
auto-editor talk.mp4 --margin 0.2s --no-open --progress none -o talk_cut_v1.mp4         # silences removed
auto-editor talk.mp4 --margin 0.2s --export premiere -o talk_cut.xml                     # Premiere timeline
auto-editor talk.mp4 --margin 0.2s --export resolve -o talk_cut.fcpxml                   # DaVinci Resolve
auto-editor talk.mp4 --margin 0.2s --export final-cut-pro -o talk_cut.fcpxml             # Final Cut Pro
auto-editor screen.mp4 --edit motion:threshold=0.02 -o screen_cut.mp4                    # cut still screen-recording sections
```
Export a timeline when a human editor will polish the cut: the cuts arrive as editable clips, not baked in. `--margin 0.2s` keeps breaths natural; use 0.1s for punchy social and 0.3s for interviews. `audio-post silence` is the no-install fallback (baked cuts plus a JSON cut list).

## Grading notes
- Looks are ffmpeg filter chains of our own (no third-party LUT licences); `lut` exports them as .cube files, which match the ffmpeg look within ~1.4/255 on average.
- Grade before adding titles and graphics (layer order in studio-router). Match shots first, then apply the look. Check skin tones on the contact sheet.
- Only use LUTs the client owns or that are licensed for commercial use, and note them in CREDITS.md.
- Chroma key: light the screen evenly and keep talent 1.5 m from it. If edges fringe, raise `--similarity` in 0.02 steps; if hair disappears, lower `--blend`. For spill on skin, raise `--despill`.

## Rules (see motion-craft)
- Never overwrite: name outputs `_v1`, `_v2`. No finished media in git.
- 9:16: keep text out of the bottom fifth and right edge (platform UI).
- Watch the contact sheet before delivering; score it out of 10, fix anything under 8.
- Music and SFX need a licence recorded in the client's CREDITS.md.

## Tested
`tests/test_video_edit.sh` builds synthetic sources and checks durations, sizes and loudness for every command (all pass with ffmpeg 6.1).
Session 2, on the CC0 coffee photo and a public-domain portrait: 4 looks and a 50% strength mix reviewed side by side (teal-orange contrast reduced after it clipped highlights); exported warm.cube re-applied with `--lut` matched the look (mean difference 1.4/255). Green-screen key over a photo and a colour: 0% green pixels left, clean edges. Stabilize: synthetic shake 6.0 → 3.0 px/frame. auto-editor 31.12: 10.3 s clip with two pauses → 7.0 s; Premiere XML and Resolve FCPXML written.

## Limitations
- No GPU encode presets (NVENC/VideoToolbox) yet; CPU x264 only.
- Stabilize uses ffmpeg `deshake` (about 50% shake reduction). This ffmpeg build has no vid.stab; for real handheld footage use an ffmpeg with libvidstab (`vidstabdetect`/`vidstabtransform`), Resolve, or Blender's tracker.
- Keying is chroma only (ffmpeg); for no-screen subject separation use the `cutout` skill's `video` mode.
