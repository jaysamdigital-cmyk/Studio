#!/usr/bin/env python3
"""audio.py - audio post-production on ffmpeg + numpy.

  measure    LUFS / true peak / LRA of a file (measure the *encoded* deliverable, AAC adds ~1 dB peak)
  voice      Clean a voice recording: rumble HPF, FFT denoise, de-ess, EQ presence, compression, loudness
  master     Final loudness + true-peak limit for a target (social -14, podcast -16, broadcast -23)
  silence    Find silences; optionally cut them out (jump-cut talking heads / tighten podcasts)
  beats      Estimate BPM and beat grid (JSON) for cutting video to music
  sfx        Place real SFX files at cue times (peak-aligned) and mix under/over a bed
  duck       Duck a music bed under a voice track (sidechain) -> mixed WAV
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

TARGETS = {"social": (-14, -1.0), "youtube": (-14, -1.0), "podcast": (-16, -1.0), "broadcast": (-23, -2.0),
           "web": (-16, -1.0), "voiceover": (-18, -2.0)}


def run(cmd, capture=False):
    print("+", " ".join(cmd), file=sys.stderr)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:]); raise SystemExit("ffmpeg failed")
    return r.stderr


def measure(path):
    st = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    j = json.loads(st[st.rfind("{"):])
    return {"lufs": float(j["input_i"]), "true_peak": float(j["input_tp"]), "lra": float(j["input_lra"]),
            "thresh": float(j["input_thresh"]), "offset": float(j["target_offset"])}


def loadpcm(path, sr=22050):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32), sr


def out_args(out):
    ext = os.path.splitext(out)[1].lower()
    if ext in (".mp4", ".mov", ".mkv"):
        return ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    if ext == ".mp3":
        return ["-vn", "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100"]
    if ext in (".m4a", ".aac"):
        return ["-vn", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    return ["-vn", "-c:a", "pcm_s24le", "-ar", "48000"]


def two_pass(inp, out, chain, lufs, tp):
    pre = f"{chain}," if chain else ""
    with tempfile.TemporaryDirectory() as td:
        mid = os.path.join(td, "mid.wav")
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-vn", "-af", pre.rstrip(",") or "anull",
             "-c:a", "pcm_f32le", "-ar", "48000", mid])
        m = measure(mid)
        # linear loudnorm needs headroom: if the gain to target would push true peak over the ceiling, ffmpeg silently
        # falls back to dynamic mode, which undershoots on short clips (a 6.8 s VO landed at -15.3 for a -14 target).
        # So apply the gain through a limiter first, then re-measure; the linear pass is then only a small trim.
        for _ in range(2):
            gain = lufs - m["lufs"]
            if m["true_peak"] + gain <= tp - 0.3:
                break
            lim = os.path.join(td, "lim.wav")
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mid, "-af",
                 f"volume={gain:.2f}dB,alimiter=limit={10 ** ((tp - 1.5) / 20):.4f}:attack=1:release=60:level=disabled",
                 "-c:a", "pcm_f32le", "-ar", "48000", lim])
            os.replace(lim, mid)
            m = measure(mid)
        ln = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['lufs']}:measured_TP={m['true_peak']}:"
              f"measured_LRA={m['lra']}:measured_thresh={m['thresh']}:offset={m['offset']}:linear=true")
        # limiter after loudnorm keeps the *encoded* file under the ceiling (AAC/MP3 overshoot ~0.5-1 dB)
        ceiling = 10 ** ((tp - 1.0) / 20)
        chain2 = f"{ln},alimiter=limit={ceiling:.4f}:attack=2:release=50:level=disabled,aresample=48000"
        if os.path.splitext(out)[1].lower() in (".mp4", ".mov", ".mkv"):
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", inp, "-i", mid, "-map", "0:v", "-map", "1:a",
                 "-af", chain2, *out_args(out), out])
        else:
            run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mid, "-af", chain2, *out_args(out), out])
    r = measure(out)
    print(f"{out}: {r['lufs']:.1f} LUFS, true peak {r['true_peak']:.1f} dBTP (target {lufs} / {tp})")
    return r


def c_measure(a):
    for f in a.inputs:
        m = measure(f)
        tgt = TARGETS.get(a.target)
        flag = ""
        if tgt:
            ok = abs(m["lufs"] - tgt[0]) <= 1.0 and m["true_peak"] <= tgt[1] + 0.05
            flag = "  OK" if ok else f"  FAIL (target {tgt[0]} LUFS / {tgt[1]} dBTP)"
        print(f"{f}: {m['lufs']:.1f} LUFS  TP {m['true_peak']:.1f} dBTP  LRA {m['lra']:.1f}{flag}")


def c_voice(a):
    chain = [
        "highpass=f=80",                                   # rumble, handling noise
        f"afftdn=nr={a.denoise}:nf=-35:tn=1" if a.denoise > 0 else None,  # broadband hiss/room tone
        "deesser=i=0.4:m=0.5:f=0.5:s=o",                   # sibilance
        "equalizer=f=250:t=q:w=1.2:g=-2",                  # mud
        "equalizer=f=3500:t=q:w=1.5:g=2.5",                # presence / intelligibility
        "acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=3",
        "agate=threshold=0.01:ratio=2:attack=5:release=200" if a.gate else None,
    ]
    lufs, tp = TARGETS[a.target]
    two_pass(a.input, a.out, ",".join(c for c in chain if c), lufs, tp)


def c_master(a):
    lufs, tp = (a.lufs, a.tp) if a.lufs is not None else TARGETS[a.target]
    two_pass(a.input, a.out, "", lufs, tp)


def detect_silence(path, db, mind):
    st = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=noise={db}dB:d={mind}", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", st)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", st)]
    dur = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", path],
                                          capture_output=True, text=True).stdout)["format"]["duration"])
    if len(ends) < len(starts):
        ends.append(dur)
    return list(zip(starts, ends)), dur


def c_silence(a):
    sil, dur = detect_silence(a.input, a.db, a.min)
    keep, t = [], 0.0
    for s, e in sil:
        s2, e2 = s + a.pad, e - a.pad
        if s2 > t:
            keep.append((t, s2))
        t = max(t, e2)
    if t < dur:
        keep.append((t, dur))
    removed = dur - sum(e - s for s, e in keep)
    report = {"duration": dur, "silences": sil, "keep": keep, "removed_seconds": round(removed, 2)}
    print(json.dumps({k: v for k, v in report.items() if k != "silences"}, indent=1)[:1500])
    if a.json:
        json.dump(report, open(a.json, "w"), indent=1)
    if a.out:
        has_v = "codec_type\": \"video" in subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-print_format", "json", a.input],
                                                        capture_output=True, text=True).stdout
        sel = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in keep)
        args = ["-af", f"aselect='{sel}',asetpts=N/SR/TB"]
        if has_v:
            args = ["-vf", f"select='{sel}',setpts=N/FRAME_RATE/TB", *args, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p"]
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.input, *args, "-c:a", "aac", "-b:a", "192k", a.out])
        print(f"Cut {len(sil)} silences, removed {removed:.1f}s -> {a.out}")


def c_beats(a):
    x, sr = loadpcm(a.input, 22050)
    hop, win = 128, 1024
    n = 1 + (len(x) - win) // hop
    frames = np.lib.stride_tricks.as_strided(x, shape=(n, win), strides=(x.strides[0] * hop, x.strides[0]))
    spec = np.abs(np.fft.rfft(frames * np.hanning(win), axis=1))
    logspec = np.log1p(spec * 10)
    flux = np.maximum(0, np.diff(logspec, axis=0)).sum(axis=1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fps = sr / hop
    # tempo via autocorrelation of onset envelope, 60-200 BPM, prefer around 120
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    lags = np.arange(len(ac))
    bpm = 60 * fps / np.maximum(lags, 1)
    mask = (bpm >= 60) & (bpm <= 200)
    weight = np.exp(-0.5 * (np.log2(bpm[mask] / 120) / 0.9) ** 2)
    best_lag = int(lags[mask][np.argmax(ac[mask] * weight)])
    # parabolic interpolation for sub-hop lag precision
    if 1 <= best_lag < len(ac) - 1:
        y0, y1, y2 = ac[best_lag - 1], ac[best_lag], ac[best_lag + 1]
        den = y0 - 2 * y1 + y2
        frac = 0.5 * (y0 - y2) / den if den else 0.0
    else:
        frac = 0.0
    tempo = 60 * fps / (best_lag + frac)
    if a.bpm:
        tempo = a.bpm
    period = 60 / tempo
    # phase: pick offset maximising onset strength on the grid
    times = np.arange(len(flux)) / fps
    best, phase = -1e9, 0.0
    for off in np.linspace(0, period, 96, endpoint=False):
        grid = np.arange(off, times[-1], period)
        idx = np.clip((grid * fps).astype(int), 0, len(flux) - 1)
        sc = flux[idx].sum()
        if sc > best:
            best, phase = sc, off
    # onset envelope lags the true transient by roughly hop + most of the Hann window
    phase = (phase + (hop + 0.8 * win) / sr) % period
    beats = [round(phase + i * period, 4) for i in range(int((times[-1] - phase) / period) + 1)]
    fps_v = a.fps
    out = {"bpm": round(float(tempo), 2), "first_beat": round(float(phase), 4), "beats": beats,
           "bars": beats[::4], "video_fps": fps_v,
           "beat_frames": [int(round(b * fps_v)) for b in beats],
           "note": "frame = round(beat_time * fps); compute from index, never by adding rounded beats"}
    if a.out:
        json.dump(out, open(a.out, "w"), indent=1)
    print(f"BPM {out['bpm']}  first beat {out['first_beat']}s  {len(beats)} beats" + (f" -> {a.out}" if a.out else ""))


def peak_offset(path):
    x, sr = loadpcm(path, 48000)
    return float(np.argmax(np.abs(x[: sr * 3])) / sr) if len(x) else 0.0


def c_sfx(a):
    cues = json.load(open(a.cues))  # [{"t": 1.20, "file": "sfx/whoosh.wav", "gain_db": -3}, {"t": 2.0, "sfx": "pop"}, ...]
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx")
    sounds = json.load(open(os.path.join(lib, "library.json")))["sounds"] if os.path.exists(os.path.join(lib, "library.json")) else []
    for c in cues:   # "sfx": category or file name from the bundled CC0 library; kit/ file preferred
        if "file" not in c and "sfx" in c:
            hits = [s for s in sounds if s["category"] == c["sfx"] or os.path.basename(s["file"]).startswith(c["sfx"])]
            hits.sort(key=lambda s: not s["file"].startswith("kit/"))
            if not hits:
                raise SystemExit(f"no library sound for '{c['sfx']}'; categories: {sorted({s['category'] for s in sounds})}")
            c["file"] = os.path.join(lib, hits[0]["file"])
    inputs = ["-i", a.bed] if a.bed else []
    fc, labels = [], []
    base = 1 if a.bed else 0
    for i, c in enumerate(cues):
        inputs += ["-i", c["file"]]
        align = peak_offset(c["file"]) if c.get("align", "peak") == "peak" else 0.0
        delay = max(0, c["t"] - align + (1 / 30 if a.frame_late else 0))
        ms = int(delay * 1000)
        fc.append(f"[{base+i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={c.get('gain_db', 0)}dB,adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
    if a.bed:
        fc.append("[0:a]aformat=sample_rates=48000:channel_layouts=stereo[bed]")
        labels.insert(0, "[bed]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration={'first' if a.bed else 'longest'}:normalize=0[m]")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[m]",
         "-c:a", "pcm_s24le", "-ar", "48000", a.out])
    print(f"Placed {len(cues)} SFX (peak-aligned) -> {a.out}")


def c_duck(a):
    fc = (f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={a.music_db}dB[m];"
          "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit[v][sc];"
          f"[m][sc]sidechaincompress=threshold={a.threshold}:ratio={a.ratio}:attack=15:release=350[md];"
          "[v][md]amix=inputs=2:duration=first:normalize=0[o]")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", a.voice, "-stream_loop", "-1", "-i", a.music,
         "-filter_complex", fc, "-map", "[o]", "-c:a", "pcm_s24le", "-ar", "48000", a.out])
    print(f"Ducked mix -> {a.out}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("measure"); x.add_argument("inputs", nargs="+"); x.add_argument("--target", choices=TARGETS); x.set_defaults(fn=c_measure)
    x = s.add_parser("voice"); x.add_argument("input"); x.add_argument("out"); x.add_argument("--denoise", type=float, default=12)
    x.add_argument("--gate", action="store_true"); x.add_argument("--target", choices=TARGETS, default="voiceover"); x.set_defaults(fn=c_voice)
    x = s.add_parser("master"); x.add_argument("input"); x.add_argument("out"); x.add_argument("--target", choices=TARGETS, default="social")
    x.add_argument("--lufs", type=float); x.add_argument("--tp", type=float, default=-1.0); x.set_defaults(fn=c_master)
    x = s.add_parser("silence"); x.add_argument("input"); x.add_argument("--out"); x.add_argument("--json")
    x.add_argument("--db", type=float, default=-38); x.add_argument("--min", type=float, default=0.45); x.add_argument("--pad", type=float, default=0.12)
    x.set_defaults(fn=c_silence)
    x = s.add_parser("beats"); x.add_argument("input"); x.add_argument("--out"); x.add_argument("--fps", type=float, default=30)
    x.add_argument("--bpm", type=float, help="force known BPM, still estimate phase"); x.set_defaults(fn=c_beats)
    x = s.add_parser("sfx"); x.add_argument("cues", help="JSON list of {t, file, gain_db, align}"); x.add_argument("out"); x.add_argument("--bed")
    x.add_argument("--frame-late", action="store_true", help="land each peak one frame after its picture (craft rule)"); x.set_defaults(fn=c_sfx)
    x = s.add_parser("duck"); x.add_argument("voice"); x.add_argument("music"); x.add_argument("out"); x.add_argument("--music-db", type=float, default=-12)
    x.add_argument("--threshold", type=float, default=0.03); x.add_argument("--ratio", type=float, default=8); x.set_defaults(fn=c_duck)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
