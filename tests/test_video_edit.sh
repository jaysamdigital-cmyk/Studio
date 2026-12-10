#!/usr/bin/env bash
# Smoke test for skills/video-edit: generates synthetic media and runs every command.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
V="python3 $ROOT/skills/video-edit/scripts/vid.py"
T="${TEST_OUT:-$(mktemp -d)}"; mkdir -p "$T"; cd "$T"
q() { ffmpeg -y -hide_banner -loglevel error "$@"; }
# fixtures: two 16:9 clips with tone, a music bed, a logo, two stills, an srt
q -f lavfi -i testsrc2=s=1280x720:r=30:d=4 -f lavfi -i "sine=f=440:d=4" -shortest -c:v libx264 -pix_fmt yuv420p -c:a aac a.mp4
q -f lavfi -i "mandelbrot=s=1280x720:r=30" -t 4 -f lavfi -i "sine=f=660:d=4" -shortest -c:v libx264 -pix_fmt yuv420p -c:a aac b.mp4
q -f lavfi -i "aevalsrc='0.3*sin(2*PI*220*t)*sin(2*PI*0.5*t)':d=10" music.wav
q -f lavfi -i "color=c=0xff5a36:s=400x200,drawtext=text='LOGO':fontsize=120:fontcolor=white:x=(w-tw)/2:y=(h-th)/2" -frames:v 1 logo.png
q -f lavfi -i "gradients=s=1600x1200:seed=1" -frames:v 1 still1.png
q -f lavfi -i "gradients=s=1600x1200:seed=7" -frames:v 1 still2.png
printf '1\n00:00:00,500 --> 00:00:02,000\nHello from the studio\n\n2\n00:00:02,200 --> 00:00:03,800\nCaptions burned in\n' > s.srt
$V probe a.mp4
$V reformat a.mp4 vert.mp4 --platform reels
$V trim a.mp4 trim.mp4 --start 1 --end 3
$V concat a.mp4 b.mp4 --out cat.mp4 --xfade 0.5 --transition slideleft
$V slideshow still1.png still2.png --out slides.mp4 --per 2 --xfade 0.5 --platform feed
$V text a.mp4 text.mp4 --text "Summer Sale: 50% off" --start 0.5 --end 3.5 --position lower-third --box "black@0.5"
$V overlay a.mp4 logo.png logo.mp4 --position br
$V subs a.mp4 s.srt subs.mp4 --boxed
$V music a.mp4 music.wav music.mp4 --duck
$V loudnorm a.mp4 ln.mp4 --lufs -14
$V export cat.mp4 tiktok.mp4 --platform tiktok
$V endcard a.mp4 logo.png end.mp4 --seconds 2
$V thumbs cat.mp4 thumbs --count 3
$V gif trim.mp4 t.gif --width 320
$V speed a.mp4 fast.mp4 --factor 2
$V grade a.mp4 graded.mp4 --look film --strength 0.7
$V lut film.cube --look film && grep -q "LUT_3D_SIZE 33" film.cube && echo "PASS lut export"
$V grade a.mp4 graded_lut.mp4 --lut film.cube
ffmpeg -y -loglevel error -f lavfi -i "color=c=0x00B140:s=1280x720:r=30:d=2" -f lavfi -i "color=c=red:s=300x300:d=2" -filter_complex "[0][1]overlay=400:200" -t 2 -pix_fmt yuv420p gs.mp4
$V key gs.mp4 keyed.mp4 --bg '#202040'
$V stabilize a.mp4 stab.mp4
check() { python3 - "$@" <<'PY'
import json,subprocess,sys
f,w,h,dmin,dmax=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
j=json.loads(subprocess.run(["ffprobe","-v","error","-print_format","json","-show_format","-show_streams",f],capture_output=True,text=True).stdout)
v=[s for s in j["streams"] if s["codec_type"]=="video"][0]; d=float(j["format"]["duration"])
assert (v["width"],v["height"])==(w,h), (f,v["width"],v["height"]); assert dmin<=d<=dmax,(f,d)
print(f"PASS {f} {w}x{h} {d:.2f}s")
PY
}
check vert.mp4 1080 1920 3.9 4.2
check trim.mp4 1280 720 1.9 2.2
check cat.mp4 1280 720 7.3 7.7
check slides.mp4 1080 1080 3.3 3.7
check tiktok.mp4 1080 1920 7.3 7.7
check end.mp4 1280 720 5.3 5.7
check fast.mp4 1280 720 1.9 2.2
check music.mp4 1280 720 3.9 4.2
check graded.mp4 1280 720 3.9 4.2
check graded_lut.mp4 1280 720 3.9 4.2
check keyed.mp4 1280 720 1.9 2.2
check stab.mp4 1280 720 3.9 4.2
ffmpeg -loglevel error -ss 1 -i keyed.mp4 -frames:v 1 -f rawvideo -pix_fmt rgb24 - | python3 -c "import sys; b=sys.stdin.buffer.read(); g=sum(1 for i in range(0,len(b),3*97) if b[i+1]>b[i]+60 and b[i+1]>b[i+2]+60); assert g==0, g; print('PASS key: no green left')"
python3 "$ROOT/skills/video-edit/scripts/vid.py" probe tiktok.mp4 | grep -q "loudness: -1[3-5]" && echo "PASS tiktok loudness ~-14 LUFS"
test -s t.gif && test -s thumbs/contact_sheet.jpg && echo "PASS gif + thumbs"
echo "video-edit: ALL PASS ($T)"
