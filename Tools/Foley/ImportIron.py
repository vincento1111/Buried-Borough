"""Import short, uncompressed one-shots. All are mono for positional playback."""
import unreal as u
from pathlib import Path
import wave as wav
src=Path(__file__).parent/'Iron'/'Bank'
tasks=[]
selected = '-BoroughSwordOnly' in u.SystemLibrary.get_command_line().split()
for path in sorted(src.glob('S_*.wav')):
    if selected and path.stem.split('_')[1] not in ('Cut','Slice','Guard'):
        continue
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_path='/Game/Iron'
    task.automated=True
    task.replace_existing=True
    task.replace_existing_settings=True
    task.save=False
    task.factory=u.SoundFactory()
    tasks.append(task)
assert tasks
if selected:
    assert len(tasks)==7
u.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for task in tasks:
    wave=u.EditorAssetLibrary.load_asset('/Game/Iron/'+Path(task.filename).stem)
    assert isinstance(wave,u.SoundWave),task.filename
    wave.modify()
    wave.set_editor_property('looping',False)
    wave.set_editor_property('loading_behavior',u.SoundWaveLoadingBehavior.FORCE_INLINE)
    wave.set_sound_asset_compression_type(u.SoundAssetCompressionType.PCM)
    assert wave.get_editor_property('num_channels')==1
    with wav.open(task.filename) as recording:
        assert abs(wave.get_editor_property('duration')-recording.getnframes()/48000)<.001,task.filename
    assert u.EditorAssetLibrary.save_loaded_asset(wave,only_if_is_dirty=False)
u.log('Borough Iron sound import PASS '+str(len(tasks)))
