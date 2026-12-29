"""CPU-only costume proof. Inspect the exported FBXs and atlas without running another game."""
from pathlib import Path
from math import *
import bpy
import sys
from mathutils import Vector as V, Matrix, Euler
import numpy as np
folder=Path(__file__).parent
src=folder/'Falcon'
exec((folder/'Motion.py').read_text(encoding="utf-8-sig"))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.scale_length=.01
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=6
scene.cycles.max_bounces=2
scene.cycles.use_denoising=True
scene.render.threads_mode='FIXED'
scene.render.threads=3
scene.render.resolution_x=2500
scene.render.resolution_y=920
scene.render.resolution_percentage=100
scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'KestrelBoard.png')
study='--jump' in sys.argv
if study:
    from Flight import flight
    scene.render.filepath=str(folder.parents[1]/'Borough'/'Saved'/'JumpStudy.png')
    scene.render.resolution_x=1960
    scene.render.resolution_y=664
    scene.cycles.samples=4
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.23,.25,.32)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'

cloth=bpy.data.materials.new('Falcon')
cloth.use_nodes=True
nodes=cloth.node_tree.nodes
link=cloth.node_tree.links.new
shader=nodes.get('Principled BSDF')
def image(name,srgb=False):
    a=nodes.new('ShaderNodeTexImage')
    a.image=bpy.data.images.load(str(src/(name+'.tga')))
    if not srgb:a.image.colorspace_settings.name='Non-Color'
    a.image.alpha_mode='CHANNEL_PACKED'
    return a
def product(a,b):
    op=nodes.new('ShaderNodeVectorMath')
    op.operation='MULTIPLY'
    link(a,op.inputs[0])
    if isinstance(b,float):op.inputs[1].default_value=(b,b,b)
    else:link(b,op.inputs[1])
    return op.outputs[0]
pigment=nodes.new('ShaderNodeVertexColor')
base=product(product(image('Falcon_C',True).outputs[0],pigment.outputs[0]),1.63)
packed=image('Falcon_ORM')
mask=nodes.new('ShaderNodeSeparateColor')
link(packed.outputs[0],mask.inputs[0])
link(product(base,mask.outputs[0]),shader.inputs['Base Color'])
link(mask.outputs[1],shader.inputs['Roughness'])
link(mask.outputs[2],shader.inputs['Metallic'])
link(base,shader.inputs['Emission Color'])
gain=nodes.new('ShaderNodeMath')
gain.operation='MULTIPLY_ADD'
gain.inputs[1].default_value=2.84
gain.inputs[2].default_value=.088
link(packed.outputs[1],gain.inputs[0])
link(gain.outputs[0],shader.inputs['Emission Strength'])
normal=nodes.new('ShaderNodeNormalMap')
# Unreal uses the DirectX Y convention for tangent normals.
yflip=nodes.new('ShaderNodeVectorMath')
yflip.operation='MULTIPLY_ADD'
yflip.inputs[1].default_value=(1,-1,1)
yflip.inputs[2].default_value=(0,1,0)
link(image('Falcon_N').outputs[0],yflip.inputs[0])
link(yflip.outputs[0],normal.inputs['Color'])
link(normal.outputs[0],shader.inputs['Normal'])

figures=('Warden','Veil','Hunter','Oracle','Duelist','Wayfarer')
for index,name in enumerate(('Wayfarer',)*6 if study else figures):
    bpy.ops.import_scene.fbx(filepath=str(folder/'Kestrel'/(name+'.fbx')),colors_type='LINEAR',use_custom_normals=False,use_anim=False)
    obj=next(o for o in bpy.context.selected_objects if o.type=='MESH')
    mesh=obj.data
    world=obj.matrix_world.copy()
    obj.modifiers.clear()
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    mesh.transform(world)
    assert mesh.color_attributes and mesh.uv_layers
    print(name,len(mesh.vertices),mesh.color_attributes[0].name,tuple(obj.dimensions))
    assert 170<max(v.co.z for v in mesh.vertices)<240
    mesh.materials[0]=cloth
    motion=pose('Idle',index*.173)
    if study:
        phase=(0,.145,.32,.54,.75,.836)[index]
        motion=flight('BoundR',phase)
    for v in mesh.vertices:
        q=V((0,0,0))
        for g in v.groups:
            j=obj.vertex_groups[g.group].name
            if j in ('axe','hammer','bow','nock_a','nock_b'):continue
            if study and j in ('sword','shield'):continue
            p,m=motion[j]
            q+=g.weight*(p+m@(v.co-parts[j][1]))
        v.co=q if q.length>0 else V((0,0,-12))
    mesh.update()
    obj.location=((index-2.5)*116+10,0,0)
    obj.rotation_euler.z=radians(-22-(index-2.5)*5.8 if index<5 else -5)
    if study:
        arc=min(1.,phase/.75)
        obj.location=((index-2.5)*135,0,4*52.7*arc*(1-arc))
        obj.rotation_euler.z=radians(75)
    obj.scale=(1,1,1)

def surface(name,rgb,rough):
    a=bpy.data.materials.new(name)
    a.use_nodes=True
    p=a.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough
    return a
slate=surface('Slate',(.048,.061,.084),.46)
bpy.ops.mesh.primitive_plane_add(size=3300)
bpy.context.object.data.materials.append(slate)
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,255,90),rotation=(pi/2,0,0))
bpy.context.object.data.materials.append(surface('Wall',(.052,.073,.105),.97))
def aim(obj,p):
    obj.rotation_euler=(V(p)-obj.location).to_track_quat('-Z','Y').to_euler()
def lamp(p,at,power,size,rgb):
    bpy.ops.object.light_add(type='AREA',location=p)
    a=bpy.context.object
    a.data.energy=power
    a.data.size=size
    a.data.color=rgb
    aim(a,at)
lamp((-255,-320,400),(0,0,104),3900000,280,(1.,.84,.64))
lamp((238,-220,190),(15,0,131),1800000,370,(.52,.72,1.))
lamp((45,105,329),(0,0,102),5100000,310,(1.,.71,.42))
lamp((-198,115,208),(-152,0,132),1700000,260,(.52,.74,1.))
lamp((0,50,175),(0,244,142),2000000,333,(.58,.73,1.))
bpy.ops.object.camera_add(location=(0,-1120,128))
cam=bpy.context.object
cam.data.lens=53.
cam.data.clip_end=3500
aim(cam,(0,0,103))
if study:
    cam.data.type='ORTHO'
    cam.data.ortho_scale=851
    aim(cam,(0,0,110))
scene.camera=cam
bpy.ops.render.render(write_still=True)
print('CPU proof',scene.render.filepath)
