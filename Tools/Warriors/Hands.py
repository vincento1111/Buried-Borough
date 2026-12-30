"""Shared hand poses in the Company's wrist frame. All lengths are cm.
UE rotates the wrist so the hand's Y axis always follows the grip, including
the upright handles. The underlying skin is never swapped during a draw.
"""
hand_targets={}
hand_keys=('Relax','CurlL','CurlR','BowGrip','StringHand','HaftGrip','ShieldGrip','OpenL','OpenR')

def glove_shapes(obj):
    if not obj.data.shape_keys:obj.shape_key_add(name='Basis',from_mix=False)
    base=np.array(vertices,dtype='float32')
    matches=[(i,hand_targets[tuple(p)]) for i,p in enumerate(vertices) if tuple(p) in hand_targets]
    for n,label in enumerate(hand_keys):
        key=obj.shape_key_add(name=label,from_mix=False)
        posed=base.copy()
        for i,targets in matches:posed[i]=targets[n]
        delta=np.linalg.norm(posed-base,axis=1)
        assert np.isfinite(posed).all() and (delta>.035).sum()>240,(label,len(matches),delta.max())
        assert delta.max()<19,(label,delta.max())
        key.data.foreach_set('co',posed.ravel())
        key.value=0.

def grip_paths(side,pose):
    # Finger roots, middle and distal joints and pad. Local X always points
    # to the back of the hand. The little finger starts closer to the wrist.
    grip=pose not in ('loose','curl','hook')
    extra={'bow':.55,'haft':.45,'shield':.24}.get(pose,0)
    lines=[]
    for i,y in enumerate((-3.83,-1.62,.49,2.38)):
        length=(7.85,8.65,7.99,6.48)[i]
        k=i-1.42
        if grip:
            # Wrap opposed pads around the measured hilt radius, with the
            # index a little less flexed than the ring and little fingers.
            r=2.54+extra+(.09,.08,0,-.09)[i]
            angles=[-.61,-1.61,-2.61,-3.47]
            if i==0: angles=[-.56,-1.56,-2.51,-3.38]
            if i==3: angles=[-.57,-1.48,-2.31,-3.02]
            pts=[(r*cos(t)+(0.83 if j==0 else .03),y+.055*k*j,78+r*sin(t)) for j,t in enumerate(angles)]
        else:
            bend=(14+6*i)+(17 if pose=='curl' else 0)
            if pose=='hook':bend=48 if i<3 else 37
            x,h=(.26,.59,.56,.11)[i],(73.94,73.43,73.83,74.62)[i]
            pts=[(x,y,h)]
            for j,(part,angle) in enumerate(((.424,bend*.41-5),(.31,bend*1.41),(.266,bend*1.97))):
                if pose=='hook':angle+=(4,10,9)[j]
                x-=length*part*sin(radians(angle))
                h-=length*part*cos(radians(angle))
                pts.append((x,y+.061*k*(j+1),h))
        lines.append(pts)
    if grip:
        thumb=[(-.65,-2.46,80.88),(-2.51-extra,-3.69,79.7),(-3.65-extra,-3.39,77.24),(-3.33-extra,-1.01,75.99)]
    else:
        flex=.62 if pose=='curl' else .31 if pose=='hook' else 0.
        thumb=[(-.51,-2.68,79.48),(-1.91,-4.06,77.75),(-2.55,-5.24+flex,75.36),(-3.54-flex,-5.03+flex,72.93)]
    return [[V(((25+x)*side,y,z)) for x,y,z in line] for line in [thumb]+lines]

def hand_variants(s,generate):
    # Curl is a signed correction to the relaxed pose. Its two sides are
    # blended out of phase, independently from closing a grip.
    basis=generate('sword')
    loose=generate('loose')
    tight=generate('curl')
    bow=generate('bow') if s>0 else basis
    hook=generate('hook') if s<0 else basis
    haft=generate('haft') if s<0 else basis
    shield=generate('shield') if s>0 else basis
    for p,q,t,b,h,x,y in zip(basis,loose,tight,bow,hook,haft,shield,strict=True):
        flex=p+(t-q)
        hand_targets[tuple(p)]=(q,flex if s>0 else p,flex if s<0 else p,b,h,x,y,
                                q if s>0 else p,q if s<0 else p)
    return basis

def glove(s,joint,lined=False):
    # One leather shell with contoured knuckles, compressed finger pads
    # and raised welts over the metacarpals. Each seam follows its panel.
    layout=[]
    def pose(name):
        closed=name not in ('loose','curl','hook')
        points=grip_paths(s,name)
        extra={'bow':.55,'haft':.45,'shield':.24}.get(name,0.)
        surface=[]
        def skin(rows,c=hide):
            if name=='sword':layout.append((c,len(rows),len(rows[0])))
            surface.extend(q for row in rows for q in row)
        def digit(knots,radii,thumb=False):
            rr=[]
            last=V((0,1,0)) if not thumb else V((0,0,1))
            for j in range(25):
                t=j/8
                p=spline(knots,t)
                d=(spline(knots,min(3,t+.06))-spline(knots,max(0,t-.06))).normalized()
                b=d.cross(last)
                if b.length<.05:b=d.cross(V((1,0,0)))
                b.normalize()
                a=b.cross(d);last=a
                radius=spline(radii,t)*(1-.69*swell(t,3,.126))
                # The lining follows each joint, including the closed grip.
                # Limit the extra leather between fingers to about a millimetre.
                if lined:radius+=.085*(1-.59*swell(t,3,.13))
                # Skin gathers a little above each bent knuckle.
                radius*=1+.067*swell(t,1,.17)+.055*swell(t,2,.135)-.054*swell(t,1.22,.056)
                rr.append([p+radius*(a*cos(i*tau/12)+b*sin(i*tau/12)) for i in range(12)])
            skin(rr)
        rr=[]
        for z,cx,cy,rx,ry in [(74.64,2.13,-.45,.42,2.68),(75.15,2.44,-.51,1.07,4.03),
                 (76.12,2.74,-.59,1.47,4.57),(77.35,2.84,-.51,1.55,4.49),
                 (79.21,2.05,-.21,2.02,4.21),(80.54,.99,-.21,2.78,4.02),
                 (82,.27,0,2.76,3.54),(83.7,0,0,2.53,3.19),(85,0,0,2.57,3.26)]:
            v=min(1.,max(0.,(83.7-z)/6.7))
            row=[]
            for i in range(32):
                a=tau*i/32
                u,w=sin(a),-cos(a)
                x=cx+rx*u-v*.54*w*w
                y=cy+ry*w
                if lined:
                    x+=u*(.24+.19*max(0,u))*(1.-.52*swell(z,74.6,.6))
                    y+=w*.24
                h=z+v*(.34*w+.42*w*w)
                if closed:
                    x+=extra*v
                    # Hollow between the thenar pad and the knuckles.
                    x+=.47*max(-u,0)**3*swell(z,77.7,1.8)
                else:
                    x-=v*2.15
                    h-=v*2.12
                x+=.18*max(u,0)**4*cos((y-.4)*3.05)*swell(z,76.4,1.9)
                row.append(V(((25+x)*s,y,h)))
            rr.append(row)
        skin(rr)
        for i,w in enumerate((1.,1.02,.956,.845)):
            digit(points[1+i],[r*w for r in (1.22,1.035,.942,.796)])
        digit(points[0],[1.94,1.54,1.21,.95],True)
        if lined:
            # A padded back with a rolled edge. Form it in *every* hand
            # position so the leather travels with the metacarpals.
            rows=[]
            for i in range(1,8):
                row=[]
                for n in range(3,14):
                    u=(n-8)/5
                    p=rr[i][n].copy()
                    p+=V((s*cos(u*.96),sin(u*.96),0))*(.09+.26*(1-u*u)*sin((i-1)*pi/6))
                    row.append(p)
                rows.append(row)
            # Narrow return on the palm side of each edge.
            skin([row+[p-V((s*.19,0,0)) for p in reversed(row)] for row in rows],cuir)
        # Three fine stitched ribs inset into the back of the glove.
        for n in (6,8,10):
            seam=[]
            for i in range(2,8):
                p=(rows[i-1][n-3] if lined else rr[i][n])+V((s*.034,0,0))
                d=(rr[i+1][n]-rr[i-1][n]).normalized()
                a=d.cross(V((s,0,0))).normalized()
                b=d.cross(a)
                seam.append([p+(.041 if i in (2,7) else .087)*(a*cos(tau*j/6)+b*sin(tau*j/6)) for j in range(6)])
            skin(seam,brass if lined else leather)
        return surface
    base=hand_variants(s,pose)
    start=0
    for col,h,w in layout:
        grid=[base[start+w*j:start+w*(j+1)] for j in range(h)]
        if s<0 and h in (7,9):grid=[list(reversed(row)) for row in grid]
        rings(col,joint,grid)
        start+=h*w
