"""Bind poses and authored motion. One shared skeleton, ground contact in centimetres."""
parts = {
    'root': (None,(0,0,0)),
    'hips': ('root',(0,0,94)),
    'spine': ('hips',(0,0,106)),
    'chest': ('spine',(0,0,124)),
    'head': ('chest',(0,0,153)),
    'drape': ('chest',(0,12,148)),
}
for s,a in [(1,'l'),(-1,'r')]:
    parts.update({
        'thigh_'+a: ('hips',(10*s,0,92)),
        'shin_'+a: ('thigh_'+a,(10*s,0,50)),
        'foot_'+a: ('shin_'+a,(10*s,0,9)),
        'collar_'+a: ('chest',(6*s,0,143)),
        'arm_'+a: ('collar_'+a,(22*s,0,141)),
        'fore_'+a: ('arm_'+a,(25*s,0,111)),
        'hand_'+a: ('fore_'+a,(25*s,0,83)),
        'blade' if s<0 else 'shield': ('hand_'+a,(25*s,-1,78))
    })
# A gameplay marker follows the blade even when the upper body is layered over a stride.
parts['blade_end']=('blade',(-25,-98,78))
parts['spine_edge']=('blade',(-25,-1,88))
for prop in ('sword','axe','hammer'):
    parts[prop]=('blade',(-25,-1,78))
parts['bow']=('hand_l',(25,-1,78))
parts['nock_a']=('bow',(25,14,147))
parts['nock_b']=('bow',(25,14,9))
parts={k:(p,V(v)) for k,(p,v) in parts.items()}
exec((folder/'Fencing.py').read_text(encoding="utf-8-sig"))
exec((folder/'Carry.py').read_text(encoding="utf-8-sig"))

def build_rig():
    data=bpy.data.armatures.new("Company")
    rig=bpy.data.objects.new("Armature",data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(parent,origin) in parts.items():
        b=data.edit_bones.new(name)
        b.head=origin; b.tail=origin+V((0,4,0))
        if parent: b.parent=data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig

def rot(x=0,y=0,z=0): return Euler(tuple(map(radians,(x,y,z))),'XYZ').to_matrix()
def smooth(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)
def between(t,a,b):return smooth((t-a)/(b-a))
def hump(t,a,b,c):return between(t,a,b)*(1-between(t,b,c))

def aim_arm(put,pivot,s,a,target):
    shoulder=pivot('arm_'+a)
    span=V(target)-shoulder
    along=span.normalized()
    pole=V((s,.45,-.66))
    elbow=(pole-along*pole.dot(along)).normalized()
    length=min(span.length,62.88)
    upper=V((s*3,0,-30))
    lower=V((0,-1,-33))
    reach=(upper.length_squared-lower.length_squared+length**2)/(2*length)
    arm=along*reach+elbow*sqrt(max(0,upper.length_squared-reach**2))
    put('arm_'+a,upper.rotation_difference(arm).to_matrix())
    ref=V((0,-1,-.38))
    fore=(ref.rotation_difference(along*length-arm)@lower.rotation_difference(ref)).to_matrix()
    put('fore_'+a,fore)
    put('hand_'+a,fore)

cuts['Channel']=[
    (0,-31,-11,91,23,-9,-16,8,2,4),
    (.20,-44,-14,116,-58,-29,-42,7,-4,9),
    (.30,-38,-30,129,-38,-17,-24,8,-2,10),
    (.46,-12,-70,128,-2,1,39,16,5,12),
    (.57,-9,-74,122,4,4,48,21,6,13),
    (.74,-24,-39,106,9,10,12,11,3,7),
    (1,-31,-11,91,23,-9,-16,8,2,4)]

cuts['Palm']=cuts['Spark']

def pose(clip,t):
    # Moving feet are solved to a target with a forward-pointing knee.
    town=clip.startswith('Town')
    if town:clip=clip[4:]
    drawing=clip=='Draw'
    archery=clip=='Loose'
    frame=t*tau
    stride=clip in ('Walk','Run','Left','Right','Back','StepLeft','StepRight','Retreat')
    run=clip in ('Run','Left','Right','Retreat')
    going= -1 if clip in ('Back','Retreat') else 1
    lateral= 1 if clip.endswith('Left') else -1 if clip.endswith('Right') else 0
    dodge=clip.startswith('Evade')
    flying=clip in ('Leap','Bound')
    dash=clip=='Bound'
    lean=6
    turn=-11
    sink=4.5
    sway=0
    bank=0
    breath=sin(frame)
    leglift=0
    duck=0
    hit=0
    block=0
    action=clip in cuts
    striking=clip in steps
    topple=0
    if clip=='Idle':
        # Weight on the rear leg, shield slightly forward, weapon at low guard.
        lean=8+breath*.45
        turn=-16+breath*1.1
        bank=2.8
        sway=-2.6+.5*breath
    if stride:
        sink=(4.8 if run else 3.6)+(2.6 if run else 1.8)*sin(2*frame-.9)
        lean=(17 if run else 8) if not lateral else 11
        sway=sin(frame)*(2 if not lateral else 3)
        turn=-6+cos(frame)*7
        bank=sin(frame)*2
        breath=0
    if flying:
        leglift=between(t,.03,.35)*(1-between(t,.54,.79))
        duck=hump(t,.68,.82,1)
        lean=9+(37 if dash else 16)*leglift+14*duck
        turn=-18-(19 if dash else 12)*leglift
        sink+=duck*15
        bank=leglift*6
    if dodge:
        duck=sin(pi*t)**.65
        sink+=23*duck
        side={'EvadeLeft':1,'EvadeRight':-1}.get(clip,0)
        lean+=duck*(-20 if clip=='EvadeBack' else 28 if clip=='EvadeFront' else 14)
        bank=side*duck*24; sway=side*duck*6
    if action:
        keys=keyframe(cuts[clip],t)
        turn,lean,bank,sink=keys[5:]
        if striking:
            # Hips unwind first. Ribs lead the hand, then the front knee
            # absorbs the weight while the sword is still travelling.
            turn=keyframe(cuts[clip],t+.023*hump(t,.20,.38,.54))[5]
            sink+=2.25*hump(t,.45,.548,.68)-1.3*hump(t,.61,.725,.86)
            lean+=2.8*hump(t,.46,.56,.73)
        drive=hump(t,.2,.49,.95)
        sway=-2.6+7.5*drive
        breath=0
    if archery:
        draw=hump(t,0,.49,.98)
        turn,lean,bank,sink=keyframe([(0,-16,8,2,4),(.2,-24,7,-3,8),(.54,-64,2,-5,9),
            (.64,-70,1,-6,9),(.77,-60,2,-4,8),(1,-16,8,2,4)],t)
        breath=0
    if clip in ('Bash','Guard'):
        block=1
        if clip=='Bash':hit=hump(t,.1,.38,.72)
        turn=-27-22*hit; lean=8+19*hit; sink+=6*hit
    if clip=='Stagger':
        hit=hump(t,0,.23,1); lean-=33*hit; sink+=17*hit; bank=hit*8
    if clip=='Death':
        topple=between(t,.1,.85)
        sink=3+78*topple
        lean=6-94*topple
        turn=-11+20*topple
    motion={}
    def pivot(name):
        parent,origin=parts[name]
        if not parent:return origin
        p,m=motion[parent]
        return p+m@(origin-parts[parent][1])
    def put(name,m,origin=None):
        motion[name]=(pivot(name) if origin is None else V(origin),m)
    if town:
        if stride:
            step=frame+(.64 if run else .02)
            lean=(10 if run else 4)+1.2*sin(2*step-.9)
            bank=(2.6 if run else 3.2)*sin(step-.42)
            turn=going*(10 if run else 8)*cos(step-.22)
            sway=(2.7 if run else 3.2)*sin(step-.28)
            sink=(4.65 if run else 3.1)+(2.55 if run else 1.35)*sin(2*step-.8)
        else:
            lean=3+.72*breath
            turn=-4+2.25*sin(frame-.44)
            bank=1.8+.55*cos(frame)
            sway=-2+1.35*sin(frame-.65)
            sink=2.45
    if drawing:
        turn,lean,bank,sink,sway=keyframe([
            (0,-4,3,2,3,-2),(.18,-18,8,-4,5,-5),(.34,-24,14,-5,8,-3),
            (.51,-7,7,-7,5,0),(.68,13,4,2,4,3),(.83,-5,11,4,7,1),(1,-16,8,2,4,-3)],t)
        breath=0
    put('root',rot())
    if striking:
        pelvis,sway,forward,reach,lift,counter=keyframe(balance[clip],t)
        pelvis=keyframe(balance[clip],t+.034*hump(t,.17,.31,.52))[0]
        breath=0
        # Lean into the line of attack, independent of the twist around it.
        put('hips',rot(lean*.23,bank*.32)@rot(0,0,pelvis),(sway,-forward,94-sink))
        put('spine',rot(lean*.62,bank*.61)@rot(0,0,.54*pelvis+.46*turn))
        put('chest',rot(lean,bank)@rot(0,0,turn))
    elif town:
        twist=-turn*.68 if stride else -2+.68*cos(frame)
        put('hips',rot(0,-bank*.68,twist),(sway,0,94-sink+.38*breath))
        put('spine',rot(lean*.53,.22*bank,turn*.19))
        put('chest',rot(lean,bank,turn))
    else:
        put('hips',rot(0,0,-turn*.16 if stride else turn*.21 if action else 0),
            (sway,-10*drive if action else 0,94-sink+.46*breath))
        put('spine',rot(lean*.53,bank*.5,turn*.38))
        put('chest',rot(lean+1.25*breath,bank,turn))
    put('head',rot(lean*.39 if not topple else lean,bank*.38,turn*(.18 if striking else .27)))
    cloth=turn if not striking or not action else keyframe(cuts[clip],max(0,t-.076))[5]
    put('drape',rot(lean+(8+6*sin(2*frame) if stride else 1)+leglift*9,bank+.9*breath,cloth*.72))

    for s,a in [(1,'l'),(-1,'r')]:
        u=(t+(0 if s==1 else .5))%1
        cycle=cos(tau*u)
        foot=V((s*14,-s*10,9))
        footAngle=0
        toe=10*s
        if clip=='Idle' or action or archery:
            foot=V((s*16,-s*18,9))
            if s<0:toe=-23
        if town and not stride:
            foot=V((s*12,-s*5,9))
            toe=s*9
        if drawing:
            foot=V((s*(12+4*between(t,.34,.86)),-s*(5+13*between(t,.37,.84)),9+6*hump(t,.36,.55,.78)))
            if s<0:toe=-9-14*between(t,.48,.88)
        if stride:
            planted=(.26 if run else .48) if lateral else (.32 if run else .54)
            dist=(25 if run else 20) if lateral else (40 if run else 34)
            if u<planted:
                along=1-2*u/planted
                arc=0
            else:
                f=(u-planted)/(1-planted)
                along=-cos(pi*f)
                arc=sin(pi*f)
                footAngle=arc*((57 if run else 22)*(1-f) - 16*f)
            foot=V((s*(16 if lateral else 12)+lateral*along*dist, -along*dist*going if not lateral else -s*12, 9+arc**1.55*(29 if run else 12)))
            if lateral:footAngle*=.28
        if flying:
            foot=foot.lerp(V((s*13,-39 if s>0 else 49 if dash else 25,57 if s>0 else 35)),leglift)
            footAngle=(4 if s>0 else 58)*leglift
        if dodge:
            foot+=V((s*14,(-s*15)+lean*.53,0))*duck
        if striking:
            foot,footAngle,toe=strike_foot(clip,t,s)
        elif action and s<0:foot.z+=drive*6;footAngle+=drive*19
        if topple:foot=foot.lerp(V((s*17,-80,9)),topple)
        thigh='thigh_'+a
        hip=pivot(thigh)
        span=foot-hip
        length=min(span.length,82.98)
        unit=span.normalized()
        pole=V((s*.115,-1,.1))
        pole=(pole-unit*pole.dot(unit)).normalized()
        l=(42**2-41**2+length**2)/(2*length)
        knee=unit*l+pole*sqrt(max(0,42**2-l**2))
        down=V((0,0,-1))
        put(thigh,down.rotation_difference(knee).to_matrix())
        put('shin_'+a,down.rotation_difference(unit*length-knee).to_matrix())
        put('foot_'+a,rot(footAngle-74*topple,0,toe))
        collar=motion['chest'][1]
        if striking:
            collar=collar@(rot(0,lift,reach) if s<0 else rot(0,.35*lift,counter))
        if town:
            collar=collar@rot(0,-s*(2*sin(frame*2-.55) if stride else 1.6*breath),
                -(6 if run else 4)*sin(frame+.31) if stride else .7*cos(frame))
        if drawing:
            collar=collar@rot(0,19*hump(t,.10,.39,.69) if s<0 else 8*hump(t,.1,.29,.64),
                s*13*hump(t,.06,.33,.72))
        put('collar_'+a,collar)
        if archery:
            if s>0:
                target=keyframe([(0,23,-27,95),(.2,19,-48,118),(.5,8,-79,139),
                    (.60,8,-82,139),(.66,8,-80,142),(.79,11,-66,129),(1,23,-27,95)],t)
                aim_arm(put,pivot,s,a,target)
                put('shield',rot(0,0,-28))
            else:
                target=keyframe([(0,-31,-11,91),(.2,9,-35,118),(.29,8,-32,134),
                    (.54,-6,-10,144),(.6,-7,-9,145),(.68,-18,8,145),(.8,-36,5,121),(1,-31,-11,91)],t)
                aim_arm(put,pivot,s,a,target)
                put('blade',rot(20,0,-14))
            continue
        if town:
            town_arm(put,s,a,frame,stride,run,lateral,going)
            continue
        if drawing:
            draw_gear(put,pivot,motion,t,s,a)
            continue
        # Weapon arm trails on takeoff. The leading arm tucks behind the shield.
        wave=cycle*(33 if run else 24)*going if stride else 0
        shoulder=(8 if s>0 else 14) + wave
        elbow= -54 if s>0 else -35
        if stride:elbow+=-22 if run else -6
        extension=7
        yaw=turn*.58
        bladePitch=16
        bladeYaw=-17
        shieldYaw=-21
        if clip=='Idle':
            shoulder+=(-8 if s>0 else 5)+breath*1.1
            elbow-=7
            bladePitch=23+2*breath
            bladeYaw=-9+1.6*breath
            shieldYaw=-30
        if flying:
            shoulder+=leglift*(-41 if s>0 else 39)+duck*11
            elbow-=leglift*8
            bladePitch+=leglift*15; bladeYaw-=leglift*(125 if dash else 67)
            shieldYaw-=leglift*14
        if dodge:
            shoulder+=duck*(-23 if s>0 else 28)
            elbow-=duck*24; bladeYaw-=duck*64
        if block:
            if s==1:
                shoulder=-37-40*hit; elbow=-48+31*hit; extension=0; yaw=-37+13*hit
                shieldYaw=-86
            else:shoulder=11; elbow=-49; bladePitch=5; bladeYaw=-12
        if action:
            if s<0:
                weapon_arm(put,pivot,t,keys,clip)
                continue
            # Keep the buckler open and clear of the returning weapon.
            shoulder=10+max(-22,min(32,turn*.57))
            if striking:
                shoulder+=counter*.56+6*hump(t,.42,.55,.72)
                extension+=4*hump(t,.33,.495,.63)
            yaw=6+turn*.35
            elbow=-62+drive*14
            extension+=8+drive*16
            shieldYaw=-29+turn*.35
        if topple:
            shoulder-=88*topple; extension+=25*topple; elbow*=1-topple
            bladePitch*=1-topple
        put('arm_'+a,rot(shoulder,-s*extension,yaw))
        put('fore_'+a,rot(shoulder+elbow,-s*extension*.37,yaw))
        put('hand_'+a,rot(shoulder+elbow,-s*extension*.37,yaw))
        if s<0:put('blade',rot(bladePitch,0,bladeYaw))
        else:put('shield',rot(6+wave*.56,7+topple*58,shieldYaw))
    if clip=='Palm':
        # Cast over the rim of the shield with the left palm. The axe stays low.
        mirror=Matrix.Diagonal(V((-1,1,1)))
        for bone in ('collar','arm','fore','hand'):
            left,right=bone+'_l',bone+'_r'
            p,q=motion[right]
            r,w=motion[left]
            motion[left]=mirror@p,mirror@q@mirror
            motion[right]=mirror@r,mirror@w@mirror
        for bone in ('hips','spine','chest','head','drape'):
            p,q=motion[bone]
            motion[bone]=mirror@p,mirror@q@mirror
        put('blade',rot(25,0,-39))
        put('shield',rot(4,10,28))
    for prop in ('blade_end','spine_edge','sword','axe','hammer'):
        put(prop,motion['blade'][1])
    bow=rot(0,-12+10*draw,-5) if archery else rot(-8,-33+3*sin(frame),-23)
    put('bow',bow)
    for prop in ('nock_a','nock_b'):put(prop,bow)
    if archery:
        return blend_poses(pose('Idle',0),motion,between(t,0,.17)*(1-between(t,.79,1)))
    if drawing:
        reached=blend_poses(pose('TownIdle',0),motion,between(t,0,.17))
        return blend_poses(reached,pose('Idle',0),between(t,.79,1))
    if action or clip=='Bash':
        return blend_poses(pose('Idle',0),motion,between(t,0,.14 if striking else .20)*(1-between(t,.8,1)))
    return motion

def animate(rig, selections=None, sample=pose):
    rig.animation_data_create()
    lengths={'Idle':40,'Walk':32,'Back':32,'Run':24,'Left':24,'Right':24,
             'EvadeFront':12,'EvadeBack':12,'EvadeLeft':12,'EvadeRight':12,
             'StepLeft':32,'StepRight':32,'Retreat':24,
             'Bash':24,'Guard':32,'Stagger':22,'Death':24,
             'Leap':28,'Bound':28}
    lengths.update({key:50 for key in cuts})
    for key in ('Idle','Walk','Back','Run','Left','Right','StepLeft','StepRight','Retreat'):
        lengths['Town'+key]=lengths[key]
    lengths['Draw']=48
    lengths['Loose']=48
    for clip,count in (selections or lengths).items():
        act=bpy.data.actions.new(clip)
        act.use_fake_user=True
        rig.animation_data.action=act
        prev={}
        for i in range(count+1):
            motion=sample(clip,i/count)
            for name,(p,rotmat) in motion.items():
                bone=rig.pose.bones[name]
                parent,origin=parts[name]
                local=rotmat
                offset=p-origin
                if parent:
                    op,par=motion[parent]
                    local=par.transposed()@rotmat
                    offset=par.transposed()@(p-op)-(origin-parts[parent][1])
                q=local.to_quaternion()
                if name in prev and q.dot(prev[name])<0: q.negate()
                prev[name]=q
                bone.rotation_mode='QUATERNION'
                bone.rotation_quaternion=q
                bone.location=offset
                bone.keyframe_insert('rotation_quaternion',frame=i,group=name)
                bone.keyframe_insert('location',frame=i,group=name)
        for f in act.fcurves:
            for point in f.keyframe_points:point.interpolation='LINEAR'
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis.identity()

