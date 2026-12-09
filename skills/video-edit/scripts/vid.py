#!/usr/bin/env python3
"""vid.py - agency video toolkit on top of ffmpeg (no other dependencies).

Every command prints the ffmpeg command it runs (use --dry-run to only print).
Run `vid.py <command> -h` for options.

  probe       Show duration, resolution, fps, codecs, loudness
  reformat    Convert aspect ratio for a platform (blur-pad, crop or pad)
  trim        Cut a segment (frame-accurate re-encode)
  concat      Join clips, optional crossfade transitions
  slideshow   Ken Burns video from still images (great for ads from product photos)
  text        Burn a title / lower-third / CTA text overlay for a time range
  overlay     Add a logo/watermark image
  subs        Burn subtitles (.srt/.ass/.vtt) with brand styling
  music       Add a music bed: fades, auto-ducking under speech, loudness target
  loudnorm    Two-pass EBU R128 loudness normalisation (social -14, broadcast -23)
  export      Platform presets (youtube, reels, tiktok, shorts, feed, feed45, linkedin, x, story, web)
  endcard     Append an end card (image or video) with a crossfade
  thumbs      Contact sheet + N thumbnails for review / cover choices
  gif         High-quality GIF (palette) for email/web
  speed       Speed ramp a clip (video+audio)
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile

DRY = False

PLATFORMS = {
    # name: (w, h, fps, max_bitrate, audio_lufs)
    "youtube": (1920, 1080, 30, "12M", -14),
    "youtube4k": (3840, 2160, 30, "45M", -14),
    "reels": (1080, 1920, 30, "8M", -14),
    "tiktok": (1080, 1920, 30, "8M", -14),
    "shorts": (1080, 1920, 30, "8M", -14),
    "story": (1080, 1920, 30, "8M", -14),
    "feed": (1080, 1080, 30, "8M", -14),
    "feed45": (1080, 1350, 30, "8M", -14),
    "linkedin": (1920, 1080, 30, "10M", -14),
    "x": (1280, 720, 30, "6M", -14),
    "web": (1920, 1080, 30, "5M", -16),
    "broadcast": (1920, 1080, 25, "20M", -23),
}


def run(cmd):
    print("+", " ".join(shlex.quote(c) for c in cmd), file=sys.stderr)
    if DRY:
        return ""
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-4000:])
        raise SystemExit(f"ffmpeg failed ({r.returncode})")
    return r.stderr


def ff(*args):
    return run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-stats", *args])


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def has_audio(path):
    return any(s["codec_type"] == "audio" for s in probe(path)["streams"])


def duration(path):
    return float(probe(path)["format"]["duration"])


def vinfo(path):
    v = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    n, d = v.get("r_frame_rate", "30/1").split("/")
    return int(v["width"]), int(v["height"]), float(n) / float(d or 1)


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
AENC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]


def esc_text(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def fit_filter(w, h, mode):
    if mode == "crop":
        return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"
    if mode == "pad":
        return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
    # blur: blurred, zoomed copy of the clip fills the background
    return (f"split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=30:3,eq=brightness=-0.08[bg];"
            f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1")


# ---------------------------------------------------------------- commands
def c_probe(a):
    info = probe(a.input)
    fmt = info["format"]
    print(f"file: {a.input}\nduration: {float(fmt['duration']):.2f}s  size: {int(fmt['size'])/1e6:.1f} MB  bitrate: {int(fmt.get('bit_rate',0))/1e3:.0f} kb/s")
    for s in info["streams"]:
        if s["codec_type"] == "video":
            print(f"video: {s['codec_name']} {s['width']}x{s['height']} @ {s.get('r_frame_rate')} pix_fmt={s.get('pix_fmt')}")
        elif s["codec_type"] == "audio":
            print(f"audio: {s['codec_name']} {s.get('sample_rate')} Hz ch={s.get('channels')}")
    if has_audio(a.input):
        st = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.input, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
        j = json.loads(st[st.rfind("{"):])
        print(f"loudness: {j['input_i']} LUFS integrated, true peak {j['input_tp']} dBTP, LRA {j['input_lra']}")


def c_reformat(a):
    w, h = (PLATFORMS[a.platform][:2] if a.platform else map(int, a.size.split("x")))
    vf = fit_filter(w, h, a.mode)
    ff("-i", a.input, "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "0:a?", *ENC, *AENC, a.out)


def c_trim(a):
    args = ["-ss", str(a.start), "-i", a.input]
    if a.end is not None:
        args += ["-t", str(float(a.end) - float(a.start))]
    ff(*args, *ENC, *AENC, a.out)


def c_concat(a):
    clips = a.inputs
    w, h, fps = vinfo(clips[0])
    if a.size:
        w, h = map(int, a.size.split("x"))
    fps = a.fps or round(fps)
    inputs, fc = [], []
    for i, c in enumerate(clips):
        inputs += ["-i", c]
        fc.append(f"[{i}:v]{fit_filter(w, h, a.mode)},fps={fps},format=yuv420p[v{i}]")
        if has_audio(c):
            fc.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}]")
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{duration(c)}[a{i}]")
    n = len(clips)
    if a.xfade <= 0:
        fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    else:
        d = a.xfade
        offset = 0.0
        prev_v, prev_a = "v0", "a0"
        for i in range(1, n):
            offset += duration(clips[i - 1]) - d
            fc.append(f"[{prev_v}][v{i}]xfade=transition={a.transition}:duration={d}:offset={offset:.3f}[vx{i}]")
            fc.append(f"[{prev_a}][a{i}]acrossfade=d={d}[ax{i}]")
            prev_v, prev_a = f"vx{i}", f"ax{i}"
        fc.append(f"[{prev_v}]null[v]")
        fc.append(f"[{prev_a}]anull[a]")
    ff(*inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", *ENC, *AENC, a.out)


def c_slideshow(a):
    w, h = (PLATFORMS[a.platform][:2] if a.platform else map(int, a.size.split("x")))
    fps, d = a.fps, a.per
    frames = int(d * fps)
    inputs, fc = [], []
    moves = ["in", "out", "left", "right"]
    for i, img in enumerate(a.images):
        inputs += ["-i", img]  # single frame; zoompan generates d frames from it
        m = moves[i % len(moves)] if a.motion == "auto" else a.motion
        # upscale first so zoompan is smooth (avoids jitter)
        base = f"[{i}:v]scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},setsar=1"
        if m == "in":
            z, x, y = f"1+0.15*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
        elif m == "out":
            z, x, y = f"1.15-0.15*on/{frames}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
        elif m == "left":
            z, x, y = "1.12", f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
        elif m == "right":
            z, x, y = "1.12", f"(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"
        else:
            z, x, y = "1", "0", "0"
        fc.append(f"{base},zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={w}x{h}:fps={fps},format=yuv420p[s{i}]")
    n = len(a.images)
    if n == 1:
        fc.append("[s0]null[v]")
    else:
        prev, offset = "s0", 0.0
        for i in range(1, n):
            offset += d - a.xfade
            fc.append(f"[{prev}][s{i}]xfade=transition={a.transition}:duration={a.xfade}:offset={offset:.3f}[x{i}]")
            prev = f"x{i}"
        fc.append(f"[{prev}]null[v]")
    ff(*inputs, "-filter_complex", ";".join(fc), "-map", "[v]", *ENC, "-r", str(fps), a.out)


def c_text(a):
    font = f":fontfile={a.font}" if a.font else ":font='Inter'"
    pos = {
        "center": ("(w-text_w)/2", "(h-text_h)/2"),
        "lower-third": ("w*0.06", "h*0.78"),
        "top": ("(w-text_w)/2", "h*0.08"),
        "bottom": ("(w-text_w)/2", "h*0.85"),
    }[a.position]
    end = a.end if a.end is not None else duration(a.input)
    fade = a.fade
    alpha = (f"if(lt(t,{a.start}),0,if(lt(t,{a.start}+{fade}),(t-{a.start})/{fade},"
             f"if(lt(t,{end}-{fade}),1,if(lt(t,{end}),({end}-t)/{fade},0))))")
    size = a.size or "h/14"
    box = f":box=1:boxcolor={a.box}:boxborderw={a.pad}" if a.box else ""
    dt = (f"drawtext=text='{esc_text(a.text)}'{font}:fontsize={size}:fontcolor={a.color}"
          f":x={pos[0]}:y={pos[1]}:alpha='{alpha}'{box}:shadowcolor=black@0.4:shadowx=2:shadowy=2")
    ff("-i", a.input, "-vf", dt, *ENC, "-c:a", "copy", a.out)


def c_overlay(a):
    margin = a.margin
    pos = {"tr": f"W-w-{margin}:{margin}", "tl": f"{margin}:{margin}", "br": f"W-w-{margin}:H-h-{margin}",
           "bl": f"{margin}:H-h-{margin}", "center": "(W-w)/2:(H-h)/2"}[a.position]
    fc = (f"[1:v][0:v]scale2ref=w=main_w*{a.scale}:h=ow/mdar[logo][base];"
          f"[logo]format=rgba,colorchannelmixer=aa={a.opacity}[l];[base][l]overlay={pos}[v]")
    ff("-i", a.input, "-i", a.image, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", *ENC, "-c:a", "copy", a.out)


def c_subs(a):
    sub = os.path.abspath(a.subs).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    if a.subs.lower().endswith(".ass"):
        vf = f"ass='{sub}'"
    else:
        style = (f"FontName={a.font},FontSize={a.fontsize},PrimaryColour={ass_colour(a.color)},"
                 f"OutlineColour={ass_colour(a.outline)},BorderStyle={3 if a.boxed else 1},Outline={a.outline_w},"
                 f"Shadow=0,Bold=1,Alignment=2,MarginV={a.margin_v}")
        vf = f"subtitles='{sub}':force_style='{style}'"
    ff("-i", a.input, "-vf", vf, *ENC, "-c:a", "copy", a.out)


def ass_colour(hexcol, alpha=0):
    h = hexcol.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def c_music(a):
    vid_dur = duration(a.input)
    fo = max(0, vid_dur - a.fade_out)
    music = (f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={a.music_db}dB,"
             f"afade=t=in:d={a.fade_in},afade=t=out:st={fo:.2f}:d={a.fade_out},atrim=0:{vid_dur:.3f}[m]")
    if has_audio(a.input) and not a.replace:
        if a.duck:
            fc = (f"{music};[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit[vo][sc];"
                  f"[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];"
                  f"[vo][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I={a.lufs}:TP=-1.5:LRA=11[a]")
        else:
            fc = f"{music};[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I={a.lufs}:TP=-1.5:LRA=11[a]"
    else:
        fc = f"{music};[m]loudnorm=I={a.lufs}:TP=-1.5:LRA=11[a]"
    ff("-i", a.input, "-stream_loop", "-1", "-i", a.music, "-filter_complex", fc, "-map", "0:v", "-map", "[a]",
       "-c:v", "copy", *AENC, "-shortest", a.out)


def loudnorm_2pass(inp, out, lufs, tp=-1.5, lra=11, video_copy=True):
    st = subprocess.run(["ffmpeg", "-hide_banner", "-i", inp, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA={lra}:print_format=json",
                         "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(st[st.rfind("{"):])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    vargs = ["-c:v", "copy"] if video_copy else ["-vn"]
    ff("-i", inp, "-af", af, *vargs, *AENC, out)


def c_loudnorm(a):
    loudnorm_2pass(a.input, a.out, a.lufs, a.tp)


def c_export(a):
    w, h, fps, br, lufs = PLATFORMS[a.platform]
    vf = fit_filter(w, h, a.mode) + f",fps={fps},format=yuv420p"
    tmp = a.out + ".tmp.mp4"
    ff("-i", a.input, "-filter_complex", f"[0:v]{vf}[v]", "-map", "[v]", "-map", "0:a?", "-c:v", "libx264",
       "-preset", "slow", "-crf", "19", "-maxrate", br, "-bufsize", br, "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-movflags", "+faststart", *AENC, tmp)
    if has_audio(tmp):
        loudnorm_2pass(tmp, a.out, lufs)
        os.remove(tmp)
    else:
        os.replace(tmp, a.out)
    print(f"Exported {a.out} for {a.platform}: {w}x{h}@{fps} audio {lufs} LUFS")


def c_endcard(a):
    w, h, fps = vinfo(a.input)
    d = duration(a.input)
    if a.card.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        card = ["-loop", "1", "-t", str(a.seconds), "-i", a.card]
        cdur = a.seconds
    else:
        card = ["-i", a.card]
        cdur = duration(a.card)
    fc = [f"[0:v]fps={round(fps)},format=yuv420p,setsar=1[v0]",
          f"[1:v]{fit_filter(w, h, 'pad')},fps={round(fps)},format=yuv420p[v1]",
          f"[v0][v1]xfade=transition=fade:duration={a.xfade}:offset={d - a.xfade:.3f}[v]"]
    a0 = "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0]" if has_audio(a.input) else f"anullsrc=r=48000:cl=stereo,atrim=0:{d}[a0]"
    fc += [a0, f"anullsrc=r=48000:cl=stereo,atrim=0:{cdur}[a1]", f"[a0][a1]acrossfade=d={a.xfade}[a]"]
    ff("-i", a.input, *card, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", *ENC, *AENC, a.out)


def c_thumbs(a):
    d = duration(a.input)
    os.makedirs(a.outdir, exist_ok=True)
    for i in range(a.count):
        t = d * (i + 0.5) / a.count
        ff("-ss", f"{t:.2f}", "-i", a.input, "-frames:v", "1", "-q:v", "2", os.path.join(a.outdir, f"thumb_{i+1:02d}.jpg"))
    n = a.cols * a.rows
    step = max(1, int(d * vinfo(a.input)[2] / n))
    ff("-i", a.input, "-vf", f"select='not(mod(n\\,{step}))',scale=480:-1,tile={a.cols}x{a.rows}:padding=4:color=white",
       "-frames:v", "1", "-vsync", "vfr", os.path.join(a.outdir, "contact_sheet.jpg"))
    print(f"Wrote {a.count} thumbnails + contact_sheet.jpg to {a.outdir}")


def c_gif(a):
    vf = f"fps={a.fps},scale={a.width}:-1:flags=lanczos"
    with tempfile.TemporaryDirectory() as td:
        pal = os.path.join(td, "pal.png")
        ff("-i", a.input, "-vf", f"{vf},palettegen=stats_mode=diff", pal)
        ff("-i", a.input, "-i", pal, "-lavfi", f"{vf}[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=4", a.out)


def c_speed(a):
    f = a.factor
    atempo = []
    x = f
    while x > 2.0:
        atempo.append("atempo=2.0"); x /= 2.0
    while x < 0.5:
        atempo.append("atempo=0.5"); x /= 0.5
    atempo.append(f"atempo={x}")
    args = ["-i", a.input, "-filter_complex", f"[0:v]setpts=PTS/{f}[v]" + (f";[0:a]{','.join(atempo)}[a]" if has_audio(a.input) else ""),
            "-map", "[v]"]
    if has_audio(a.input):
        args += ["-map", "[a]", *AENC]
    ff(*args, *ENC, a.out)


def main():
    global DRY
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    s = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *inputs):
        sp = s.add_parser(name); sp.set_defaults(fn=fn)
        for i in inputs:
            sp.add_argument(i)
        return sp

    add("probe", c_probe, "input")
    sp = add("reformat", c_reformat, "input", "out"); sp.add_argument("--platform", choices=PLATFORMS); sp.add_argument("--size", default="1080x1920")
    sp.add_argument("--mode", choices=["blur", "crop", "pad"], default="blur")
    sp = add("trim", c_trim, "input", "out"); sp.add_argument("--start", type=float, default=0); sp.add_argument("--end", type=float)
    sp = s.add_parser("concat"); sp.set_defaults(fn=c_concat); sp.add_argument("inputs", nargs="+"); sp.add_argument("--out", required=True)
    sp.add_argument("--xfade", type=float, default=0); sp.add_argument("--transition", default="fade",
                    help="fade, fadeblack, wipeleft, slideleft, circleopen, dissolve, smoothleft, zoomin ...")
    sp.add_argument("--size"); sp.add_argument("--fps", type=int); sp.add_argument("--mode", default="pad", choices=["blur", "crop", "pad"])
    sp = s.add_parser("slideshow"); sp.set_defaults(fn=c_slideshow); sp.add_argument("images", nargs="+"); sp.add_argument("--out", required=True)
    sp.add_argument("--per", type=float, default=3.0); sp.add_argument("--xfade", type=float, default=0.6); sp.add_argument("--transition", default="fade")
    sp.add_argument("--platform", choices=PLATFORMS); sp.add_argument("--size", default="1920x1080"); sp.add_argument("--fps", type=int, default=30)
    sp.add_argument("--motion", default="auto", choices=["auto", "in", "out", "left", "right", "none"])
    sp = add("text", c_text, "input", "out"); sp.add_argument("--text", required=True); sp.add_argument("--start", type=float, default=0)
    sp.add_argument("--end", type=float); sp.add_argument("--position", default="center", choices=["center", "lower-third", "top", "bottom"])
    sp.add_argument("--color", default="white"); sp.add_argument("--size"); sp.add_argument("--font"); sp.add_argument("--box", help="e.g. black@0.6")
    sp.add_argument("--pad", type=int, default=24); sp.add_argument("--fade", type=float, default=0.4)
    sp = add("overlay", c_overlay, "input", "image", "out"); sp.add_argument("--position", default="tr", choices=["tr", "tl", "br", "bl", "center"])
    sp.add_argument("--scale", type=float, default=0.12); sp.add_argument("--opacity", type=float, default=0.9); sp.add_argument("--margin", type=int, default=40)
    sp = add("subs", c_subs, "input", "subs", "out"); sp.add_argument("--font", default="Inter"); sp.add_argument("--fontsize", type=int, default=16)
    sp.add_argument("--color", default="#FFFFFF"); sp.add_argument("--outline", default="#000000"); sp.add_argument("--outline-w", type=float, default=2)
    sp.add_argument("--boxed", action="store_true"); sp.add_argument("--margin-v", type=int, default=40)
    sp = add("music", c_music, "input", "music", "out"); sp.add_argument("--music-db", type=float, default=-14)
    sp.add_argument("--duck", action="store_true", help="duck music under existing speech"); sp.add_argument("--replace", action="store_true")
    sp.add_argument("--fade-in", type=float, default=1.0); sp.add_argument("--fade-out", type=float, default=2.0); sp.add_argument("--lufs", type=float, default=-14)
    sp = add("loudnorm", c_loudnorm, "input", "out"); sp.add_argument("--lufs", type=float, default=-14); sp.add_argument("--tp", type=float, default=-1.5)
    sp = add("export", c_export, "input", "out"); sp.add_argument("--platform", required=True, choices=PLATFORMS)
    sp.add_argument("--mode", default="blur", choices=["blur", "crop", "pad"])
    sp = add("endcard", c_endcard, "input", "card", "out"); sp.add_argument("--seconds", type=float, default=3); sp.add_argument("--xfade", type=float, default=0.5)
    sp = add("thumbs", c_thumbs, "input", "outdir"); sp.add_argument("--count", type=int, default=6); sp.add_argument("--cols", type=int, default=4); sp.add_argument("--rows", type=int, default=3)
    sp = add("gif", c_gif, "input", "out"); sp.add_argument("--fps", type=int, default=15); sp.add_argument("--width", type=int, default=600)
    sp = add("speed", c_speed, "input", "out"); sp.add_argument("--factor", type=float, required=True)
    a = p.parse_args()
    DRY = a.dry_run
    a.fn(a)


if __name__ == "__main__":
    main()
