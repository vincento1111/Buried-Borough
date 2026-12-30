"""UE 5.7 commandlet for the Bell Hound, Road Duelist and flooded square."""
from pathlib import Path
import unreal as u
import os
src=Path(__file__).parent/'Toll'
dest='/Game/Kestrel/Toll'
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
g=u.MaterialEditingLibrary
mp=u.MaterialProperty
def mat(name):
    global m
    if lib.does_asset_exist(dest+'/'+name):
        m=lib.load_asset(dest+'/'+name)
        g.delete_all_material_expressions(m)
    else:
        m=tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    m.set_editor_property('two_sided',True)
    return m
def commit():
    g.recompile_material(m)
    assert lib.save_loaded_asset(m,only_if_is_dirty=False)
def node(kind,x,y,**params):
    n=g.create_material_expression(m,kind,x,y)
    for k,v in params.items():n.set_editor_property(k,v)
    return n
def custom(code,y,scalar=False,**args):
    pins=[]
    for name in args:
        pin=u.CustomInput()
        pin.set_editor_property('input_name',name)
        pins.append(pin)
    typ=u.CustomMaterialOutputType.CMOT_FLOAT1 if scalar else u.CustomMaterialOutputType.CMOT_FLOAT3
    c=node(u.MaterialExpressionCustom,-480,y,code=code,output_type=typ,inputs=pins)
    for name,expr in args.items():
        pin=''
        if type(expr)==tuple:expr,pin=expr
        assert g.connect_material_expressions(expr,pin,c,name)
    return c
def plug(expr,prop,out=''):
    assert g.connect_material_property(expr,out,prop)
def sample(asset,typ,y):
    return node(u.MaterialExpressionTextureSample,-1120,y,texture=lib.load_asset(asset),sampler_type=typ)
def value(f,y):return node(u.MaterialExpressionConstant,-320,y,r=f)
def color():return node(u.MaterialExpressionVertexColor,-1130,-740)
def eye():return node(u.MaterialExpressionCameraVectorWS,-970,350)
def normal():return node(u.MaterialExpressionPixelNormalWS,-970,480)
def world():return node(u.MaterialExpressionWorldPosition,-1100,-50)
def time():return node(u.MaterialExpressionTime,-1120,220)
# The bodies have painted cavity values and use the Falcon atlas for the brush grain and metals.
paint=mat('M_TollPaint')
m.set_editor_property('used_with_skeletal_mesh',True)
m.set_editor_property('used_with_morph_targets',True)
q=u.MaterialSamplerType
grain=sample('/Game/Falcon/Falcon_C',q.SAMPLERTYPE_COLOR,-510)
wear=sample('/Game/Falcon/Falcon_ORM',q.SAMPLERTYPE_MASKS,-245)
coords=node(u.MaterialExpressionTextureCoordinate,-1050,50)
base=custom("""
float2 p=Coord*1024.;
float2 axis=float2(p.x-.54*p.y,p.y+.54*p.x);
float drag=sin(.22*axis.y+.11*axis.x)*1.8;
float stria=sin(2.2*axis.x+.091*axis.y+drag)*.66+cos(.62*axis.x+.15*axis.y+drag)*.58;
float fleck=sin(.86*axis.y+.36*axis.x+stria)+stria;
float3 stain=lerp(float3(.65,.62,.72),float3(1.23,1.16,1.05),smoothstep(-.76,.48,fleck));
float hide=step(.75,Coord.x)*step(.5,Coord.y)*(1.-step(.75,Coord.y));
float3 detail=lerp(Brush.rgb*1.95*stain,float3(.97,.94,.935),hide*.92);
return pow(max(float3(0,0,0),D.rgb*detail),1.065);
""",-510,D=color(),Brush=grain,Coord=coords)
plug(custom("""
float2 p=Coord*1024.;
float drag=sin(.26*p.y+.041*p.x)+.43*sin(.72*p.y-.067*p.x);
float hatch=sin(1.4*p.x-.72*p.y+drag)+.56*sin(2.69*p.x-1.42*p.y+drag);
float t=dot(N,float3(.34,.55,.762))+.042*hatch+.054*drag;
float3 shadow=float3(.31,.41,.69)*(.88+.21*smoothstep(-.96,-.3,hatch));
float3 flats=lerp(shadow,float3(.82,.83,.94),smoothstep(.02,.089,t));
return Pigment*lerp(flats,float3(1.34,1.14,.86),smoothstep(.57,.646,t));
""",-750,Pigment=base,N=normal(),Coord=coords),mp.MP_BASE_COLOR)
plug(custom('return saturate(0.24+Finish.g*.72);',-215,True,Finish=wear),mp.MP_ROUGHNESS)
plug(custom('return .52*Finish.b;',-90,True,Finish=wear),mp.MP_METALLIC)
detail=sample('/Game/Falcon/Falcon_N',q.SAMPLERTYPE_NORMAL,470)
plug(custom('return normalize(float3(Grain.xy*.42,Grain.z));',476,Grain=detail),mp.MP_NORMAL)
plug(custom("""
float rim=1-saturate(abs(dot(N,Eye)));
float cut=smoothstep(.61,.68,rim)*smoothstep(.05,.46,dot(N,float3(.4,.6,.73)));
return Pigment*float3(.123,.177,.276)+cut*(.223+.51*Finish.b)*float3(1,.68,.34);
""",200,Pigment=base,N=normal(),Eye=eye(),Finish=wear),mp.MP_EMISSIVE_COLOR)
commit()
mat('M_Ribbon')
tint=color()
ribbon=custom("""
float2 p=Coord*float2(28.,144.);
float l=sin(p.x+.85*sin(7.*Coord.y)+.08*p.y)+.6*sin(.4*p.y-.77*p.x);
float fold=smoothstep(.17,.35,l+.14*cos(3.41*p.x-.17*p.y));
return Dye.rgb*(.55+.58*fold+.28*smoothstep(.82,.94,abs(Coord.x)));
""",-240,Dye=tint,Coord=node(u.MaterialExpressionTextureCoordinate,-1070,35))
plug(ribbon,mp.MP_BASE_COLOR)
plug(custom('return Dye.rgb*.41;',126,Dye=ribbon),mp.MP_EMISSIVE_COLOR)
plug(value(.77,-120),mp.MP_ROUGHNESS)
commit()
mat('M_Shaft')
m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property('blend_mode',u.BlendMode.BLEND_ADDITIVE)
tint=color()
plug(custom('return float3(1.6,1.52,1.34)*Dye.rgb;',-230,Dye=tint),mp.MP_EMISSIVE_COLOR)
plug(tint,mp.MP_OPACITY,'A')
commit()
mat('M_WetSetts')
m.set_editor_property('used_with_instanced_static_meshes',True)
stone=sample('/Game/BellMarket/T_Trades_Color',q.SAMPLERTYPE_MASKS,-300)
face=sample('/Game/BellMarket/T_Trades_Normal',q.SAMPLERTYPE_NORMAL,210)
pos=world()
plug(custom("""
float2 p=Point.xy;
float wear=sin(.095*p.x+.26*sin(.4*p.y))*.27+sin(.031*p.y+.022*p.x)*.44;
float dry=smoothstep(1.57,2.34,Point.z+.12*wear);
float3 slate=lerp(float3(.58,.65,.82),float3(.97,.94,.99),dry);
float streak=sin(.61*p.y-.19*p.x+wear*4.)+.4*cos(1.92*p.y-.67*p.x);
return Rock.rgb*Dye.rgb*slate*(.72+.24*wear+.23*smoothstep(.23,.59,streak));
""",-360,Rock=stone,Dye=color(),Point=pos),mp.MP_BASE_COLOR)
plug(custom('return .24+.34*smoothstep(1.5,2.48,Point.z);',-70,True,Point=pos),mp.MP_ROUGHNESS)
plug(value(.37,64),mp.MP_SPECULAR)
plug(face,mp.MP_NORMAL)
commit()
mat('M_Flood')
m.set_editor_property('tangent_space_normal',False)
pos=world()
clock=time()
ripples="""
float2 xy=Point.xy;
float a=sin(dot(xy,float2(.045,.018))+1.22*sin(.137*xy.y)+Sec*1.6);
float b=cos(dot(xy,float2(.29,-.063))+a*.93+Sec*2.7+.79*cos(.167*xy.x+.352*xy.y));
float c=sin(.59*xy.x+.071*xy.y+2.3*a+Sec*2.5+.93*b);
float grit=cos(.95*xy.x+.155*xy.y+.7*a+1.6*c+Sec*3.1);
float2 cell=frac(xy/166.)-.5;
float timer=frac(Sec*.62+frac(dot(floor(xy/166.),float2(.699,.359))));
float d=length(cell)-timer*.42;
float ripple=sin(d*157.)*saturate(1.-abs(d)*9.)*(1.-timer);
float2 w=float2(.010*a+.012*b+.007*grit,.008*c+.006*b)+ripple*cell*.32;
"""
plug(custom(ripples+'return normalize(float3(w,1));',-430,Point=pos,Sec=clock),mp.MP_NORMAL)
plug(node(u.MaterialExpressionConstant3Vector,-450,-610,constant=u.LinearColor(.018,.056,.073,1)),mp.MP_BASE_COLOR)
plug(value(.205,-180),mp.MP_ROUGHNESS)
plug(value(.07,-93),mp.MP_METALLIC)
plug(value(.22,0),mp.MP_SPECULAR)
plug(custom(ripples+"""
float r=pow(1-saturate(Eye.z),3.);
float sky=saturate(.6+.42*sin(xy.y*.017+9*w.y)+.4*b);
float warm=exp(-pow(abs((xy.y-.63*xy.x-12.+1050*w.x)/107.),2.));
float light=warm*smoothstep(.72,1.56,b*.44+.73*c+.65*grit+.15);
float3 fill=lerp(float3(.009,.015,.029),float3(.151,.238,.401),sky*r*.49);
return fill+light*float3(.97,.41,.112)+smoothstep(.72,1.,ripple)*.42;
""",70,Point=pos,Sec=clock,Eye=eye()),mp.MP_EMISSIVE_COLOR)
commit()
mat('M_BoroughInk')
def enum(cls,name):
    return next(getattr(cls,k) for k in dir(cls) if k.replace('_','').lower()==name.lower())
m.set_editor_property('material_domain',u.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property('blendable_location',enum(u.BlendableLocation,'BLSceneColorBeforeDOF'))
def scene(i,y):
    return node(u.MaterialExpressionSceneTexture,-1120,y,scene_texture_id=enum(u.SceneTextureId,'PPI'+i))
plug(custom((src.parent/'Ink.ush').read_text(encoding='utf-8-sig'),0,
            Lit=scene('PostProcessInput0',-350),DepthIn=scene('SceneDepth',-95),
            NormalIn=scene('WorldNormal',220)),mp.MP_EMISSIVE_COLOR)
commit()
if os.environ.get('TOLL_MATERIALS_ONLY')!='1':
    for name in (('RoadDuelist',) if os.getenv('TOLL_HERO_ONLY')=='1' else ('BellHound','RoadDuelist')):
        opts=u.FbxImportUI()
        opts.automated_import_should_detect_type=False
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH
        opts.import_as_skeletal=True
        opts.import_mesh=True
        opts.import_materials=False
        opts.import_textures=False
        opts.import_animations=False
        opts.create_physics_asset=False
        if name=='RoadDuelist':
            opts.skeleton=lib.load_asset('/Game/Arsenal/Warden_Skeleton')
        elif lib.does_asset_exist(dest+'/BellHound_Skeleton'):
            opts.skeleton=lib.load_asset(dest+'/BellHound_Skeleton')
        data=opts.skeletal_mesh_import_data
        data.set_editor_property('import_morph_targets',name=='RoadDuelist')
        data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        data.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
        task=u.AssetImportTask()
        task.filename=str(src/(name+'.fbx'))
        task.destination_path=dest
        task.destination_name=name
        task.automated=True
        task.save=True
        task.replace_existing=True
        task.replace_existing_settings=True
        task.options=opts
        tools.import_asset_tasks([task])
        mesh=lib.load_asset(dest+'/'+name)
        assert task.get_objects() and isinstance(mesh,u.SkeletalMesh)
        mesh.modify()
        slots=list(mesh.get_editor_property('materials'))
        assert len(slots)==1
        slots[0].set_editor_property('material_interface',paint)
        mesh.set_editor_property('materials',slots)
        assert lib.save_loaded_asset(mesh,only_if_is_dirty=False)
lib.save_directory(dest)
u.log('Toll import PASS')
