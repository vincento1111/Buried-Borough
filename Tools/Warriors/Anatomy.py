"""Clothed anatomy in the Company rig's centimetre bind space. +X is the left side."""
from math import exp

def shade(name,hexcode,finish):
    c=dye(name,hexcode)
    tiles[c]=finish
    return c
wheat=shade('Oat','BCAC8B',7)
hazel=shade('Hazel','395A49',11)
sclera=shade('Pearl','DCCDB5',11)
rose=shade('Rouge','984F3F',11)
coal=shade('Kohl','1F171A',11)
chestnut=shade('Walnut','543023',8)
locks=shade('Cedar','733924',8)
cotton=shade('Charcoal','34333B',7)
skin2=shade('Clay','B67650',11)

def swell(x,centre,width):
    return exp(-((x-centre)/width)**2)

def section(col,joint,keys,sculpt=None,slices=32,steps=3):
    """Continuous cross-sections with moving centres and asymmetric landmarks."""
    zrr=[V(r[:3]) for r in keys]
    xy=[V(r[3:]) if len(r)>3 else V((0,0)) for r in keys]
    grid=[]
    for i in range((len(keys)-1)*steps+1):
        t=i/steps; z,rx,ry=spline(zrr,t); cx,cy=spline(xy,t)
        row=[]
        for j in range(slices):
            a=tau*j/slices; u=sin(a); v=-cos(a)
            p=V((cx+rx*u,cy+ry*v,z))
            if sculpt:sculpt(p,u,v,a)
            row.append(p)
        grid.append(row)
    rings(col,joint,grid)

def bust(k,col):
    # The clavicles top a wider rib cage. The obliques meet the iliac crest at the belt.
    def back(p,u,v,a):
        x,y,z=p; w=abs(x)
        p.x*=[1.04,.92,1.055,.94,.98,.955][k]
        p.x+=u*(1.65*swell(z,129,9)*abs(u)**3+.77*swell(z,109,4))
        if v<0:
            pec=swell(w,8.5,7.7)*swell(z,135-.11*w,5.9)
            midline=swell(x,0,1.35)*swell(z,128,15)
            p.y+=v*(2.5*pec-.62*midline+.63*swell(z,144-.20*w,1.2))
            if k==2:
                p.y-=.53*swell(w,4,3.8)*sum(swell(z,h+.16*w,2.38) for h in (121,114,107))
        else:
            p.y+=v*(1.49*swell(w,8.7,5.4)*swell(z,135,9)-.98*swell(x,0,1.7)
                +.93*swell(w,4,3)*swell(z,116,9))
        if k!=2:
            folds=swell(z,109,8)+.3*swell(z,129,17)
            p.y+=v*folds*(.65*sin(1.7*z+4*cos(a))+.46*cos(9*a+.31*z))
            p.x+=u*folds*.52*sin(1.26*z+5*sin(a))
            p.z+=swell(z,114,11)*sin(2*a+.19*z)*.6
    section(col,torso,[(87,14,9),(94,17.4,11.8),(99,17.1,10.8),(105,15.2,10.2),
        (111,14.4,9.7),(120,16,10.5),(129,17.8,11.6),(136,19.5,11.8),
        (141,20.8,10.7),(144,20.7,9.4),(146.5,16.9,8.2),(149,11.2,7.1),
        (152,7.2,6.6)],back,48)
    if k in (2,5):
        tone=skin if k==2 else skin2
        section(tone,lambda p:mix(C,H,(p.z-147)/10),[(145,10,7),(149,6.8,6),(154,5.65,5.6),
            (158,5.45,5.39),(162,6.2,6.2)],slices=28)
        for s in (-1,1):
            path(tone,C,[(.9*s,-6.8,148),(3.1*s,-5.1,151),(5.65*s,-1.7,156)],(.34,.72,.51))

def foundation(k):
    # High, fitted seat and trousers with one continuous surface from ankle to hip.
    trouser=[mail,black,hide,violet,cotton,cotton][k]
    section(trouser,P,[(81.8,10,6),(84.6,15,9.55,0,1),(90,17.4,12.4,0,1.1),
        (96,17.7,11.1),(102,15,10.1)],slices=36)
    for s,a in [(1,'l'),(-1,'r')]:
        thigh='thigh_'+a; shin='shin_'+a; foot='foot_'+a
        x=10*s
        def weight(p):
            if p.z>82:return mix(thigh,P,(p.z-82)/16)
            return mix(shin,thigh,(p.z-44.5)/12)
        def leg(p,u,v,angle):
            z=p.z
            front=max(0,-v); outer=max(0,u*s)
            # Lateral quadriceps insert higher than the inner teardrop.
            p.x+=u*(1.1*outer*swell(z,70,9)+.88*(1-outer)*swell(z,56,4.6))
            p.y+=v*(1.38*front*swell(z,69,11)+.85*front*swell(z,50,3.6))
            f=swell(z,54,6)+.5*swell(z,77,8)
            if k==4:
                # Extra material folds under the thigh strap and stacks up
                # above the knee where the boot arrests the hanging cloth.
                r=.37+.63*swell(z,58,4)+.44*swell(z,66,2.4)
                r+=.44*sin(z*1.41+1.87*u*s+v)*swell(z,59,5.6)
                r+=.28*sin(z*1.8-2.7*v)*swell(z,73,4.1)
                p.x+=u*r*min(1,max(0,(abs(p.x)-.3)/4))
                p.y+=v*r
            p.z+=f*.64*sin(3*angle+z*.37)
            p.x+=u*f*.39*cos(2*angle+z*1.72)
            p.y+=v*f*.5*cos(3*angle+z*1.72)
        section(trouser,weight,[(27,3.8,4.0,x,0),(34,4.9,5.1,x,.6),(40,5.38,5.24,x,.7),
            (44,5.5,5.55,x,.2),(48,5.84,5.61,x,-.4),(52,5.9,5.97,x,-.4),
            (56,6.25,6.81,x,-.6),(63,7.1,7.82,x,-.55),(74,8.17,8.83,x,.05),
            (83,8.78,10.4,x,.81),(90,8.51,10.8,x-s,1),(95,7.12,8.25,x-s,0)],leg,
            slices=40 if k==4 else 32,steps=6 if k==4 else 3)
        # A fitted boot last. Broad ball, narrow instep, heel below the ankle.
        def shoe(p,u,v,ang):
            p.x+=s*.62*v
            p.x+=u*(.61*swell(v,-.55,.46)-.54*swell(v,.46,.32))
            if p.z>4:p.z+=.52*v
        section(black,foot,[(.1,5.15,13.43,x,-6.3),(1.2,5.67,14,x,-6.45),
            (2.9,5.8,14,x,-6.45),(3.5,5.6,13.9,x,-6.45)],shoe,28,2)
        section(hide,foot,[(2.9,5.65,13.87,x,-6.4),(5.7,5.5,13.3,x,-6.1),
            (8.4,5.15,10.8,x,-4.1),(11,4.75,7.52,x,-1.5),(15,4.48,5.57,x,0)],shoe)
        if k in (0,1,3):
            section([steel,leather,hide,brass][k],foot,[(3,5.41,6.5,x-s*.3,-14),(5,5.36,6.5,x-s*.3,-14),
                (7,4.79,5.48,x-s*.3,-13.7),(8.2,3.18,3.13,x,-12.1)],slices=24)
        def calf(p,u,v,angle):
            z=p.z
            p.y+=max(0,v)*swell(z,34-u*s,6)*1.13
            p.x+=u*.76*swell(z,33+u*s,5)
            p.y-=swell(u,-.19*s,.25)*max(-v,0)*.62
            fold=swell(z,17,5)
            p.y+=v*fold*.55*sin(1.77*z+2*u)
            p.x+=u*fold*.47*sin(1.65*z+3*v)
        section(leather if k in (1,2,4,5) else hide,shin,
            [(9,4.66,5.75,x,0),(14,4.43,5.98,x,0),(18,4,4.89,x,.3),
             (24,4.71,5.5,x,.52),(33,5.99,6.45,x,.92),(39,6.67,7.37,x,.56),
             (43.8,6.51,6.82,x,.42)],calf)
        for z,r in [(15,4.92),(39.5,7.04),(43,7.03)]:
            band(hide if k!=0 else brass,shin,z,r,r+.99,2.25 if z!=43 else 3.2,x,.48)
        # Sewn-in knee protector, contoured over the patella in place of a ball joint.
        metal=[steel,iron,leather,gold,hide,leather][k]
        if k not in (4,5):
            plate(metal,weight,[(x-5.8,-4.51,53),(x,-8.02,56),(x+5.8,-4.51,53),
                (x+5.27,-4.8,47),(x,-7.72,43.8),(x-5.27,-4.8,47)],(0,-3.4,0),brass if k in (0,2,3) else hide,.36)
        if k in (0,1,3):
            plate(metal,shin,[(x-5.7,-3.8,40),(x,-7.2,42),(x+5.7,-3.8,40),
                (x+3.46,-3.73,20),(x,-6.8,13),(x-3.46,-3.73,20)],(0,-4,0),brass,.39)
            line(gold,shin,(x,-9.6,37),(x,-7.37,16),(.56,.19))
        else:
            for i in range(7):
                z=18.3+2.9*i
                for d in (-1,1):
                    line(stitch,shin,(x+d*1.96,-5.7-i*.2,z),(x-d*1.96,-6-i*.2,z+2.31),.186,5)
        if k==0:
            for i in range(3):
                z=60+i*7
                loft(iron if i%2==0 else steel,thigh,[(z,8.6,10.4),(z+3,8.8,10.56),(z+10,9.37,10.24)],12,x)
                band(brass,thigh,z+1,8.86,10.7,.87,x)
        if k==2:
            for i in range(17):
                t=tau*i/17
                path(fur,shin,[(x+5*cos(t),1+6*sin(t),43),(x+7*cos(t),1+8*sin(t),41),
                    (x+8.2*cos(t),1+9*sin(t),34+i%4)],(1.4,2.3,.14),6)
        if k==1:
            band(hide,thigh,70,9.51,10.64,2.8,x,-.4)
            ball(brass,thigh,(x+9.47*s,-.6,70),.8)
    if k<4:coats(k,[blue,velvet,green,violet][k])

exec((src/'Hands.py').read_text(encoding='utf-8-sig'))
exec((src/'Roadcoat.py').read_text(encoding='utf-8-sig'))

def athletic_fit(tailored=False):
    # Expand *around* the long bones. Apply the same field to fitted panels,
    # seams and fasteners so a little muscle does not clip the clothing.
    for i,group in enumerate(weights):
        joint=max(group,key=group.get)
        x,y,z=vertices[i]
        side=1 if x>0 else -1
        if tailored and joint.startswith(('fore_','arm_','collar_')) and 83<z<151:
            # Add volume about the long bones rather than moving their ends.
            # Keep the inner sleeve clear of the ribs and the grip unchanged.
            centre=25-3*min(1,max(0,(z-111)/30))
            u=side*x-centre
            width=(.114+.105*swell(z,122,10)+.116*swell(z,100,10)+.068*swell(z,111,4))
            width*=ease((z-83)/7)*ease((151-z)/14)
            inner=1-.71*ease(-u/4)*ease((z-113)/12)
            x+=side*(u*width*inner+.52*swell(z,127,11))
            y*=1+width+.063*swell(z,124,11)+.038*swell(z,101,9)
        elif joint.startswith(('fore_','arm_','collar_')) and 85<z<149:
            cx=side*(25-3*min(1,max(0,(z-111)/30)))
            upper=swell(z,124,10)
            shoulder=swell(z,137,6.6)
            fore=swell(z,101,8)
            strength=.106*upper+.068*shoulder+.094*fore+.029*swell(z,111,12)
            x+=(x-cx)*strength
            y*=1+strength+.038*upper+.017*fore
        elif joint.startswith(('thigh_','shin_')) and 14<z<91:
            cx=10*side
            inner=min(1.,max(0.,(abs(x)-.85)/4.))
            strength=.082*swell(z,68,13)+.074*swell(z,34,8)+.012*swell(z,48,21)
            if tailored:
                strength=(.093+.044*swell(z,68,10)+.097*swell(z,31,9))*ease((z-14)/6)*ease((91-z)/14)
                inner=ease((abs(x)-.85)/5.)
            x+=(x-cx)*strength*inner
            y*=1+strength
        else:continue
        vertices[i]=(x,y,z)

def limbs(k,road=False,skinform=None):
    hand_targets.clear()
    for s,a in [(1,'l'),(-1,'r')]:
        upper='arm_'+a; fore='fore_'+a; hand='hand_'+a
        core=[mail,velvet,skin,teal,padded,skin2][k]
        x=25*s
        # The back of the elbow travels around the joint. The inside has a
        # shorter blend and a crease to keep volume when the arm folds up.
        def flex(p):
            if p.z<91:return mix(hand,fore,(p.z-81)/5)
            if p.z>134:
                return mix(upper,'collar_'+a,.42*swell(p.z,146,7)*min(1,max(0,(25-abs(p.x))/9)))
            radius=5.1+min(2.4,max(-2.,p.y*.45))
            return mix(fore,upper,.5+(p.z-111)/(2*radius))
        size=[1.,.905,1.04,.93,.97,.965][k]
        def profile(p,u,v,theta):
            z=p.z
            front=max(-v,0);back=max(v,0);side=u*s
            # Deltoid wrapping the humerus, and the two heads above the elbow.
            deltoid=swell(z,138+side*2-2*v,6.83)
            biceps=swell(z,123-2*side,6.92)*front**2
            triceps=swell(z,126-3*side,7.56)*back**2
            p.x+=u*(.85*deltoid+.39*swell(z,118-3*side,4.4)+.48*swell(z,111,1.79))
            p.y+=v*(.69*deltoid+1.41*biceps+1.06*triceps+.7*back*swell(z,110.5,1.76))
            p.y+=front*(.57*swell(z,111+.8*side,1.25)-.25*swell(z,114,2))
            # The long extensor mass crosses the forearm diagonally toward the thumb.
            p.x+=u*(.49*swell(z,102-3.1*side,4.8)+.33*swell(z,85.6+.7*side,1))
            p.y+=v*(.75*swell(z,102+3*side,5)*back+.49*swell(z,102-3*side,5)*front)
            if k not in (2,5):
                f=swell(z,114.2,5.25)*(.17+.16*front)
                p.x+=u*f*cos(3*theta+z*2.03)
                p.y+=v*f*sin(2*theta+z*2.03)
                p.z+=f*sin(2*theta+.7*z)
        stations=[(81.7,2.38,3.04,25,0),(85,2.43,3.09,25,0),(90,2.73,3.35,25,0),
            (97,3.51,4.09,25,-.11),(103,3.84,4.36,25,-.25),(107,3.87,4.4,25,.03),
            (111,3.62,3.95,25,.45),(114,3.83,4.19,24.83,.43),(120,4.43,4.86,24.37,.15),
            (126,4.78,5.31,23.91,-.12),(131,4.93,5.48,23.26,.05),
            (137,5.62,6.27,22.58,.22),(141,5.94,6.58,21.18,.15),(144,5.7,6.13,20.49,0),
            (146.6,4.84,5.04,19.1,0),(148,2.81,3.21,17.92,0),(148.3,1.12,1.92,17,0)]
        if k not in (2,5) or road:
            section(core,flex,[(z,rx*size,ry*size,c*s,y) for z,rx,ry,c,y in stations],profile,
                    40 if k==4 else 32,5 if k==4 else 3)
        # Cut every arm piece from the same rings as the skin, including the
        # applied edges. Inner arm rises to clear the ribs. Outer point dips.
        def surface(z,t,allowance,style):
            j=next((i for i in range(len(stations)-1) if z<stations[i+1][0]),len(stations)-2)
            blend=min(1.,max(0.,(z-stations[j][0])/(stations[j+1][0]-stations[j][0])))
            _,rx,ry,cx,cy=[a+(b-a)*blend for a,b in zip(stations[j],stations[j+1])]
            u,v=sin(t),-cos(t)
            if style=='armband' and skinform is not None:
                # The exposed arm has its own anatomy and an outward offset
                # below the biceps. Measure each edge directly on that skin.
                ray=V((u,v,0))
                hit,_,_,distance=skinform.ray_cast(V((cx*s,cy,z)),ray,10.)
                assert hit is not None and 1.<distance<9.
                return hit+ray*allowance
            p=V(((cx*s)+rx*size*u,cy+ry*size*v,z))
            profile(p,u,v,t)
            if style=='sleeve':allowance+=.14*sin(z*1.52+v*2+u*s)+.18*cos(t*5+z*.48)
            if style=='guard':allowance+=.21*swell(u*s,.98,.17)
            return p+V((u*allowance,v*allowance,0))
        def wrap(col,joint,low,high,ease,tilt,style=''):
            def at(t,u):
                h=low+(high-low)*u
                h+=tilt*(.22*cos(2*t)-s*sin(t))*(1-u*.72)
                return surface(h,t,ease-.17*(abs(2*u-1)**6),style)
            length=max(4,round((high-low)*1.58))
            rr=[[at(i*tau/32,j/length) for i in range(32)] for j in range(length+1)]
            rings(col,joint,rr)
            return at
        if k in (0,1,3):
            # Overlapping shoulder lames, scalloped at the biceps.
            metals=[iron,steel,steel] if k==0 else [mail,hide,mail] if k==1 else [violet,teal,gold]
            count=1 if k==1 and s<0 else 3
            for i in range(count):
                lo=[125.2,131.6,137.4][i]
                hi=[134,140,148.58][i]
                rim=wrap(metals[i],flex,lo,hi,.57+.34*i,1.57+i*.56)
                original_path(gold if k!=1 else brass,flex,[rim(q*tau/32,.039) for q in range(33)],.22,7)
                for angle in (-.68, .68):
                    ball(brass,flex,rim(s*pi*.5+angle,.26),.31,7)
        if k==2:
            for i in range(2):
                rim=wrap(green,upper,117+i*4,119.54+i*4,.48,.47,'armband')
                original_path(leather,upper,[rim(q*tau/32,.1) for q in range(33)],.125,6)
                ball(brass,upper,rim(s*1.35,.54),.43,8)
        if k==4:
            fitting('Sleeves and mail',sleeve,s,flex,surface)
            fitting('Shoulder armour',shoulder,s,flex,surface)
        if k==5:
            if road:
                wrap(linen,upper,119,132,.51,1.11,'sleeve')
            if road:
                coat_edge=wrap(petrol,flex,129,148.4,.93,1.61,'sleeve')
                original_path(ochre,upper,[coat_edge(i*tau/32,.023) for i in range(33)],.31,7)
            else:
                wrap(wheat,flex,125,148.38,.73,.85,'sleeve')
            lo=118.28 if road else 124.62
            for i in range(3):
                wrap(wheat if i%2 else flax,upper,lo+i*1.71,lo+i*1.71+2.01,.92+i*.079,.73,'sleeve')
        # A fitted vambrace. A single tapered panel follows the tendon line.
        # Edges, rivets and seams use its surface instead of floating straight rods.
        if k!=5 or road:
            shade=[iron,leather,hide,violet,hide,leather][k]
            accent=gold if k in (0,3) else rust
            joint=lambda p:mix(hand,fore,(p.z-81)/5)
            top=101.41 if road else 105.3
            offset=.75 if k==2 else .82 if k==4 else .5
            cuff=wrap(shade,joint,82.69,top,offset,1.21,'guard')
            if k==4 or road:cuff_tools(s,joint,cuff)
            for pos in (.04,.94):
                original_path(accent,joint,[cuff(i*tau/32,pos) for i in range(33)],.185,7)
            for theta in (.68,2.32):
                def stitch_pt(t):
                    return cuff(s*(theta+.33*t),t)
                original_path(hide if k!=4 else leather,joint,[stitch_pt(i/20) for i in range(1,20)],.127,6)
                for t in (.11,.87):ball(brass,joint,stitch_pt(t),.262,7)
                for i in range(2,18,2):
                    t=i/20
                    original_path(stitch,joint,[stitch_pt(t),stitch_pt(t+.039)],.074,5)
            if road:
                for i in range(5):
                    original_path(umber,joint,[cuff(tau*q/36,.16+i*.166-.05*cos(tau*q/36)) for q in range(37)],.19,7)
        else:
            # The ungloved Wayfarer uses the base figure's sculpted forearm.
            band(hide,fore,85,2.69,3.49,5.1,x)
            for i in (-1,1):band(rust,fore,85+i*2.05,2.79,3.59,.52,x)
            continue
        if k==4:fitting('Lined gloves',glove,s,hand,True)
        else:glove(s,hand)

def face(beard):
    tone=tan if beard else skin2
    hair=umber if beard else chestnut
    def bones(p,u,v,a):
        x,y,z=p; w=abs(x)
        if v<0:
            socket=swell(w,3.16,1.86)*swell(z,165.1,.94)
            brow=swell(w,3.36,2.52)*swell(z,166.5+.09*w,.79)
            cheek=swell(w,4.59,2.16)*swell(z,163.48,1.33)
            mouth=swell(x,0,3.16)*swell(z,160.31,1.11)
            chin=swell(x,0,2.27)*swell(z,157.9,1.11)
            p.y+=v*(.65*cheek+.56*brow-.56*socket+.41*mouth+.45*chin+.33*sin(pi*u)**2)
    section(tone,H,[(156.3,1.55,1.91,0,-6.1),(157.32,3.6,4.58,0,-3.76),
        (158.9,5.25,6.17,0,-2.53),(160.4,6.31,7.53,0,-1.34),
        (162,6.81,8.52,0,-.55),(164,7.18,9.43,0,.35),
        (166,7.3,9.47,0,.24),(169,7.48,9.66,0,.48),
        (172,7.27,9.11,0,.86),(175,6.61,7.96,0,1.1),(177.5,4.64,5.45,0,1.3),
        (178.8,1.2,1.9,0,1.7)],bones,58)
    section(tone,H,[(161.78,.53,.73,0,-9.6),(162.37,1.22,1.51,0,-10.02),
        (162.97,.91,1.52,0,-9.96),(164.24,.75,1,0,-9.47),
        (166,.77,.65,0,-9.01),(166.95,1.14,.42,0,-9.12)],slices=20,steps=2)
    for s in (-1,1):
        ball(tone,H,(s*1.01,-9.58,162.33),(.79,.82,.59))
        ball(shadow,H,(s*.92,-10.11,162.02),(.4,.26,.21))
        ball(tone,H,(s*7.28,-.48,164.2),(1.05,1.61,2.94))
        ball(rose,H,(s*7.88,-1.11,164.37),(.41,.89,1.82))
        path(tone,H,[(s*7.91,-1.19,162.72),(s*8.14,-1.55,165.31),
            (s*7.81,-.32,166.58),(s*7.83,.35,165.77)],(.18,.29,.26,.12))
        # Shaped lids over a shallow sclera, iris and small reflected highlight.
        upper=[]; lower=[]; points=[]; ff=[]
        for i in range(13):
            u=i/12; x=s*(1.71+2.99*u)
            y=-9.16+1.6*u*u+.20*u
            z=165.02+.18*u
            hi=z+.51*(sin(pi*u)**.8); lo=z-.38*(sin(pi*u)**.82)
            upper.append((x,y-.054,hi)); lower.append((x,y,lo))
            points.extend([(x,y,hi),(x,y,lo)])
            if i:ff.append((2*i-2,2*i,2*i+1,2*i-1))
        geom(sclera,H,points,ff)
        original_path(coal,H,upper,.095,6)
        original_path(rose,H,lower,.084,6)
        ball(hazel,H,(s*3.08,-8.87,165.13),(.52,.23,.51))
        ball(coal,H,(s*3.08,-9.03,165.15),(.284,.146,.36))
        ball(sclera,H,(s*3.08-.117,-9.15,165.28),.081,6)
        path(hair,H,[(s*1.06,-9.55,166.42),(s*2.87,-9.24,166.71),
            (s*4.25,-8.43,166.96),(s*5.7,-6.95,166.4)],(.23,.41,.35,.064))
        path(rose,H,[(0,-9.41,160.16),(s*.9,-9.37,160.28),(s*2.2,-8.83,160.1),
            (s*2.82,-8.33,159.98)],(.17,.21,.17,.036))
        path(shadow,H,[(0,-9.47,159.98),(s*1.37,-9.28,159.93),(s*2.81,-8.45,159.97)],(.096,.109,.04))
        if beard:
            path(hair,H,[(s*6.86,-3.3,166),(s*6.11,-5.24,161),(s*4.84,-6.12,158.6),
                (s*2.14,-7.75,156.1),(0,-7.86,155.48)],(.83,1,1.71,2.12,1.88))
            path(hair,H,[(0,-9.32,161.03),(s*1.8,-9.1,160.94),(s*3.13,-8.38,160.01),
                (s*4.5,-7.34,158.47)],(.23,.51,.5,.38))
            for i in range(4):
                path(grey if i==1 else hair,H,[(s*(4.4+i*.44),-6.2,160.7+i),
                    (s*(4.2+i*.42),-7,158.32+i),(s*(2.5+i*.44),-8.8,155.1+i)],(.21,.32,.11))
    path(rose,H,[(-2.27,-8.71,159.8),(0,-9.21,159.56),(2.27,-8.71,159.8)],(.12,.34,.12))
    if beard:ball(hair,H,(0,-7.61,156.51),(3.8,2.12,2.83))
    # Hairline sweeps high at the temples and drops behind the ears.
    section(hair,H,[(168.7,7.49,9.5,0,.76),(171.74,7.96,10.22,0,.68),
        (175.13,7.31,9.15,0,1.19),(178.2,5.33,6.55,0,1.12),(179.7,1.8,2.64,0,1.5)],slices=36)
    for i in range(29):
        a=-1.98+3.96*i/28
        x,y=sin(a)*7.42,cos(a)*9.1
        path(grey if beard and i%7==0 else hair,H,[(x*.77,y*.91,174),
            (x,y+1.26,168.2),(x*1.02,y*1.1+1.8,162+2*sin(4*a)),
            (x*.91+.5,y*1.24+2.2,154.6+4*abs(sin(a))+2.6*sin(i*7.2))],(1.2,1.55,1.34,.08),7)
    if not beard:
        for i in range(16):
            x=(i-7.5)*.81
            path(locks if i%4==0 else hair,H,[(x,-7.87+.081*x*x,169.81+1.24*cos(i*.75)),
                (x*.94+1.24,-7.1+.05*x*x,174),(x*.81+1.04,-.5,179.75-.1*x*x),
                (x*.66,6.61,178-.08*x*x),(x*.29,11,173)],(.16,1.35,1.29,1.37,.62),8)
        ball(hair,H,(0,10.27,174.59),(4.1,3.77,3.9))
        band(leather,H,172,3.09,2.85,1.91,0,11.38)

def wayfarer(covered=True):
    bust(5,wheat)
    if covered:face(False)
    # Linen work shirt, folded placket, asymmetrical harness and belt pouch.
    loft(wheat,torso,[(87,18.3,13.43),(90,18.9,13.64),(96,16.75,12.12),(99,16.64,11.8),
        (103,16.3,11.65),(106,16.05,10.86)],18,fold=.036)
    band(hide,P,98.8,18.57,13.7,6.53,n=18)
    for z in (96.35,101.4):band(leather,P,z,18.89,13.91,1.24,n=18)
    for i in range(19):
        t=tau*i/19
        ball(brass,P,(18.85*sin(t),13.8*cos(t),98.51),.52,7)
    ring(brass,P,(0,-14.37,98.8),(1,0,0),(0,0,1),3.57,.71)
    line(gold,P,(0,-15,98.9),(3.32,-15,98.9),.43)
    for s in [-1,1]:
        plate(flax,C,[(s*1.24,-11,143),(s*6.53,-6.42,151),(s*10.56,-8.4,147.2),
            (s*6.04,-13.7,138.3)],(0,-1.28,0),stitch,.23)
        path(rust,torso,[(s*2.5,-10.95,144),(s*1.4,-12.87,138),
            (s*.89,-13.87,134),(s*.55,-12.18,128)],.26)
    for z in [130,133,136,139]:ball(brass,C,(0,-13.9+.08*abs(z-134),z),.52,7)
    for d in [-1,1]:
        strap(leather,torso,[(13,d*6,147),(10,d*13.97,138),(1,d*14.36,125),
            (-10,d*11.01,111),(-16,d*6.51,101)],4.86,stitch)
    loft(leather,P,[(82,5.7,2.93),(85,7.3,4.13),(96,7.3,4.73),(99,6.7,4.1)],12,-13,10.67)
    loft(rust,P,[(89,7.83,5.26),(97,7.88,5.18),(99,6.7,4.5)],12,-13,10.87)
    ball(brass,P,(-13,16.01,90),1)
    duelgear()

def contour(name,player):
    # Keep prop sockets and modular pivots coincident with their gameplay bones.
    for i,(p,w) in enumerate(zip(vertices,weights)):
        x,y,z=p
        if player:
            j=max(w,key=w.get)
            if j in ('shield','axe','sword','bow','hammer','blade','nock_a','nock_b'):continue
            if j==H and name not in ('Duelist','Wayfarer'):
                x*=.90; y*=.93; z=153+(z-153)*.901
            elif j==H and name=='Wayfarer':
                x*=1.067; y*=1.033; z-=.84
            elif j in (P,'spine',C,'drape'):
                x*=.973
            elif j.startswith(('arm_','fore_')):
                x*=1-.045*min(1,max(0,(z-90)/34))
        else:
            part=name[4:]
            if part.endswith('Mask'):
                x*=.87; y*=.84; z*=.86
            if part in ('Coat','Cuirass'):
                y*=.91-.17*swell(z,-13,9.1); x*=.87-.09*swell(z,-13,11)
            if part=='Belt':x*=.86; y*=.87
            if part=='Thigh':
                x*=.86+.075*swell(z,3,11)-.08*swell(z,-11,6)
                y*=.81+.07*swell(z,5,10)
            if part=='Boot':
                x*=.79+.1*swell(z,4,8); y*=.76+.11*swell(z,6,9)
            if part=='Shoe':y*=.79
            if part in ('Shoulder','Pauldron'):x*=.84;y*=.87;z*=.89
            if part in ('Sleeve','Bracer','Glove'):
                x*=.77+.09*swell(z,3,6);y*=.79+.07*swell(z,5,7)
        vertices[i]=(x,y,z)
