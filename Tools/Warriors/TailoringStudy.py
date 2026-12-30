"""Blender 5.3 background fitting room. Preserve the editable portrait and its animation."""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector as V, Euler

mode = sys.argv[-1]
src = Path(__file__).parent
root = src.parents[1]
saved = root / 'Borough' / 'Saved'
proofs = saved / 'Tailoring'
out = root / 'Art' / 'Character Studies' / 'Road Duelist'
scene = bpy.context.scene
body = scene.objects['Road Duelist']
rig = body.find_armature()
hair = scene.objects['Side sweep']
camera = scene.camera

def aim(obj, point):
    obj.rotation_euler = (V(point)-obj.location).to_track_quat('-Z','Y').to_euler()

def pose(armature, person):
    for side, sign in [('l', 1), ('r', -1)]:
        def rotate(bone, xyz):
            b = armature.pose.bones[bone+'_'+side]
            b.rotation_quaternion = Euler(tuple(map(math.radians,xyz))).to_quaternion()
        rotate('arm',(-5, -sign*9, -sign*4))
        rotate('fore',(11, sign*1.7, sign*12))
        rotate('hand',(-5, sign*4, -sign*4))
        rotate('thigh',(0,-sign*2,sign*3))
        rotate('foot',(0,sign*2,sign*4))
    morphs = person.data.shape_keys.key_blocks
    morphs['Relax'].value = 1.
    morphs['CurlL'].value = .46
    morphs['CurlR'].value = .35

def studio():
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 24
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.view_settings.exposure = -.89
    scene.world.color = (.155,.17,.22)
    scene.world.use_nodes = True
    tree = scene.world.node_tree
    bg = tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.16,.2,.26,1)
    bg.inputs['Strength'].default_value = .85
    for light in [o for o in scene.objects if o.type=='LIGHT']:
        light.data.size *= 1.24
        light.location.z -= 25.
        aim(light,(0,0,112))
    camera.name='Fitting'
    camera.data.ortho_scale=192.
    camera.data.clip_end=1600
    camera.location=(-96,-410,110)
    aim(camera,(0,0,91.5))
    scene.render.resolution_x=940
    scene.render.resolution_y=1880

def render(path, width, height, scale, at, samples):
    aim(camera,at)
    camera.data.ortho_scale=scale
    scene.render.resolution_x,scene.render.resolution_y=width,height
    scene.cycles.samples=samples
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

if mode == 'Before':
    pose(rig,body)
    studio()
    render(proofs/'Original.png',600,1140,192,(0,0,91.5),4)

