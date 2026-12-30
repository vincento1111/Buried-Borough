"""The Borough's unarmoured fit test. Adult, solid short trunks, Warden bind space."""
from pathlib import Path
src=Path(__file__).parent
exec((src/'Tailor.py').read_text(encoding='utf-8-sig').split('for k,name in enumerate(names+')[0])
import sys
from math import atan2, acos
dst=src/'Form'
mh=dst/'MakeHuman'

def readobj(name):
    vv=[]; uv=[]; ff=[]; tt=[]
    group=None
    for ln in (mh/name).read_text().splitlines():
        bits=ln.split()
        if not bits:continue
        if bits[0]=='v':vv.append(list(map(float,bits[1:4])))
        if bits[0]=='vt':uv.append(list(map(float,bits[1:3])))
        if bits[0]=='g':group=bits[1]
        if bits[0]=='f' and (group=='body' or name!='base.obj'):
            f,t=zip(*[tuple(int(x)-1 for x in point.split('/')[:2]) for point in bits[1:]])
            ff.append(f);tt.append(t)
    return np.array(vv),ff,np.array(uv),tt

v,bodyfaces,tex,uvfaces=readobj('base.obj')
for tag,strength in [('caucasian-male-young',.84),('african-male-young',.16),
                ('universal-male-young-maxmuscle-averageweight',.88)]:
    changes=np.loadtxt(mh/(tag+'.target'))
    v[changes[:,0].astype(int)]+=strength*changes[:,1:]
nbody=1+max(max(f) for f in bodyfaces)
v=v[:,[0,2,1]]*[10,-10,10]
v[:,2]-=v[:nbody,2].min()
v*=179/v[:nbody,2].max()
ref=json.loads((mh/'default.mhskel').read_text())
rawweights=json.loads((mh/'default_weights.mhw').read_text())['weights']
def center(b,end='head'):
    return v[ref['joints'][ref['bones'][b][end]]].mean(axis=0)
v[:,1]-=center('foot.L')[1]
if 'Fit' in sys.argv:
    print('counts:',nbody,len(bodyfaces),tex.min(axis=0),tex.max(axis=0))
    for b in ('foot.L','upperleg01.L','lowerleg01.L','spine05','spine04','spine03','spine02','spine01','neck03','neck02','neck01','head','clavicle.L','shoulder01.L','upperarm01.L','lowerarm01.L','wrist.L','finger3-1.L','eye.L'):
        print(b,center(b).round(2),center(b,'tail').round(2))
    print('Head sections')
    for h in range(153,180):
        a=v[:nbody]; a=a[np.abs(a[:,2]-h)<.66]
        if len(a):print(h,*[round(float(x),1) for x in (a[:,0].max(),a[:,1].min(),a[:,1].max())])
    eye=v[[int(i) for i in (mh/'low-poly.mhclo').read_text().split('verts 0')[1].split()]]
    print(eye.min(0),eye.max(0))
    print(rawweights['eye.L'][:2])
    sys.exit(0)

# Collapse the anatomical weights to the existing game skeleton before posing.
def to_borough(name):
    stem,_,side=name.partition('.')
    for prefix,kind in [('clavicle','collar'),('shoulder','collar'),('upperarm','arm'),('lowerarm','fore'),
                        ('finger','hand'),('metacarpal','hand'),('wrist','hand'),('upperleg','thigh'),
                        ('lowerleg','shin'),('foot','foot'),('toe','foot')]:
        if stem.startswith(prefix):return kind+'_'+side.lower()
    if stem in ['root','pelvis','spine05']:return 'hips'
    if stem in ['spine04','spine03']:return 'spine'
    if stem in ['spine01','spine02','breast','neck01']:return 'chest'
    return 'head'

skinmap=[{} for _ in range(nbody)]
for source,group in rawweights.items():
    key=to_borough(source)
    for i,w in group:
        if i<nbody and w>0:skinmap[i][key]=skinmap[i].get(key,0.)+w

def norm(w):
    entries=sorted(((b,k) for k,b in w.items() if b>.001),reverse=True)[:4]
    t=sum(a for a,k in entries)
    assert t>0
    return {k:a/t for a,k in entries}

def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

def blend(a,b,t):
    return norm({k:(1-t)*a.get(k,0)+t*b.get(k,0) for k in a.keys()|b.keys()})

# Match the humerus in length, then unwind the bent elbow without twisting the palm.
def align(a,b,p,q,base=Matrix.Identity(3)):
    d=V(b)-V(a); e=V(q)-V(p)
    rotation=(base@d).rotation_difference(e).to_matrix()@base
    def move(point):
        diff=V(point)-V(a)
        t=diff.dot(d)/d.length_squared
        return V(p)+rotation@diff+(e-rotation@d)*t
    return rotation,move

transforms={}
for sign,key in [(1,'l'),(-1,'r')]:
    side='.'+key.upper()
    a,b,c=[center(j+side) for j in ('upperarm01','lowerarm01','wrist')]
    arm,fore,wrist=[parts[j+'_'+key][1] for j in ('arm','fore','hand')]
    r,transforms['arm_'+key]=align(a,b,arm,fore)
    s,transforms['fore_'+key]=align(b,c,fore,wrist,r)
    transforms['hand_'+key]=lambda point,s=s,c=c,wrist=wrist:wrist+s@(V(point)-V(c))
    transforms['collar_'+key]=lambda point,a=a,arm=arm:V(point)+(arm-V(a))*ease((abs(point[0])-5)/14)

def retarget(i):
    point=V(v[i])
    x,y,z=point
    # Shorten the legs at the knees. Preserve the arch and the ankle-to-ground distance.
    leg=ease((103-z)/20)
    off=(.71+.102*max(0.,95.-max(7.,z)))*leg-1.11*exp(-((z-51)/18)**2)
    lateral=off*min(1.,abs(x)/7)
    body=V((x+(-1 if x>=0 else 1)*lateral,y-1.6*ease((z-57)/30)*ease((130-z)/35),
            z+float(np.interp(z,[0,8,52,96,145,179],[.2,1.3,-2.3,-3.6,-2.35,-1.7]))))
    if z>150:
        body.y+=ease((z-150)/13)*1.6
    w=norm(skinmap[i])
    dstpoint=V()
    for key,weight in w.items():
        dstpoint+=(transforms[key](point) if key in transforms else body)*weight
    # Round off the deltoid and keep the thumb clear of the upper thigh.
    limb=sum(a for k,a in w.items() if k.startswith(('arm','fore','hand')))
    if limb:
        dstpoint.x+=(1 if x>0 else -1)*limb*(.82*ease((125-dstpoint.z)/10)+1.3*ease((99-dstpoint.z)/23))
        dstpoint.z+=1.2*limb*ease((dstpoint.z-135)/9)
        if dstpoint.z<79:
            # A relaxed arc from knuckles to fingertips.
            curl=ease((75-dstpoint.z)/11)
            dstpoint.x+=(1 if x>0 else -1)*(1.43*ease((80-dstpoint.z)/17)-1.5*curl)
            dstpoint.z+=1.38*curl
    elif z<94 and abs(x)<7:
        # Leave space for the cloth between the thighs in the narrow bind stance.
        dstpoint.x+=.6*ease((92-z)/8)*ease((7-abs(x))/3)*ease((z-62)/12)*(1 if x>0 else -1)
    if z>150 and y<-5:
        # A square jaw, slightly hooded eyes and a narrower mouth.
        dstpoint.x*=1+.105*exp(-((z-158.1)/3.3)**2)*ease(abs(x)/4)
        dstpoint.z+=.105*exp(-((z-167.5)/.83)**2)*ease(abs(x)/2)
        dstpoint.y-=.34*exp(-((z-157.4)/2.4)**2)*ease((-y-6)/5)
    skinmap[i]=w
    return dstpoint

posed=[retarget(i) for i in range(nbody)]
# Skin and trunks share every edge, including the hem. No hidden body underneath.
dermis=shade('Dermis','F7E7DC',11)
shorts=shade('Jersey','323137',7)
elastic=shade('Elastic','28272B',7)
binding=shade('Binding','514F59',7)
def contour(name,player):
    # The figure has already been posed above.
    return

def dress():
    vertices.extend(p.copy() for p in posed)
    weights.extend(skinmap)
    palette.extend([dermis,shorts,elastic,binding])
    # Isolate hips and thighs before the arms hang over the band in bind space.
    def trunk(i):
        return not any(k.startswith(('arm','fore','hand','collar')) for k in weights[i])
    cuts=[75.05,75.31,76.4,76.65,96.97,97.24,100.45,100.78]
    mat=[0,3,2,3,1,3,2,3,0]
    seamcache={}
    heights=[z+1.25*ease((98-z)/17)*((abs(x)-10)/10) - .11*y for x,y,z in vertices]
    def split(face,h):
        low=[];high=[]
        for j,(b,tb) in enumerate(face):
            a,ta=face[j-1]
            ha,hb=heights[a],heights[b]
            if (ha<h)!=(hb<h):
                t=(h-ha)/(hb-ha)
                if ha==h or hb==h:i=a if ha==h else b
                else:
                    key=(min(a,b),max(a,b),h)
                    if key not in seamcache:
                        seamcache[key]=len(vertices)
                        vertices.append(vertices[a].lerp(vertices[b],t))
                        heights.append(h)
                        weights.append(blend(weights[a],weights[b],t))
                    i=seamcache[key]
                elem=(i,ta+(tb-ta)*t)
                low.append(elem);high.append(elem)
            if hb!=h:(low if hb<h else high).append((b,tb))
            elif ha<h:high.append((b,tb))
            else:low.append((b,tb));high.append((b,tb))
        return low,high
    def add(face,m):
        ff=tuple(i for i,t in face)
        if len(set(ff))<3:return
        assert len(set(ff))==len(ff)
        faces.append(ff); indices.append(m)
        if m==0:coords.extend([tuple(t) for i,t in face])
        else:
            pp=[vertices[i] for i,t in face]
            n=(pp[1]-pp[0]).cross(pp[2]-pp[0])
            axis=max(range(3),key=lambda j:abs(n[j]))
            ax,ay=[(1,2),(0,2),(0,1)][axis]
            for p in pp:
                # Down-facing seams project onto XY. Only Z needs the waist offset.
                u=p[ax]/50
                v=(p[ay]-(88 if ay==2 else 0))/50
                assert max(abs(u),abs(v))<.48
                coords.append(((3.5+u)/4,1-(1.5-v)/4))
    for f,tt in zip(bodyfaces,uvfaces):
        face=list(zip(f,tex[list(tt)]))
        if not trunk(f[0]) or min(heights[i] for i in f)>cuts[-1] or max(heights[i] for i in f)<cuts[0]:
            add(face,0);continue
        for j,h in enumerate(cuts):
            if max(heights[i] for i,t in face)<h:
                add(face,mat[j]);face=[];break
            if min(heights[i] for i,t in face)<h:
                low,face=split(face,h);add(low,mat[j])
        if face:add(face,0)
    # Relax cloth over the pelvis and lift the waistband and double-stitched cuffs.
    adj={}
    for f,m in zip(faces,indices):
        if not m:continue
        for j,i in enumerate(f):
            adj.setdefault(i,set()).update([f[j-1],f[(j+1)%len(f)]])
    for step in range(7):
        update={}
        for i,row in adj.items():
            x,y,z=vertices[i];h=heights[i]
            w=ease((h-77)/5)*ease((97-h)/4)
            if w:
                mean=sum((vertices[j] for j in row),V())/len(row)
                update[i]=vertices[i].lerp(mean,.37*w)
        for i,p in update.items():vertices[i]=p
    for i in adj:
        x,y,z=vertices[i];h=heights[i]
        mid=ease((h-75.05)/1.)*ease((100.78-h)/1.)
        wrap=ease((89-h)/7)
        out=V((x-(9.5 if x>0 else -9.5)*wrap,y,0)).normalized()
        out.x*=ease(abs(x)/6)
        out.y*=ease(abs(y)/4)
        fold=.12*sin(.92*z+abs(x)*.63+.9*sin(y*.4))*ease((96-h)/6)
        height=.52+1.25*ease((97-h)/6)*ease((h-78)/6)*exp(-(x/9)**2)+fold
        if h>96.9 or h<76.7:height=.62
        vertices[i]+=out*(height*mid+.32*ease((h-75.05)/.23)*ease((100.78-h)/.28))
    print('tailored',len(adj),'knitted vertices',len(seamcache),'seam vertices')
    print('arm points',[(k,tuple(round(a,1) for a in transforms['hand_l'](center(k+'.L','tail')))) for k in ('finger1-3','finger2-3','finger3-3','finger5-3')])

darklock=shade('Roasted walnut','32201D',8)
midlock=shade('Chestnut','4E3023',8)
warm=shade('Cinnamon','603D2A',8)
glint=shade('Amber','7C5336',8)
wet=shade('Glint','FFFFFF',11)
iris=shade('Iris','576A55',11)
def eyes():
    ids=[int(i) for i in (mh/'low-poly.mhclo').read_text().split('verts 0')[1].split()]
    eye=v[ids]
    a=eye[eye[:,0]>0]
    cen=np.linalg.lstsq(np.c_[2*a,np.ones(len(a))],(a*a).sum(axis=1),rcond=None)[0][:3]
    radius=np.linalg.norm(a-cen,axis=1).mean()
    print('eye sockets',cen.round(3),round(radius,3))
    for sign in (-1,1):
        p=V((sign*cen[0],cen[1]+1.6,cen[2]-.0+float(np.interp(cen[2],[145,179],[-2.35,-1.7]))))
        ball(sclera,'head',p,radius*1.012,20)
        def disc_eye(color,r,depth):
            rr=[]
            for w in [r,.76*r,.5*r,.15*r,.001]:
                y=p.y-sqrt((radius*1.012)**2-w*w)-depth
                rr.append([(p.x+w*cos(j*tau/24)-sign*.04,y,p.z+w*sin(j*tau/24)+.028) for j in range(24)])
            rings(color,'head',rr,False)
        disc_eye(coal,.682,.018);disc_eye(iris,.592,.039);disc_eye(coal,.297,.069)
        # Radial fibres in the iris, the dark limbal rim and two asymmetric
        # highlights keep the small eyes readable as the head turns.
        for i in range(31):
            angle=tau*i/31+.054*sin(46*i)
            def fibre(r):
                return (p.x+r*cos(angle)-sign*.04,p.y-sqrt((radius*1.012)**2-r*r)-.058,p.z+r*sin(angle)+.028)
            original_path(glint if i%3==0 else hazel,'head',
                [fibre(.307),fibre(.429),fibre(.51+.052*cos(3.21*i))],(.013,.029,.006),4)
        ball(wet,'head',(p.x-.19,p.y-radius-.091,p.z+.211),.092)
        ball(wet,'head',(p.x+.27,p.y-radius-.056,p.z-.189),.036)

def brows(skull):
    # A scalloped hairline and layers of hand-combed, tapered locks. Follow the skull
    # itself at the roots so they move as one with the temples through all 42 clips.
    for sign in (-1,1):
        pp=[]; widths=[]
        for i in range(18):
            u=i/17
            x=.98+4.42*u
            z=167.08+.73*sin(2.22*u)+.18*u-.45*u**4+.046*sin(8*u)
            hit=skull.ray_cast(V((sign*x,-22,z)),V((0,1,0)),20)[0]
            pp.append(hit+V((0,-.026,0)))
            widths.append(.042+.344*(1-u**1.56)*ease(u/.12))
        original_path(darklock,'head',pp,widths,8)
        original_path(midlock,'head',[p+V((0,-.09,.12)) for p in pp],[r*.71 for r in widths],7)
        for j in range(13):
            root=pp[j+1]
            r=widths[j+1]
            original_path(midlock,'head',[root+V((0,-.52*r,-.77*r)),root+V((.098*sign,-1.02*r,0)),
                pp[j+2]+V((.12*sign,-.56*r,.82*r))],[.035,.056,.015],4)
def hair(style='Sweep',include_brows=True):
    skull=BVHTree.FromPolygons(posed,bodyfaces)
    if include_brows:brows(skull)
    anchor=V((0,-2.36,166.4))
    sections=72
    rr=[]
    for j in range(15):
        row=[]
        for i in range(sections):
            t=tau*i/sections
            a=abs(atan2(sin(t),cos(t)))
            low=float(np.interp(a,[0,.36,.78,1.08,1.25,1.33,1.6,1.95,2.1,2.7,pi],
                                [171.5,172.,171.2,169.5,163.,163.,168.,167.,156.,155.5,155.]))
            low+=.35*cos(t*9)+.2*sin(t*21)
            low=max(low,158.7)
            elev=atan2((low-anchor.z)/11,sqrt(max(.002,1-((low-anchor.z)/11)**2)))
            angle=elev+(pi*.5-elev-.006)*j/14
            d=V((8*sin(t)*cos(angle),-10*cos(t)*cos(angle),11*sin(angle))).normalized()
            vhit=skull.ray_cast(anchor,d,21)[0]
            p=vhit if vhit is not None else anchor+d*10
            if p.z<157.3:p=anchor+d*10
            bump=(.18+.1*sin(t*13+j*.45)+.48*ease(j/3)) if j else -.28
            row.append(p+d*bump)
        rr.append(row)
    rings(darklock,'head',rr,False)
    if style!='Sweep':
        return comb(style,rr,anchor)
    def lock(seq,width,c,streak=True):
        points=list(map(V,seq))
        samples=[j/4 for j in range(4*len(seq)-3)]
        line=[spline(points,t) for t in samples]
        shape=[.07,.75,1.,.88,.58,.028]
        rs=[width*float(np.interp(t/(len(seq)-1),np.linspace(0,1,len(shape)),shape)) for t in samples]
        # Flatten the locks against the scalp and lay a finer strand over each crest.
        ringset=[];ridge=[];edge=[]
        for i,p in enumerate(line):
            d=(line[min(i+1,len(line)-1)]-line[max(i-1,0)]).normalized()
            u=d.cross(p-anchor).normalized()
            n=u.cross(d).normalized()
            r=rs[i]
            ringset.append([p+r*(u*cos(tau*j/10)-n*(.58+.04*cos(j*tau*3/10))*sin(tau*j/10)) for j in range(10)])
            ridge.append(p+r*(n*.558+u*.205))
            edge.append(p+r*(n*.404-u*.69))
        rings(c,'head',ringset)
        if streak:
            original_path(warm if c!=warm else glint,'head',ridge,[r*.079 for r in rs],5)
            original_path(darklock,'head',edge,[r*.075 for r in rs],5)
    for sign in (1,-1):
        for i in range(6):
            b=i*1.1
            lock([(sign*(2.3+b*.42),-6+b,176.1),(sign*(4.7+b*.38),-8.5+b,176.65-b*.32),
                  (sign*7.23,-6+b,175.-b*.51),(sign*7.97,-3.6+b,172.6-b*.45),
                  (sign*8.1,.2+b*.7,171.35-b*.48),(sign*7.8,3.1+b*.63,171.61-b*.67)],
                  1.57,midlock if i%2 else darklock)
        for i in range(8):
            t=i/7
            a=(.12+t*1.42)*sign
            lock([(5*sin(a),-.8,176),(6.1*sin(a),1.2+5.25*cos(a),173.6),
                  (7.4*sin(a),.3+7.86*cos(a),168.6),
                  (7.*sin(a+.18),.2+7.6*cos(a),163.6),
                  (6.2*sin(a+.14),.65+6.6*cos(a),160.6+t*4),
                  (6.4*sin(a-.09),.2+6.2*cos(a),157.5+t*4+.85*sin(i*8))],
                  1.65-.38*t,random.choice([midlock,darklock,midlock]))
        for j in range(5):
            z=j*1.28
            lock([(sign*5,-8,166.+z),(sign*7.42,-6.,167.5+z),(sign*7.82,-2.5,168.25+z),
                  (sign*7.72,2.,167.+z),(sign*7.7,4.4,164.+z),(sign*8.15,5.1,164.4+z)],
                  1.31,midlock if j%2 else darklock)
    for i in range(10):
        x=i-4.8
        k=x*.112
        lock([(x,-10.6+abs(k)*3,170.1),(x-1.6,-11.8+3*abs(k),174.15),
              (x-1.8,-9.4,178-k*k*7),(x-1.2,-4.4,179.6-k*k*6.3),(x+.7,.4,178.-k*k*6),
              (x+1,4.3,175.3-k*k*6),(x-.5,6.6-abs(k),172.3-k*k*5),
              (x-.7,6.9-abs(k)*2,169.+sin(x))],1.29,random.choice([midlock,midlock,warm,darklock]))
    for j in range(5):
        h=.85*j
        lock([(2,-10.3,172+h),(1.2,-12.1,173+h),(-1.6,-12.8+h*.45,173.7+h),(-4.3,-12+h*.61,172.6+h),
              (-6.2,-10.6+.47*h,169+h*.83),(-7.35,-8.25,168.2+h*.71),(-7.4,-6.8,169.+h*.71)],1.18,midlock if j%2 else warm)
        lock([(1.1,-10.3,171.7+h),(3.1,-11.4,173.6+h),(5.,-10.86,172.4+h),(6.65,-8.12,169.5+h),
              (7.61,-6.6,169.1+h),(7.81,-4.4,169.7+h)],1.31,midlock)
    lock([(-.4,-11.,173.),(-3.3,-12.23,172.9),(-4.7,-12.1,171.2),(-4.36,-11.68,169.55),(-5.1,-11.83,168.91)],.61,midlock)
    lock([(-1.1,-11.,175.),(-3.8,-12.13,173.9),(-5.,-11.9,171.),(-5.86,-11.4,170.2),(-6.2,-11.,170.8)],.34,warm)
    for s in [-1,1]:
        lock([(s*6,-7.2,170.),(s*7.28,-6.5,167.9),(s*7.1,-6.,165.7),(s*6.6,-5.7,163.7)],.78,darklock)
def study():
    global prop_start
    dress()
    eyes()
    hair()
    prop_start=len(faces)
    duelgear()
    arsenal()

original_bake=bake_crevices
def bake_crevices(data):
    # A stowed shield must not cast a permanent shadow on the forearm.
    original_bake(data,faces[:prop_start])

def surface(obj,painted=False):
    mesh=obj.data
    mesh.materials.append(bpy.data.materials.new('Skin'))
    for i,m in enumerate(indices):
        if palette[m]!=dermis:continue
        poly=mesh.polygons[i]
        poly.material_index=1
        if painted:continue
        for li in poly.loop_indices:
            idx=mesh.loops[li].vertex_index
            x,y,z=vertices[idx]
            ax=abs(x)
            if z<152 or y>-2:continue
            # Stubble around the chin, upper lip, jaw and sideburns.
            side=ease((ax-2)/4)
            beard=ease((158.1+side*3.4-z)/1.8)*ease((z-152)/2)
            beard*=ease((-y-2)/3.5)
            beard=max(beard,ease((ax-5.3)/1.4)*ease((166-z)/2)*ease((z-156)/4)*ease((-y-2)/3.4))
            beard=max(beard,.82*ease((3.7-ax)/1.45)*exp(-((z-159.85+.22*ax)/.58)**2))
            beard*=1-ease((2.9-ax)/1.4)*exp(-((z-158.42)/.92)**2)
            beard*=.9+.23*sin(idx*82.371)
            color=mesh.color_attributes['Crevices'].data[li]
            a,b,c,_=color.color
            cheek=swell(ax,4.76,1.93)*swell(z,163.62,1.95)
            cavity=swell(ax,3.35,2.1)*swell(z,165.48,.78)
            sun=.062*cheek+.032*swell(ax,1.1,1.1)*swell(z,162.,1.24)
            color.color=(a*(1-.69*beard+sun-.086*cavity),b*(1-.62*beard-.54*sun-.145*cavity),
                c*(1-.51*beard-.68*sun-.114*cavity),1.)
    # Keep the low-poly loops continuous along the facial silhouette.
    for e in mesh.edges:
        if e.vertices[0]<nbody and e.vertices[1]<nbody:e.use_edge_sharp=False
    mesh.update()
    assert len(mesh.materials)==2 and len(mesh.vertices)==len(weights)
    assert min(len(w) for w in weights)>0 and max(len(w) for w in weights)<=4

export('Study',study,player=True,finish_mesh=surface)
