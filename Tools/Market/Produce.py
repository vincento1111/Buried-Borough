"""Fruit forms, woven hampers and a cooper's wares."""
def keg():
    # Build staves as independent tapered wedges around a shadowed inner cask.
    loft(soot,j,[(0,32,32),(25,37,37),(56,39.8,39.8),(87,37,37),(106,32,32)],24)
    levels=[(0,34),(3,35.8),(16,38.2),(32,40.5),(55,42.4),(79,40.5),(95,38.1),(108,35.6),(111,34.8)]
    n=18
    for i in range(n):
        grain=tint(pick([oak,ash,light,oak]),U(.83,1.14))
        rr=[]
        for z,r in levels:
            a=tau*i/n
            b=tau*(i+1)/n
            delta=U(-.18,.18)
            rr.append([((rad+delta)*cos(t),(rad+delta)*sin(t),z)
                for t,rad in [(a+.009,r-.69),(a+.026,r),((a+b)/2,r+.09),(b-.026,r),(b-.009,r-.69),(b-.009,r-3.1),(a+.009,r-3.1)]])
        rings(grain,j,rr)
    for z,r in [(8,37.9),(32,41.4),(79,41.4),(103,37.8)]:
        tilt=1 if z<50 else -1
        loft(iron,j,[(z+h,r+e+tilt*h*.137,r+e+tilt*h*.137) for h,e in [(-3.2,0),(-2.77,.57),(2.77,.57),(3.2,0)]],36)
        for t in range(9):
            a=t*tau/9+.137
            disc(brass,j,((r+.51)*cos(a),(r+.51)*sin(a),z),(cos(a),sin(a),0),1.22,1.24,8)
    for i in range(-4,5):
        x=i*7
        a,b=x-3.34,x+3.34
        f=lambda t:sqrt(32.4**2-t**2)
        rings(tint(light,U(.76,1.14)),j,[[(a,-f(a),z),(b,-f(b),z),(b,f(b),z),(a,f(a),z)] for z in [107.,109.]])
    disc(soot,j,(0,13,109.6),(0,0,1),4.8,1.4)
    disc(light,j,(0,13,110.5),(0,0,1),3.7,1.9)
    ring(beam,j,(0,-7,109.16),(1,0,0),(0,1,0),10,.41,18)
    tube(beam,[(x,y-7,109.19) for x,y in [(-6,-3),(-4,-1),(-3,4),(0,6),(3,4),(4,-1),(6,-3),(-6,-3)]],.55)

def hamper():
    reed=(REED,0xbe8545)
    loft((REED,0x754622),j,[(0,23,22),(3,24,23),(23,32,30),(25,32,30)],24)
    for i in range(20):
        a=tau*i/20
        line(tint(reed,.83),j,(24*cos(a),23*sin(a),1),(32.4*cos(a),30.5*sin(a),26),1.22,5)
    for i in range(9):
        z=3+2.55*i
        r=24.9+i*.95
        pts=[]
        for k in range(61):
            a=tau*k/60
            d=1.07*cos(10*a+i*pi)
            pts.append(((r+d)*cos(a),(r-1.6+d)*sin(a),z+.21*sin(a*4)))
        tube(tint(reed,U(.8,1.11)),pts,1.31,5)
    for sign in (-1,1):
        tube(light,[(sign*(32+sin(t)*4),-9*cos(t),24+10*sin(t)) for t in np.linspace(0,pi,14)],1.5)
        tube((REED,0xe3b067),[((32.8+sign*cos(16*t))*cos(t),(31+sign*cos(16*t))*sin(t),25+sign*sin(16*t)) for t in np.linspace(0,tau,104)],1.46,5)

def produce(kind,p=(0,0,0),k=1.0,az=0,tilt=0,full=True):
    profiles={
        'Pippin':[(0,.23),(.04,.65),(.25,.87),(.58,1),(.86,.95),(1,.7),(1.05,.41),(.91,.17),(.9,.06)],
        'Pear':[(0,.28),(.06,.68),(.24,.96),(.42,1),(.63,.77),(.91,.52),(1.17,.48),(1.32,.37),(1.41,.2),(1.38,.05)],
        'Gourd':[(0,.28),(.05,.69),(.18,.93),(.44,1),(.74,.97),(.97,.76),(1.06,.48),(1.02,.16),(.92,.07)],
        'Loaf':[(0,.72),(.11,.94),(.28,1.),(.6,.9),(.79,.65),(.92,.3),(.95,.12)]}
    peel={'Pippin':[0xbb2317,0xea3c13,0xa80c17,0xe73625],'Pear':[0xabbe39,0xd3c63c,0x999e29,0x9ab749],
          'Gourd':[0xc76916,0xe28c20,0xd64912,0xff972d],'Loaf':[0xc5803a,0xd18c45,0xad6029]}[kind]
    c=(CRUST if kind=='Loaf' else PEEL,pick(peel))
    n=24 if kind=='Gourd' else 16 if full else 11
    size={'Pippin':(6.7,6.45,12),'Pear':(6.15,6.25,12.6),'Gourd':(10.3,10.3,16),'Loaf':(17,8,11)}[kind]
    q=Euler((tilt,.23*tilt,az)).to_matrix()
    def v(x,y,z):
        return V(p)+q@V((x*size[0]*k,y*size[1]*k,z*size[2]*k))
    rr=[]
    for z,r in profiles[kind]:
        row=[]
        for i in range(n):
            a=tau*i/n
            d=r*(1+(.106*cos(8*a) if kind=='Gourd' else .034*cos(5*a))+.024*sin(3*a+z))
            row.append(v(d*cos(a)+(.17*z*z if kind=='Pear' else 0),d*sin(a),z+.019*r*sin(5*a)))
        rr.append(row)
    rings(c,j,rr)
    if kind=='Loaf':
        for offset in (-.62,-.23,.16,.55):
            tube((CRUST,0xf3c270),[v(offset+t*.27,t,.95-.48*t*t-.47*offset*offset) for t in np.linspace(-.53,.61,9)],k*.81,5)
    else:
        z=profiles[kind][-1][0]
        x=.32 if kind=='Pear' else 0
        tube(beam,[v(x,0,z),v(x+.06,0,z+.18),v(x-.13,.09,z+.43)],(1.16*k,.76*k,.57*k) if kind=='Gourd' else (.52*k,.37*k,.23*k),6)
        if full or random.random()<.54:
            leaf(v(x,0,z+.24),az+U(-1,1),U(5,9)*k,U(-1,1.6)*k,(LEAF,pick([0x73982c,0x4d762e,0x437f34])))

def bounty(kind):
    hamper()
    layers={'Pippin':[(10,22,21),(5,11,26),(1,0,26),(7,16,33),(2,6,40)],
            'Pear':[(10,22,21),(5,11,26),(1,0,29),(6,15,34),(2,6,39)],
            'Gourd':[(6,20,19),(1,0,21),(3,12,33)]}
    if kind=='Loaf':
        for i in range(6):
            produce(kind,(-13+(i%2)*26,(i//2-1)*15,21+U(-2,2)),.87,U(-.23,.23),.24)
        for i in range(3):produce(kind,((i-1)*13,0,31),1.02,1.63+U(-.27,.27),.29)
        return
    for n,r,z in layers[kind]:
        off=U(0,tau)
        for idx in range(n):
            a=off+tau*idx/n
            produce(kind,(r*cos(a),r*sin(a),z+U(-1.6,1.6)),U(.87,1.09),U(0,tau),U(-.54,.54),False)

def chest():
    for s in (-1,1):
        for i in range(4):
            box(tint(ash,U(.78,1.22)),(0,s*32,7+i*14),(80,4,13.42))
            box(tint(oak,U(.78,1.22)),(s*38,0,7+i*14),(4,61,13.42))
        for t in (-1,1):
            box(beam,(s*35,t*35,28),(8,6,58))
            for z in [5,51]:stud((s*35,t*38,z),1.2)
        timber(light,(-32,s*35,6),(32,s*35,51),6)
    for i in range(-2,3):box(ash,(i*15.3,0,55),(14.6,62,3))

emit('Cooper',keg)
emit('Crate',chest)
emit('Hamp',hamper)
for kind in ['Pippin','Pear','Gourd','Loaf']:
    emit(kind,lambda:produce(kind))
    emit(kind+'Hamp',lambda:bounty(kind))
