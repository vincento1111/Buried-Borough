import numpy as np
from pathlib import Path
import wave, lameenc, miniaudio
r=48000
def read(p):
    with wave.open(p) as w:
        assert w.getframerate()==r and w.getsampwidth()==2
        return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(float)/32768
a=read('Sources/Market.wav')
b=read('Sources/Below.wav')
bell=read('../Iron/Bank/S_Bell_1.wav')
t=np.arange(len(a))/r
x=np.zeros((r*15,2))
x[:len(a)]+=a*(20*np.clip((7.77-t)/1.32,0,1))[:,None]
x[7*r:]+=b*(32*np.minimum(1,t/.085)*np.clip((8-t)/.8,0,1))[:,None]
i=int(6.34*r)
x[i:i+len(bell)]+=.73*bell
x=.78*np.tanh(x/.78)
print(x.shape,np.max(abs(x)),[round(np.sqrt(np.mean(clip**2)),3) for clip in np.split(x,15)])
pcm=np.rint(x*32767).astype('<i2').tobytes()
with wave.open('Beyond-the-Bell.wav','wb') as out:
    out.setparams((2,2,r,0,'NONE',''))
    out.writeframes(pcm)
enc=lameenc.Encoder()
enc.set_bit_rate(256)
enc.set_in_sample_rate(r)
enc.set_channels(2)
enc.set_quality(2)
mp3=bytes(enc.encode(pcm)+enc.flush())
Path('Beyond-the-Bell.mp3').write_bytes(mp3)
decoded=miniaudio.decode(mp3,nchannels=2,sample_rate=r)
print(decoded.duration,max(decoded.samples),min(decoded.samples))
assert abs(decoded.duration-15)<.09 and max(decoded.samples)<32767
