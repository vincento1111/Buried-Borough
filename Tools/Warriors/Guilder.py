"""High density 4096 x 4096 albedo, tangent normal and packed PBR set.
A shared die repeats in the etched brass, brocaded wool and stamped leather.
The atlas preserves the Company UV layout and needs no additional draw calls.
"""
from pathlib import Path
src=Path(__file__).parent
atlas_path=src.parents[1]/'Borough'/'Saved'/'Guilder'
atlas_path.mkdir(parents=True,exist_ok=True)
atlas_name='Guilder'

def emboss(k,u,w,cloud,grit,v,h,rough,metal,warm,occ):
    if k==6:
        # Alternating rows of inclined iron rings. At each crossing the upper
        # wire occludes the lower wire, including in the tangent/height bake.
        height=np.full_like(u,-6.)
        edge=np.zeros_like(u)
        wire=np.zeros_like(u)
        for direction in (-1,1):
            x=(u+.64*grit)/54.+direction*.25
            y=(w+.71*grit)/50.+direction*.25
            dx=(x+.5)%1-.5
            dy=(y+.5)%1-.5
            a=(dx-.23*direction*dy)/.434
            b=dy/.355
            section=np.sqrt(clip(1.-((np.hypot(a,b)-.88)/.185)**2))
            z=section*2.7+direction*b*2.16
            visible=(section>0)&(z>height)
            height=np.where(visible,z,height)
            wire=np.where(visible,section,wire)
            edge=np.where(visible,clip(.52+.28*a-.24*b+direction*.2*b),edge)
        links=clip(wire*4.)
        h=np.maximum(height,-2.62)+grit*.28+.64*cloud
        occ=.24+.64*wire+.1*edge
        metal=.16+.72*links
        rough=.66-.29*wire+.085*grit+.08*cloud
        v=.08+(.37+.39*edge)*wire+.062*grit+.052*cloud
        warm=.04*cloud+.017*grit
    if k in (0,1,2,3,4,5,7,12,13,15):
        scale={0:261,1:309,2:196,3:200,4:219,5:303,7:149,12:142,13:162,15:145}[k]
        # Staggered trefoils, paired leaves and the pointed arch of a belfry.
        dy=(w+.47*cloud)/scale*.74
        dx=(u+.29*grit)/scale+.5*np.floor(dy)
        a,b=ridge(dx)*2,(dy%1-.5)*2
        origin=b+.22
        ring=np.sqrt(a*a+origin*origin)
        motif=pulse(a-.289-.19*origin-.052*cos(5*origin),.026)*clip((.49-abs(origin)) *49)
        motif+=pulse(abs(b-.27)-.05,.024)*clip((.51-a)*50)
        motif+=pulse(ring-.32,.031)*clip(-origin*38)
        motif+=pulse(abs(b+.26)+a*.94-.187,.038)+pulse(a+abs(b-.39)-.09,.052)
        wing=abs(a-.69+.17*sin(5*b))
        feather=clip((.113-wing-.21*b*b)*52)*clip((.55-abs(b))*34)
        motif+=feather*(.38+.62*pulse(wing,.019))
        arc=abs(b-.046)-.625+.57*a**1.8
        vine=pulse(arc,.022)+.64*pulse(arc-.056,.012)
        stamp=clip(motif+.75*vine)
        rim=clip(np.roll(stamp,2,0)-stamp)
        wear=clip(.91+.14*cloud+.1*grit)
        if k in (0,1):
            # Cut through the patina to a narrow polished lip.
            oxide=clip(.54*cloud+.38*grit-.48)
            nicks=score(.48,140)
            hairline=noise(12,746)*.023
            cut=stamp*wear
            v+=.048-.29*cut+.31*rim-.16*oxide+hairline+.19*nicks
            warm-=.19*oxide+.073*cut
            h+=-1.42*cut+.51*rim-.54*nicks
            metal=clip(metal+.14-.37*oxide-.26*cut)
            rough+=.21*oxide+.14*cut-.18*rim-.13*nicks
            occ-=.23*cut
        if k==15:
            # Fine flowing crucible banding, with a much smoother polished edge.
            r=noise(6,23)*6.5+.24*grit
            layer=sin(.62*u+r+.074*w+sin(.047*w))
            banded=pulse(layer-.11,.28)
            v+=.097-.123*banded
            h+=.24*banded
            metal=clip(metal+.12)
            rough+=.12*banded-.048
        if k in (2,3):
            bend=np.abs(noise(13,7)+.09*grit)
            cracks=pulse(bend,.074)
            carving=(.51 if k==2 else .22)*stamp*wear
            v+=.037*grit+.146*rim-.17*cracks-.29*carving
            h+=-1.69*carving-.53*cracks+.49*rim
            warm+=.13*rim+.053*grit
            rough+=.095*carving-.073*rim
            occ-=.31*carving
        if k in (4,5,7,12,13):
            embroider=(.74 if k in (4,5) else .55 if k==13 else .19 if k==7 else .11)
            threads=sin((u+2*w)*1.61)*cos((2*u-w)*1.34)
            goldwork=stamp*wear*embroider
            v+=goldwork*.47+.052*threads+.068*rim
            h+=.19*threads+2.01*goldwork+.39*rim
            rough-=.265*goldwork
            warm+=.27*goldwork
            metal+=.19*goldwork
            occ-=.071*vine
    return v,h,rough,metal,warm,occ
exec((src/'Patina.py').read_text(encoding='utf-8-sig'))
