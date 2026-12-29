"""Import just the base form. Never replace the six existing costume meshes."""
from pathlib import Path
import unreal as u
src=Path(__file__).parent/'Form'
dest='/Game/Kestrel/Form'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary
def ingest(path,options=None):
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_path=dest
    task.destination_name=path.stem
    task.automated=True
    task.save=True
    task.replace_existing=True
    task.replace_existing_settings=True
    if options:task.options=options
    else:task.factory=u.TextureFactory()
    tools.import_asset_tasks([task])
    assert task.get_objects(),path
    return lib.load_asset(dest+'/'+path.stem)

images=src/'MakeHuman'
diff=ingest(images/'young_lightskinned_male_diffuse_Bronze.png')
norm=ingest(images/'Aksel_Skin_NRM.png')
for tex in [diff,norm]:
    assert isinstance(tex,u.Texture2D)
    tex.modify()
    tex.set_editor_property('srgb',tex==diff)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_DEFAULT if tex==diff else u.TextureCompressionSettings.TC_NORMALMAP)
    tex.set_editor_property('max_texture_size',2048)
    if tex==norm:tex.set_editor_property('flip_green_channel',True)
    assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
if lib.does_asset_exist(dest+'/M_Study'):
    m=lib.load_asset(dest+'/M_Study')
    graph.delete_all_material_expressions(m)
else:
    m=tools.create_asset('M_Study',dest,u.Material,u.MaterialFactoryNew())
m.set_editor_property('used_with_skeletal_mesh',True)
def make(kind,x,y,**kwargs):
    node=graph.create_material_expression(m,kind,x,y)
    for k,v in kwargs.items():node.set_editor_property(k,v)
    return node
def wire(a,b,name):
    assert graph.connect_material_expressions(a,'',b,name)
def plug(a,slot):
    assert graph.connect_material_property(a,'',slot)
out=u.MaterialProperty
albedo=make(u.MaterialExpressionTextureSample,-1120,-640,texture=diff,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
base=make(u.MaterialExpressionMultiply,-780,-480)
wire(albedo,base,'A')
wire(make(u.MaterialExpressionVertexColor,-1120,-310),base,'B')
plug(base,out.MP_BASE_COLOR)
ambient=make(u.MaterialExpressionMultiply,-390,-235,const_b=.089)
wire(base,ambient,'A')
plug(ambient,out.MP_EMISSIVE_COLOR)
plug(make(u.MaterialExpressionConstant,-390,-60,r=.555),out.MP_ROUGHNESS)
plug(make(u.MaterialExpressionConstant,-390,-155,r=.35),out.MP_SPECULAR)
normal=make(u.MaterialExpressionTextureSample,-1120,24,texture=norm,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
blend=make(u.MaterialExpressionLinearInterpolate,-715,52,const_alpha=.67)
wire(make(u.MaterialExpressionConstant3Vector,-1115,-84,constant=u.LinearColor(0,0,1,1)),blend,'A')
wire(normal,blend,'B')
clean=make(u.MaterialExpressionNormalize,-450,107)
wire(blend,clean,'')
plug(clean,out.MP_NORMAL)
graph.recompile_material(m)
lib.save_loaded_asset(m,only_if_is_dirty=False)
wear=lib.load_asset('/Game/Falcon/M_Falcon')
skeleton=lib.load_asset('/Game/Arsenal/Warden_Skeleton')
assert isinstance(wear,u.Material) and isinstance(skeleton,u.Skeleton)
opts=u.FbxImportUI()
opts.automated_import_should_detect_type=False
opts.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
opts.import_as_skeletal=True
opts.import_mesh=True
opts.import_materials=False
opts.import_textures=False
opts.import_animations=False
opts.skeleton=skeleton
opts.create_physics_asset=False
data=opts.skeletal_mesh_import_data
data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
dest='/Game/Kestrel'
mesh=ingest(src/'Study.fbx',opts)
assert isinstance(mesh,u.SkeletalMesh) and mesh.get_editor_property('skeleton')==skeleton
mesh.modify()
slots=list(mesh.get_editor_property('materials'))
assert len(slots)==2
assigned=set()
for slot in slots:
    name=str(slot.get_editor_property('material_slot_name'))
    assert name in ['Worn','Skin'],name
    slot.set_editor_property('material_interface',m if name=='Skin' else wear)
    assigned.add(name)
assert len(assigned)==2
mesh.set_editor_property('materials',slots)
assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
u.log('Form import PASS')
