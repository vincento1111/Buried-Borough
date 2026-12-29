"""Create missing Company assets via Unreal's Python commandlet.

Use the legacy import factories when running headlessly. The Interchange
texture importer tries to open the content browser after saving an import.
Pass -ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False
"""
from pathlib import Path
import json
import unreal as u
src=Path(__file__).parent
dest='/Game/Arsenal'
assets=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
graph=u.MaterialEditingLibrary
colors=json.loads((src/'Pigments.json').read_text())
def create(name,kind,factory):
    if assets.does_asset_exist(dest+'/'+name):
        return assets.load_asset(dest+'/'+name)
    return tools.create_asset(name,dest,kind,factory())
if not assets.does_asset_exist(dest+'/Grain'):
    grain_import=u.AssetImportTask()
    grain_import.filename=str(src/'Grain.tga')
    grain_import.factory=u.TextureFactory()
    grain_import.destination_path=dest
    grain_import.automated=True
    grain_import.save=True
    tools.import_asset_tasks([grain_import])
grain=assets.load_asset(dest+'/Grain')
assert isinstance(grain,u.Texture2D)
if not assets.does_asset_exist(dest+'/M_Company'):
    m=create('M_Company',u.Material,u.MaterialFactoryNew)
    m.set_editor_property('used_with_skeletal_mesh',True)
    m.set_editor_property('two_sided',True)
    def param(name,y,vec=False):
        node=graph.create_material_expression(m,u.MaterialExpressionVectorParameter if vec else u.MaterialExpressionScalarParameter,-650,y)
        node.set_editor_property('parameter_name',name)
        node.set_editor_property('default_value',u.LinearColor(.3,.3,.3,1) if vec else .2)
        return node
    def math_node(kind,a,b,x,y):
        node=graph.create_material_expression(m,kind,x,y)
        assert graph.connect_material_expressions(a,'',node,'A')
        assert graph.connect_material_expressions(b,'',node,'B')
        return node
    def scalar(value,x,y):
        node=graph.create_material_expression(m,u.MaterialExpressionConstant,x,y)
        node.set_editor_property('r',value)
        return node
    mul=u.MaterialExpressionMultiply
    color=param('Pigment',-260,True)
    ao=graph.create_material_expression(m,u.MaterialExpressionVertexColor,-1140,-570)
    sample=graph.create_material_expression(m,u.MaterialExpressionTextureSample,-1430,-290)
    sample.set_editor_property('texture',grain)
    grain_r=graph.create_material_expression(m,u.MaterialExpressionComponentMask,-1110,-215)
    for channel in 'rgba':grain_r.set_editor_property(channel,channel=='r')
    assert graph.connect_material_expressions(sample,'RGB',grain_r,'')
    flecks=math_node(mul,grain_r,scalar(1.45,-1070,-80),-890,-235)
    wear=math_node(mul,ao,flecks,-630,-540)
    pigment=math_node(mul,color,wear,-350,-350)
    assert graph.connect_material_property(pigment,'',u.MaterialProperty.MP_BASE_COLOR)
    assert graph.connect_material_property(param('Metal',0),'',u.MaterialProperty.MP_METALLIC)
    dull=graph.create_material_expression(m,u.MaterialExpressionOneMinus,-1050,50)
    assert graph.connect_material_expressions(grain_r,'',dull,'')
    pits=math_node(mul,dull,scalar(.19,-1050,210),-890,100)
    rough=math_node(u.MaterialExpressionAdd,param('Rough',180),pits,-340,100)
    assert graph.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    glow=graph.create_material_expression(m,u.MaterialExpressionMultiply,-290,310)
    assert graph.connect_material_expressions(color,'',glow,'A')
    assert graph.connect_material_expressions(param('Glow',300),'',glow,'B')
    assert graph.connect_material_property(glow,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    graph.recompile_material(m)
    assets.save_loaded_asset(m)
m=assets.load_asset(dest+'/M_Company')
palette={}
for key,(hexcode,rough,metal,glow) in colors.items():
    inst=create('MI_'+key,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    graph.set_material_instance_parent(inst,m)
    rgb=[(int(hexcode[i:i+2],16)/255)**2.2 for i in [0,2,4]]
    graph.set_material_instance_vector_parameter_value(inst,'Pigment',u.LinearColor(*rgb,1))
    for attr,val in [('Rough',rough),('Metal',metal),('Glow',glow)]:
        graph.set_material_instance_scalar_parameter_value(inst,attr,float(val))
    graph.update_material_instance(inst)
    assets.save_loaded_asset(inst,only_if_is_dirty=False)
    palette[key.lower()]=inst
skeleton=None
for name in ['Warden','Veil','Hunter','Oracle','Duelist']:
    if not assets.does_asset_exist(dest+'/'+name):
        opts=u.FbxImportUI()
        opts.automated_import_should_detect_type=False
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
        opts.import_as_skeletal=True
        opts.import_mesh=True
        opts.import_materials=False
        opts.import_textures=False
        opts.create_physics_asset=False
        opts.import_animations=skeleton is None
        if skeleton:opts.skeleton=skeleton
        opts.anim_sequence_import_data.set_editor_property('use_default_sample_rate',True)
        opts.skeletal_mesh_import_data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        opts.skeletal_mesh_import_data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
        task=u.AssetImportTask()
        task.filename=str(src/(name+'.fbx'))
        task.destination_path=dest
        task.automated=True
        task.replace_existing=True
        task.save=True
        task.options=opts
        tools.import_asset_tasks([task])
        assets.save_directory(dest)
    mesh=assets.load_asset(dest+'/'+name)
    assert isinstance(mesh,u.SkeletalMesh)
    if skeleton is None:skeleton=mesh.get_editor_property('skeleton')
    assert mesh.get_editor_property('skeleton')==skeleton
    mesh.modify()
    slots=list(mesh.get_editor_property('materials'))
    for slot in slots:
        key=str(slot.get_editor_property('material_slot_name')).lower()
        slot.set_editor_property('material_interface',palette[key])
    mesh.set_editor_property('materials',slots)
    assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
    u.log(name+' finished, '+str(len(slots))+' surfaces, '+str(mesh.get_bounds()))
assets.save_directory(dest)
u.log('Company import PASS')

