"""Hand poses share one surface per glove. Spaces are centimetres from the wrist axis."""
# Key by rest position since Wardrobe removes covered faces and reindexes points.
hand_targets={}
def glove_shapes(obj):
    if not obj.data.shape_keys:obj.shape_key_add(name='Basis',from_mix=False)
    for n,label in enumerate(('Relax','BowGrip','StringHand')):
        key=obj.shape_key_add(name=label,from_mix=False)
        posed=np.array([hand_targets[tuple(p)][n] if tuple(p) in hand_targets else p for p in vertices],dtype='float32')
        assert np.isfinite(posed).all() and np.count_nonzero(np.linalg.norm(posed-np.asarray(vertices),axis=1)>.05)>500
        key.data.foreach_set('co',posed.ravel())
        key.value=0.

def glove(s,joint):
    # Blade and hammer haft run along Y at Z=78. The bow riser runs along Z at Y=-1.
    # Rotate the palm into the bow, while the forearm cuff stays on its socket.
    def pt(x,y,z):
        return V(((25+x)*s,y,z))
    def pose(bow,rest,hook):
        surfaces=[]
        def skin(rows,c=hide):
            surfaces.append((c,rows))
        def digit(points,radii,c=hide):
            rr=[]
            last=V((0,1,0)) if not bow else V((0,0,1))
            for j in range((len(points)-1)*3+1):
                t=j/3
                p=spline(points,t)
                d=(spline(points,min(len(points)-1,t+.06))-spline(points,max(0,t-.06))).normalized()
                b=d.cross(last)
                if b.length<.05:b=d.cross(V((1,0,0)))
                b.normalize()
                a=b.cross(d);last=a
                radius=spline(radii,t)
                rr.append([p+radius*(a*cos(i*tau/10)+b*sin(i*tau/10)) for i in range(10)])
            skin(rr,c)
        # The palm is wider across the metacarpals than along the thumb web.
        rr=[]
        for z,cx,cy,rx,ry in [(73.84,2.1,-.38,.47,2.8),(74.53,2.49,-.41,1.24,4.14),
                 (75.7,2.69,-.38,1.55,4.52),(77.35,2.85,-.37,1.56,4.41),
                 (79.21,2.05,-.21,2.02,4.21),(80.54,.99,-.21,2.78,4.02),
                 (82,.27,0,2.76,3.54),(83.7,0,0,2.53,3.19),(85,0,0,2.57,3.26)]:
            v=min(1.,max(0.,(83.7-z)/5))
            row=[]
            for i in range(24):
                a=tau*i/24
                u,w=sin(a),-cos(a)
                x=cx+rx*u-v*.54*w*w
                y=cy+ry*w
                h=z+v*(.53*w+.37*w*w)
                if bow:
                    # Roll the knuckle line a quarter turn around the grip.
                    y,h=y*(1-v)+v*(z-76.15),h*(1-v)+v*(77.55-ry*w)
                    x+=.27*v
                elif rest or hook:
                    x-=v*2.15
                    h-=v*.77
                row.append(pt(x,y,h))
            rr.append(row)
        skin(rr)
        for i,(y,w,off) in enumerate([(-3.59,1.0,.07),(-1.41,1.03,-.35),(.7,.961,-.04),(2.62,.832,.84)]):
            k=i-1.42
            z=75.57+off
            if bow:
                h=77.54-y
                line=[pt(x,b,h+.09*k*f) for f,(x,b) in enumerate([(3.12,.7),(3.34,-1.34),(2.61,-3.45),(.62,-4.24),(-1.4,-3.91),(-2.44,-2.62),(-2.67,-1.61),(-2.66,-1.35)])]
            elif rest or hook:
                curl=1.19+i*.48
                if hook:curl=4.18 if i<3 else 3.2
                depth=(8.55-abs(i-1)*.84)-.43*curl
                line=[pt(.89-curl*d,y+k*d*.73,z-.2-depth*v+curl*rise)
                      for v,d,rise in [(0,.0,0),(.21,-.055,0),(.44,.07,.015),(.63,.28,.05),
                                      (.8,.55,.14),(.95,.83,.3),(1,.99,.47),(1,1.03,.54)]]
            else:
                line=[pt(x,y+.06*k*f,h+off*(1-f/9))
                      for f,(x,h) in enumerate([(3.11,77.13),(3.04,75.44),(2.06,74.19),(.03,74.17),
                        (-1.88,74.79),(-2.73,76.26),(-2.67,77.61),(-2.61,78.05)])]
            digit(line,[r*w for r in (1.21,1.17,1.04,1.07,.91,.89,.73,.23)])
        if bow:
            thumb=[(1,2.22,80.39),(-.78,2.3,80.33),(-2.53,1.39,79.7),(-3.04,-.66,79.26),
                   (-3.13,-2.31,78.89),(-2.91,-3.31,78.71),(-2.73,-3.52,78.64)]
        elif rest or hook:
            thumb=[(.26,-2.26,80.36),(-.91,-3.28,79.58),(-1.61,-4.46,78.04),(-1.91,-5.27,76.21),
                    (-2.32,-5.54,74.54),(-2.42,-5.4,73.53),(-2.39,-5.33,73.14)]
        else:
            thumb=[(.2,-1.67,81.1),(-1.24,-2.76,80.79),(-2.68,-3.43,79.52),(-3.73,-3.5,77.66),
                    (-3.99,-2.43,76.12),(-3.78,-1.27,75.16),(-3.64,-.91,74.94)]
        digit([pt(*p) for p in thumb],[1.81,1.78,1.46,1.22,1.16,.93,.32])
        return surfaces
    base=pose(False,False,False)
    loose=pose(False,True,False)
    bow=pose(True,False,False) if s>0 else base
    string=pose(False,False,True) if s<0 else base
    for (col,rr),(_,opened),(_,grip),(_,hook) in zip(base,loose,bow,string):
        for a,b,c,d in zip(rr,opened,grip,hook):
            hand_targets.update({tuple(p):(q,r,t) for p,q,r,t in zip(a,b,c,d)})
        rings(col,joint,rr)
