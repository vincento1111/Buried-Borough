"""Two-sided hair cards for the regular playable wardrobe. Called by ImportWardrobe."""
def strand_material(u,lib,tools,graph,dest,cache):
    name='M_Locks'
    old=lib.load_asset(dest+'/'+name) if lib.does_asset_exist(dest+'/'+name) else None
    def texture(label,color):
        path=cache/(label+'.tga')
        if path.is_file():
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
            assert task.get_objects(),path
        tex=lib.load_asset(dest+'/'+label)
        assert tex,'Generate hair maps with Wardrobe.ps1 -Pass HairAtlas'
        tex.modify()
        tc=u.TextureCompressionSettings
        tex.set_editor_property('srgb',color)
        tex.set_editor_property('compression_settings',tc.TC_DEFAULT if color else tc.TC_NORMALMAP)
        if color:tex.set_editor_property('compression_no_alpha',False)
        assert lib.save_loaded_asset(tex,only_if_is_dirty=False)
        return tex
    colors=texture('Strands_C',True)
    detail=texture('Strands_N',False)
    m=old or tools.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
    m.modify()
    graph.delete_all_material_expressions(m)
    m.set_editor_property('two_sided',True)
    m.set_editor_property('used_with_skeletal_mesh',True)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
    m.set_editor_property('opacity_mask_clip_value',.32)
    def node(kind,x,y,**kwargs):
        n=graph.create_material_expression(m,kind,x,y)
        for k,v in kwargs.items():n.set_editor_property(k,v)
        return n
    def custom(code,x,y,scalar=False,**args):
        pins=[]
        for key in args:
            pin=u.CustomInput()
            pin.set_editor_property('input_name',key)
            pins.append(pin)
        typ=u.CustomMaterialOutputType.CMOT_FLOAT1 if scalar else u.CustomMaterialOutputType.CMOT_FLOAT3
        n=node(u.MaterialExpressionCustom,x,y,code=code,output_type=typ,inputs=pins)
        for key,v in args.items():assert graph.connect_material_expressions(v,'',n,key)
        return n
    def plug(n,slot,channel=''):
        assert graph.connect_material_property(n,channel,slot)
    slots=u.MaterialProperty
    samp=u.MaterialSamplerType
    pigment=node(u.MaterialExpressionTextureSample,-1610,-340,texture=colors,sampler_type=samp.SAMPLERTYPE_COLOR)
    grain=node(u.MaterialExpressionTextureSample,-1620,132,texture=detail,sampler_type=samp.SAMPLERTYPE_NORMAL)
    tint=node(u.MaterialExpressionVectorParameter,-1600,-682,parameter_name='Dye',default_value=u.LinearColor(1,1,1,1))
    value=node(u.MaterialExpressionVertexColor,-1580,-862)
    base=custom('return Fiber.rgb * Tint.rgb * Pigment.rgb * 1.84;',-1030,-642,Fiber=value,Tint=tint,Pigment=pigment)
    plug(base,slots.MP_BASE_COLOR)
    plug(pigment,slots.MP_OPACITY_MASK,'A')
    plug(custom('return normalize(float3(Relief.xy*.76,Relief.z));',-750,301,Relief=grain),slots.MP_NORMAL)
    plug(custom('return lerp(.572,.387,saturate(Pigment.r));',-862,-241,True,Pigment=pigment),slots.MP_ROUGHNESS)
    plug(node(u.MaterialExpressionConstant,-387,-148,r=.31),slots.MP_SPECULAR)
    # The filament direction follows the second tangent, which is the V axis
    # of each strip. A narrow, broken band follows the view even on DX11.
    eye=node(u.MaterialExpressionCameraVectorWS,-1014,132)
    glint=custom("""
float3 across=Parameters.TangentToWorld[0];
float3 fiber=Parameters.TangentToWorld[1]+.18*Relief.r*across;
float3 sky=normalize(float3(-.25,.25,1)+Eye*.74);
float along=dot(fiber,sky);
float a=along+.112+.086*Relief.r;
float b=along-.21-.035*Relief.r;
float sheen=exp2(-43*a*a)+.345*exp2(-66*b*b);
float response=saturate(.12+1.18*Pigment.r);
return Base*.124+sheen*response*(.012+sqrt(max(.0,Base))*.124)*float3(1.,.89,.8);
""",-433,104,Base=base,Relief=grain,Pigment=pigment,Eye=eye)
    plug(glint,slots.MP_EMISSIVE_COLOR)
    # Keep both simulation samples for velocity rendering and temporal AA.
    # Each FBX carries a root mask and angle about the head on its second UV set.
    def animated(key,y):
        switch=node(u.MaterialExpressionPreviousFrameSwitch,-1170,y)
        pins=graph.get_material_expression_input_names(switch)
        assert len(pins)==2,pins
        for i,label in enumerate(pins):
            source=node(u.MaterialExpressionVectorParameter,-1680,y+i*158,
                parameter_name=key if i==0 else 'Prior'+key,default_value=u.LinearColor(0,0,0,0))
            assert graph.connect_material_expressions(source,'',switch,label)
        return switch
    comb=node(u.MaterialExpressionTextureCoordinate,-1180,606,coordinate_index=1)
    motion=custom("""
float f=saturate(Comb.x);
float a=(Comb.y-.5)*6.2831853;
float sn,cs;
sincos(a,sn,cs);
float2 radial=float2(cs*Spin.x-sn*Spin.y,sn*Spin.x+cs*Spin.y);
float2 tangent=float2(-radial.y,radial.x);
// The ends inherit the slower response. Adjacent locks do not swing
// in unison, and the leading side cannot be blown through the cheek.
float3 drift=lerp(BodyFlow,TipFlow,saturate(.07+.9*f+.07*sin(5.*a)));
drift.xy-=radial*min(dot(drift.xy,radial),0.)*.94;
drift.xy+=tangent*Spin.z*(.67+.33*f);
drift.z+=min(.58,.038*dot(drift.xy,drift.xy));
return f*drift;
""",-622,853,Comb=comb,BodyFlow=animated('HairFlow',705),TipFlow=animated('HairTips',1070),Spin=animated('HairSpin',1440))
    plug(motion,slots.MP_WORLD_POSITION_OFFSET)
    graph.recompile_material(m)
    assert lib.save_loaded_asset(m,only_if_is_dirty=False)
    return m
