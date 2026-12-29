"""Assemble the packaged game's -BoroughReel frames at their simulation rate.
Pass the screenshot folder and output path. Use FFMPEG to override the encoder.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Foley'))
from ReviewMix import load_mix

source=Path(sys.argv[1]).resolve()
movie=Path(sys.argv[2]).resolve()
encoder=os.environ.get('FFMPEG') or shutil.which('ffmpeg')
if not encoder and os.name=='nt':
    # This machine also has a standalone copy bundled with Streamlabs.
    encoder=Path(os.environ['ProgramFiles'])/'Streamlabs OBS/resources/app.asar.unpacked/node_modules/obs-studio-node/ffmpeg.exe'
if not encoder or not Path(encoder).is_file():
    raise SystemExit('Set FFMPEG to the path to ffmpeg and run again.')
frames=[source / f'Motion{i:04d}.png' for i in range(440)]
assert all(f.is_file() for f in frames), "The capture is incomplete"
track=load_mix(source,len(frames))
subprocess.run([
    encoder,'-hide_banner','-loglevel','error','-nostdin','-y',
    '-threads','3','-framerate','40','-i',source/'Motion%04d.png','-i',track,
    '-t',str(len(frames)/40),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
    '-c:v','libx264','-threads','4','-preset','fast','-crf','15',
    '-c:a','aac','-ar','48000','-b:a','144k','-movflags','+faststart',movie,
],check=True)
assert movie.is_file() and movie.stat().st_size>10000
print(f'Encoded {movie}')
