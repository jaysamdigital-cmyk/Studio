# bpy cookbook (Blender 4.2 - 5.x)

## Skeleton
```python
import sys, os; sys.path.insert(0, "skills/blender-3d/scripts")
import bpy, bl_common as C
scene = C.reset_scene()
C.world_color("#0e0e12", 0.5); C.floor("#18181c")
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 1)); bpy.ops.object.shade_smooth()
bpy.context.active_object.data.materials.append(C.material("M", "#ff5a36", roughness=0.2))
C.three_point_lights(1200); C.add_camera((0, -6, 2), (0, 0, 1))
C.setup_render(scene, os.path.abspath("out.png"), 1920, 1080, samples=64)
C.render(scene)
```

## API gotchas (verified on Blender 5.0.1 bpy module)
- `bpy.ops.wm.read_factory_settings(use_empty=True)` gives a clean scene with no world; set one.
- Colour sockets expect **linear** RGBA; convert brand hex sRGB first (`C.hex_to_rgba`).
- Principled BSDF: emission socket is `"Emission Color"` in 4.x+ (was `"Emission"`).
- Blender 5 actions are *layered*: `action.fcurves` is gone; iterate `action.layers → strips → channelbags → fcurves` (helpers handle both).
- Importers: `bpy.ops.wm.obj_import`, `wm.stl_import`, `wm.ply_import` (new C++ importers); glTF is `import_scene.gltf`.
- Render to PNG frames and encode with ffmpeg; it is more robust than in-Blender FFMPEG output and lets you retry encoding without re-rendering.
- Without a GPU/display use Cycles (CPU) or Workbench; EEVEE needs an OpenGL/Vulkan context.
- `scene.view_settings.view_transform = "AgX"` (4.0+ default) for filmic highlight roll-off; use `"Standard"` for flat UI/brand colours that must match hex exactly.

## Recipes
**Exact brand colour (flat graphics in 3D):** view_transform `Standard`, emission-only material, no lights needed.

**Shadow catcher for compositing onto photos:** `floor(shadow_catcher=True)` + `--transparent`, then overlay the PNG in `image-design`/ffmpeg.

**Camera orbit:** parent camera to an empty at the origin and key the empty's Z rotation 0→360°, LINEAR interpolation (`C.linear_keyframes`).

**Depth of field:** `cam.data.dof.use_dof=True; cam.data.dof.focus_object=obj; cam.data.dof.aperture_fstop=2.8`.

**Motion blur:** `scene.render.use_motion_blur=True; scene.render.motion_blur_shutter=0.5`.

**HDRI lighting (CC0 from polyhaven.com):**
```python
w = scene.world; nt = w.node_tree; env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load("/path/studio_small_09_2k.hdr")
nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
```

**Geometry-nodes scatter (e.g., product on a bed of objects):** create a GeometryNodeTree with Distribute Points on Faces → Instance on Points; set via `mod = obj.modifiers.new("GN","NODES"); mod.node_group = tree`.

**Render passes for VFX/compositing:** `vl = scene.view_layers[0]; vl.use_pass_z=True; vl.use_pass_mist=True; vl.cycles.denoising_store_passes=True`; save as OpenEXR multilayer: `scene.render.image_settings.file_format="OPEN_EXR_MULTILAYER"`.

**Text along curves / kinetic type in 3D:** text object with `data.follow_curve = curve_obj`; animate `data.offset_x` or the curve's `eval_time`.

**Batch variants (colourways):** loop over a list of hex values, change material Base Color, render each to `product_<name>.png`.

## Performance
Samples 8-16 + OIDN denoise for drafts; 64-256 for finals. `scene.render.use_persistent_data=True` speeds up animations. Tiles: leave default (auto) in 3.0+.
