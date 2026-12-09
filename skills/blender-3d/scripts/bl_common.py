"""Shared helpers for headless Blender scripts (works with `blender -b -P` and the `bpy` pip module)."""
import math
import sys

import os
import bpy


def script_args():
    """Return CLI args after '--' (blender -b -P x.py -- args) or sys.argv[1:] (python x.py args)."""
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1:]
    return sys.argv[1:]


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def hex_to_rgba(h, alpha=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # sRGB -> linear, Blender colour inputs are linear
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return (*lin, alpha)


def material(name, color="#cccccc", metallic=0.0, roughness=0.4, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(color)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
        bsdf.inputs[key].default_value = hex_to_rgba(emission)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def setup_render(scene, out_path, width=1920, height=1080, samples=64, engine="CYCLES",
                 fps=30, frames=1, transparent=False, device="CPU"):
    scene.render.engine = engine
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = frames
    scene.render.film_transparent = transparent
    if engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.device = device
        scene.cycles.use_denoising = True
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except TypeError:
            pass
    scene.view_settings.view_transform = "AgX" if "AgX" in [
        i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.render.filepath = out_path
    if frames > 1:
        # Render PNG frames; encode with ffmpeg afterwards (Blender 4.2+/5.x removed FFMPEG output from some builds)
        scene.render.image_settings.file_format = "PNG"
    else:
        scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA" if transparent else "RGB"


def add_camera(location, target=(0, 0, 0), lens=50):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = lens
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    empty = bpy.data.objects.new("CamTarget", None)
    bpy.context.scene.collection.objects.link(empty)
    empty.location = target
    c = cam.constraints.new("TRACK_TO")
    c.target = empty
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return cam, empty


def three_point_lights(key_power=1500, scale=1.0, key_color="#ffffff", rim_color="#ffffff"):
    """Classic studio key / fill / rim area lights."""
    def area(name, loc, power, size, color):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = power * scale * scale
        ld.size = size * scale
        ld.color = hex_to_rgba(color)[:3]
        ob = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = [v * scale for v in loc]
        tc = ob.constraints.new("TRACK_TO")
        tgt = bpy.data.objects.get("LightTarget") or bpy.data.objects.new("LightTarget", None)
        if tgt.name not in bpy.context.scene.collection.objects:
            bpy.context.scene.collection.objects.link(tgt)
        tc.target = tgt
        tc.track_axis = "TRACK_NEGATIVE_Z"
        tc.up_axis = "UP_Y"
        return ob
    area("Key", (4, -4, 5), key_power, 3, key_color)
    area("Fill", (-5, -3, 2), key_power * 0.35, 4, "#ffffff")
    area("Rim", (0, 5, 4), key_power * 0.8, 2, rim_color)


def world_color(color="#101014", strength=1.0):
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = hex_to_rgba(color)
    bg.inputs[1].default_value = strength


def floor(color="#202024", size=50, roughness=0.35, shadow_catcher=False):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    pl = bpy.context.active_object
    pl.name = "Floor"
    pl.data.materials.append(material("FloorMat", color, roughness=roughness))
    if shadow_catcher:
        pl.is_shadow_catcher = True
    return pl


def ease_keyframes(obj):
    if obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        fcurves = getattr(action, "fcurves", None)
        if fcurves is None:  # Blender 5 layered actions
            fcurves = [fc for layer in action.layers for strip in layer.strips
                       for bag in strip.channelbags for fc in bag.fcurves]
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.easing = "AUTO"


def linear_keyframes(obj):
    if obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        fcurves = getattr(action, "fcurves", None)
        if fcurves is None:
            fcurves = [fc for layer in action.layers for strip in layer.strips
                       for bag in strip.channelbags for fc in bag.fcurves]
        for fc in fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def import_model(path):
    p = path.lower()
    before = set(bpy.data.objects)
    if p.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    elif p.endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=path)
    elif p.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=path)
    elif p.endswith(".stl"):
        bpy.ops.wm.stl_import(filepath=path)
    elif p.endswith(".ply"):
        bpy.ops.wm.ply_import(filepath=path)
    elif p.endswith(".usd") or p.endswith(".usdz") or p.endswith(".usdc"):
        bpy.ops.wm.usd_import(filepath=path)
    else:
        raise SystemExit(f"Unsupported model format: {path}")
    return [o for o in bpy.data.objects if o not in before]


def normalize_objects(objs, target_size=2.0):
    """Scale + move imported meshes so they sit on the floor, centred, ~target_size tall/wide."""
    import mathutils
    meshes = [o for o in objs if o.type == "MESH"]
    if not meshes:
        return
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
    mn = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = max(mx - mn)
    s = target_size / size if size else 1
    root = bpy.data.objects.new("ModelRoot", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        if o.parent is None:
            o.parent = root
    centre = (mn + mx) / 2
    root.scale = (s, s, s)
    root.location = (-centre.x * s, -centre.y * s, -mn.z * s)
    return root


def render(scene, animation=False):
    if animation:
        bpy.ops.render.render(animation=True)
    else:
        bpy.ops.render.render(write_still=True)


PBR_KEYS = [  # (role, filename keywords in priority order); ambientCG, Poly Haven and most CC0 libraries match
    ("color", ["basecolor", "base_color", "albedo", "diffuse", "_color", "_col", "diff"]),
    ("normal_gl", ["normalgl", "normal_gl", "nor_gl"]),
    ("normal_dx", ["normaldx", "normal_dx", "nor_dx", "normal", "_nrm"]),
    ("roughness", ["roughness", "rough", "_rgh"]),
    ("metal", ["metalness", "metallic", "metal"]),
    ("height", ["displacement", "height", "disp"]),
]


def find_pbr_maps(folder):
    """Return {role: path} for image maps in a texture folder (zip already extracted)."""
    import os
    files = [f for f in sorted(os.listdir(folder)) if f.lower().endswith((".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff"))]
    found = {}
    for role, keys in PBR_KEYS:
        for k in keys:
            hit = next((f for f in files if k in f.lower().replace("-", "_") and f not in found.values()), None)
            if hit:
                found[role] = os.path.join(folder, hit); break
    if "normal_gl" in found:
        found.pop("normal_dx", None)
    return found


def pbr_material(name, folder, scale=1.0, displacement=0.02):
    """Principled BSDF wired to colour/normal/roughness/metal/height maps. Non-colour data for everything but colour."""
    maps = find_pbr_maps(folder)
    if "color" not in maps:
        raise SystemExit(f"no colour map found in {folder}")
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    bsdf = N.get("Principled BSDF"); out = N.get("Material Output")
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])

    def tex(path, noncolor=True):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(path, check_existing=True)
        if noncolor:
            n.image.colorspace_settings.name = "Non-Color"
        L.new(mp.outputs["Vector"], n.inputs["Vector"]); return n

    L.new(tex(maps["color"], False).outputs["Color"], bsdf.inputs["Base Color"])
    if "roughness" in maps:
        L.new(tex(maps["roughness"]).outputs["Color"], bsdf.inputs["Roughness"])
    if "metal" in maps:
        L.new(tex(maps["metal"]).outputs["Color"], bsdf.inputs["Metallic"])
    nkey = "normal_gl" if "normal_gl" in maps else "normal_dx" if "normal_dx" in maps else None
    if nkey:
        t = tex(maps[nkey]); nm = N.new("ShaderNodeNormalMap"); src = t.outputs["Color"]
        if nkey == "normal_dx":   # DirectX normals: flip green for Blender (OpenGL convention)
            sep = N.new("ShaderNodeSeparateColor"); comb = N.new("ShaderNodeCombineColor"); inv = N.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
            L.new(src, sep.inputs["Color"]); L.new(sep.outputs[1], inv.inputs[1])
            L.new(sep.outputs[0], comb.inputs[0]); L.new(inv.outputs[0], comb.inputs[1]); L.new(sep.outputs[2], comb.inputs[2])
            src = comb.outputs["Color"]
        L.new(src, nm.inputs["Color"]); L.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if "height" in maps and displacement > 0:
        d = N.new("ShaderNodeDisplacement"); d.inputs["Scale"].default_value = displacement
        L.new(tex(maps["height"]).outputs["Color"], d.inputs["Height"]); L.new(d.outputs["Displacement"], out.inputs["Displacement"])
        if hasattr(mat, "displacement_method"):
            mat.displacement_method = "BOTH"
    print("PBR maps:", {k: os.path.basename(v) for k, v in maps.items()})
    return mat
