#!/usr/bin/env python3
"""build.py - generate a branded HyperFrames project from a promo spec (same JSON as motion-graphics).

  python3 build.py promo.json --out projects/acme_promo [--format 9:16|16:9|1:1|4:5] [--brand brand.json] [--music track.mp3]

Writes index.html (root: scene hosts, optional music, editable copy variables), compositions/sNN-<type>.html
(one scene each, own paused GSAP timeline), assets/ (local GSAP, fonts, logo, music), hyperframes.json, SPEC.md.
Then: render.sh <project> to check, render (versioned) and make a review sheet.
Scene types: hook {text, accent?} | points {title?, items[]} | stat {value, prefix?, suffix?, label} | cta {text, sub?}
"""
import argparse, html, json, re, shutil, subprocess, sys
from pathlib import Path

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
BUNDLED = {"Inter", "Montserrat", "Outfit", "Nunito", "Oswald", "League Gothic", "Archivo Black", "Space Mono", "IBM Plex Mono",
           "JetBrains Mono", "EB Garamond", "Playfair Display", "Source Code Pro", "Noto Sans JP", "Roboto", "Open Sans", "Lato", "Poppins"}
GSAP_VERSION = "3.14.2"
OVERLAP = 0.4   # colour wipe between scenes
E = html.escape


def words(s):
    t = {"hook": s.get("text", ""), "points": " ".join([s.get("title", "")] + s.get("items", [])),
         "stat": "x " + s.get("label", ""), "cta": s.get("text", "") + " " + s.get("sub", "")}[s["type"]]
    return len(t.split())


def scene_len(s, last):   # motion-craft: enter 0.7 s + hold 0.5 s + 0.3 s per word; floors 1.6 s (2.8 s last)
    return round(max(2.8 if last else 1.6, 0.7 + 0.5 + 0.3 * words(s)) + (0 if last else OVERLAP), 2)


def colors(spec, brand_file):
    c = dict(spec.get("brand", {}).get("colors", {}))
    if brand_file:
        b = json.load(open(brand_file)); bc = b.get("colors", b)
        c.update({k: v for k, v in {"bg": bc.get("bg"), "ink": bc.get("text") or bc.get("ink"), "accent": bc.get("accent"),
                                    "alt": bc.get("alt") or bc.get("secondary"), "on_accent": bc.get("on_accent"),
                                    "accent_text": bc.get("accent_text"), "accent_strong": bc.get("accent_strong")}.items() if v})
    c.setdefault("bg", "#F4EFE6"); c.setdefault("ink", "#1E1B18"); c.setdefault("accent", "#C8553D"); c.setdefault("alt", "#2F4B3A")
    c.setdefault("on_accent", "#FFFFFF"); c.setdefault("accent_text", c["accent"])
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec"); ap.add_argument("--out", required=True); ap.add_argument("--format"); ap.add_argument("--brand")
    ap.add_argument("--music"); ap.add_argument("--music-volume", type=float, default=0.5); ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec)); base = Path(a.spec).resolve().parent
    fmt = a.format or spec.get("format", "9:16"); W, H = SIZES[fmt]; portrait = H > W
    out = Path(a.out)
    if out.exists() and any(out.iterdir()) and not a.force:
        sys.exit(f"{out} exists and isn't empty (use --force to rebuild; renders inside it are kept)")
    for d in ("compositions", "assets/vendor", "assets/fonts", "assets/img", "assets/audio"):
        (out / d).mkdir(parents=True, exist_ok=True)
    c = colors(spec, a.brand); brand = spec.get("brand", {})
    font = brand.get("font", "Inter"); font_face = ""
    if brand.get("fontFile"):
        ff = (base / brand["fontFile"]).resolve(); shutil.copy2(ff, out / "assets/fonts" / ff.name)
        font_face = f"@font-face {{ font-family: '{font}'; src: url('assets/fonts/{ff.name}'); font-weight: 100 900; }}"
    elif font not in BUNDLED:
        print(f"warning: font '{font}' isn't bundled with HyperFrames; add brand.fontFile or it falls back", file=sys.stderr)
    logo = ""
    if brand.get("logo"):
        lf = (base / brand["logo"]).resolve(); shutil.copy2(lf, out / "assets/img" / lf.name); logo = f"assets/img/{lf.name}"
    vendor_gsap(out)

    unit = min(W, H); pad_x = round(W * 0.10); pad_top = round(H * 0.12); pad_bottom = round(H * (0.22 if portrait else 0.12))
    scenes = spec["scenes"]; t = 0.0; hosts = []; variables = []
    for i, s in enumerate(scenes, 1):
        last = i == len(scenes); dur = scene_len(s, last); sid = f"s{i}"
        bg = {"hook": c["bg"], "points": c["alt"], "stat": c["bg"], "cta": c["accent"]}[s["type"]]
        markup, script, vars_ = SCENES[s["type"]](s, sid, dur, c, unit, W, portrait, logo, last)
        variables += vars_
        (out / f"compositions/{sid}-{s['type']}.html").write_text(SCENE_TPL.format(
            sid=sid, W=W, H=H, dur=dur, bg=bg, font=font, font_face=font_face, pad_x=pad_x, pad_top=pad_top, pad_bottom=pad_bottom,
            markup=markup, script=script, gsap=f"assets/vendor/gsap.min.js", first="true" if i == 1 else "false", overlap=OVERLAP))
        hosts.append(f'''      <div id="{sid}-host" class="clip" data-composition-id="{sid}" data-composition-src="compositions/{sid}-{s['type']}.html"
        data-start="{round(t, 2)}" data-duration="{dur}" data-track-index="{i}" data-track-kind="graphics" data-width="{W}" data-height="{H}"
        data-layout-allow-overlap style="z-index:{i}"></div>''')
        t += dur - (0 if last else OVERLAP)
    total = round(t, 2)
    audio = ""
    if a.music:
        mf = Path(a.music).resolve(); shutil.copy2(mf, out / "assets/audio" / mf.name)
        audio = (f'      <audio id="music" class="clip" src="assets/audio/{mf.name}" data-start="0" data-duration="{total}" '
                 f'data-volume="{a.music_volume}" data-fade-in="0.3" data-fade-out="1.5" data-track-index="0"></audio>')
    (out / "index.html").write_text(ROOT_TPL.format(title=E(brand.get("name", "Promo")), W=W, H=H, total=total, bg=c["bg"],
        variables=E(json.dumps(variables), quote=True), hosts="\n".join(hosts), audio=audio))
    (out / "hyperframes.json").write_text(json.dumps({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}}, indent=2) + "\n")
    (out / "meta.json").write_text(json.dumps({"id": out.name, "name": out.name}) + "\n")
    (out / ".gitignore").write_text("renders/\nnode_modules/\n.hyperframes/\n")
    (out / "SPEC.md").write_text(f"# {brand.get('name', 'Promo')}\n\nGenerated by skills/hyperframes-house from `{Path(a.spec).name}` "
        f"({fmt}, {W}x{H}, {total}s, {len(scenes)} scenes). Copy is editable as variables in the HyperFrames desktop app / preview.\n"
        "Rebuild with `build.py --force` after changing the spec; hand edits to compositions/ are lost on rebuild.\n")
    print(f"Built {out} ({fmt} {W}x{H}, {total}s, {len(scenes)} scenes). Next: bash {Path(__file__).parent / 'render.sh'} {out}")


def vendor_gsap(out):
    cache = Path(__file__).resolve().parent.parent / ".cache" / f"gsap-{GSAP_VERSION}.min.js"
    if not cache.exists():
        cache.parent.mkdir(exist_ok=True)
        tmp = cache.parent / "npm"
        subprocess.run(["npm", "i", "--no-audit", "--no-fund", "--prefix", str(tmp), f"gsap@{GSAP_VERSION}"], check=True, capture_output=True)
        shutil.copy2(tmp / "node_modules/gsap/dist/gsap.min.js", cache)
    shutil.copy2(cache, out / "assets/vendor/gsap.min.js")


def fit_px(text, size, avail, k=0.6):   # keep long words/numbers inside the title-safe width
    return round(min(size, avail / max(1, len(text)) / k))


def hook(s, sid, dur, c, unit, W, portrait, logo, last):
    ws = s["text"].split(); acc = s.get("accent", len(ws) - 1)
    size = round(unit * (0.13 if portrait else 0.115)); longest = max(ws, key=len)
    size = fit_px(longest, size, W * 0.8, 0.62)
    spans = " ".join(f'<span class="w" id="{sid}-w{j}" style="color:{c["accent_text"] if j == acc else c["ink"]}">{E(w)}</span>' for j, w in enumerate(ws))
    markup = f'''<div id="{sid}-box" class="box clip" data-start="0" data-duration="{dur}">
      <div id="{sid}-rule" class="rule" style="background:{c['accent']}"></div>
      <h1 id="{sid}-text" class="big" style="font-size:{size}px;color:{c['ink']}">{spans}</h1>
    </div>'''
    # data-var-text would replace the word spans, so an override rebuilds them here (before tweens bind)
    rebuild = f'''// scene-scoped getVariables() omits top-level --variables overrides (hyperframes 0.10.x), so merge the global map too
    const V{sid} = Object.assign({{}}, (window.__hyperframes && window.__hyperframes.getVariables && window.__hyperframes.getVariables()) || {{}}, window.__hfVariables || {{}});
    if (typeof V{sid}["{sid}_text"] === "string" && V{sid}["{sid}_text"] !== {json.dumps(s["text"])}) {{
      const h = document.querySelector("#{sid}-text"), ws = V{sid}["{sid}_text"].trim().split(/\\s+/);
      h.textContent = "";
      ws.forEach((w, j) => {{ const sp = document.createElement("span"); sp.className = "w"; sp.textContent = w;
        sp.style.color = j === ws.length - 1 ? "{c['accent_text']}" : "{c['ink']}"; h.appendChild(sp); h.appendChild(document.createTextNode(" ")); }});
    }}
    '''
    script = rebuild + f'''tl.fromTo("#{sid}-rule", {{scaleX: 0}}, {{scaleX: 1, duration: 0.5, ease: "expo.out"}}, ENTER);
    tl.fromTo("#{sid}-text .w", {{opacity: 0, filter: "blur(10px)", y: 18}}, {{opacity: 1, filter: "blur(0px)", y: 0, duration: 0.4, ease: "expo.out", stagger: 0.067}}, ENTER + 0.05);'''
    return markup, script, [{"id": f"{sid}_text", "type": "string", "label": f"Scene {sid[1:]} hook", "default": s["text"]}]


def points(s, sid, dur, c, unit, W, portrait, logo, last):
    size = round(unit * (0.085 if portrait else 0.08)); title_size = round(unit * 0.045)
    items = "".join(f'''<li id="{sid}-i{j}" class="item"><span class="dot" style="background:{c['accent']}"></span><span>{E(x)}</span></li>''' for j, x in enumerate(s["items"]))
    title = f'<p id="{sid}-title" class="kicker" style="font-size:{title_size}px;color:{c["bg"]}">{E(s["title"])}</p>' if s.get("title") else ""
    markup = f'''<div id="{sid}-box" class="box clip" data-start="0" data-duration="{dur}">
      {title}<ul id="{sid}-list" class="list" style="font-size:{size}px;color:{c['bg']}">{items}</ul>
    </div>'''
    script = f'''tl.fromTo("#{sid}-title", {{opacity: 0, y: 12}}, {{opacity: 1, y: 0, duration: 0.35, ease: "power3.out"}}, ENTER);
    tl.fromTo("#{sid}-list .item", {{opacity: 0, x: -{round(unit * 0.04)}}}, {{opacity: 1, x: 0, duration: 0.45, ease: "power3.out", stagger: 0.35}}, ENTER + 0.25);'''
    return markup, script, []


def stat(s, sid, dur, c, unit, W, portrait, logo, last):
    full = f'{s.get("prefix", "")}{s["value"]}{s.get("suffix", "")}'
    size = fit_px(full, round(unit * (0.5 if portrait else 0.42)), W * (0.72 if portrait else 0.6), 0.62)
    label_size = round(unit * (0.07 if portrait else 0.055))
    markup = f'''<div id="{sid}-box" class="box clip" data-start="0" data-duration="{dur}">
      <div id="{sid}-num" class="num" style="font-size:{size}px;color:{c['accent_text']}">{E(full)}</div>
      <p id="{sid}-label" class="label" style="font-size:{label_size}px;color:{c['ink']}" data-var-text="{sid}_label">{E(s['label'])}</p>
    </div>'''
    pre, suf = json.dumps(s.get("prefix", "")), json.dumps(s.get("suffix", ""))
    script = f'''const n{sid} = {{v: 0}}; const el{sid} = document.querySelector("#{sid}-num");
    tl.to(n{sid}, {{v: {s["value"]}, duration: 0.95, ease: "expo.out", onUpdate: () => {{ el{sid}.textContent = {pre} + Math.round(n{sid}.v) + {suf}; }}}}, ENTER - 0.2);
    tl.fromTo("#{sid}-num", {{opacity: 0, y: 30}}, {{opacity: 1, y: 0, duration: 0.4, ease: "expo.out"}}, ENTER - 0.2);
    tl.fromTo("#{sid}-label", {{opacity: 0, filter: "blur(8px)"}}, {{opacity: 1, filter: "blur(0px)", duration: 0.4, ease: "expo.out"}}, ENTER + 0.45);'''
    return markup, script, [{"id": f"{sid}_label", "type": "string", "label": f"Scene {sid[1:]} stat label", "default": s["label"]}]


def cta(s, sid, dur, c, unit, W, portrait, logo, last):
    size = fit_px(max(s["text"].split(), key=len), round(unit * (0.11 if portrait else 0.09)), W * 0.8, 0.62)
    logo_html = f'<img id="{sid}-logo" class="logo" src="{logo}" alt="" style="height:{round(unit * 0.12)}px">' if logo else ""
    sub = f'<p id="{sid}-sub" class="sub" style="font-size:{round(unit * 0.045)}px;color:{c["on_accent"]}" data-var-text="{sid}_sub">{E(s["sub"])}</p>' if s.get("sub") else ""
    markup = f'''<div id="{sid}-box" class="box center clip" data-start="0" data-duration="{dur}">
      {logo_html}<h1 id="{sid}-text" class="big" style="font-size:{size}px;color:{c['on_accent']}" data-var-text="{sid}_text">{E(s['text'])}</h1>{sub}
    </div>'''
    script = f'''tl.fromTo("#{sid}-text", {{opacity: 0, scale: 0.86}}, {{opacity: 1, scale: 1, duration: 0.6, ease: "back.out(1.6)"}}, ENTER);
    {"tl.fromTo('#" + sid + "-logo', {opacity: 0, y: -14}, {opacity: 1, y: 0, duration: 0.4, ease: 'power3.out'}, ENTER - 0.1);" if logo else ""}
    {"tl.fromTo('#" + sid + "-sub', {opacity: 0}, {opacity: 1, duration: 0.3}, ENTER + 0.35);" if s.get("sub") else ""}'''
    v = [{"id": f"{sid}_text", "type": "string", "label": "CTA", "default": s["text"]}]
    if s.get("sub"):
        v.append({"id": f"{sid}_sub", "type": "string", "label": "CTA line 2", "default": s["sub"]})
    return markup, script, v


SCENES = {"hook": hook, "points": points, "stat": stat, "cta": cta}

SCENE_TPL = '''<template>
  <style>
    {font_face}
    #root {{ position: absolute; inset: 0; overflow: hidden; font-family: '{font}', Inter, sans-serif; }}
    #root .bg {{ position: absolute; inset: 0; background: {bg}; }}
    #root .box {{ position: absolute; left: {pad_x}px; right: {pad_x}px; top: {pad_top}px; bottom: {pad_bottom}px;
      display: flex; flex-direction: column; justify-content: center; align-items: flex-start; }}
    #root .box.center {{ align-items: center; text-align: center; }}
    #root .big {{ margin: 0; font-weight: 900; line-height: 1.02; letter-spacing: -0.035em; }}
    #root .w {{ display: inline-block; }}
    #root .rule {{ width: 22%; height: 10px; border-radius: 5px; margin-bottom: 0.6em; transform-origin: left center; }}
    #root .kicker {{ margin: 0 0 0.8em; font-weight: 700; opacity: 0.85; letter-spacing: 0.02em; }}
    #root .list {{ list-style: none; margin: 0; padding: 0; font-weight: 800; line-height: 1.12; }}
    #root .item {{ display: flex; align-items: center; gap: 0.45em; margin: 0.28em 0; }}
    #root .dot {{ width: 0.28em; height: 0.28em; border-radius: 50%; flex: none; }}
    #root .num {{ font-weight: 900; line-height: 0.9; letter-spacing: -0.05em; font-variant-numeric: tabular-nums; }}
    #root .label {{ margin: 0.5em 0 0; font-weight: 700; line-height: 1.15; max-width: 90%; }}
    #root .sub {{ margin: 0.9em 0 0; font-weight: 600; letter-spacing: 0.02em; }}
    #root .logo {{ margin-bottom: 0.6em; }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    <div id="{sid}-bg" class="bg clip" data-start="0" data-duration="{dur}"></div>
    {markup}
  </div>
  <script src="{gsap}"></script>
  <script>
    (function () {{
    const tl = gsap.timeline({{ paused: true }});
    const FIRST = {first}, ENTER = FIRST ? 0.15 : {overlap} + 0.1, DUR = {dur};
    // colour wipe in from below over the previous scene (scenes overlap by {overlap}s)
    if (!FIRST) tl.fromTo("#{sid}-bg", {{clipPath: "inset(100% 0 0 0)"}}, {{clipPath: "inset(0% 0 0 0)", duration: {overlap}, ease: "power3.inOut"}}, 0);
    tl.set("#{sid}-box", {{opacity: 1}}, 0);
    {script}
    window.__timelines = window.__timelines || {{}};
    window.__timelines["{sid}"] = tl;
    }})();
  </script>
</template>
'''

ROOT_TPL = '''<!doctype html>
<html lang="en" data-composition-variables="{variables}">
  <head>
    <meta charset="UTF-8" />
    <title>{title}</title>
    <script src="assets/vendor/gsap.min.js"></script>
    <style>
      html, body {{ margin: 0; padding: 0; width: {W}px; height: {H}px; overflow: hidden; background: {bg}; }}
      #root {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
{hosts}
{audio}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
'''

if __name__ == "__main__":
    main()
