"""Alternating takeoff and landing strides for the shared Borough skeleton.
Marker .75 is the moment the landing heel touches. Earlier keys use flight time.
"""
from pathlib import Path
from math import sin, cos, pi, tau, radians, sqrt
import bpy
from mathutils import Vector as V, Matrix, Euler

folder=Path(__file__).parent
exec((folder/'Motion.py').read_text(encoding="utf-8-sig"))
out=folder/'Kestrel'/'Air'
out.mkdir(parents=True,exist_ok=True)

def flight(clip,t):
    # The suffix names the foot leaving the ground last. Left is +X in bind space.
    left=clip.endswith('L')
    lead=-1 if left else 1
    run=clip.startswith('Bound')
    # Reach (cm), ground clearance, ankle pitch. The lead knee opens before the
    # rear heel finishes folding. Neither limb pauses at the top of the jump.
    plant=[
        (0, 5,7,14),(.115, 3,21,34),(.24,12,34,27),(.355,23,41,12),
        (.47,33,33,-2),(.57,36,23,-12),(.68,31,9,-14),(.75,23,0,-6),
        (.805,8,0,0),(.875,-13,0,5),(.946,-32,0,27),(1,-41,5,45)]
    trail=[
        (0,-23,0,29),(.085,-32,9,54),(.22,-42,20,73),(.335,-39,31,84),
        (.46,-30,37,77),(.57,-22,30,60),(.68,-24,18,44),(.75,-27,11,45),
        (.812,-28,15,53),(.895,-17,27,51),(.96,4,30,34),(1,22,22,11)]
    # Height, forward lean, axial roll, pelvic yaw and opposing ribcage yaw.
    z,lean,tilt,hips,ribs=keyframe([
        (0,85,15,3,-7,11),(.09,92,18,-2,-10,15),(.22,94,14,-5,-16,20),
        (.34,91,9,-3,-19,16),(.46,88,6,2,-14,8),(.59,90,10,5,-11,2),
        (.69,89,13,3,-9,5),(.75,86,14,1,-7,10),(.82,74,25,-5,-3,13),
        (.875,78,27,-4,5,6),(.945,86,16,1,9,-6),(1,89,11,3,10,-10)],t)
    drive=hump(t,0,.26,.81)
    descend=hump(t,.30,.67,.91)
    catch=hump(t,.745,.836,.98)
    if run:lean+=10+9*drive
    tilt*=lead
    hips*=lead
    ribs=ribs*lead-5
    hip=V((lead*(-2+5*between(t,.19,.68)-3*between(t,.86,1)),
           -2.7*drive-4*catch,z))
    m={}
    def pivot(name):
        parent,origin=parts[name]
        if not parent:return origin
        p,q=m[parent]
        return p+q@(origin-parts[parent][1])
    def put(name,q,where=None):
        m[name]=(pivot(name) if where is None else V(where),q)
    put('root',rot())
    put('hips',rot(lean*.22,-tilt*.46)@rot(0,0,hips),hip)
    put('spine',rot(lean*.72,tilt*.48)@rot(0,0,hips*.35+ribs*.65))
    put('chest',rot(lean,tilt)@rot(0,0,ribs))
    put('head',rot(lean*.23+7*descend+3*catch,tilt*.23,ribs*.16))
    put('drape',rot(lean+10+24*descend-9*catch,tilt,ribs*.67))
    # Shoulder swing lags hip rotation. Trail-side hand rises at push-off,
    # elbows open to arrest the fall, then come through as the next foot passes.
    swing,flex,spread,tip=keyframe([(0,15,59,12,19),(.11,37,78,16,9),
        (.245,46,87,19,4),(.38,31,75,27,11),(.51,16,57,38,21),
        (.67,9,44,32,28),(.755,17,50,24,26),(.846,26,70,19,15),
        (.93,-9,75,15,21),(1,-32,67,13,30)],t)
    for s,a in [(1,'l'),(-1,'r')]:
        landing=(s==lead)
        reach,lift,angle=keyframe(plant if landing else trail,t)
        if not run:
            reach*=.63
            lift*=.89
            if t>.75 and not landing:
                closing=between(t,.75,.952)
                reach=reach*(1-closing)-9*closing
                lift*=1-closing
                angle*=1-closing
        else:
            reach+=(5 if landing else -6)*drive
        pitch=radians(angle)
        ankle=9*cos(pitch)+max(20*sin(pitch),-8*sin(pitch))+max(lift,0)
        x=s*(10.3+(3.8 if landing else 6.1)*drive+2.6*descend)
        axis=V((x,-reach,ankle))-pivot('thigh_'+a)
        d=min(axis.length,82.88)
        axis.normalize()
        pole=V((s*(.12+.10*descend),-1,0))
        pole=(pole-axis*pole.dot(axis)).normalized()
        l=(42**2-41**2+d*d)/(2*d)
        knee=axis*l+pole*sqrt(max(0,42**2-l*l))
        down=V((0,0,-1))
        put('thigh_'+a,down.rotation_difference(knee).to_matrix())
        put('shin_'+a,down.rotation_difference(axis*d-knee).to_matrix())
        put('foot_'+a,rot(angle,s*3*drive,s*(6+5*drive)))
        counter=s*lead
        shoulder=16+counter*swing*(1 if run else .82)+catch*12
        elbow=shoulder-flex+counter*14
        yaw=ribs*.42
        put('collar_'+a,m['chest'][1]@rot(0,-s*(4*drive+9*descend),counter*4*drive))
        put('arm_'+a,rot(shoulder,-s*spread,yaw))
        put('fore_'+a,rot(elbow,-s*(.53*spread+7),yaw))
        put('hand_'+a,rot(elbow+5,-s*spread*.5,yaw))
        if s<0:put('blade',rot(tip-6*counter,0,-38-18*descend+counter*6))
        else:put('shield',rot(.49*shoulder,12+9*descend,-29+yaw))
    for prop in ('blade_end','spine_edge','sword','axe','hammer'):
        put(prop,m['blade'][1])
    put('bow',rot(-9+8*drive,-38,-25))
    for prop in ('nock_a','nock_b'):put(prop,m['bow'][1])
    return m

if __name__=='__main__':
    for name in ('LeapL','LeapR','BoundL','BoundR'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.unit_settings.scale_length=.01
        bpy.context.scene.render.fps=30
        rig=build_rig()
        animate(rig,{name:60},flight)
        rig.animation_data.action=bpy.data.actions[name]
        bpy.context.scene.frame_start=0
        bpy.context.scene.frame_end=60
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),
            object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,
            bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
            bake_anim_simplify_factor=0,axis_forward='-Z',axis_up='Y')
        print('Saved',name)
