---
name: video-edit
description: Edit and deliver video with ffmpeg - reformat for any platform (9:16, 1:1, 4:5, 16:9 with blur-pad/crop/pad), trim, join with crossfades, Ken Burns slideshows from product photos, text overlays and CTAs, logos, burned subtitles, music beds with auto-ducking, two-pass loudness normalisation, platform export presets (Reels, TikTok, Shorts, YouTube, LinkedIn, X, broadcast), end cards, thumbnails/contact sheets, GIFs and speed changes. Use for any cutting, versioning, resizing or delivery of video.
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

Presets (`PLATFORMS`): youtube, youtube4k, reels, tiktok, shorts, story, feed (1:1), feed45 (4:5), linkedin, x, web (-16 LUFS), broadcast (25 fps, -23 LUFS). Exports are H.264 high, yuv420p, +faststart, AAC 48 kHz, loudness measured on the encoded file.

## Rules (see motion-craft)
- Never overwrite: name outputs `_v1`, `_v2`. No finished media in git.
- 9:16: keep text out of the bottom fifth and right edge (platform UI).
- Watch the contact sheet before delivering; score it out of 10, fix anything under 8.
- Music and SFX need a licence recorded in the client's CREDITS.md.

## Tested
`tests/test_video_edit.sh` builds synthetic sources and checks durations, sizes and loudness for every command (all pass with ffmpeg 6.1).

## Limitations
- No GPU encode presets (NVENC/VideoToolbox) yet; CPU x264 only.
- Jump-cut/silence removal lives in `audio-post silence`; auto-editor is on the backlog.
- Colour grading via LUTs (`lut3d`) not wrapped yet: backlog.
