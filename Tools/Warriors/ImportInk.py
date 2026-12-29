"""Run character, animation and ink imports in one background editor session."""
from pathlib import Path
import os
import unreal as u
def run(script):
    path=Path(__file__).with_name(script)
    exec(compile(path.read_text(encoding="utf-8-sig"),str(path),"exec"),{'__file__':str(path),'__name__':'__main__'})
if os.environ.get('BOROUGH_LOAD_MOVEMENT')=='1':
    run('ImportFootwork.py')
    os.environ['BOROUGH_MATERIALS_ONLY']='0'
    run('ImportWardrobe.py')
    os.environ['TOLL_MATERIALS_ONLY']='0'
run('ImportToll.py')
u.log('Ink import PASS')
