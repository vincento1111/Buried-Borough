"""Keep the continuous skin and UVs from the source figure. Bake the original
15 finger joints per side into grip shapes on our shared lightweight rig."""
def bare_hands():
    refpoints={tuple(p):i for i,p in enumerate(posed)}
    for side,letter in [(1,'l'),(-1,'r')]:
        suffix='.'+letter.upper()
        bind=transforms['hand_'+letter]
        links={}
        for bone,group in rawweights.items():
            if not (bone.endswith(suffix) and bone.startswith(('finger','meta','wrist'))):continue
            for i,w in group:
                if i<nbody and w>0:links.setdefault(i,[]).append((bone.split('.')[0],w))
        ids=[(j,refpoints[tuple(p)]) for j,p in enumerate(vertices) if refpoints.get(tuple(p)) in links]
        assert len(ids)>950
        # The source character was given extra clearance from the hip. Bring
        # the distal forearm back to the socket, tapering out before the elbow.
        for j,p in enumerate(vertices):
            if j<skin_end and owner(weights[j])=='fore_'+letter:
                vertices[j]=V(p)-V((side*2.08*ease((104-p[2])/19),0,0))
        def posed_hand(kind):
            grip=kind not in ('loose','curl','hook')
            targets=grip_paths(side,kind)
            def local(b,where='head'):return bind(center(b+suffix,where))
            maps={}
            for f,chain in enumerate(targets):
                if f:
                    bone='metacarpal'+str(f)
                    origin=local(bone)
                    # Preserve the volume at the thumb web and hypothenar eminence.
                    base=origin+V((side*(1.46 if grip else .28),0,.68 if grip else 0))
                    _,maps[bone]=align(origin,local(bone,'tail'),base,chain[0])
                for i in range(3):
                    name='finger%d-%d'%(f+1,i+1)
                    a,b=local(name),local(name,'tail')
                    p,q=chain[i:i+2]
                    srcdir=(b-a).normalized()
                    d=(q-p).normalized()
                    # Transport a transverse axis down each finger, so nails
                    # stay on the outside as the distal phalanges turn back.
                    up=V((0,1,0)) if f else V((0,0,1))
                    if not f and i:up=V((1,0,0))
                    def frame(axis,hint):
                        n=axis.cross(hint).normalized()
                        return Matrix([axis,n.cross(axis),n]).transposed()
                    rot=frame(d,up)@frame(srcdir,up).transposed()
                    width=.865 if f else .92
                    axis=(b-a)/(b-a).length_squared
                    def move(point,a=a,p=p,diff=q-p,rot=rot,axis=axis,ab=b-a,width=width):
                        along=axis.dot(point-a)
                        return p+along*diff+width*(rot@(point-a-ab*along))
                    maps[name]=move
            points=[]
            for j,i in ids:
                origin=bind(v[i])
                wsum=0
                dst=V()
                for b,w in links[i]:
                    if b=='wrist':
                        t=ease((83-origin.z)/5.)
                        dst+=w*(origin+V((side*t*(1.14 if grip else .13),0,t*(.78 if grip else 0))))
                    else:dst+=w*maps[b](origin)
                    wsum+=w
                # Preserve the shared ring of the forearm, then fade to the wrist.
                pt=V(vertices[j])
                if owner(weights[j])=='hand_'+letter:
                    pt.x-=side*2.08
                dst=pt.lerp(dst/wsum,min(1.,wsum))
                if grip and 75<dst.z<81:
                    dx,dz=side*dst.x-25,dst.z-78
                    dist=sqrt(dx*dx+dz*dz)
                    radius={'bow':2.17,'shield':1.87,'haft':2.04}.get(kind,1.58)
                    if .001<dist<radius and abs(dst.y+.75)<5.4:
                        dst+=V((side*dx,0,dz))*((radius-.035)/dist-1.)
                points.append(dst)
            return points
        for (j,i),p in zip(ids,hand_variants(side,posed_hand),strict=True):
            vertices[j]=tuple(p)
