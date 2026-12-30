"""CPU-only look development from the exported meshes. Retain the same head, pose and lighting."""
from pathlib import Path
src=Path(__file__).parent
exec((src/'WardrobeBoard.py').read_text(encoding='utf-8-sig').split('for idx in range(2 if hero else 4 if close else 7):')[0])
mode=sys.argv[-1]
compare=mode=='HairCompare'
portrait=mode.startswith('Head')
if mode=='HeadCompare':
    lineup=[('Prior/Locks_Sweep',29),('Locks_Sweep',29)]
elif portrait:
    lineup=[('Locks_Sweep',29),('Locks_Sweep',-56),('Locks_Sweep',1)]
elif compare:
    lineup=[('Old_Sweep',33),('Locks_Sweep',33)]
elif mode.startswith('HairCuts'):
    lineup=[('Locks_Knot',-27),('Locks_Knot',125),('Locks_Curls',30),('Locks_Curls',-115)]
else:
    lineup=[('Locks_Sweep',25),('Locks_Sweep',-72),('Locks_Sweep',148)]
draft=mode.endswith('Draft')
width=448 if draft else 800 if compare else 632 if mode=='HairCuts' else 704
if portrait:width=536 if draft else 864
scene.render.resolution_x=width*len(lineup)
scene.render.resolution_y=int(width*1.12)
scene.cycles.samples=3 if draft else 7 if compare else 6
if portrait:scene.cycles.samples=4 if draft else 15
scene.render.filepath=str(saved/(mode+'.png'))
scene.view_settings.exposure=-.87
default=part('Fit_Duelist',0,'Basis','Basis',0)
heads=[default]
if mode=='HeadCompare':heads.insert(0,part('Prior/Fit_Duelist',0,'Basis','Basis',0))
copies={}
for i,(style,a) in enumerate(lineup):
    head=heads[i] if len(heads)>1 else default
    if style not in copies:copies[style]=part(style,0,None,None,0)
    hair=copies[style]
    groups={g.index:g.name for g in hair.vertex_groups}
    assert all(len(v.groups)==1 and groups[v.groups[0].group]=='head' for v in hair.data.vertices)
    assert 179<max(v.co.z for v in hair.data.vertices)<189
    print('Groom',style,'mesh',len(hair.data.vertices),'verts',len(hair.data.polygons),'faces')
    for actor in [head,hair]:
        x=actor.copy()
        bpy.context.collection.objects.link(x)
        x.location=((i-(len(lineup)-1)/2)*31-1.6*sin(radians(a)),0,0)
        x.rotation_euler.z=radians(a)
for actor in [*heads,*copies.values()]:actor.hide_render=True
exec(board[board.index('def surface('):board.index('lamp((-255')])
lamp((-172,-206,317),(0,0,168),1720000,146,(1.,.844,.7))
lamp((163,-187,182),(0,0,165),780000,217,(.64,.77,1.))
lamp((59,134,284),(0,0,168),1780000,125,(1.,.74,.45))
lamp((-198,104,224),(0,0,170),1550000,143,(.58,.78,1.))
lamp((0,35,185),(0,244,154),1100000,287,(.46,.61,.92))
if portrait:
    for light in list(scene.objects):
        if light.type=='LIGHT':bpy.data.objects.remove(light,do_unlink=True)
    scene.world.color=(.067,.06,.062)
    slate.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.042,.028,.021,1.)
    lamp((-142,-187,340),(0,0,168),2380000,118,(1.,.817,.62))
    lamp((163,-187,182),(0,0,165),387000,214,(.61,.76,1.))
    lamp((62,155,269),(0,0,168),1690000,101,(1.,.72,.47))
    lamp((-198,104,224),(0,0,170),951000,128,(.65,.79,1.))
    lamp((0,35,185),(0,244,154),750000,283,(.91,.73,.49))
bpy.ops.object.camera_add(location=(0,-770,245))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=31*len(lineup)
cam.data.clip_end=2200
aim(cam,(0,0,168.75 if mode.startswith('HairCuts') else 167.35))
if portrait:
    cam.location.z=196
    aim(cam,(0,0,166.01))
scene.camera=cam
bpy.ops.render.render(write_still=True)
print('CPU proof',scene.render.filepath)
