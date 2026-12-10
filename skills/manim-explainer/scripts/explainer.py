#!/usr/bin/env python3
"""explainer.py - data and process explainer clips with Manim Community Edition, driven by JSON.

  python explainer.py spec.json --out chart_v1.mp4 [--aspect 9:16|16:9|1:1] [--brand brand.json] [--quality l|m|h]

spec.json: {"title": "...", "scenes": [
   {"type": "bars", "heading": "...", "unit": "%", "items": [["Organic", 42], ["Paid", 31]]},
   {"type": "steps", "heading": "...", "items": ["Audit", "Fix", "Grow"]},
   {"type": "statement", "text": "...", "sub": "..."}]}
No LaTeX needed (Text only). Renders with Cairo on CPU.
"""
import argparse, json, os, shutil, sys, tempfile
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("spec"); ap.add_argument("--out", required=True); ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1"])
ap.add_argument("--brand"); ap.add_argument("--quality", default="h", choices=["l", "m", "h"]); ap.add_argument("--fps", type=int, default=30)
A = ap.parse_args()
if Path(A.out).exists():
    sys.exit(f"{A.out} exists: never overwrite renders, use a new _vN name")

from manim import *  # noqa: E402

SPEC = json.load(open(A.spec))
B = json.load(open(A.brand)) if A.brand else {}
col = B.get("colors", {})
BG, INK, ACC = col.get("bg", "#F4EFE6"), col.get("ink", col.get("text", "#1C1A17")), col.get("accent_strong", col.get("accent", "#C8553D"))
MUTED = col.get("muted", "#8A8178"); FONT = B.get("fonts", {}).get("body", "Inter") if isinstance(B.get("fonts"), dict) else "Inter"
H = {"l": 854, "m": 1280, "h": 1920}[A.quality] if A.aspect == "9:16" else {"l": 480, "m": 720, "h": 1080}[A.quality]
W = {"9:16": H * 9 // 16, "16:9": H * 16 // 9, "1:1": H}[A.aspect] // 2 * 2   # H.264 + yuv420p need even sizes (480p 16:9 = 853)
config.pixel_width, config.pixel_height, config.frame_rate = W, H, A.fps
config.frame_height = 8.0; config.frame_width = 8.0 * W / H
config.background_color = BG
PORTRAIT = A.aspect == "9:16"
FW = config.frame_width
SAFE_BOTTOM = -config.frame_height / 2 + config.frame_height * 0.22   # keep clear of the bottom fifth (9:16 UI)


def T(s, size, color=INK, weight=BOLD):
    t = Text(s, font=FONT, color=color, weight=weight).scale(size)
    if t.width > FW * 0.84:
        t.scale_to_fit_width(FW * 0.84)
    return t


class Explainer(Scene):
    def hold(self, words):
        self.wait(max(1.2, 0.5 + 0.3 * words))   # read time: 0.5 s + 0.3 s per word (motion-craft)

    def heading(self, text):
        h = T(text, 0.55 if PORTRAIT else 0.6).to_edge(UP, buff=1.0 if PORTRAIT else 0.6)
        self.play(FadeIn(h, shift=0.3 * DOWN, run_time=0.5, rate_func=rate_functions.ease_out_cubic))
        return h

    def bars(self, s):
        h = self.heading(s["heading"]); items = s["items"]; unit = s.get("unit", "")
        mx = max(v for _, v in items); n = len(items)
        top, bottom = h.get_bottom()[1] - 0.6, SAFE_BOTTOM
        rowh = min(1.6 if PORTRAIT else 1.1, (top - bottom) / n); maxw = FW * (0.52 if PORTRAIT else 0.6)
        left = -FW / 2 + FW * 0.08
        group = VGroup()
        for i, (label, v) in enumerate(items):
            y = top - rowh * (i + 0.5)
            lab = T(label, 0.42 if PORTRAIT else 0.34, INK, NORMAL).move_to([left, y + rowh * 0.22, 0], aligned_edge=LEFT)
            bar = Rectangle(width=max(0.05, maxw * v / mx), height=rowh * 0.3, fill_color=ACC if i == 0 else MUTED, fill_opacity=1, stroke_width=0)
            bar.move_to([left, y - rowh * 0.12, 0], aligned_edge=LEFT)
            tracker = ValueTracker(0)
            num = always_redraw(lambda b=bar, t=tracker: T(f"{t.get_value():.0f}{unit}", 0.4 if PORTRAIT else 0.32, INK).next_to(b, RIGHT, buff=0.15))
            group.add(lab, bar)
            self.add(num)
            self.play(FadeIn(lab, run_time=0.25), GrowFromEdge(bar, LEFT, run_time=0.6, rate_func=rate_functions.ease_out_cubic),
                      tracker.animate(run_time=0.6, rate_func=rate_functions.ease_out_cubic).set_value(v))
        self.hold(len(s["heading"].split()) + 2 * n)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.35)

    def steps(self, s):
        h = self.heading(s["heading"]); items = s["items"]; n = len(items)
        top, bottom = h.get_bottom()[1] - 0.7, SAFE_BOTTOM
        gap = min(1.6 if PORTRAIT else 1.2, (top - bottom) / n)
        dots = []
        for i, txt in enumerate(items):
            y = top - gap * (i + 0.5)
            dot = Circle(radius=0.22, fill_color=ACC, fill_opacity=1, stroke_width=0).move_to([-FW / 2 + FW * 0.12, y, 0])
            num = T(str(i + 1), 0.28, BG).move_to(dot)
            lab = T(txt, 0.46 if PORTRAIT else 0.4, INK, NORMAL).next_to(dot, RIGHT, buff=0.35)
            if dots:
                self.play(Create(Line(dots[-1].get_bottom(), dot.get_top(), color=MUTED, stroke_width=3)), run_time=0.2)
            self.play(GrowFromCenter(dot), FadeIn(num), FadeIn(lab, shift=0.2 * RIGHT), run_time=0.4)
            dots.append(dot)
        self.hold(sum(len(x.split()) for x in items) + len(s["heading"].split()))
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.35)

    def statement(self, s):
        t = T(s["text"], 0.7 if PORTRAIT else 0.8)
        if PORTRAIT and len(s["text"]) > 18:
            words = s["text"].split(); mid = len(words) // 2
            t = VGroup(T(" ".join(words[:mid]), 0.7), T(" ".join(words[mid:]), 0.7, ACC)).arrange(DOWN, buff=0.25)
        grp = VGroup(t)
        if s.get("sub"):
            grp.add(T(s["sub"], 0.32, MUTED, NORMAL).next_to(t, DOWN, buff=0.4))
        grp.move_to(ORIGIN + 0.4 * UP)
        self.play(FadeIn(grp, scale=0.92, run_time=0.5, rate_func=rate_functions.ease_out_back))
        self.hold(len(s["text"].split()) + len(s.get("sub", "").split()))
        self.play(FadeOut(grp), run_time=0.35)

    def construct(self):
        for s in SPEC["scenes"]:
            getattr(self, s["type"])(s)


tmp = tempfile.mkdtemp()
config.media_dir = tmp; config.output_file = "explainer"; config.disable_caching = True; config.verbosity = "WARNING"
config.progress_bar = "none"
Explainer().render()
mp4 = next(Path(tmp).rglob("explainer.mp4"))
shutil.move(str(mp4), A.out); shutil.rmtree(tmp, ignore_errors=True)
print(f"Wrote {A.out} ({W}x{H}@{A.fps})")
