"""Read-only check for the editor API and the assets used by the market."""
import unreal
from pathlib import Path
import re
from math import degrees, acos


def check_strike(poses, clip, name):
    samples = [poses.get_anim_pose_at_time(clip, phase * clip.get_play_length(), unreal.AnimPoseEvaluationOptions())
               for phase in (.0, .22, .35, .46, .62, .76)]

    def arc(bone, local=False):
        space = unreal.AnimPoseSpaces.LOCAL if local else unreal.AnimPoseSpaces.WORLD
        rotations = [poses.get_bone_pose(pose, bone, space).rotation for pose in samples]
        # q and -q represent the same orientation.
        return max(2 * degrees(acos(min(1., abs(a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w))))
                   for a in rotations for b in rotations)

    hips, chest, shoulder = arc("hips"), arc("chest"), arc("collar_r", True)
    unreal.log(f"Borough strike {name} pelvis {hips:.1f}, chest {chest:.1f}, shoulder {shoulder:.1f} degrees")
    assert hips > 32 and chest > 65 and shoulder > 25, f"Missing body rotation in {name}"
    for foot in ("foot_l", "foot_r"):
        height = [poses.get_bone_pose(p, foot, unreal.AnimPoseSpaces.WORLD).translation.z for p in samples]
        assert max(height)-min(height) > 5, f"Missing step on {foot} in {name}"


def check_motion(skeleton):
    poses=unreal.AnimPoseExtensions
    for name in ('LeapL','LeapR','BoundL','BoundR'):
        seq=unreal.load_asset('/Game/Kestrel/'+name)
        assert isinstance(seq,unreal.AnimSequence) and seq.get_editor_property('skeleton')==skeleton
        samples=[poses.get_anim_pose_at_time(seq,seq.get_play_length()*i/60,unreal.AnimPoseEvaluationOptions())
                 for i in range(61)]
        def point(i,key):
            return poses.get_bone_pose(samples[i],key,unreal.AnimPoseSpaces.WORLD)
        def sole(i,key):
            b=point(i,key)
            return min(b.translation.z+b.rotation.rotate_vector(unreal.Vector(0,y,-9)).z for y in [-8,20])
        push='foot_'+name[-1].lower()
        lead='foot_r' if push=='foot_l' else 'foot_l'
        assert abs(sole(0,push))<1.6 and sole(0,lead)>4,name
        assert abs(sole(45,lead))<1.6 and sole(45,push)>7,name
        assert point(45,'hips').translation.z-point(49,'hips').translation.z>8,name
        assert min(sole(i,foot) for i in range(11,35) for foot in (push,lead))>7,name
        assert (point(19,lead).translation-point(30,lead).translation).length()>7,name
        assert (point(13,'hand_l').translation-point(33,'hand_l').translation).length()>12,name
        unreal.log(f'Borough jump {name} PASS {push} to {lead}')
    for name in ('March','Promenade','Jog','TownJog','Sprint','TownSprint','BurstFront','BurstBack','BurstLeft','BurstRight'):
        seq=unreal.load_asset('/Game/Arsenal/Movement/'+name)
        assert isinstance(seq,unreal.AnimSequence) and seq.get_editor_property('skeleton')==skeleton
        samples=[poses.get_anim_pose_at_time(seq,seq.get_play_length()*i/48,unreal.AnimPoseEvaluationOptions())
                 for i in range(49)]
        def bone(i,key):
            return poses.get_bone_pose(samples[i],key,unreal.AnimPoseSpaces.WORLD)
        if name.startswith('Burst'):
            lean=bone(16,'head').translation-bone(16,'hips').translation
            unreal.log(f'Dodge {name} head offset {lean}')
            if name=='BurstFront': assert lean.y>19
            if name=='BurstBack': assert lean.y<-13
            continue
        def ground(i,foot):
            b=bone(i,foot)
            return min(b.translation.z+b.rotation.rotate_vector(unreal.Vector(0,y,-9)).z for y in [-8,19])
        heights=[[ground(i,foot) for i in range(48)] for foot in ('foot_l','foot_r')]
        clear=[min(pair) for pair in zip(*heights)]
        flight=sum(1 for c in clear if c>2)
        unreal.log(f'Flight {name} airborne {flight}/48, peak {max(clear):.1f} cm, lowest {min(clear):.1f}')
        walking=name in ('March','Promenade')
        assert all(min(h)<1.5 and max(h)>(7 if walking else 19) for h in heights)
        width=sum(abs(bone(i,'foot_l').translation.x-bone(i,'foot_r').translation.x) for i in range(48))/48
        assert 7<width<16 and min(clear)>-2, (name,width,min(clear))
        if walking:
            assert max(clear)<3, (name,max(clear))
        else:
            assert flight>=(16 if 'Sprint' in name else 8)
        for foot in ('foot_l','foot_r','head','hips'):
            assert (bone(0,foot).translation-bone(48,foot).translation).length()<.7


def check():
    if not unreal.get_editor_subsystem(unreal.EditorActorSubsystem):
        raise RuntimeError("Editor actor subsystem unavailable")
    for shape in ("Cube", "Sphere", "Cylinder", "Cone", "Plane"):
        mesh = unreal.load_asset(f"/Engine/BasicShapes/{shape}")
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError(f"Missing static mesh {shape}")
        unreal.log(f"Borough shape {shape}: {mesh.get_bounding_box()}")
    for name in ("BoroughMode", "BoroughPawn", "BoroughMarket", "BoroughHUD"):
        if not unreal.load_class(None, "/Script/Borough." + name):
            raise RuntimeError(f"Missing game class {name}")
    assert isinstance(unreal.load_asset("/Game/Art/M_BellGate"), unreal.Material)
    assert isinstance(unreal.load_asset("/Game/Art/M_SteelTrail"), unreal.Material)
    trades=unreal.load_asset('/Game/BellMarket/M_Trades')
    assert isinstance(trades,unreal.Material)
    for kind in ('Color','RME','Normal'):
        atlas=unreal.load_asset('/Game/BellMarket/T_Trades_'+kind)
        assert isinstance(atlas,unreal.Texture2D)
        assert atlas.blueprint_get_size_x()==(4096 if kind=='Normal' else 2048)
    kit=['Bell','Brick','CanvasBlue','CanvasWine','Cooper','Crate','Door','Frame','Hamp','Lamp',
         'Pier','Shingle','Shopnight','Shopsun','Stall','Terracotta','Highstreet','Roundel','Bracket','Gatefoot']
    kit.extend('Setts'+str(k) for k in range(6))
    for stock in ('Gourd','Pippin','Pear','Loaf'):
        kit.extend([stock,stock+'Hamp'])
    for piece in kit:
        model=unreal.load_asset('/Game/BellMarket/SM_'+piece)
        assert isinstance(model,unreal.StaticMesh) and model.get_material(0)==trades,piece
        bounds=model.get_bounding_box()
        if piece.startswith('Setts'):
            # 480 x 432 cm repeat, 23 cm stagger and up to 2.3/3.6 cm of bend per edge.
            span=bounds.max-bounds.min
            assert 503<span.x<508 and 434<span.y<440 and 1.64<bounds.max.z<2.6,piece
    unreal.log(f'Borough market API PASS ({len(kit)} models)')
    manifest=Path(__file__).resolve().parents[1]/'Borough/Source/Borough/CombatSounds.inl'
    groups=re.findall(r'BOROUGH_SOUND\((\w+), (\d+)\)',manifest.read_text())
    assert len(groups)>=39
    total=0
    for action,count in groups:
        for variant in range(1,int(count)+1):
            wave=unreal.load_asset(f'/Game/Iron/S_{action}_{variant}')
            assert isinstance(wave,unreal.SoundWave),action
            assert wave.get_editor_property('num_channels')==1
            assert wave.get_editor_property('loading_behavior')==unreal.SoundWaveLoadingBehavior.FORCE_INLINE
            assert wave.get_editor_property('sound_asset_compression_type')==unreal.SoundAssetCompressionType.PCM
            assert not wave.get_editor_property('looping')
            total+=1
    unreal.log(f'Borough sound API PASS ({total} samples)')
    wear=unreal.load_asset('/Game/Falcon/M_Falcon')
    assert isinstance(wear,unreal.Material)
    for kind in ('Falcon_C','Falcon_N','Falcon_ORM'):
        texture=unreal.load_asset('/Game/Falcon/'+kind)
        assert isinstance(texture,unreal.Texture2D)
        assert texture.get_editor_property('srgb')==(kind=='Falcon_C')
    for part in ('Coat','Belt','Mask','Scarf','Mantle','Thigh','Boot','Shoe','Shoulder',
                 'Sleeve','Bracer','Glove','Mace','Cuirass','Pauldron','Longbow','Censer',
                 'BowMask','BowScarf','BowMantle','AshMask','AshScarf','AshMantle','HornMask','HornScarf','HornMantle'):
        mesh=unreal.load_asset('/Game/Kestrel/SKV_'+part)
        assert isinstance(mesh,unreal.StaticMesh) and mesh.get_material(0)==wear,part
    skeleton = unreal.load_asset("/Game/Arsenal/Warden_Skeleton")
    assert isinstance(skeleton, unreal.Skeleton)
    check_motion(skeleton)
    for name in ("Warden", "Veil", "Hunter", "Oracle", "Duelist", "Wayfarer"):
        warrior = unreal.load_asset("/Game/Kestrel/" + name)
        assert isinstance(warrior, unreal.SkeletalMesh)
        assert warrior.get_editor_property("skeleton") == skeleton
        materials = warrior.get_editor_property("materials")
        assert len(materials)==1 and materials[0].get_editor_property("material_interface")==wear,name
    form=unreal.load_asset("/Game/Kestrel/Study")
    assert isinstance(form,unreal.SkeletalMesh) and form.get_editor_property("skeleton")==skeleton
    surface=unreal.load_asset("/Game/Kestrel/Form/M_Study")
    assert isinstance(surface,unreal.Material)
    slots={str(slot.get_editor_property("material_slot_name")):slot.get_editor_property("material_interface")
           for slot in form.get_editor_property("materials")}
    assert slots=={"Skin":surface,"Worn":wear},slots
    wardrobe="/Game/Kestrel/Wardrobe/"
    complexion=unreal.load_asset(wardrobe+"M_Complexion")
    locks=unreal.load_asset(wardrobe+"M_Locks")
    features=unreal.load_asset(wardrobe+"M_Features")
    regalia=unreal.load_asset(wardrobe+"M_Guilder")
    for label in ("Visage_C","Visage_N","Iris_C"):
        assert isinstance(unreal.load_asset(wardrobe+label),unreal.Texture2D),label
    assert isinstance(complexion,unreal.Material) and isinstance(locks,unreal.Material)
    for morph_material in (complexion,features,regalia,wear):
        assert isinstance(morph_material,unreal.Material)
        assert morph_material.get_editor_property("used_with_morph_targets"),morph_material
    looks=["Warden","Veil","Hunter","Oracle","Duelist","Wayfarer","Study"]
    for prefix,names in [("Fit_",looks),("Cap_",looks[:5]),("Locks_",["Sweep","Knot","Curls"])]:
        for item in names:
            piece=unreal.load_asset(wardrobe+prefix+item)
            assert isinstance(piece,unreal.SkeletalMesh) and piece.get_editor_property("skeleton")==skeleton,item
            found={str(slot.get_editor_property("material_slot_name")):slot.get_editor_property("material_interface")
                   for slot in piece.get_editor_property("materials")}
            expected={"Worn":locks if prefix=="Locks_" else wear}
            if prefix=="Fit_":
                expected.update(Skin=complexion,Features=features)
                if item=="Duelist":expected["Worn"]=regalia
            assert found==expected,(item,found)
    unreal.log("Borough wardrobe assets PASS")
    for name in ("Idle", "Walk", "Back", "Left", "Right", "Run", "Leap", "Bound", "EvadeLeft", "EvadeRight",
                 "EvadeFront", "EvadeBack", "Slash", "Bash", "Guard", "Spark", "Stagger", "Death",
                 "StepLeft", "StepRight", "Retreat", "Backhand", "Thrust", "Cleave", "Rise",
                 "TownIdle", "TownWalk", "TownBack", "TownRun", "TownLeft", "TownRight",
                 "TownStepLeft", "TownStepRight", "TownRetreat", "Draw", "Channel", "Palm", "Loose"):
        clip = unreal.load_asset("/Game/Arsenal/Warden_Anim_Armature_" + name)
        assert isinstance(clip, unreal.AnimSequence) and clip.get_play_length() > .1
        assert clip.get_editor_property("skeleton") == skeleton
        poses = unreal.AnimPoseExtensions
        pose = poses.get_anim_pose_at_time(clip, .2, unreal.AnimPoseEvaluationOptions())
        neck = poses.get_bone_pose(pose, "head", unreal.AnimPoseSpaces.WORLD)
        assert abs(neck.scale3d.x - 1.) < .01, f"Head scale changed in {name}"
        if name == "Idle":
            assert 135 < neck.translation.z < 165, "Animation must use centimetres"
        if name == "Draw":
            grasp = poses.get_anim_pose_at_time(clip, .35 * clip.get_play_length(), unreal.AnimPoseEvaluationOptions())
            for prop in ("blade","shield"):
                assert poses.get_bone_pose(grasp, prop, unreal.AnimPoseSpaces.WORLD).translation.y < -15
        if name in ("Slash", "Backhand", "Thrust", "Cleave", "Rise", "Spark"):
            mid = poses.get_anim_pose_at_time(clip, .46 * clip.get_play_length(), unreal.AnimPoseEvaluationOptions())
            hand = poses.get_bone_pose(mid, "blade", unreal.AnimPoseSpaces.WORLD).translation
            tip = poses.get_bone_pose(mid, "blade_end", unreal.AnimPoseSpaces.WORLD).translation
            unreal.log(f"Borough {name} grip {hand}, tip {tip}")
            assert 95 < (tip-hand).length() < 99
            assert hand.y > 44
            if name != "Spark":
                check_strike(poses, clip, name)
    unreal.log("Borough editor API PASS")


check()
