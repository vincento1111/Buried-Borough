import json
from pathlib import Path
import numpy as np
import wave
for f in sorted(Path('Sources').glob('*.wav')):
 with wave.open(str(f)) as w:
  z=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)
  a=np.sqrt(np.mean(z.reshape(-1,480)**2,axis=1))
  active=np.flatnonzero(a>max(a)*.009)
  gaps=np.where(np.diff(active)>16)[0]
  print(f.stem, w.getframerate(),int(abs(z).max()),[(int(x)/100,int(y+1)/100) for x,y in zip(active[np.r_[0,gaps+1]],active[np.r_[gaps,len(active)-1]])])
