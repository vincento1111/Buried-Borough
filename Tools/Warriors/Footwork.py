"""Author the running and evasive takes on the existing Company skeleton.
Run with the Blender 4.2 Python environment. In bind space, forward is -Y.
"""
from pathlib import Path
from math import sin, cos, pi, tau, radians, sqrt
import bpy
from mathutils import Vector as V, Matrix, Euler

folder=Path(__file__).parent
exec((folder/'Motion.py').read_text(encoding="utf-8-sig"))
out=folder/'Movement'
out.mkdir(exist_ok=True)


def foot_arc(u,fast,walking,town):
    # Plant at phase 0, pass under the hip, then roll off the ball of the foot.
    # Opposite contacts are half a cycle apart. Only the walks overlap support.
    if walking:
        step=136 if town else 148
        front=34 if town else 36
        contact=.59
        rows=[(-.05,front+4,3,-17),(0,front,0,-13),(.082,front-.082*step,0,0),
              (.35,front-.35*step,0,0),(.466,front-.466*step,0,10),
              (contact,front-step*contact,0,39),(.655,-47,5,45),
              (.76,-11,10,17),(.84,18,8,-2),(.95,front+4,3,-17),
              (1,front,0,-13),(1.082,front-.082*step,0,0)]
    else:
        step,front,contact=(304,29,.247) if fast else (244,30,.303)
        rear=front-step*contact
        rows=[(-.075,front+11,8,-11),(0,front,0,-4),(.05,front-step*.05,0,0),
              (.135,front-step*.135,0,2),(contact,rear,0,41 if fast else 33),
              (contact+.078,rear-11,19 if fast else 14,63),
              (.51,-43,37 if fast else 28,76 if fast else 68),
              (.65,-8,39 if fast else 29,52 if fast else 41),
              (.775,29,30 if fast else 20,16),(.865,front+14,16,-7),
              (.925,front+11,8,-11),(1,front,0,-4),(1.05,front-step*.05,0,0)]
    reach,clear,angle=keyframe(rows,u)
    if u<=contact:
        reach=front-step*u
        clear=0
    a=radians(angle)
    # Compensate for rotation of the heel/toe during the planted interval.
    roll=(20 if angle>0 else -8)*(1-cos(a))+9*sin(a)
    reach+=roll*(1-between(u,contact,contact+.13)+between(u,.93,1))
    z=9*cos(a)+max(20*sin(a),-8*sin(a))+max(0,clear)
    return reach,z,angle


def gait(clip,t):
    fast=clip.endswith('Sprint')
    town=clip.startswith('Town') or clip=='Promenade'
    walking=clip in ('Promenade','March')
    dodge=clip.startswith('Burst')
    fore={'BurstFront':1,'BurstBack':-1}.get(clip,0)
    side={'BurstLeft':1,'BurstRight':-1}.get(clip,0)
    frame=t*tau
    # The torso opposes the hips. Shoulder movement trails the push from the ground.
    wave=cos(frame+.57)
    roll=sin(frame-.21)
    load=cos(2*frame-(1.41 if fast else 1.72))
    lean=(18 if fast else 10)+(0 if town else 4)+2.4*sin(2*frame-.52)
    pelvis=-wave*(12 if fast else 9)
    ribs=cos(frame+.25)*(17 if fast else 12)-(0 if town else 6)
    bank=(4.5 if fast else 3.2)*roll
    hip=V(((1.55 if fast else 2.3)*cos(frame-.8),0,
           88.9-5.85*load if fast else 88.25-4.9*load))
    if walking:
        # A long, quiet stroll with an upright chest, relaxed wrists and
        # weight crossing to the planted hip. March keeps a ready sword arm.
        lean=(2.1 if town else 7.4)+.94*sin(2*frame-.61)
        pelvis=-(7.8 if town else 6.4)*cos(frame-.36)
        ribs=(8.6 if town else 6.3)*cos(frame-.53)-(0 if town else 9)
        bank=(2.6 if town else 1.7)*sin(frame-.35)
        hip=V(((3.1 if town else 2.45)*sin(frame-.32),0,
               (89.45 if town else 88.6)-2.15*cos(2*frame-.48)))
    if dodge:
        # Gather, drive, suspension, braking contact and recovery all have
        # independent timing. A backstep leads with the hips, chin tucked.
        drive=hump(t,.005,.32,.82)
        tuck=hump(t,.03,.20,.46)
        catch=hump(t,.55,.765,1.)
        float_time=hump(t,.15,.41,.69)
        hip=V((side*(11*drive-5*catch),-fore*(11*drive-4*catch),
               89-14*tuck-17*catch-3*drive+4*float_time))
        lean=7+fore*(40*drive-12*catch)+abs(side)*12*drive+4*tuck+6*catch
        bank=side*(33*drive-11*catch)+3*fore*drive
        pelvis=-9*fore*drive-12*side*tuck+9*side*catch
        ribs=-16+fore*(-19*drive+14*catch)+side*(-18*drive+8*catch)
    m={}
    def pivot(name):
        parent,origin=parts[name]
        if not parent:return origin
        p,q=m[parent]
        return p+q@(origin-parts[parent][1])
    def put(name,q,where=None):
        m[name]=(pivot(name) if where is None else V(where),q)
    put('root',rot())
    put('hips',rot(lean*.22,-bank*.37)@rot(0,0,pelvis),hip)
    put('spine',rot(lean*.74,bank*.54)@rot(0,0,pelvis*.40+ribs*.60))
    put('chest',rot(lean,bank)@rot(0,0,ribs))
    put('head',rot(lean*.25+(7*drive if dodge and fore<0 else 0),bank*.27,ribs*.17))
    put('drape',rot(lean+(26*drive if dodge else 14+6*sin(2*frame-.63)),bank*.6,ribs*.67))
    for s,a in [(1,'l'),(-1,'r')]:
        u=(t+(0 if s==1 else .5))%1
        if dodge:
            lead=s==(side or fore)
            start=.055 if lead else .145
            end=.645 if lead else .85
            fly=hump(t,start,.36 if lead else .49,end)
            reach=(35 if lead else -32)*drive+(26 if lead else -16)*catch
            x=s*(15+abs(side)*7*catch)+side*reach*.77
            y=-s*(15-11*drive)-fore*reach
            angle=(-11 if lead else 47)*fly+8*catch
            z=9+fly*(19 if lead else 32)+max(0,angle)*.27
            toe=s*(9+14*catch)
        else:
            reach,z,angle=foot_arc(u,fast,walking,town)
            # Narrow tracks under the centre of mass. Allow a little clearance
            # at the passing knee, with no side-to-side skate at ground contact.
            track=(6.3 if town else 6.6) if walking else (4.4 if fast else 5.05)
            x=s*(track+(1.6 if walking else 2.35)*hump(u,.56 if walking else .37,.74 if walking else .62,.93))
            y=-reach
            toe=s*((2.2 if walking else 1.15)+1.6*hump(u,.52,.73,.96))
        p=pivot('thigh_'+a)
        vec=V((x,y,z))-p
        d=min(vec.length,82.88)
        axis=vec.normalized()
        pole=V((.15*s+.34*side*drive if dodge else -.072*s,-1,0))
        pole=(pole-axis*pole.dot(axis)).normalized()
        l=(42**2-41**2+d*d)/(2*d)
        knee=axis*l+pole*sqrt(max(0,42**2-l*l))
        down=V((0,0,-1))
        put('thigh_'+a,down.rotation_difference(knee).to_matrix())
        put('shin_'+a,down.rotation_difference(axis*d-knee).to_matrix())
        put('foot_'+a,rot(angle,0,toe))
        # A bent elbow drives past the ribs. Keep the weapon clear of the leading knee.
        counter=cos(tau*u+.45)
        if dodge:
            lift=drive*(-24*s*fore+side*13)+catch*(14*s*fore-6)
            shoulder=10+lift
            bend=-55-18*drive+12*catch
            spread=13+abs(side)*19*drive+catch*9
            collar=rot(0,s*7*drive,13*fore*drive)
            tip=20+17*drive-16*catch
        elif walking:
            swing=cos(tau*u-.32)
            # The hand on the same side as the leading foot trails the torso.
            shoulder=(3+21*swing) if town else (9+14*swing)
            bend=(-14-4.5*sin(tau*u-.75)+3*swing) if town else (-32+7*swing)
            spread=(4.8+1.6*sin(tau*u-.46)) if town else 13
            collar=rot(0,-s*1.6*sin(frame*2-.55),3.7*wave)
            tip=9+9*swing
        else:
            extra=1 if town else .74
            shoulder=20+counter*(54 if fast else 39)*extra
            bend=(-88 if fast else -72)+sin(tau*u+.24)*13+counter*10
            if not town: bend+=8 if s>0 else 17
            spread=8 if town else 17
            collar=rot(0,-s*4*sin(frame*2-.55),5*wave)
            tip=17+sin(frame+.45)*12+counter*8
        put('collar_'+a,m['chest'][1]@collar)
        yaw=ribs*.52
        put('arm_'+a,rot(shoulder,-s*spread,yaw))
        put('fore_'+a,rot(shoulder+bend,-s*spread*.46,yaw))
        put('hand_'+a,rot(shoulder+bend,-s*spread*.46,yaw))
        if s<0:put('blade',rot(tip,0,-27-(46*drive if dodge else 9*roll)))
        else:put('shield',rot(4+.42*shoulder,10,-32+yaw*.5))
    for prop in ('blade_end','spine_edge','sword','axe','hammer'):
        put(prop,m['blade'][1])
    put('bow',rot(-13,-37,-20))
    for prop in ('nock_a','nock_b'):put(prop,m['bow'][1])
    if dodge:
        return blend_poses(pose('Idle',0),m,between(t,0,.115)*(1-between(t,.81,1)))
    return m


if __name__=='__main__':
    for name in ('March','Promenade','Jog','TownJog','Sprint','TownSprint','BurstFront','BurstBack','BurstLeft','BurstRight'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length=.01
        bpy.context.scene.render.fps=30
        rig=build_rig()
        animate(rig,{name:48},gait)
        rig.animation_data.action=bpy.data.actions[name]
        bpy.context.scene.frame_start=0
        bpy.context.scene.frame_end=48
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),
            object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,
            bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
            bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
        print('Saved',name)
