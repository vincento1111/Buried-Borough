"""Generate three registered, tileable PBR atlases from centimetre-scale surface fields.
Each mesh selects a cell via UV0. Vertex colour holds the hand-picked tint and cavity.
"""
from pathlib import Path
import numpy as np
import struct
dst=Path(__file__).parent/'Source'
dst.mkdir(exist_ok=True)
rng=np.random.default_rng(11611)
n=1024
y,x=np.indices((n,n),dtype='float32')
def noise(s,t=0):
    t=t or s
    v=rng.normal(size=(t,s)).astype('float32')
    def coords(k):
        a=np.arange(n)*k/n
        i=a.astype(int)
        f=(a-i).astype('float32')
        return i,(i+1)%k,f*f*(3-2*f)
    a,b,u=coords(s)
    c,d,w=coords(t)
    h=v[:,a]*(1-u)+v[:,b]*u
    return h[c,:]*(1-w[:,None])+h[d,:]*w[:,None]
def ridges(k):
    # Distance to the nearest mineral fissure, with jittered grains.
    a=x*k/n
    b=y*k/n
    u,v=a.astype(int),b.astype(int)
    seeds=rng.uniform(.09,.91,(k,k,2)).astype('float32')
    p=q=x*0+12
    for i in [-1,0,1]:
        for j in [-1,0,1]:
            pts=seeds[(u+i)%k,(v+j)%k]
            d=((u+i+pts[:,:,0]-a)**2+(v+j+pts[:,:,1]-b)**2).astype('float32')
            p,q=np.minimum(p,d),np.minimum(q,np.maximum(p,d))
    return np.sqrt(q)-np.sqrt(p)

albedo=np.empty((2*n,2*n,3),dtype='uint8')
normal=np.empty((4*n,4*n,3),dtype='uint8')
masks=np.empty((2*n,2*n,3),dtype='uint8')
def encode(name,rgb):
    (dst/(name+'.tga')).write_bytes(struct.pack('<BBB9xHHBB',0,0,2,rgb.shape[1],rgb.shape[0],24,32)+rgb[:,:,::-1].tobytes())

def half(field):
    return field.reshape(n//2,2,n//2,2).mean(axis=(1,3))
def unit(v):
    return (np.clip(v,0,1)*255+.5).astype('uint8')
def tile(i,color,height,rough,metal=.01,glow=0,hue=None):
    row,col=divmod(i,4)
    def slot(arr):
        w=arr.shape[0]//4
        return arr[row*w:(row+1)*w,col*w:(col+1)*w]
    p=slot(albedo)
    b=slot(masks)
    for c in range(3):
        p[:,:,c]=unit(half(color+(hue[c] if hue is not None else x*0)))
        val=[rough,metal,glow][c]
        b[:,:,c]=unit(half(x*0+val))
    dy,dx=np.gradient(height)
    v=np.stack((-dx,dy,np.ones_like(dy)),axis=2)
    slot(normal)[:]=unit(.5+.5*v/np.linalg.norm(v,axis=2,keepdims=True))
    print("Baked",i,flush=True)

dust=noise(550)
broad=.46*noise(4)+.27*noise(9)+.16*noise(22)+.11*noise(37)
fine=.27*noise(32)+.28*noise(67)+.26*noise(153)+.15*noise(299)+.13*dust
chips=np.maximum(0,noise(145)-1.2)
gouge=np.maximum(0,noise(19,220)-1.4)
phase=y*(2*np.pi*39/n)+2.4*noise(2,7)+.63*noise(7,15)+.25*noise(19,26)
rings=(.5+.5*np.cos(phase))**5
fibers=.4*noise(3,125)+.45*noise(13,322)+.33*noise(51,500)
grain=.27*noise(6,42)+.72*fibers-.65*rings-.9*gouge
tile(0,.747+.23*grain+.065*dust,grain*.95+.095*dust,.69-.08*grain,0,0,(.07*broad,-.04*rings,-.088*rings))
seam=np.maximum(0,1-ridges(8)*35)**3*(.35+.65*np.clip(noise(6),0,1))
mineral=np.abs(noise(12)+.48*noise(37)+.19*noise(84))
rock=1.86*broad+1.01*fine+.23*mineral+.13*dust-2.2*seam-.54*chips
tile(1,.696+.159*broad+.14*fine+.071*mineral-.12*chips-.27*seam,rock,.70+.10*broad-.10*fine,.01,0,
     (.035*mineral+.067*broad,.024*mineral,-.04*broad))
tile(2,.73+.14*broad+.131*fine-.18*seam-.106*chips,rock*1.67,.88+.09*fine,0,0,(.04*broad,.013*broad,-.045*broad))
slate=.7*noise(98,19)+.41*noise(210,52)+.62*noise(29,6)
tile(3,.715+.095*slate+.16*broad-.09*seam,slate*.58+.91*fine-1.6*seam,.61+.12*broad,.03,0,(-.03*broad,.02*broad,.07*broad))
warp=np.cos(2*np.pi*121*x/n+.25*noise(12))
weft=np.cos(2*np.pi*121*y/n+.27*noise(14))
weave=warp*weft+.28*(warp+weft)
tile(4,.747+.084*weave+.084*broad+.053*fine,.48*weave+.1*dust,.91+.048*fine)
spots=np.maximum(0,noise(98)-1.79)
blush=.62*noise(5)+.19*noise(23,6)+.19*noise(55,17)
tile(5,.773+.074*blush+.049*dust+.22*spots,.071*dust-.08*spots,.422+.095*blush-.12*spots,.01,0,
     (.065*blush,-.13*blush+.12*spots,-.13*blush))
vein=(.5+.5*np.sin(.18*x+.18*abs(y-512)+noise(5)))**8
tile(6,.71+.14*vein+.158*broad,.36*vein+.22*fine,.52+.05*broad)
scratch=np.zeros_like(x)
for j in range(2050):
    dx,dy=rng.normal(size=2)
    t=np.linspace(0,rng.uniform(3,72),129)
    scratch[(rng.integers(n)+dy*t).astype(int)%n,(rng.integers(n)+dx*t).astype(int)%n]=np.sin(np.linspace(0,np.pi,len(t)))
iron=.38*noise(69)+.18*noise(167)+.07*dust-.6*scratch
tile(7,.702+.145*fine+.14*broad+.45*scratch,iron,.42+.103*broad+.062*fine-.22*scratch,.76-.17*broad)
tile(8,.731+.11*fibers+.043*dust+.1*broad,.94*noise(15,349),.8)
tile(9,.88+.08*broad+.08*fine,.09*fine,.27,.12,1)
pits=np.maximum(0,noise(96)-.95)
tile(10,.76+.129*broad-.2*pits+.1*fine,.49*fine-.8*pits,.82,0,0,(.06*broad,-.08*broad,-.14*broad))
tile(11,.68+.037*broad,.16*noise(36)+.9*noise(9)+.27*noise(18,33),.108+.045*broad,.18,.019)
oxide=np.clip((broad+.1*fine-.11)*1.61,0,1)
tile(12,.81-.12*oxide+.13*fine+.26*scratch,iron*.55+.21*oxide,.33+.38*oxide,.82-.58*oxide,0,
     (-.35*oxide,.081*oxide,.15*oxide))
tile(13,.79+.091*broad+.045*fine-.095*seam,.25*fine-.54*seam,.27+.1*broad,.02)
tile(14,.64+.24*grain+.14*broad,1.66*grain,.8)
tile(15,.64+.15*broad+.24*fine,1.8*fine,.87,0,0,(.15*broad,.096*broad,-.05*broad))
encode('T_Trades_Color',albedo)
encode('T_Trades_Normal',normal)
encode('T_Trades_RME',masks)
