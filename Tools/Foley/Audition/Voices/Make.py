"""Run from Voices with NumPy, lameenc and miniaudio to rebuild voice comparisons."""
from pathlib import Path
import base64, json, wave
import numpy as np
import lameenc, miniaudio

R=48000
def read(name):
    with wave.open(str(Path('Sources')/(name+'.wav'))) as w:
        assert w.getframerate()==R and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)/32768.

def cut(x,*times):
    parts=[]
    for a,b in zip(times[::2],times[1::2]):
        y=x[round(R*a):round(R*b)].copy()
        n=round(.012*R)
        y[:n]*=np.linspace(0,1,n)
        y[-n:]*=np.linspace(1,0,n)
        parts.append(y)
    return np.concatenate(parts)

def balance(y):
    # Compare active speech in 50 ms windows so pauses don't increase gain.
    frames=y[:len(y)//2400*2400].reshape(-1,2400)
    rms=np.sqrt((frames**2).mean(axis=1))
    gain=.119/np.sqrt((rms[rms>rms.max()*.08]**2).mean())
    z=y*gain
    over=np.abs(z)>.60
    z[over]=np.sign(z[over])*(.60+.25*np.tanh((np.abs(z[over])-.60)/.25))
    return z

def save(path,y):
    assert abs(y).max()<.89
    pcm=np.rint(y*32767).astype('<i2').tobytes()
    with wave.open(str(path)+'.wav','wb') as w:
        w.setparams((1,2,R,0,'NONE',''))
        w.writeframes(pcm)
    enc=lameenc.Encoder()
    enc.set_bit_rate(160)
    enc.set_in_sample_rate(R)
    enc.set_channels(1)
    enc.set_quality(2)
    mp3=bytes(enc.encode(pcm)+enc.flush())
    Path(str(path)+'.mp3').write_bytes(mp3)
    decoded=miniaudio.decode(mp3,nchannels=1,sample_rate=R)
    assert abs(decoded.duration-len(y)/R)<.09 and max(decoded.samples)<32767 and min(decoded.samples)>-32768
    return base64.b64encode(mp3).decode()

# Trim slate noise and shorten unusually long gaps without touching words.
edits={
 'E1':[(.08,3.8),(4.38,8.56)],
 'E2':[(.04,3.76),(4.39,5.55,6.12,8.79)],
 'E3':[(1.47,3.56),(5.9,8.6)],
 'E4':[(1.12,3.57),(4.38,8.76)],
 'T1':[(.9,3.27,3.54,5.98),(6,7.88,8.98,11.06)],
 'T2':[(1.55,2.59,2.98,5.22),(8,11.11)],
 'T3':[(1.55,5.3),(8.13,11.17)],
 'T4':[(.12,1.39,1.91,2.86,3.51,5.5),(5.9,9.54)]
}
cast=json.loads(Path('Cast.json').read_text(encoding='utf8'))
audio={}
for group,filename in [('E','Enemies'),('T','Bell-Market')]:
    reel=[]
    for i in range(1,5):
        key=group+str(i)
        src=read(cast[key]['take'])
        lines=[balance(cut(src,*times)) for times in edits[key]]
        print(key,round(sum(map(len,reel))/R,2),[round(len(x)/R,2) for x in lines])
        audio[key]=[save('Clips/'+key+'-'+str(j+1),x) for j,x in enumerate(lines)]
        reel.extend([lines[0],np.zeros(int(.22*R)),lines[1],np.zeros(int(.65*R))])
    data=np.concatenate(reel)
    print(filename,len(data)/R)
    save(filename,data)
template=Path('Player.template')
if template.exists():
    Path('Listen.html').write_text(template.read_text(encoding='utf8').replace('AUDIO_DATA',json.dumps(audio)),encoding='utf8')


