"""Bake local relief and pigmentation on the sculpt, without changing body UVs.
The extra map samples a window of the existing face island (scaled 2.5 by 2).
The normal follows its original tangent frame, even around the nostrils.
"""
import struct
cache=src.parents[1]/'Borough'/'Saved'/'Hair'
cache.mkdir(exist_ok=True,parents=True)
def write_map(name,a):
    h,w,d=a.shape
    assert np.isfinite(a).all()
    data=np.uint8(np.rint(np.clip(a,0,1)*255))
    header=struct.pack('<BBB9xHHBB',0,0,2,w,h,8*d,40 if d==4 else 32)
    (cache/(name+'.tga')).write_bytes(header+data[:,:,[2,1,0,3][:d]].tobytes())

def face_atlas(n=2048):
    rng=np.random.default_rng(216712)
    position=np.zeros((n,n,3),'f')
    xyz=np.array(vertices,dtype='f')
    tt=np.asarray(coords,dtype='f')
    tt=(tt-(.60,.75))*(n*2.5,-n*2.)
    index=0
    for f,m in zip(faces,indices):
        uv=tt[index:index+len(f)]
        index+=len(f)
        if palette[m]!=dermis or max(vertices[i][2] for i in f)<151 or min(vertices[i][1] for i in f)>-.7:continue
        if uv.min()<0 or uv.max()>=n:continue
        pp=xyz[list(f)]
        for j in range(1,len(f)-1):
            a,b,c=uv[0],uv[j],uv[j+1]
            x0,y0=np.int32(np.minimum(np.minimum(a,b),c))
            x1,y1=np.int32(np.maximum(np.maximum(a,b),c))
            ab=b-a;ac=c-a
            det=ab[0]*ac[1]-ab[1]*ac[0]
            if abs(det)<.001:continue
            u=np.arange(x0,x1+1)[None,:]+.5-a[0]
            v=np.arange(y0,y1+1)[:,None]+.5-a[1]
            s=(u*ac[1]-v*ac[0])/det
            t=(ab[0]*v-ab[1]*u)/det
            valid=(s>=0)&(t>=0)&(s+t<=1)
            position[y0:y1+1,x0:x1+1][valid]=pp[0]+s[valid,None]*(pp[j]-pp[0])+t[valid,None]*(pp[j+1]-pp[0])
    mask=position[:,:,2]>0
    x,y,z=position[mask].T
    r=np.abs(x);side=np.sign(x)
    E=lambda v:(lambda t:t*t*(3.-2.*t))(np.clip(v,0,1))
    G=lambda d,w:np.exp(-(d/w)**2)
    F=lambda a,b,c,d:G(r-a,c)*G(z-b,d)
    print('Face island samples',x.size)
    assert x.size>540000
    # Value noise at multiple scales, evaluated exclusively on exposed texels.
    jj,ii=np.where(mask)
    def noise(period):
        w=int(n/period)+3
        q=rng.standard_normal((w,w),dtype='f')
        a=ii//period;b=jj//period
        u=E((ii%period).astype('f')/period);v=E((jj%period).astype('f')/period)
        return (q[b,a]*(1-u)+q[b,a+1]*u)*(1-v)+(q[b+1,a]*(1-u)+q[b+1,a+1]*u)*v
    large=noise(65)
    mottled=noise(19)
    fleck=noise(5)
    grain=noise(2)
    grit=noise(1)
    jitter=.027*mottled+.011*fleck+.005*grain
    exposed=E((-y-2.)/3)*E((177-z)/3)*E((z-151.85)/2)
    browq=(r-.72)/4.8
    brow=G(z-brow_path(browq,side)+jitter,.377-.181*np.clip(browq,0,1)**2)
    brow*=E(browq/.122)*E((1.-browq)/.16)
    beard,lip=growth(x,y,z+.096*fleck+.09*grain+.107*mottled)
    ridge=F(2.4,167.,2.55,.47)
    eye=F(3.21,165.86,1.94,.96)
    lower=F(3.08,164.99,1.42,.651)
    cheek=F(4.09,163.5,2.64,1.29)
    nose=F(.67,162,1.62,1.62)
    vermilion=F(.32,158.59,2.04,.488)
    # A shallow arc under each eye, crow's feet, two broken forehead seams,
    # frown furrows, nostril wings and the fold that runs past the mouth.
    crease=np.zeros_like(x)
    lift=np.zeros_like(x)
    def line(d,width,power,warp=1.):
        q=d+warp*jitter
        crease[:]+=power*G(q,width)
        lift[:]+=power*G(q-width*1.83,width*1.54)
    for k in range(3):
        v=z-168.66-.661*k-.083*np.cos(x*2.8+k*.6)+.0065*x*x
        line(v,.047+.007*k,(.73-.11*k)*G(r-1.6,3.3)*E((.91+.49*large+.244*mottled)),1.18)
    line(r-.29-.2*(z-167.22),.057,.94*G(z-167.67,.88))
    line(r-.8-.48*(z-167.26),.056,.51*G(z-167.54,.56))
    line(z-165.16-.16*(r-3.21)**2,.048,.87*G(r-3.21,1.22))
    line(z-164.69-.185*(r-3.51)**2,.046,.64*G(r-3.49,1.52))
    line(z-166.44+.18*(r-3.1)**2,.061,.9*G(r-3.31,1.5))
    for k in range(4):
        line(z-165.77-(r-4.12)*(.287-.224*k)+.122*k,.038,.52*G(r-5.01,.67))
    line(r-2.18-.53*(161.-z)+.045*(161.-z)**2,.062,1.14*G(z-159.92,1.55))
    line(r-2.64-.48*(161.-z),.056,.54*G(z-159.21,.91))
    line(z-157.46+.074*r*r,.053,.59*G(x,1.31))
    line(x+.08*np.sin(z*1.2),.081,.72*G(z-155.54,.37))
    line(r-1.78+.116*(z-161.49)**2,.048,.62*G(z-161.81,.64))
    # Healed crescent on the right cheek. Irregular raised pale tissue
    # between two darker edges, fading out at different rates.
    d=z-(163.77-.54*(r-3.55)+.12*np.sin(r*1.62))+.017*fleck+.01*grain
    cut=E((r-2.73)/.42)*E((5.68-r)/.63)*(x<0)
    scar=cut*G(d,.062+.014*np.sin(7*r))
    crease+=cut*(G(d-.095,.035)+G(d+.076,.029))*.88
    # Uneven pore sizes, ochre specks, sun redness and cold orbital shadows.
    pores=np.maximum(0,-grain*.94-.31*grit-.71)**1.45
    pores*=.63+.8*nose+.33*cheek-.36*vermilion
    freckle=E((.69*fleck+.44*grain+.16*mottled-1.1)*1.58)*(.16+.51*cheek+.27*nose)
    pits=E((-grain-.38*grit-.27*fleck-.5)*1.19)
    warmth=(
        .092*cheek+.121*nose+.039*large+.034*mottled+.112*lower+.067*vermilion)
    shade=(1.+.042*mottled+.049*fleck+.052*grain+.021*grit+.051*ridge
           -.146*pores-.19*crease+.054*lift-.52*freckle-.39*eye-.23*lower+.26*scar)
    shade*=1.-beard*(.53+.22*pits+.081*fleck)
    shade*=1.-brow*(.65+.09*fleck)
    shade*=1.-.175*lip
    rgb=np.stack([shade*(1.+warmth-.18*beard),shade*(1.-.62*warmth-.07*beard),
                  shade*(1.-.74*warmth+.13*beard+.08*eye+.17*scar)],axis=-1)
    height=(.051*mottled+.056*fleck+.043*grain+.036*grit-.172*pores-.39*crease+.16*lift
           +.33*scar+beard*(.071*grain-.163*pits)+.078*vermilion*np.sin(32*x+fleck))
    rough=.525+.06*fleck+.049*grain+.08*pores-.132*nose-.059*ridge-.128*vermilion+.137*beard-.081*scar
    color=np.zeros((n,n,4),'f')
    color[:,:,:3]=(1/1.5)**(1/2.2)
    color[:,:,3]=.53
    color[mask,:3]=np.clip((1.+(rgb-1.)*exposed[:,None])/1.5,.008,1.)**(1/2.2)
    color[mask,3]=np.clip(.53+exposed*(rough-.53),.304,.836)
    depth=np.zeros((n,n),'f')
    depth[mask]=height*exposed
    dy,dx=np.gradient(depth)
    normal=np.stack([-dx,-dy,np.ones_like(dy)],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    write_map('Visage_C',color)
    write_map('Visage_N',normal*.5+.5)

def irises(n=512):
    t=((np.arange(n)+.5)/n-.5)*3.48
    x,z=np.meshgrid(t,-t)
    a=np.arctan2(z,x)
    r=np.hypot(x,z)
    G=lambda d,w:np.exp(-(d/w)**2)
    mix=lambda base,c,t:base+(np.array(c)-base)*np.clip(t,0,1)[:,:,None]
    # Dark sclera at the corners, pink capillaries. A hazel ring around a
    # dark pupil, irregular spokes and a cooler outer ring.
    tint=.286*G(x,1.21)*G(z,.54)+.121
    c=tint[:,:,None]*np.array([.89,.81,.74])
    c=mix(c,[.29,.125,.095],.5*np.clip((abs(x)-.67)*1.42,0,1))
    g=np.sin(47*a+.41*np.sin(4*a)+5*r)*.14+np.cos(92*a-5*r)*.08+.07*np.cos(143*a+7*r)
    iris=(.79+g)*(.72+.47*G(r-.414,.13))
    rings=mix(iris[:,:,None]*np.array([.056,.104,.11]),[.233,.12,.034],(.52+g)*G(r-.269,.098))
    c=mix(c,[.012,.011,.01],(.609-r)*64)
    c=mix(c,rings,(.532-r)*35)
    c=mix(c,[.002,.003,.004],(.265+.015*g-r)*68)
    c*=np.clip(.57-.98*z,.22,1.)[:,:,None]
    gleam=G(np.hypot(x+.186,z-.132),.068)+.68*G(np.hypot(x+.08,z-.155),.027)
    c=mix(c,[1.,.992,.921],1.7*gleam)
    c+=G(np.hypot(x-.271,z+.19),.045)[:,:,None]*.16
    data=np.concatenate((np.sqrt(np.clip(c,0,1)),(.216+.117*(r>.63))[:,:,None]),axis=2)
    data[-57:,:56,:]=[1,1,1,.662]
    write_map('Iris_C',data)
irises()
face_atlas()
