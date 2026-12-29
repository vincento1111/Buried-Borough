"""Modular 4.8 by 4.32 m street patches. The water plane intersects the actual stone slopes."""
def street(wet):
    def depth(x,y):
        if not wet:return -2.
        if wet==2:x,y=y,-x
        if wet==3:x=-x
        # The channel forks at a crown in the paving and breaks up into pockets.
        warp=y-39*sin(.024*x+wet)-15*sin(.058*x+.01*y+5)
        branch=min(abs(warp)-38.,abs(warp-.57*x-27.)-21.)
        filigree=14*sin(x*.064+y*.077)+9*sin(y*.139-x*.038)+5*cos(x*.21+y*.17)+4*sin(.43*x-.34*y)
        cut=min(181-abs(x),164-abs(y),-branch+filigree)
        return min(1.35,max(-2.,(cut+12*cos(.061*x-.019*y))/34.))
    # A gentle shared deflection of the courses keeps adjacent stones fitted.
    # Both functions are periodic at the edges of the street modules.
    def bend(a,b,c):
        i=a*tau/480
        k=b*tau/432
        return (a+1.6*sin(i+2*k)+.68*sin(5*k-i),b+2.6*sin(i-k)+.98*cos(3*i+2*k),c)
    panel((ROCK,0x443f3d),[(-240,-216,.07),(240,-216,.07),(240,216,.07),(-240,216,.07)])
    for row in range(12):
        y=-216+row*36+18
        # Boundaries stay aligned across adjacent modules. Individual setts vary in width.
        count=9 if row%3 else 10
        x0=-240+(-23 if row%2 else 0)
        edges=[x0+480*i/count+(U(-7,7) if i not in (0,count) else 0) for i in range(count+1)]
        for col in range(count):
            x=(edges[col]+edges[col+1])*.5
            w=(edges[col+1]-edges[col])*.5-U(.52,1.02)
            h=18-U(.56,1.14)
            plan=[]
            for dx,dy in [(1,-1),(1,1),(-1,1),(-1,-1)]:
                rx,ry=U(1.9,7.8),U(2.2,6.9)
                wear=U(.12,.42)
                arc=[(rx,0),(rx*wear,ry*wear),(0,ry)]
                if dx==dy:arc.reverse()
                for u,v in arc:
                    plan.append((dx*(w-u)+U(-.4,.4),dy*(h-v)+U(-.45,.45)))
            basin=depth(x,y)
            z=U(1.02,1.68)-.66*max(-.15,basin)
            bevel=U(.79,1.63)
            slope=U(-.21,.21)
            top=[]
            lip=[]
            bottom=[]
            for a,b in plan:
                d=depth(x+a,y+b)
                k=.69*basin+.31*d
                c=z+slope*a/w+U(-.15,.15)-.22*(k-basin)
                top.append(bend(x+a*(1-bevel/w),y+b*(1-bevel/h),max(.31,c)))
                lip.append(bend(x+a,y+b,max(.16,c-U(.39,.73))))
                bottom.append(bend(x+a,y+b,-1.7))
            color=tint((ROCK,pick([0x75797c,0x88868a,0x716966,0x797771,0x777779,0x697279,0x756f69])),
                       U(.88,1.11)*(1-.19*min(1,max(0,basin+.72))))
            rings(tint(color,.74),j,[bottom,lip],False)
            rings(tint(color,1.09),j,[lip,top],False)
            center=bend(x+U(-4,4),y+U(-3,3),max(.41,z+U(.04,.24)))
            n=len(top)
            geom(color,j,top+[center],[(i,(i+1)%n,n) for i in range(n)])
    if not wet:return
    # Clip each triangle at the shoreline. Water wraps raised edges and finds
    # the gaps between cobbles. Keep an unbroken UV field across the sheet.
    # Bake the colour of the underlying stone and bed into the reflective
    # surface. Only the deeper joints turn dark. No per-frame refraction.
    bed=BVHTree.FromPolygons(vertices,faces)
    level=1.022
    @lru_cache(maxsize=None)
    def shallow(x,y):
        hit,_,fi,_=bed.ray_cast(V((x,y,4)),V((0,0,-1)),5)
        if fi is None:return (*rgb(0x343d43),1.)
        base=rgb(palette[indices[fi]][1])
        falloff=max(.12,.84-.82*max(0.,level-hit.z))
        return (*(a*falloff+b*(1-falloff) for a,b in zip(base,rgb(0x354352))),1.)
    def flood(tri):
        poly=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if a[2]>0:poly.append(a[:2])
            if (a[2]>0)!=(b[2]>0):
                k=a[2]/(a[2]-b[2])
                poly.append((a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1])))
        if len(poly)<3:return
        start=len(vertices)
        panel((WATER,0x343d43),[(x,y,level) for x,y in poly])
        for i,(x,y) in enumerate(poly):surface_tints[start+i]=shallow(x,y)
    step=3
    pts={(x,y):(x,y,depth(x,y)) for x in range(-222,223,step) for y in range(-204,205,step)}
    for x in range(-222,222,step):
        for y in range(-204,204,step):
            a,b,c,d=pts[x,y],pts[x+step,y],pts[x+step,y+step],pts[x,y+step]
            flood([a,b,c])
            flood([a,c,d])

for idx,rain in enumerate([0,0,0,1,2,3]):emit('Setts'+str(idx),lambda:street(rain),False)
