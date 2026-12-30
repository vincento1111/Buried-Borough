"""Install the approved audition into the Iron bank. Run directly for a sword-only edit."""
from pathlib import Path
import wave
import numpy as np

root = Path(__file__).resolve().parent
# Iron calls a sword impact Slice. Hit is a separate blunt impact.
picks = {'Cut': 'C-Swing', 'Slice': 'B-Hit', 'Guard': 'C-Block'}

def install(name, bank):
    clip = root / 'Audition' / 'Clips' / (picks[name] + '.wav')
    with wave.open(str(clip)) as sound:
        assert (sound.getframerate(), sound.getnchannels(), sound.getsampwidth()) == (48000, 1, 2)
        samples = np.frombuffer(sound.readframes(sound.getnframes()), '<i2').astype(float)
    # Keep the first take exact. Vary weight and decay on repeated hits and blocks.
    versions = [(1., 0.)]
    if name != 'Cut':
        versions += [(.94, -1.5), (1.065, 1.5)]
    for index, (speed, tilt) in enumerate(versions, 1):
        x = samples
        if index > 1:
            x = np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)
            f = np.fft.rfftfreq(len(x), 1 / 48000)
            eq = 10 ** (tilt / 20 * (f*f - 1800**2) / (f*f + 1800**2))
            y = np.fft.irfft(np.fft.rfft(x) * eq, n=len(x))
            y[:12] *= np.linspace(0, 1, 12)
            y[-120:] *= np.linspace(1, 0, 120)
            x = y * min(np.linalg.norm(x) / np.linalg.norm(y), 28400 / np.max(np.abs(y)))
        with wave.open(str(bank / f'S_{name}_{index}.wav'), 'wb') as sound:
            sound.setparams((1, 2, 48000, 0, 'NONE', ''))
            sound.writeframes(np.rint(x).astype('<i2').tobytes())
    return len(versions)

if __name__ == '__main__':
    for name in picks:
        print(name, picks[name], install(name, root / 'Iron' / 'Bank'))
