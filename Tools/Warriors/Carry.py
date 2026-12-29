"""Empty-handed locomotion and the two-handed reach for the back harness."""

# Hand targets are in chest space when reaching behind the shoulder, then
# transition to world-facing coordinates when the blade clears the body.
def draw_gear(put,pivot,motion,t,s,a):
    p,m=motion['chest']
    if s<0:
        grip=p+m@V((-27,21,23))
        reach=keyframe([(0,-29,-6,84),(.09,-41,-13,102),(.18,-44,-19,141),
                        (.255,-54,8,157),(.36,-27,22,148)],min(.36,t))
        clear=keyframe([(.37,-28,20,147,55,90),(.46,-40,14,173,53,117),
                        (.57,-57,0,168,29,181),(.69,-68,-29,133,-4,259),
                        (.79,-53,-44,110,7,313),(.93,-31,-16,92,27,350),
                        (1,-30,-12,91,23,351)],max(.37,t))
        joint='blade'
        hold=rot(55,0,90)
        pole=V((-1,-.08,-.68))
    else:
        grip=p+m@V((9,29,-10))
        reach=keyframe([(0,28,-5,84),(.1,36,9,91),(.2,32,28,101),
                        (.31,16,34,112),(.36,10,30,114)],min(.36,t))
        clear=keyframe([(.37,9,29,114,0,90),(.47,27,35,111,1,77),
                        (.58,42,19,104,4,43),(.72,42,-5,97,9,8),
                        (.83,34,-27,93,7,-24),(.93,26,-32,94,5,-36),
                        (1,25,-30,96,6,-30)],max(.37,t))
        joint='shield'
        hold=rot(0,0,90)
        pole=V((1,.52,-.65))
    target=V(reach).lerp(grip,between(t,.245,.35)).lerp(V(clear[:3]),between(t,.37,.48))
    lift=between(t,.36,.48)
    orient=(m@hold).to_quaternion().slerp(rot(clear[3],0,clear[4]).to_quaternion(),lift)
    shoulder=pivot('arm_'+a)
    # Put the centre of the hand on the hilt by solving to the end of the
    # gloved palm, five centimetres past the wrist.
    direction=target-shoulder
    axis=direction.normalized()
    bend=(pole-axis*pole.dot(axis)).normalized()
    upper=V((3*s,0,-30))
    fore=V((0,-1,-33))
    length=min(direction.length,upper.length+fore.length-.4)
    split=(upper.length_squared-fore.length_squared+length**2)/(2*length)
    arm=split*axis+sqrt(max(0,upper.length_squared-split**2))*bend
    sleeve=upper.rotation_difference(arm)
    put('arm_'+a,sleeve.to_matrix())
    # Use a forward reference for the sword arm as it passes straight up.
    ref=V((0,-1,0)) if s<0 else sleeve@fore
    elbow=(ref.rotation_difference(axis*length-arm)@fore.rotation_difference(ref)).to_matrix()
    put('fore_'+a,elbow)
    put('hand_'+a,elbow)
    put(joint,orient.to_matrix())

def town_arm(put,s,a,frame,stride,run,lateral,going):
    # Shoulder leads the elbow. The wrist follows through the reversal.
    amount=(1 if not lateral else .56)*going
    beat=frame+(.42 if run else -.21)+(.0 if s==1 else pi)
    swing=amount*cos(beat)
    roll=amount*cos(beat-.39)
    if stride:
        shoulder=(20 if run else 8)+(30 if run else 23)*swing
        fore=shoulder-(46 if run else 19)+(12 if run else 7)*roll
        wrist=fore+(11 if run else 5)*cos(beat-.64)
        yaw=s*(-7+6*roll)
        spread=9+2*swing
    else:
        shoulder=5+1.4*s+1.65*sin(frame+.3*s)
        fore=-10+2*s+1.5*sin(frame-.35)
        wrist=fore-3+.75*cos(frame)
        yaw=-6*s
        spread=7.5+.65*sin(frame)
    put('arm_'+a,rot(shoulder,-s*spread,yaw))
    put('fore_'+a,rot(fore,s*1.2,yaw*.64))
    put('hand_'+a,rot(wrist,2*s,yaw))
    # Held prop rotations are irrelevant while the runtime back mount is in use.
    put('blade' if s<0 else 'shield',rot())
