#!/usr/bin/env python3
"""Headless Blender production tool.

Run with either:
  blender -b -P blender_studio.py -- <command> [options]
  python  blender_studio.py <command> [options]      (python env with `pip install bpy`)

Commands:
  logo       3D extruded text/logo reveal animation (PNG frames -> MP4 via ffmpeg)
  turntable  360 degree product turntable of a model file (or demo object)
  still      Single hero product shot of a model file (or demo object)
  convert    Convert/optimise a model to GLB for the web (optional Draco)
  info       Print Blender version / engines available
"""
import argparse
import math
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import bl_common as C  # noqa: E402


def encode(frames_dir, out_mp4, fps):
    if not shutil.which("ffmpeg"):
        print(f"ffmpeg not found; frames left in {frames_dir}")
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i",
           os.path.join(frames_dir, "f_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "18", "-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    print(f"Wrote {out_mp4}")


def common_render(scene, args, frames):
    frames_dir = None
    if frames > 1:
        frames_dir = os.path.splitext(os.path.abspath(args.out))[0] + "_frames"
        os.makedirs(frames_dir, exist_ok=True)
        path = os.path.join(frames_dir, "f_")
    else:
        path = os.path.abspath(args.out)
    C.setup_render(scene, path, args.width, args.height, args.samples, args.engine,
                   args.fps, frames, args.transparent)
    C.render(scene, animation=frames > 1)
    if frames > 1 and args.out.lower().endswith((".mp4", ".mov")):
        encode(frames_dir, os.path.abspath(args.out), args.fps)
        if not args.keep_frames:
            shutil.rmtree(frames_dir)
    else:
        print(f"Wrote {args.out}")


def demo_object():
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.55, depth=1.6, location=(0, 0, 0.8))
    body = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    bev = body.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.06
    bev.segments = 6
    body.data.materials.append(C.material("Body", "#e8e2d6", roughness=0.25))
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.3, depth=0.35, location=(0, 0, 1.78))
    cap = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    cap.data.materials.append(C.material("Cap", "#b08d57", metallic=1.0, roughness=0.2))
    return [body, cap]


def stage(args):
    scene = C.reset_scene()
    C.world_color(args.bg, 0.6)
    C.floor(args.floor, shadow_catcher=args.transparent)
    if args.model:
        objs = C.import_model(args.model)
        C.normalize_objects(objs, 2.0)
    else:
        objs = demo_object()
    C.three_point_lights(args.light, key_color="#fff4e6", rim_color=args.accent)
    return scene, objs


def cmd_still(args):
    scene, _ = stage(args)
    C.add_camera((3.2, -5.2, 2.4), (0, 0, 0.95), lens=args.lens)
    common_render(scene, args, 1)


def cmd_turntable(args):
    scene, objs = stage(args)
    pivot = bpy.data.objects.new("Pivot", None)
    scene.collection.objects.link(pivot)
    for o in objs:
        if o.parent is None and o.name != "Floor":
            o.parent = pivot
    if bpy.data.objects.get("ModelRoot"):
        bpy.data.objects["ModelRoot"].parent = pivot
    frames = int(args.seconds * args.fps)
    pivot.rotation_euler = (0, 0, 0)
    pivot.keyframe_insert("rotation_euler", frame=1)
    pivot.rotation_euler = (0, 0, math.radians(360))
    pivot.keyframe_insert("rotation_euler", frame=frames + 1)
    C.linear_keyframes(pivot)
    C.add_camera((0, -6, 2.2), (0, 0, 0.95), lens=args.lens)
    common_render(scene, args, frames)


def cmd_logo(args):
    scene = C.reset_scene()
    C.world_color(args.bg, 0.4)
    bpy.ops.object.text_add(location=(0, 0, 0))
    txt = bpy.context.active_object
    txt.data.body = args.text
    if args.font:
        txt.data.font = bpy.data.fonts.load(args.font)
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.extrude = 0.12
    txt.data.bevel_depth = 0.02
    txt.data.bevel_resolution = 4
    txt.rotation_euler = (math.radians(90), 0, 0)
    txt.data.materials.append(C.material("Logo", args.color, metallic=args.metallic, roughness=0.22))
    # Fit text width to ~6 units
    bpy.context.view_layer.update()
    w = txt.dimensions.x or 1
    s = 6.0 / w
    txt.scale = (s, s, s)
    if args.tagline:
        bpy.ops.object.text_add(location=(0, 0, -0.9 * min(s, 2)))
        tag = bpy.context.active_object
        tag.data.body = args.tagline
        tag.data.align_x = "CENTER"
        tag.rotation_euler = (math.radians(90), 0, 0)
        tag.data.materials.append(C.material("Tag", args.accent, emission=args.accent, emission_strength=2))
        bpy.context.view_layer.update()
        ts = 3.5 / (tag.dimensions.x or 1)
        tag.scale = (ts, ts, ts)
    C.three_point_lights(args.light, scale=1.6, rim_color=args.accent)
    frames = int(args.seconds * args.fps)
    # Reveal: rotate in from 70deg and dolly the camera
    reveal = max(2, int(frames * 0.55))
    txt.rotation_euler = (math.radians(90), 0, math.radians(-70))
    txt.keyframe_insert("rotation_euler", frame=1)
    txt.rotation_euler = (math.radians(90), 0, 0)
    txt.keyframe_insert("rotation_euler", frame=reveal)
    C.ease_keyframes(txt)
    cam, _ = C.add_camera((0, -14, 1.2), (0, 0, 0), lens=50)
    cam.keyframe_insert("location", frame=1)
    cam.location = (0, -10, 0.4)
    cam.keyframe_insert("location", frame=frames)
    C.ease_keyframes(cam)
    common_render(scene, args, frames)


def cmd_pbr(args):
    """Preview a downloaded PBR texture set (ambientCG / Poly Haven folder) on a sphere, or apply it to a model."""
    scene = C.reset_scene()
    C.world_color(args.bg, 0.6)
    C.floor(args.floor, shadow_catcher=args.transparent)
    mat = C.pbr_material(os.path.basename(os.path.normpath(args.maps)), args.maps, args.scale, args.displacement)
    if args.model:
        objs = C.import_model(args.model); C.normalize_objects(objs, 2.0)
        targets = [o for o in objs if o.type == "MESH"]
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=0.9, location=(0, 0, 0.9))
        bpy.ops.object.shade_smooth(); targets = [bpy.context.active_object]
    for o in targets:
        o.data.materials.clear(); o.data.materials.append(mat)
    C.three_point_lights(args.light, key_color="#fff4e6", rim_color=args.accent)
    C.add_camera((3.2, -5.2, 2.4), (0, 0, 0.9), lens=args.lens)
    common_render(scene, args, 1)


def cmd_convert(args):
    C.reset_scene()
    objs = C.import_model(args.model)
    if args.decimate < 1.0:
        for o in objs:
            if o.type == "MESH":
                m = o.modifiers.new("Decimate", "DECIMATE")
                m.ratio = args.decimate
    kw = dict(filepath=os.path.abspath(args.out), export_format="GLB", export_apply=True)
    if args.draco:
        kw.update(export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    bpy.ops.export_scene.gltf(**kw)
    print(f"Wrote {args.out} ({os.path.getsize(args.out)/1024:.1f} KB)")


def cmd_info(args):
    print("Blender", bpy.app.version_string)
    print("Engines: CYCLES (CPU/GPU), BLENDER_EEVEE (needs GPU), BLENDER_WORKBENCH")


def main():
    p = argparse.ArgumentParser(prog="blender_studio")
    sub = p.add_subparsers(dest="cmd", required=True)

    def render_opts(sp, out_default):
        sp.add_argument("--out", default=out_default)
        sp.add_argument("--width", type=int, default=1920)
        sp.add_argument("--height", type=int, default=1080)
        sp.add_argument("--samples", type=int, default=64)
        sp.add_argument("--engine", default="CYCLES", help="CYCLES | BLENDER_EEVEE (needs GPU/display) | BLENDER_WORKBENCH")
        sp.add_argument("--fps", type=int, default=30)
        sp.add_argument("--seconds", type=float, default=4)
        sp.add_argument("--transparent", action="store_true")
        sp.add_argument("--keep-frames", action="store_true")
        sp.add_argument("--bg", default="#0f0f12")
        sp.add_argument("--floor", default="#1b1b20")
        sp.add_argument("--accent", default="#ff5a36")
        sp.add_argument("--light", type=float, default=1200)
        sp.add_argument("--lens", type=float, default=50)

    s = sub.add_parser("logo"); render_opts(s, "logo.mp4")
    s.add_argument("--text", required=True); s.add_argument("--tagline")
    s.add_argument("--font", help="path to .ttf/.otf"); s.add_argument("--color", default="#e9e4da")
    s.add_argument("--metallic", type=float, default=0.8)
    s.set_defaults(fn=cmd_logo)
    s = sub.add_parser("turntable"); render_opts(s, "turntable.mp4"); s.add_argument("--model"); s.set_defaults(fn=cmd_turntable)
    s = sub.add_parser("still"); render_opts(s, "still.png"); s.add_argument("--model"); s.set_defaults(fn=cmd_still)
    s = sub.add_parser("pbr"); render_opts(s, "pbr.png"); s.add_argument("--maps", required=True, help="folder with Color/NormalGL/Roughness/... maps")
    s.add_argument("--model"); s.add_argument("--scale", type=float, default=1.0); s.add_argument("--displacement", type=float, default=0.02); s.set_defaults(fn=cmd_pbr)
    s = sub.add_parser("convert"); s.add_argument("--model", required=True); s.add_argument("--out", default="model.glb")
    s.add_argument("--decimate", type=float, default=1.0); s.add_argument("--draco", action="store_true"); s.set_defaults(fn=cmd_convert)
    s = sub.add_parser("info"); s.set_defaults(fn=cmd_info)

    args = p.parse_args(C.script_args())
    args.fn(args)


if __name__ == "__main__":
    main()
