"""Motion keys in the fighter's local frame. Forward is -Y, weapon side is -X.
The common contact frame (.46) maps to each move's own windup in Duel.h.
Each row gives time, wrist XYZ, blade pitch/yaw, chest twist, lean, bank, knee bend.
"""
import re

# Read the same easing intervals the capsule uses. A planted foot must travel
# backwards in the mesh at exactly the rate the fighter advances in the world.
step_file=folder.parents[1]/'Borough/Source/Borough/StrikeSteps.inl'
steps={}
for row in re.findall(r'BOROUGH_STEP\(([^)]+)\)',step_file.read_text()):
    name,baked,playable,*phases=(part.strip() for part in row.split(','))
    # Keep these clips at the original stride. The game positions the feet
    # for the playable distance after blending and accounting for obstacles.
    steps[name]=(int(baked),*(int(key)/1000 for key in phases))

# Phase, pelvis yaw, lateral and forward weight shift, sword clavicle reach
# and lift, shield clavicle counter-rotation. The belt starts unwinding before
# the ribs. The weapon shoulder finishes extending after the hips brake.
balance={
    'Slash':[(0,0,-3,0,0,0,0),(.18,-31,-8,-6,-16,11,-11),
             (.37,12,1,6,9,13,5),(.49,33,7,11,23,5,16),
             (.64,36,9,8,14,-4,12),(.81,16,3,3,3,-2,5),(1,0,-3,0,0,0,0)],
    'Backhand':[(0,0,-3,0,0,0,0),(.22,34,8,-2,15,-3,12),
                (.34,22,6,4,24,1,15),(.49,-13,-4,9,5,9,-3),
                (.65,-32,-9,6,-18,14,-14),(.8,-16,-6,2,-10,6,-6),(1,0,-3,0,0,0,0)],
    'Thrust':[(0,0,-3,0,0,0,0),(.19,-24,-8,-7,-19,1,-9),
              (.32,8,-3,2,-2,4,3),(.45,34,5,12,27,10,19),
              (.55,32,7,13,25,9,17),(.76,-6,1,3,-12,1,-5),(1,0,-3,0,0,0,0)],
    'Cleave':[(0,0,-3,0,0,0,0),(.17,-24,-7,-5,-9,22,-7),
              (.31,4,-2,1,10,30,1),(.48,23,6,9,24,4,16),
              (.61,28,8,11,13,-13,15),(.79,13,4,5,3,-5,7),(1,0,-3,0,0,0,0)],
    'Rise':[(0,0,-3,0,0,0,0),(.19,-28,-9,-3,-12,-12,-11),
            (.32,-4,-4,4,6,-8,2),(.46,26,4,10,24,9,13),
            (.6,34,7,5,11,28,16),(.8,12,2,1,0,11,3),(1,0,-3,0,0,0,0)],
    'Bash':[(0,0,-3,0,0,0,0),(.14,12,-6,-5,10,2,11),
            (.35,-31,6,10,-16,-3,-24),(.48,-33,8,9,-13,1,-18),
            (.7,-14,2,2,-2,0,-5),(1,0,-3,0,0,0,0)]
}
assert steps.keys()==balance.keys()

def strike_foot(clip,t,s):
    cm,start,end,plant,gather=steps[clip]
    moved=between(t,start,end)
    if s>0:
        # The lead foot lands just before contact and remains under the knee.
        travel=between(t,start-.08,plant)
        arc=hump(t,start-.08,(start+plant)*.5-.02,plant)
        lift=(6+cm*.115)*arc
        angle=(12-23*travel)*arc
        toe=10-8*arc
    else:
        # Leave the rear toe down through push-off, roll the heel up and
        # bring the trailing leg under the body in the recovery.
        travel=between(t,start+gather*.75,end+gather)
        arc=hump(t,start+.05,start+.29,end+.2)
        lift=(7+cm*.14)*arc
        angle=(22+cm*.22)*arc
        toe=-23+17*arc
    return V((s*(16+3*arc),-s*18+cm*(moved-travel),9+lift)),angle,toe

cuts = {
    # Right shoulder to opposite hip, followed by the reverse sweep.
    'Slash': [
        (0,  -31,-11,91, 23,-9, -16,8,2,4),
        (.22,-54,  1,124,-29,-99,-61,4,-9,10),
        (.32,-62,-26,132,-14,-78,-34,11,-4,10),
        (.46, -9,-78,119,  2,  6, 37,22, 7,14),
        (.63, 32,-37,105, 18,108, 73,23,12,13),
        (.76, 25,-31, 99, 32, 96, 55,14, 8, 9),
        (1,  -31,-11, 91, 23, -9,-16, 8, 2, 4)],
    'Backhand': [
        (0,  -31,-11,91, 23,-9,-16,8,2,4),
        (.23, 19,-35,115,-9,104,58,14,7,9),
        (.32, 29,-51,113, 1, 79,66,15,7,11),
        (.46, -5,-74,121, 1,  0,21,16,-4,12),
        (.62,-65,-29,133,-8,-95,-46,10,-12,8),
        (.78,-54,-11,113, 4,-84,-42,7,-4,6),
        (1,  -31,-11,91, 23,-9,-16,8,2,4)],
    'Thrust': [
        (0,  -31,-11,91,23,-9,-16,8,2,4),
        (.22,-29, -7,109,-4,11,-39,8,-4,10),
        (.31,-24,-20,113,-3, 9,-22,13,-4,12),
        (.46, -9,-100,119,-1, 6, 54,32, 1,18),
        (.56, -8,-97,118, 0, 6, 55,34, 2,19),
        (.77,-23,-39,112, 6, 8,  3,16, 2, 8),
        (1,  -31,-11,91,23,-9,-16,8,2,4)],
    'Cleave': [
        (0,  -31,-11,91, 23,-9,-16,8,2,4),
        (.21,-41, -7,172,-118,-8,-41,-13,-9,5),
        (.32,-20,-36,182,-84, 0, -6,-3,-5, 5),
        (.46, -9,-80,124, -1, 7, 27,23, 2,13),
        (.62, -6,-52, 82, 47, 9, 46,42, 7,24),
        (.72,-10,-45, 78, 43, 8, 36,34, 3,18),
        (1,  -31,-11,91, 23,-9,-16,8,2,4)],
    'Rise': [
        (0,  -31,-11,91,23,-9,-16,8,2,4),
        (.2, -37,-11,73,43,-35,-49,24, -9,24),
        (.3, -28,-28,72,37, -8,-28,28,-10,22),
        (.46,-10,-78,112, 1,  7,27,17, -3,10),
        (.63,  7,-47,171,-79,19,61,-10, 7, 4),
        (.76, -6,-45,159,-59,13,35,-5, 5, 5),
        (1,  -31,-11,91,23,-9,-16,8,2,4)],
    # Coil, pitch and follow through. The weapon stays outboard of the throwing hand.
    'Spark': [
        (0,  -31,-11,91,23,-9,-16,8,2,4),
        (.21,-42,  0,149, 27,-100,-50,0,-12,9),
        (.29,-41,-15,163, 16,-112,-38,3,-10,10),
        (.46, -9,-86,140, 16,-57,  37,23,7,12),
        (.60, 16,-62,113, 27,-18,  58,27,12,15),
        (.74,  8,-44, 99, 39,-14,  43,19, 8,12),
        (1,  -31,-11,91,23,-9,-16,8,2,4)]
}

def keyframe(rows,t):
    # Nonuniform cubic Hermite interpolation keeps velocity continuous at each key.
    i=next((k for k in range(len(rows)-1) if t<=rows[k+1][0]),len(rows)-2)
    a,b,c,d=rows[max(0,i-1)],rows[i],rows[i+1],rows[min(i+2,len(rows)-1)]
    dt=c[0]-b[0]
    f=(t-b[0])/dt
    def axis(k):
        left=(c[k]-a[k])*dt/(c[0]-a[0]) if i else 0
        right=(d[k]-b[k])*dt/(d[0]-b[0]) if i+2<len(rows) else 0
        return b[k]+(c[k]-b[k])*smooth(f)+f*(1-f)*((1-f)*left-f*right)
    return [axis(k) for k in range(1,len(b))]

def weapon_arm(put,pivot,t,keys,clip):
    x,y,z,pitch,yaw=keys[:5]
    if clip in steps:
        # A supple wrist lags behind the hand, straightens on contact and
        # catches the weight of the weapon just past the arc.
        delay=hump(t,.17,.35,.46)
        rebound=hump(t,.49,.59,.7)-.45*hump(t,.67,.735,.84)
        if clip in ('Slash','Backhand'):
            side=1 if clip=='Slash' else -1
            yaw+=side*(-13*delay+10*rebound)
            pitch+=4*rebound
        if clip in ('Cleave','Rise'):
            pitch+=(-12*delay+7*rebound) if clip=='Cleave' else (3*delay-7*rebound)
        if clip=='Thrust':
            y-=3*hump(t,.32,.49,.59)
            y+=5*hump(t,.56,.67,.79)
    shoulder=pivot('arm_r')
    reach=V((x,y,z))-shoulder
    length=min(reach.length,57.95)
    axis=reach.normalized()
    pole=V((-.85,.48,-.77))
    elbow=(pole-axis*pole.dot(axis)).normalized()
    upper=V((-3,0,-30))
    lower=V((0,0,-28))
    split=(upper.length_squared-lower.length_squared+length**2)/(2*length)
    arm=split*axis+sqrt(max(0,upper.length_squared-split**2))*elbow
    put('arm_r',upper.rotation_difference(arm).to_matrix())
    ref=V((0,-1,-.38)) if clip in steps else lower
    fore=(ref.rotation_difference(axis*length-arm)@lower.rotation_difference(ref)).to_matrix()
    put('fore_r',fore)
    put('hand_r',fore@rot(-4*sin(t*pi),0,0))
    put('blade',rot(pitch,0,yaw))

def blend_poses(a,b,f):
    # Interpolate local rotation so limb lengths and the grip are preserved.
    out={}
    for name,(parent,origin) in parts.items():
        def local(p):
            return p[parent][1].transposed()@p[name][1] if parent else p[name][1]
        rotation=local(a).to_quaternion().slerp(local(b).to_quaternion(),f).to_matrix()
        if parent:
            loc,rotmat=out[parent]
            pos=loc+rotmat@(origin-parts[parent][1])
            rotation=rotmat@rotation
        else:pos=origin
        if name=='hips':pos=a[name][0].lerp(b[name][0],f)
        out[name]=(pos,rotation)
    return out
