"""An itinerant duelist. Soft tailoring, open face, battered hat and a smallsword."""
slate=dye("Storm","34484A",.81)
stitch=dye("Cord","A58359",.71)
flax=dye("Flax","BEAB8B",.82)
umber=dye("Beard","442E29",.86)
tan=dye("Terra","C2825E",.78,0,.24)
grey=dye("Pewter","918477",.84)
sienna=dye("Sienna","9C3E22",.81)
felt=dye("Felt","302C30",.89)
shadow=dye("Crease","733D36",.87)

def duelist(face=None,form=None,covered=True):
    # Riding coat with split lapels and a line of dull brass hooks.
    if form:form(4,slate)
    else:loft(slate,torso,[(93,18,12),(104,16,11.5),(114,16,11.7),(127,19,13.7),
        (139,21,14.4),(144,21,12),(149,13,9)],18)
    if covered:loft(tan,C,[(140,6,6),(151,6.6,6),(161,6.4,6)],14)
    for s in (-1,1):
        plate(felt,torso,[(2*s,-16,113),(14*s,-12,136),(8*s,-13,137),(16*s,-10,146),
            (7*s,-11,147),(1*s,-15,132)],(0,-2,0),stitch,.32)
        for i in range(5):ball(brass,torso,(4*s,-13.6,107+4*i),.74)
        # Fitted sleeves and rolls are cut with the arm in Anatomy.limbs.
    # Half cape cut diagonally over the shield arm, with a second layer and reinforced seams.
    for layer in (0,1):
        rr=[]
        for i in range(6):
            row=[]
            u=i/5
            for j in range(19):
                a=-1.24+j*.239
                radius=(13+20*u+layer*.9)*(1+.044*cos(5*a))
                z=153-10*u-(u**1.65)*(13+15*(1+sin(a+.8)))+layer*11*u
                row.append((8*u+sin(a)*radius,cos(a)*(radius*.74+u),z))
            rr.append(row)
        vv=[v for row in rr for v in row]
        geom(slate if layer==0 else felt,C,vv,[(j,j+1,j+20,j+19) for j in range(95) if j%19!=18])
        path(stitch if layer else hide,C,rr[-1],.54)
        for i in (0,-1):path(hide,C,[row[i] for row in rr],.6)
    # Crossbody satchel and rolled bedroll on the back.
    strap(leather,torso,[(15,-10,146),(11,-16,136),(-5,-16,116),(-17,-10,103)],5,stitch)
    strap(leather,torso,[(-16,12,104),(-8,24,115),(6,24,135),(14,9,147)],5,stitch)
    for i in range(5):
        x=6-2.8*i;z=131-3.4*i
        line(brass,C,(x-1.6,-18,z+1.4),(x+1.6,-18,z-1.4),1.2)
    for i in range(3):band(sienna,P,98+i*3,19.5,15,4,n=18)
    band(hide,P,96,20,16,5.5,n=18)
    for i in range(-4,5):ball(brass,P,(i*3.6,-16.3+.04*(i*3.6)**2,96),.78)
    ring(brass,P,(4,-17,96),(1,0,0),(0,0,1),3.7,.76)
    loft(leather,P,[(79,9,4),(81,12,5),(100,12,5),(103,10,4)],10,-10,15)
    loft(rust,P,[(90,12.5,5.8),(99,12,6),(104,10,4)],10,-10,15)
    ball(brass,P,(-10,21,92),1.4)
    line(flax,P,(-20,17,107),(13,17,104),5.4,14)
    for x in [-15,8]:disc(hide,P,(x,17,105-x*.09),(1,0,-.09),5.95,2.4)
    for i in range(3):
        loft(sienna if i!=1 else rust,C,[(139+i*4,11,11),(143+i*4,15-i,14-i),
            (146+i*4,12-i,12-i)],16,fold=.042)
    ball(brass,C,(12,-11,141),2.6)
    if face:face(True)
    else:old_face()
    if covered:hat()
    duelgear()

def old_face():
    # Face, cheek planes, crow's feet and a greying beard.
    loft(tan,H,[(152,4,5,0,-2),(155,6.3,8,0,-1),(159,7.1,9.1),(163,8.3,10.2),
        (166,8.5,10.1),(171,8.9,10),(175,8,9),(178,5.5,7),(180,1,2)],18)
    for s in (-1,1):
        ball(tan,H,(s*8.15,.1,162),(1.6,1.7,3.3))
        line(shadow,H,(s*1.35,-10.25,164.1),(s*6.2,-7.95,164.6),(.6,.39))
        line(linen,H,(s*1.7,-10.26,164.06),(s*5.25,-8.57,164.54),(.33,.39))
        ball(void,H,(s*3.33,-9.93,164.23),(.57,.4,.6),8)
        path(umber,H,[(s*.99,-10.56,165.4),(s*4.18,-10,166.4),(s*6.64,-7.31,165.85)],(.5,.8,.2))
        path(umber,H,[(s*7.9,-4,168),(s*7,-5,159),(s*5,-7,154),(s*.9,-7.9,151)],(1.9,1.65,2.2,2.5))
        path(grey,H,[(s*8,-4.8,166),(s*7,-6.5,158.7),(s*4,-9,153)],(.66,.62,.06))
        path(umber,H,[(0,-10.4,158.7),(s*2.6,-10,158.5),(s*4.4,-9.2,156)],(.68,1.05,.19))
    plate(tan,H,[(-.86,-10.1,165.6),(-1.85,-10.4,160.2),(0,-11.2,159.5),
        (1.85,-10.4,160.2),(.86,-10.1,165.6)],(0,-2.36,-1.62))
    line(shadow,H,(-2.7,-9.7,156.9),(2.7,-9.7,156.8),.32)
    loft(umber,H,[(148,2,2,0,-7),(152,5,4,0,-6),(155,6,4.7,0,-5)],12)
    for i in range(4):line(grey,H,(-3+i*1.9,-9.6,154),(-2+i*1.3,-9.5,149+i%2),(.33,.04))
    line(shadow,H,(-5.65,-8.25,163),(-3.9,-9.18,160),.19)
    for i in range(19):
        a=-1.85+i*.206
        x=sin(a)*8.6;y=cos(a)*9.4
        path(umber if i%4 else grey,H,[(x,y,172),(x*1.1,y*1.13,163),(x*.95,y*1.2+2,153+i%4)],(2.42,2.19,.18),6)
def hat():
    # Folded brim, low crown, hat cord and two wind-bent goshawk feathers.
    brim=[]
    for i in range(40):
        a=tau*i/40
        brim.append((21*sin(a),23*cos(a),170+9*max(0,sin(a))**4+1.7*sin(a*3)+cos(a)))
    geom(felt,H,[(0,0,173)]+brim,[(0,1+i,1+(i+1)%40) for i in range(40)])
    path(hide,H,brim+[brim[0]],.68,6)
    loft(felt,H,[(169,12,14),(174,11,13),(180,9.8,11),(182,8.9,10),(183,4,8)],20)
    band(leather,H,174,11.7,13.6,4.2,n=20)
    for i in (0,1):
        pts=[(11,0,175),(12+i*2,8,183),(12+i*3,19,187+3*i),(10+i*4,28+8*i,183+5*i)]
        path(flax if i else sienna,H,pts,(.4,2.2,1.7,.08),5)
        path(brass,H,pts,.24,5)
    disc(brass,H,(11.5,0,175),(1,0,0),2.61,1.5)
def duelgear():
    # Compact iron buckler and swept hilt.
    j='shield'
    line(hide,j,(25,-1,71),(25,-1,89),2)
    for z in (71,89):line(iron,j,(25,-1,z),(32,-1,z),1.65)
    disc(iron,j,(33,0,80),(1,0,0),17,3.6,24)
    ball(mail,j,(35,0,80),(7,11,11),16)
    for r in (16.6,11):ring(brass,j,(35,0,80),(0,1,0),(0,0,1),r,.77)
    for i in range(8):
        t=i*tau/8
        ball(steel,j,(35.2,14*cos(t),80+14*sin(t)),.9)
    j='sword'
    line(hide,j,(-25,13,78),(-25,-13,78),1.62)
    ball(brass,j,(-25,13,78),2.6)
    disc(brass,j,(-25,-11,78),(0,1,0),6.2,2,16)
    path(brass,j,[(-25,11,78),(-26,5,68),(-26,-6,67),(-25,-11,75),(-25,-11,88),(-25,-16,90)],1.08)
    for s in [-1,1]:
        path(brass,j,[(-25,5,70),(-25+7*s,-3,76),(-25+5*s,-9,84),(-25,-11,86)],.82)
    rings(steel,j,[[(-25+x,y,78+h) for x,h in [(-w*.45,0),(0,-w),(w*.45,0),(0,w)]]
        for y,w in [(-12,2),(-27,1.55),(-82,1.05),(-98,.04)]])
    line(edge,j,(-25,-13,79.8),(-25,-97,78),(.45,.05),5)
