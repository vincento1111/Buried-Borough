"""Original costume meshes for the Borough. Blender 4.2, centimetres, facing -Y."""
from math import sin, cos, pi, tau, radians, sqrt
import bpy, json, random
from mathutils import Vector as V, Matrix, Euler
from mathutils.bvhtree import BVHTree
import numpy as np
import struct
from pathlib import Path

folder = Path(__file__).parent

def bake_crevices(data,occluders=None):
    """Local occlusion in bind space. Surface details stay attached during animation."""
    tree = BVHTree.FromPolygons(vertices,faces if occluders is None else occluders)
    rays=[]
    for i in range(24):
        z=2*(i+.5)/24-1
        angle=2.39996323*i
        radius=sqrt(1-z*z)
        rays.append(V((cos(angle)*radius,sin(angle)*radius,z)))
    shades=[]
    for v in data.vertices:
        p=v.co
        hits=0.
        for ray in rays:
            length=tree.ray_cast(p+ray*.12,ray,12)[3]
            if length is not None:
                hits+=1.-.4*length/12
        light=max(.39,min(1.,1.05-1.1*(hits/len(rays)-.32)))
        # A trace of road dirt along the boots and hems.
        light*=.77+.23*min(1,max(0,p.z/39))
        shades.append((light,light,light,1.))
    colors=data.color_attributes.new(name="Crevices",type='BYTE_COLOR',domain='CORNER')
    for loop in data.loops:
        colors.data[loop.index].color=shades[loop.vertex_index]

def make_surface_map():
    """Seamless grain for the shared colour and roughness inputs. One tile per metre."""
    n=512
    noise=np.random.default_rng(42)
    def layer(size):
        v=noise.normal(0,1,(size,size))
        scale=np.arange(n)*size/n
        a=scale.astype(int)
        b=(a+1)%size
        t=scale-a
        t=t*t*(3-2*t)
        w=v[:,a]*(1-t)+v[:,b]*t
        return w[a,:]*(1-t[:,None])+w[b,:]*t[:,None]
    rough=sum(layer(size)*amp for size,amp in [(7,.05),(19,.07),(55,.085),(110,.064),(260,.054),(512,.084)])
    for i in range(480):
        x,y=noise.integers(0,n,2)
        a=noise.uniform(-pi,pi)
        t=np.arange(noise.integers(2,32))
        rough[(y+t*sin(a)).astype(int)%n,(x+t*cos(a)).astype(int)%n]+=noise.uniform(-.26,.22)
    value=np.power(np.clip((.97+rough)/1.45,.04,1),1/2.2)
    data=(np.repeat(value[:,:,None],3,axis=2)*255).astype('uint8')
    (folder/'Grain.tga').write_bytes(struct.pack('<BBB9xHHBB',0,0,2,n,n,24,32)+data.tobytes())

make_surface_map()
PAL = {}
def dye(name, rgb, rough=.66, metal=0, light=.14):
    PAL[name] = (rgb, rough, metal, light)
    return name

black=dye("Obsidian","141622")
void=dye("Void","070910")
mail=dye("Chain","414659",.48,.3)
iron=dye("Iron","566173",.38,.42)
steel=dye("Silver","9DAFB1",.29,.5)
edge=dye("Edge","D8DCCB",.26,.52)
gold=dye("Gilt","D39D59",.29,.48)
brass=dye("Brass","896035",.45,.3)
leather=dye("Saddle","613529")
hide=dye("Cured","372328")
rust=dye("Russet","9A5034")
linen=dye("Bone","E0C89E")
bone=dye("Horn","B1946E")
red=dye("Wine","87263B")
flame=dye("Scarlet","CB4937")
blue=dye("Navy","243044")
pale=dye("Porcelain","E8E3CD",.38,.12)
violet=dye("Night","3C315B")
teal=dye("Viridian","215B59")
cyan=dye("Glass","5FCFD1",.24,.15,.46)
fire=dye("Amber","FF9D3A",.24,.1,3)
magic=dye("Star","6BE7FF",.24,.1,3)
skin=dye("Ochre","AD6644")
fur=dye("Wolf","756255")
darkfur=dye("Undercoat","453938")
green=dye("Moss","3E5A49")
velvet=dye("Blackberry","4D2030")

# Each mesh has its own palette, but uses the same skeleton.
def geom(col,joint,vv,ff):
    offset=len(vertices)
    vertices.extend(vv)
    for v in vv:
        weights.append(joint(v) if callable(joint) else {joint:1.} if type(joint)==str else joint)
    if col not in palette: palette.append(col)
    mi=palette.index(col)
    for f in ff:
        faces.append(tuple(i+offset for i in f))
        indices.append(mi)

def mix(a,b,t):
    t=min(1.,max(0.,t))
    if t<.001: return {a:1.}
    if t>.999: return {b:1.}
    return {a:1-t,b:t}
def torso(p):
    z=p[2]
    return mix("hips","spine",(z-97)/15) if z<115 else mix("spine","chest",(z-115)/15)

def rings(col,joint,rr,cap=True):
    n=len(rr[0]); end=(len(rr)-1)*n
    ff=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
        for i in range(len(rr)-1) for j in range(n)]
    if cap: ff += [tuple(reversed(range(n))),tuple(range(end,end+n))]
    geom(col,joint,[p for row in rr for p in row],ff)

def loft(col,joint,rows,n=12,x=0,y=0,fold=0,phase=0):
    rr=[]
    for z,a,b,*rest in rows:
        cx,cy=rest or (x,y)
        row=[]
        for i in range(n):
            angle=tau*i/n+phase
            k=1+fold*(-1 if i%2 else 1)
            row.append((cx+a*k*sin(angle),cy-b*k*cos(angle),z))
        rr.append(row)
    rings(col,joint,rr)

def band(col,joint,z,a,b,h=2,x=0,y=0,n=12):
    loft(col,joint,[(z-h/2,a-.38,b-.38),(z-h*.27,a,b),(z+h*.27,a,b),(z+h/2,a-.38,b-.38)],n,x,y)
def ball(col,joint,p,r,n=10):
    x,y,z=p; a,b,c=r if isinstance(r,tuple) else (r,r,r)
    loft(col,joint,[(z+c*k,a*sqrt(1-k*k),b*sqrt(1-k*k)) for k in (-.97,-.66,0,.66,.97)],n,x,y)
def path(col,joint,points,rad,n=7):
    points=list(map(V,points))
    rr=[]
    last=None
    for i,p in enumerate(points):
        direction=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        if last is None: last=V((1,0,0)) if abs(direction.x)<.8 else V((0,1,0))
        v=direction.cross(last).normalized()
        u=v.cross(direction).normalized()
        last=u
        r=rad[i] if isinstance(rad,(tuple,list)) else rad
        rr.append([p+r*(u*cos(tau*j/n)+v*sin(tau*j/n)) for j in range(n)])
    rings(col,joint,rr)
def line(col,joint,a,b,r,n=7):path(col,joint,[a,b],r,n)
def disc(col,joint,p,normal,r,h,n=16):
    line(col,joint,V(p)-V(normal)*h*.5,V(p)+V(normal)*h*.5,r,n)
def ring(col,joint,p,u,v,r,g,n=24):
    path(col,joint,[V(p)+r*(V(u)*cos(tau*i/n)+V(v)*sin(tau*i/n)) for i in range(n+1)],g,6)

def plate(col,joint,poly,ridge=(0,-1,0),rim=None,width=.38):
    # Faceted relief with a raised centre and a bound edge.
    pp=list(map(V,poly))
    center=sum(pp,V((0,0,0)))/len(pp)
    count=len(pp)
    if (pp[1]-pp[0]).cross(pp[2]-pp[1]).dot(V(ridge))<0: pp.reverse()
    geom(col,joint,pp+[center+V(ridge)],[(j,(j+1)%count,count) for j in range(count)])
    if rim: path(rim,joint,pp+[pp[0]],width,5)
def kite(col,j,p,a,b,sign=-1,rim=None):
    x,y,z=p
    plate(col,j,[(x-a,y,z),(x,y,z-b),(x+a,y,z),(x,y,z+b)],(0,sign*min(a*.48,1.4),0),rim)
def strap(col,j,points,w,border=None):
    pp=list(map(V,points)); vv=[]; ff=[]
    for i,p in enumerate(pp):
        d=pp[min(len(pp)-1,i+1)]-pp[max(i-1,0)]
        v=V((-d.z,0,d.x)).normalized()*w/2
        vv.extend([p-v,p+v])
        if i: ff.append((2*i-2,2*i,2*i+1,2*i-1))
    geom(col,j,vv,ff)
    if border:
        for i in range(2): path(border,j,vv[i::2],.27,5)

def crest(joint,point,normal,up,r,kind):
    # Raised heraldry in a local two dimensional plane.
    front=V(normal); up=V(up); right=up.cross(front)
    def p(a,b,d=0): return V(point)+r*(right*a+up*b+front*d)
    def gem(c,x,y,w,h,depth):
        plate(c,joint,[p(x-w,y,depth),p(x,y-h,depth),p(x+w,y,depth),p(x,y+h,depth)],front*(r*.07))
    if kind==0:
        ring(gold,joint,p(0,0),right,up,r*.62,r*.044)
        for a in range(8):
            t=tau*a/8
            line(gold,joint,p(.7*sin(t),.7*cos(t)),p(sin(t),cos(t)),(r*.065,.05),5)
        for s in (-1,1):
            path(gold,joint,[p(0,.37),p(s*.21,.24),p(s*.25,-.12),p(s*.39,-.24)],.075*r)
        line(gold,joint,p(-.38,-.24),p(.38,-.24),.06*r)
        ball(gold,joint,p(0,-.38),r*.09)
    elif kind==1:
        for k in range(3):
            x=(k-1)*.39
            gem(edge if k!=1 else gold,x,0,.16,.98 if k==1 else .66,.02)
    elif kind==2:
        for s in (-1,1):
            path(linen,joint,[p(0,-.8),p(.28*s,.12),p(.72*s,.45),p(.85*s,.87)],(.06*r,.1*r,.07*r,.1))
            line(linen,joint,p(.28*s,.12),p(.22*s,.68),(.07*r,.1))
    else:
        for s in (-1,1):
            path(gold,joint,[p(0,.99),p(s*.62,0),p(0,-.99)],r*.045)
        ring(gold,joint,p(0,0),right,up,.4*r,r*.038)
        gem(magic,0,0,.115,.5,.035)

P='hips'; C='chest'; H='head'
def lower(k):
    cloth=[blue,velvet,green,violet,slate][k]
    for s in (-1,1):
        a='l' if s==1 else 'r'
        thigh='thigh_'+a; shin='shin_'+a; foot='foot_'+a
        x=s*10
        def leg(p):return mix(shin,thigh,(p[2]-44)/14)
        loft([mail,black,hide,violet,hide][k],leg,[(43,5.5,6),(52,6,6.6),(59,6.8,7.3),(77,9,10),(91,9.3,10.6),(98,8,8.4)],12,x)
        # Wrapped boots with a separate sole, articulated toe cap and fitted shins.
        loft(hide,foot,[(.6,6.3,13,x,-5),(4,6.45,12.7,x,-4.6),(7,6.2,11.3,x,-3.9),(11,5.8,9,x,-2),(16,5.35,6.7,x,0)],12)
        loft(black,foot,[(0,6.1,14.1),(1.2,6.65,14.65),(3,6.7,14.65)],12,x,-6)
        shoe = [iron,leather,hide,brass,hide][k]
        loft(shoe,foot,[(3,6.72,7.66),(5,6.72,7.58),(7.7,6.1,6.7),(9,5.2,5.4),(9.8,3.1,3.3)],12,x,-13)
        path(hide if k in (1,2,4) else brass,foot,[(x+6.42*sin(i*pi/12),-11-7.9*cos(i*pi/12),7-.049*(i-6)**2) for i in range(-6,7)],.32,6)
        loft(leather if k in (1,2) else black,shin,[(9,5.4,6.15),(15,5.25,6.1),(22,5.9,6.7),(34,6.9,8.1,x,1.3),(46,5.8,6.6),(51,5,5.6)],12,x)
        greave=[steel,mail,brass,iron,leather][k]
        for z,r in [(15,5.8),(19,6),(36,7.3),(40,7.2)]:
            band(gold if k in (0,3) and z in (19,40) else hide,shin,z,r,r+1.4,1.65,x,y=.6)
        plate(greave,shin,[(x-5,-4,40),(x,-8,44),(x+5,-4,40),(x+4,-4.8,19),(x,-8,13),(x-4,-4.8,19)],(0,-4,0),brass if k!=1 else iron)
        line(gold if k in (0,3) else leather,shin,(x,-9.6,37),(x,-8,17),(.65,.14))
        ball(greave if k!=2 else leather,shin,(x,-4.5,49),(7,5.5,7.5))
        kite(gold if k!=1 else iron,shin,(x,-10,49),2.6,4)
        band(hide,thigh,58,7.7,8.1,3,x)
        if k==0:
            for i in range(3):
                z=63+i*7
                loft(iron if i%2==0 else steel,thigh,[(z,9.4,10.7),(z+2,9.4,10.9),(z+10,9,10.6)],12,x)
                band(brass,thigh,z+1,9.65,11,.95,x)
        elif k==1:
            for i in range(2): band(leather,thigh,72+i*5,9.5,10,2,x)
            if s==-1:
                for i in range(3):
                    y=-6+i*4
                    line(hide,thigh,(-18,y,64),(-19,y,78),1.85)
                    line(brass,thigh,(-19,y,78),(-19,y,82),1.28)
        elif k==2:
            for i in range(12):
                t=tau*i/12
                line(fur,shin,(x+6*cos(t),1+7*sin(t),42),(x+9*cos(t),1+10*sin(t),33+i%4),(2.65,.24),5)
    loft(black,P,[(84,16,10.9),(92,19,12),(104,15,10.8)])
    coats(k,cloth)

def coats(k,cloth):
    # Split, pleated overcoats. Weight the lower portions towards the moving leg.
    for sign in (-1,1):
        for s in (-1,1):
            leg='thigh_'+('l' if s>0 else 'r')
            hem=[61,70,65,33,36][k] + (6 if sign<0 else 0)
            if k==4 and sign<0: hem=67+s*4
            if k==1: hem += 11*s*sign
            def coat(p):
                return mix(P,leg,(95-p[2])/max(14,(96-hem)*1.25))
            vv=[]; ff=[]
            for row,t in enumerate((0,.28,.59,.9,1)):
                for j in range(9):
                    u=j/8
                    angle=.025+.11*t+u*1.52
                    if k==4 and sign<0: angle+=.78*t*(1-u)
                    ease=sin(pi*t)**.65
                    x=s*sin(angle)*(19.1+t*(7 if k!=3 else 14)+2.6*ease)
                    z=100+(hem-100)*t+((u*.8 if k!=3 else abs(u-.45))*18+(j%3)*1.1)*t**3
                    y=sign*cos(angle)*(13.5+t*6+2.2*ease+(j%2)*1.48)
                    vv.append((x,y,z))
                    if j and row:
                        q=row*9+j;ff.append((q-10,q-9,q,q-1))
            geom(cloth,coat,vv,ff)
            trim=[gold,rust,leather,linen,stitch][k]
            path(trim,coat,vv[-9:],.65,5)
            path(trim,coat,vv[::9],.5,5)
            if k==3:
                path(gold,coat,vv[2::9],.5,5)
                for j in [1,3,5,7]:ball(gold,coat,vv[-9+j],.9,6)

def body(k,form=None,covered=True):
    cloth=[blue,velvet,green,teal][k]
    body=[iron,hide,skin,violet][k]
    w=[1.09,.86,1.14,.91][k]
    m=gold if k in (0,3) else brass
    if form:form(k,body)
    else:loft(body,torso,[(93,18,11),(105,15*w,11),(115,15*w,10.6),(130,19*w,12.5),(140,21*w,13.4),(146,19*w,11),(151,10,8.5)],16)
    if covered:loft(black,C,[(142,9,9),(155,6.6,6),(163,6,6)],12)
    if k==0:
        for i in range(3):
            z=105+5*i
            loft(iron,torso,[(z,18,12.7),(z+3,18.3,12.8),(z+7,17.1,11.9)],16)
            band(brass,torso,z+1,18.5,12.92,1,n=16)
        loft(steel,torso,[(116,17.4,12.6),(121,19.5,13.5),(133,22.7,14.7),(143,22.8,13.8),(149,14,10)],16)
        for side in (-1,1):
            plate(iron,C,[(-17,side*10,142),(0,side*15.3,143),(17,side*10,142),(12,side*13.8,130),(0,side*15,118),(-12,side*13.8,130)],(0,side*3,0),gold,.69)
            for s in (-1,1):
                for i in range(3):
                    path(gold,C,[(s*(4+i),side*16.8,131-i),(s*(9+i*2),side*15,136-i),(s*(15+i*2),side*11,143-i)],(.6,.64,.18))
            crest(C,(0,side*17.9,134),(0,side,0),(0,0,1),8.6,0)
        loft(iron,C,[(144,20,13),(149,16,12),(154,14,12),(156,14,12)],16)
        band(gold,C,155,14.5,12.5,2,n=16)
    if k==1:
        for d in (-1,1):
            for i in range(4):
                z=109+6*i
                path(mail,torso,[(-14,d*7,z+5),(0,d*(13+i*.5),z),(14,d*7,z+5)],1.0,5)
                for x in (-9,-4,4,9):ball(brass,torso,(x,d*(13+.5*i-abs(x)*.25),z+abs(x)*.35),.72,6)
    if k==2:
        for s in (-1,1):
            if not form:ball(skin,C,(s*10,-8,136),(11.5,7.4,9.3),12)
            for i in range(3):
                path(green,C,[(s*(4+2*i),6,142),(s*(9+2*i),13,136),(s*(5+2*i),14,128)],1)
        for z in [110,115]:band(hide,torso,z,18,12.3,2)
    if k!=0:
        for d in (-1,1):
            strap(leather if k!=3 else teal,torso,[(-15,d*7,147),(-9,d*14,139),(0,d*16,126),(10,d*11.7,112),(15,d*8,105)],5.8,m)
            if k==1:
                strap(leather,torso,[(16,d*6,147),(8,d*14,137),(0,d*16.65,128),(-10,d*12,113),(-14,d*8,106)],4.6,brass)
            crest(C,(0,d*17,129),(0,d,0),(0,0,1),6,k)
    # Sashes, belt furniture, scabbard loops and a lidded purse.
    loft(cloth,torso,[(94,19.5,13.8),(99,19,14.5),(105,18.4,13.8),(109,17.6,12.2)],16)
    band(leather if k!=2 else hide,P,99.5,20,15,7,n=16)
    for z in [97,102]:band(m,P,z,20.3,15.2,1.1,n=16)
    for i in range(16):
        t=tau*i/16
        ball(m,P,(20*cos(t),15*sin(t),99.5),.85,6)
    for d in (-1,1):
        kite(m,P,(0,d*15.8,99.5),6,5,d,edge)
        kite(cloth,P,(0,d*17.7,99.5),3,3,d)
    for x in ([14,-12] if k==1 else [14]):
        loft(leather,P,[(85,4,3),(86,6,4),(96,6,4),(99,4,3)],8,x,11.5)
        loft(rust,P,[(92,6,4.6),(97,6.7,4.4),(100,4,3)],8,x,11.5)
        ball(m,P,(x,16,92),1.2)
    # Mantles are different from both the front and the chase camera.
    if k==1:
        # Bias-cut scarf. The folds hang lower on the chest and gather up
        # at the back, just inside the shoulder seam.
        for i in range(3):
            rr=[]
            for j in range(13):
                q=j/12; row=[]
                for n in range(48):
                    a=tau*n/48
                    fold=1.53*sin(pi*q)**.67+.26*cos(a*7+q*1.5+i)
                    rx=16.95-2.2*(i+q)+fold
                    ry=15.81-1.42*(i+q)+fold
                    height=141.5+3.81*i+5.51*q+1.5*sin(a+.7*i)-4.5*max(0,cos(a))**3
                    row.append((rx*sin(a),.33-ry*cos(a),height))
                rr.append(row)
            rings([velvet,red,red][i],C,rr)
        for s in (-1,1):
            tail=[(s*7,15,148),(s*10,18,133),(s*9,19,112),(s*15,23,88),(s*22,29,60+13*s)]
            strap(red if s==1 else velvet,"drape",tail,10 if s==1 else 7,flame)
            for i in range(2):
                path(flame,"drape",[(s*19,28,69+s*13+3*i),(s*24,29,68+s*13+3*i)],.69)
        for x in (-8,8):ball(brass,C,(x,-12.84,144),1.03)
    if k==2:
        loft(darkfur,C,[(131,22,14),(143,34,19),(151,30,18),(157,15,13)],18,fold=.1)
        for level in range(3):
            for i in range(37):
                a=tau*(i+level*.4)/37
                u,v=sin(a),cos(a)
                z=151-level*5+random.uniform(-1.6,1.6)
                length=random.uniform(8,15)+3*v
                path(random.choice([fur,fur,darkfur,bone] if level==0 else [fur,darkfur,fur]),C,
                    [(u*19,v*13,z+2),(u*(31+level),v*(18+level),z-3),
                     (u*random.uniform(31,39)+2,v*random.uniform(21,27),z-length)],
                    (2,random.uniform(3.1,5),.14),5)
        for d in (-1,1):
            for i in range(9):
                x=(i-4)*3
                line(linen,C,(x,d*(21-abs(x)*.32),139+abs(x)*.26),(x*.78,d*19,127+abs(x)*.94),(1.6,.15))
            kite(green,C,(0,d*23,133),5,7,d,gold)
    if k==3:
        for s in (-1,1):
            for d in (-1,1):
                strap(linen,torso,[(s*12,d*8,150),(s*11,d*13,136),(s*9,d*14,120),(s*6,d*14,104)],6,gold)
            strap(teal,"drape",[(s*14,10,149),(s*16,16,130),(s*14,18,102),(s*21,24,71),(s*24,28,36)],9,gold)
            kite(gold,"drape",(s*24,28.5,37),5,10,1)
            kite(magic,"drape",(s*24,30,37),1.7,5,1)
        loft(teal,C,[(140,20,13),(146,22,16),(150,15,13),(155,12,10)],16,fold=.06)
        band(gold,C,154,13,11.5)
        for i in range(7):
            x=(i-3)*6
            plate(violet,C,[(x*.6-4,9,141),(x*1.6,13,167-abs(x)*.34),(x*.6+4,10,141)],(0,4,1),gold,.58)
        crest(C,(0,19,126),(0,1,0),(0,0,1),13,3)

def arms(k):
    for s in [-1,1]:
        a='l' if s==1 else 'r'
        upper='arm_'+a; fore='fore_'+a; hand='hand_'+a
        x=25*s
        core=[mail,velvet,skin,teal,flax][k]
        metal=[steel,mail,leather,gold,hide][k]
        def sleeve(v):return mix(fore,upper,(v[2]-106)/12)
        scale=[1,.84,1.16,.83,1.01][k]
        loft(core,sleeve,[(104,5.2,5.5,x,0),(111,5.4,6.2,x,0),(124,7*scale,8*scale,24*s,-.6),(132,6.4*scale,7*scale,23*s,0),(139,8*scale,8.6*scale,22*s,0),(147,6,6.5,21*s,0)],12)
        loft(core,fore,[(82,4.2,4.5),(95,6.6*scale,6.9*scale),(103,6.7*scale,7*scale),(111,5.6,5.8)],12,x)
        if k==0:
            for i in range(3):
                z=121+8*i
                loft(iron if i!=2 else steel,upper,[(z,9+i*1.2,10.5+i*1.8),(z+5,9+i*1.3,11.4+i*1.3),(z+11,7+i,8+i),(z+14,4+i,6+i)],12,x)
                band(gold,upper,z+1.6,9.5+i*1.2,11.2+i*1.8,1.8,x)
            for d in (-1,1):
                for i in range(3):ball(gold,upper,(x+(i-1)*5,d*(14-abs(i-1)*1.3),141),1.04)
            kite(gold,upper,(x,14.5,141),3,6,1)
        if k==1:
            for i in range(3 if s==1 else 1):
                z=126+i*6
                loft(mail if i%2==0 else hide,upper,[(z,8+i,9+i),(z+6,8+i,10+i),(z+10,5,8)],12,x)
                band(brass,upper,z,8.7+i,9.7+i,1,x)
        if k==2:
            for i in range(3): band(green if i<2 else hide,upper,118+4*i,8.35,9.3,2,x)
        if k==3:
            for i in range(3):
                z=125+i*6
                plate(gold if i==2 else violet,upper,[(x-s*7,9,z),(x+s*7,10,z-3),(x+s*(12+i),1,z+15),(x+s*7,-10,z-3),(x-s*7,-9,z)],(s*3,0,4),gold,.65)
        # Separate elbow cup, vambrace, knuckle plates and fingers.
        ball(metal if k in (0,1) else hide,fore,(x,1.6,111),(6.6,7.1,6.8))
        loft([iron,leather,hide,violet,hide][k],fore,[(82,4.7,5.5),(87,5,5.9),(101,7.8,8.5),(106,7.2,7.65)],12,x)
        for z in [84,92,102]:
            r=5.43+(z-84)*.159
            band(gold if k in (0,3) else rust,fore,z,r,r+.7,2.1,x)
        for j in range(4):
            t=j*pi/2
            line(metal,fore,(x+sin(t)*5.35,cos(t)*6,86),(x+sin(t)*7.82,cos(t)*8.55,102),(.42,1.1))
        ball(hide,hand,(x,-1,78),(5.4,6.4,7.8))
        for i in range(4):
            z=73+i*3
            path(metal if k==0 else leather,hand,[(x+s*4,1,z),(x+s*4.2,-4,z),(x,-6,z),(x-s*3,-4,z)],1.72,6)
        line(leather,hand,(x-s*4,-1,82),(x-s*4,-6,77),2.1)

def head(k):
    loft(void,H,[(153,7,7),(157,8.5,10),(167,9.3,11),(174,8.3,9),(178,5,6)])
    if k==0:
        loft(iron,H,[(153,10,10),(159,11,12),(170,11.8,12.5),(176,10,10.6),(180,6,6),(182,1.8,2)],16)
        # Neck lames and the flared tail of the sallet.
        for i in range(3):
            z=155+i*4
            loft(steel,H,[(z,12,12,0,4),(z+3,11.4,12.5,0,2.4),(z+6,10.9,11.9,0,1.8)],16)
            band(brass,H,z,12.4,12.6,1,0,4,16)
        plate(steel,H,[(-10,-8,166),(0,-14,165),(10,-8,166),(9,-8,155),(0,-14,150),(-9,-8,155)],(0,-5,0),brass,.55)
        for s in (-1,1):
            plate(black,H,[(s*11,-7,170),(0,-14,168),(0,-15,165),(s*10,-8,166)],(0,-.8,0))
            line(fire,H,(s*2,-15.1,166.3),(s*7,-11,167.5),(.53,.19))
            for i in range(3): line(black,H,(s*(3+i*2),-16+i*1.35,162),(s*(3+i*2),-15+i*1.4,157),.45)
            disc(gold,H,(12*s,0,168),(1,0,0),3.1,2.3)
            path(gold,H,[(0,-14,168),(s*9,-10,170),(s*12,0,170),(s*9,8,171),(0,13,170)],.9)
        path(gold,H,[(0,-16,163),(0,-13,174),(0,-6,181),(0,6,182),(0,11,173),(0,14,165)],(1.1,1.7,1.7,1.4,.95,.27))
        band(gold,H,182,4,4,4)
        for i in range(13):
            x=random.uniform(-3.3,3.3)
            path(red if i%3 else flame,H,[(0,1,182),(x,-1,190),(x,8,193+random.random()*3),(x,17,190),(x*.8,24,181),(x,23+random.random()*3,165+random.random()*11)],(1.8,2,2.4,2,1.6,.15),5)
    elif k==1:
        loft(velvet,H,[(149,14,13,0,4),(156,13.2,15,0,3),(168,13,14,0,1),(176,11,12),(181,8,9,0,1),(185,2,4,0,5)],16,fold=.052)
        plate(void,H,[(-10,-10,157),(-9,-13,170),(0,-15,175),(9,-13,170),(10,-10,157),(0,-15,151)],(0,-3,0),red,.74)
        for s in (-1,1):
            path(red,H,[(s*12,0,152),(s*11,-12,162),(s*9,-14,171),(0,-17,175)],(1.9,1.35,1.4,1.2))
            line(fire,H,(s*1.7,-17.4,164.6),(s*7.4,-15.3,166.3),(.48,.22))
            plate(iron,H,[(s*10,-13,165),(0,-18,162),(0,-19,152),(s*7,-14,156)],(0,-1.7,0),brass)
            path(rust,H,[(0,8,184),(s*8,12,174),(s*9,14,166),(s*9,15,157)],.38)
        kite(brass,H,(0,-19,162),2.1,7)
        crest(H,(0,17,164),(0,1,0),(0,0,1),5,1)
    elif k==2:
        loft(darkfur,H,[(153,11,12),(164,11.5,12.3),(174,10.7,11),(179,7,9),(181,3,4)],14)
        loft(bone,H,[(167,11.8,13),(172,12.5,12.8),(178,10,11.6),(182,4,5)],14)
        for s in (-1,1):
            p=[(s*8,0,173),(s*16,0,180),(s*23,-2,186),(s*29,1,196),(s*29,3,206),(s*26,3,213)]
            path(bone,H,p,(4.3,3.6,2.8,1.9,1,.08))
            path(linen,H,[p[1],(s*17,-3,190),(s*14,-6,198)],(2.4,1.38,.05))
            path(linen,H,[p[2],(s*29,-4,188),(s*37,-6,198)],(1.9,1.24,.05))
            path(linen,H,[p[3],(s*35,4,199),(s*40,6,207)],(1.34,.9,.05))
            line(gold,H,(s*12,0,177),(s*14,0,179),4.3)
            plate(linen,H,[(0,-14,173),(s*10,-9,171),(s*14,-9,164),(s*10,-8,153),(s*6,-12,159),(0,-16,161)],(0,-3,0))
            kite(void,H,(s*6,-15,165),4.4,3.3)
            kite(fire,H,(s*6,-17,165),.58,1.8)
            path(linen,H,[(s*8,-11,162),(s*7,-15,155),(s*5,-17,151)],(2,1.6,.1))
            for i in range(4):
                x=s*(4+i*2)
                path(hide,H,[(x,8,170),(x,13,159),(x,18,142+i*3)],(2.7,2.2,1.2))
                ball(brass,H,(x,18,142+i*3),1.9)
        kite(linen,H,(0,-16,163),4.6,12)
        kite(black,H,(0,-19,157),1.6,3)
    else:
        loft(teal,H,[(154,10,11),(163,10,12),(176,9,11),(181,5,6)],16)
        plate(pale,H,[(-9,-7,170),(0,-13,176),(9,-7,170),(7,-10,160),(0,-13.7,152),(-7,-10,160)],(0,-4,0),gold,.52)
        for s in (-1,1):
            line(void,H,(0,-15.6,164),(s*8,-10.8,168),(.87,.29))
            line(magic,H,(s*2,-15,165),(s*6,-12.7,167),(.46,.19))
            line(gold,H,(s*8,-6,162),(s*13,1,185),(1.6,.1))
            disc(gold,H,(s*10,1,166),(1,0,0),3,2)
            line(gold,H,(s*11,0,164),(s*13,-2,154),.36)
            ball(cyan,H,(s*13,-2,153),(1.1,1.1,2.6))
        kite(gold,H,(0,-16,171),2.6,11)
        kite(magic,H,(0,-17,171),1.3,5)
        for r in (19,22):ring(gold,H,(0,15,177),(1,0,0),(0,0,1),r,.72,40)
        for i in range(-5,6):
            a=i*pi/9
            def q(r):return (r*sin(a),15,177+r*cos(a))
            line(gold,H,q(18),q(34 if i%2==0 else 28),(1.86,.04))
            ball(cyan,H,q(20.3),1.2)
        crest(H,(0,16,175),(0,1,0),(0,0,1),13,3)

def weapons(k):
    j="shield"
    # Local +X is the shield face. Keep the centre of mass near the left forearm.
    r=[28,18,29,25][k]
    z=82
    line(hide,j,(25,-1,72),(25,-1,90),1.8)
    for h in (72,90):line(iron,j,(25,-1,h),(34,-1,h),1.6)
    if k==0:
        pts=[(33,-26,112),(33,-13,109),(33,0,116),(33,13,109),(33,26,112),
             (33,24,78),(33,15,61),(33,0,43),(33,-15,61),(33,-24,78)]
        plate(blue,j,pts,(5,0,0),gold,1.35)
        for s in (-1,1):
            path(steel,j,[(33,s*22,105),(34,s*19,79),(34,s*12,63),(33,0,49)],1)
            for i in range(4):ball(gold,j,(34,22*s,84+6*i),1)
        line(gold,j,(38,0,73),(34,0,48),(1.4,.2))
    else:
        if k!=3:
            disc(hide,j,(33,0,z),(1,0,0),r,4,24)
            if k==2:
                for i in range(-4,5):
                    a=i*6; h=sqrt(r*r-a*a)-2
                    line(leather if i%2 else rust,j,(34,a,z-h),(34,a,z+h),3.15,8)
            else:disc(mail,j,(35,0,z),(1,0,0),r-1,2,16)
        for rad in ([r-7,r,r*.49] if k==3 else [r,r-3]):
            ring(gold if k!=2 else iron,j,(36,0,z),(0,1,0),(0,0,1),rad,1.2 if rad==r else .6)
        for i in range(12):
            t=tau*i/12
            ball(gold if k!=3 else magic,j,(37,(r-1.6)*sin(t),z+(r-1.6)*cos(t)),1.08,7)
        if k==2:
            disc(iron,j,(37,0,z),(1,0,0),12,2.3)
            ball(mail,j,(38,0,z),(4,10,10))
    crest(j,(42 if k==2 else 38.8,0,z+4 if not k==2 else z),(1,0,0),(0,0,1),[18,12,10,21][k],k)
    j="sword"
    line(hide,j,(-25,15,78),(-25,-14,78),1.67)
    for i in range(9):line(brass,j,(-25,12-i*2.7,78),(-25,12.65-i*2.7,78),1.73)
    ball(gold,j,(-25,16,78),(2.6,3.6,2.6))
    if k==2:
        # A leaf-shaped hunting sword for this outfit.
        path(brass,j,[(-25,-14,66),(-25,-11,78),(-25,-14,90)],(1,2.4,1))
        rings(steel,j,[[(-25+x,y,78+h) for x,h in [(-w*.4,0),(0,-w),(w*.4,0),(0,w)]]
          for y,w in [(-12,3),(-32,2.6),(-70,4),(-83,3),(-98,.04)]])
        line(gold,j,(-26.4,-12,78),(-26.3,-70,78),(.63,.14))
    else:
        for s in (-1,1):
            path(gold,j,[(-25,-11,78),(-25,-11,78+s*6),(-25,-15,78+s*13)],(2.14,1.6,.54))
        ball(cyan if k==3 else brass,j,(-25,-12,78),3.45)
        shape=[(-9,0,1.8),(-17,0,3.7),(-24,0,2.8),(-61,0,2.4),(-83,0,1.8),(-98,0,.03)]
        if k==1:shape=[(-12,0,2.7),(-48,0,3),(-66,2,3.6),(-72,6,3),(-81,10,.03)]
        if k==3:shape=[(-11,0,1),(-32,0,5),(-40,0,3),(-60,0,3.7),(-94,0,.02)]
        rr=[]
        for y,bend,w in shape:
            rr.append([(-25+x,y,78+bend+h) for x,h in [(-w*.38,0),(0,-w),(w*.38,0),(0,w)]])
        rings(cyan if k==3 else steel,j,rr)
        for s in (-1,1):
            path(magic if k==3 else edge,j,[(-25,y,78+b+s*w) for y,b,w in shape],.23,4)
            line(gold if k!=3 else magic,j,(-25+s*1.21,-19,78),(-25+s*.86,-58,78),(.48,.15))

def arsenal():
    # Hand props share the animated grip, so switching kit preserves every look.
    for j in ('axe','hammer'):
        line(hide,j,(-25,22,78),(-25,-74,78),2.02)
        ball(brass,j,(-25,22,78),(2.7,3.5,2.7))
        for y in range(-19,22,3):
            disc(brass,j,(-25,y,78),(0,1,0),2.17,.76,9)
    j='hammer'
    line(iron,j,(-25,-38,78),(-25,-72,78),2.5)
    for y in (-37,-44,-51,-59,-61,-78):disc(gold,j,(-25,y,78),(0,1,0),2.91,1)
    for s in (-1,1):
        loft(iron,j,[(78+s*z,r,r) for z,r in [(0,10),(5,8),(10,6),(15,9),(20,9),(22,7)]],8,-25,-70)
        for z,r,c in [(4,9.3,gold),(14,9,brass),(20,9.3,steel)]:band(c,j,78+s*z,r,r,1.4,-25,-70,8)
        disc(brass,j,(-25+s*9,-70,78),(1,0,0),4,2,8)
        disc(red,j,(-25+s*10,-70,78),(1,0,0),2.3,1,6)
    line(steel,j,(-25,-77,78),(-25,-87,78),(3.8,.1),6)
    # Horn-tipped recurve with a brass belly and wrapped riser.
    j='bow'
    line(hide,j,(25,-1,64),(25,-1,92),2.15)
    for s in (-1,1):
        curve=[(25,y-1,78+s*z) for y,z in [(0,8),(-3,18),(-2,29),(3,43),(12,55),(17,63),(15,69),(13,72)]]
        path(leather,j,curve,(2.3,2.8,2.5,2,1.7,1.34,1,.6),9)
        path(gold,j,[(x,y-r,z) for (x,y,z),r in zip(curve,(2.1,2.5,2.35,1.9,1.52,1.2,.9,.45))],.48)
        path(bone,j,curve[-3:],(1.61,1.25,.25))
        for z in [3,6,9,11]:
            disc(brass,j,(25,-1,78+s*z),(0,0,1),2.35,.86)
        ball(gold,j,curve[1],(2.95,2.9,3.8))
        disc(teal,j,curve[1],(1,0,0),1.81,6.1,8)
    j='axe'
    line(leather,j,(-25,-12,78),(-25,-66,78),2.16)
    for i in (-16,-35,-42,-58,-65):
        disc(brass,j,(-25,i,78),(0,1,0),2.54,2)
    for s in (-1,1):
        plate(iron,j,[(-25,-65,78),(-25,-74,78+s*13),(-25,-63,78+s*17),(-25,-48,78+s*15),(-25,-40,78+s*9),(-25,-55,78)],(3*s,0,0),steel,.82)
    line(iron,j,(-25,-66,78),(-25,-80,78),(2.4,.05))


exec((folder/'Motion.py').read_text(encoding="utf-8-sig"))
exec((folder/'Duelist.py').read_text(encoding="utf-8-sig"))
names=['Warden','Veil','Hunter','Oracle','Duelist']
for k,name in enumerate(names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.scale_length=.01
    scene.render.fps=30
    rig=build_rig()
    random.seed(885)
    vertices=[];faces=[];indices=[];weights=[];palette=[]
    lower(k)
    if k==4:
        arms(k); duelist()
    else:
        body(k); arms(k); head(k); weapons(k)
    arsenal()
    data=bpy.data.meshes.new(name)
    data.from_pydata(vertices,[],faces)
    data.update()
    bake_crevices(data)
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    for col in palette:
        mat=bpy.data.materials.new(col)
        mat.diffuse_color=tuple((int(PAL[col][0][i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
        data.materials.append(mat)
    for poly,idx in zip(data.polygons,indices): poly.material_index=idx
    # A non-overlapping UV set isn't required for solid pigments, but FBX needs tangent directions.
    uv=data.uv_layers.new(name='Surface')
    for poly in data.polygons:
        side=max(range(3),key=lambda j:abs(poly.normal[j]))
        for li in poly.loop_indices:
            p=vertices[data.loops[li].vertex_index]
            uv.data[li].uv=(p[(side+1)%3]/100,p[(side+2)%3]/100)
    for joint in parts:obj.vertex_groups.new(name=joint)
    for i,groups in enumerate(weights):
        for joint,value in groups.items():obj.vertex_groups[joint].add([i],value,'REPLACE')
    obj.parent=rig
    obj.modifiers.new(name='Skin',type='ARMATURE').object=rig
    if k==0: animate(rig)
    bpy.context.view_layer.update()
    print(name,len(vertices),"vertices,",len(faces),"faces")
    bpy.ops.export_scene.fbx(filepath=str(folder / (name+'.fbx')),
        object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=(k==0),
        bake_anim_use_nla_strips=False,bake_anim_use_all_actions=True,
        bake_anim_simplify_factor=0,mesh_smooth_type='FACE',axis_forward='-Z',axis_up='Y',colors_type='LINEAR')
(folder/'Pigments.json').write_text(json.dumps(PAL,indent=2))

