"""Original, deterministic outfit atlas. 1K per finish. Linear height in texels."""
from pathlib import Path
import numpy as np
from numpy import sin,cos,pi,sqrt
import struct
dst=globals().get('atlas_path',Path(__file__).parent/'Falcon')
dst.mkdir(exist_ok=True)
n=1024
y,x=np.indices((n,n),dtype='float32')
s,t=x/n,y/n
rng=np.random.default_rng(885)
clip=lambda f: np.clip(f,0,1)
def noise(w,h=None):
    h=h or w
    a=rng.standard_normal((h+1,w+1),dtype=np.float32)
    def grid(count):
        u=(np.arange(n,dtype='float32')+.5)*count/n
        i=u.astype('int32')
        f=(u-i).astype('float32')
        return i,f*f*(3-2*f)
    i,f=grid(w);j,g=grid(h)
    a=a[:,i]*(1-f)+a[:,i+1]*f
    return a[j,:]*(1-g[:,None])+a[j+1,:]*g[:,None]
def pulse(q,r):
    return clip(1-np.abs(q)/r)
def ridge(q):
    return np.abs((q+.5)%1-.5)
def score(seed,count):
    d=np.zeros_like(s)
    for k in range(count):
        a,b=rng.integers(0,n,2)
        q=rng.normal(seed,.55); length=rng.uniform(8,145)
        u=np.arange(-length/2,length/2,.48)
        v=np.sin(5*u/length)*rng.uniform(0,1.35)
        i=((a+cos(q)*u-sin(q)*v).astype(int))%n
        j=((b+sin(q)*u+cos(q)*v).astype(int))%n
        d[j,i]=rng.uniform(.26,1)*clip(2-4*abs(u)/length)
    return d+.35*(np.roll(d,1,1)+np.roll(d,1,0))
out=[np.empty((4*n,4*n,b),dtype='uint8') for b in (3,3,4)]
def paint(k):
    cloud=noise(6)*.55+noise(17)*.44+noise(42)*.28
    grit=noise(130)*.56+noise(300)*.44
    dust=noise(n)
    v=.69+.115*cloud+.065*grit+.035*dust
    h=cloud*1.6+grit*.22+.09*dust
    rough=.65+.06*cloud+.05*grit
    occ=.94+.055*cloud+.045*grit
    metal,glow,warm=0,0,.03*cloud
    u=x+noise(9)*1.3; w=y+noise(10)*1.4
    if k in (0,1,15):
        # Cold hammer pits, nicks with a burnished lip and flaking oxide.
        pit=clip((noise(74)+.62*grit+.2*dust-1.42)*2)
        oxide=clip((cloud*.85+.52*grit+.12*dust-1.22)*2.1)
        nick=score(1.58 if k==15 else -.5,380 if k==0 else 210)
        lip=np.roll(nick,2,axis=0)
        brush=noise(810,14)
        if k==15: pit*=.12; oxide*=.13; h*=.28
        v+=.06*brush-.38*pit-.32*oxide-.38*nick+.53*lip
        warm+=oxide*(-.59 if k==1 else .61)
        h+=-1.9*pit-1.65*nick+.5*lip+.13*brush+noise(84)*.34
        occ-=.34*pit+.24*nick
        rough=(.24 if k==15 else .36)+.08*cloud+.04*grit+.4*oxide+.19*pit-.12*lip
        metal=.79-.52*oxide-.18*pit
        if k==1:
            line=pulse(ridge((w+7*sin(u*.07))/58)-.09,.043)
            v-=line*.23; h-=line*.93
    elif k in (2,3):
        pebble=np.tanh(2.4*(noise(201)+grit*.39))
        cut=score(.68,95)
        crease=pulse(noise(24)+.14*grit,.12)
        h+=.43*pebble-.62*crease-1.05*cut
        v+=.087*pebble-.12*crease+.2*cut
        rough+=-.1+.09*pebble
        warm+=.08*pebble+.16*cut
        if k==3:
            a=ridge((u+w*.64)/183); b=ridge((u-w*.64)/183)
            joint=np.minimum(a,b); trough=pulse(joint,.06)
            twine=pulse(joint-.026,.012)*clip((sin((a+b)*58)-.05)*5)
            v+=.06-.22*trough+.58*twine; h+=3.8*np.sqrt(joint)-1.9*trough+twine
            occ-=.32*trough
    elif k in (4,5,7,12,13):
        # Fold shadows carry across mips, with individual warp and weft up close.
        ripple=noise(21,5)
        weave=sin(u*1.42)*cos(w*1.29)
        twill=sin((u+w)*1.18+weave)
        h+=ripple*3.1+.36*weave+.18*twill
        v+=.11*ripple+.082*weave+.045*twill
        rough+=.13
        trim=0
        if k==4:
            # Brocade. Mirrored arches and spearhead leaves.
            a=ridge(u/240)*2; b=(w/267-.25)%1
            arc=abs(b-.5)-.48*(1-a**.52)
            stems=pulse(abs(arc)-.027,.013)*(1-a**4)
            leaf=clip(16*(.34-abs(b-.50)-a*1.29))*clip(44*(a-.028))
            trim=stems+leaf+pulse(abs(b-.5)+abs(.76-a)*.64,.074)
        if k==5:
            a=ridge((u+w)/221); b=ridge((u-w)/221)
            trim=pulse(np.minimum(a,b)-.032,.012)+pulse(abs(a-.5)+abs(b-.5)-.148,.024)
            trim+=pulse(np.sqrt(a*a+b*b)-.093,.022)
        if k==12:
            sew=np.minimum(ridge((u+w)/128),ridge((u-w)/128))
            h+=np.sqrt(sew)*7-1.2*pulse(sew,.052)
            v+=.093-.22*pulse(sew,.065)
            occ-=.22*pulse(sew,.07)
        if k==13:
            rib=cos(u*.62+w*.11)
            braid=ridge((w+sin(u*.064)*8)/161)
            h+=.47*rib; v+=.089*rib; trim=pulse(braid-.079,.019)+.37*pulse(braid,.034)
        v+=trim*.48; h+=trim*1.34; warm+=trim*.18; rough-=.22*trim
    elif k==6:
        rings=[]
        for i in [0,.5]:
            a=ridge(u/44+i)*2.34; b=ridge(w/50+i)*2.78
            rings.append(pulse(np.sqrt(a*a+b*b)-.85,.263)**.47)
        links=np.maximum(*rings)
        h+=links*2.35; v=.19*v+links*(.8+.15*grit)
        occ*=.56+.44*links; metal=.62; rough-=.21*links
    elif k==8:
        wave=noise(25,6)
        comb=x+wave*6+sin(y*.036)*3
        strand=noise(520,25)[np.arange(n)[:,None],comb.astype(int)%n]
        lock=noise(94,13)
        v+=.145*lock+.15*strand+.081*wave
        h+=3*wave+1.6*lock+.58*strand
        rough+=.17; warm+=.06*wave
    elif k in (9,10):
        grain=noise(260,7); r=noise(45,5)
        layer=sin(x*.18+noise(8)*3+grain*.58+r)
        split=clip((grain+grit*.19-1.32)*2)
        v+=.098*layer+.081*r-.29*split
        h+=.52*layer+.72*r-.87*split
        warm+=.12*layer; rough-=.14 if k==9 else .024
    elif k==11:
        h*=.37; v=.744+.059*cloud+.034*grit+.028*dust
        warm=.04+.064*cloud; rough-=.14
    elif k==14:
        v=.77+.14*cloud; h*=.33; glow=.75+.21*cloud; metal=.23; rough=.18
    if 'emboss' in globals():
        v,h,rough,metal,warm,occ=emboss(k,u,w,cloud,grit,v,h,rough,metal,warm,occ)
    dy,dx=np.gradient(h)
    norm=.5/np.sqrt(1+dx*dx+dy*dy)
    region=np.s_[k//4*n:k//4*n+n,k%4*n:k%4*n+n]
    for buf,channels in zip(out,[(v*(1+warm),v,v*(1-warm)),(.5-dx*norm,.5+dy*norm,.5+norm),(occ,rough,metal,glow)]):
        for i,c in enumerate(channels):
            buf[region][:,:,i]=np.rint(255*(clip(c)**(1/2.2) if buf is out[0] else clip(c)))
    print('Finish',k,'done')
for i in range(16): paint(i)
for name,a in zip([globals().get('atlas_name','Falcon')+suffix for suffix in ('_C','_N','_ORM')],out):
    b=a.shape[-1]
    with (dst/(name+'.tga')).open('wb') as f:
        f.write(struct.pack('<BBB9xHHBB',0,0,2,n*4,n*4,b*8,40 if b==4 else 32))
        for row in a:
            f.write(row[:,[2,1,0,3][:b]].tobytes())
