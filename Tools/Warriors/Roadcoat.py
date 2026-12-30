"""Fittings of the toll guild. All ornament is attached in deformed bind space."""
lagoon=shade('Petrol wool','24505B',4)
storm=shade('Midnight wool','192D40',5)
damask=shade('Hem facing','283341',12)
oxblood=shade('Ox blood','681724',13)
cardinal=shade('Red silk','B12E25',13)
cuir=shade('Waxed cordovan','562B1E',2)
darkrim=shade('Waxed binding','29191B',2)
vellum=shade('Linen thread','EDC384',7)
aurum=shade('Chased rim','EDBD6E',1)
salt=shade('Verdegris','48796F',1)
blued=shade('Hardened steel','304556',0)
amber=shade('Sea glass','2BA4A0',15)
def cord(c,j,seq,r=.128,n=6):
    original_path(c,j,list(map(V,seq)),r,n)

def stitchline(j,curve,count,thread=stitch,r=.069):
    for i in range(count):
        a,b=[curve((i+t)/count) for t in (.12,.73)]
        original_path(thread,j,[a,b],r,4)

def panel_grid(c,j,grid):
    rows,cols=len(grid),len(grid[0])
    idx=[]
    for i in range(rows-1):
        for k in range(cols-1):
            a=i*cols+k
            idx.append((a,a+1,a+1+cols,a+cols))
    width=max(sum((r[k]-r[k-1]).length for k in range(1,cols)) for r in grid)
    high=max(sum((b[l]-a[l]).length for a,b in zip(grid,grid[1:])) for l in range(cols))
    uv=[((k%cols)*width/(cols-1),k//cols*high/(rows-1)) for f in idx for k in f]
    island(c,j,[p for row in grid for p in row],idx,uv)

def stamp(j,centre,normal,size):
    # A sun dial with eight chased rays, an inset enamel stone and a rope edge.
    at=V(centre);n=V(normal).normalized()
    u=n.cross(V((0,0,1))).normalized()
    v=u.cross(n)
    def loc(x,y,d):return at+size*(x*u+y*v+d*n)
    disc(darkrim,j,at,n,size,.34*size,32)
    disc(blued,j,loc(0,0,.18),n,.92*size,.19*size,36)
    for r,g,h,c in [(.94,.078,.22,aurum),(.803,.04,.28,brass),(.39,.058,.323,gold)]:
        ring(c,j,loc(0,0,h),u,v,r*size,g*size,36)
    for i in range(8):
        t=tau*i/8
        def p(a,b):return loc(a*cos(t)-b*sin(t),a*sin(t)+b*cos(t),.295)
        plate(aurum if i%2==0 else gold,j,[p(.33,0),p(.5,.126),p(.81-i%2*.16,0),p(.5,-.126)],n*size*.14)
        a=t+pi/8
        ball(gold,j,loc(.694*cos(a),.694*sin(a),.297),.056*size,6)
    rings(amber,j,[[loc(r*cos(i*tau/10),r*sin(i*tau/10),h) for i in range(10)]
        for r,h in [(.33,.282),(.32,.44),(.199,.557),(.078,.58)]])
    ball(pale,j,loc(.12,.12,.566),size*.048,6)

def crossbelt(toll=False,mount=None):
    # Half-round, bevelled strap. Buckle, keepers, holes and stitching share
    # a single path around the ribcage rather than floating off its surface.
    track=list(map(V,[(-14.35,-7.3,103),(-10.2,-11.72,110.2),(-5.3,-13.32,117),
        (.75,-14.53,125.3),(6.76,-15.73,133.7),(12.47,-13.11,140.55),(15,-7,145.78)]))
    def point(t,q,lift=0):
        m=t*6.
        centre=spline(track,m)
        d=spline(track,min(6,m+.04))-spline(track,max(0,m-.04))
        across=V((d.z,.038*d.z*centre.x,-d.x)).normalized()
        return centre+across*q+V((0,-.47+.055*q*q-lift,.06*q))
    if mount:
        point=mount
        faced(cuir,torso,lambda q,t,b:point(t,q,b),[q*.55 for q in range(-4,5)],
              [i/48 for i in range(49)],.48)
    else:panel_grid(cuir,torso,[[point(i/40,q*.55) for q in range(-4,5)] for i in range(41)])
    for sign in (-1,1):
        for q,col,b in [(2.21,darkrim,.21),(1.54,brass,.072)]:
            cord(col,torso,[point(i/40,q*sign,.093) for i in range(41)],b)
        stitchline(torso,lambda t:point(t,sign*1.86,.118),36,vellum,.06)
    for t in (.155,.232,.314,.392):
        disc(darkrim,torso,point(t,0,.085),(0,1,0),.32,.154,11)
        ring(brass,torso,point(t,0,.166),(1,0,0),(0,0,1),.29,.085,12)
    # Hinged bronze clasp with a tongue and leather keeper.
    t=.515
    for s in (-1,1):
        cord(gold,torso,[point(t+s*.048,u,.37) for u in (-2.46,-1.96,1.96,2.46)],.327,9)
        cord(aurum,torso,[point(t+q,s*2.52,.37) for q in (-.05,0,.05)],.29,9)
    cord(aurum,torso,[point(t-.053,0,.74),point(t,0,.55),point(t+.047,0,.32)],[.124,.225,.31])
    for h in (.608,.762):
        panel_grid(darkrim,torso,[[point(h+q,x,.31) for x in (-2.39,-1.94,0,1.94,2.39)] for q in (-.017,-.008,.008,.017)])
        for s in (-1,1):
            ball(gold,torso,point(h,s*1.66,.44),.257)
    if not toll:stamp(C,point(.886,0,.36),(0,-1,.21),2.72)

def cuff_tools(s,j,cuff):
    # Overlaid cutwork leaves the inner wrist soft. The point terminates
    # short of the elbow to leave room for deep flexion.
    def at(u,t,d=0):
        ang=s*(pi*.5+u*1.07+.15*t)
        p=cuff(ang,.17+.67*t+.056*(1-u*u)*sin(t*pi/2))
        return p+(.14+.24*(1-u*u)**3+d)*V((sin(ang),-cos(ang),0))
    panel_grid(blued,j,[[at(q/9,i/14) for q in range(-9,10)] for i in range(15)])
    for sign in (-1,1):
        cord(gold,j,[at(sign,i/16) for i in range(17)],.141)
        cord(brass,j,[at(.23*sign,i/16,.045) for i in range(17)],.089)
        for t in (.09,.89):
            ball(aurum,j,at(.83*sign,t,.039),.239)
        for i in range(4):
            t=.11+.175*i
            cord(gold,j,[at(sign*u,t+rise,.041) for u,rise in ((.66,0),(.49,.073),(.3,.095),(.15,.16))],
                 [.046,.127,.105,.044],5)
    for i in (0,1):
        cord(aurum,j,[at(q/12,i,.043) for q in range(-12,13)],.157)
    for h in (.109,.896):
        def loop(t,d):
            a=t*tau
            return cuff(a,h-.023*cos(a))+V((sin(a)*d,-cos(a)*d,0))
        cord(cuir,j,[loop(i/44,.12) for i in range(45)],.398)
        stitchline(j,lambda t:loop(t,.502),28,stitch,.072)

def riding_mantle():
    # The left shoulder bears a lined, folded half-mantle. The back is cut
    # diagonally for the blade harness. Follow the moving thorax down to the belt.
    def pt(t,q,lift=0):
        a=-1.24+3.45*q+.16*sin(pi*q)*t
        pleat=sin(q*10*pi+.6*t)+.64*cos(21*pi*q+.16*t)
        base=10.63+9.84*t+1.44*sin(t*pi)
        drape=((.16+.93*t)*pleat+lift)
        z=144.21-6.47*t-(t**1.31)*(14.8+20.4*q+5.73*sin(5.36*q))+.43*t*pleat
        normal=V((sin(a),cos(a),0))
        return V((sin(a)*(base+3.4*t)+3.28*t,cos(a)*(.851*base+.7*t)+2.64,z))+normal*drape
    def weight(p):return mix('spine',C,(p.z-106)/23)
    panel_grid(storm,weight,[[pt(i/28,q/104) for q in range(105)] for i in range(29)])
    panel_grid(lagoon,weight,[[pt(.801+.193*i/6,q/104,.133) for q in range(105)] for i in range(7)])
    for h,c,r in [(1,darkrim,.37),(.98,aurum,.187),(.944,brass,.137),(.808,stitch,.135)]:
        cord(c,weight,[pt(h,i/80,.153) for i in range(81)],r)
    for q in (0,1):
        cord(gold,weight,[pt(i/26,q,.084) for i in range(27)],.259)
    stitchline(weight,lambda q:pt(.84,q,.186),67,vellum,.071)
    for i in range(19):
        q=(i+.5)/19
        cord(gold,weight,[pt(t,u,.139) for t,u in [(.904,q-.018),(.865,q),(.904,q+.018),(.941,q),(.904,q-.018)]],.094,5)
    # Sunburst and paired wings embroidered on the back of the mantle.
    for side in (-1,1):
        for n in range(5):
            # Follow every pleat, including the valleys between ridges.
            def feather(t,w):
                q=.354+(.043+t*(.098+.017*n))*side
                y=.457+.058*n-.179*t+.052*sin(t*pi)
                return pt(y+w*.039*(.18+sin(t*pi)**.65),q,.287)
            panel_grid(gold if n%2==0 else brass,weight,[[feather(i/26,k/2) for i in range(27)] for k in range(3)])
            cord(aurum,weight,[feather(i/26,0) for i in range(27)],.078)
    stamp(weight,pt(.557,.354,.49),(0,1,-.16),3.75)
    for s in (-1,1):
        for q in range(3):
            u=.354+s*(.044+.045*q)
            cord(brass,weight,[pt(t,u,.16) for t in (.188,.271,.345)],.109)

def fencing_trim():
    j='sword'
    # Leather braid wrapped tightly under the fingers and a basket with
    # a chiselled rib. Keep blade surfaces registered with the combat marker.
    for sign in (-1,1):
        for i in range(2):
            def turn(t):
                a=t*3.1*pi*sign+pi*i
                return V((-25+1.62*sin(a),t*19.9-9.17,78+1.62*cos(a)))
            cord(brass if sign<0 else cuir,j,[turn(l/72) for l in range(73)],.146,5)
    for h in (-9.45,10.74):
        disc(blued,j,(-25,h,78),(0,1,0),2.02,.91)
        for d in (-1,1):disc(aurum,j,(-25,h+.6*d,78),(0,1,0),2.1,.22)
    for sign in (-1,1):
        cord(gold,j,[(-25+sign*x,y,78) for x,y in [(.95,-13),(.67,-32),(.48,-63),(.38,-76)]],[.22,.16,.12,.026])
    for h in (3.41,4.2,5.93):
        ring(aurum,j,(-25,-12.04,78),(1,0,0),(0,0,1),h,.126,32)
    for i in range(12):
        t=tau*i/12
        ball(blued,j,(-25+5.23*sin(t),-12.14,78+5.23*cos(t)),.34)
    # Bronze bosses and an inset enamel shield face.
    j='shield'
    for r,z,c in [(14.7,36.63,aurum),(12.48,36.82,brass),(10.1,38.52,aurum)]:
        ring(c,j,(z,0,80),(0,1,0),(0,0,1),r,.3,44)
    for i in range(12):
        t=i*tau/12
        for sign in (-1,1):
            cord(gold,j,[(z,r*sin(t+sign*dt),80+r*cos(t+sign*dt)) for z,r,dt in
                [(36.91,14.4,0),(37.04,12,.132),(39.45,9,.087),(41.53,5,0)]],[.13,.37,.31,.136])
        ball(aurum,j,(37.02,13.43*sin(t),80+13.43*cos(t)),.465)
    stamp(j,(41.93,0,80),(1,0,0),5.04)

def breeches():
    # Buckled leather garters and a reinforced tongue down each shin.
    for s,a in [(1,'l'),(-1,'r')]:
        x=s*10
        j='shin_'+a
        for i in range(2):
            def pt(t,b=0):
                return V((x+sin(t)*s*(7.1+b),.56-(7.93+b)*cos(t),35.9+3.68*i+1.18*cos(t)))
            cord(darkrim,j,[pt(tau*l/40) for l in range(41)],.647)
            stitchline(j,lambda t:pt(t*tau,.62),28,stitch,.08)
            cord(gold,j,[pt(.755+u,.729)+V((0,0,z)) for u,z in
                 [(-.24,-1.23),(-.24,1.23),(.24,1.23),(.24,-1.23),(-.24,-1.23)]],.234)
            cord(aurum,j,[pt(.73,.88),pt(.99,.88)],.211)
        for d in (-1,1):
            pts=[(x+d*s*3.54,-6.27,34),(x+d*s*2.9,-6.11,29),(x+d*s*2.33,-5.27,21),(x+d*s*2.1,-5.15,15)]
            cord(cuir,j,pts,.393)
            for p in pts:ball(brass,j,p,.372)
        # Thin instep piping and welt.
        cord(cuir,'foot_'+a,[(x+5.7*sin(tau*i/52)-.62*s*cos(tau*i/52),-6.46-14.08*cos(tau*i/52),3.22)
              for i in range(53)],.285)

def waistkit():
    # A two-part sash, punched sword belt and a lapped pouch over the left hip.
    for i in range(2):
        def at(a,t):
            z=93.9+5.42*i+t*5.84+1.11*sin(a-.9*i)+.59*cos(a*3+2*t)
            f=.45*sin(pi*t)+.26*cos(5*a+2*t)-.38*i+.19*sin(9*a+3*t)
            return V(((18.84+f)*sin(a),-(13.94+f)*cos(a),z))
        rings(oxblood if i==1 else claret,torso,[[at(q*tau/56,t) for q in range(56)]
            for t in (0,.09,.26,.59,.78,.92,1)])
    def belt(a,t,bias=0):
        d=.19*sin(pi*t)+bias
        return V(((19.74+d)*sin(a),-(15.27+d)*cos(a),95.31+6.84*t+1.51*cos(a+.83)))
    rings(cuir,P,[[belt(i*tau/54,t) for i in range(54)] for t in (0,.09,.5,.92,1)])
    for h in (.06,.94):
        cord(darkrim,P,[belt(i*tau/54,h,.19) for i in range(55)],.23)
        stitchline(P,lambda t:belt(t*tau,.17 if h<.5 else .83,.229),68,stitch,.077)
    for i in range(26):
        a=tau*i/26
        if i not in (0,1,25):ball(brass,P,belt(a,.5,.22),.43)
    stamp(P,belt(-.07,.51,.37),(0,-1,.04),4.03)
    for a in (-.453,.33,1.71,2.77,-2.86,-1.42):
        panel_grid(hide,P,[[belt(a+u,t,.48) for u in (-.068,0,.068)] for t in (-.12,.1,.79,1.12)])
        for h in (.03,.91):ball(aurum,P,belt(a,h,.6),.398)
    # Shaped, tongued closure over the pouch gusset.
    section(cuir,P,[(79,3.8,2.55,11,13.48),(80,6.17,3.9,11,13.48),(84,6.76,3.95,11,13.48),
        (94,6.28,3.83,11,13.48),(97,5.79,3.32,11,13.48)],slices=30)
    def flap(t,q):
        return V((11+q*(6.35+.44*sin(3*t)),17.84-2.95*q*q-1.11*(1-t)**6,96.8-t*(10.69-3.68*q*q)))
    panel_grid(leather,P,[[flap(i/12,q/10) for q in range(-10,11)] for i in range(13)])
    cord(darkrim,P,[flap(1,i/16) for i in range(-16,17)],.266)
    stitchline(P,lambda q:flap(.91,q*2-1)+V((0,.13,0)),14,vellum)
    stamp(P,(11,17.92,88.25),(0,1,0),1.53)
    ring(gold,P,(-12.72,12.41,95.26),(1,0,0),(0,0,1),2.32,.366)
    for i in range(3):
        t=i-1
        cord(cuir,P,[(-12.6,12.42,93.13),(-12.52+t*1.71,14.92,89.79),(-12.8+t*2.65,15.92,85.62+t)],.264)
        stamp(P,(-12.8+t*2.65,16.04,84.82+t),(0,1,0),1.04)


exec((src/'Tailoring.py').read_text(encoding='utf-8-sig'))

def roadcoat():
    fitting('Knee guards',knees)
    fitting('Boot fittings',breeches)
    fitting('Split coat',split_skirts)
    fitting('Doublet and harness',doublet)
    fitting('Riding mantle',riding_mantle)
    fitting('Sword belt',waistkit)
    fitting('Madder scarf',neckcloth)
    duelgear()
    fencing_trim()
