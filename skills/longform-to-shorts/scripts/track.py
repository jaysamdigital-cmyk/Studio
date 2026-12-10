#!/usr/bin/env python3
"""track.py - speaker-tracking reframe: a 9:16 (or 4:5, 1:1) crop that follows the main face.

  track   video --out track.json         detect faces (OpenCV YuNet), pick the speaker, smooth a virtual camera
  render  video track.json out.mp4       apply the moving crop with ffmpeg (audio copied)
  auto    video out.mp4                  both

Needs: opencv-python-headless (>= 4.8; FaceDetectorYN) + numpy, ffmpeg.
Model: YuNet 2023mar (MIT, OpenCV Zoo), downloaded once to ~/.cache/studio/ and checked by sha256.

Camera behaviour (motion-craft: no jitter, no whip pans):
- dead zone: the camera only moves when the face leaves the middle --deadzone of the crop
- eased follow: exponential approach, --follow seconds to close ~63% of the gap
- shot cuts (histogram jump) snap straight to the new face instead of panning
- speaker switches need the other face to be bigger for --switch seconds (no ping-pong)
- no face: the camera holds where it was (centre at the start)
"""
import argparse
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL_URL = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
MODEL_SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
ASPECTS = {"9:16": (9, 16), "4:5": (4, 5), "1:1": (1, 1)}
SIZES = {"9:16": "1080x1920", "4:5": "1080x1350", "1:1": "1080x1080"}


def model_path(arg=None):
    p = Path(arg) if arg else Path.home() / ".cache/studio/face_detection_yunet_2023mar.onnx"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading YuNet face model -> {p}", file=sys.stderr)
        urllib.request.urlretrieve(MODEL_URL, p)
    if hashlib.sha256(p.read_bytes()).hexdigest() != MODEL_SHA and not arg:
        p.unlink()
        sys.exit("face model checksum mismatch - deleted; check the download source")
    return p


def c_track(a):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(a.video))
    if not cap.isOpened():
        sys.exit(f"cannot open {a.video}")
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    rw, rh = ASPECTS[a.aspect]
    cw = min(W, round(H * rw / rh / 2) * 2)          # crop width in source pixels (full height)
    scale = min(1.0, a.detect_width / W)
    det = cv2.FaceDetectorYN.create(str(model_path(a.model)), "", (round(W * scale), round(H * scale)), a.min_score, 0.3, 50)
    step = max(1, round(fps / a.sample_fps))
    dt = step / fps

    samples, prev_hist, cam, target, rival_t = [], None, W / 2, None, 0.0
    for i in range(0, n, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i)
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, (round(W * scale), round(H * scale))) if scale < 1 else frame
        hist = cv2.calcHist([cv2.cvtColor(small, cv2.COLOR_BGR2HSV)], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        cut = prev_hist is not None and cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL) < a.cut_threshold
        prev_hist = hist
        _, faces = det.detect(small)
        faces = [] if faces is None else [(f[0] / scale + f[2] / scale / 2, f[2] * f[3] / scale ** 2, float(f[14])) for f in faces]
        faces.sort(key=lambda f: -f[1] * f[2])            # biggest, most confident first
        snap = cut
        if faces:
            best = faces[0]
            if target is None or cut:              # first face, or a new shot: frame it straight away
                target, rival_t, snap = best[0], 0.0, True
            else:
                near = min(faces, key=lambda f: abs(f[0] - target))
                if near is best:
                    target, rival_t = best[0], 0.0
                else:
                    rival_t += dt
                    if rival_t >= a.switch:
                        target, rival_t = best[0], 0.0
                    elif abs(near[0] - target) < cw * 0.35:
                        target = near[0]
        want = target if target is not None else W / 2
        if snap:
            cam = want
        elif abs(want - cam) > cw * a.deadzone / 2:
            edge = want - np.sign(want - cam) * cw * a.deadzone / 2   # bring the face back inside the dead zone
            cam += (edge - cam) * (1 - np.exp(-dt / a.follow))
        cam = float(min(max(cam, cw / 2), W - cw / 2))
        samples.append({"t": round(i / fps, 3), "cx": round(cam, 1), "faces": len(faces), "cut": bool(snap)})
    cap.release()
    found = sum(1 for s in samples if s["faces"])
    out = {"video": str(a.video), "width": W, "height": H, "fps": fps, "crop_w": cw, "crop_h": H, "aspect": a.aspect,
           "samples": samples, "face_coverage": round(found / max(1, len(samples)), 3)}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(f"{len(samples)} samples, face found in {out['face_coverage']:.0%}, crop {cw}x{H} -> {a.out}")
    if out["face_coverage"] < 0.5:
        print("warning: face found in under half the samples - consider --mode blur for this clip", file=sys.stderr)
    return out


def c_render(a, tr=None):
    tr = tr or json.loads(Path(a.track).read_text())
    W, cw, fps, S = tr["width"], tr["crop_w"], tr["fps"], tr["samples"]
    ow, oh = map(int, (a.size or SIZES[tr["aspect"]]).split("x"))
    cmds = Path(a.out).with_suffix(".crop.cmd")
    lines, j = [], 0
    nframes = int(round(S[-1]["t"] * fps)) + int(fps) + 1
    for f in range(nframes):          # per-frame linear interpolation; cuts jump
        t = f / fps
        while j + 1 < len(S) and S[j + 1]["t"] <= t:
            j += 1
        if j + 1 < len(S) and not S[j + 1]["cut"]:
            k = (t - S[j]["t"]) / max(1e-6, S[j + 1]["t"] - S[j]["t"])
            cx = S[j]["cx"] + (S[j + 1]["cx"] - S[j]["cx"]) * min(1, max(0, k))
        else:
            cx = S[j]["cx"]
        x = int(round(min(max(cx - cw / 2, 0), W - cw)))
        lines.append(f"{t:.4f} crop@cam x {x};")
    cmds.write_text("\n".join(lines) + "\n")
    x0 = lines[0].split()[-1].rstrip(";")
    vf = f"sendcmd=f='{cmds}',crop@cam=w={cw}:h={tr['crop_h']}:x={x0}:y=0,scale={ow}:{oh}:flags=lanczos,setsar=1"
    cmd = ["ffmpeg", "-v", "error", "-y" if a.force else "-n", "-i", str(a.video), "-vf", vf,
           "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", str(a.out)]
    subprocess.run(cmd, check=True)
    print(f"reframed -> {a.out} ({ow}x{oh})")


def c_auto(a):
    a.out, final = str(Path(a.final).with_suffix(".track.json")), a.final
    tr = c_track(a)
    a.out = final
    c_render(a, tr)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)

    def tracking(x):
        x.add_argument("--aspect", default="9:16", choices=list(ASPECTS)); x.add_argument("--sample-fps", type=float, default=6)
        x.add_argument("--deadzone", type=float, default=0.3, help="fraction of crop width the face may move in without panning")
        x.add_argument("--follow", type=float, default=0.35, help="seconds for the camera to close ~63%% of the gap")
        x.add_argument("--switch", type=float, default=1.5, help="seconds another face must dominate before switching")
        x.add_argument("--cut-threshold", type=float, default=0.55); x.add_argument("--min-score", type=float, default=0.6)
        x.add_argument("--detect-width", type=int, default=640); x.add_argument("--model")

    def rendering(x):
        x.add_argument("--size", help="output WxH (default from aspect)"); x.add_argument("--force", action="store_true")

    x = s.add_parser("track"); x.add_argument("video"); x.add_argument("--out", default="track.json"); tracking(x); x.set_defaults(fn=c_track)
    x = s.add_parser("render"); x.add_argument("video"); x.add_argument("track"); x.add_argument("out"); rendering(x); x.set_defaults(fn=c_render)
    x = s.add_parser("auto"); x.add_argument("video"); x.add_argument("final"); tracking(x); rendering(x); x.set_defaults(fn=c_auto)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
