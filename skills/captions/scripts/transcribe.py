#!/usr/bin/env python3
"""Word-level transcription to a normalised words.json.

Backends (first available is used, or pick with --backend):
  faster-whisper   pip install faster-whisper   (CPU OK; downloads model from Hugging Face on first run)
  whisper-cpp      a whisper.cpp `main`/`whisper-cli` binary + ggml model (--model path)
  openai-whisper   pip install openai-whisper

Output words.json: {"language": "en", "words": [{"text": "Hello", "start": 0.52, "end": 0.81}, ...]}
Also writes <out>.srt (sentence-level) for quick review.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile


def extract_audio(src, wav):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)


def fw(wav, model, lang):
    from faster_whisper import WhisperModel
    m = WhisperModel(model or "small", device="auto", compute_type="int8")
    import wave
    import numpy as np
    with wave.open(wav) as w:   # pass samples, not a path: newer PyAV releases break faster-whisper's own decoder
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    segs, info = m.transcribe(audio, word_timestamps=True, language=lang, vad_filter=True)
    words = [{"text": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3), "p": round(w.probability, 3)}
             for s in segs for w in (s.words or [])]
    return info.language, words


def ow(wav, model, lang):
    import whisper
    m = whisper.load_model(model or "small")
    r = m.transcribe(wav, word_timestamps=True, language=lang)
    words = [{"text": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)}
             for s in r["segments"] for w in s.get("words", [])]
    return r.get("language", lang), words


def wcpp(wav, model, lang):
    exe = shutil.which("whisper-cli") or shutil.which("whisper-cpp") or shutil.which("main")
    if not exe or not model:
        raise RuntimeError("whisper.cpp needs a whisper-cli binary on PATH and --model path/to/ggml-*.bin")
    with tempfile.TemporaryDirectory() as td:
        base = os.path.join(td, "o")
        subprocess.run([exe, "-m", model, "-f", wav, "-ojf", "-of", base, "-ml", "1", "-l", lang or "auto"], check=True,
                       capture_output=True)
        j = json.load(open(base + ".json"))
    words = []
    for t in j.get("transcription", []):
        txt = t["text"].strip()
        if not txt or txt.startswith("["):
            continue
        words.append({"text": txt, "start": t["offsets"]["from"] / 1000, "end": t["offsets"]["to"] / 1000})
    return j.get("result", {}).get("language", lang), words


BACKENDS = {"faster-whisper": fw, "openai-whisper": ow, "whisper-cpp": wcpp}


def to_srt(words, path, max_words=10):
    def ts(t):
        h, r = divmod(t, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["text"].endswith((".", "?", "!")):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    with open(path, "w") as f:
        for i, g in enumerate(lines, 1):
            f.write(f"{i}\n{ts(g[0]['start'])} --> {ts(g[-1]['end'])}\n{' '.join(w['text'] for w in g)}\n\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("input"); p.add_argument("out", help="words.json")
    p.add_argument("--backend", choices=BACKENDS); p.add_argument("--model"); p.add_argument("--lang")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "a.wav")
        extract_audio(a.input, wav)
        order = [a.backend] if a.backend else list(BACKENDS)
        errs = []
        for b in order:
            try:
                lang, words = BACKENDS[b](wav, a.model, a.lang)
                break
            except Exception as e:  # noqa
                errs.append(f"{b}: {e}")
        else:
            sys.exit("No transcription backend worked:\n  " + "\n  ".join(errs))
    json.dump({"language": lang, "backend": b, "words": words}, open(a.out, "w"), indent=1)
    to_srt(words, os.path.splitext(a.out)[0] + ".srt")
    print(f"{len(words)} words via {b} -> {a.out}")


if __name__ == "__main__":
    main()
