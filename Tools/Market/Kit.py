"""Shared market builders. Centimetres, Z up. Export one asset per reusable piece."""
from pathlib import Path
src=Path(__file__).parent
dst=src/'Source'
dst.mkdir(exist_ok=True)
helpers=(src.parent/'Warriors'/'Models.py').read_text(encoding="utf-8-sig").split("P='hips'; C='chest'")[0]
exec(helpers.replace('\nmake_surface_map()','\n'))
import sys
from random import uniform as U,choice as pick
from math import atan2,exp,ceil
from functools import lru_cache

# Atlas id, sRGB dye. UV scale is the width in cm of a complete tile.
OAK,ROCK,WALL,SLATE,WEAVE,PEEL,LEAF,IRON,REED,GLASS,CRUST,WATER,COPPER,GLAZE,BARK,MOSS=range(16)
scale=[190,135,205,158,129,24,16,108,58,79,32,260,116,85,136,68]
ash=(OAK,0x966041)
oak=(OAK,0x83502e)
light=(OAK,0xbd8750)
beam=(BARK,0x5c3628)
soot=(BARK,0x392221)
trim=(ROCK,0xafa08b)
stone=(ROCK,0x79716c)
iron=(IRON,0x494550)
coal=(IRON,0x343038)
gilt=(COPPER,0xd3984b)
gold=gilt
magic=(GLASS,0x68cbd9)
brass=(COPPER,0x926339)
lit=(GLASS,0xffb352)
linen=(WEAVE,0xecc890)
loam=(MOSS,0x423e3d)
j='kit'

def tint(c,m):
    return c[0],sum(min(255,max(0,int(((c[1]>>shift)&255)*m)))<<shift for shift in (16,8,0))

def panel(c,pts,reverse=False):
    geom(c,j,pts,[tuple(reversed(range(len(pts)))) if reverse else tuple(range(len(pts)))])

def box(c,p,size,r=.6,tilt=(0,0,0)):
    x,y,z=[i/2 for i in size]
    r=min(r,x*.43,y*.43,z*.43)
    q=Euler(tuple(map(radians,tilt)),'XYZ').to_matrix()
    def row(a,b,h):
        e=max(.008,r*.65)
        return [V(p)+q@V((u,v,h)) for u,v in
            ((-a+e,-b),(a-e,-b),(a,-b+e),(a,b-e),(a-e,b),(-a+e,b),(-a,b-e),(-a,-b+e))]
    if r>.1:rings(c,j,[row(x-r,y-r,-z),row(x,y,-z+r),row(x,y,z-r),row(x-r,y-r,z)])
    else:rings(c,j,[row(x,y,-z),row(x,y,z)])

def timber(c,a,b,w,h=None):
    v=V(b)-V(a)
    q=v.to_track_quat('Z','Y')
    r=w*.087
    h=(h or w)/2
    w=w/2
    rings(c,j,[[V(pt)+q@V((x,y,0)) for x,y in
      [(-w+r,-h),(w-r,-h),(w,-h+r),(w,h-r),(w-r,h),(-w+r,h),(-w,h-r),(-w,-h+r)]] for pt in (a,b)])

def stud(p,r=.75,c=iron):
    ball(c,j,p,r,6)

def tube(c,points,width,n=7):
    path(c,j,points,width,n)

def leaf(p,ang,d=8,drop=2,c=(LEAF,0x649345)):
    L=V((cos(ang),sin(ang),0))
    W=V((-sin(ang),cos(ang),0))
    p=V(p)
    tip=p+L*d+V((0,0,-drop))
    mid=p+L*d*.51+V((0,0,d*.13-drop*.32))
    w=W*d*.215
    geom(c,j,[p,mid+w,mid+V((0,0,d*.101)),mid-w,tip],
        [(0,2,1),(1,2,4),(2,3,4),(0,3,2)])

@lru_cache(maxsize=None)
def rgb(code):
    return tuple(((code>>shift & 255)/255.)**2.12 for shift in (16,8,0))

def emit(name,make,shadow=True):
    global vertices,faces,indices,weights,palette,surface_tints
    if len(sys.argv)>1 and not any(name.startswith(prefix) for prefix in sys.argv[1:]):return
    random.seed('Borough:'+name)
    vertices=[];faces=[];indices=[];weights=[];palette=[];surface_tints={}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.01
    make()
    m=bpy.data.meshes.new(name)
    m.from_pydata(vertices,[],faces)
    m.update()
    obj=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(bpy.data.materials.new('Trades'))
    # Short ambient rays soften contacts in stacked boards, roof laps and baskets.
    if shadow:
        tree=BVHTree.FromPolygons(vertices,faces)
        rays=[V((cos(i*2.39996)*sqrt(1-z*z),sin(i*2.39996)*sqrt(1-z*z),z))
            for i,z in enumerate([-.88,-.62,-.37,-.1,.12,.38,.67,.91])]
        ao=[]
        for v in m.vertices:
            p=v.co
            oc=0
            for d in rays:
                dist=tree.ray_cast(p+d*.065,d,27)[3]
                if dist is not None:oc+=1.-dist/27
            ao.append(max(.39,min(1.,1.34-.127*oc)))
    else:ao=[1.]*len(vertices)
    color=m.color_attributes.new(name="Patina",type='BYTE_COLOR',domain='CORNER')
    uv=m.uv_layers.new(name='Surface')
    xyz=np.array(vertices)
    bounds=xyz.max(axis=0)-xyz.min(axis=0)
    # Grain follows long axes. Use continuous world projection on horizontal surfaces.
    for p in m.polygons:
        kind,dye=palette[indices[p.index]]
        r,g,b=rgb(dye)
        if kind in (PEEL,GLAZE):p.use_smooth=True
        ids=[m.loops[li].vertex_index for li in p.loop_indices]
        n=max(range(3),key=lambda a:abs(p.normal[a]))
        a0,a1=[a for a in range(3) if a!=n]
        if kind in (OAK,REED,BARK) and bounds[a1]>bounds[a0]:a0,a1=a1,a0
        sz=scale[kind]
        if kind==WATER:sz=515
        u0=sum(vertices[i][a0] for i in ids)/len(ids)
        v0=sum(vertices[i][a1] for i in ids)/len(ids)
        extent=max(max(abs(vertices[i][a0]-u0),abs(vertices[i][a1]-v0)) for i in ids)
        sz=max(sz,2.14*extent)
        ox,oy=u0, v0
        for axis in (0,1):
            mean=u0 if axis==0 else v0
            base=sz*round(mean/sz)
            if abs(mean-base)+extent<.48*sz:
                if axis==0:ox=base
                else:oy=base
            elif extent<.25*sz:
                if axis==0:ox=base+(.5*sz if mean>=base else -.5*sz)
                else:oy=base+(.5*sz if mean>=base else -.5*sz)
        for li,i in zip(p.loop_indices,ids):
            pt=vertices[i]
            u=(kind%4+.5+(pt[a0]-ox)/sz)*.25
            v=1-(kind//4+.5+(pt[a1]-oy)/sz)*.25
            uv.data[li].uv=(u,v)
            s=ao[i] if kind!=GLASS else 1
            color.data[li].color=surface_tints.get(i,(r*s,g*s,b*s,1.))
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(dst/('SM_'+name+'.fbx')),object_types={'MESH'},
        mesh_smooth_type='FACE',bake_anim=False,axis_forward='-Z',axis_up='Y',colors_type='LINEAR')
    print('Trade',name,len(vertices),tuple(round(v,2) for v in obj.dimensions),flush=True)

for module in ['Street','Produce','Carpentry']:
    file=src/(module+'.py')
    if file.exists():exec(file.read_text(encoding='utf-8-sig'))
