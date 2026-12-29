"""Build the six playable outfits and modular foes against the existing rig.
Use the same patterns and pivot frames as Models.py and Scavenger.py.
"""
from pathlib import Path
src=Path(__file__).parent
patterns=(src/'Models.py').read_text(encoding='utf-8-sig')
exec(patterns[:patterns.index('for k,name in enumerate(names):')].replace('\nmake_surface_map()','\n'))
dst=src/'Kestrel'
dst.mkdir(exist_ok=True)
original_geom,original_path=geom,path
# The last two columns on each row hold lower contrast finishes for accent pieces.
finishes=[(iron,steel),(gold,brass),(rust,leather),(hide,),(blue,green,slate),
          (violet,teal),(mail,),(linen,flax,stitch),(fur,darkfur,umber,grey),
          (pale,bone),(),(tan,skin,shadow),(black,void,felt),(sienna,red,velvet,flame),
          (magic,fire,cyan),(edge,)]
tiles={c:i for i,cols in enumerate(finishes) for c in cols}
pitch=[54,42,45,46,57,51,54,34,32,41,38,27,51,43,35,64]
def finish(col,joint):
    if col==steel and joint in ['sword','axe']:return 15
    if col==mail and isinstance(joint,str) and not joint.startswith('arm_'):return 0
    if col in [leather,rust] and joint=='shield':return 10
    if col in [leather,hide] and joint in ['bow','hammer','axe']:return 10
    if col==hide and joint in ['foot_r','foot_l','hand_r','hand_l']:return 2
    return tiles[col]

def island(col,joint,vv,ff,uv):
    tile=finish(col,joint)
    # Keep atlas borders well outside every primitive even at distant mips.
    lo,bot=map(min,zip(*uv))
    hi,top=map(max,zip(*uv))
    scale=.935/max(pitch[tile],hi-lo,top-bot)
    fx=.5+(tile%4); fy=.5+(tile//4)
    cu=(hi+lo)/2; cv=(top+bot)/2
    coords.extend([((fx+(u-cu)*scale)/4,1-(fy-(v-cv)*scale)/4) for u,v in uv])
    original_geom(col,joint,vv,ff)

def spline(a,t):
    i=min(int(t),len(a)-2); f=t-i
    p,q,r,b=a[max(0,i-1)],a[i],a[i+1],a[min(len(a)-1,i+2)]
    return q+(.5*f)*((r-p)+f*((2*p-5*q+4*r-b)+f*(3*(q-r)+b-p)))

def panel(col,joint,vv,n):
    # Tailor a flowing split hem. Ease side seams and stitch a second border into the nap.
    rows=[list(map(V,vv[i:i+n])) for i in range(0,len(vv),n)]
    nu=(n-1)*3+1; nv=(len(rows)-1)*3+1
    grid=[];uv=[];ff=[]
    for i in range(nv):
        z=i/(nv-1)
        knots=[spline(a,i/3) for a in list(zip(*rows))]
        for j in range(nu):
            u=j/(nu-1)
            p=spline(knots,j/3)
            normal=V((p.x,p.y,0)).normalized()
            p+=normal*(.58*sin(u*37+z*2.7)+.63*sin(u*13-z*3.1))*sin(pi*z)*sin(pi*u)
            grid.append(p)
            if j and i:
                q=i*nu+j; ff.append((q-nu-1,q-nu,q,q-1))
    w=max(sum((r[j]-r[j-1]).length for j in range(1,len(r))) for r in rows)
    h=max((b-a).length for a,b in zip(rows[0],rows[-1]))
    for f in ff:
        uv.extend([((j%nu)*w/(nu-1),-(j//nu)*h/(nv-1)) for j in f])
    island(col,joint,grid,ff,uv)
    trim={blue:gold,slate:stitch,green:flax,violet:gold,velvet:flame}.get(col,leather)
    edge_row=[]
    for j in range(nu):
        v=grid[-nu+j].lerp(grid[-2*nu+j],min(.97,23/max(1,h)))
        edge_row.append(v+V((v.x,v.y,0)).normalized()*.115)
    original_path(trim,joint,edge_row,.185,5)
    for j in range(1,nu-1,3):
        q=edge_row[j]+V((0,0,.92))
        line(trim,joint,q,q+(edge_row[j+1]-edge_row[j])*.67,.147,5)

def geom(col,joint,vv,ff):
    if (len(vv),len(ff)) in ((45,32),(114,90)):
        panel(col,joint,vv,9 if len(vv)==45 else 19)
        return
    p=list(map(V,vv)); uv=[]
    for f in ff:
        normal=(p[f[1]]-p[f[0]]).cross(p[f[2]]-p[f[0]])
        side=max(range(3),key=lambda j:abs(normal[j]))
        axes=[(1,2),(0,2),(0,1)][side]
        uv.extend([(p[i][axes[0]],p[i][axes[1]]) for i in f])
    island(col,joint,vv,ff,uv)

def rings(col,joint,rr,cap=True):
    # Unroll sleeves, belts and shafts by arc length. Place the seam under the arm.
    rr=[list(map(V,row)) for row in rr]; n=len(rr[0]); end=(len(rr)-1)*n
    vv=[p for row in rr for p in row]
    widths=[sum((row[i]-row[i-1]).length for i in range(n)) for row in rr]
    w=sum(widths)/len(widths)
    h=[0.]
    for a,b in zip(rr,rr[1:]):
        h.append(h[-1]+sum((p-q).length for p,q in zip(a,b))/n)
    ff=[];uv=[]
    for i in range(len(rr)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n
            ff.append((a,b,b+n,a+n))
            u=((j+n//4)%n)*w/n
            uv.extend([(u,h[i]),(u+w/n,h[i]),(u+w/n,h[i+1]),(u,h[i+1])])
    if cap:
        for f in (tuple(reversed(range(n))),tuple(range(end,end+n))):
            caps.add(len(faces)+len(ff))
            ff.append(f)
            a=vv[f[0]]; right=(vv[f[n//2]]-a).normalized()
            up=right.cross(vv[f[n//4]]-a).cross(right).normalized()
            uv.extend([(w*.5+(vv[i]-a).dot(right)-w/tau,h[-1]*.5+(vv[i]-a).dot(up)) for i in f])
    island(col,joint,vv,ff,uv)

def loft(col,joint,rows,n=12,x=0,y=0,fold=0,phase=0):
    # Sculpt cross sections between pattern stations. Keep all original attachment points.
    knots=[V((z,a,b)) for z,a,b,*rest in rows]
    offsets=[V(rest or (x,y)) for z,a,b,*rest in rows]
    span=abs(knots[0].x-knots[-1].x)
    fabric=span>7 and tiles[col] in [2,3,4,5,7,8,12,13]
    count=max(22,n*2) if span<8 else max(30,n*2)
    steps=3 if span>10 else 1
    rr=[]
    for it in range((len(knots)-1)*steps+1):
        z,a,b=spline(knots,it/steps)
        cx,cy=spline(offsets,it/steps)
        row=[]
        for i in range(count):
            angle=tau*i/count+phase
            k=1+fold*cos(angle*n/2+.24*sin(.27*z))
            if fabric:
                gather=sin(7*angle+.14*z)*.016+sin(11*angle-.24*z)*.011
                k+=gather+.021*cos(z*.76+2*sin(2*angle+z*.055))
            row.append((cx+a*k*sin(angle),cy-b*k*cos(angle),z))
        rr.append(row)
    rings(col,joint,rr)

def ball(col,joint,p,r,n=10):
    x,y,z=p; a,b,c=r if isinstance(r,tuple) else (r,r,r)
    size=max(a,b,c)
    count=max(n,8 if size<1.6 else 14 if size<3.1 else 24)
    levels=5 if size<1.6 else 8 if size<3.1 else 12
    rr=[]
    for i in range(levels):
        v=((i+.37)/(levels-.26)-.5)*pi
        rr.append([(x+a*cos(v)*sin(tau*j/count),y-b*cos(v)*cos(tau*j/count),z+c*sin(v)) for j in range(count)])
    rings(col,joint,rr)

def path(col,joint,points,rad,n=7):
    points=list(map(V,points))
    values=list(rad) if isinstance(rad,(tuple,list)) else [rad]*len(points)
    width=max(values)
    if callable(joint) and joint.__name__=='coat':
        ts=[i/3 for i in range(3*len(points)-2)]
        original_path(col,joint,[spline(points,t) for t in ts],rad,7)
        return
    count=max(n,9 if width>=1.15 else 5)
    if width>3.1 and n>5:count=max(count,20)
    if len(points)>2 and len(points)<18 and (width>.75 or joint=='drape'):
        samples=[i/2 for i in range(2*len(points)-1)]
        points=[spline(points,t) for t in samples]
        values=[max(.026,spline(values,t)) for t in samples]
    original_path(col,joint,points,values,count)

def plate(col,joint,poly,ridge=(0,-1,0),rim=None,width=.38):
    pp=list(map(V,poly)); center=sum(pp,V((0,0,0)))/len(pp)
    count=len(pp)
    if (pp[1]-pp[0]).cross(pp[2]-pp[1]).dot(V(ridge))<0: pp.reverse()
    if count>=5 and V(ridge).length>1.3 and joint!='axe':
        # A rolled edge, slightly proud centre and broad specular highlight.
        vv=[]; ff=[]
        for i,(shrink,depth) in enumerate([(0,0),(.085,.18),(.39,.66),(.72,.93)]):
            vv.extend([p.lerp(center,shrink)+V(ridge)*depth for p in pp])
            if i:
                for j in range(count):
                    a=(i-1)*count+j; b=(i-1)*count+(j+1)%count
                    ff.append((a,b,b+count,a+count))
        vv.append(center+V(ridge))
        ff.extend([(3*count+j,3*count+(j+1)%count,4*count) for j in range(count)])
        geom(col,joint,vv,ff)
    else:
        geom(col,joint,pp+[center+V(ridge)],[(j,(j+1)%count,count) for j in range(count)])
    if rim:original_path(rim,joint,pp+[pp[0]],width,7)

def export(name,generate,colors=None,player=False,finish_mesh=None):
    global vertices,faces,indices,weights,palette,coords,caps
    vertices=[];faces=[];indices=[];weights=[];palette=[];coords=[];caps=set()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.scale_length=.01
    bpy.context.scene.render.fps=30
    if player:rig=build_rig()
    random.seed(885)
    generate()
    contour(name,player)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    assert len(mesh.loops)==len(coords)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.set_sharp_from_angle(angle=radians(56))
    for i in caps: mesh.polygons[i].use_smooth=False
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(bpy.data.materials.new('Worn'))
    bake_crevices(mesh)
    color=mesh.color_attributes['Crevices']
    uv=mesh.uv_layers.new(name='Surface')
    uv.data.foreach_set('uv',np.asarray(coords,dtype='float32').ravel())
    tints=[]
    for c in palette:
        tint=(colors or {}).get(c,PAL[c][0])
        tints.append(np.array([(int(tint[i:i+2],16)/255.)**1.91 for i in [0,2,4]]))
    for p in mesh.polygons:
        rgb=tints[indices[p.index]]
        for li in p.loop_indices:
            shade=color.data[li].color[0]
            value=shade*1.12 if player else (.26+.92*shade)
            color.data[li].color=(*list(rgb*value),1.)
    if player:
        for joint in parts:obj.vertex_groups.new(name=joint)
        for i,groups in enumerate(weights):
            for joint,value in groups.items():obj.vertex_groups[joint].add([i],value,'REPLACE')
        if finish_mesh:finish_mesh(obj)
        obj.parent=rig
        obj.modifiers.new(name='Skin',type='ARMATURE').object=rig
    bpy.context.view_layer.update()
    print(name,len(vertices),'vertices',len(faces),'faces',tuple(round(v,2) for v in obj.dimensions))
    bpy.ops.export_scene.fbx(filepath=str(dst/(name+'.fbx')),object_types={'ARMATURE','MESH'} if player else {'MESH'},
        mesh_smooth_type='FACE',add_leaf_bones=False,bake_anim=False,axis_forward='-Z',axis_up='Y',colors_type='LINEAR',
        use_mesh_modifiers=not bool(mesh.shape_keys))

exec((src/'Anatomy.py').read_text(encoding='utf-8-sig'))
def outfit():
    foundation(k)
    limbs(k)
    if k==5:wayfarer()
    elif k==4:duelist(face,bust)
    else:body(k,bust);head(k);weapons(k)
    arsenal()
for k,name in enumerate(names+['Wayfarer']):
    export(name,outfit,player=True)
# Scavengers reuse the new geometry functions at their original modular pivots.
j='part'
enemy=(src/'Scavenger.py').read_text(encoding='utf-8-sig')
exec(enemy[enemy.index('def stud('):enemy.index('def export(')])
exec(enemy[enemy.index('for name,fn in ['):])
