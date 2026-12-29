"""CPU-only orthographic proof of the imported model and skin weights."""
from pathlib import Path
folder=Path(__file__).parent
board=(folder/'Board.py').read_text(encoding='utf-8-sig')
exec(board[:board.index('figures=')])
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'FormBoard.png')
scene.render.resolution_x=1750
scene.render.resolution_y=1070
scene.cycles.samples=6
skin=bpy.data.materials.new('Flesh')
skin.use_nodes=True
nodes=skin.node_tree.nodes
link=skin.node_tree.links.new
shader=nodes.get('Principled BSDF')
def sample(name,srgb):
    a=nodes.new('ShaderNodeTexImage')
    a.image=bpy.data.images.load(str(folder/'Form'/'MakeHuman'/name))
    if not srgb:a.image.colorspace_settings.name='Non-Color'
    return a
albedo=sample('young_lightskinned_male_diffuse_Bronze.png',True)
grain=sample('Aksel_Skin_NRM.png',False)
shades=nodes.new('ShaderNodeVertexColor')
normal=nodes.new('ShaderNodeNormalMap')
normal.inputs['Strength'].default_value=.67
link(grain.outputs[0],normal.inputs['Color'])
link(normal.outputs[0],shader.inputs['Normal'])
link(product(albedo.outputs[0],shades.outputs[0]),shader.inputs['Base Color'])
shader.inputs['Roughness'].default_value=.56
portrait='Portrait' in sys.argv
for index,angle in enumerate([-13] if portrait else [0,86,180]):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Form'/'Study.fbx'),colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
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
                p=pivot+Matrix.Rotation(radians(-21 if j[-1]=='l' else 21),3,'Y')@(p-pivot)
            q+=g.weight*p
        v.co=q if q.length>0 else V((0,0,-12))
    # Recalculate deformed normals just as the real-time renderer does.
    if mesh.has_custom_normals:
        bpy.context.view_layer.objects.active=obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    mesh.update()
    obj.location=((index-1)*99,0,0)
    if portrait:obj.location=(0,0,0)
    obj.rotation_euler.z=radians(angle)
    obj.scale=(1,1,1)
exec(board[board.index('def surface('):board.index('bpy.ops.object.camera_add(')])
bpy.ops.object.camera_add(location=(0,-770,98))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=332
cam.data.clip_end=2500
aim(cam,(0,0,90))
if portrait:
    scene.render.resolution_x=720
    scene.render.resolution_y=720
    scene.cycles.samples=4
    scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'FormHead.png')
    cam.location.z=165
    aim(cam,(0,0,165))
    cam.data.ortho_scale=35.
scene.camera=cam
scene.view_settings.exposure=-.85
bpy.ops.render.render(write_still=True)
print('CPU proof',scene.render.filepath)
