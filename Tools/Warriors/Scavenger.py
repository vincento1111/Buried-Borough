"""Modular bell scavenger. The individual pivot frames match BoroughRig.cpp.
Run with the Blender 4.2 Python environment. Units are centimetres, +X faces forward.
"""
from pathlib import Path
src=Path(__file__).parent
# Share the costume geometry helpers without exporting the five player rigs.
helpers=(src/'Models.py').read_text(encoding="utf-8-sig").split("P='hips'; C='chest'")[0]
exec(helpers.replace('\nmake_surface_map()','\n'))
dst=src/'Scavenger'
dst.mkdir(exist_ok=True)
j='part'

def surface_maps():
    # Four UV quadrants for oil-tanned hide, woven wool, hammered iron and light.
    n=1024
    rng=np.random.default_rng(411)
    y,x=np.indices((n,n),dtype='float32')
    def grain(size):
        v=rng.normal(size=(size,size)).astype('float32')
        a=np.arange(n)*size/n
        i=a.astype(int)
        t=(a-i).astype('float32')
        t=t*t*(3-2*t)
        b=(i+1)%size
        w=v[:,i]*(1-t)+v[:,b]*t
        return w[i,:]*(1-t[:,None])+w[b,:]*t[:,None]
    pocks=grain(66)*.42+grain(125)*.38+grain(232)*.2
    mottling=grain(7)*.44+grain(24)*.29+grain(51)*.27
    grit=grain(610)
    weave=np.cos(.71*x+.24*np.sin(y*.6))*np.cos(y*.68)+.3*np.sin(.39*(x+y))
    scars=np.zeros_like(x)
    for i in range(1400):
        dx,dy=rng.normal(size=2)
        t=np.linspace(0,rng.uniform(3,62),100)
        xx=(rng.integers(n)+dx*t).astype(int)%n
        yy=(rng.integers(n)+dy*t).astype(int)%n
        scars[yy,xx]=np.sin(np.linspace(0,pi,len(t)))
    abrasion=scars+.36*np.roll(scars,1,1)
    leather=1.3*np.abs(pocks)+.39*grit-.9*abrasion
    metal=.58*pocks+.1*grit-.95*abrasion
    packed=np.zeros((n*2,n*2,4),dtype='float32')
    normal=np.zeros_like(packed)
    for i,h in enumerate([leather,weave+.18*grit,metal,x*0]):
        region=np.s_[i//2*n:(i//2+1)*n,i%2*n:(i%2+1)*n]
        p=packed[region]
        p[:,:,0]=.72+.122*mottling+.051*grit+.044*h+(.21 if i==2 else .13)*abrasion
        p[:,:,1]=(.63,.91,.39,.56)[i]-.17*abrasion-.08*mottling+.05*grit
        p[:,:,2]=(.045,.018,.65,.03)[i]+(.18*abrasion if i==2 else 0)
        p[:,:,3]=1 if i==3 else .047
        dx,dy=np.gradient(h)
        slopes=np.stack([-dy*.58,dx*.58,np.ones_like(h)],axis=-1)
        normal[region][:,:,:3]=slopes/np.linalg.norm(slopes,axis=2,keepdims=True)*.5+.5
        normal[region][:,:,3]=1
    def write(name,data):
        pixels=(255*np.clip(data,0,1)).astype('uint8')[:,:,[2,1,0,3]]
        (dst/name).write_bytes(struct.pack('<BBB9xHHBB',0,0,2,n*2,n*2,32,40)+pixels.tobytes())
    write('Weather.tga',packed)
    write('Weather_N.tga',normal)
surface_maps()

def stud(p,r=.82,col=gold):ball(col,j,p,r,7)
def seam(points,c=brass,r=.4):path(c,j,points,r,5)
def chest():
    loft(hide,j,[(-29,13,16),(-20,14,18),(-10,14,20),(6,17,23),(15,15,22),(22,12,16),(25,10,9)],18)
    # Overlapping chest scales hung from the harness. Each row has a raised rolled lip.
    for row in range(4):
        for i in range(-3,4):
            angle=i*.294
            def tile(t,z,o=0):
                return ((16.5+row*.58+o)*cos(angle+t),(20.2+row*.9+o)*sin(angle+t),row*7+z-16)
            face=[tile(-.139,1),tile(0,-.7),tile(.139,1),tile(.139,8),tile(-.139,8)]
            plate([leather,hide,leather,rust][(i+row*2)%4],j,face,(1.13,0,0),hide,.38)
            stud(tile(0,5.9,1),.68,brass)
    seam([(17,-17,16),(21,-9,4),(20,1,-6),(16.4,15,-18)],black,2.4)
    seam([(17.9,-17,16),(22,-9,4),(21,1,-6),(17.4,15,-18)],bone,.39)
    for s in [-1,1]:
        seam([(12,17*s,13),(2,19*s,21),(-12,16*s,15),(-17,11*s,-9)],leather,2.8)
        stud((14,s*17,13),1.26)
    # Small broken bell hangs from a short iron chain.
    for i in range(7):
        a=i/6
        ring(brass,j,(22,-8+6*a,9-9*a),(0,0,1),(cos(i*pi/2),sin(i*pi/2),0),1.06,.22,9)
    loft(gold,j,[(-6.5,3.8,3.8),(-5,3.8,3.8),(-4.3,3,3),(-1,2.5,2.5),(0,1.3,1.3)],10,22,-2)
    stud((22,-2,-7),1.23,iron)

def belt():
    loft(leather,j,[(-15,14,22),(-11,15,21),(0,16,20),(4,15,19)],16,fold=.035)
    band(hide,j,1,17,21,11,n=18)
    for h in [-3,5]:band(brass,j,h,17.4,21.5,1.1,n=18)
    for s in [-1,1]:
        ball(hide,j,(8,20*s,-2),(7.7,5.4,8.5))
        band(rust,j,1,8.1,5.72,5,8,20*s)
        stud((15.6,20*s,0))
    ring(gold,j,(18,0,1),(0,1,0),(0,0,1),4.8,1,8)
    seam([(19,0,-2),(19,0,4)],gold,.77)
    for i in range(3):stud((16-i*.8,7.5+i*3,1),.7,brass)

def mask():
    # The hood is pulled down over a hammered, beaked half mask.
    loft(velvet,j,[(-17,12,14),(-11,15,15),(3,16,15),(12,14,14),(18,9,10),(20,4,5)],16,-3,fold=.085)
    ball(void,j,(6,0,0),(11,12.5,14),14)
    for s in (-1,1):
        pp=[(10,12*s,-12),(13,12.5*s,-4),(14,12*s,5),(13,8*s,11),(11,0,16)]
        seam(pp,red,2.7)
        seam([(x+2.42,y,z) for x,y,z in pp],rust,.64)
        # Recessed amber eyes, brow, cheek plate and etched vents.
        seam([(16,s*2.7,2),(16.4,s*6.6,3.1),(14,s*9,3.5)],fire,.77)
        plate(iron,j,[(17,0,4),(15,s*11,6),(12,s*10,10),(16,0,12)],(1.7,0,0),brass,.55)
        plate(mail,j,[(18,0,.7),(15,11*s,2),(11,11*s,-5),(15,6*s,-12),(18,0,-14)],(1.8,s,0),steel,.52)
        stud((15.5,s*9.5,-1),.88,gold)
        for t in range(3):
            y=(3.1+t*2.08)*s
            seam([(19.6-t*.62,y,-3),(18.7-t*.92,y,-8+t*.75)],black,.55)
        ring(gold,j,(8,14*s,-9),(1,0,0),(0,0,1),2.65,.45,13)
    plate(brass,j,[(17,0,9),(19,-2.8,-1),(20,0,-13),(19,2.8,-1)],(4,0,0),gold,.36)
    seam([(13,0,13),(3,0,19),(-6,0,20),(-15,0,12)],rust,.56)
    stud((17.8,0,9),1.4,gold)

def scarf():
    for i in range(4):
        pts=[(16*cos(a),20*sin(a),-5+i*3.1+2.3*sin(a+.4*i)) for a in np.linspace(0,tau,22)]
        seam(pts,red if i%2 else velvet,3.64)
    seam([(18,-10,2),(20,-1,-1),(19,9,1)],flame,.62)
    for i in range(16):
        a=tau*i/16
        ball(darkfur if i%2 else fur,j,(16*cos(a)-4,20*sin(a),-4.9+1.5*sin(a*7)),(5.3,5.4,4.7),7)

def mantle():
    for i in range(-5,5):
        h=-37+sin(i*7)*4
        def strip(a,u):
            return (-4-.36*u+2.05*cos(a*pi),a*(3.52+u*.026),u)
        plate(red if i%3 else velvet,j,[strip(i,33),strip(i+1,33),strip(i+1,h+3),strip(i,h)],(-1,0,0))
        seam([strip(i,33),strip(i,0),strip(i,h)],velvet,.66)
        seam([strip(i,h+4),strip(i+1,h+7)],brass,.52)
    ring(brass,j,(-11,0,4),(0,1,0),(0,0,1),9,1.13,12)
    seam([(-12,-7,4),(-12,0,-8),(-12,7,4)],bone,1.24)

def guard(plate_mail=False):
    for i in range(3):
        h=i*5-6
        a,b=12.7-i*.7,13.4-i*.44
        loft(iron if plate_mail else [hide,leather,hide][i],j,[(h-3,a,b),(h,a+.75,b+.8),(h+6,a-1,b-2),(h+9,4,6)],12)
        band(steel if plate_mail else brass,j,h-1,a+.94,b+.93,1.6)
        for k in range(-2,3):stud(((a+1)*cos(.52*k),(b+1)*sin(.52*k),h+1),.77)
    if plate_mail:
        for i in [-1,0,1]:
            line(steel,j,(0,i*6,10),(-1,i*9,23-abs(i)*4),(3.1,.16),6)

def mailcoat():
    loft(iron,j,[(-22,13,21),(-15,16,23),(1,19,26),(14,18,26),(21,14,20)],14,fold=.025)
    for h in [-16,-10]:
        band(steel,j,h,17.8,24.5,4)
    for s in [-1,1]:
        plate(steel,j,[(19,0,15),(15,s*19,12),(18,s*18,-1),(20,0,-15)],(4,s*2,0),brass,.91)
        for t in range(4):stud((16+t*.92,s*(17-t*2.4),9-t*5),.97,gold)
    seam([(20,0,15),(23.6,0,3),(20,0,-13)],gold,1.18)

def club():
    line(hide,j,(-57,0,0),(43,0,0),(2.6,3.4),9)
    for t in range(-53,-27,4):disc(leather,j,(t,0,0),(1,0,0),2.95,2.8,9)
    for t in [-56,-27,6,14,36,41]:disc(brass,j,(t,0,0),(1,0,0),4.23,2.5,9)
    line(iron,j,(12,0,0),(38,0,0),(5,7.7),10)
    for k in range(6):
        a=tau*k/6
        pts=[(x,r*cos(a),r*sin(a)) for x,r in [(12,5),(20,12),(33,14),(40,7),(34,4)]]
        plate(mail,j,pts,(0,-sin(a)*2,cos(a)*2),steel,.86)
    ball(brass,j,(42,0,0),3.7)
    ring(brass,j,(-59,0,0),(1,0,0),(0,0,1),2.7,.76,9)

def leg():
    loft(black,j,[(-23,7,8),(-17,9,10),(0,10,10),(19,11,11),(23,8,7)],12,fold=.049)
    for z in [3,9]:band(hide,j,z,11.3,11.4,4)
    ball(iron,j,(5,0,-18),(8.3,8.5,9),9)
    seam([(12,-5,-16),(14,0,-20),(12,5,-16)],brass,.55)

def boot():
    loft(hide,j,[(-22,7,7),(-10,7,7),(8,9,9),(20,9,9),(23,7,7)])
    for z,r in [(-16,8),(-9,8.5),(9,10),(15,10.5)]:
        band(leather,j,z,r,r,3.8)
        stud((r,0,z))
    plate(mail,j,[(10,-5,14),(10,5,14),(9,4,-9),(8,0,-15),(9,-4,-9)],(2.5,0,0),brass,.6)

def toe():
    loft(void,j,[(-8,14,9),(-5,15,9.5),(-3,15,9.6)],12)
    loft(leather,j,[(-4,15,9.2),(1,14.4,9),(6,11,8,-2,0),(11,7,7,-5,0)])
    loft(mail,j,[(-4,7,9),(1,6.6,8.6),(5,5,6.7)],10,9,0)
    for s in [-1,1]:stud((6,s*8,1))

def sleeve():
    loft(velvet,j,[(-18,6,6),(-11,7.6,7.6),(6,9,9),(16,7,7)],12,fold=.055)
    for z in [-9,-3,3]:band(red,j,z,8.5,8.5,3.4)
    ball(hide,j,(0,0,-13),7.8)

def bracer():
    loft(hide,j,[(-16,5.6,5.6),(-5,6.3,6.3),(9,7.3,7.3),(16,6.9,6.9)])
    for i in range(4):band(iron if i%2 else mail,j,-10+6*i,6.83+i*.5,6.83+i*.5,6.5)
    for i in range(8):
        a=i*pi/4
        stud((8.4*cos(a),8.4*sin(a),8))
    band(brass,j,-13,7.1,7.1,2.4)
    band(leather,j,13,8.4,8.4,3.5)

def fist():
    ball(hide,j,(0,0,0),(7.2,6.4,8.1))
    for i in range(4):
        ball(leather,j,(4,0,i*3-5),(4.1,5.7,2.3),7)
        stud((8,1,i*3-5),.87,iron)

def longbow():
    line(hide,j,(0,0,-12),(0,0,12),2.6)
    for sign in (-1,1):
        limb=[(x,0,sign*z) for x,z in [(0,8),(3,21),(0,34),(-6,47),(-14,57),(-17,63),(-14,69),(-11,73)]]
        path(leather,j,limb,(3.2,3.8,3.3,2.7,2.1,1.8,1.3,.25),9)
        path(gold,j,[(x+v,y,z) for (x,y,z),v in zip(limb,(3,3.6,3,2.4,1.9,1.6,1.2,.3))],.62)
        path(bone,j,limb[-3:],(1.95,1.55,.32))
        ball(brass,j,limb[1],(4.3,4,4))
        for z in (4,8,11,14,16):disc(brass,j,(1,0,sign*z),(0,0,1),3.7,1.1)
        for side in (-1,1):
            stud((3,side*3.4,21*sign),1.6,fire)

def censer():
    line(hide,j,(0,0,-88),(0,0,57),(2.3,3.55),10)
    for z in [-87,-83,-67,-24,-10,15,32,38,47,51,55]:
        disc(brass if z%2 else gold,j,(0,0,z),(0,0,1),3.97,2.4)
    for s in (-1,1):
        seam([(0,0,49),(0,s*13,62),(0,s*14,75),(0,s*10,82),(0,s*6,88)],iron,2.4)
        seam([(1.5,0,50),(1.6,s*13,62),(1.6,s*14,75),(1.6,s*10,82)],gold,.99)
        stud((0,s*11,81),2.4)
    ring(gold,j,(0,0,69),(0,1,0),(0,0,1),11,1.1,12)
    ring(brass,j,(0,0,69),(1,0,0),(0,0,1),11,1,12)
    loft(fire,j,[(56,.15,.15),(67,6,6),(72,5,5),(81,.2,.2)],6)

def archer():
    mask()
    for k in range(3):
        plate(bone if k==1 else gold,j,[(-8,-10,11),(-13,-12,21-k),(-28,-20+4*k,33-6*k),(-16,-11,11)],(2,2,1))

def quiver():
    mantle()
    line(hide,j,(-11,-17,-21),(-16,20,43),9.2)
    for z in [-17,-12,34,41]:disc(brass,j,(-13-z*.073,-5+.58*z,z),(0,.57,1),9.9,2)
    for k in range(5):
        a=tau*k/5
        p=(-16+5*cos(a),20+5*sin(a),42)
        q=(p[0]+4*cos(a),p[1]+17+5*sin(a),76+4*sin(4*k))
        line(bone,j,p,q,.69)
        line(linen,j,q,(q[0],q[1]-7,q[2]-14),(2,1.16))

def seer():
    mask()
    ring(gold,j,(-7,0,3),(0,1,0),(0,0,1),25,1.1,30)
    for k in range(-3,4):
        a=k*.56
        line(brass,j,(-7,24*sin(a),3+24*cos(a)),(-7,32*sin(a),3+32*cos(a)),(2,.15))
        stud((-6,25*sin(a),3+25*cos(a)),1.54,fire)

def raider():
    mask()
    for s in (-1,1):
        path(iron,j,[(0,12*s,5),(-1,21*s,11),(2,25*s,21),(7,23*s,30)],(5,4,2.8,.12),8)
        stud((3,s*18,10),2.3)

def export(name,generate,colors=None):
    global vertices,faces,indices,weights,palette
    vertices=[];faces=[];indices=[];weights=[];palette=[]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.01
    generate()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(bpy.data.materials.new('Worn'))
    bake_crevices(mesh)
    color=mesh.color_attributes['Crevices']
    uv=mesh.uv_layers.new(name='Surface')
    for p in mesh.polygons:
        c=palette[indices[p.index]]
        tile=3 if c==fire else 2 if c in [iron,steel,mail,edge,gold,brass] else 1 if c in [red,velvet,black,fur,darkfur,flame] else 0
        tint=(colors or {}).get(c,PAL[c][0])
        rgb=tuple((int(tint[i:i+2],16)/255.)**2.05 for i in [0,2,4])
        axis=max(range(3),key=lambda a:abs(p.normal[a]))
        for li in p.loop_indices:
            x=vertices[mesh.loops[li].vertex_index]
            a,b=x[(axis+1)%3],x[(axis+2)%3]
            scale=192 if colors else 132
            uv.data[li].uv=((tile%2+.5+a/scale)*.5,1-(tile//2+.5+b/scale)*.5)
            shade=color.data[li].color[0]
            value=min(1.34,shade*1.35)*(.85+.17*min(1,max(0,(x[2]+26)/42)))
            color.data[li].color=tuple(min(1,v*value) for v in rgb)+(1.,)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(dst/(name+'.fbx')),object_types={'MESH'},
        mesh_smooth_type='FACE',bake_anim=False,axis_forward='-Z',axis_up='Y',colors_type='LINEAR')
    print(name,len(vertices),tuple(round(v,2) for v in obj.dimensions))

for name,fn in [('Coat',chest),('Belt',belt),('Mask',mask),('Mantle',mantle),('Scarf',scarf),
                ('Shoulder',guard),('Boot',boot),('Thigh',leg),('Shoe',toe),('Sleeve',sleeve),
                ('Bracer',bracer),('Glove',fist),('Mace',club),('Cuirass',mailcoat),('Pauldron',lambda:guard(True))]:
    export('SKV_'+name,fn)
fern={velvet:'194138',red:'428762',flame:'B5D96F'}
ember={velvet:'32205A',red:'683F94',flame:'FFA753',fire:'FF6733'}
rusted={velvet:'5D250F',red:'B54C16',flame:'F49535'}
for role,head,cloak,tint in [('Bow',archer,quiver,fern),('Ash',seer,mantle,ember),('Horn',raider,mantle,rusted)]:
    for part,fn in [('Mask',head),('Scarf',scarf),('Mantle',cloak)]:
        export('SKV_'+role+part,fn,tint)
export('SKV_Longbow',longbow,fern)
export('SKV_Censer',censer,ember)
