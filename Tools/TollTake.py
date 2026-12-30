"""Encode the packaged game's unmodified 30 Hz local frame sequence with Blender VSE."""
from pathlib import Path
import sys
import bpy
root=Path(sys.argv[-1])
portrait='-Portrait' in sys.argv
prefix='Portrait' if portrait else 'Toll'
output=root/('RoadDuelist.mp4' if portrait else 'FirstToll.mp4')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.resolution_x=1280
sc.render.resolution_y=720
sc.render.resolution_percentage=100
sc.render.fps=30
sc.render.threads_mode='FIXED'
sc.render.threads=2
sc.view_settings.view_transform='Standard'
sc.frame_start=1
sc.frame_end=225 if portrait else 270
edit=sc.sequence_editor_create()
seq=edit.sequences.new_image(prefix,str(root/(prefix+'0000.png')),channel=1,frame_start=1)
for i in range(1,sc.frame_end):
    seq.elements.append(f'{prefix}{i:04d}.png')
seq.frame_final_duration=sc.frame_end
sc.render.use_sequencer=True
sc.render.image_settings.file_format='FFMPEG'
sc.render.ffmpeg.format='MPEG4'
sc.render.ffmpeg.codec='H264'
sc.render.ffmpeg.constant_rate_factor='HIGH'
sc.render.ffmpeg.ffmpeg_preset='REALTIME'
sc.render.ffmpeg.audio_codec='NONE'
sc.render.filepath=str(output)
bpy.ops.render.render(animation=True)
assert output.stat().st_size>10000
