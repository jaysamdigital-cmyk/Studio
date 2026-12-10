#!/usr/bin/env python3
"""tts.py - local AI voiceover with Kokoro-82M (Apache-2.0 weights, kokoro-onnx MIT runtime). CPU, no API cost.

  voices                                       list voice ids (af_/am_ = US female/male, bf_/bm_ = UK, others)
  say "text" --out vo.wav [--voice bf_emma]    one line
  script script.txt --out vo.wav               paragraphs -> one take with natural pauses; [pause 0.8] tags allowed
         [--words]                             also transcribe the take to words.json for captions (faster-whisper)
  sample --out voices/ --text "..."            one file per voice for picking a voice with the client

Every take: 24 kHz mono, trimmed, loudness-normalised to -18 LUFS (voiceover stem; master later with audio-post).
Never overwrites (_v2, _v3). Model files (~350 MB) download once from the kokoro-onnx GitHub releases to ~/.cache/studio/kokoro.
"""
import argparse
import hashlib
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

CACHE = Path.home() / ".cache/studio/kokoro"
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
         "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
SR = 24000
PAUSE = re.compile(r"\[pause(?:\s+([\d.]+))?\]", re.I)   # [pause] = 0.8 s; a bare tag used to be read aloud


def versioned(p: Path) -> Path:
    if not p.exists():
        return p
    v = 2
    while p.with_name(f"{p.stem}_v{v}{p.suffix}").exists():
        v += 1
    return p.with_name(f"{p.stem}_v{v}{p.suffix}")


def engine():
    from kokoro_onnx import Kokoro
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, sha in FILES.items():
        f = CACHE / name
        if not f.exists():
            print(f"downloading {name} ...", file=sys.stderr)
            urllib.request.urlretrieve(BASE + name, f)
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != sha:
            f.unlink()
            sys.exit(f"{name}: checksum mismatch, deleted - re-run to download again")
    return Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))


def lang_for(voice, lang):
    if lang:
        return lang
    return {"a": "en-us", "b": "en-gb"}.get(voice[0], "en-us")


def synth(k, text, voice, speed, lang):
    import numpy as np
    parts, out = PAUSE.split(text), []
    for i, part in enumerate(parts):
        if i % 2:                                   # captured pause length
            out.append(np.zeros(int(float(part or 0.8) * SR), dtype=np.float32))
        elif part and part.strip():
            audio, sr = k.create(part.strip(), voice=voice, speed=speed, lang=lang_for(voice, lang))
            out.append(audio.astype(np.float32))
    return np.concatenate(out) if out else np.zeros(SR // 2, dtype=np.float32)


def write(audio, out: Path, lufs=-18.0):
    import soundfile as sf
    raw = out.with_suffix(".raw.wav")
    sf.write(raw, audio, SR)
    # trim leading/trailing silence, normalise loudness (voiceover stem), keep a short tail
    af = ("silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,"
          f"apad=pad_dur=0.25,loudnorm=I={lufs}:TP=-2:LRA=11")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", str(SR), "-ac", "1", str(out)], check=True)
    raw.unlink()
    print(f"-> {out}")


def words(out: Path):
    tr = Path(__file__).resolve().parents[2] / "captions/scripts/transcribe.py"
    subprocess.run([sys.executable, str(tr), str(out), str(out.with_suffix(".words.json"))], check=True)


def c_voices(a):
    k = engine()
    vs = sorted(k.get_voices())
    for prefix, label in [("a", "US English"), ("b", "UK English")]:
        print(f"{label}: " + ", ".join(v for v in vs if v.startswith(prefix)))
    print("other: " + ", ".join(v for v in vs if v[0] not in "ab"))


def c_say(a):
    out = versioned(Path(a.out))
    write(synth(engine(), a.text, a.voice, a.speed, a.lang), out, a.lufs)
    if a.words:
        words(out)


def c_script(a):
    import numpy as np
    k = engine()
    text = Path(a.file).read_text(encoding="utf-8")
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip() and not p.strip().startswith("#")]
    chunks = []
    for p in paras:
        chunks.append(synth(k, " ".join(p.split()), a.voice, a.speed, a.lang))
        chunks.append(np.zeros(int(a.gap * SR), dtype=np.float32))
    out = versioned(Path(a.out))
    write(np.concatenate(chunks), out, a.lufs)
    if a.words:
        words(out)


def c_sample(a):
    k = engine()
    d = Path(a.out); d.mkdir(parents=True, exist_ok=True)
    vs = [v for v in sorted(k.get_voices()) if v[0] in a.prefixes]
    for v in vs:
        write(synth(k, a.text, v, 1.0, None), versioned(d / f"{v}.wav"), a.lufs)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)

    def common(x):
        x.add_argument("--voice", default="af_heart"); x.add_argument("--speed", type=float, default=1.0)
        x.add_argument("--lang", help="en-us, en-gb, fr-fr, es, it, pt-br, ja, cmn, hi (default from voice)")
        x.add_argument("--lufs", type=float, default=-18.0); x.add_argument("--words", action="store_true")
    s.add_parser("voices").set_defaults(fn=c_voices)
    x = s.add_parser("say"); x.add_argument("text"); x.add_argument("--out", default="vo.wav"); common(x); x.set_defaults(fn=c_say)
    x = s.add_parser("script"); x.add_argument("file"); x.add_argument("--out", default="vo.wav"); x.add_argument("--gap", type=float, default=0.45)
    common(x); x.set_defaults(fn=c_script)
    x = s.add_parser("sample"); x.add_argument("--out", default="voice_samples"); x.add_argument("--prefixes", default="ab")
    x.add_argument("--text", default="Fresh coffee, roasted this week and at your door in forty-eight hours."); x.add_argument("--lufs", type=float, default=-18.0)
    x.set_defaults(fn=c_sample)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
