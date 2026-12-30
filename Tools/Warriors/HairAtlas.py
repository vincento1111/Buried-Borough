"""Fibre atlas for the playable hair. One row per density range.
UVs follow the comb from root to tip. Width is across the lock. All
maps are generated together so colour, cutout and tangent detail line up.
"""
from pathlib import Path
import numpy as np
import struct
from math import tau

cache=Path(__file__).resolve().parents[2]/'Borough'/'Saved'/'Hair'
cache.mkdir(exist_ok=True,parents=True)
W,H=256,1024
rng=np.random.default_rng(744311)
clip=lambda q:np.clip(q,0.,1.)
def fade(t):
    x=clip(t)
    return x*x*(3.-2.*x)

def bundle(index):
    # The first tile sits on the skull. The next five form the base layers.
    # Split locks, thin groups and isolated flyaways get independent masks.
    base=index==0
    full=index<6
    split=6<=index<11
    dust=index>=14
    wisp=index>=11
    n=(236 if base else 139 if full else 77 if split else 39 if not dust else 11)
    bundles=10 if full else 6 if split else 4 if not dust else 3
    x=np.arange(W)[None,:]+.5
    y=(np.arange(H)+.5)/H
    t=clip((y-.016)/.968)
    # Comb centre and subordinate crossings are continuous in V.
    wave=(.011 if base else .025 if full else .052)*np.sin(t*tau*.89+index*2)
    s=np.linspace(.09,.91,bundles)+rng.uniform(-.026,.026,bundles)
    if base:s=np.linspace(.015,.985,bundles)
    bend=rng.uniform(-.065,.065,bundles)
    skew=rng.uniform(-.062,.062,bundles)
    tilt=rng.uniform(.6,.972,bundles)
    if full:tilt+=.052
    c=np.zeros((H,W),np.float32)
    alpha=np.zeros_like(c)
    height=np.zeros_like(c)
    # Deep fibres below the surface keep the mass intact at the game's
    # standard orbit distance, even when separate strands fall below 1px.
    if full or split:
        shape=fade((t-.05)/.21)*.13+.87
        shape*=1-(.24 if full else .44)*fade((t-.58)/.44)
        core=abs(x/W-.5-wave[:,None])/shape[:,None]
        body=fade((.467-core)*12) if full else fade((.29-core)*10)*.71
        alpha[:]=1. if base else body*fade((1-t[:,None])/(.495 if full else .65))*fade(t[:,None]/.225)
        c[:]=.295 if full else .253
        height[:]=alpha*.21
    rr=np.arange(H)[:,None]
    offset=np.arange(-7,8)
    for i in range(n):
        k=rng.integers(bundles)
        start=rng.uniform(-.06,.154 if full else .217)
        stop=min(.998,tilt[k]+rng.uniform(-.13,.089))
        if base:start,stop=-.7,1.6
        if i%9==0 and not base:stop=rng.uniform(.87,.998)
        life=(t-start)/(stop-start)
        thick=fade((1-life)/rng.uniform(.09,.38))*fade(life/.09)
        seed=rng.random()*tau
        center=s[k]+bend[k]*np.sin(t*tau*.72+seed*.12)+skew[k]*t
        spread=(.058 if full else .051 if split else .057)
        u=center+wave+rng.normal(0,spread)*(1-.36*fade(t))
        u+=rng.normal(0,.026)*np.sin(seed+t*tau*rng.uniform(.45,1.35))
        u+=rng.normal(0,.034)*t+.0033*np.sin(seed+t*tau*2.7)
        if i%9==0:u+=.067*np.sin(2.7*t+seed)
        # A few fibres separate at the tips. Avoid any clipped outer edge.
        p=((.5+.484*np.tanh((u-.5)*2.43)) if not base else u)*W
        rad=rng.uniform(.73,2.17)*(1.45 if wisp else 1.)*thick
        q=p.astype('i')[:,None]+offset
        dx=q+.5-p[:,None]
        coverage=clip(rad[:,None]+.48-abs(dx))*clip(thick[:,None]*7)
        q%=W
        root=rng.uniform(.22,.91)+.078*np.cos(k*1.93)
        pigment=root*(.87+.13*np.sin(5.1*t+seed)+.057*np.cos(17*t+seed))
        cross=1-.18*abs(dx)/(rad[:,None]+.12)
        coat=coverage*rng.uniform(.68,1.)
        c[rr,q]=c[rr,q]*(1-coat)+pigment[:,None]*cross*coat
        height[rr,q]=height[rr,q]*(1-coverage)+coverage*(.44+root*.31+.24*cross)
        alpha[rr,q]=1-(1-alpha[rr,q])*(1-coverage)
    if not base:
        alpha*=fade(t[:,None]/.028)*fade((1-t[:,None])/.025)
        alpha*=fade((.489-abs(x/W-.5))*85)
    # A second scale of channels and the dark root grade survive minification.
    flow=x/W-wave[:,None]
    ribbon=.91+.168*np.cos(50*flow+np.cos(t[:,None]*3.6+index))+.123*np.sin(flow*103+t[:,None]*1.3)
    level=(.62+.38*fade(t/.28))*(1+.11*fade((t-.64)/.36)) if not base else np.ones(H)
    v=(.086+1.013*c)*level[:,None]*ribbon
    if base:v*=.79
    # Leave pigments under transparent texels to prevent black edge bleed.
    v=np.where(alpha>.08,v,.447)
    rgb=clip(np.stack([v*1.062,v*(.953+.065*t[:,None]),v*(.88+.113*t[:,None])],2))
    color=np.concatenate([rgb**(1/2.2),alpha[:,:,None]],axis=2)
    h=height*.53+c*.89+.12*ribbon
    h=(h*2+np.roll(h,1,1)+np.roll(h,-1,1))*.25
    dy,dx=np.gradient(h)
    normal=np.stack([-dx*2.64,-dy*1.2,np.ones_like(h)],axis=2)
    normal=normal/np.linalg.norm(normal,axis=2,keepdims=True)
    return color,normal*.5+.5

def bake():
    pigment=np.empty((2*H,8*W,4),np.uint8)
    normal=np.empty((2*H,8*W,3),np.uint8)
    for i in range(16):
        row,col=divmod(i,8)
        c,n=bundle(i)
        mask=c[:,:,3]>.32
        assert np.isfinite(n).all() and mask.mean()>.032
        print('Fibre strip',i,'cutout coverage',round(mask.mean(),3))
        for dst,source in ((pigment,c),(normal,n)):
            dst[row*H:(row+1)*H,col*W:(col+1)*W]=np.rint(255*source)
    for suffix,data in [('C',pigment),('N',normal)]:
        h,w,d=data.shape
        channels=[2,1,0,3][:d]
        header=struct.pack('<BBB9xHHBB',0,0,2,w,h,8*d,40 if d==4 else 32)
        (cache/('Strands_'+suffix+'.tga')).write_bytes(header+data[:,:,channels].tobytes())

if __name__=='__main__':bake()
