"""CPU proofs for the wardrobe. Read the actual FBX targets and costume materials."""
from pathlib import Path
src=Path(__file__).parent
exec((src/'StudyBoard.py').read_text(encoding='utf-8-sig').split("portrait='Portrait'")[0])
close='Faces' in sys.argv
hero='Portraits' in sys.argv
folder=Path(__file__).parent
saved=folder.parents[1]/'Borough'/'Saved'/'Hair'
def strands():
    # Preview the actual UE cutout threshold, pigments and tangent normals.
    mat=bpy.data.materials.new('Fibre')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    wire=mat.node_tree.links.new
    shader=nodes.get('Principled BSDF')
    def sample(suffix):
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(saved/('Strands_'+suffix+'.tga')))
        tex.image.alpha_mode='CHANNEL_PACKED'
        if suffix=='N':tex.image.colorspace_settings.name='Non-Color'
        return tex
    tint=nodes.new('ShaderNodeVertexColor')
    pigment=sample('C')
    m=nodes.new('ShaderNodeVectorMath')
    m.operation='MULTIPLY'
    wire(tint.outputs[0],m.inputs[0])
    wire(pigment.outputs[0],m.inputs[1])
    boost=nodes.new('ShaderNodeVectorMath')
    boost.operation='SCALE'
    boost.inputs['Scale'].default_value=1.84
    wire(m.outputs[0],boost.inputs[0])
    wire(boost.outputs[0],shader.inputs['Base Color'])
    wire(boost.outputs[0],shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=.124
    shader.inputs['Roughness'].default_value=.466
    shader.inputs['Specular IOR Level'].default_value=.32
    shader.inputs['Anisotropic'].default_value=.63
    tangent=nodes.new('ShaderNodeTangent')
    tangent.direction_type='UV_MAP'
    wire(tangent.outputs[0],shader.inputs['Tangent'])
    threshold=nodes.new('ShaderNodeMath')
    threshold.operation='GREATER_THAN'
    threshold.inputs[1].default_value=.32
    wire(pigment.outputs[1],threshold.inputs[0])
    wire(threshold.outputs[0],shader.inputs['Alpha'])
    flip=nodes.new('ShaderNodeVectorMath')
    flip.operation='MULTIPLY_ADD'
    flip.inputs[1].default_value=(1,-1,1)
    flip.inputs[2].default_value=(0,1,0)
    wire(sample('N').outputs[0],flip.inputs[0])
    norm=nodes.new('ShaderNodeNormalMap')
    norm.inputs['Strength'].default_value=.76
    wire(flip.outputs[0],norm.inputs['Color'])
    wire(norm.outputs[0],shader.inputs['Normal'])
    return mat
if not (saved/'Strands_N.tga').is_file() or not (saved/'Strands_C.tga').is_file():
    from HairAtlas import bake as bake_strands
    bake_strands()
hair_mat=strands()
def face_materials():
    def paint(mat):
        tree=mat.node_tree
        op=tree.nodes.new
        pipe=tree.links.new
        bsdf=tree.nodes.get('Principled BSDF')
        def image(name,uv=None):
            n=op('ShaderNodeTexImage')
            n.image=bpy.data.images.load(str(saved/(name+'.tga')))
            n.image.alpha_mode='CHANNEL_PACKED'
            n.extension='EXTEND'
            if name.endswith('_N'):n.image.colorspace_settings.name='Non-Color'
            if uv:pipe(uv,n.inputs[0])
            return n
        def math(opname,a,b,c=None):
            node=op('ShaderNodeVectorMath')
            node.operation=opname
            for j,value in enumerate((a,b,c)):
                if value is None:continue
                if isinstance(value,tuple):node.inputs[j].default_value=value
                else:pipe(value,node.inputs[j])
            return node.outputs[0]
        if mat==skin:
            uv=math('MULTIPLY_ADD',op('ShaderNodeTexCoord').outputs['UV'],(2.5,2.,1.),(-1.5,-.5,0.))
            c=image('Visage_C',uv)
            b=bsdf.inputs['Base Color'].links[0].from_socket
            pigment=math('MULTIPLY',b,math('MULTIPLY',c.outputs[0],(1.5,1.5,1.5)))
            src_n=bsdf.inputs['Normal'].links[0].from_node
            detail=math('MULTIPLY_ADD',image('Visage_N',uv).outputs[0],(1.,-1.,0.),(-.5,.5,0.))
            current=src_n.inputs['Color'].links[0].from_socket
            pipe(math('ADD',detail,math('MULTIPLY_ADD',current,(.54,.54,1.),(.23,.23,0.))),src_n.inputs['Color'])
            src_n.inputs['Strength'].default_value=.94
            bsdf.inputs['Specular IOR Level'].default_value=.34
        else:
            c=image('Iris_C')
            pigment=math('MULTIPLY',op('ShaderNodeVertexColor').outputs[0],c.outputs[0])
            bsdf.inputs['Specular IOR Level'].default_value=.31
        pipe(c.outputs[1],bsdf.inputs['Roughness'])
        pipe(pigment,bsdf.inputs['Base Color'])
        pipe(pigment,bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value=.08 if mat==skin else .119
    details=bpy.data.materials.new('Features')
    details.use_nodes=True
    paint(skin)
    paint(details)
    return details
prior_skin=skin.copy()
details=face_materials() if (saved/'Visage_C.tga').is_file() else cloth
# The previous hairstyle sampled Falcon's pigment and normal with uniform
# roughness. Keep that mapping for the comparison even on a Guilder outfit.
previous_hair=None
if 'HairCompare' in sys.argv:
    previous_hair=cloth.copy()
    tree=previous_hair.node_tree
    bsdf=tree.nodes.get('Principled BSDF')
    tree.links.new(bsdf.inputs['Emission Color'].links[0].from_socket,bsdf.inputs['Base Color'])
    for channel,constant in [('Roughness',.625),('Metallic',0),('Emission Strength',.089),('Specular IOR Level',.35)]:
        socket=bsdf.inputs[channel]
        for cable in list(socket.links):tree.links.remove(cable)
        socket.default_value=constant
    for node in tree.nodes:
        if node.type=='NORMAL_MAP':node.inputs['Strength'].default_value=.78
scene.cycles.transparent_max_bounces=24
looks=['Warden','Veil','Hunter','Oracle','Duelist','Wayfarer','Study']
builds=['Basis','Lithe','Brawny','Stout']
skulls=['Basis','Hawk','Granite','Willow']
haircuts=['Sweep','Knot',None,'Curls']
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/('WardrobeFaces.png' if close else 'WardrobeFits.png'))
scene.render.resolution_x=1900 if close else 2280
scene.render.resolution_y=635 if close else 706
scene.cycles.samples=4
if hero or sys.argv[-1].startswith(('Hair','Head')):
    scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'Roadcoat.png')
    scene.render.resolution_x=2048
    scene.render.resolution_y=1180
    scene.cycles.samples=8
    # Keep the dyed complexion and replace the old garment maps with
    # exactly the three full resolution maps used in Unreal.
    for node in cloth.node_tree.nodes:
        if node.type=='TEX_IMAGE':
            filename=Path(node.image.filepath).name.replace('Falcon','Guilder')
            # Keep images in the reference material bound to Falcon.
            old=node.image
            node.image=bpy.data.images.load(str(folder.parents[1]/'Borough'/'Saved'/'Guilder'/filename))
            node.image.colorspace_settings.name=old.colorspace_settings.name
            node.image.alpha_mode=old.alpha_mode
def part(file,index,head,body,angle):
    base_dir=saved if file.startswith('Old_') else folder/'Wardrobe'
    prior=file.startswith('Prior/')
    if prior:base_dir=saved/'Prior';file=file[6:]
    bpy.ops.import_scene.fbx(filepath=str(base_dir/(file+'.fbx')),colors_type='LINEAR',use_custom_normals=True,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    if file.startswith('Fit_'):
        labels=[b.name for b in mesh.shape_keys.key_blocks]
        print('Shape keys',file,labels)
        poses=['Relax','BowGrip','StringHand','CurlL','CurlR','HaftGrip','ShieldGrip','OpenL','OpenR']
        gaze=['Blink','LookLeft','LookRight','LookUp','LookDown']
        assert set(labels)==set(skulls+builds+poses+(gaze if 'Blink' in labels else []))
        if not prior:assert 'Blink' in labels
        mesh.shape_keys.key_blocks['Relax'].value=1.
        for side in ('CurlL','CurlR'):mesh.shape_keys.key_blocks[side].value=.51
        for name in (head,body):
            if name!='Basis':mesh.shape_keys.key_blocks[name].value=1.
        mix=obj.shape_key_add(name='Applied',from_mix=True)
        xyz=np.empty(len(mesh.vertices)*3,dtype='float32')
        mix.data.foreach_get('co',xyz)
        obj.shape_key_clear()
        mesh.vertices.foreach_set('co',xyz)
    mesh.transform(world)
    assert mesh.color_attributes and mesh.uv_layers
    for i,slot in enumerate(mesh.materials):
        mesh.materials[i]=(prior_skin if prior else skin) if slot.name.startswith('Skin') else details if slot.name.startswith('Features') else hair_mat if file.startswith('Locks_') else cloth
        if file.startswith('Old_'):mesh.materials[i]=previous_hair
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
    if hero:obj.location=((index-.5)*91,0,0)
    obj.rotation_euler.z=radians(angle)
    obj.scale=(1,1,1)
    return obj
for idx in range(2 if hero else 4 if close else 7):
    n=idx%4
    a=[-12,20,-21,14][n]
    k=6 if close else idx
    if not close:n=[2,1,3,0,1,2,3][idx]
    if hero:k,n,a=4,0,(24,-150)[idx]
    part('Fit_'+looks[k],idx,skulls[n],builds[n],a)
    if haircuts[n]:part('Locks_'+haircuts[n],idx,None,None,a)
exec(board[board.index('def surface('):board.index('bpy.ops.object.camera_add(')])
bpy.ops.object.camera_add(location=(0,-770,137 if hero else 165 if close else 99))
cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=193 if hero else 156 if close else 679
cam.data.clip_end=2500
aim(cam,(0,0,134 if hero else 163 if close else 89))
scene.camera=cam
scene.view_settings.exposure=-.85 if close else -.41
bpy.ops.render.render(write_still=True)
print('CPU proof',scene.render.filepath)
