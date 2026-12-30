"""Model the three wearable hairstyles in centimetres on the retargeted skull.
This file runs inside Wardrobe.py, sharing the rig, dye palette and FBX writer.
Every strip is a curved, UV-aligned surface. Lower sheets fill out the silhouette,
split locks expose the tips, and partial wisps break up the hairline and part.
"""
from functools import lru_cache
exec((src/'Parted.py').read_text(encoding='utf-8-sig'))

tones=[dye('Fibre'+str(i),v) for i,v in enumerate(
    ['382420','402821','503126','5D3827','663D2A','744930','895735'])]
def hair_model(style):
    global hairline_count
    rng=random.Random({'Sweep':1326,'Knot':1122,'Curls':2607}[style])
    U=rng.uniform
    origin=V((0,-2.36,166.4))
    skull=BVHTree.FromPolygons(posed,bodyfaces)
    # Different heights at the corners, sideburn, ear and occipital bone.
    def hairline(a):
        t=abs((a+180)%360-180)
        low=float(np.interp(t,[0,13,22,32,43,54,62,69,76,88,103,112,121,135,150,180],
             [171.65,172.1,172.28,172.1,170.53,169.6,167.64,165.86,167.48,168,167.63,166.12,162.6,160.8,159.77,159.95]))
        return low+.107*sin(.62*a)+.087*sin(1.05*a+.78)+.17*sin(a*.21)
    @lru_cache(maxsize=16384)
    def frame(a,h):
        t=radians(a)
        # Interpolate meridian angle so the hairline remains consistent on
        # either side of the crown regardless of strand length.
        elev=atan2((hairline(a)-origin.z),8.56+1.12*cos(2*t))
        e=elev+(pi*.5-elev)*min(.9999,h)
        d=V((cos(e)*sin(t),-cos(e)*cos(t),sin(e))).normalized()
        hit=skull.ray_cast(origin+d*18,-d,15)[0]
        assert hit is not None, (a,h)
        n=V((d.x*1.41,d.y,.91*d.z)).normalized()
        return hit,n
    def shell(a,h,offset=0):
        p,n=frame(a,h)
        return p+n*offset
    def emit(rows,col,index,repeat=1):
        across=len(rows[0])-1
        length=len(rows)-1
        stride=across+1
        flat=[p for row in rows for p in row]
        ff=[]
        for i in range(length):
            for j in range(across):
                b=i*stride+j
                ff.append((b,b+1,b+1+stride,b+stride))
                u=((j*repeat)%across)/across
                for x,y in [(u,i),(u+repeat/across,i),(u+repeat/across,i+1),(u,i+1)]:
                    coords.append(((index%8+.012+x*.976)/8,1.-(index//8+.015+.97*y/length)*.5))
        original_geom(tones[col],H,flat,ff)
    # Continuous underlayer inset along its leading edge, with the same
    # root-to-tip grain as the visible locks. Finish the pole without a hole.
    rows=[]
    for j in range(20):
        row=[]
        for i in range(129):
            a=i*360./128
            b=a+.88*j*sin(radians(a))
            row.append(shell(b,j/19,-.36 if j==0 else .219+.043*sin(a*.33+j*.23)))
        rows.append(row)
    emit(rows,0,0,16)
    hairline_count=len(vertices)

    # A transported frame limits twisting at inflections. Width follows the
    # gesture, the dome and the twist vary across it. UVs always run lengthwise.
    def ribbon(seq,width,color,tile,shift=0.,lift=0.,tilt=0.,turn=0.,fray=0.,pivot=origin,
               hint=None,long=False):
        pts=list(map(V,seq))
        n=len(pts)-1
        # A short curl spans a fraction of a long swept lock.
        segments=n*(3 if tile<11 and style!='Curls' else 2)
        across=(4 if style=='Curls' else 6) if tile<6 else 4 if tile<11 else 2 if tile<14 else 1
        rows=[]
        prev=None
        phi=U(0,tau)
        for k in range(segments+1):
            t=k/segments
            p=spline(pts,t*n)
            d=(spline(pts,min(n,t*n+.044))-spline(pts,max(0,t*n-.044))).normalized()
            radial=p-pivot
            radial=V((radial.x*1.48,radial.y,.91*radial.z)).normalized()
            if hint is not None:radial=V(hint).normalized()
            axis=d.cross(radial)
            if prev is not None:
                carried=prev-d*prev.dot(d)
                if axis.dot(carried)<0:axis.negate()
                axis=axis.lerp(carried,.6)
            if axis.length<.05:axis=d.orthogonal()
            axis.normalize()
            prev=axis.copy()
            normal=axis.cross(d).normalized()
            roll=tilt+(t-.45)*turn+.09*sin(t*tau+phi)
            u=axis*cos(roll)+normal*sin(roll)
            out=normal*cos(roll)-axis*sin(roll)
            end=ease((t-.43)/.57)
            flank=sin(t*pi)
            envelope=(.22+.78*ease(t/.256))*(1-(.34 if long else .83)*end)
            if tile>=11:envelope=.52+.48*flank-.27*end
            radius=width*envelope
            p+=axis*(shift*(.39+.61*flank+.32*end)+fray*(t**2-.12*flank))
            p+=normal*lift*(.29+.71*flank+.58*end)
            row=[]
            for j in range(across+1):
                q=2*j/across-1
                dome=radius*(.32 if tile<6 else .222)*(1-q*q)
                if tile<11:dome+=.053*radius*sin(q*9+t*5+phi)
                row.append(p+u*(q*radius)+out*dome+d*(.22*q*width*sin(phi)*end))
            rows.append(row)
        emit(rows,color,tile)

    def lock(seq,w,tone=3,layers=2,side=1,pivot=origin,hint=None,long=False):
        a=U(-.185,.18)
        roll=U(-.47,.47)
        ribbon(seq,w,tone,rng.randint(1,5),tilt=a,turn=roll,pivot=pivot,hint=hint,long=long)
        for j in range(layers):
            sign=side*(-1 if j%2 else 1)
            fine=j>=2
            tile=rng.randint(11,13) if fine else rng.randint(6,10)
            shift=sign*w*(U(.46,.79) if fine else U(.23,.48))
            lift=w*U(.26,.47) if fine else w*U(.17,.285)
            ribbon(seq,w*(U(.16,.29) if fine else U(.39,.61)),min(6,tone+rng.choice([0,1,1,2])),
                   tile,shift,lift,a+U(-.24,.24),roll*1.2,sign*U(-.26,.52),pivot,hint,long)
    def thread(seq,w=.28,tone=4,**kwargs):
        ribbon(seq,w,tone,rng.randint(11,13) if w>.19 else rng.randint(14,15),**kwargs)
    def loose(seq,amount=.18,count=2):
        for j in range(count):
            thread(seq,U(.096,.179),rng.choice([2,4,5]),shift=U(-amount,amount),lift=U(.12,.34),
                tilt=U(-.58,.58),fray=U(-.52,.52))
    def filament(seq,spread=.32,count=4,pivot=origin):
        # A few real silhouette fibres, each on its own arc. Give them a
        # narrow continuous footprint in the dense tile so a fine thread
        # can't turn into a broken string of dots at low texture detail.
        points=list(map(V,seq))
        end=len(points)-1
        steps=3*end
        for strand in range(count):
            phase=U(-pi,pi)
            arc=U(.13,.5)
            side=U(-spread,spread)
            width=U(.011,.026)
            rows=[]
            for j in range(steps+1):
                f=j/steps
                a=f*end
                p=spline(points,a)
                tangent=(spline(points,min(end,a+.05))-spline(points,max(0,a-.05))).normalized()
                normal=(p-pivot).normalized()
                axis=tangent.cross(normal).normalized()
                if axis.length<.05:axis=tangent.orthogonal().normalized()
                p+=axis*(side+.12*sin(phase+f*7.3)) + normal*(arc*sin(f*pi)+.052*cos(phase+f*9.4))
                w=width*(.39+.61*sin(f*pi)**.54)
                across=(axis*cos(phase)+normal*sin(phase))*w
                rows.append([p-across,p+across])
            ff=[(i,i+1,i+3,i+2) for i in range(0,steps*2,2)]
            for quad in ff:
                coords.extend([(.048+.004*(i%2),1-(.04+.42*(i//2)/steps)) for i in quad])
            original_geom(tones[rng.choice([2,3,3,4,5,6])],H,[p for row in rows for p in row],ff)
    def temples():
        for s in (-1,1):
            # Trace the front of the ear. Taper the ends unevenly into the skin.
            for j in range(6):
                a=57+j*3
                p=[shell(s*(a+v),h,z) for v,h,z in
                       [(6,.31,.06),(3,.22,.33),(1,.14,.53),(0,.049,.46),(1,.005,.23)]]
                p+=[V((s*(6.9+j*.085),-6.49+j*.36,166.2-.19*j)),
                    V((s*(6.75+j*.106),-6.17+j*.38,163.6+.44*sin(1.4*j)-.21*j))]
                if j==0:p[-1].z+=1.24
                ribbon(p,.49,2+j%3,6+j%4,turn=s*.34)
                thread(p,.137,4,shift=.11*s,lift=.25,fray=U(-.26,.36))
            for j in range(11):
                a=s*(68+j*5.25)
                p=[shell(a+s*da,h,z) for da,h,z in
                     [(-18,.29,.26),(-13,.146,.68),(-4,.059,.61),(3,.033,.42),(9,-.016,.26)]]
                thread(p,U(.17,.42),rng.randint(2,4),tilt=.2*s,fray=U(-.33,.24))
    def sweep():
        parted_groom(origin,rng)
    def knot():
        # Pulled sections stay broad at the hairline and converge at an
        # actual wrapped tie. Leave a few loose tendrils in front of the ears.
        for j in range(54):
            a=360*j/54.
            t=radians(a)
            # Sweep straight from each root towards the binding along the
            # skull, without a change in direction at either temple.
            base=frame(a,.008)[0]
            tie=V((3.41*sin(t),4.16-3.06*cos(t),176.88+.67*cos(t)))
            p=[]
            for b in range(10):
                f=b/10
                v=(base-origin).normalized().slerp((tie-origin).normalized(),f)
                hit=skull.ray_cast(origin+v*18,-v,15)[0]
                target=hit+v*(.077+.91*sin(f*pi*.74)+U(-.07,.08)+.15*sin(3*t+5*f))
                target+=V((cos(t),sin(t),0))*.43*sin(f*4.8+.7)*sin(f*pi)
                p.append(target.lerp(tie,ease((f-.72)/.28)*.52))
            p[0]=shell(a,U(-.08,-.021),-.16)
            p+=[tie,V((2.16*sin(t),4.66-1.89*cos(t),179.27))]
            lock(p,U(1.16,1.47),rng.choice([2,3,3,4]),1,1,long=True)
            if j%2==0:loose(p,.6,2)
            for k in range(2):
                q=[shell(a+U(-1,1),U(-.088,-.03),-.05),shell(a,.01,.091),p[1]+(p[1]-origin).normalized()*.23,p[2],p[3]]
                thread(q,U(.196,.4),rng.randint(2,4),shift=k-.31)
        pivot=V((0,5.53,180.8))
        for j in range(27):
            t=tau*j/27
            p=[]
            for b in range(10):
                a=b/9*pi
                ang=t+a*.63
                r=sin(a)*U(.96,1.07)
                p.append(pivot+V((sin(ang)*5.26*r,-cos(ang)*4.86*r-.9*cos(a),-3.75*cos(a))))
            lock(p,U(1.04,1.5),rng.randint(2,4),2,pivot=pivot,long=True)
            if j%3==0:thread(p,.24,5,lift=.72,pivot=pivot,turn=.95)
            if j%2==0:thread(p,.16,4,lift=U(.56,1.24),pivot=pivot,turn=-.51,fray=.49)
        for j in range(6):
            s=(-1)**j
            p=[(s*2.7,5.1,178.32),(s*4.16,5.81,179.1+j*.31),(s*5.36,6.51,180.8+j*.2),
               (s*5.3,7.36,182.27+j*.31),(s*4.46,7.81,183.65+j*.25),(s*3.48,7.65,183.96+j*.28)]
            thread(p,.28,4,lift=.47,pivot=pivot,fray=.48)
        for i in range(5):
            p=[]
            for j in range(23):
                t=-.2+tau*j/22.
                p.append((3.81*sin(t),4.41-3.14*cos(t),176.51+.237*i+.68*cos(t)+.14*sin(3*t-i*.6)))
            ribbon(p,.387,1+i%3,0,pivot=V((0,4.4,177.)),long=True)
        for s in (-1,1):
            for i in range(4):
                z=U(-.59,1.1)
                p=[(s*4.56,-8.28,172.3),(s*6.53,-8.15,171.06),(s*7.31,-7.41,168.25),
                    (s*7.67,-7.08,164.31),(s*7.24,-7.01,161.3+z),(s*7.63,-6.27,159.54+z)]
                ribbon(p,.66,3+i%2,7+i,shift=.27*(i-2),fray=U(-.64,.72))
                loose(p,.62,1)
        for j in range(21):
            a=j*360/21
            p=[shell(a+da,h,z) for da,h,z in [(0,-.053,-.08),(0,.021,.12),(2,.18,.59),(6,.39,1.12),(9,.65,.95)]]
            filament(p,.56,4)
        temples()
    def curls():
        # Short tapered coils with a compressed nape and a fuller top.
        # Set the curl plane in the local tangent frame of the skull.
        for j in range(9):
            count=round(34*cos(j/9*pi*.48))
            for i in range(count):
                a=360*(i+.48*(j%2)+U(-.19,.19))/count
                h=.051+j*.112+U(-.025,.025)
                center,n=frame(a,h)
                u=V((cos(radians(a)),sin(radians(a)),0))
                u=(u-n*n.dot(u)).normalized()
                v=n.cross(u)
                r=U(.84,1.2)*(.66+.81*ease(h/.7))
                b=U(0,tau)
                sweep=U(.56,1.02)*rng.choice([-1,1])
                slope=U(-.81,.94)
                rise=U(.81,1.31)
                p=[]
                for l in range(10):
                    f=l/9
                    t=tau*sweep*f+b
                    size=r*(.36+.56*sin(pi*f)+.164*f)
                    height=r*(-.19+1.63*sin(pi*f*.78)*rise+.24*f+.47*cos(t)*slope)
                    p.append(center+n*height+size*(u*cos(t)+v*sin(t)*.77)+r*f*(slope*u-.69*v))
                ribbon(p,r*.84,rng.randint(1,3),rng.randint(1,5),turn=slope*2,hint=n)
                ribbon(p,r*.48,rng.randint(2,5),rng.randint(6,10),lift=r*.32,shift=-.24*r,turn=.68,hint=n)
                thread(p,.226,4,lift=r*.43,shift=r*.32,fray=.26,hint=n)
                if i%3==0:thread(p,.146,3,lift=r*.52,shift=-.5*r,fray=.66,hint=n)
        temples()
    {'Sweep':sweep,'Curls':curls,'Knot':knot}[style]()
    assert set(owner(w) for w in weights)=={'head'}
    assert np.isfinite(coords).all() and np.isfinite(vertices).all()
    assert len(vertices)<(192000 if style=='Sweep' else 85000),(style,len(vertices))

def comb_motion(obj):
    """UV1 contains free length and radial angle about the skull. Keep
    the cap and roots fixed even when the head reverses direction."""
    mesh=obj.data
    layer=mesh.uv_layers.new(name='Comb')
    loops=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',loops)
    x,y,z=np.asarray(vertices)[loops].T
    t=np.mod((1.-np.asarray(coords)[:,1])*2,1.)
    def fade(u):
        a=np.clip(u,0.,1.)
        return a*a*(3.-2.*a)
    flex=fade((t-.155)/.889)**1.37
    if obj.name.endswith('Sweep'):
        # Feathering at the temples has less clearance than the long nape.
        flex*=.1+.65*fade((171.-z)/10.)+.25*fade((y+5.)/12.)
    elif obj.name.endswith('Knot'):
        # Gathered hair is tied at both ends. Leave the loose forelocks free.
        flex*=.036+.52*fade((169.-z)/9.)
    else:
        flex*=.16
    flex[loops<hairline_count]=0.
    azimuth=.5-np.arctan2(-x,-y-2.36)/tau
    motion=np.column_stack((flex,azimuth)).astype('f')
    assert np.isfinite(motion).all() and flex.max()>.085
    assert not flex[loops<hairline_count].any() and not flex[t<.155].any()
    layer.data.foreach_set('uv',motion.ravel())
    mesh.uv_layers.active_index=0
    mesh.uv_layers[0].active_render=True
    print('Comb',obj.name,'fixed corners',np.count_nonzero(flex==0),'max flex',round(flex.max(),3))
