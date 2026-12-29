"""Unreal 5.7 Python commandlet. Share one atlas, one material and the original skeleton."""
from pathlib import Path
import unreal as u
src=Path(__file__).parent/'Falcon'
dest='/Game/Falcon'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary
def ingest(path,opts=None):
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_name=path.stem
    task.destination_path=dest
    task.automated=True
    task.replace_existing=True
    task.replace_existing_settings=True
    task.save=True
    if opts:task.options=opts
    else:task.factory=u.TextureFactory()
    tools.import_asset_tasks([task])
    ref=dest+'/'+path.stem
    assert task.get_objects(),ref
    obj=lib.load_asset(ref)
    assert obj,ref
    return obj

tint=ingest(src/'Falcon_C.tga')
normal=ingest(src/'Falcon_N.tga')
orm=ingest(src/'Falcon_ORM.tga')
for tex,compress in [(tint,u.TextureCompressionSettings.TC_DEFAULT),(orm,u.TextureCompressionSettings.TC_MASKS),(normal,u.TextureCompressionSettings.TC_NORMALMAP)]:
    tex.modify()
    tex.set_editor_property('srgb',tex==tint)
    tex.set_editor_property('compression_settings',compress)
    lib.save_loaded_asset(tex,only_if_is_dirty=False)
if lib.does_asset_exist(dest+'/M_Falcon'):
    m=lib.load_asset(dest+'/M_Falcon')
    graph.delete_all_material_expressions(m)
else:
    m=tools.create_asset('M_Falcon',dest,u.Material,u.MaterialFactoryNew())
m.set_editor_property('two_sided',True)
m.set_editor_property('used_with_skeletal_mesh',True)
m.set_editor_property('used_with_morph_targets',True)
def node(kind,x,y):
    return graph.create_material_expression(m,kind,x,y)
def texture(tex,typ,y):
    n=node(u.MaterialExpressionTextureSample,-1120,y)
    n.set_editor_property('texture',tex)
    n.set_editor_property('sampler_type',typ)
    return n
def op(kind,a,b,x,y,stripe=''):
    n=node(kind,x,y)
    assert graph.connect_material_expressions(a,stripe,n,'A')
    assert graph.connect_material_expressions(b,'',n,'B')
    return n
def scalar(value,x,y):
    n=node(u.MaterialExpressionConstant,x,y)
    n.set_editor_property('r',value)
    return n
def plug(n,slot,channel=''):
    assert graph.connect_material_property(n,channel,slot)
output=u.MaterialProperty
albedo=node(u.MaterialExpressionVertexColor,-1120,-640)
grain=texture(tint,u.MaterialSamplerType.SAMPLERTYPE_COLOR,-462)
wear=texture(orm,u.MaterialSamplerType.SAMPLERTYPE_MASKS,-138)
bump=texture(normal,u.MaterialSamplerType.SAMPLERTYPE_NORMAL,272)
mul=u.MaterialExpressionMultiply
pigment=op(mul,grain,albedo,-760,-506)
plug(op(mul,pigment,scalar(1.63,-760,-338),-516,-445),output.MP_BASE_COLOR)
plug(wear,output.MP_AMBIENT_OCCLUSION,'R')
plug(wear,output.MP_ROUGHNESS,'G')
plug(wear,output.MP_METALLIC,'B')
plug(bump,output.MP_NORMAL)
light=op(mul,wear,scalar(2.84,-787,202),-597,164,'A')
fill=op(u.MaterialExpressionAdd,light,scalar(.088,-597,327),-380,186)
plug(op(mul,fill,pigment,-210,135),output.MP_EMISSIVE_COLOR)
graph.recompile_material(m)
lib.save_loaded_asset(m,only_if_is_dirty=False)
skeleton=lib.load_asset('/Game/Arsenal/Warden_Skeleton')
assert isinstance(skeleton,u.Skeleton)
src=Path(__file__).parent/'Kestrel'
dest='/Game/Kestrel'
files=sorted(src.glob('*.fbx'))
assert len(files)==32
for f in files:
    player=not f.stem.startswith('SKV_')
    opts=u.FbxImportUI()
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH if player else u.FBXImportType.FBXIT_STATIC_MESH
    opts.import_as_skeletal=player
    opts.import_mesh=True
    opts.import_materials=False
    opts.import_textures=False
    opts.import_animations=False
    if player:
        opts.skeleton=skeleton
        opts.create_physics_asset=False
        data=opts.skeletal_mesh_import_data
    else:
        data=opts.static_mesh_import_data
        data.set_editor_property('combine_meshes',True)
        data.set_editor_property('auto_generate_collision',False)
        data.set_editor_property('generate_lightmap_u_vs',False)
    data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    mesh=ingest(f,opts)
    mesh.modify()
    if player:
        assert isinstance(mesh,u.SkeletalMesh) and mesh.get_editor_property('skeleton')==skeleton
        slots=list(mesh.get_editor_property('materials'))
        assert len(slots)==1
        slots[0].set_editor_property('material_interface',m)
        mesh.set_editor_property('materials',slots)
    else:
        assert isinstance(mesh,u.StaticMesh)
        mesh.set_material(0,m)
        bounds=mesh.get_bounding_box()
        span=bounds.max-bounds.min
        assert 8<span.x<130
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
    u.log('Kestrel mesh '+f.stem)
for name in ('LeapL','LeapR','BoundL','BoundR'):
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
    clip=ingest(src/'Air'/(name+'.fbx'),opts)
    assert isinstance(clip,u.AnimSequence) and clip.get_editor_property('skeleton')==skeleton
    assert 1.99<clip.get_play_length()<2.01
lib.save_directory(dest)
u.log('Falcon import PASS')
