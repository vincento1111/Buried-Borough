"""CPU proofs for the wardrobe. Read the actual FBX targets and costume materials."""
from pathlib import Path
src=Path(__file__).parent
exec((src/'StudyBoard.py').read_text(encoding='utf-8-sig').split("portrait='Portrait'")[0])
close='Faces' in sys.argv
folder=Path(__file__).parent
looks=['Warden','Veil','Hunter','Oracle','Duelist','Wayfarer','Study']
builds=['Basis','Lithe','Brawny','Stout']
skulls=['Basis','Hawk','Granite','Willow']
haircuts=['Sweep','Knot',None,'Curls']
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/('WardrobeFaces.png' if close else 'WardrobeFits.png'))
scene.render.resolution_x=1900 if close else 2280
scene.render.resolution_y=635 if close else 706
scene.cycles.samples=4
def part(file,index,head,body,angle):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Wardrobe'/(file+'.fbx')),colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    if file.startswith('Fit_'):
        labels=[b.name for b in mesh.shape_keys.key_blocks]
        print('Shape keys',file,labels)
        poses=[] if file in ('Fit_Wayfarer','Fit_Study') else ['Relax','BowGrip','StringHand']
        assert set(labels)==set(skulls+builds+poses)
        if poses:mesh.shape_keys.key_blocks['Relax'].value=1.
        for name in (head,body):
            if name!='Basis':mesh.shape_keys.key_blocks[name].value=1.
        mix=obj.shape_key_add(name='Applied',from_mix=True)
        xyz=np.empty(len(mesh.vertices)*3,dtype='float32')
        mix.data.foreach_get('co',xyz)
        obj.shape_key_clear()
        mesh.vertices.foreach_set('co',xyz)
    mesh.transform(world)
    assert mesh.color_attributes and mesh.uv_layers
    for i,slot in enumerate(mesh.materials):mesh.materials[i]=skin if slot.name.startswith('Skin') else cloth
    for v in mesh.vertices:
        q=V()
        for g in v.groups:
            j=obj.vertex_groups[g.group].name
            if j in ('axe','hammer','bow','sword','shield','nock_a','nock_b'):continue
            p=v.co.copy()
            if j.startswith(('arm','fore','hand')):
                pivot=parts['arm_'+j[-1]][1]
                p=pivot+Matrix.Rotation(radians(-13 if j[-1]=='l' else 13),3,'Y')@(p-pivot)
            q+=g.weight*p
        v.co=q if q.length>0 else V((0,0,-12))
    if mesh.has_custom_normals:
        bpy.context.view_layer.objects.active=obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    mesh.update()
    obj.location=((index-1.5)*39 if close else (index-3)*94,0,0)
    obj.rotation_euler.z=radians(angle)
    obj.scale=(1,1,1)
for idx in range(4 if close else 7):
    n=idx%4
    a=[-12,20,-21,14][n]
    k=6 if close else idx
    if not close:n=[2,1,3,0,1,2,3][idx]
    part('Fit_'+looks[k],idx,skulls[n],builds[n],a)
    if haircuts[n]:part('Locks_'+haircuts[n],idx,None,None,a)
exec(board[board.index('def surface('):board.index('bpy.ops.object.camera_add(')])
bpy.ops.object.camera_add(location=(0,-770,165 if close else 99))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=156 if close else 679
cam.data.clip_end=2500
aim(cam,(0,0,163 if close else 89))
scene.camera=cam
scene.view_settings.exposure=-.85 if close else -.41
bpy.ops.render.render(write_still=True)
print('CPU proof',scene.render.filepath)
