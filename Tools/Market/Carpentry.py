"""Modular, south-facing market canopies, recessed shop fronts and overlapping courses of slate."""
def table():
    # Mortise posts, knees, pegs, planked dry counter and slatted storage below.
    for i in [-1,1]:
        for s in [-1,1]:
            x,y=i*212,s*99
            z=239 if s>0 else 287
            timber(beam,(x,y,1),(x+i*.8,y,z+8),14)
            for h in (9,18,z-64,z-58,z+1):
                box(brass if h>100 else iron,(x,y,h),(17,17,4))
            timber(oak,(x,y,z-55),(x-i*53,y,z-4),9)
            timber(ash,(x,y,z-48),(x,y-s*44,z-3+9*s),7)
            for d in range(5):disc((REED,0xb38a5e),j,(x,y,z-18+d*2.7),(0,0,1),11.1,2.4,10)
            ball(brass,j,(x,y,z+11),(8,8,11))
        for t in (12,75,240 if i>0 else 288):
            if t>100: timber(oak,(-222,i*100,t-26),(222,i*100,t-26),12)
            else:box(beam,(0,i*57,t),(435,10,14))
        timber(beam,(i*211,-137,286),(i*211,145,205),10)
        for k in range(19):
            x=k*21.9-197
            box(tint(ash,U(.76,1.08)),(x,i*59,44),(21.2,6,69),.76,(0,U(-1.4,1.4),0))
            stud((x,i*62.4,72),1.04,iron)
        for k in range(6):
            box(oak,(i*210,k*20-50,44),(8,19.5,73))
        timber(light,(0,i*66,13),(i*204,i*66,78),9)
        for s in [-1,1]:
            box(beam,(s*207,i*61,44),(14,13,87))
            for z in [10,77]:stud((s*207,i*68,z),1.9,brass)
    for k in range(7):
        box(tint(ash,U(.83,1.21)),(0,21*k-63,86+U(-.3,.3)),(U(452,460),20.53,9),1.15)
    for end in (-1,1):box(iron,(end*227,0,86),(4,148,10))
    for k in [-1,0,1]:box(beam,(k*173,71,82),(9,14,9))
    box(light,(0,70,94),(446,6,8))

def canopy(red):
    primary=(WEAVE,0xac3f28 if red else 0x206b6e)
    for k in range(-4,5):
        cx=k*54
        c=linen if k%2 else primary
        def at(u,v,sz=0):
            x=cx+u*54
            y=v*292-141
            z=321-65*v-18*sin(v*pi)-18*(1-(x/260)**2)+2*cos(u*2*pi)+1.4*sin(5*v*pi+k)
            return (x,y,z+sz)
        for i in range(6):
            for r in range(12):
                panel(c,[at(i/6,r/12),at((i+1)/6,r/12),at((i+1)/6,(r+1)/12),at(i/6,(r+1)/12)])
        # Dipped, scalloped valance and a stitched ochre border.
        def fringe(u,v):
            x,y,z=at(u,1)
            return (x,y+v*2+2*sin(2*pi*u),z-v*(21+17*sin(pi*u)**.67))
        for i in range(12):
            for a,b,col in [(0,.76,c),(.76,.81,(WEAVE,0xcca15a)),(.81,1,c)]:
                panel(col,[fringe(i/12,a),fringe((i+1)/12,a),fringe((i+1)/12,b),fringe(i/12,b)])
        tube((WEAVE,0xf2bc62),[fringe(i/12,1) for i in range(13)],.85,5)
        tube(tint(c,.86),[at(0,i/16,.15) for i in range(17)],1.08,5)
        if k%2==0:
            x,y,z=fringe(.5,1)
            line(gilt,j,(x,y,z),(x,y,z-4),1.82)
            line((WEAVE,0xffbc53),j,(x,y,z-4),(x,y,z-13),(1.2,3.8))
    for s in (-1,1):
        tube(beam,[(s*212,-104,293),(s*223,-71,245),(s*224,2,218),(s*212,100,232)],1.13)
        for i in range(6):
            p=(s*(211+U(-4,4)),-29+i*12,217-11*sin(i*.66))
            tube((REED,0xcda55b),[p,(p[0],p[1],p[2]-16)],.5,5)
            for k in range(4):ball((PEEL,0xc34422),j,(p[0]+sin(k*4)*3,p[1],p[2]-10-4*k),(2.6,2.6,5),7)

def lantern():
    # Warm faceted panes floating inside a pierced metal lantern.
    loft((GLASS,0xffc766),j,[(-16,10.5,10.5),(10,13,13)],8,phase=pi/8)
    for z,r in [(-18,13),(-14,12),(9,14),(12,17)]:
        band(iron,j,z,r,r,2.6,n=8)
    loft(brass,j,[(12,17.4,17.4),(14,17,17),(17,12,12),(22,7,7),(27,4,4)],8)
    for i in range(8):
        a=(i+.5)*pi/4
        line(coal,j,(11*cos(a),11*sin(a),-17),(14*cos(a),14*sin(a),12),.96)
        stud((14*cos(a),14*sin(a),12),1.65,gilt)
    stud((0,0,-21),4.3,brass)
    ring(iron,j,(0,0,28),(1,0,0),(0,0,1),5,1.23)
    for i in range(4):
        a=i*pi/2
        ring(iron,j,(0,0,35+i*6),(cos(a),sin(a),0),(0,0,1),4.3,.88,10)

def wall():
    box((WALL,0xbd9e76),(166,0,132),(330,480,264),2)
    for i in [-1,0,1]:
        box(beam,(-4,226*i,132),(20,21,266),1.5)
        for z in [28,237]:
            box(oak,(-5,226*i,z),(24,26,10))
            stud((-18,i*226,z),1.8)
    for sign in (-1,1):
        for d in [0,1]:
            start=(216 if d else 14)*sign
            end=(158 if d else 71)*sign
            timber(beam,(-8,start,178),(-8,end,244),12)
            timber(oak,(-7,start,77),(-7,end,17),10)
    for z in [6,252]:
        box(beam,(-4,0,z),(32,482,20),1.7)
        box(ash,(-15,0,z+8),(13,482,6))
    for y in range(-210,211,42):
        timber(oak,(-34,y,244),(-8,y,221),10)

def arch(c,x,y,z,r,thick,wide,count,blocks=False):
    for i in range(count):
        a=i*pi/count+.005
        b=(i+1)*pi/count-.005
        depth=U(-1.2,1.3) if blocks else 0
        rr=[]
        for at in (x-wide*.5+depth,x+wide*.5):
            rr.append([(at,y+rad*cos(t),z+rad*sin(t)) for rad,t in [(r,a),(r+thick,a),(r+thick,b),(r,b)]])
        rings(tint(c,U(.84,1.1) if blocks else 1),j,rr)

def panes(warm):
    # Recessed leaded lancet with a sandstone hood, oak mullions and shutters.
    fill=(GLASS,0xed9e45) if warm else (GLAZE,0x345268)
    box(soot,(-9,0,55),(16,100,115))
    arch(soot,-8,0,108,.5,51,13,16)
    box(fill,(-18,0,55),(2,84,99))
    arch(fill,-18,0,105,.1,41.9,2,16)
    arch(trim,-20,0,107,48,13,18,11,True)
    arch(beam,-23,0,105,42,6,8,16)
    for s in [-1,1]:
        box(beam,(-24,s*46,54),(13,9,108))
        for i in range(2):
            box(tint(ash,.87+i*.24),(-16-i*7,s*(66+16*i),58),(7,17,110),.75,(0,0,s*21))
        for z in [19,86]:box(iron,(-25,s*74,z),(7,38,5),.43,(0,0,s*19))
        for i in [0,1]:
            x=-22
            y=s*(4+i*21)
            tube(coal,[(x,y,10),(x,y+s*14,33),(x,y,56),(x,y+s*14,79),(x,y,102)],1.18,5)
        tube(brass,[(-21,0,105),(-21,s*28,133)],1.33)
    box(oak,(-25,0,76),(9,6.6,146))
    for z in (55,104):
        box(beam,(-24,0,z),(9,86,6))
    for z,w in [(-6,142),(-16,126)]:
        box(trim,(-24,0,z),(57,w,12),2)
    for s in (-1,1):
        box(stone,(-18,41*s,-26),(30,14,22))
        if warm:
            for k in range(3):
                x=-53-U(-4,4)
                y=U(30,54)*s
                n=random.randint(7,15)
                tube((BARK,0x53603a),[(x+cos(i),y+5*sin(i*.6),2-i*4) for i in range(n)],.58,5)
                for i in range(n):
                    leaf((x,y+5*sin(i*.6),2-i*4),pi+(-1)**i*1.25,U(4,11),5,(LEAF,pick([0x345539,0x698043,0x58713a])))
            for i in range(6):
                ball((PEEL,pick([0xe3aa48,0xb13429])),j,(-47+U(-4,6),s*U(16,54),U(4,10)),U(2.5,4.2),6)

def door():
    box(soot,(-9,0,75),(20,174,151))
    arch(soot,-10,0,150,.25,82,19,17)
    arch(trim,-23,0,150,78,25,26,13,True)
    arch(beam,-25,0,150,68,11,14,19)
    for n in range(-5,6):
        y=n*12
        h=150+sqrt(68**2-(abs(y)+5.65)**2)
        box(tint(ash,U(.7,1.05)),(-21,y,h/2),(9,11.58,h))
    for s in (-1,1):
        for i in range(5):
            box(tint(stone,U(.8,1.16)),(-23,s*91,i*30+15),(32,25+U(-2,3),29.5),1.7)
        for z in (38,147):
            box(iron,(-30,s*43,z),(6,60,8))
            for i in (0,1,2):
                stud((-34,s*(18+i*20),z),1.8,gilt)
    ring(brass,j,(-34,4,96),(0,1,0),(0,0,1),8.7,1.6)
    stud((-33,4,104),4,gilt)
    box(trim,(-26,0,4),(85,183,12),1.6)

def roof(terracotta):
    colors=([0x9a4930,0x773526,0x8e3d25,0xb16139] if terracotta else [0x41495c,0x374657,0x4a5567,0x555869])
    # Overhanging eave with a slight sag. The two sides lap under a separate ridge.
    def at(x,t,sign,h=0):
        return (x,sign*t*267,212-229*t-76*t*(1-t)+7*sin(x*.016)+7*t**8+h)
    for x in (4,328):
        panel((WALL,0xae8b61),[(x,-242,0),(x,242,0),(x,0,209)],x<100)
    for s in (-1,1):
        for i in range(10):
            panel(beam,[at(x,t,s) for x,t in [(-56,i/10),(359,i/10),(359,(i+1)/10),(-56,(i+1)/10)]],s<0)
        for row in range(10):
            for k in range(14):
                x=-58+k*30+14*(row%2)
                a=row*.1
                b=a+U(.112,.13)
                high=U(10,13)
                pts=[at(x+dx,u,s,h) for dx,u,h in [(0,a,5),(29.8,a,5),(29.6,b-.014,high),(25,b,high+1),(5,b,high),(.5,b-.019,high)]]
                if s<0:pts.reverse()
                rings((SLATE,pick(colors)),j,[[(x,y,z-4) for x,y,z in pts],pts])
        tube(beam,[at(-52,i*.1,s,-3) for i in range(11)],9,8)
        tube(ash,[at(-60,i*.1,s,-1) for i in range(11)],3.3,6)
        for i in range(6):
            a=i/6
            timber(oak,at(-48,a,s,-9),at(344,a,s,-10),10)
        timber(beam,(-26,s*166,0),(-26,s*24,101),16)
        timber(beam,(-11,s*236,0),(-11,0,197),14)
    timber(oak,(-18,0,-6),(-18,0,205),19)
    box(beam,(-29,0,1),(47,489,19))
    for k in range(12):
        x=-74+k*37
        tube((SLATE,pick(colors)),[(x,0,226+7*sin(x*.016)),(x+41,0,224+7*sin((x+41)*.016))],(15,12),10)
    ring(gilt,j,(-50,0,69),(0,1,0),(0,0,1),28,3,18)
    for i in range(6):
        a=i*pi/3
        line(brass,j,(-50,0,69),(-50,25*cos(a),69+25*sin(a)),2)
    if terracotta:
        for i in range(7):
            box(tint(stone,U(.71,1.15)),(181,-111,89+i*27),(66,53,26),1.85)
        for h in (268,279):box(beam,(181,-111,h),(79,69,11))
        for x in (166,196):loft((SLATE,0x88442b),j,[(280,12,12),(322,10,10),(329,14,14)],10,x,-111)

def bell():
    loft(brass,j,[(0,99,99),(9,99,99),(19,92,92),(32,83,83),(58,67,67),(89,58,58),(141,52,52),(158,44,44),(169,24,24),(173,11,11)],32)
    for z,r in [(8,100),(17,96),(49,75),(104,59),(128,56.5),(145,53),(154,49)]:
        band(gilt,j,z,r,r,4.5,n=32)
    for i in range(16):
        a=i*tau/16
        stud((57*cos(a),57*sin(a),117),3.7,gilt)
    ball(iron,j,(0,0,-7),19,14)
    ring(iron,j,(0,0,183),(1,0,0),(0,0,1),22,7.3,18)

def pier():
    for k in range(9):box(tint(stone,U(.78,1.08)),(0,0,k*45+22.5),(96,96,44.5),3)
    for z,w,h in [(12,132,22),(33,121,18),(57,106,11),(370,106,14),(388,120,14),(407,133,18)]:
        box(trim,(0,0,z),(w,w,h),2.6)
    for s in [-1,1]:
        for t in [-1,1]:
            x,y=s*45,t*45
            loft(stone,j,[(39,11,11),(68,9,9),(352,9,9),(382,13,13)],10,x,y)
            for z in (62,71,348,356):band(trim,j,z,11,11,4,x,y,10)

def highstreet():
    # Shallow upper floor for the background. Silhouettes remain broken by
    # a stepped string course, exposed braces, slit windows and tall chimneys.
    box((WALL,0x927c6a),(14,0,131),(27,480,264))
    for z in (4,249):
        timber(beam,(-5,-240,z),(-5,240,z),19,17)
    for i in [-2,-1,0,1,2]:
        y=i*114
        timber(beam,(-9,y,0),(-9,y,259),13)
        if i==2:continue
        timber(oak,(-6,y,54),(-6,y+110,8),9)
        box(soot,(-9,y+57,145),(14,72,130))
        fill=(GLASS,0xc57840) if i==-1 else (GLAZE,0x29354a)
        for s in (-1,1):
            box(fill,(-18,y+57+s*14,145),(5,23,104))
        box(beam,(-22,y+57,158),(8,73,9))
        box(stone,(-17,y+57,77),(37,96,15))
    for i in [-1,1]:timber(beam,(-6,i*224,161),(-6,i*177,246),11)

def roundel():
    # Radial tracery, copper rays and the bell crest of the borough.
    for x,r,g,c in [(4,127,11,stone),(-6,116,7,trim),(-9,100,6,beam),(-14,94,2,gilt),(-15,36,4,brass)]:
        ring(c,j,(x,0,0),(0,1,0),(0,0,1),r,g,40)
    disc(coal,j,(1,0,0),(1,0,0),118,9,36)
    for i in range(12):
        a=i*tau/12
        y,z=cos(a),sin(a)
        def radial(r,w,x=-7):return(x,r*y-z*w,r*z+y*w)
        plate((GLASS,0xffac4a if i%2 else 0x82c6c1),j,
            [radial(41,0),radial(68,13),radial(89,0),radial(68,-13)],(-2,0,0),brass,2.)
        stud(radial(104,0,-13),3.7,gilt)
    crest(j,(-15,0,0),(-1,0,0),(0,0,1),34,0)
    for s in [-1,1]:
        x=-9
        timber(trim,(x,s*168,-177),(x,s*168,177),26)
        for z in (-169,-142,133,156):box(stone,(x,s*168,z),(41,42,18))
        box((WEAVE,0x712621),(x-22,s*168,-44),(5,69,219))
        for u in (-1,1):box(gilt,(x-26,s*168+u*30,-44),(2,3,219))
        crest(j,(x-26,s*168,14),(-1,0,0),(0,0,1),25,3)

def bracket():
    # Origin is the lamp centre, positive X runs back into the wall.
    box(beam,(62,0,40),(9,17,68))
    tube(iron,[(64,0,56),(26,0,61),(-4,0,59),(-11,0,51),(-5,0,47),(0,0,51)],2.5)
    tube(iron,[(60,0,14),(46,0,40),(29,0,56),(17,0,58)],2.33)
    stud((57,0,28),3.6,gilt)

def gatefoot():
    # Octagonal plinth and carved ribs framing each side of the water gate.
    slate=(ROCK,0x435467)
    loft(stone,j,[(0,82,70),(8,82,70),(16,78,67),(29,70,62)],8,phase=pi/8)
    loft(slate,j,[(22,71,63),(38,68,60),(51,56,48),(107,52,47),(125,62,54),(139,55,49),(160,28,21),(174,22,18)],8,phase=pi/8)
    for h,r in [(8,83),(30,70),(43,66),(49,60),(109,58),(116,61),(126,65),(133,61),(161,29)]:
        loft(gilt if h in [30,49,116,133,161] else brass,j,[(h-2,r-2,r*.89-2),(h,r,r*.89),(h+2,r-2,r*.89-2)],8,phase=pi/8)
    for side in (-1,1):
        for s in (-1,1):
            line(brass,j,(side*43,s*31,45),(side*41,s*31,116),4.6)
            for z in [52,105]:stud((side*45,s*32,z),5,gilt)
        crest(j,(side*52,0,81),(side,0,0),(0,0,1),26,3)
        plate((GLASS,0x76edff),j,[(side*56,0,68),(side*56,-8,81),(side*56,0,94),(side*56,8,81)],(side*4,0,0),gilt,1.34)

emit('Highstreet',highstreet)
emit('Roundel',roundel)
emit('Bracket',bracket)
emit('Gatefoot',gatefoot)
emit('Frame',wall)
emit('Stall',table)
emit('CanvasBlue',lambda:canopy(False))
emit('CanvasWine',lambda:canopy(True))
emit('Lamp',lantern)
emit('Shopsun',lambda:panes(True))
emit('Shopnight',lambda:panes(False))
emit('Door',door)
emit('Shingle',lambda:roof(False))
emit('Terracotta',lambda:roof(True))
emit('Bell',bell)
emit('Pier',pier)
emit('Brick',lambda:box((ROCK,0x757887),(0,0,0),(100,100,100),4.5))
