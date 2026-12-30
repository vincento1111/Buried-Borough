"""One close-range face for the Borough rig. Work in bind space. Retain the
anatomical base UV islands, the neck ring and the six existing shape fields.
"""
from collections import defaultdict

def refine_face():
    global coords,faces,indices
    # Subdivide the head once. Split boundary edges on BOTH sides of the
    # neckline so there is no T-junction under the collar or on Base Form.
    head=set(j for j,(f,m) in enumerate(zip(faces,indices))
        if palette[m]==dermis and min(vertices[i][2] for i in f)>151.8)
    center_id={}
    adjacent=defaultdict(list)
    ring=defaultdict(set)
    edgefaces=defaultdict(list)
    def edge(a,b):
        return min(a,b),max(a,b)
    def insert(p,ids):
        weight=defaultdict(float)
        for v in ids:
            for k,val in weights[v].items():weight[k]+=val/len(ids)
        vertices.append(p)
        weights.append(norm(weight))
        return len(vertices)-1
    for j in sorted(head):
        f=faces[j]
        mid=sum((V(vertices[i]) for i in f),V())/len(f)
        center_id[j]=insert(mid,f)
        for a,b in zip(f,f[1:]+f[:1]):
            adjacent[a].append(j)
            edgefaces[edge(a,b)].append(j)
            ring[a].add(b);ring[b].add(a)
    links={}
    for (a,b),ff in edgefaces.items():
        p=V(vertices[a])+V(vertices[b])
        if len(ff)==2:p=(p+vertices[center_id[ff[0]]]+vertices[center_id[ff[1]]])*.5
        links[a,b]=insert(p*.5,(a,b))
    move={}
    for i,nn in ring.items():
        m=len(nn)
        if m!=len(adjacent[i]):continue
        p=V(vertices[i])
        avg=sum((vertices[center_id[j]] for j in adjacent[i]),V())/m
        near=sum((V(vertices[j]) for j in nn),V())/m
        move[i]=(avg+near+(m-2)*p)/m
    for i,pt in move.items():vertices[i]=pt
    # Work in the same space as the iris, hairline and facial detail bake.
    for i in set(ring)|set(links.values())|set(center_id.values()):
        x,y,z=vertices[i]
        r=abs(x); sign=1 if x>0 else -1
        g=lambda a,c,w:exp(-((a-c)/w)**2)
        def field(x0,z0,dx,dz):return g(r,x0,dx)*g(z,z0,dz)
        front=ease((-y-2.)/5)
        jaw=field(4.14,156.85,3.8,2.4)
        chin=field(0,155.51,2.93,1.53)
        cheek=field(4.91,163.31,1.88,1.27)
        hollow=field(4.82,160.55,1.57,1.53)
        orbit=field(3.21,165.86,2.09,1.02)
        brow=field(2.44,167.3,2.57,.82)
        lips=field(0,158.66,3.03,1.12)
        nose=field(.18,163.63,.88,2.46)
        bridge=field(.05,164.67,1.38,1.88)
        fold=field(2.02+.428*(161-z),159.94,.26,1.63)
        dx=sign*(.34*jaw+.188*cheek+.156*hollow+.15*field(1.41,161.38,.74,.62)
                  +.21*field(2.1,158.78,1.63,1.1)+.09*(r-3.13)*orbit)
        dy=(-.63*brow-.22*field(.6,167.36,1.08,1.61)+.105*orbit
            -.336*cheek-.15*hollow-.23*jaw-.34*chin-.32*nose-.21*bridge+.094*fold
            +.24*lips-.22*field(1.97,160.29,.56,.81)+.13*field(.51,166.78,.16,1.38))
        dz=(-.22*chin-.17*jaw-.29*brow-.14*field(.14,162.04,1.19,.79)
             -.245*(z-158.66)*lips+.119*field(2.39,158.45,.95,.79)+.021*sign*cheek
             +.071*sign*brow+.072*(r-3.14)*orbit)
        vertices[i]=(x+front*(dx+.068*nose),y+front*dy,z+front*dz)
    poly=[];uv=[];mat=[]
    offset=0
    for j,(f,m) in enumerate(zip(faces,indices)):
        tt=coords[offset:offset+len(f)]
        offset+=len(f)
        if j in head:
            a=np.asarray(tt)
            mids=(a+np.roll(a,-1,axis=0))*.5
            c=a.mean(axis=0)
            for k,v in enumerate(f):
                poly.append((v,links[edge(v,f[(k+1)%len(f)])],center_id[j],links[edge(f[k-1],v)]))
                uv.extend((tt[k],mids[k],c,mids[k-1]))
                mat.append(m)
        else:
            ids=[]
            for k,v in enumerate(f):
                ids.append(v);uv.append(tt[k])
                e=edge(v,f[(k+1)%len(f)])
                if e in links:
                    ids.append(links[e])
                    uv.append((np.asarray(tt[k])+tt[(k+1)%len(f)])*.5)
            poly.append(tuple(ids));mat.append(m)
    assert not caps
    faces=poly;coords=uv;indices=mat

def brow_path(q,side):
    return 166.914+.53*q+.23*np.sin(3.84*q)-.457*q**4+.071*side

def growth(x,y,z):
    # Reuse the same growth pattern for the groom, short shadow and pores.
    E=lambda t:(lambda a:a*a*(3-2*a))(np.clip(t,0.,1.))
    r=np.abs(x)
    side=E((r-1.42)/4.61)
    edge=.22*np.sin(r*4.18+.61*x)+.13*np.cos(8*r)
    cheek=E((159.34+side*3.13+edge-z)/2.06)*E((r-1.73)/1.4)
    sideburn=E((r-5.32)/1.32)*E((165.73-z)/2.25)*E((z-156)/4.2)
    chin=E((157.51-z+.16*edge)/1.25)
    tuft=E((157.98-z)/.41)*E((1.12-r)/.81)
    lipline=160.-.125*r-.067*r*r
    moustache=E((3.47-r)/.84)*E((z-159.06+.075*r*r)/.238)*E((lipline+.51-z)/.44)
    moustache*=1.-.41*np.exp(-(x/.37)**2)
    jaw=np.maximum(np.maximum(cheek,sideburn),np.maximum(chin,tuft))
    jaw=np.maximum(jaw,E((3.62-r)/.71)*E((r-2.24)/.78)*E((159.47-z)/.81))
    collar=E((z-153.85+1.01*E((-y-7.)/2.))/1.27)
    return np.maximum(jaw,moustache)*E((-y-2.76)/2.54)*collar,moustache

def detail_slot(obj):
    mesh=obj.data
    mesh.materials.append(bpy.data.materials.new('Features'))
    for i,m in enumerate(indices):
        if palette[m] not in face_colors:continue
        poly=mesh.polygons[i]
        poly.material_index=2
        for li in poly.loop_indices:
            # Vertex pigments are already shaded at root and tip. Do not
            # inherit garment occlusion on the eyeball or beard.
            v=mesh.loops[li].vertex_index
            mesh.color_attributes['Crevices'].data[li].color=tint_at[v]
    mesh.update()

face_colors={dye('Filaments','FFFFFF'),dye('Cornea','FFFFFF')}
tint_at={}
def features():
    rng=random.Random(9261)
    U=rng.uniform
    tint_at.clear()
    tree=BVHTree.FromPolygons(vertices,faces)
    # A continuous convex lens. The iris, limbus, tear duct pinks and catch
    # lights are painted together with a smooth specular mask in Iris_C.
    for s in (-1,1):
        vv=[];ff=[];uv=[]
        rows=24; columns=40
        for i in range(rows+1):
            z=165.94+1.49*sin((i/rows-.5)*3.02)
            for j in range(columns+1):
                a=(j/columns-.5)*3.17
                x=s*3.079+sin(a)*sqrt(1.53**2-(z-165.94)**2)
                r=(x-s*3.069)**2+(z-165.902)**2
                y=-9.651-cos(a)*sqrt(1.56**2-(z-165.94)**2)-.08*exp(-(r/.433)**2)
                tint_at[len(vertices)+len(vv)]=(1.,1.,1.,1.)
                vv.append((x,y,z))
                uv.append((.5+(x-s*3.069)/3.48,.5+(z-165.902)/3.48))
                if i and j:
                    v=len(vv)-1
                    ff.append((v-columns-2,v-columns-1,v,v-1))
        original_geom('Cornea','head',vv,ff)
        coords.extend(uv[i] for f in ff for i in f)
    def filament(root,d,n,r,shade,bow):
        # A bend in the middle keeps the tip near the skin at oblique angles.
        tangent=n.cross(d).normalized()
        a=len(vertices)
        vv=[]; ff=[(0,1,3,2),(2,3,5,4)]
        for t,thick,c in [(0,.68,.44),(.46,1.,.94),(1.,.09,1.18)]:
            p=root+d*t+n*(bow*4*t*(1-t))
            for side in (-1,1):
                tint_at[a+len(vv)]=(shade*c,shade*c*.568,shade*c*.31,1.)
                vv.append(p+tangent*(thick*r*side))
        original_geom('Filaments','head',vv,ff)
        coords.extend([(.01,.01),(.05,.01),(.05,.06),(.01,.06)]*2)
    def surface(x,z):
        return tree.ray_cast(V((x,-23,z)),V((0,1,0)),21)[:2]
    for s in (-1,1):
        for j in range(322):
            t=U(.003,.979)
            x=s*(.72+4.8*t)
            spread=.389*(1-.82*t*t)*ease(t/.145)
            z=brow_path(t,s)+U(-.96,.79)*spread
            p,n=surface(x,z)
            if p is None:continue
            direction=V((s*(.22+U(.16,.51)*ease(t/.39)),0.,U(.17,.53)-t*.64))
            direction-=n*direction.dot(n)
            filament(p-n*.014,direction+n*.04,n,U(.011,.026),U(.022,.079),U(.033,.098))
        # Find the eyelid margin on the sculpt, avoiding a detached strip.
        for j in range(79):
            x=s*U(2.03,4.46)
            top=j<59
            hits=[]
            for h in range(47):
                z=165.236+h*.026
                p,n=surface(x,z)
                if p is None or p.y>-9.4:hits.append(z)
            if not hits:continue
            z=(max(hits)+.063 if top else min(hits)-.054)
            p,n=surface(x,z)
            if p is None or p.y>-9.4:continue
            direction=V((s*U(.021,.162),U(-.295,-.196),U(-.105,.041) if top else -.127))
            filament(p,direction*(1 if top else .59),V((0.,-1.,.31)),U(.009,.021),U(.016,.043),.02)
    # Seed over a half-cylinder so the angle of the jaw and sideburns get
    # the same density as the front. Keep a clean edge along the vermilion.
    count=0
    a=np.random.default_rng(21638)
    hits=[]
    for angle,z in zip(a.uniform(-1.51,1.51,16600),a.uniform(152.8,165,16600)):
        d=V((sin(angle)*.76,-cos(angle),0.)).normalized()
        p,n,i,dist=tree.ray_cast(V((0,-3.17,z))+d*19,-d,18.)
        if p is not None and p.y<-2.43 and abs(p.x)<7.26:hits.append((p,n))
    dens,lip=growth(*np.array([tuple(p) for p,n in hits]).T)
    for (p,n),weight,m in zip(hits,dens,lip):
        if weight<U(.028,1.15-.18*m):continue
        x,y,z=p
        s=1 if x>0 else -1
        rake=.42*ease(abs(x)/2)+m*.77
        d=V((s*rake+U(-.27,.27),U(-.27,.27),-1))
        d-=n*d.dot(n)
        length=U(.17,.48)*(.65+.54*weight+.24*m+.18*ease((157.5-z)/1.9))
        d=d.normalized()*length+n*U(.078,.219)
        filament(p-n*.015,d,n,U(.012,.029),rng.choice([.076,.084,.093,.106,.182,.266]),.044)
        count+=1
    print('Whiskers',count)

def eye_shapes(base,add):
    """Blink on the actual lid margins, then rotate the two corneal shells.
    All deltas are in bind space, added on top of the selected face shape.
    """
    groups={dermis:set(),'Cornea':set(),'Filaments':set()}
    for f,m in zip(faces,indices):
        if palette[m] in groups:groups[palette[m]].update(f)
    eye=np.array(sorted(groups['Cornea']))
    lid=np.array(sorted(groups[dermis]|groups['Filaments']))
    lid=lid[(base[lid,2]>164.65)&(base[lid,2]<166.99)&(base[lid,1]<-9.54)&
            (np.abs(base[lid,0])>1.82)&(np.abs(base[lid,0])<4.74)]
    x,y,z=base[lid].T
    r=np.abs(x)
    # Samples on the refined surface, including the lifted outside corner.
    at=[1.99,2.1,2.2,2.4,2.6,2.8,3,3.2,3.4,3.6,3.8,4,4.2,4.3,4.4,4.51]
    low=165+np.interp(r,at,[.74,.652,.608,.572,.556,.548,.54,.544,.552,.572,.600,.640,.708,.752,.808,.954])
    high=166+np.interp(r,at,[-.26,-.092,-.032,.044,.108,.16,.192,.220,.236,.240,.232,.208,.16,.124,.076,-.046])
    def fade(v):
        t=np.clip(v,0,1)
        return t*t*(3-2*t)
    def ramp(a,b,t):return fade((t-a)/(b-a))
    weight=fade((r-1.855)/.17)*fade((4.67-r)/.18)*fade((-y-9.54)/.7)
    upper=ramp(low-.017,high+.012,z)
    # Pull from the upper fold, raise the lower lid a little. Tuck the
    # upper edge just over the wet margin so there is no pinhole of iris.
    weight*=ramp(low-.693,low-.088,z)*ramp(high+.56,high+.081,z)
    move=weight*(high-low+.105)
    closed=base.copy()
    closed[lid,2]+=move*(.218-upper)
    closed[lid,1]-=move*(.19-.097*upper)
    add('Blink',closed)
    # Rig local +X is the wearer's left. A cone of about 12 degrees keeps
    # the iris within the socket. Fade at the back rim hidden in the skull.
    centers=np.zeros((len(eye),3))
    centers[:,0]=np.sign(base[eye,0])*3.079
    centers[:,1:]=[-9.651,165.94]
    local=base[eye]-centers
    for name,axis,angle,lift in [('LookLeft','Z',12,0.),('LookRight','Z',-12,0.),
                                  ('LookUp','X',-7,.069),('LookDown','X',8,-.091)]:
        shape=base.copy()
        matrix=np.array(Matrix.Rotation(radians(angle),3,axis))
        shape[eye]+=(local@matrix.T-local)*fade((-local[:,1]-.08)/.733)[:,None]
        shape[lid,2]+=weight*lift*(.41+.59*upper)
        add(name,shape)
