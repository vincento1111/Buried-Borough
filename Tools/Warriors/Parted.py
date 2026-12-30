"""Hand-combed guides for the long part, measured in the player's bind pose (cm).
The volume under each group uses the same UV atlas as the short styles. The
outer coat is geometry, one independently rooted, tapered fibre at a time.
"""
def parted_groom(origin,rng):
    U=rng.uniform
    shades=[dye('Sable%d'%i,col) for i,col in enumerate([
        '3A2418','493021','563621','654126','754D2D','845935','936337','A06F42',
        'AD7D4E','BC8E5C','CDA671'])]
    # From the leading edge of the part to the crown, then turn down the back.
    # The long side crosses the forehead. The opposite side is loosely tucked.
    def guides(side):
        def row(x,y,z,*rest):
            return [V((x,y,z))]+[V((a*side,b,c)) for a,b,c in rest]
        return [
            row(.74,-11.42,171.9,(1,-12.05,172.64),(3.36,-12.04,172.03),(5.16,-11.58,170.1),
                (6.29,-10.21,168.25),(6.99,-8.51,166.78),(7.13,-6.8,166.2)),
            row(1.,-11.21,172.98,(1.27,-12.15,174.),(3.77,-11.93,173.21),(5.81,-11.01,170.62),
                (7.17,-9.41,168.47),(7.85,-7.12,166.7),(8.44,-4.88,165.71)),
            row(1.11,-9.84,174.77,(1.84,-11.32,175.82),(4.5,-11.04,174.67),(6.56,-9.78,171.94),
                (7.96,-8.14,169.15),(8.56,-6.16,166.57),(9.27,-3.34,164.5)),
            row(1.26,-8.08,175.8,(2.21,-9.53,177.64),(5.04,-9.18,176.39),(7.04,-7.76,173.3),
                (8.46,-5.62,169.56),(9,-3.64,166.5),(9.53,-1.02,163.82)),
            row(1.12,-6,176.39,(2.35,-7.02,178.69),(5.48,-6.87,177.37),(7.72,-5.24,173.97),
                (8.97,-3.62,169.97),(9.51,-1.74,166.4),(9.89,1.02,163.25)),
            row(1.18,-3.42,176.96,(2.68,-4.06,179.1),(5.91,-3.61,177.48),(8.07,-2.62,174.06),
                (9.17,-1,169.29),(9.33,.81,164.64),(9.04,2.38,161.33)),
            row(1.05,-.28,177.04,(2.9,-1.15,179.11),(6.19,-.55,177.42),(8.14,.42,173.55),
                (8.91,1.84,168.23),(8.69,3.38,162.43),(8.27,4.73,158.78)),
            row(.5,2.15,176.58,(3,1.76,178.49),(5.88,2.56,176.93),(7.68,3.65,172.58),
                (8.03,4.94,166.96),(7.39,5.3,161.6),(6.61,5.58,155.99)),
            row(.32,3.18,176.26,(2.11,4.72,177.75),(4.95,5.64,175.24),(6.27,6.91,170.26),
                (6.18,7.53,165.15),(5.44,7.68,159.92),(4.72,7.79,155.61)),
            row(0,3.91,175.6,(1.14,5.86,177.05),(2.9,7.87,174.23),(3.92,9.3,169.44),
                (3.38,9.72,163.86),(2.85,9.29,159.07),(2.9,9.14,155.37)),
            row(-.56*side,3.93,175.71,(-.63,6.59,176.66),(-.78,8.94,173.47),(-.61,10.48,168.82),
                (-.34,10.31,163.87),(-.68,9.83,158.95),(-1.04,9.78,155.97))]
    count=0
    def group(curves,clusters,children,w,scale,side,front=False):
        nonlocal count
        span=len(curves)-1
        for i in range(clusters):
            s=(i+U(.13,.87))*span/clusters
            u=s/span
            root=[spline(a,s) for a in zip(*curves)]
            if front and side==1:
                for j,p in enumerate(root[1:],1):
                    q=ease((.56-u)/.48)
                    p.y+=q*(j*.44-.33)
                    p.z-=q*max(0,j-2)*.78
                    p.x+=q*max(0,2.37-j)*.69
            sections=len(root)-1
            base=U(-.56,.36)*scale
            lean=U(-.98,.93)*scale
            phase=U(0,tau)
            length=U(.72,1.09)
            tint=U(3.1,7.95)
            # Unequal waves and a twist toward the ends keep the silhouette open.
            for j in range(1,len(root)):
                t=j/sections
                p=root[j]
                n=(p-origin).normalized()
                root[j]+=n*(base+.32*sin(phase+t*7.2)*scale)
                p.y+=t*lean
                p.x+=side*(.14*sin(9*t+phase)+t*U(-.23,.23))*scale
                if j==sections:p.z+=U(-.79,.61)*scale
                if front:
                    # Wind tucks the nape in against the collar. Leave the ear
                    # visible through a break between the fringe and the back.
                    nape=ease((u-.39)/.33)*ease((173.-p.z)/16.)
                    p.y-=nape*2.43
                    p.x*=1.-nape*.168
                    tuck=ease((u-.11)/.18)*ease((.63-u)/.2)*t**3
                    p.y+=tuck*1.29
                    p.z+=tuck*(1.9+.66*sin(phase))
                    p.x+=side*t*t*sin(phase)*.71
                    p.z-=.54*ease((p.z-173)/4.)
            for k in range(-2,children):
                fine=k>=0
                stray=fine and rng.random()<.109
                # Behind the independent hairs, two translucent density ranges
                # prevent holes as the style drops below one pixel per fibre.
                if fine:
                    tile=0
                    wide=U(.009,.021) if not stray else .008
                    off=U(-.52,.52)*w
                    height=U(-.16,.29) if not stray else U(.23,.88)
                    tone=round(tint+U(-1.9,2.75)+1.62*height)
                    count+=1
                else:
                    tile=rng.randint(1,5) if k==-2 else rng.randint(6,10)
                    wide=w*(1.05 if k==-2 else .67)
                    off=U(-.12,.12)*w
                    height=(-.58 if k==-2 else -.29)*scale
                    tone=round(tint-(1.4 if k==-2 else .22))
                col=shades[min(10,max(0,tone))]
                reach=length+(U(-.096,.088) if fine else U(.026,.093))
                if stray:reach=U(.59,1.13)
                phi=U(0,tau)
                start=U(-.036,.073) if fine else -.016
                curl=U(.046,.174)*scale if not stray else U(.16,.48)
                end=U(-.49,.49)*scale
                roll=U(-.91,.91) if fine else U(-.21,.21)
                seg=3*sections
                rows=[]
                prev=None
                # Build a smoothly turning cross-section for each strand. The
                # supporting band only appears deep inside the actual strands.
                for j in range(seg+1):
                    t=j/seg
                    a=(start*(1.-t)+reach*t)*sections
                    def point(a):
                        if a<0:return root[0]+(root[1]-root[0])*a
                        return spline(root,a)
                    p=point(a)
                    d=(point(a+.023)-point(a-.023)).normalized()
                    n=p-origin
                    n=V((1.41*n.x,n.y,max(-2.,n.z*.94))).normalized()
                    axis=d.cross(n).normalized()
                    if prev is not None and axis.dot(prev)<0:axis=-axis
                    prev=axis
                    n=axis.cross(d).normalized()
                    if n.dot(p-origin)<0:n=-n
                    dist=sin(pi*t)
                    twist=roll+.38*sin(phase+6*t)
                    flow=off*(1.-.53*t)+end*t*t+curl*sin(8*t+phi)
                    p+=axis*flow+n*(height*(.45+.53*dist)+curl*sin(11*t+phi)*dist)
                    if stray:p+=axis*end*(t+dist)+n*.73*t**2
                    direction=axis*cos(twist)+n*sin(twist)
                    r=wide*(.058+.942*ease((1.026-t)/(.26 if fine else .39)))
                    rows.append((p-r*direction,p+r*direction))
                vtx=[p for row in rows for p in row]
                # Fine geometry samples a sliver of the dense tile. Full
                # width UVs belong only to the hidden layer.
                u0=U(.012,.103) if fine else (tile%8+.012)/8
                u1=u0+(.0027 if fine else .122)
                quad=[]
                for j in range(seg):
                    b=2*j
                    quad.append((b,b+1,b+3,b+2))
                    va=1-(tile//8+.012+.976*j/seg)/2
                    vb=va-.488/seg
                    coords.extend(((u0,va),(u1,va),(u1,vb),(u0,vb)))
                original_geom(col,'head',vtx,quad)
    for side in (-1,1):
        group(guides(side),104,14,.637,1.,side,True)
        # Loose pieces fall forward out of the part and across the temple.
        fallen=[[(.8*side,-11.16,172.6),(1,-12.49,173.08),(3.1,-12.71,172.06),
                 (5.22,-12.18,169.61),(6.09,-11.51,167.3),(6.04,-11.69,165.48)],
                [(1.12*side,-10.51,173.7),(1.54,-12.41,174.39),(4.21,-12.41,172.3),
                 (6.2,-11.28,169.82),(7.7,-9.54,167.35),(8.83,-7.51,165.08)]]
        group([[V((side*x,y,z)) for x,y,z in line] for line in fallen],5 if side<0 else 3,8,.183,.84,side)
        # Close-cropped temple under the longer curtain, blending into the beard.
        temple=[[(5,-10.2,170.8),(6.55,-8.4,169.56),(6.93,-6.98,166.7),(6.79,-6.1,164.26)],
                [(5.83,-7.6,171.4),(6.95,-6.,169.5),(7.33,-5.43,166.72),(7.25,-5.,163.6)],
                [(6.33,-4.2,171.31),(7.52,-4.07,169.81),(7.69,-3.9,167.52),(7.14,-3.82,164.72)]]
        group([[V((side*x,y,z)) for x,y,z in line] for line in temple],15,9,.44,.49,side)
    # Shorter broken layers over the long side catch the light independently
    # of the undercoat, then sweep out above the ear.
    for guide in [
        [[(.64,-11.43,172.01),(-.49,-12.94,172.45),(-2.16,-13.02,171.61),(-4.37,-12.69,169.91),
          (-6.14,-11.22,168.35),(-7.89,-9.6,167.29),(-9.24,-7.85,166.78)],
         [(.89,-10.85,173.21),(-.63,-12.94,173.66),(-3.01,-13.14,172.83),(-5.41,-12.47,170.48),
          (-7.36,-10.71,168.61),(-9.46,-8.71,167.69),(-10.56,-6.89,167.39)]],
        [[(.39,-8.77,174.59),(-2.16,-11.91,176.37),(-4.51,-11.42,174.98),(-6.59,-10.09,172.73),
          (-8.19,-8.74,169.54),(-9.94,-6.19,167.35),(-10.62,-4.75,165.79)],
         [(.88,-7.32,175.61),(-1.72,-10.22,177.12),(-4.58,-10.76,176.35),(-6.75,-9.47,173.57),
          (-8.74,-8.05,170.79),(-9.91,-5.54,168.39),(-10.91,-2.36,166.63)]],
        [[(1.21,-11.27,172.3),(2.44,-12.11,173.13),(4.16,-12.05,172.48),(5.4,-11.51,170.19),
          (5.82,-11.48,167.71),(6.37,-11.41,165.19),(6.16,-11.38,163.01)],
         [(1.39,-11.06,172.95),(2.64,-12.43,174.08),(4.49,-12.14,172.61),(6.19,-11.12,170.39),
          (7.02,-10.27,167.39),(7.81,-9.46,164.61),(7.88,-9.24,162.33)]]]:
        group([list(map(V,line)) for line in guide],7,10,.21,.76,1)
    print('Parted cut, individual hairs',count)
