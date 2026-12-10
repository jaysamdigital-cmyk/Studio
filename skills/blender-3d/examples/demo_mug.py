# Demo product for testing web viewers/turntables: open mug + handle, one "Glaze" material. Our own asset (no licence issues).
# python demo_mug.py -- out.glb   (bpy) then: blender_studio.py convert --model out.glb --draco --out mug.glb
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.045, depth=0.1, location=(0, 0, 0.05))
body = bpy.context.object; body.name = "Mug"
mod = body.modifiers.new("solid", "SOLIDIFY"); mod.thickness = 0.004
bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.006, location=(0.05, 0, 0.05), rotation=(1.5708, 0, 0))
handle = bpy.context.object; bpy.ops.object.shade_smooth()
def mat(name, rgb, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    return m
glaze = mat("Glaze", (0.58, 0.11, 0.06), 0.25)
body.data.materials.append(glaze); handle.data.materials.append(glaze)
# remove top cap so it is open
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
for p in body.data.polygons:
    p.select = p.normal.z > 0.9
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], export_format="GLB", export_apply=True)
