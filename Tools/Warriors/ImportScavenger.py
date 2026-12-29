"""Import the modular enemy in a headless Unreal Python commandlet."""
from pathlib import Path
import unreal as u
src=Path(__file__).parent/'Scavenger'
dest='/Game/Scavenger'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary

def load_or_import(path,options=None):
    ref=dest+'/'+path.stem
    if not lib.does_asset_exist(ref):
        task=u.AssetImportTask()
        task.filename=str(path)
        task.destination_path=dest
        task.automated=True
        task.replace_existing=True
        task.save=True
        if options:task.options=options
        else:task.factory=u.TextureFactory()
        tools.import_asset_tasks([task])
    obj=lib.load_asset(ref)
    assert obj,ref
    return obj

masks=load_or_import(src/'Weather.tga')
normal=load_or_import(src/'Weather_N.tga')
for tex,compress in [(masks,u.TextureCompressionSettings.TC_MASKS),(normal,u.TextureCompressionSettings.TC_NORMALMAP)]:
    tex.modify()
    tex.set_editor_property("srgb",False)
    tex.set_editor_property("compression_settings",compress)
    lib.save_loaded_asset(tex,only_if_is_dirty=False)
if lib.does_asset_exist(dest+'/M_Salvage'):
    m=lib.load_asset(dest+'/M_Salvage')
    graph.delete_all_material_expressions(m)
else:
    m=tools.create_asset('M_Salvage',dest,u.Material,u.MaterialFactoryNew())
m.set_editor_property('two_sided',True)
def node(kind,x,y):
    return graph.create_material_expression(m,kind,x,y)
def texture(tex,typ,y):
    n=node(u.MaterialExpressionTextureSample,-1120,y)
    n.set_editor_property('texture',tex)
    n.set_editor_property('sampler_type',typ)
    return n
def mask(tex,channel,y):
    n=node(u.MaterialExpressionComponentMask,-820,y)
    for c in "rgba":n.set_editor_property(c,c==channel)
    assert graph.connect_material_expressions(tex,'RGB',n,'')
    return n
def multiply(a,b,x,y):
    n=node(u.MaterialExpressionMultiply,x,y)
    assert graph.connect_material_expressions(a,'',n,'A')
    assert graph.connect_material_expressions(b,'',n,'B')
    return n
def scalar(value,x,y):
    n=node(u.MaterialExpressionConstant,x,y)
    n.set_editor_property('r',value)
    return n
def plug(n,slot):
    assert graph.connect_material_property(n,'',slot)
output=u.MaterialProperty
albedo=node(u.MaterialExpressionVertexColor,-820,-500)
wear=texture(masks,u.MaterialSamplerType.SAMPLERTYPE_MASKS,-290)
bump=texture(normal,u.MaterialSamplerType.SAMPLERTYPE_NORMAL,370)
tinted=multiply(albedo,mask(wear,'r',-315),-566,-332)
plug(multiply(tinted,scalar(1.58,-506,-500),-280,-366),output.MP_BASE_COLOR)
plug(mask(wear,'g',-133),output.MP_ROUGHNESS)
plug(mask(wear,'b',39),output.MP_METALLIC)
plug(bump,output.MP_NORMAL)
illuminate=node(u.MaterialExpressionMultiply,-555,218)
assert graph.connect_material_expressions(wear,'A',illuminate,'A')
assert graph.connect_material_expressions(albedo,'',illuminate,'B')
plug(multiply(illuminate,scalar(3.1,-521,387),-291,218),output.MP_EMISSIVE_COLOR)
graph.recompile_material(m)
lib.save_loaded_asset(m,only_if_is_dirty=False)
files=list(src.glob('SKV_*.fbx'))
assert len(files)==26
for f in sorted(files):
    opts=u.FbxImportUI()
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    opts.import_as_skeletal=False
    opts.import_mesh=True
    opts.import_materials=False
    opts.import_textures=False
    opts.static_mesh_import_data.set_editor_property('combine_meshes',True)
    opts.static_mesh_import_data.set_editor_property('auto_generate_collision',False)
    opts.static_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    opts.static_mesh_import_data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    mesh=load_or_import(f,opts)
    assert isinstance(mesh,u.StaticMesh)
    mesh.set_material(0,m)
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
    bounds=mesh.get_bounding_box()
    span=bounds.max-bounds.min
    u.log('Scavenger mesh '+f.stem+' '+str(span))
    assert 8<span.x<130
lib.save_directory(dest)
u.log('Scavenger import PASS')
