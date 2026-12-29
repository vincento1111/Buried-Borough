"""Base Form in seven states of dress. Shared rig, independent face and build shapes."""
from pathlib import Path
src=Path(__file__).parent
exec((src/'Figure.py').read_text(encoding='utf-8-sig').split("export('Study'")[0])
dst=src/'Wardrobe'
dst.mkdir(exist_ok=True)
looknames=['Warden','Veil','Hunter','Oracle','Duelist','Wayfarer','Study']
props={'sword','bow','shield','hammer','axe','nock_a','nock_b','blade','blade_end'}
def owner(w):
    return max(w,key=w.get)

def prune(keep):
    # Cut covered polygons from the figure, including the previous outfits' skin
    # stand-ins. Keep the corner UVs, hard edges and vertex weights in sync.
    global faces,weights,indices,caps,vertices,coords
    points=[]; groups=[];poly=[];cols=[];uv=[];hard=set();seen={}
    offset=0
    for j,(f,mi) in enumerate(zip(faces,indices)):
        if keep(j,f,palette[mi]):
            if j in caps:hard.add(len(poly))
            new=[]
            for i in f:
                if i not in seen:
                    seen[i]=len(points)
                    points.append(tuple(vertices[i]))
                    groups.append(weights[i])
                new.append(seen[i])
            poly.append(tuple(new));cols.append(mi)
            uv.extend(coords[offset:offset+len(f)])
        offset+=len(f)
    vertices=points;weights=groups;coords=uv;caps=hard;faces=poly;indices=cols

def dress_look(k):
    global prop_start,anatomy_end,skin_end
    dress()
    if k!=6:
        def exposed(j,f,col):
            if col!=dermis:return False
            p=sum((vertices[i] for i in f),V())/len(f)
            xx=abs(p.x)
            # Deep overlapping necklines and cuffs hide edges during a full stride.
            if p.z>148 and xx<9.5:return True
            if k==2:
                return p.z>110 or (p.z>92 and owner(weights[f[0]]).startswith(('arm','fore')))
            if k==5:
                return xx>17.0 and p.z<133 and owner(weights[f[0]]).startswith(('arm','fore','hand'))
            return False
        prune(exposed)
        for i,(x,y,z) in enumerate(vertices):
            if k!=2 and 139<z<154 and abs(x)<14:
                u=1.-.39*ease((154-z)/6)
                vertices[i]=(x*u,y*u,z)
            if k==2 and z<121 and not owner(weights[i]).startswith(('arm','fore')):
                tuck=ease((121-z)/10)
                vertices[i]=(x*(1.-.07*tuck),y*(1.-.16*tuck),z)
    skin_end=len(vertices)
    eyes()
    brows(BVHTree.FromPolygons(posed,bodyfaces))
    anatomy_end=len(vertices)
    figure_faces=len(faces)
    if k<6:
        foundation(k)
        # Tuck the upper panels under the belt, including their decorative piping.
        for i,(x,y,z) in enumerate(vertices):
            if i>=anatomy_end and z>86:
                u=1.-.113*ease((z-86)/12)
                vertices[i]=(x*u,y*u,z)
        limbs(k)
        if k==2:
            loft(hide,torso,[(99,18.3,12.1),(105,17.4,12.0),(111,17.5,12),(115,17.8,12.2)],18)
        if k==5:wayfarer(False)
        elif k==4:duelist(lambda *_:None,bust,False)
        else:
            body(k,bust,False)
            weapons(k)
        prune(lambda j,f,col:j<figure_faces or col not in (skin2,skin,tan))
        # Fill the little gap between shirt and neck on a deep nod.
        if k==5:
            loft(wheat,torso,[(145,11.8,9.3),(149,9.55,8.2),(151,7.8,7.3)],18)
    else:duelgear()
    arsenal()
    # Restrict the anatomical mask to the contiguous head and skin generated first.
    if k<6:
        # Pruning reorders only vertices first referenced by successive faces.
        assert all(owner(weights[i])=='head' for i in range(skin_end,anatomy_end))
    prop_start=next(i for i,f in enumerate(faces) if owner(weights[f[0]]) in props)
    for i,(p,w) in enumerate(zip(vertices,weights)):
        if i<anatomy_end:continue
        x,y,z=p
        if owner(w) in (P,'spine',C,'drape'):x*=.973
        vertices[i]=(x,y,z)

def shapes(obj):
    surface(obj)
    basis=obj.shape_key_add(name='Basis',from_mix=False)
    base=np.array(vertices,dtype='float64')
    x,y,z=base.T
    r=np.abs(x)
    keys=[owner(w) for w in weights]
    isprop=np.array([k in props for k in keys])
    arm=np.array([k.startswith(('arm','fore','hand','collar')) for k in keys])
    def smooth(a,b,p):
        t=np.clip((p-a)/(b-a),0.,1.)
        return t*t*(3.-2.*t)
    def add(name,target):
        assert np.isfinite(target).all() and (base[isprop]==target[isprop]).all()
        delta=np.linalg.norm(target-base,axis=1)
        assert delta.max()<11 and np.count_nonzero(delta>.01)>100,name
        block=obj.shape_key_add(name=name,from_mix=False)
        block.data.foreach_set('co',target.astype('float32').ravel())
        block.value=0.
        print('  ',name,round(delta.max(),2),'cm')
    def gauss(p,c,w):return np.exp(-((p-c)/w)**2)
    # Anchor eyes, lips, brows and nose to the same fields as the facial surface.
    mask=(np.arange(len(base))<anatomy_end)*smooth(151,155,z)*smooth(172,169,z)*smooth(2,-7,y)
    jaw=gauss(z,157.5,3.8)*smooth(0,4,r)
    cheek=gauss(z,163.6,2.4)*gauss(r,4.7,2.6)
    nose=gauss(z,162.7,2.72)*gauss(x,0,1.67)*smooth(-10,-13,y)
    lips=gauss(z,158.7,1.14)*gauss(x,0,3.1)*smooth(-9,-12,y)
    eyeset=gauss(z,166.,2.55)*gauss(r,3.2,2.5)
    brow=gauss(z,167.75,.95)*gauss(r,3.2,2.65)
    chin=gauss(z,155.3,1.72)*smooth(-6,-11,y)
    for label,dx,dy,dz in [
        ('Hawk',-.18*jaw+.049*cheek-.13*nose-.10*lips,
         -1.15*nose-.34*chin+.31*cheek-.22*brow,.19*eyeset+.18*brow*(r-2)-.69*chin-.33*nose),
        ('Granite',.174*jaw+.084*cheek+.38*nose+.14*lips+.047*eyeset,
         -.53*jaw-.72*brow-.50*chin+.54*nose,-.31*brow+.46*nose-.22*chin),
        ('Willow',-.124*jaw+.065*cheek+.22*nose+.15*lips+.098*eyeset,
         -.8*cheek+.59*nose-.52*lips+.24*chin,.20*eyeset*(r-2.7)+.63*chin+.21*nose+.20*brow)]:
        add(label,base+np.stack([x*dx,dy,dz],axis=1)*mask[:,None])
    # Each section reshapes both garment and body in bind space. No scaling the
    # skeleton or contact points, even when changing build between two strikes.
    for label,shoulder,waist,volume,limb,leg in [
        ('Lithe',-.132,-.13,-.154,-.187,-.128),
        ('Brawny',.162,.059,.203,.242,.117),
        ('Stout',.078,.323,.129,.135,.146)]:
        chest=smooth(103,134,z)
        taper=smooth(153,140,z)*smooth(70,98,z)
        belt=gauss(z,106,17)
        shape=(shoulder*chest+waist*(1-chest))*taper
        # The shoulders move apart while the wrist remains at the weapon socket.
        sx=x*shape
        sy=y*(volume*chest+waist*(1-chest))*taper
        if label=='Stout':sy-=3.32*belt*smooth(0,-10,y)
        if label=='Brawny':sy-=1.4*gauss(z,134,6)*smooth(-5,-11,y)
        side=np.sign(x)
        upper=smooth(79,106,z)*smooth(154,144,z)
        core=25-3*smooth(110,141,z)
        dx=side*shoulder*core*smooth(86,138,z)
        sx=np.where(arm,dx+(x-side*core)*limb*upper,sx)
        sy=np.where(arm,y*limb*upper,sy)
        # Keep free skin and sleeves together along the axilla.
        shoulder_edge=smooth(15,22,r)*smooth(117,132,z)*smooth(151,143,z)
        sx=np.where(arm,sx+shoulder_edge*(x*shape-sx),sx)
        legmask=(~arm)*smooth(91,72,z)*smooth(12,43,z)
        sx+=legmask*(x-side*9.)*leg*smooth(0,5,r)
        sy+=legmask*y*leg
        # Avoid exaggerating the ground-length cloak and keep the waist transition continuous.
        sx=np.clip(sx,-7.,7.)
        sy=np.clip(sy,-8.6,8.6)
        sz=(.72 if label=='Brawny' else -.6 if label=='Lithe' else 0)*gauss(z,143,5)*smooth(7,18,r)
        delta=np.stack([sx,sy,sz],axis=1)
        delta[isprop|(z>=152)]=0
        add(label,base+delta)
    obj.data.update()
    assert len(obj.data.shape_keys.key_blocks)==7
    if hand_targets and obj.name not in ('Fit_Wayfarer','Fit_Study'):
        glove_shapes(obj)

def make_outfit(k):
    export('Fit_'+looknames[k],lambda:dress_look(k),player=True,finish_mesh=shapes)

mode=sys.argv[-1]
if mode in ('Sample','Study','All','Model'):make_outfit(6)
if mode=='Hunter':make_outfit(2)
if mode in ('All','Model','Garments'):
    for idx in range(6):make_outfit(idx)
elif mode=='Sample':make_outfit(5)

def comb(style,rr,anchor):
    # Draw strands on the same hairline as the swept style. Curls lift from
    # staggered rows, while the tied style is swept toward one gathering point.
    if style=='Curls':
        for j in range(1,14):
            count=round(34*cos(j/14*pi*.46))
            for i in range(count):
                t=tau*(i+random.uniform(-.24,.24)+.45*(j%2))/count
                p=rr[j][round(72*t/tau)%72]
                n=(p-anchor).normalized()
                u=V((cos(t),sin(t),0)).normalized()
                up=n.cross(u).normalized()
                size=(.49+.54*ease((j-1)/5))*random.uniform(.9,1.22)
                center=p+n*size*.44
                seq=[];rs=[]
                for b in range(9):
                    a=b/8*tau*1.22+t*3
                    seq.append(center+size*(.56*cos(a)*u+.53*sin(a)*up+n*(b/8-.5)*.8))
                    rs.append(size*(.53-.36*ease((b-5)/3)))
                original_path(random.choice([midlock,darklock,darklock,warm]),H,seq,rs,6)
    if style=='Knot':
        for i in range(55):
            t=tau*i/55
            pts=[];size=[]
            for j in range(14):
                a=t+sin(t)*.43*sin(j*pi/14)
                p=rr[j][round(a/tau*72)%72]
                p=p+(p-anchor).normalized()*(.28+sin(7*t)*.11+.18*sin(pi*j/14))
                pulled=V((3.5*sin(t),4.45-3*cos(t),176.4+.98*cos(t)))
                q=p.lerp(pulled,ease((j-5)/8))
                pts.append(q);size.append(.12+.46*ease(j/3))
            original_path(random.choice([darklock,darklock,midlock]),H,pts,size,7)
            if i%3==0:
                original_path(warm,H,[p+(p-anchor).normalized()*.49 for p in pts[2:]],.105,5)
        ball(darklock,H,(0,4.7,178.1),(5.4,5.25,4.84),20)
        ring(brass,H,(0,4.4,175.8),(1,0,0),(0,1,0),4.49,.62,28)
        for i in range(25):
            t=tau*i/25
            pp=[]
            for j in range(13):
                a=pi*(j/13-.46);k=t+a*.56
                pp.append((5.38*cos(a)*sin(k),4.7-5.22*cos(a)*cos(k),178.5+4.91*sin(a)))
            original_path(random.choice([warm,darklock,midlock]),H,pp,.64,7)
        for d in (-1,1):
            path(midlock,H,[(d*5,-8,173),(d*7,-7,169),(d*7.2,-6.8,165),
                (d*7.6,-7.6,161),(d*7,-7.9,158-d)],(.65,.65,.49,.32,.045))

def piece(name,fn,k=None):
    def make():
        global prop_start
        fn()
        if k is not None:
            for i,(x,y,z) in enumerate(vertices):
                # Seat the mask over the new nose, leaving room below the chin.
                vertices[i]=(x,y-1.42 if k!=4 else y-1.,z+(.88 if k!=4 else 1.33))
        prop_start=len(faces)
    export(name,make,player=True)
if mode in ('All','Model','Hair','Props'):
    for s in ('Sweep','Curls','Knot'):
        piece('Locks_'+s,lambda:hair(s,False))
if mode in ('All','Model','Props'):
    for idx in range(5):
        piece('Cap_'+looknames[idx],lambda:head(idx) if idx<4 else hat(),idx)
