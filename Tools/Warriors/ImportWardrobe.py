"""Import modular headwear and the morphable outfits through the legacy Unreal FBX importer."""
from pathlib import Path
import unreal as u
import os
src=Path(__file__).parent/'Wardrobe'
dest='/Game/Kestrel/Wardrobe'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary
wear=lib.load_asset('/Game/Falcon/M_Falcon')
skeleton=lib.load_asset('/Game/Arsenal/Warden_Skeleton')
assert isinstance(wear,u.Material) and isinstance(skeleton,u.Skeleton)
if not wear.get_editor_property('used_with_morph_targets'):
    wear.modify()
    wear.set_editor_property('used_with_morph_targets',True)
    graph.recompile_material(wear)
    assert lib.save_loaded_asset(wear,only_if_is_dirty=False)
def dye(name,albedo,normal,hair=False):
    if lib.does_asset_exist(dest+'/'+name):
        m=lib.load_asset(dest+'/'+name)
        graph.delete_all_material_expressions(m)
    else:
        m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh',True)
    m.set_editor_property('used_with_morph_targets',not hair)
    m.set_editor_property('two_sided',hair)
    def make(kind,x,y,**kwargs):
        node=graph.create_material_expression(m,kind,x,y)
        for k,v in kwargs.items():node.set_editor_property(k,v)
        return node
    def wire(a,b,name):
        assert graph.connect_material_expressions(a,'',b,name)
    def plug(a,slot):
        assert graph.connect_material_property(a,'',slot)
    out=u.MaterialProperty
    tex=make(u.MaterialExpressionTextureSample,-1120,-640,texture=lib.load_asset(albedo),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_COLOR)
    tint=make(u.MaterialExpressionVectorParameter,-820,-255,parameter_name='Dye',default_value=u.LinearColor(1,1,1,1))
    value=make(u.MaterialExpressionMultiply,-780,-480)
    wire(tex,value,'A')
    wire(make(u.MaterialExpressionVertexColor,-1120,-310),value,'B')
    if hair:
        lift=make(u.MaterialExpressionMultiply,-620,-540,const_b=1.63)
        wire(value,lift,'A')
        value=lift
    base=make(u.MaterialExpressionMultiply,-430,-500)
    wire(value,base,'A')
    wire(tint,base,'B')
    plug(base,out.MP_BASE_COLOR)
    ambient=make(u.MaterialExpressionMultiply,-325,-235,const_b=.089)
    wire(base,ambient,'A')
    plug(ambient,out.MP_EMISSIVE_COLOR)
    plug(make(u.MaterialExpressionConstant,-390,-60,r=.625 if hair else .555),out.MP_ROUGHNESS)
    plug(make(u.MaterialExpressionConstant,-390,-155,r=.35),out.MP_SPECULAR)
    n=make(u.MaterialExpressionTextureSample,-1120,24,texture=lib.load_asset(normal),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    blend=make(u.MaterialExpressionLinearInterpolate,-715,52,const_alpha=.85 if hair else .67)
    wire(make(u.MaterialExpressionConstant3Vector,-1115,-84,constant=u.LinearColor(0,0,1,1)),blend,'A')
    wire(n,blend,'B')
    clean=make(u.MaterialExpressionNormalize,-450,107)
    wire(blend,clean,'')
    plug(clean,out.MP_NORMAL)
    graph.recompile_material(m)
    assert lib.save_loaded_asset(m,only_if_is_dirty=False)
    return m
skin=dye('M_Complexion','/Game/Kestrel/Form/young_lightskinned_male_diffuse_Bronze','/Game/Kestrel/Form/Aksel_Skin_NRM')
locks=dye('M_Locks','/Game/Falcon/Falcon_C','/Game/Falcon/Falcon_N',True)
files=sorted(src.glob('*.fbx'))
assert len(files)==15
for f in ([] if os.getenv('BOROUGH_MATERIALS_ONLY')=='1' else files):
    fit=f.stem.startswith('Fit_')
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
    data.set_editor_property('import_morph_targets',fit)
    task=u.AssetImportTask()
    task.filename=str(f)
    task.destination_path=dest
    task.destination_name=f.stem
    task.automated=True
    task.save=True
    task.replace_existing=True
    task.replace_existing_settings=True
    task.options=opts
    tools.import_asset_tasks([task])
    assert task.get_objects(),f
    mesh=lib.load_asset(dest+'/'+f.stem)
    assert isinstance(mesh,u.SkeletalMesh) and mesh.get_editor_property('skeleton')==skeleton
    mesh.modify()
    slots=list(mesh.get_editor_property('materials'))
    expected={'Worn':locks if f.stem.startswith('Locks_') else wear}
    if fit:expected['Skin']=skin
    for slot in slots:
        slot.set_editor_property('material_interface',expected.pop(str(slot.get_editor_property('material_slot_name'))))
    assert not expected
    mesh.set_editor_property('materials',slots)
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
    u.log('Wardrobe imported '+f.stem)
u.log('Wardrobe import PASS')
