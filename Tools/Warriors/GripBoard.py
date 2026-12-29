"""Direct CPU proof of four poses from the exported Ranger glove FBX."""
from pathlib import Path
import bpy
import bmesh
folder=Path(__file__).parent
board=(folder/'Board.py').read_text(encoding="utf-8-sig")
exec(board[:board.index('figures=')])
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'Grips.png')
scene.render.resolution_x=1550
scene.render.resolution_y=740
scene.cycles.samples=6
for col,(pose,side,yaw,prop) in enumerate([
    ('Relax','r',107,''),('StringHand','r',-58,''),('BowGrip','l',-69,'bow'),('Basis','r',74,'sword')]):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Wardrobe'/'Fit_Veil.fbx'),colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    if pose!='Basis':mesh.shape_keys.key_blocks[pose].value=1.
    mix=obj.shape_key_add(name='Applied',from_mix=True)
    xyz=np.empty(len(mesh.vertices)*3,dtype='float32')
    mix.data.foreach_get('co',xyz)
    obj.shape_key_clear()
    mesh.vertices.foreach_set('co',xyz)
    mesh.transform(world)
    for i in range(len(mesh.materials)):mesh.materials[i]=cloth
    remove=[]
    for v in mesh.vertices:
        key=obj.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
        if key not in ('arm_'+side,'fore_'+side,'hand_'+side,prop) or (key==prop and abs(v.co.y)>13):
            remove.append(v.index)
    m=bmesh.new()
    m.from_mesh(mesh)
    m.verts.ensure_lookup_table()
    bmesh.ops.delete(m,geom=[m.verts[i] for i in remove],context='VERTS')
    m.to_mesh(mesh)
    m.free()
    mesh.update()
    mesh.transform(Matrix.Translation(-parts['hand_'+side][1]))
    obj.rotation_euler.z=radians(yaw)
    obj.location=((col-1.5)*22,0,90)
    obj.scale=(1,1,1)
exec(board[board.index('def surface('):board.index('bpy.ops.object.camera_add(')])
bpy.ops.object.camera_add(location=(0,-770,90))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=90
cam.data.clip_end=2500
aim(cam,(0,0,90))
scene.camera=cam
scene.view_settings.exposure=-.08
bpy.ops.render.render(write_still=True)
