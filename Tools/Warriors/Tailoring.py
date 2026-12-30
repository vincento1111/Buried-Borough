"""The Road Duelist's cloth and armour patterns. All allowances in bind-pose cm."""
padded=shade('Undyed gambeson','A79373',7)
peytral=shade('Sooted leather','42262A',2)
marine=shade('Ink blue cuirass','253C4C',0)
gunmetal=shade('Riveted mail','86919B',6)
twill=shade('Tidewater twill','204653',5)
claret=shade('Madder','8E2030',13)
welt=shade('Saddle edges','834736',2)
faded=shade('Ochre thread','C89A63',7)
pattern_pieces={}

def fitting(name,make,*args):
    first=len(vertices)
    make(*args)
    pattern_pieces.setdefault(name,[]).append((first,len(vertices)))

def faced(c,j,fn,across,up,thickness,inside=darkrim,flip=False):
    """Face a panel along its cut. The same parameterization produces the
    lining and four exposed cut edges. Thickness is measured by fn's offset."""
    a=list(across)
    if flip:a.reverse()
    b=list(up)
    outer=[[fn(x,y,0) for x in a] for y in b]
    lining=[[fn(x,y,-thickness) for x in a] for y in b]
    panel_grid(c,j,outer)
    panel_grid(inside,j,list(reversed(lining)))
    for i in [0,-1]:
        low,high=(lining,outer) if i==0 else (outer,lining)
        panel_grid(inside,j,[low[i],high[i]])
        panel_grid(inside,j,[[r[i] for r in high],[r[i] for r in low]])

def sleeve(s,j,surface):
    # Curved channels in padded linen compress at the crook of the elbow.
    # Layered over the continuous undersleeve to keep the flex watertight.
    def quilt(a,t,bias=0):
        z=100+25*t+.55*cos(2*a)*t
        crease=swell(z,110.4,4.8)
        phase=12*a+.17*(z-110)*s+.45*sin(a)
        gather=.36*crease*sin(z*1.81+1.93*sin(a)+s*.45)
        lift=.48+.35*(.5-.5*cos(phase))**.45+gather
        lift+=.42*swell(z,107,1.31)+.23*swell(z,117,.93)
        lift*=ease((z-101)/6.)
        return surface(z,a,lift+bias,'')
    rings(padded,j,[[quilt(tau*i/60,b/30) for i in range(60)] for b in range(31)],False)
    for i in range(12):
        def seam(t):
            t=.21+t*.66
            a=(tau*i-.17*(25*t-10)*s-.45*sin(tau*i/12))/12
            return quilt(a,t,.064)
        cord(wheat,j,[seam(i/16) for i in range(17)],.048,4)
    # An inclined cuff. The mail stands off the gambeson and has a leather
    # binding folded back underneath its lower edge, with paired brass rivets.
    def chain(a,t,bias=0):
        z=119.6+t*28.5-(1-t)*1.32*sin(a)*s+.35*cos(3*a+t)
        lift=1.07+.13*cos(3*a+.16*z)+.115*sin(1.09*z+3*a)
        lift-=.57*ease((z-137)/10.)+.27*max(-s*sin(a),0)
        return surface(z,a,lift+bias,'')
    rings(gunmetal,j,[[chain(tau*i/48,b/26) for i in range(48)] for b in range(27)],False)
    rings(peytral,j,[[chain(tau*i/48,t,b) for i in range(48)] for t,b in
        [(.057,-.77),(-.019,-.67),(-.027,-.13),(-.021,.18),(-.014,.29),(.043,.29),(.059,.16),(.055,-.15)]],False)
    for t,col,rad in [(-.013,welt,.118),(.048,brass,.097)]:
        cord(col,j,[chain(i*tau/48,t,.28) for i in range(49)],rad)
    stitchline(j,lambda t:chain(t*tau,.005,.323),35,faded,.053)
    for u in (-1.24,-.88,.59,.95):
        ball(brass,j,chain(s*(pi/2+u),.023,.35),.2,6)

def shoulder(s,j,surface):
    # A shallow pad turns up over the acromion. Stop it well short of the
    # armpit. The medial edge moves with the clavicle, the tip with the arm.
    def dome(u,t,bias=0):
        a=s*(pi*.5+u*(1.59+.42*t))
        low=129.7+4.4*u*u-.92*swell(u,-.28,.39)
        z=low+(147.93-low)*t
        d=1.46+.47*sin(t*pi)+.23*cos(2*u)+.12*sin(5*u+.79*t)+bias
        p=surface(z,a,d,'')
        p.z+=ease((z-141)/7)*(.78+d*.68)
        p.x-=s*2.7*t**4
        return p
    faced(gunmetal,j,dome,[i/18 for i in range(-18,19)],[i/16 for i in range(17)],.77,peytral,s<0)
    # Saddle leather curves over both shoulders. A raised finished edge
    # and contrasting welt make the change of material visible in profile.
    for sign in (-1,1):
        def side(q,t,b=0):
            return dome(sign*(.835+q*.17),t,.24+b+.14*sin(pi*q))
        faced(cuir,j,side,[0,.09,.48,.86,1],[i/16 for i in range(17)],.37,flip=sign*s<0)
        cord(welt,j,[side(0,t/24,.062) for t in range(25)],.154)
        stitchline(j,lambda t:side(.29,t,.091),17,faded,.061)
        for t in (.04,.46,.88):ball(gold,j,side(.53,t,.16),.29,7)
    def hem(u,t,b=0):return dome(u,.114*t,.23+b+.13*sin(pi*t))
    faced(cuir,j,hem,[i/20 for i in range(-20,21)],[0,.16,.46,.82,1],.43,flip=s<0)
    for t,col,g in [(0,welt,.21),(.96,brass,.111)]:
        cord(col,j,[hem(u/20,t,.085) for u in range(-20,21)],g)
    stitchline(j,lambda x:hem(x*2-1,.37,.09),23,faded,.062)
    for u in (-.87,-.57,.57,.87):ball(gold,j,hem(u,.56,.16),.28)
    # Short, overlapping blued-steel lames protect the sword side.
    # Each upper lip is buried under the next plate. Keep a broad band
    # of mail exposed below the leather shoulder on the other side.
    for k in (range(3) if s<0 else [2]):
        def cap(u,t,b=0):
            low=[.008,.245,.512 if s<0 else .63][k]+.054*u*u-.041*swell(u,0,.24)
            y=low+([.379,.664,1][k]-low)*t
            lift=.59+.18*k-.224*t+.31*sin(pi*t)+.21*swell(u,0,.115)
            lift+=.088*cos(5*u*pi)*sin(pi*t)**2
            return dome((.763+.108*t)*u,y,lift+b)
        faced(marine if k!=2 else blued,j,cap,[i/17 for i in range(-17,18)],[i/9 for i in range(10)],.32,flip=s<0)
        for h,c,r in [(0,gold,.19),(.114,brass,.094)]:
            cord(c,j,[cap(q/18,h,.081) for q in range(-18,19)],r)
        for sign in (-1,1):
            cord(brass,j,[cap(sign,i/10,.03) for i in range(11)],.138)
            for u in (.38,.83):ball(aurum,j,cap(sign*u,.244,.09),.23)
            if k==2:
                for i in range(3):
                    a=.17+i*.192
                    cord(gold,j,[cap(sign*(a+du),t,.067) for du,t in
                         [(0,.33),(.04,.44),(.077,.58),(.129,.71)]],[.033,.147,.105,.018])
        if k==2 and s<0:
            stamp(j,cap(-.26,.44,.26),(s,-.45,.68),2.13)

def neckcloth():
    # One piece of bias-cut cloth. Pinch its right-hand end under the brooch,
    # let the front drop freely, then tuck the last turn high behind the neck.
    # Measure fold spacing along the drape, not at constant world heights.
    def fold(a,t,bias=0):
        u,v=sin(a),cos(a)
        gather=swell(u,.756,.27)*max(0.,v)
        front=max(v,0)
        low=142.46+6.7*u*u-7.82*front**2+1.94*sin(2*a+.18)+.9*sin(a+.45)
        high=153.82-2.22*v+1.16*sin(a-.53)+.53*cos(3*a+.57)
        h=t+.117*sin(pi*t)*sin(2.4*t+2*a+.72)+.053*sin(t*tau)*cos(3*a-1.6*t)
        z=low+(high-low)*h
        z+=.31*sin(4*a+5*t)*sin(pi*t)+.18*sin(9*a+10*t)*gather
        # The compressed valleys and the rounded crests run at different
        # angles, dying out along the bias rather than forming concentric bands.
        b=t+.087*sin(2*a+.67+2*t)+.035*sin(5*a+4*t)
        r=.29*cos(3*a-5*t)+.19*sin(6*a+1.7*t)
        r+=.89*swell(b,.125,.089)-.57*swell(b,.236,.043)
        r+=1.36*swell(t,.39+.098*sin(2*a+.47),.117)-.68*swell(t,.545+.075*sin(2*a),.046)
        r+=.85*swell(b,.676,.086)-.59*swell(b,.775,.043)
        r+=.73*swell(t,.857+.035*cos(a),.067)-.27*swell(t,.92,.026)
        r+=.19*sin(24*t+6*a+.58*sin(a))*sin(pi*t)+.14*sin(10*a+9*t)*swell(t,.32,.26)
        r+=.28*sin(68*t+4*a)*gather
        r*=.55+.45*sin(pi*t)
        d=r+bias
        radius=18.74-10.37*h+.92*sin(pi*h)
        # Spread the collar over the trapezius where it meets the cape.
        x=(radius+d)*u+(.67*sin(1.7+6*t)+.38*u)*sin(pi*t)
        y=-(16.62-7.65*h+1.28*sin(pi*h)+.85*front+d)*v+.02-.8*h
        return V((x,y,z))
    n=104
    def rows(t,b=0):return [fold(i*tau/n,t,b) for i in range(n)]
    rr=[rows(i/48) for i in range(49)]
    # Soft turn under the jaw and a shaded lining visible at either edge.
    for ring_id,edge,dz in ((0,rr[0],.68),(1,rr[-1],-.63)):
        inner=[V((p.x*.59,p.y*.62,p.z+dz*2.7)) for p in edge]
        turn=[V((p.x*.974,p.y*.97,p.z-dz*.36)) for p in edge]
        lip=[p.lerp(q,.31)+V((0,0,-dz*.165)) for p,q in zip(edge,inner)]
        if ring_id:rr+=[turn,lip,inner]
        else:rr=[inner,lip,turn]+rr
    rings(claret,C,rr,False)
    # The loose end sweeps down from the right, gathers at the left shoulder,
    # folds back into the cowl, then reappears as two narrow wind-cut tails.
    def fall(f,t,bias=0):
        a=-1.52+f*2.41
        centre=.3+.45*(1-f)**2+.29*f**3-.12*sin(f*pi)
        w=(.27+.11*sin(pi*f))*(.36+.64*ease((1-f)*3.69))
        m=centre+(t-.5)*w
        p=fold(a,m)
        normal=V((sin(a),-cos(a),.38+.52*abs(sin(a)))).normalized()
        band=.66+.24*sin(t*pi)+.23*sin(2*pi*t+.56*sin(f*7))
        shift=(band-.86*(1-ease(f*4))-.39*ease((f-.91)/.09))
        p+=normal*(shift+bias)
        p.z+=.52*sin(pi*f)*sin(t*pi)+.18*cos(t*pi*3+f*4)
        return p
    faced(cardinal,C,fall,[i/66 for i in range(67)],[i/12 for i in range(13)],.33,oxblood)
    cord(oxblood,C,[fall(i/66,0,.01) for i in range(67)],.127)
    cord(claret,C,[fall(i/66,1,.04) for i in range(67)],.093)
    stitchline(C,lambda t:fall(t,.106,.066),49,flame,.049)
    # A two-colour woven selvedge on the hanging hem.
    for level,g,col in ((.025,.071,oxblood),(.056,.046,flame)):
        cord(col,C,[fold(i*tau/n,level,.056) for i in range(n+1)],g,5)
    for k in (-1,1):
        def tail(q,t,b=0):
            w=(2.84+.54*sin(t*pi))*(1-.18*t)
            x=-9.62-(5.27+k*5.87)*t+q*w-1.7*sin(pi*t)
            y=8.05+10.7*sin(t*pi*.56)+2.23*cos(4.72*t)+q*.87+sin(pi*q+.8*t)
            z=149.2-t*(27.66+k*6.66)+t**5*(q*2+k)
            return V((x,y+.56*sin(5.5*q-3*t)+b,z))
        faced(cardinal if k==1 else claret,C,tail,[i/8 for i in range(-8,9)],[i/25 for i in range(26)],.2,oxblood)
        for t in (.907,.939):cord(faded,C,[tail(j/9,t,.043) for j in range(-9,10)],.089)
        for sign in (-1,1):
            cord(oxblood,C,[tail(sign,i/25) for i in range(26)],.12)

def doublet():
    # Keep one continuous padded body under the buckled breast panels.
    bust(4,twill)
    # Centre insert below the plastron. Shoulder straps and lapped side panels
    # are cut on the same form as the mail.
    form=[V(p) for p in [(94,17.9,12.9),(101,17.35,12.42),(111,16.9,11.98),
          (120,18.,12.43),(129,20.06,13.89),(135,20.86,14.61),(141,21.03,12.12),
          (145,18.55,9.82),(149,12.1,8.35)]]
    def shell(a,h,d=0):
        i=next((i for i in range(len(form)-1) if h<form[i+1].x),len(form)-2)
        f=min(1.,max(0.,(h-form[i].x)/(form[i+1].x-form[i].x)))
        _,x,y=spline(form,i+f)
        v=cos(a)
        y+=max(v,0)*(.63*swell(h,133,6)*swell(abs(a),.48,.31))
        return V(((x+d)*sin(a),-(y+d)*v,h))
    def lining(u,t,b=0):return shell(.46*u,95+t*31,b)
    panel_grid(gunmetal,torso,[[lining(i/12,t/22) for i in range(-12,13)] for t in range(23)])
    for s in (-1,1):
        def panel(u,t,b=0):
            a=s*(.247+.141*t+u*1.56)
            d=.41+.095*sin(pi*t*3+2*u)+.27*(.5-.5*cos(16*u*pi))**.45
            return shell(a,97+t*30,d+b)
        faced(lagoon,torso,panel,[i/42 for i in range(43)],[i/16 for i in range(17)],.43,flip=s<0)
        cord(cuir,torso,[panel(0,t/24,.06) for t in range(25)],.31)
        stitchline(torso,lambda t:panel(.021,t,.06),25,faded,.06)
        for u in (.125,.375,.625):
            cord(storm,torso,[panel(u,t/18,.07) for t in range(19)],.089)
        for i in range(3):
            z=107.65+i*4.68
            p=panel(.014,(z-97)/30,.15)
            band=[V((s*.48,-(12.43+.08*i),z)),V((s*2.7,-12.66,z)),p]
            cord(cuir,torso,band,.31)
            disc(brass,torso,p,(0,-1,0),.42,.43,10)
            ball(aurum,torso,p+V((0,-.22,0)),.19)
            ball(gold,torso,band[0],.46)
    # A scalloped breastpiece sits a finger's breadth above the fitted sides.
    def chest(u,t,b=0):
        a=u*(1.99-.38*t)
        hem=120.65+3.46*sin(a)**2-1.24*swell(a,0,.32)
        h=hem+(146.7-hem)*t
        d=1.04+.36*sin(pi*t)+.18*swell(u,0,.064)-.48*ease((t-.72)/.28)+b
        return shell(a,h,d)
    faced(lagoon,torso,chest,[i/36 for i in range(-36,37)],[i/19 for i in range(20)],.65)
    for t,col,r in [(0,darkrim,.32),(.032,cuir,.17),(.093,brass,.085)]:
        cord(col,torso,[chest(i/40,t,.05) for i in range(-40,41)],r)
    stitchline(torso,lambda u:chest(2*u-1,.059,.096),63,faded,.056)
    for s in (-1,1):
        def tab(u,t,b=0):
            return chest(s*(.19+.23*t+.092*u),t,.33+.12*sin(pi*u)+b)
        faced(peytral,torso,tab,[0,.12,.43,.85,1],[i/24 for i in range(25)],.36,flip=s<0)
        cord(welt,torso,[tab(1,i/24,.055) for i in range(25)],.15)
        stitchline(torso,lambda t:tab(.15,t,.08),22,faded,.064)
        for t in (.11,.38,.72):ball(brass,torso,tab(.48,t,.094),.31)
    # Follow the ribcage all the way round the flank. The raised buckle and
    # keeper are seated on this same surface, including under build morphs.
    def strap(t,q,lift=0):
        h=101.2+t*44.6-.61*q
        a=-1.05+1.98*t+.055*q+.23*sin(t*tau-.64)*(.37-t)
        d=1.47+.93*ease((h-115)/6)-.045*q*q
        return shell(a,h,d+lift)
    crossbelt(mount=strap)
    stamp(C,(-12.93,-12.57,140.5),(-.54,-1,.21),2.52)

def split_skirts():
    # Short front facings part over the moving thigh. A vent at the back
    # lets the longer panels trail behind the legs without sealing the slit.
    for s in (-1,1):
        for front in (False,True):
            leg='thigh_'+('l' if s>0 else 'r')
            def weight(p):return mix(P,leg,ease((96-p.z)/(31 if front else 56))*.87)
            def cut(u,t,bias=0):
                a=.03+1.655*u+.32*t*(1-u)+.36*t*t*(1-u) if front else pi-.025-1.56*u-.14*t
                bottom=(65+3.1*s+9*u+3.7*sin(u*pi)) if front else (39+14.1*u+4.1*sin(3.91*u))
                z=99+(bottom-99)*t+1.2*sin(3*pi*u+.61*s)*t**3
                fold=(.76*sin(12*u+2*t)+.44*sin(23*u-1.2*t)+.52*cos(7*u-.62*t))*sin(t*2.1)
                r=fold+bias+(0 if front else -.72)
                return V((s*(19.24+5.73*t+2.18*sin(pi*t)+r)*sin(a),
                          -(14.39+5.52*t+2.1*sin(pi*t)+r)*cos(a),z))
            faced(twill if front else storm,weight,cut,[i/22 for i in range(23)],[i/18 for i in range(19)],.37,damask,front==(s>0))
            for u in (0,1):
                cord(cuir,weight,[cut(u,i/28,.009) for i in range(29)],.236)
                stitchline(weight,lambda t:cut(.025 if u==0 else .976,t,.076),28,faded,.055)
            for t,col,w in [(1,darkrim,.27),(.968,gold,.115),(.91,lagoon,.34)]:
                cord(col,weight,[cut(i/32,t,.128) for i in range(33)],w)

def knees():
    for s,a in [(1,'l'),(-1,'r')]:
        thigh='thigh_'+a
        x=s*10
        def weight(p):return mix('shin_'+a,thigh,(p.z-44.5)/12)
        def kneecap(u,t,bias=0):
            z=43.37+3.11*abs(u)**1.39+(12.46-4.77*u*u)*t
            angle=u*1.19
            d=.47*sin(pi*t)+.32*swell(u,0,.218)+bias
            return V((x+(6.91+d)*sin(angle),-.4-(7.94+d)*cos(angle),z))
        faced(peytral,weight,kneecap,[i/14 for i in range(-14,15)],[i/10 for i in range(11)],.65)
        for t in (0,1):
            cord(welt,weight,[kneecap(i/16,t,.14) for i in range(-16,17)],.201)
        for u in (-1,1):
            cord(brass,weight,[kneecap(u,t/10,.017) for t in range(11)],.141)
            for t in (.18,.82):ball(gold,weight,kneecap(u*.88,t,.127),.27)
        stamp(weight,kneecap(0,.5,.13),(0,-1,.08),1.67)
        def garter(t,b=0):
            angle=tau*t
            return V((x+(8.83+b)*sin(angle),-.6-(10.61+b)*cos(angle),69.41+.84*s*sin(angle)))
        def loop(t,d,h):
            p=garter(t,d)
            p.x=x+(p.x-x)*(.96+.076*ease(sin(t*tau)*s))
            p.z+=h
            return p
        rings(cuir,thigh,[[loop(i/48,b,h) for i in range(48)] for b,h in
            [(-.56,-1.47),(.03,-1.45),(.16,-1.3),(.22,.74),(.22,1.3),(.05,1.45),(-.56,1.47)]],False)
        for h in [-1.12,1.12]:
            stitchline(thigh,lambda t:loop(t,.25,h),41,faded,.078)
        for t in (.105,.176):ball(gold,thigh,loop(t*s,.18,0),.42)

