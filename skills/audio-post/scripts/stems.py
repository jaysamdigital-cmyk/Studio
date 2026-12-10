#!/usr/bin/env python3
"""stems.py - split a mix into stems with Demucs v4 (MIT code; htdemucs weights from Meta, MIT). CPU works.

  split  song.mp3 --out stems/               vocals, drums, bass, other   (htdemucs, 4 stems)
  split  interview.mp4 --two vocals          vocals + no_vocals           (dialogue isolation / karaoke / remix)
  split  ... --model htdemucs_ft             fine-tuned: better, ~4x slower; htdemucs_6s adds guitar + piano

Uses demucs' model + apply_model directly; audio is read with ffmpeg (any format, incl. video) and written with
soundfile, so it does not depend on torchaudio's I/O backends (torchaudio >= 2.9 needs torchcodec to save).
Weights download once from dl.fbaipublicfiles.com to ~/.cache/torch/hub. Outputs never overwrite (stems_v2/).

Uses: pull a voice off background music for re-mixing or captions, remove music you don't have a licence for,
make an instrumental for an ad, isolate drums for beat-synced editing (then `audio.py beats`).
Only process audio the client owns or has rights to; separation doesn't change who owns it.
"""
import argparse
import subprocess
import sys
from pathlib import Path


def load(path, sr):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy()


def free_dir(d: Path) -> Path:
    if not d.exists() or not any(d.iterdir()):
        return d
    v = 2
    while (d.parent / f"{d.name}_v{v}").exists():
        v += 1
    return d.parent / f"{d.name}_v{v}"


def c_split(a):
    import numpy as np
    import soundfile as sf
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    torch.set_num_threads(max(1, a.threads))
    model = get_model(a.model)
    model.eval()
    wav = torch.from_numpy(load(a.input, model.samplerate))
    ref = wav.mean(0)
    mean, std = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        out = apply_model(model, ((wav - mean) / std)[None], shifts=a.shifts, split=True, overlap=0.25, progress=False)[0]
    out = out * std + mean
    stems = dict(zip(model.sources, out))
    if a.two:
        keep = stems.pop(a.two)
        stems = {a.two: keep, f"no_{a.two}": sum(stems.values())}
    d = free_dir(Path(a.out) / Path(a.input).stem)
    d.mkdir(parents=True, exist_ok=True)
    for name, x in stems.items():
        y = x.numpy().T
        peak = float(np.abs(y).max())
        if peak > 0.999:                       # stems can exceed full scale; never clip on write
            y = y / peak * 0.999
        dst = d / f"{name}.{a.format}"
        sf.write(dst, y, model.samplerate, subtype="PCM_24" if a.format == "wav" else None)
        print(f"{name:>10} -> {dst}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("split"); x.add_argument("input"); x.add_argument("--out", default="stems")
    x.add_argument("--model", default="htdemucs", choices=["htdemucs", "htdemucs_ft", "htdemucs_6s", "mdx_extra"])
    x.add_argument("--two", choices=["vocals", "drums", "bass", "other"], help="two stems: this one and everything else")
    x.add_argument("--shifts", type=int, default=1, help="more = slightly better, linearly slower")
    x.add_argument("--threads", type=int, default=4); x.add_argument("--format", default="wav", choices=["wav", "flac"])
    x.set_defaults(fn=c_split)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
