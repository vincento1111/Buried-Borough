"""Edit the original Sound takes into short 48 kHz mono game assets. Python + NumPy."""
from functools import lru_cache
from pathlib import Path
import wave
import numpy as np

source=Path(__file__).parent
bank=source/'Iron'/'Bank'
bank.mkdir(exist_ok=True)
rate=48000

@lru_cache(maxsize=None)
def take(name):
    with wave.open(str(source/('Iron' if name.islower() else '')/(name+'.wav'))) as f:
        assert f.getframerate()==rate and f.getsampwidth()==2
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,f.getnchannels()).mean(1)/32768.

def level(x):
    w=rate//20
    a=np.pad(x,(w,w))
    a=np.cumsum(a*a)
    return np.sqrt(np.max(a[w:]-a[:-w])/w)

def layer(file,start,end,speed=1.,gain=1.,offset=0.,low=45,high=16000,fade=.025):
    a=take(file)[round(start*rate):round(end*rate)].copy()
    if speed<0:a=a[::-1]
    a=np.interp(np.arange(0,len(a),abs(speed)),np.arange(len(a)),a)
    # Tilt each layer into its own range. Remove DC and low rumble even on bass hits.
    n=2**(len(a)+2047).bit_length()
    f=np.fft.rfftfreq(n,1/rate)
    response=(f*f/(low*low+f*f))/(1+(f/high)**4)
    a=np.fft.irfft(np.fft.rfft(a,n)*response)[:len(a)]
    a[:48]*=np.linspace(0,1,48)
    count=min(round(fade*rate),len(a)//2)
    a[-count:]*=np.linspace(1,0,count)
    power=level(a)
    assert power>.00002,(file,start,end)
    return round(offset*rate),a*(gain/power)

groups={}
def cue(name,*layers,room=.065,body=.222):
    var=groups.get(name,0)+1
    groups[name]=var
    x=np.zeros(max(i+len(a) for i,a in layers))
    for i,a in layers:x[i:i+len(a)]+=a
    # Short, low early reflections keep the attack clear even during a combo.
    if room:
        dry=x
        x=np.pad(dry,(0,4320))
        for i,k in ((849,.73),(1669,-.55),(2457,.4),(3820,.27)):
            x[i:i+len(dry)]+=room*k*dry
    x=.91*np.tanh(x*body/(level(x)*.91))
    x*=min(1.,.865/np.abs(x).max())
    last=np.nonzero(np.abs(x)>.0009)[0][-1]
    x=x[:last+480]
    x[-240:]*=np.linspace(1,0,240)
    assert .07<len(x)/rate<5 and level(x)>.068,name
    with wave.open(str(bank/f'S_{name}_{var}.wav'),'wb') as f:
        f.setparams((1,2,rate,0,'NONE',''))
        f.writeframes(np.rint(x*32767).astype('<i2').tobytes())

L=layer
# Each footfall couples a different sole contact with dirt or a small equipment rattle.
for i,(a,b) in enumerate(((.445,.781),(.867,1.187),(1.305,1.627),(1.733,2.025),
                          (2.59,2.93),(3.41,3.8),(4.285,4.608),(5.07,5.436))):
    hit=(.29,2.80,5.35,6.63)[i%4]
    cue('Step' if i<4 else 'Run',L('stride',a,b,1.16 if i>=4 else 1.04,1,0,130),
        L('boots',hit,hit+.265,1.08,.38 if i<4 else .61,.02,65,880),
        L('boots',1.45,1.64,1.09,.12,.038,1000,10000),room=.032)
cue('Land',L('boots',6.618,7.19,.87),L('stride',4.291,4.644,.9,.8,.008),
    L('boots',4.05,4.296,.96,.29,.06,670))
cue('Scuff',L('stride',4.771,5.019,1.07),L('boots',1.41,1.7,1.26,.33,.043))
for a in [1.60,4.29]:
    cue('Dodge',L('motion',a,a+.396,.84,1,0,68,2950),L('stride',3.423,3.75,.90,.7),
        L('boots',8.185,8.6,1.65,.24,.05,480,7800))
cue('Wind',L('motion',.185,.444,.87),L('motion',4.283,4.448,.93,.6,0,45,2300))
cue('Bell',L('bell',0,4.46,1.,1,0,62,8700,.48),room=0,body=.17)
cue('Draw',L('Blade',.108,.88,.84,.78),L('motion',7.18,7.57,1.18,.4,0,220),L('boots',4.085,4.252,1,.26,.26))
cue('Stow',L('motion',7.184,7.54,.86),L('boots',1.41,1.671,.95,.79,.216),
    L('Armor',1.87,2.12,.8,.32,.341,120,3500))
# Air passes peak just before blade contact. No impact sample in a miss.
for name,speed,offset in [('Cut',1.10,1.66),('Reverse',.91,3.343),('Rise',1.25,5.236)]:
    cue(name,L('Blade',offset,offset+.317,speed,.77,0,300,9500),
        L('motion',4.345,4.476,speed,1,.01,53,2130,.045),room=.034)
cue('Point',L('motion',.21,.416,1.2),L('Blade',3.336,3.61,1.35,.56))
for a in (1.66,4.35):
    cue('Heavy',L('motion',a,a+.25,.79,1,0,50,1890),L('Blade',5.237,5.552,.68,.54),
        L('boots',8.22,8.60,1.2,.22,0,890,5500))
cue('Club',L('motion',1.638,1.942,.78,1,0,57,1950),L('motion',.19,.392,.69,.43,.031,260,6300))
cue('Windup',L('boots',1.393,1.72,.83),L('motion',7.167,7.61,.71,.64,.027,165,4400))
cue('Brace',L('stride',1.727,2,.75),L('boots',4.004,4.263,.77,.94,.06),
    L('buckler',2.409,2.662,.46,.39,.069,190,4200))
for i,(hit,ring) in enumerate(((.0,.456),(1.488,2.427),(4.491,3.977))):
    cue('Slice',L('blows',hit,hit+.438,1+.067*i,1.,0,115,11000),
        L('blows',3.006,3.463,1.23-.12*i,.83,0,60,1650),
        L('buckler',ring,ring+.33,.72+.08*i,.2,.012,950,10800))
cue('Stab',L('blows',4.49,4.812,.92),L('Strike',.068,.475,.76,.61),
    L('blows',3,3.445,1.05,.86,0,46,1370))
for a,b in [(3.001,.076),(6.006,5.703)]:
    cue('Hit',L('blows',a,a+.487,.94),L('Strike',b,b+.303,.66,.68,0,122,6200),
        L('boots',1.44,1.71,.86,.27,.043,520))
cue('Chop',L('blows',7.493,8.092,.87),L('blows',1.49,1.867,.84,.88),L('blows',6,6.56,.86,.78))
cue('Crush',L('blows',9.001,9.573,.81),L('blows',7.49,8.09,.83,.62),
    L('buckler',.458,.872,.49,.59,.022,90,6200),room=.17)
for a,b in ((.458,3.003),(2.42,6.003),(3.972,9.001)):
    cue('Guard',L('buckler',a,a+.594,.85),L('blows',b,b+.49,.94,1.13),L('Armor',.238,.7,.76,.38,.015),room=.139)
    cue('Armor',L('buckler',a,a+.55,.61,.8),L('blows',b,b+.46,1.21),
        L('blows',4.493,4.814,.8,.68,0,195,5200))
cue('Fall',L('boots',9.089,9.93,.84),L('stride',4.303,4.668,.66,.65),
    L('Armor',.235,.717,.58,.36,.069),L('boots',4,4.36,.74,.47,.125))
# The string and flame sounds are early warnings. Missiles and their impacts each have a separate transient.
cue('Tension',L('motion',7.178,7.56,.77),L('longbow',.403,.627,.94,.54,.161))
cue('Bow',L('longbow',.61,1.13,.77),L('motion',8.526,8.76,.81,.57),
    L('Blade',1.662,1.955,1.12,.57,.021,480,7600))
cue('Whistle',L('motion',.19,.409,.78),L('longbow',.447,.624,.97,.4,0,210,6900))
cue('Thunk',L('Strike',2.558,2.976,.77),L('blows',4.49,4.82,.83,.7),L('blows',3.004,3.37,1.36,.58))
cue('Charge',L('embers',.84,1.617,1.74,1.,0,155,10500,.085),L('Lightning',.367,.76,1.21,.41))
cue('Bolt',L('embers',1.622,2.354,1.16),L('Lightning',.359,.897,1.17,.65))
cue('Crack',L('Arc',.094,.685,.9),L('Lightning',.393,.984,.77,.84,.005),
    L('blows',3.004,3.511,1.09,.83),room=.148)
cue('Ignite',L('embers',6.452,6.995,.87,1.,0,65,5200,.121),L('embers',.934,1.5,1.06,.61,.062))
cue('Fire',L('embers',6.819,7.936,1.23),L('motion',1.62,1.875,.94,.61),room=.145)
cue('Burn',L('embers',9.589,10.89,1.21),L('embers',7.006,7.552,.91,.44,.066),room=.161)
cue('Pulse',L('embers',9.59,10.953,.92),L('embers',1.634,2.474,.81,.67),room=.17)
cue('Pull',L('embers',6.52,7.257,-1.37),L('Arc',.089,.498,.69,.81,.198))
cue('Shatter',L('buckler',3.975,4.346,1.27,.64),L('Lightning',.37,1,.68,.8,.006),
    L('Armor',.235,.733,1.21,.53,.025),L('Strike',5.687,5.991,.74),room=.153)
cue('Slam',L('embers',9.593,10.883,.83),L('blows',7.492,8.17,.76,.84),
    L('Armor',.24,.69,.54,.52,.06),room=.18)

manifest=source.parents[1]/'Borough/Source/Borough/CombatSounds.inl'
manifest.write_text('// Generated by Tools/Foley/BuildIron.py\n'+
    ''.join(f'BOROUGH_SOUND({name}, {count})\n' for name,count in groups.items()),encoding='ascii')
print(f'{sum(groups.values())} clips in {len(groups)} groups')
