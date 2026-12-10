#!/usr/bin/env python3
"""Turn word timings into styled captions.

  captions.py build words.json out.ass --style pop --aspect 9:16 [--brand brand.json]
  captions.py srt   words.json out.srt [--max-words 7]
  captions.py vtt   words.json out.vtt
  captions.py fix   words.json --replace "Cloud Code=Claude Code" --out fixed.json

Styles (ASS, rendered by libass via ffmpeg `ass=` filter, so it works in any NLE pipeline):
  pop       2-3 word groups, active word highlighted + scaled (TikTok/Reels energy)
  karaoke   full line, words fill with accent colour as spoken (\\kf)
  clean     3-5 word groups, white on soft box, no animation (corporate / LinkedIn)
  word      one word at a time, big centre (hype edits)

Grouping rules (from measured motion-craft practice): break at sentence end, a pause >= 0.15 s,
or the word limit; one group on screen at a time; groups never start at exactly 0.
"""
import argparse
import json
import re


def load(p):
    j = json.load(open(p))
    words, out = (j["words"] if isinstance(j, dict) else j), []
    for w in words:   # Whisper splits "pre-ground" / "roaster's" into "pre" + "-ground": rejoin so no caption starts with "-"
        if out and re.match(r"^[-'’]\w", w["text"].strip()):
            out[-1] = {**out[-1], "text": out[-1]["text"].rstrip() + w["text"].strip(), "end": w["end"]}
        else:
            out.append(w)
    return out


def group(words, max_words, pause=0.15, max_chars=28, hard_chars=None):
    hard_chars = hard_chars or int(max_chars * 1.3)   # absolute line limit (what fits the frame width)
    groups, cur = [], []
    for i, w in enumerate(words):
        if cur:
            gap = w["start"] - cur[-1]["end"]
            chars = sum(len(x["text"]) + 1 for x in cur) + len(w["text"])
            sentence_end = re.search(r"[.?!]$", cur[-1]["text"])
            over = len(cur) >= max_words or chars > max_chars
            # avoid orphans: let a sentence's final word join the line if it only overflows a little
            orphan = over and max_words > 1 and re.search(r"[.?!,]$", w["text"]) and chars <= min(max_chars * 1.3, hard_chars) \
                and len(cur) <= max_words
            if gap >= pause or sentence_end or (over and not orphan):
                groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def ass_time(t):
    t = max(0.0, t)
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass_col(hexcol, alpha=0):
    h = hexcol.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def esc(t):
    return t.replace("{", "(").replace("}", ")").replace("\\", "/")


def build(a):
    words = load(a.words)
    brand = json.load(open(a.brand)) if a.brand else {}
    col = brand.get("colors", {})
    fg = a.color or "#FFFFFF"   # video captions: white fill + dark outline; brand "text" is for light page backgrounds
    accent = a.accent or col.get("accent", "#FFD400")
    font = a.font or brand.get("fonts", {}).get("display", "Inter")
    W, H = (1080, 1920) if a.aspect == "9:16" else (1920, 1080) if a.aspect == "16:9" else (1080, 1080) if a.aspect == "1:1" else (1080, 1350)
    portrait = H > W
    # Safe zones: portrait captions ~600-700 px from bottom (clear of platform UI), landscape 80-120 px
    margin_v = int(H * 0.34) if portrait else int(H * 0.09)
    size = a.size or int(H * ({"pop": 0.052, "word": 0.075}.get(a.style, 0.042) if portrait else 0.055))
    max_words = {"pop": 3, "karaoke": 7, "clean": 5, "word": 1}[a.style]
    if a.max_words:
        max_words = a.max_words
    if a.upper:
        for w in words:
            w["text"] = w["text"].upper()
    border = 3 if a.style == "clean" else 1
    outline = 0 if a.style == "clean" else max(3, size // 12)
    back = ass_col("#000000", 0x60) if a.style == "clean" else ass_col("#000000", 0x80)
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{size},{ass_col(fg)},{ass_col(accent)},{ass_col('#000000')},{back},-1,0,0,0,100,100,0,0,{border},{outline},{0 if a.style=='clean' else 2},2,{int(W*0.08)},{int(W*0.08)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # Lines never wrap (WrapStyle 2), so cap characters by what fits between the side margins:
    # bold sans averages ~0.58 em per character. 9:16 pop at 100 px fits ~15, not the old 24 (+30%) that ran off-frame.
    fit = max(8, int(W * 0.84 / (size * 0.58)))
    style_chars = {"pop": 24, "karaoke": 42, "clean": 34, "word": 99}[a.style]
    groups = group(words, max_words, max_chars=min(style_chars, fit), hard_chars=fit)
    for gi, g in enumerate(groups):
        gstart = lambda k: max(groups[k][0]["start"] - 0.05, 0.1 if k == 0 else 0)
        start = gstart(gi)
        end = g[-1]["end"] + 0.12
        if gi + 1 < len(groups):
            end = min(end, gstart(gi + 1))  # never overlap the next group (it starts 0.05 s early)
        if a.style == "karaoke":
            parts, t = [], start
            for w in g:
                lead = max(0, int(round((w["start"] - t) * 100)))
                dur = max(1, int(round((w["end"] - w["start"]) * 100)))
                if lead:
                    parts.append(f"{{\\k{lead}}}")
                parts.append(f"{{\\kf{dur}}}{esc(w['text'])} ")
                t = w["end"]
            ev.append((start, end, "".join(parts).strip()))
        elif a.style == "pop":
            # one event per active word: whole group shown, active word in accent and scaled
            for wi, w in enumerate(g):
                ws = start if wi == 0 else w["start"]
                we = g[wi + 1]["start"] if wi + 1 < len(g) else end
                txt = []
                for wj, x in enumerate(g):
                    if wj == wi:
                        pop = "" if wi else "\\fscx80\\fscy80\\t(0,90,\\fscx100\\fscy100)"
                        txt.append(f"{{\\c{ass_col(accent)}\\fscx112\\fscy112{pop}}}{esc(x['text'])}{{\\c{ass_col(fg)}\\fscx100\\fscy100}}")
                    else:
                        txt.append(esc(x["text"]))
                intro = "{\\fad(60,0)}" if wi == 0 else ""
                ev.append((ws, we, intro + " ".join(txt)))
        elif a.style == "word":
            for w in g:
                ev.append((w["start"], max(w["end"], w["start"] + 0.18),
                           f"{{\\fscx70\\fscy70\\t(0,80,\\fscx100\\fscy100)\\c{ass_col(accent)}}}{esc(w['text'])}"))
        else:
            ev.append((start, end, "{\\fad(120,100)}" + " ".join(esc(w["text"]) for w in g)))
    with open(a.out, "w") as f:
        f.write(hdr)
        for s, e, t in ev:
            f.write(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{t}\n")
    print(f"{len(groups)} caption groups, {len(ev)} events, style={a.style}, {W}x{H} -> {a.out}")


def srt_like(a, vtt=False):
    words = load(a.words)
    groups = group(words, a.max_words, max_chars=42)

    def ts(t):
        h, r = divmod(max(0, t), 3600); m, s = divmod(r, 60)
        ms = int(round((s - int(s)) * 1000))
        sep = "." if vtt else ","
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{ms:03d}"
    with open(a.out, "w") as f:
        if vtt:
            f.write("WEBVTT\n\n")
        for i, g in enumerate(groups, 1):
            if not vtt:
                f.write(f"{i}\n")
            f.write(f"{ts(g[0]['start'])} --> {ts(g[-1]['end'] + 0.1)}\n{' '.join(w['text'] for w in g)}\n\n")
    print(f"{len(groups)} cues -> {a.out}")


def fix(a):
    j = json.load(open(a.words))
    words = j["words"] if isinstance(j, dict) else j
    text = " ".join(w["text"] for w in words)
    for rule in a.replace:
        wrong, right = rule.split("=", 1)
        wn, rn = wrong.split(), right.split()
        i = 0
        while i <= len(words) - len(wn):
            if [re.sub(r"[^\w']", "", w["text"]).lower() for w in words[i:i + len(wn)]] == [x.lower() for x in wn]:
                trail = re.sub(r"[\w']+$", "", words[i + len(wn) - 1]["text"]) if False else re.findall(r"[^\w']*$", words[i + len(wn) - 1]["text"])[0]
                span = words[i:i + len(wn)]
                s, e = span[0]["start"], span[-1]["end"]
                step = (e - s) / len(rn)
                new = [{"text": t, "start": round(s + k * step, 3), "end": round(s + (k + 1) * step, 3)} for k, t in enumerate(rn)]
                new[-1]["text"] += trail
                words[i:i + len(wn)] = new
                i += len(rn)
            else:
                i += 1
    out = {"words": words} if not isinstance(j, dict) else {**j, "words": words}
    json.dump(out, open(a.out or a.words, "w"), indent=1)
    print(f"Applied {len(a.replace)} replacement rule(s) -> {a.out or a.words}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    b = s.add_parser("build"); b.add_argument("words"); b.add_argument("out")
    b.add_argument("--style", choices=["pop", "karaoke", "clean", "word"], default="pop")
    b.add_argument("--aspect", choices=["9:16", "16:9", "1:1", "4:5"], default="9:16")
    b.add_argument("--brand"); b.add_argument("--font"); b.add_argument("--color"); b.add_argument("--accent")
    b.add_argument("--size", type=int); b.add_argument("--max-words", type=int); b.add_argument("--upper", action="store_true")
    b.set_defaults(fn=build)
    for name, vtt in (("srt", False), ("vtt", True)):
        x = s.add_parser(name); x.add_argument("words"); x.add_argument("out"); x.add_argument("--max-words", type=int, default=7)
        x.set_defaults(fn=lambda a, v=vtt: srt_like(a, v))
    f = s.add_parser("fix"); f.add_argument("words"); f.add_argument("--replace", action="append", required=True); f.add_argument("--out")
    f.set_defaults(fn=fix)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
