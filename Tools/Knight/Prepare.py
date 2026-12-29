"""Run with bpy 4.2 on the original KayKit GLB before the Unreal import."""
from pathlib import Path
import bpy
from mathutils import Matrix

folder = Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(folder / "Knight.glb"), bone_heuristic="BLENDER")
rig = next(x for x in scene.objects if x.type == "ARMATURE")
rig.animation_data_clear()
rig.data.pose_position = 'REST'
bpy.context.view_layer.update()
for obj in list(scene.objects):
    if obj.type == "MESH" and obj.parent != rig:
        bpy.data.objects.remove(obj, do_unlink=True)
        continue
    if obj.type != "MESH" or not obj.parent_bone:
        continue
    if obj.name not in {"1H_Sword", "Round_Shield", "Knight_Helmet", "Knight_Cape"}:
        bpy.data.objects.remove(obj, do_unlink=True)
        continue
    # Make the selected loadout part of the skin so each piece follows its bone.
    matrix, bone = obj.matrix_world.copy(), obj.parent_bone
    if obj.name == "Knight_Cape":
        # Leave the neckline intact and taper the hem above the legs.
        for vertex in obj.data.vertices:
            depth = max(0, -vertex.co.z - .16)
            vertex.co.z += .51 * depth
            vertex.co.x *= 1 - .18 * depth
    obj.parent_type = 'OBJECT'
    obj.matrix_world = matrix
    obj.vertex_groups.new(name=bone).add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    obj.modifiers.new(name="Skin", type='ARMATURE').object = rig
bpy.ops.object.select_all(action="DESELECT")
for obj in scene.objects:
    if obj.type == "MESH":
        obj.select_set(True)
bpy.context.view_layer.objects.active = bpy.data.objects["Knight_Body"]
bpy.ops.object.join()
mesh = bpy.context.object
print("Rest bounds", list(mesh.dimensions), list(mesh.location))
rig.data.pose_position = "POSE"
rig.name = "Armature"
rig.animation_data_create()
# Keep the root at unit scale in both the bind pose and the animation tracks.
scene.unit_settings.scale_length = .01
centimetres = Matrix.Scale(100, 4)
mesh.data.transform(centimetres)
rig.data.transform(centimetres)
keep = {
    "Jump_Full_Long":"Leap",
    "Idle":"Idle", "Walking_A":"Walk", "Walking_Backwards":"Back",
    "Running_A":"Run", "Running_Strafe_Left":"Left", "Running_Strafe_Right":"Right",
    "Dodge_Left":"EvadeLeft", "Dodge_Right":"EvadeRight",
    "Dodge_Forward":"EvadeFront", "Dodge_Backward":"EvadeBack",
    "1H_Melee_Attack_Slice_Horizontal":"Slash", "Block_Attack":"Bash",
    "Blocking":"Guard", "Spellcast_Shoot":"Spark", "Hit_A":"Stagger", "Death_A":"Death"
}
for action in list(bpy.data.actions):
    key = action.name.removesuffix("_Rig")
    if key not in keep:
        bpy.data.actions.remove(action)
    else:
        action.name = keep[key]
        # Running_A omits the constant head scale channel in the source GLB.
        path = 'pose.bones["head"].scale'
        for axis in range(3):
            if not action.fcurves.find(path, index=axis):
                action.fcurves.new(path, index=axis).keyframe_points.insert(0, 1)
        # Reduce the oversized helm and blade while keeping their attachment points.
        for curve in action.fcurves:
            if curve.data_path == 'pose.bones["root"].location' and curve.array_index != 1 and action.name.startswith('Evade'):
                for point in curve.keyframe_points:
                    point.co.y = 0  # The game drives the dodge distance and collision.
                curve.update()
            if curve.data_path == 'pose.bones["hips"].location' and curve.array_index == 1:
                for point in curve.keyframe_points:
                    point.co.y += .13 if action.name != "Death" else .13 * max(0,1-point.co.x/16)
                curve.update()
            if curve.data_path.endswith(".location"):
                for point in curve.keyframe_points:
                    point.co.y *= 100
                curve.update()
            if curve.data_path.endswith(".scale"):
                name = curve.data_path.split('"')[1]
                factor = {"head":.53, "handslot.r":.76, "handslot.l":.83,
                          "upperleg.r":1.36, "upperleg.l":1.36,
                          "foot.r":1/1.36, "foot.l":1/1.36}.get(name, 1)
                for point in curve.keyframe_points:
                    point.co.y *= factor
                curve.update()
        print(action.name, list(action.frame_range))
assert len(bpy.data.actions) == len(keep)
for bone in rig.pose.bones:
    bone.matrix_basis.identity()
bpy.context.view_layer.update()
bpy.ops.export_scene.fbx(filepath=str(folder / "KnightKit.fbx"),
    object_types={'ARMATURE','MESH'}, add_leaf_bones=False, bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=True, bake_anim_simplify_factor=0, mesh_smooth_type='FACE',
    axis_forward='-Z', axis_up='Y')

