#!/usr/bin/env python3
"""shorts.py - turn a long video + word-timed transcript into vertical Shorts/Reels/TikToks.

  find   words.json -> moments.json + moments.md (ranked candidate clips, complete sentences only)
  make   video + words.json + moments.json -> per clip: trimmed, 9:16 (--mode track follows the speaker), captioned, loudness-normalised MP4 (versioned)

Transcript: `captions/scripts/transcribe.py` (words.json with per-word start/end).
A human (or Claude, after reading moments.md) picks the clips: scores rank, they don't decide.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent
VID = SKILLS / "video-edit/scripts/vid.py"
CAP = SKILLS / "captions/scripts/captions.py"
TRACK = HERE / "track.py"
HOOK = re.compile(r"\b(you|your|why|how|what|secret|mistake|never|stop|most|nobody|actually|truth|wrong|biggest|best|worst|\d+)\b", re.I)
FILLER = re.compile(r"^(so|and|um|uh|like|but|okay|ok|yeah|right|anyway)\b", re.I)
OUTRO = re.compile(r"(let me|grab (some|a)|that's it|thanks for watching|see you|subscribe|welcome back|\bum+\b|\buh+\b|anyway)", re.I)
DANGLING = re.compile(r"\b(this|that|these|those|it|he|she|they|which)\b", re.I)


def sentences(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["start"] - w["end"]) if nxt else 9
        if re.search(r"[.!?]['\")]?$", w["text"]) or gap > 0.9:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return [{"start": s[0]["start"], "end": s[-1]["end"], "text": " ".join(w["text"] for w in s), "n": len(s)} for s in out]


def score(seq):
    first = seq[0]["text"]; text = " ".join(s["text"] for s in seq)
    dur = seq[-1]["end"] - seq[0]["start"]; nwords = sum(s["n"] for s in seq)
    pts, why = 0.0, []
    if HOOK.search(first): pts += 2; why.append("hook words in first line")
    if first.endswith("?"): pts += 1.5; why.append("opens with a question")
    if len(first.split()) <= 14: pts += 1; why.append("short first line")
    if FILLER.match(first): pts -= 2; why.append("starts with filler")
    if DANGLING.match(first.split()[0] if first.split() else ""): pts -= 1.5; why.append("first word refers back (needs context)")
    wps = nwords / max(dur, 1); pts += min(2, max(0, (wps - 2.0) * 2)); why.append(f"{wps:.1f} words/s")
    bad = [x["text"] for x in seq if OUTRO.search(x["text"])]
    if bad: pts -= 2.5 * len(bad); why.append(f"contains filler/sign-off: '{bad[0][:40]}'")
    if re.search(r"\d", text): pts += 0.5; why.append("concrete number")
    if seq[-1]["text"].endswith(("!", ".")) and len(seq[-1]["text"].split()) <= 12: pts += 0.5; why.append("clean ending")
    return round(pts, 2), why


def c_find(a):
    words = json.load(open(a.words))["words"]
    sents = sentences(words)
    cands = []
    for i in range(len(sents)):
        for j in range(i, len(sents)):
            dur = sents[j]["end"] - sents[i]["start"]
            if dur > a.max:
                break
            if dur >= a.min:
                sc, why = score(sents[i:j + 1])
                cands.append({"start": round(max(0, sents[i]["start"] - 0.15), 2), "end": round(sents[j]["end"] + 0.35, 2),
                              "dur": round(dur, 1), "score": sc, "why": why, "hook": sents[i]["text"],
                              "text": " ".join(s["text"] for s in sents[i:j + 1])})
    cands.sort(key=lambda c: -c["score"])
    picked = []
    for c in cands:   # non-overlapping, with a gap
        if all(c["end"] + a.gap <= p["start"] or c["start"] >= p["end"] + a.gap for p in picked):
            picked.append(c)
        if len(picked) == a.count:
            break
    picked.sort(key=lambda c: c["start"])
    for n, c in enumerate(picked, 1):
        c["id"] = f"clip{n:02d}"
    json.dump(picked, open(a.out, "w"), indent=1)
    md = ["# Candidate clips\n", "Check each reads on its own (no missing context), the claim is accurate, and the hook works without sound.\n"]
    for c in picked:
        md.append(f"## {c['id']}  {c['start']:.1f}s to {c['end']:.1f}s ({c['dur']}s), score {c['score']}\n**Hook:** {c['hook']}\n\n{c['text']}\n\n_why: {'; '.join(c['why'])}_\n")
    Path(a.out).with_suffix(".md").write_text("\n".join(md))
    print(f"{len(picked)} clips from {len(sents)} sentences -> {a.out} / {Path(a.out).with_suffix('.md')}")


def run(cmd):
    print("+", " ".join(map(str, cmd)), file=sys.stderr)
    subprocess.run([str(c) for c in cmd], check=True)


def next_version(path):
    v = 1
    while Path(f"{path}_v{v}.mp4").exists():
        v += 1
    return Path(f"{path}_v{v}.mp4")


def c_make(a):
    words = json.load(open(a.words))["words"]
    moments = json.load(open(a.moments))
    only = set(a.only.split(",")) if a.only else None
    out = Path(a.outdir); work = out / "_work"; work.mkdir(parents=True, exist_ok=True)
    for m in moments:
        if only and m["id"] not in only:
            continue
        cid = m["id"]; s, e = m["start"], m["end"]
        clip_words = [{**w, "start": round(w["start"] - s, 3), "end": round(w["end"] - s, 3)} for w in words if w["start"] >= s - 0.01 and w["end"] <= e + 0.01]
        json.dump({"words": clip_words}, open(work / f"{cid}_words.json", "w"))
        run([sys.executable, VID, "trim", a.video, work / f"{cid}_trim.mp4", "--start", s, "--end", e])
        if a.mode == "track":   # face-following crop; needs OpenCV (VISION_PYTHON = a python with opencv-python-headless)
            run([os.environ.get("VISION_PYTHON", sys.executable), TRACK, "auto", work / f"{cid}_trim.mp4", work / f"{cid}_916.mp4", "--force"])
        else:
            run([sys.executable, VID, "reformat", work / f"{cid}_trim.mp4", work / f"{cid}_916.mp4", "--size", "1080x1920", "--mode", a.mode])
        capcmd = [sys.executable, CAP, "build", work / f"{cid}_words.json", work / f"{cid}.ass", "--style", a.style, "--aspect", "9:16"]
        if a.brand:
            capcmd += ["--brand", a.brand]
        run(capcmd)
        run([sys.executable, VID, "subs", work / f"{cid}_916.mp4", work / f"{cid}.ass", work / f"{cid}_cap.mp4"])
        final = next_version(out / f"{a.name}_{cid}")
        run([sys.executable, VID, "export", work / f"{cid}_cap.mp4", final, "--platform", a.platform, "--mode", "pad"])
        run([sys.executable, VID, "thumbs", final, work / f"{cid}_review", "--count", 6])
        print(f"{cid} -> {final}  (review sheet: {work / (cid + '_review')})")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("find"); x.add_argument("words"); x.add_argument("--out", default="moments.json")
    x.add_argument("--count", type=int, default=5); x.add_argument("--min", type=float, default=15); x.add_argument("--max", type=float, default=55)
    x.add_argument("--gap", type=float, default=5); x.set_defaults(fn=c_find)
    x = s.add_parser("make"); x.add_argument("video"); x.add_argument("words"); x.add_argument("moments")
    x.add_argument("--outdir", default="shorts"); x.add_argument("--name", default="short"); x.add_argument("--only", help="clip01,clip03")
    x.add_argument("--mode", default="crop", choices=["track", "crop", "blur", "pad"], help="track = crop follows the speaker's face; crop = centre crop; blur = keep full frame")
    x.add_argument("--style", default="pop"); x.add_argument("--brand"); x.add_argument("--platform", default="shorts"); x.set_defaults(fn=c_make)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
