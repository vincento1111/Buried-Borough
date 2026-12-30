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
def detail_texture(name):
    path=src.parents[2]/'Borough'/'Saved'/'Hair'/(name+'.tga')
    if path.is_file():
        task=u.AssetImportTask()
        task.filename=str(path)
        task.destination_path=dest
        task.destination_name=name
        task.factory=u.TextureFactory()
        task.automated=True
        task.replace_existing=True
        task.replace_existing_settings=True
        task.save=True
        tools.import_asset_tasks([task])
        assert task.get_objects(),path
    img=lib.load_asset(dest+'/'+name)
    assert img,'Run Wardrobe.ps1 -Pass Visage'
    color=name.endswith('_C')
    img.modify()
    tc=u.TextureCompressionSettings
    img.set_editor_property('srgb',color)
    img.set_editor_property('compression_settings',tc.TC_DEFAULT if color else tc.TC_NORMALMAP)
    if color:img.set_editor_property('compression_no_alpha',False)
    assert lib.save_loaded_asset(img,only_if_is_dirty=False)
    return img

def portrait_material(name,eyes=False):
    if lib.does_asset_exist(dest+'/'+name):
        m=lib.load_asset(dest+'/'+name)
        m.modify()
        graph.delete_all_material_expressions(m)
    else:
        m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('used_with_skeletal_mesh',True)
    m.set_editor_property('used_with_morph_targets',True)
    m.set_editor_property('two_sided',eyes)
    def make(kind,x,y,**kwargs):
        node=graph.create_material_expression(m,kind,x,y)
        for k,v in kwargs.items():node.set_editor_property(k,v)
        return node
    def wire(a,b,name):
        assert graph.connect_material_expressions(a,'',b,name)
    def plug(a,slot,ch=''):
        assert graph.connect_material_property(a,ch,slot)
    def fx(code,x,y,**inputs):
        pins=[]
        for key in inputs:
            pin=u.CustomInput()
            pin.set_editor_property('input_name',key)
            pins.append(pin)
        n=make(u.MaterialExpressionCustom,x,y,code=code,output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,inputs=pins)
        for key,source in inputs.items():wire(source,n,key)
        return n
    out=u.MaterialProperty
    samp=u.MaterialSamplerType
    vert=make(u.MaterialExpressionVertexColor,-1190,-774)
    if eyes:
        pigment=make(u.MaterialExpressionTextureSample,-1120,-527,texture=detail_texture('Iris_C'),sampler_type=samp.SAMPLERTYPE_COLOR)
        base=fx('return Surface.rgb * Hue.rgb;',-615,-654,Surface=pigment,Hue=vert)
        plug(pigment,out.MP_ROUGHNESS,'A')
    else:
        # Keep the original skin and tone controls across the whole body.
        # Outside the face island, sample the neutral border of each map.
        def sample(label,kind,y):
            return make(u.MaterialExpressionTextureSample,-1190,y,
                texture=lib.load_asset('/Game/Kestrel/Form/'+label),sampler_type=kind)
        albedo=sample('young_lightskinned_male_diffuse_Bronze',samp.SAMPLERTYPE_COLOR,-548)
        grain=sample('Aksel_Skin_NRM',samp.SAMPLERTYPE_NORMAL,622)
        tint=make(u.MaterialExpressionVectorParameter,-1190,-1026,parameter_name='Dye',default_value=u.LinearColor(1,1,1,1))
        uv=make(u.MaterialExpressionTextureCoordinate,-1972,77,u_tiling=2.5,v_tiling=2.)
        shift=make(u.MaterialExpressionSubtract,-1726,103)
        wire(uv,shift,'A')
        wire(make(u.MaterialExpressionConstant2Vector,-1968,203,r=1.5,g=.5),shift,'B')
        limit=make(u.MaterialExpressionClamp,-1490,109,min_default=.002,max_default=.998)
        wire(shift,limit,'')
        weather=make(u.MaterialExpressionTextureSample,-1160,-237,texture=detail_texture('Visage_C'),sampler_type=samp.SAMPLERTYPE_COLOR)
        pores=make(u.MaterialExpressionTextureSample,-1160,210,texture=detail_texture('Visage_N'),sampler_type=samp.SAMPLERTYPE_NORMAL)
        for tex in (weather,pores):wire(limit,tex,'UVs')
        base=fx('return Skin.rgb*Dye.rgb*Hue.rgb*Weather.rgb*1.5;',-617,-681,Skin=albedo,Dye=tint,Hue=vert,Weather=weather)
        plug(weather,out.MP_ROUGHNESS,'A')
        bump=fx('return normalize(float3(Coarse.xy*.518+LocalBump.xy*.97,max(.15,Coarse.z*LocalBump.z)));',
            -641,238,Coarse=grain,LocalBump=pores)
        plug(bump,out.MP_NORMAL)
    plug(base,out.MP_BASE_COLOR)
    ambient=make(u.MaterialExpressionMultiply,-388,-428,const_b=.119 if eyes else .08)
    wire(base,ambient,'A')
    plug(ambient,out.MP_EMISSIVE_COLOR)
    plug(make(u.MaterialExpressionConstant,-390,-155,r=.31 if eyes else .34),out.MP_SPECULAR)
    graph.recompile_material(m)
    assert lib.save_loaded_asset(m,only_if_is_dirty=False)
    return m
solo=os.getenv('BOROUGH_REFIT')
if solo and solo!='Head':
    skin=lib.load_asset(dest+'/M_Complexion')
    features=lib.load_asset(dest+'/M_Features')
else:
    skin=portrait_material('M_Complexion')
    features=portrait_material('M_Features',True)
if not solo or solo=='Hair':
    exec((src.parent/'ImportStrands.py').read_text(encoding='utf-8-sig'))
    locks=strand_material(u,lib,tools,graph,dest,src.parents[2]/'Borough'/'Saved'/'Hair')
else:locks=lib.load_asset(dest+'/M_Locks')
def guilder():
    # One shared material for the coat, damascened steel and embossed leather.
    # Retain the cooked assets on machines without a local texture bake.
    cache=src.parents[2]/'Borough'/'Saved'/'Guilder'
    name='M_Guilder'
    if not (cache/'Guilder_ORM.tga').is_file():
        return lib.load_asset(dest+'/'+name) if lib.does_asset_exist(dest+'/'+name) else wear
    if lib.does_asset_exist(dest+'/'+name):
        m=lib.load_asset(dest+'/'+name)
        graph.delete_all_material_expressions(m)
    else:m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    for prop in ['used_with_skeletal_mesh','used_with_morph_targets','two_sided']:
        m.set_editor_property(prop,True)
    node=lambda kind,x,y:graph.create_material_expression(m,kind,x,y)
    def texture(suffix,compression,typ,y):
        label='Guilder_'+suffix
        path=cache/(label+'.tga')
        task=u.AssetImportTask()
        task.filename=str(path)
        task.destination_path=dest
        task.destination_name=label
        task.factory=u.TextureFactory()
        task.automated=True
        task.replace_existing=True
        task.replace_existing_settings=True
        task.save=True
        tools.import_asset_tasks([task])
        assert task.get_objects(),label
        tex=lib.load_asset(dest+'/'+label)
        tex.modify()
        tex.set_editor_property('srgb',suffix=='C')
        tex.set_editor_property('compression_settings',compression)
        assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
        n=node(u.MaterialExpressionTextureSample,-1120,y)
        n.set_editor_property('texture',tex)
        n.set_editor_property('sampler_type',typ)
        return n
    sampler=u.MaterialSamplerType
    tc=u.TextureCompressionSettings
    pigment=texture('C',tc.TC_DEFAULT,sampler.SAMPLERTYPE_COLOR,-576)
    normal=texture('N',tc.TC_NORMALMAP,sampler.SAMPLERTYPE_NORMAL,212)
    packed=texture('ORM',tc.TC_MASKS,sampler.SAMPLERTYPE_MASKS,-198)
    def multiply(a,b,x,y):
        n=node(u.MaterialExpressionMultiply,x,y)
        assert graph.connect_material_expressions(a,'',n,'A')
        if isinstance(b,float):n.set_editor_property('const_b',b)
        else:assert graph.connect_material_expressions(b,'',n,'B')
        return n
    base=multiply(pigment,node(u.MaterialExpressionVertexColor,-1120,-788),-755,-569)
    mp=u.MaterialProperty
    for source,channel,slot in [(multiply(base,1.66,-490,-586),'',mp.MP_BASE_COLOR),
        (multiply(base,.149,-490,-369),'',mp.MP_EMISSIVE_COLOR),
        (normal,'',mp.MP_NORMAL),(packed,'R',mp.MP_AMBIENT_OCCLUSION),
        (packed,'G',mp.MP_ROUGHNESS),(packed,'B',mp.MP_METALLIC)]:
        assert graph.connect_material_property(source,channel,slot)
    graph.recompile_material(m)
    assert lib.save_loaded_asset(m,only_if_is_dirty=False)
    return m
regalia=guilder() if not solo or solo=='Tailoring' else lib.load_asset(dest+'/M_Guilder')
files=sorted(src.glob('*.fbx'))
assert len(files)==15
if solo=='Hair':
    files=sorted(src.glob('Locks_*.fbx'))
    assert len(files)==3 and locks
elif solo=='Head':
    files=[src/'Locks_Sweep.fbx',*sorted(src.glob('Fit_*.fbx'))]
    assert len(files)==8 and regalia and skin and features and locks
    if os.getenv('BOROUGH_MATERIALS_ONLY')=='1':
        # Refresh the existing post material without rebuilding the encounter.
        ink=lib.load_asset('/Game/Kestrel/Toll/M_BoroughInk')
        output=graph.get_material_property_input_node(ink,u.MaterialProperty.MP_EMISSIVE_COLOR)
        assert isinstance(output,u.MaterialExpressionCustom)
        ink.modify()
        output.set_editor_property('code',(src.parent/'Ink.ush').read_text(encoding='utf-8-sig'))
        graph.recompile_material(ink)
        assert lib.save_loaded_asset(ink,only_if_is_dirty=False)
elif solo:
    if solo=='Tailoring':solo='Duelist'
    assert solo in ('Duelist','Wayfarer','Hunter')
    files=[src/('Fit_'+solo+'.fbx')]
    assert regalia and skin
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
    expected={'Worn':locks if f.stem.startswith('Locks_') else regalia if f.stem=='Fit_Duelist' else wear}
    if fit:expected.update(Skin=skin,Features=features)
    for slot in slots:
        slot.set_editor_property('material_interface',expected.pop(str(slot.get_editor_property('material_slot_name'))))
    assert not expected
    mesh.set_editor_property('materials',slots)
    assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
    u.log('Wardrobe imported '+f.stem)
u.log('Wardrobe import PASS')
