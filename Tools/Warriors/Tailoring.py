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

