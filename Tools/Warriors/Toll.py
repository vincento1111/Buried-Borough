"""The First Toll. Centimetres. The Warden's bind pose faces -Y, the animal faces +X."""
from pathlib import Path
import sys
src=Path(__file__).parent
exec((src/'Tailor.py').read_text(encoding='utf-8-sig').split('for k,name in enumerate(names+')[0])
dst=src/'Toll'
dst.mkdir(exist_ok=True)
def contour(*_):pass
def sat(x):return min(1,max(0,x))
ink=shade('Lampblack','10111B',12)
shadowfur=shade('Blueblack','222132',8)
midfur=shade('Smoke','37313B',8)
sunfur=shade('Sable','714735',8)
glint=shade('Whiskers','A97349',8)
gilt=shade('Sun','F6BD67',1)
ochre=shade('Oxide','BB7031',1)
jade=shade('Patina','428E83',1)
umber=shade('Burnished','643622',2)
tooth=shade('Ivory','FFE6AE',9)
gum=shade('Palate','602333',13)
petrol=shade('DeepSea','1C3C42',4)
hem=shade('Gulf','28484B',4)
scarf=shade('Vermilion','D72113',13)
fold=shade('Turn','8F1618',13)
main=shade('AmberSkin','C77F53',11)
sun=shade('WarmSkin','DB925E',11)
sable=shade('Facets','372E36',12)
def taper(col,j,pts,width,thin=.5,up=(0,0,1),shine=None):
    """Calligraphic tufts, with the ridge offset towards the source of light."""
    pts=list(map(V,pts)); rr=[];lit=[]; orient=V(up)
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=orient.cross(d)
        if u.length<.05:u=V((1,0,0)).cross(d)
        u.normalize()
        v=d.cross(u)
        orient=v
        r=width[i]
        rr.append([p+u*(x*r)+v*(y*thin*r) for x,y in [(1,0),(.43,.88),(-.21,1),(-.91,.56),(-1,0),(-.18,-.9),(.77,-.55)]])
        lit.append(p+u*(-r*.19)+v*(thin*r))
    rings(col,j,rr)
    if shine:original_path(shine,j,lit,[w*.074 for w in width],5)

def bell(j,base,axis,front,length,r,helmet):
    # Lathed bell and a torn dark seam. One casting pattern, cut down for the shoulder.
    z=V(axis).normalized(); v=z.cross(V(front)).normalized();u=v.cross(z)
    def radius(t):return .54+.21*(1-t)+.25*exp(-13*t)-.46*sat((t-.856)/.15)**2
    def point(a,t,bias=0):
        wobble=.007*cos(5*a+2*t)+.004*sin(12*a-6*t)
        rad=r*(radius(t)+wobble+bias)
        edge=(.032*sin(3*a)+.014*cos(8*a)+.085*swell(a%tau,2.4,.15))*exp(-14*t)
        if not helmet:
            # The cracked shoulder casting follows the deltoid. Leave the
            # scalloped lip at the outside and cut away under the arm.
            side=sin(a)
            rad=r*(.78+.22*exp(-19*t)+.079*sin(t*pi)-.64*sat((t-.665)/.36)**2+wobble+bias)
            return V(base)+z*((t+edge)*length-2.27*side*(1-t))+(u*cos(a)+v*.87*side)*rad
        return V(base)+z*((t+edge)*length)+(u*cos(a)+v*sin(a))*rad
    ts=[0,.014,.028,.055,.09,.13,.2,.26,.36,.48,.62,.75,.83,.88,.92,.956,.978,1.]
    count=56
    rings(ochre,j,[[point(i*tau/count,t) for i in range(count)] for t in ts],False)
    rings(umber,j,[[point(i*tau/count,t,-.054) for i in range(count)] for t in reversed(ts)],False)
    for t,b,g,c in [(0,-.013,.041,gilt),(.093,0,.013,gilt),(.119,0,.008,umber),(.675,0,.011,umber),
                    (.703,0,.017,gilt),(.796,0,.037,gilt),(.843,0,.011,gilt),(.978,-.04,.071,brass)]:
        original_path(c,j,[point(tau*i/count,t,b) for i in range(count+1)],g*r,7)
    for i in range(14):
        a=tau*i/14
        ball(gilt,j,point(a,.742),r*.027,7)
        if i%2==0:
            original_path(gold,j,[point(a+k,.655-h,.005) for k,h in [(-.054,0),(0,.074),(.054,0)]],r*.007,5)
    for start in [0,.91,-1.7,2.93] if helmet else [0,-1.26,1.66,3.04]:
        crack=[(0,0),(.028,.057),(.064,.12),(.04,.185),(.14,.28),(.118,.35),(.21,.424),(.21,.52),
                (.14,.57),(.205,.686),(.182,.78),(.253,.88),(.203,.919)]
        if start!=0:crack=crack[:random.randrange(5,11)]
        for branch in [crack,[(.14,.28),(.02,.31),(-.06,.394),(-.19,.416)]]:
            for off,c,w in [(.026,gilt,.015),(0,ink,.028)]:
                seq=[];rs=[]
                for l,((a,t),(aa,tt)) in enumerate(zip(branch,branch[1:])):
                    for k in range(5):
                        f=k/5
                        seq.append(point(start+off+a+(aa-a)*f,t+(tt-t)*f,.009))
                        rs.append(r*w*(1-.83*(l+f)/(len(branch)-1)))
                original_path(c,j,seq,rs,6)
    for i in range(117 if helmet else 54):
        a=random.uniform(-pi,pi); t=random.uniform(.07,.87); d=random.uniform(.005,.075)
        pts=[point(a,t,.006),point(a+d*.41,t+.009,.009),point(a+d*1.58,t+d,.006)]
        original_path(random.choice([jade,brass,umber,gilt,brass]),j,pts,[r*.002,r*d*.23,r*.001],4)
    if helmet:
        ring(brass,j,V(base)+z*(length-.3),z,v,8.5,2.64,30)
        ring(gold,j,V(base)+z*(length-.3),z,v,10.45,.64,30)
    else:ball(brass,j,V(base)+z*length,(3.4,3.45,1.59))

def hound():
    # Weight a continuous trunk through the brisket, spine and pelvis.
    def back(x):
        return mix('rump','ribs',sat((x+74)/59)) if x<-15 else mix('ribs','neck',sat((x-8)/42))
    keys=[(-104,82,5,8),(-97,84,17,17),(-83,85,23,24),(-69,85,24,24),(-59,87,20,20),
          (-42,88,18,19),(-26,88,23,28),(-10,90,29,37),(6,91,32,40),(20,95,30,35),
          (31,98,27,30),(48,99,23,25),(62,92,18,20),(70,85,10,12)]
    def hidepoint(t,a,out=0):
        x,h,w,r=spline([V(k) for k in keys],t)
        return V((x,(w+out)*cos(a),h+(r+out)*sin(a)))
    rings(midfur,lambda v:back(v.x),[[hidepoint(i/3,j*tau/44) for j in range(44)] for i in range(3*len(keys)-2)])
    for i in range(22):
        for k in range(26):
            t=1.04+i*.46+random.uniform(-.13,.14)
            a=tau*(k+.7*random.random())/26.
            p=hidepoint(t,a,.74)
            n=V((0,cos(a),sin(a)))
            d=V((-1,0,.22 if n.z>.6 else -.54))+n*random.uniform(.32,.68)
            length=random.uniform(10,18)*(1+.61*swell(p.x,12,24))
            tone=random.choice([shadowfur,ink,midfur,shadowfur]) if (int((p.x+p.z*.54)/10)%3 or n.z>.82) else random.choice([sunfur,midfur,sunfur])
            taper(tone,back(p.x),[p-n*2,p+d*length*.28+n*2.7,p+d*length*.76+n*1.6,p+d*length],
                  [2.4,random.uniform(3.2,5.6),2,.09],.55,n,glint if random.random()<.14 else None)
    # Serrated mane above the high withers.
    for i in range(58):
        p=V((random.uniform(-38,49),random.uniform(-21,21),118))
        h=26-abs(p.x)*.31-abs(p.y)*.4
        taper(random.choice([ink,shadowfur,shadowfur,midfur]),back(p.x),
              [p-V((0,0,9)),p+V((-4,p.y*.16,h*.45)),p+V((-13,p.y*.34,h*.83)),
               p+V((-random.uniform(19,31),p.y*.48,h+random.uniform(-2,9)))],[4,6.1,3.8,.084],.79,(0,0,1),midfur if i%2 else sunfur)
    for s,k in ((1,'L'),(-1,'R')):
        for front in (True,False):
            unit='fore' if front else 'hind'
            j=unit+k; mid=unit+'B'+k; end=unit+'C'+k; paw=unit+'P'+k
            if front:
                rows=[(11,8,7,45,34),(25,6.3,6,36,32),(40,8.5,8,19,30),(56,12,10,3,27),
                      (64,10.6,9,-2,26),(76,14,12,5,25),(92,21,15,12,23),(104,19,14,12,21),
                      (119,11,9,10,19),(123,4,4,9,19)]
                def weigh(p):return mix(mid,j,(p.z-52)/21) if p.z>40 else mix(end,mid,(p.z-16)/20)
                shoulder,elbow,wrist,toe=(11,23,100),(-2,26,63),(35,32,25),(46,34,11)
            else:
                rows=[(10,6,6,-89,25),(22,5,5,-95,24),(36,7,7,-99,23),(45,8,7,-90,22),
                      (56,9,9,-71,21),(62,12,11,-61,21),(73,16,13,-68,21),(87,19,14,-79,19),
                      (101,14,10,-80,15),(108,5,6,-81,14)]
                def weigh(p):return mix(mid,j,(p.z-52)/19) if p.z>46 else mix(end,mid,(p.z-27)/19)
                shoulder,elbow,wrist,toe=(-79,19,87),(-61,21,62),(-99,23,36),(-89,25,10)
            def mirrored(p):return V((p[0],s*p[1],p[2]))
            for name,origin in zip([j,mid,end,paw],[shoulder,elbow,wrist,toe]):
                partsCheck=parts[name][1]
                assert (partsCheck-mirrored(origin)).length<.01
            section(midfur,weigh,[(z,w,d,x,s*y) for z,w,d,x,y in rows],slices=26)
            for i in range(54):
                f=random.uniform(1,7.8);a=random.uniform(-1.35,1.35)
                z,w,d,x=spline([V(r[:4]) for r in rows],f);y=spline([r[4] for r in rows],f)
                n=V((sin(a),s*cos(a),0));p=V((x+w*sin(a),s*(y+d*cos(a)),z))
                vec=V((5 if front and z<65 else -6,s*1.4,-12))
                taper(random.choice([shadowfur,sunfur if i%3==0 else midfur,ink]),weigh(p),
                      [p-n*2,p+n*1.4+vec*.25,p+n*1.7+vec*.83,p+n*1.6+vec],[1,2.4,1.35,.04],.6,n)
            c=mirrored(toe)
            ball(shadowfur,paw,c+V((5,0,-1)),(14,11,8))
            for finger in range(4):
                a=finger-1.5;u=c+V((13.7-2*abs(a),a*5.84,-3))
                ball(midfur,paw,u,(9,3.74,5.87))
                taper(bone,paw,[u+V((4,0,1)),u+V((8.4,.7*a,1.3)),u+V((12,a,-1.84)),u+V((15,1.4*a,-6.45))],[2.28,2.12,1.44,.121],1.2,shine=tooth)
                original_path(sunfur,paw,[u+V((-7,0,5)),u+V((1,.47,5.8)),u+V((4,0,3))],[.92,.76,.1],5)
    path(shadowfur,'tail',[(-90,0,94),(-113,0,85),(-123,0,70),(-129,0,49),(-152,0,42)],[7,10,9,7,.4])
    for n in range(54):
        a=tau*n/54;p=V((-112-8*sin(4*a),6*sin(a),78+6*cos(a)))
        taper(random.choice([ink,midfur,shadowfur]),'tail',[p,p+V((-12,2*sin(a),-14)),p+V((-25,4*sin(a),-26)),p+V((-random.uniform(32,45),6*sin(a),-33))],[2.4,4,2.57,.14],.74,(0,1,0))
    # The upper row of teeth lives under the cracked bronze lip. The lower jaw
    # and hanging tongue of the bell each pivot independently.
    axis=V((-.54,0,.842)).normalized()
    base=V((76,0,73))
    bell('mask',base,axis,(1,0,.54),56,40,True)
    p=base+axis*4
    disc(ink,'mask',p,axis,35.8,5,42)
    ball(ink,'mask',(59,0,75),(23,29,24))
    for k in range(17):
        a=(k-8)*.16
        pt=base+V((.842*cos(a),sin(a),.54*cos(a)))*33.6
        length=21 if abs(k-8)==5 else random.uniform(9.7,14.4)
        ball(gum,'mask',pt,(5,4.7,4.5))
        path(tooth,'mask',[pt+V((0,0,1)),pt+V((2,0,-3.6)),pt+V((3,-sin(a),-length*.63)),pt+V((1.26,-1.85*sin(a),-length))],[3.25,3,1.97,.13],9)
    for s in (-1,1):
        path(shadowfur,'jaw',[(50,18*s,72),(68,24*s,57),(87,18*s,48),(97,0,45)],[9,9.5,7.6,6])
        path(gum,'jaw',[(55,17*s,69),(68,22*s,61),(87,16*s,51),(96,0,49)],[6,7,5.1,4.85])
    ball(ink,'jaw',(73,0,53),(22,21,7))
    for i in range(-7,8):
        a=i*.211
        p=V((65+31*cos(a),22*sin(a),60-11*cos(a)))
        path(bone,'jaw',[p,p+V((2,0,4)),p+V((.4,-sin(a),16 if abs(i)==4 else random.uniform(8,12)))],[3,2.6,.15],8)
    for i in range(4):
        ring(brass,'chime',(96,0,88-i*5.5),(0,1,0) if i%2 else (1,0,0),(0,0,1),3.12,.88,12)
    ball(gilt,'chime',(96,0,64),(7.7,7.7,8.3),18)
    band(brass,'chime',64,7.86,7.86,1.2,96,0,20)
def animalRig():
    global parts
    parts={'root':(None,V((0,0,0)))}
    for key,p in [('ribs',(0,0,90)),('rump',(-79,0,87)),('tail',(-90,0,94)),('neck',(30,0,102)),
                  ('mask',(57,0,100)),('jaw',(50,0,72)),('chime',(96,0,88))]:
        parts[key]=('root',V(p))
    for side,k in [(1,'L'),(-1,'R')]:
        for m,p,q in zip(['','B','C','P'],[(11,23,100),(-2,26,63),(35,32,25),(46,34,11)],
                         [(-79,19,87),(-61,21,62),(-99,23,36),(-89,25,10)]):
            for unit,(x,y,z) in [('fore',p),('hind',q)]:parts[unit+m+k]=('root',V((x,y*side,z)))
if sys.argv[-1] in ('Hound','All','Model'):
    people=parts
    animalRig()
    export('BellHound',hound,player=True)
    parts=people

def portrait():
    # Project the graphic features onto a sculpted face, so the ink hugs it in profile too.
    rows=[(152,2.7,7,-4.33),(153,4.54,8.39,-3.63),(155,6.51,8.89,-3.0),
          (157,7.56,9.23,-2.16),(159,7.79,9.34,-1.47),(161,7.98,9.54,-1.24),
          (163,8.39,9.81,-1.05),(165,8.47,10,-.55),(167.1,8.25,10.36,-.59),
          (169.4,8.45,10.64,-.39),(171,8.68,10.95,-.16),(173,8.54,10.46,.21),
          (175,7.85,9.72,.35),(177,6.8,8.37,.2),(179,4.62,5.75,.41),(180,1.3,1.9,.45)]
    def shape(x,z):
        w,b,c=[float(np.interp(z,[r[0] for r in rows],[r[k] for r in rows])) for k in (1,2,3)]
        return w,b,c
    def facey(x,z):
        w,b,c=shape(x,z); a=abs(x)
        y=c-b*max(0,1-(a/w)**2.32)**.5
        cheek=swell(a,5,2.7)*swell(z,163,2.5)
        eye=swell(a,3.54,2.6)*swell(z,165.68,1.27)
        lip=swell(a,0,2.88)*swell(z,158.14,1.27)
        bridge=(swell(z,163,3.17)*1.74+1.65*swell(z,161.48,.93))*max(0,1-a/1.53)
        return y+eye*.54-cheek*.61-lip*.62-bridge-.41*swell(a,3,2.75)*swell(z,167.3,1.4)
    rr=[]
    for z in np.linspace(152,180,51):
        w,b,c=shape(0,z)
        rr.append([(w*sin(a),facey(w*sin(a),z) if cos(a)>0 else c-b*cos(a),z) for a in [tau*i/72 for i in range(72)]])
    rings(main,H,rr)
    def mark(col,xz,width,lift=.12):
        pts=[(x,facey(x,z)-lift,z) for x,z in xz]
        original_path(col,H,pts,width,6)
    def fill(col,xz,lift):
        cx,cz=np.mean(xz,axis=0)
        pts=[(x,facey(x,z)-lift,z) for x,z in xz+[(cx,cz)]]
        n=len(xz)
        geom(col,H,pts,[(i,(i+1)%n,n) for i in range(n)])
    for d in (-1,1):
        ball(main,H,(d*8.15,-.44,162.6),(1.72,2.03,3.21),12)
        ball(rose,H,(d*9.,-1.6,163),(1.04,1.,2.15),11)
        path(sun,H,[(d*8.52,-2.2,162.35),(d*9.24,-2.57,164.1),(d*9.56,-1.8,164.92),(d*9.53,-1.23,162.6)],(.26,.26,.38,.26))
        # Deliberately break the brow line on the scarred side.
        v=.15*d
        def flip(arr):return [(d*x,z+v) for x,z in arr]
        xz=flip([(1.32,165.05),(2.87,165.69),(4.5,165.92),(6.37,166.04),(5.4,165.29),(4.2,164.86),(2.83,164.71)])
        fill(sclera,xz,.15)
        eye=shade('Iris','93471F',11)
        for width,c,offset in [(.793,ink,.23),(.605,eye,.30),(.339,ink,.38)]:
            xz2=[]
            for l in range(22):
                a=tau*l/22;x=3.48+width*cos(a)
                z=min(165.69+.135*(x-3.1),max(164.8,165.45+.94*width*sin(a)))
                xz2.append((d*x,z+v))
            fill(c,xz2,offset)
        ball(pale,H,(d*3.23,facey(d*3.23,165.29+v)-.45,165.29+v),.121,6)
        mark(ink,xz[:4]+flip([(6.76,166.29)]),[.044,.173,.187,.134,.02],.33)
        mark(sable,xz[3:]+[xz[0]],[.05,.132,.093,.064,.021],.25)
        mark(umber,flip([(3.86,164.13),(5.46,164.28),(6.58,165.02)]),[.012,.075,.018])
        mark(ink,flip([(.89,166.66),(1.51,166.94),(3.22,167.56),(5.02,167.95),(6.24,167.98),(7.22,167.4)]),[.07,.42,.6,.51,.29,.04],.29)
        mark(umber,flip([(.82,167.27),(1.38,168.25),(1.49,168.94)]),[.028,.09,.01])
        mark(umber,[(d*.63,160.8),(d*1.35,160.91),(d*1.68,161.22)],[.035,.162,.055],.24)
        for i in range(103):
            x=random.uniform(.07,6.9);z=random.uniform(153.1,155.33+.94*max(0,x-3))
            if x+.32<shape(x,z)[0]:
                mark(random.choice([sable,umber,umber]),[(x*d,z),((x+.21)*d,z+.43)],[.042,.011],.1)
    mark(rose,[(-6.86,164.2),(-5.85,162.81),(-4.3,161.77),(-3.52,160.37)],[.04,.154,.104,.02])
    mark(sun,[(-6.83,164.1),(-5.84,162.63),(-4.28,161.59),(-3.49,160.35)],[.02,.067,.053,.01],.16)
    mark(main,[(-4.93,167.18),(-4.47,168.57)],[.147,.12],.77)
    mark(sable,[(-3.03,157.76),(-1.5,157.95),(-.39,157.89),(.5,157.88),(1.83,157.92),(3.12,157.66)],[.06,.124,.091,.143,.098,.029],.17)
    mark(umber,[(-1.65,156.73),(0,156.59),(1.52,156.8)],[.035,.099,.02])
    ring(gilt,H,(-8.98,-1.29,159.1),(1,0,0),(0,0,1),1.01,.22)
    disc(gold,H,(-9,-1.44,157.18),(0,1,0),1.16,.33)
    # Large swept locks broken into dark blocks, warm bevels, flyaways and a single white hook.
    ball(ink,H,(0,1.6,172),(9.71,10.46,10.17),20)
    for d in (-1,1):
        for i in range(12):
            t=i/11;a=6+3*sin(t*pi)
            pts=[(d*(a-2),-4.1+t*10,174-10*t),(d*(a+1),-.8+11*t,175-10*t),
                 (d*(a+3),5+9*t,172-10*t),(d*(a+3.72+sin(i)),10+7*t,173-12*t+sin(i*4)*2)]
            taper(ink if i%3 else shadowfur,H,pts,[3,3.6,2.36,.045],.92,(d,-1,.54),sable if i%2 else None)
        taper(ink,H,[(d*6,-4,177),(d*8,-6,172),(d*8.65,-4.3,166),(d*7.61,-4.7,161.6)],[2.5,3.6,2.07,.04],.79,(d,-1,0))
    for j in range(26):
        t=j/25;x=-8.55+17.1*t; a=sin(pi*t)
        p0=(x,-8.7-1.3*a,169+2.6*a)
        pts=[p0,(x*1.19-2.18,-7,175+4*a),(x*1.4-3,-.74,179+4.8*a),
             (x*1.62-1.5,6.1,176.8+6.46*a+sin(j*3.35)*1.4),(x*1.41,12.4,173.7+6*a),
             (x*1.82+sin(7*j),15+sin(j*4)*3.25,175+6*a+cos(j*4)*3.55)]
        taper(ink if j%3 else shadowfur,H,pts,[.78,2.46,3.42,2.89,2.31,.044],.79,(0,-1,.51),sable if j%3 else None)
    for k in range(17):
        x=random.uniform(-7.73,7.73)
        taper(ink,H,[(x,7,173),(x*.95,11,166.44),(x*1.27,10.4,160),(x*1.41,10.67+cos(k),155+sin(k*3)*4)],
              [2.67,2.84,2,.07],.77,(0,1,0),sable)
    for k in range(23):
        x=-9+k*.824
        h=180-.037*x*x+1.6*sin(k*2.7)
        taper(ink if k%4 else shadowfur,H,[(x*.79,1,h),(x*.95,6,h+1.3),(x,11.7,h-1.42),
              (x+.82*sin(k),14,h-7),(x-2,14.4+sin(k*3),h-10+sin(2*k)*2.1)],
              [2.36,2.44,2.47,1.74,.092],.8,(0,0,1),sable)
    for d in [-1,1]:
        taper(ink,H,[(.93,-10,173),(d*5,-11,177),(d*9,-9,176),(d*11,-7,172),(d*13,-6.8,171)],
              [1.32,2.36,2.4,1.1,.05],.8,(0,-1,.5),sable)
    ivory=shade('Bonewhite','FCEDCD',9)
    for k in range(3):
        q=1-k
        taper(ivory if k!=2 else flax,H,[(.4+q,4,181),(1+q,-2,185),(3.56+q,-8.82,182.27), (4.72+q,-12,177),
             (3.3+q*.7,-13.16,172.77),(1.9+q*.41,-13.28,169.91),(2.83+q,-13.5,167.4-q*.84)],
             [.55,1.1,1.36,1.23,.81,.45,.022],.74,(0,0,1),pale)

def duelistToll():
    foundation(2)
    for i,p in enumerate(vertices):
        x,y,z=p
        if z>45:
            d=1 if x>0 else -1
            q=swell(z,64,16)
            vertices[i]=(x+(x-d*10)*.22*q,y*(1+.21*q),z)
    bust(0,petrol)
    limbs(5,road=True)
    portrait()
    loft(main,lambda p:mix(C,H,(p.z-147)/10),[(139,9,7),(148,7,6),(156,6,6),(161,6,6)],22)
    for d,k in [(1,'l'),(-1,'r')]:
        # Diagonal ochre facing along each half of the cutaway coat.
        for side in (-1,1):
            points=[(d*2,side*10.31,101),(d*6,side*10.51,114),(d*12,side*12.69,128),
                    (d*15,side*11.29,140),(d*11,side*9.12,146)]
            path(hem,torso,points,[1,1.46,2,2.4,1.7])
            path(ochre,torso,[(x0+d*1.1,y+1.85*side,z) for x0,y,z in points],.43)
        # Heavy riding boot, folded top and short crossed straps
        shin='shin_'+k
        loft(leather,shin,[(33,6.71,7.72),(36,7.96,9.07),(39,7.84,8.77),(44,8.33,9.22)],16,10*d,.47)
        band(umber,shin,43.89,8.66,9.5,1.72,10*d,.47)
        path(rust,shin,[(d*15,-4,36),(d*17.78,.66,32),(d*15,5.92,31),(10*d,7.62,29)],.95)
        ball(gold,shin,(16.75*d,4.75,31.61),1.08)
        # Tails with dark inset folds and cut edges, attached to the appropriate thigh.
        def coatweight(p):return mix('thigh_'+k,P,sat((p[2]-62)/31))
        def riding_tail():
            grid=[]
            for l in range(13):
                t=l/12
                row=[]
                for b in range(13):
                    f=b/12
                    a=.82+f*2.17+(.47-.8*f)*t
                    r=1+t*.28+.058*sin(10*f-2*t)*t
                    row.append((d*sin(a)*(18.42+1.12*t)*r,-cos(a)*(13.1+3.03*t)*r+t*1.6,
                          99-t*(24+5*f+6*sin(f*4))+.78*sin(f*pi*12)*t))
                grid.append(row)
            geom(petrol,coatweight,[p for row in grid for p in row],
                [(v,v+1,v+14,v+13) for v in range(156) if v%13!=12])
            original_path(gold,coatweight,grid[-1],.61)
            original_path(ochre,coatweight,[r[0] for r in grid],.51)
        riding_tail()
    # Follow the taper above the iliac crest, roll the top edge back into
    # the coat and gather a little fabric directly above the belt.
    def gather(p,u,v,a):
        fold=(.33*sin(8*a+.31*p.z)+.37*cos(1.69*p.z+1.5*u))*swell(p.z,111,3)
        p.x+=u*fold
        p.y+=v*fold
    section(petrol,torso,[(105,15.46,10.36),(108,16.26,11.44),(110,16.84,11.96),
        (113,16.1,11.38),(118,15.7,10.64),(122,15.46,10.18)],gather,44)
    for cloth,rows in [
        (fold,[(91,18.16,12.58),(92,19.41,13.85),(96,19.6,13.84),(99,18.96,13.27)]),
        (scarf,[(95,18.51,13.26),(97,19.66,13.97),(100,19.25,13.59),(103,18.18,13.09)]),
        (leather,[(101,18.42,12.88),(101.48,19.12,13.53),(104,18.34,13.01),(107.61,17.42,12.59),
                  (108.4,17.18,12.39),(108.73,16.02,11.37)])]:
        section(cloth,torso,rows,slices=48)
    for z,rx,ry,col in [(101.85,19.15,13.62,ochre),(107.94,17.44,12.59,hide)]:
        original_path(col,torso,[(rx*sin(i*tau/48),-ry*cos(i*tau/48),z+.21*cos(i*tau/24)) for i in range(49)],.33,7)
    for sign in (-1,1):
        for i in range(-2,3):ball(gilt,torso,(i*5.2,sign*(12.96-i*i*.58),105),.52)
        points=[(-5,sign*13.9,101),(-5,sign*12.81,108.65),(4,sign*12.81,108.65),(4,sign*13.9,101),(-5,sign*13.9,101)]
        original_path(gold,torso,points,.57)
    loft(leather,P,[(87,6,2.77),(88,7.24,3.58),(101,7.18,3.57),(103,6.24,2.76)],12,9,12.4)
    loft(rust,P,[(94,7.51,4.06),(99,7.83,4.23),(104,6.35,3.38)],14,9,12.4)
    ball(gold,P,(9,16.55,94.37),.86)
    for i in range(3):
        rr=[]
        for dz,extra in [(-2.8,-1.44),(-1.92,-.26),(-.83,.38),(.37,.57),(1.29,.31),(2.21,-.37),(2.64,-1.09)]:
            row=[]
            for j in range(38):
                a=tau*j/38
                r=14.75-i*1.35+extra+.52*cos(7*a+.26*i)
                row.append((r*sin(a),-r*.95*cos(a)+.98,144.2+3.4*i+dz+2.18*sin(a+.8*i)+1.4*cos(2*a)-2.65*max(0,cos(a))))
            rr.append(row)
        rings(scarf if i!=1 else fold,C,rr)
    ball(scarf,C,(5.11,14,149),(6.4,6.25,5.73))
    bell('arm_r',(-23.66,0,130.75),(.19,0,.982),(0,1,0),19.6,11.38,False)
    crossbelt(True)
    stamp(C,(10.53,-10.51,142.58),(.29,-1,.3),2.52)
    stamp(P,(9,16.56,94.37),(0,1,0),1.39)
    for d in (-1,1):
        # A pair of forked sash ends over the centre split of the tunic.
        taper(scarf if d>0 else fold,P,[(d*2,13.53,99),(0,16,93),(d*4,20,78),
              (d*7,23,68),(d*13,23.5,53+d*4)],[1.56,4.2,3.54,3.6,.39],.21,(0,1,0))
    # A narrow, bright double-edged steel blade aligned with the actual sweep marker.
    key='sword'
    line(hide,key,(-25,12,78),(-25,-13,78),1.44)
    for i in range(8):disc(umber,key,(-25,12-2.85*i,78),(0,1,0),1.62,.45)
    ball(gold,key,(-25,13,78),2.48,11)
    path(gilt,key,[(-25,-14,67),(-25,-11,69),(-25,-10,78),(-25,-11,87),(-25,-14,89)],[.74,1.61,2.06,1.61,.74])
    disc(gold,key,(-25,-11,78),(0,1,0),3.35,2.71,14)
    rings(steel,key,[[(-25+x,y,78+h) for x,h in [(-w*.39,0),(0,-w),(w*.39,0),(0,w)]]
        for y,w in [(-12,2.55),(-30,2.31),(-84,1.46),(-98,.032)]])
    for d in (-1,1):
        original_path(edge,key,[(-25,-13,78+2.52*d),(-25,-30,78+2.32*d),(-25,-84,78+1.43*d),(-25,-98,78)],[.43,.34,.28,.05],6)
    # Small vambrace buckler preserves the existing block and bash.
    ball(hide,'shield',(29,0,79),(2.42,7.52,8.24))
    ring(brass,'shield',(30,0,79),(0,1,0),(0,0,1),7.51,.91)
    stamp('shield',(31.5,0,79),(1,0,0),4.47)
    athletic_fit()
if sys.argv[-1] in ('Hero','All','Model'):
    export('RoadDuelist',duelistToll,player=True,finish_mesh=glove_shapes)
