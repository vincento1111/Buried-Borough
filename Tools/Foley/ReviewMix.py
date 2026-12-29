"""Match the action to the recorded mix, or replay the cue log for a silent render."""
import wave
from pathlib import Path
import numpy as np

def load_mix(folder,frames=440):
    events=folder/'MotionEvents.txt'
    native=folder/'MotionMix.wav'
    if native.exists() and (not events.exists() or native.stat().st_mtime_ns>=events.stat().st_mtime_ns):
        with wave.open(str(native)) as f:
            assert f.getnchannels()==2 and f.getsampwidth()==2
            # The offline mixer can run on a separate clock or report no
            # speaker locations. Keep the unmodified recording for QA.
            if abs(f.getnframes()/f.getframerate()-frames/40)<.09:
                data=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').reshape(-1,2)
                if np.any(data[:,0]!=data[:,1]):
                    print('Using synchronized Unreal mix')
                    return native
    out=folder/'Motion.wav'
    if not events.exists():
        # Legacy captures used the mono 24 kHz test recorder.
        pcm=(folder/'Motion.pcm').read_bytes()
        assert len(pcm)==frames*600*2 and any(pcm)
        with wave.open(str(out),'wb') as sound:
            sound.setparams((1,2,24000,0,'NONE',''))
            sound.writeframes(pcm)
        return out
    print('Replaying the in-game sound events at 40 fps')
    mix=np.zeros((frames*1200,2))
    for line in events.read_text().splitlines():
        frame,name,level,pitch,pan=line.split()
        assert name.startswith('S_') and name.replace('_','').isalnum()
        start=int(frame)*1200
        if start>=len(mix):continue
        with wave.open(str(Path(__file__).parent/'Iron'/'Bank'/(name+'.wav'))) as f:
            assert f.getframerate()==48000 and f.getnchannels()==1
            x=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(float)
        y=np.interp(np.arange(0,len(x),float(pitch)),np.arange(len(x)),x)
        y=y[:len(mix)-start]
        side=.91*float(pan)
        mix[start:start+len(y)]+=y[:,None]*float(level)*np.sqrt([.5-.5*side,.5+.5*side])
    mix[-1440:]*=np.linspace(1.,0.,1440)[:,None]
    peak=np.max(np.abs(mix))
    assert peak>0
    mix*=min(1,29100/peak)
    with wave.open(str(out),'wb') as f:
        f.setparams((2,2,48000,0,'NONE',''))
        f.writeframes(np.rint(mix).astype('<i2').tobytes())
    return out

if __name__=='__main__':
    import sys
    print(load_mix(Path(sys.argv[1])))
