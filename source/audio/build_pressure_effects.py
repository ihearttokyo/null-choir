"""Author the experiment's mono PCM effects. No external samples."""
from math import exp, pi, sin
from pathlib import Path
import random
import struct
import wave

ROOT = Path(__file__).resolve().parents[2]
RATE = 22050
RUNS = {
    "sawtooth": (0.075,17),
    "marrow_report": (0.39,38),
    "choir_report": (0.23,42),
    "drain_bleed": (0.48,54),
    "relay_arc": (0.33,63),
    "pipe_purge": (0.56,73),
    "hatch_unseat": (0.40,82),
}

def pulse(t, frequency, sweep=0.0):
    return sin(2*pi*(frequency*t+sweep*t*t/2))

def sample(name,t,noise,edge):
    if name == "sawtooth":
        # A metallic feed tooth and three softer steps; short enough not to bury a burst.
        lag=max(0,t-.021)
        return .47*edge*exp(-t*90)+.22*pulse(t,1050,-7200)*exp(-t*66)+.17*noise*exp(-lag*86)*(t>.021)
    if name == "marrow_report":
        # Heavy tube release and a hollow accelerating rattle behind it.
        return .61*pulse(t,63,-83)*exp(-t*15)+.22*noise*exp(-t*30)+.13*pulse(t,244,-260)*exp(-t*9)
    if name == "choir_report":
        # A tight held vowel, with two sharp harmonics separating as it discharges.
        return (.33*pulse(t,376,-820)+.18*pulse(t,559,1720)+.11*pulse(t,752,-940))*exp(-t*18)+.22*edge*exp(-t*75)
    if name == "drain_bleed":
        return (.20*noise+.28*pulse(t,87,-90)*pulse(t,21,90))*exp(-t*6)
    if name == "relay_arc":
        crack=1.0 if int(t*41)%3!=2 else .16
        return crack*(.31*edge+.18*pulse(t,108,.5))*exp(-t*9)
    if name == "pipe_purge":
        return (.39*edge+.13*pulse(t,158,-45))*(1-exp(-t*65))*exp(-t*5)
    return (.48*pulse(t,84,-100)+.27*noise+.15*pulse(t,460,-450))*exp(-t*13)

def render(name,duration,seed):
    rng=random.Random(seed)
    vals=bytearray()
    recent=0.0
    for i in range(round(duration*RATE)):
        t=i/RATE
        noise=rng.uniform(-1.0,1.0)
        recent=.83*recent+.17*noise
        raw=sample(name,t,noise,noise-recent)
        # Short edge fades; no hard wrap or discontinuity at the end.
        weight=min(1.0,t/.002,(duration-t)/.012)
        vals+=struct.pack("<h",round(32767*max(-.96,min(.96,weight*raw))))
    with wave.open(str(ROOT/"game"/"audio"/"effects"/(name+".wav")),"wb") as out:
        out.setparams((1,2,RATE,0,"NONE","not compressed"))
        out.writeframes(vals)

if __name__=="__main__":
    for cue,(seconds,seed) in RUNS.items():
        render(cue,seconds,seed)
