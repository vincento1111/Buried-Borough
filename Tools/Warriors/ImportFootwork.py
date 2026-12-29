"""Import the movement takes onto Warden_Skeleton using the legacy FBX commandlet."""
from pathlib import Path
import unreal as u
src=Path(__file__).parent/'Movement'
dest='/Game/Arsenal/Movement'
skeleton=u.load_asset('/Game/Arsenal/Warden_Skeleton')
assert isinstance(skeleton,u.Skeleton)
tools=u.AssetToolsHelpers.get_asset_tools()
lib=u.EditorAssetLibrary
files=sorted(src.glob('*.fbx'))
assert len(files)==10
for file in files:
    opts=u.FbxImportUI()
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=u.FBXImportType.FBXIT_ANIMATION
    opts.import_as_skeletal=True
    opts.import_mesh=False
    opts.import_materials=False
    opts.import_textures=False
    opts.import_animations=True
    opts.skeleton=skeleton
    opts.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True)
    task=u.AssetImportTask()
    task.filename=str(file)
    task.destination_path=dest
    task.destination_name=file.stem
    task.automated=True
    task.replace_existing=True
    task.replace_existing_settings=True
    task.save=True
    task.options=opts
    tools.import_asset_tasks([task])
    u.log('Stride result '+str(task.imported_object_paths))
    clip=lib.load_asset(dest+'/'+file.stem)
    assert isinstance(clip,u.AnimSequence) and clip.get_editor_property('skeleton')==skeleton
    assert 1.56<clip.get_play_length()<1.64
lib.save_directory(dest)
u.log('Footwork import PASS')
