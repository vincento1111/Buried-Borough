"""Import original market objects with the legacy FBX commandlet into /Game/BellMarket."""
from pathlib import Path
import unreal as u
src=Path(__file__).parent/'Source'
dest='/Game/BellMarket'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary

def read(path,opts=None):
    task=u.AssetImportTask()
    task.filename=str(path)
    task.destination_path=dest
    task.automated=True
    task.replace_existing=True
    task.replace_existing_settings=True
    task.save=True
    if opts:task.options=opts
    else:task.factory=u.TextureFactory()
    tools.import_asset_tasks([task])
    obj=lib.load_asset(dest+'/'+path.stem)
    assert obj,path.stem
    return obj

if lib.does_asset_exist(dest+'/M_Trades'):
    m=lib.load_asset(dest+'/M_Trades')
    graph.delete_all_material_expressions(m)
else:
    m=tools.create_asset('M_Trades',dest,u.Material,u.MaterialFactoryNew())
m.set_editor_property('two_sided',True)
m.set_editor_property('used_with_instanced_static_meshes',True)
def node(kind,x,y):
    return graph.create_material_expression(m,kind,x,y)
def sheet(key,y,normal=False):
    tex=read(src/('T_Trades_'+key+'.tga'))
    tex.modify()
    tex.set_editor_property('srgb',False)
    # All instances share the same atlases. Keep the fine grain visible even
    # on single apples and stones seen through the corner of the camera.
    tex.set_editor_property('never_stream',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP if normal else u.TextureCompressionSettings.TC_MASKS)
    lib.save_loaded_asset(tex,only_if_is_dirty=False)
    sample=node(u.MaterialExpressionTextureSample,-1250,y)
    sample.set_editor_property('texture',tex)
    sample.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else u.MaterialSamplerType.SAMPLERTYPE_MASKS)
    return sample
def channel(tex,c,y):
    n=node(u.MaterialExpressionComponentMask,-862,y)
    for k in 'rgba':n.set_editor_property(k,k==c)
    assert graph.connect_material_expressions(tex,'RGB',n,'')
    return n
def binary(a,b,x,y,kind=u.MaterialExpressionMultiply):
    n=node(kind,x,y)
    assert graph.connect_material_expressions(a,'',n,'A')
    assert graph.connect_material_expressions(b,'',n,'B')
    return n
def val(k,x,y):
    n=node(u.MaterialExpressionConstant,x,y)
    n.set_editor_property('r',k)
    return n
def send(n,slot):
    assert graph.connect_material_property(n,'',slot)
output=u.MaterialProperty
color=sheet('Color',-419)
packed=sheet('RME',0)
normal=sheet('Normal',450,True)
dye=node(u.MaterialExpressionVertexColor,-853,-547)
detail=binary(dye,color,-597,-447)
base=binary(detail,val(1.47,-588,-230),-358,-406)
send(base,output.MP_BASE_COLOR)
send(channel(packed,'r',-49),output.MP_ROUGHNESS)
send(channel(packed,'g',89),output.MP_METALLIC)
send(normal,output.MP_NORMAL)
glow=binary(channel(packed,'b',222),val(3.4,-830,366),-593,209)
bias=binary(glow,val(.047,-570,359),-375,251,u.MaterialExpressionAdd)
send(binary(base,bias,-140,170),output.MP_EMISSIVE_COLOR)
graph.recompile_material(m)
lib.save_loaded_asset(m,only_if_is_dirty=False)
meshes=sorted(src.glob('SM_*.fbx'))
assert len(meshes)>=30
for asset in meshes:
    opts=u.FbxImportUI()
    opts.automated_import_should_detect_type=False
    opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    opts.import_as_skeletal=False
    opts.import_mesh=True
    opts.import_materials=False
    opts.import_textures=False
    settings=opts.static_mesh_import_data
    settings.set_editor_property('combine_meshes',True)
    settings.set_editor_property('generate_lightmap_u_vs',False)
    settings.set_editor_property('auto_generate_collision',False)
    settings.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    settings.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
    mesh=read(asset,opts)
    assert isinstance(mesh,u.StaticMesh)
    mesh.set_material(0,m)
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
    bounds=mesh.get_bounding_box()
    u.log(f'Trade mesh {asset.stem} {(bounds.max-bounds.min)}')
lib.save_directory(dest)
u.log('Trades import PASS')
