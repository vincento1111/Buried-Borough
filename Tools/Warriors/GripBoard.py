"""CPU proof of the exported hand shapes and the actual hilt diameters."""
from pathlib import Path
import bpy
import bmesh
folder=Path(__file__).parent
board=(folder/'Board.py').read_text(encoding="utf-8-sig")
exec(board[:board.index('figures=')])
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'Grips.png')
scene.render.resolution_x=1550
scene.render.resolution_y=840
scene.cycles.samples=6
study=(folder/'StudyBoard.py').read_text(encoding="utf-8-sig")
exec(study[study.index('skin=bpy.data'):study.index('portrait=')])
for row,outfit in enumerate(('Study','Veil')):
  for col,(pose,side,yaw,prop) in enumerate([
    ('Relax','r',132,''),('CurlR','r',-128,''),('BowGrip','l',62,'bow'),('Basis','r',-119,'sword'),('HaftGrip','r',73,'axe')]):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Wardrobe'/('Fit_'+outfit+'.fbx')),colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    if pose=='CurlR':mesh.shape_keys.key_blocks['Relax'].value=1.
    if pose!='Basis':mesh.shape_keys.key_blocks[pose].value=1.
    mix=obj.shape_key_add(name='Applied',from_mix=True)
    xyz=np.empty(len(mesh.vertices)*3,dtype='float32')
    mix.data.foreach_get('co',xyz)
    obj.shape_key_clear()
    mesh.vertices.foreach_set('co',xyz)
    mesh.transform(world)
    for i,slot in enumerate(mesh.materials):mesh.materials[i]=skin if slot.name.startswith('Skin') else cloth
    remove=[]
    outside=[]
    for v in mesh.vertices:
        key=obj.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
        if key==prop and prop=='bow':v.co=V((25,-1,78))+Matrix.Rotation(radians(90),3,'X')@(v.co-V((25,-1,78)))
        if key==prop and (abs(abs(v.co.x)-25)>2.39 or abs(v.co.z-78)>2.39):outside.append(v.index)
        if key not in ('arm_'+side,'fore_'+side,'hand_'+side,prop):
            remove.append(v.index)
    m=bmesh.new()
    m.from_mesh(mesh)
    m.verts.ensure_lookup_table()
    # Isolate complete grip islands. A cross section through the basket
    # or bow limbs would leave broken arcs beside the hand in this study.
    pool={m.verts[i] for i in outside}
    todo=list(pool)
    while todo:
        p=todo.pop()
        for e in p.link_edges:
            q=e.other_vert(p)
            if q not in pool:
                pool.add(q)
                todo.append(q)
    remove.extend(p.index for p in pool)
    bmesh.ops.delete(m,geom=[m.verts[i] for i in remove],context='VERTS')
    for plane,direction in [((0,0,92),(0,0,1)),((0,10,0),(0,1,0)),((0,-9,0),(0,-1,0))]:
        cut=bmesh.ops.bisect_plane(m,geom=list(m.verts)+list(m.edges)+list(m.faces),plane_co=plane,plane_no=direction,clear_outer=True)
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if edges:bmesh.ops.holes_fill(m,edges=edges)
    bmesh.ops.recalc_face_normals(m,faces=list(m.faces))
    m.to_mesh(mesh)
    m.free()
    mesh.update()
    mesh.transform(Matrix.Translation(-parts['hand_'+side][1]))
    obj.rotation_euler.z=radians(yaw)
    obj.location=((col-2)*24,0,111-30*row)
    obj.scale=(1,1,1)
exec(board[board.index('def surface('):board.index('bpy.ops.object.camera_add(')])
bpy.ops.object.camera_add(location=(0,-770,90))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=122
cam.data.clip_end=2500
aim(cam,(0,0,90))
scene.camera=cam
scene.view_settings.exposure=-.08
bpy.ops.render.render(write_still=True)
