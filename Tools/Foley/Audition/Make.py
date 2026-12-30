"""Build the offline audition from the Sound takes and a read-only copy of Iron cues.
Python 3.12 with numpy, lameenc and miniaudio. Run from this directory.
"""
from pathlib import Path
import base64, json, wave
import numpy as np
import lameenc, miniaudio

R=48000
def ms(t): return round(t*48)
def read(p):
    with wave.open(str(p)) as w:
        assert (w.getframerate(),w.getsampwidth())==(R,2)
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)/32768.

# The generated air pass is named Slice. In Iron, Cut is air and Slice is contact.
original=[read(Path('Sources')/f'Original-{cue}.wav') for cue in ['Cut','Slice','Guard']]
air,hide,shield=[read(Path('Sources')/(name+'.wav')) for name in ['Slice','Hit','Guard']]

def energy(x):
    # Approximate K weighting over the whole one-shot, including the ring.
    f=np.fft.rfftfreq(len(x),1/R)
    w=(f*f/(f*f+38**2))**2*(1+1.51*f**4/(f**4+1550**4))
    return np.sqrt(np.dot(abs(np.fft.rfft(x))**2,w)*2/len(x))

def part(src,start=0,end=None,speed=1,lo=63,hi=16000,bright=0,tail=55):
    x=src[ms(start):ms(end) if end else None]
    x=np.interp(np.arange(0,len(x),speed),np.arange(len(x)),x)
    f=np.fft.rfftfreq(len(x)+2048,1/R)
    eq=(f**2/(f**2+lo**2))/(1+(f/hi)**6)
    eq*=10**(bright/20*f*f/(f*f+2400**2))
    x=np.fft.irfft(np.fft.rfft(x,len(x)+2048)*eq,n=len(x)+2048)[:len(x)]
    x[:24]*=np.linspace(0,1,24)
    fade=min(ms(tail),len(x)//2)
    x[-fade:]*=np.linspace(1.,0.,fade)**2
    return x/energy(x)

def mix(*layers):
    y=np.zeros(max(ms(t)+len(x) for t,g,x in layers))
    for t,g,x in layers:y[ms(t):ms(t)+len(x)]+=g*x
    return y
cut,hit,guard=original
A=[
    mix((0,1,part(cut,speed=1.05,lo=105,bright=3)),(0,.63,part(air,178,415,1.08,850))),
    mix((0,1,part(hit,0,295,1.07,95,bright=4,tail=100)),(0,.68,part(hide,3100,3300,1.08,200))),
    mix((0,1,part(guard,0,435,1.03,115,bright=3,tail=160)),(2,.68,part(shield,2992,3340,1.03,1100)))]
B=[
    mix((0,1,part(air,1600,1840,.78,90,12000,2)),(7,.86,part(cut,speed=.89,hi=1450))),
    mix((0,1,part(hide,1507,1790,.87,65,bright=3)),(4,.63,part(hide,0,176,.96,55,700)),(2,.35,part(hit,0,210,1.2,1700))),
    mix((0,1,part(shield,1525,1860,.91,70,bright=3)),(5,.76,part(shield,0,530,.80,460)),(2,.4,part(guard,0,260,.95,70,900)))]
C=[
    mix((0,.63,part(air,3050,3440,1.27,230,13500,4)),(34,1,part(air,183,400,1.25,300,15500,2))),
    mix((0,1,part(hide,3099,3320,1.17,85,bright=4)),(0,.48,part(shield,2994,3110,1.3,2100,14000,0,55)),(6,.38,part(hit,0,185,1.25,450,5000))),
    mix((0,1,part(shield,0,625,1.07,350)),(0,.78,part(shield,2995,3390,1.14,800)),(0,.32,part(shield,1527,1720,1.12,90,1800)))]
sets=[original,A,B,C]
# Same measured energy for every version of a given action. Preserve peak headroom.
out=Path('Clips')
out.mkdir(exist_ok=True)
def write(p,x):
    assert np.max(abs(x))<.96
    b=np.round(x*32767).astype('<i2').tobytes()
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,R,0,'NONE',''))
        w.writeframes(b)
    return b
for j in range(3):
    for row in sets:row[j]=row[j]/energy(row[j])
    peak=max(abs(row[j]).max() for row in sets)
    print(j,round(.78/peak,3))
    for row in sets:
        row[j]*=.78/peak
        print(len(row[j])//48,round(np.max(abs(row[j])),3),round(np.argmax(abs(row[j]))/48,2))
reel=np.zeros(ms(12000))
clips=[]
for i,row in enumerate(sets):
    clips.append([])
    for j,x in enumerate(row):
        start=ms(3000*i+180+j*860)
        reel[start:start+len(x)]+=x
        p=out/(('Current','A','B','C')[i]+'-'+('Swing','Hit','Block')[j]+'.wav')
        write(p,x)
        clips[-1].append(base64.b64encode(p.read_bytes()).decode())
pcm=write('Sword-Comparison.wav',reel)
enc=lameenc.Encoder()
enc.set_bit_rate(192)
enc.set_in_sample_rate(R)
enc.set_channels(1)
enc.set_quality(2)
mp3=enc.encode(pcm)+enc.flush()
Path('Sword-Comparison.mp3').write_bytes(mp3)
decoded=miniaudio.decode(bytes(mp3),nchannels=1,sample_rate=R)
print(decoded.duration)
assert abs(decoded.duration-12)<.09 and max(decoded.samples)<32767
if Path('Player.template').exists():
    Path('Listen.html').write_text(Path('Player.template').read_text(encoding='utf8').replace('CLIP_DATA',json.dumps(clips)),encoding='utf8')

