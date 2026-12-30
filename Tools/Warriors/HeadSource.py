"""Create an editable, self-contained rig study from the playable FBX files.
This is a working copy. Reopening or editing it does not overwrite game assets.
"""
from pathlib import Path
src=Path(__file__).parent
exec((src/'WardrobeBoard.py').read_text(encoding='utf-8-sig').split('def part(file,')[0])
target=folder.parents[1]/'Art'/'Character Studies'/'Hair'/'RoadDuelist.blend'
target.parent.mkdir(parents=True,exist_ok=True)
if target.exists():
    raise FileExistsError('Keep edits safe. Move the previous Blender study before exporting another.')
def load_mesh(name):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Wardrobe'/(name+'.fbx')),
        colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    mesh=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    return mesh,mesh.find_armature()
body,rig=load_mesh('Fit_Duelist')
cut,duplicate=load_mesh('Locks_Sweep')
assert rig and duplicate and rig!=duplicate
assert len(cut.data.uv_layers)==2
for i,slot in enumerate(body.data.materials):
    body.data.materials[i]=skin if slot.name.startswith('Skin') else details if slot.name.startswith('Features') else cloth
cut.data.materials[0]=hair_mat
matrix=cut.matrix_world.copy()
cut.parent=rig
cut.matrix_world=matrix
for mod in cut.modifiers:
    if mod.type=='ARMATURE':mod.object=rig
bpy.data.objects.remove(duplicate,do_unlink=True)
rig.name='Warden rig'
rig.data.display_type='STICK'
rig.show_in_front=False
body.name='Road Duelist'
cut.name='Side sweep'
cloth.name='Guilder'
for key in ('blade','bow','shield'):
    rig.pose.bones[key].scale=(.0001,)*3
# A short, freely editable eyelid and gaze study in the Shape Key editor.
keys=body.data.shape_keys.key_blocks
keys['Relax'].value=1.
for name,poses in {
        'Blink':[(1,0),(35,0),(37,1),(38,1),(42,0),(110,0),(112,1),(113,1),(117,0),(145,0)],
        'LookLeft':[(1,0),(20,0),(24,.53),(52,.53),(56,0),(145,0)],
        'LookRight':[(1,0),(78,0),(81,.56),(96,.56),(100,0),(145,0)],
        'LookDown':[(1,0),(78,0),(81,.29),(97,.29),(100,0),(145,0)]
    }.items():
    for t,amount in poses:
        keys[name].value=amount
        keys[name].keyframe_insert('value',frame=t)
body.active_shape_key_index=keys.find('Blink')
scene.frame_start=1
scene.frame_end=144
scene.render.fps=30
scene.frame_set(1)
scene.render.resolution_x=1280
scene.render.resolution_y=960
scene.view_settings.exposure=-.87
scene.render.filepath='//Portrait.png'
scene.world.color=(.064,.053,.045)
exec(board[board.index('def surface('):board.index('lamp((-255')])
lamp((-160,-186,324),(0,0,168),2190000,123,(1.,.817,.62))
lamp((163,-187,182),(0,0,165),565000,214,(.61,.76,1.))
lamp((62,155,269),(0,0,168),1690000,101,(1.,.72,.47))
lamp((-198,104,224),(0,0,170),951000,128,(.65,.79,1.))
bpy.ops.object.camera_add(location=(-74,-171,178))
cam=bpy.context.object
cam.name='Portrait'
cam.data.type='ORTHO'
cam.data.ortho_scale=51
cam.data.clip_end=2200
aim(cam,(0,-2.36,165))
scene.camera=cam
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_distance=46
            view.region_3d.view_location=(0,0,164)
            view.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            view.overlay.show_overlays=False
            view.shading.type='SOLID'
            view.shading.color_type='VERTEX'
            view.clip_end=4000
        if area.type=='PROPERTIES':
            area.spaces.active.context='DATA'
bpy.ops.object.select_all(action='DESELECT')
body.select_set(True)
bpy.context.view_layer.objects.active=body
for material in (skin,details,cloth,hair_mat):
    for node in material.node_tree.nodes:
        if node.type=='TEX_IMAGE' and not node.image.packed_file:node.image.pack()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
body=bpy.data.objects['Road Duelist']
assert body.find_armature()==bpy.data.objects['Side sweep'].find_armature()
for t,w in ((1,0),(37,1),(42,0)):
    bpy.context.scene.frame_set(t)
    assert abs(body.data.shape_keys.key_blocks['Blink'].value-w)<.001
for mesh in (body,bpy.data.objects['Side sweep']):
    for mat in mesh.data.materials:
        for node in mat.node_tree.nodes:
            if node.type=='TEX_IMAGE':assert node.image.packed_file
print('Editable study verified',target,target.stat().st_size)
