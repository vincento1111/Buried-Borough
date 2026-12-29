"""Trim the foley recordings into mono, 24 kHz signed 16-bit cues."""
from pathlib import Path
import wave
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/'Borough/Content/Foley'
out.mkdir(exist_ok=True)

def take(name):
    with wave.open(str(root/'Tools/Foley'/name),'rb') as f:
        assert f.getsampwidth()==2 and f.getframerate()==48000
        data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,f.getnchannels())
        return data.mean(axis=1)

def cue(name,source,start,end,speed=1.,reverse=False):
    # A short low-pass before resampling preserves the steel transients.
    x=source[round(48000*start):round(48000*end)]
    if reverse:x=x[::-1]
    kernel=np.sinc(np.arange(-24,25)*(.44/max(speed,1)))*np.hanning(49)
    x=np.convolve(x,kernel/kernel.sum(),mode='same')
    x=np.interp(np.arange(0,len(x),speed*2),np.arange(len(x)),x)
    x[:72]*=np.linspace(0,1,72)
    x[-480:]*=np.linspace(1,0,480)
    x*=28500/max(1,np.abs(x).max())
    (out/(name+'.pcm')).write_bytes(x.astype('<i2').tobytes())
    print(name,len(x)/24000,round(np.sqrt(np.mean(x*x))))

steel=take('Blade.wav')
metal=take('Armor.wav')
cue('Draw',steel,.122,.74)
cue('Stow',steel,.123,.425,.76,True)
cue('Cut',steel,1.666,1.99,.92)
cue('Reverse',steel,3.349,3.735)
cue('Point',steel,3.357,3.69,1.24)
cue('Heavy',steel,5.255,5.78,.79)
cue('Rise',steel,1.667,1.98,1.12)
cue('Clink',metal,.244,.665,.84)
cue('Armor',metal,1.884,2.52,.76)
arc=take('Arc.wav')
electric=take('Lightning.wav')
impacts=take('Strike.wav')
cue('Charge',electric,.374,.646,1.72,True)
cue('Bolt',electric,.377,.832,1.18)
cue('Crack',arc,.092,.567,.88)
cue('Bow',impacts,2.56,2.98,.93)
cue('Thunk',impacts,5.69,6.03,.82)
cue('Chop',impacts,.092,.432,.59)
cue('Crush',metal,1.88,2.54,.56)
