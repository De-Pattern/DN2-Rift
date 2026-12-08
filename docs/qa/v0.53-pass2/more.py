import sys, wave, glob, os
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.junction import live as LV
FS = float(LV.FS)
def rd(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32767; return x
def bands(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/FS)
    return [10*np.log10(X[(f >= lo) & (f < 2*lo)].sum() + 1e-30) for lo in (187.5, 375, 750, 1500, 3000, 6000, 12000)]
print("== 1.2 s renders: level and octave bands (187 Hz .. 24 kHz), half minus full")
for a in sorted(glob.glob("../renders/*__1_*.wav")):
    b = a.replace("__1_v052_full_rate", "__2_v053_half_rate"); x, y = rd(a), rd(b)
    lx, ly = 10*np.log10(np.mean(x*x)), 10*np.log10(np.mean(y*y)); bx, by = bands(x), bands(y); top = max(bx)
    print(os.path.basename(a).split("__")[0], "level", round(lx,1), "->", round(ly,1), "(%+.1f dB)" % (ly-lx), "peak", round(np.abs(x).max(),2), "->", round(np.abs(y).max(),2),
          "bands full rel", [round(v-top) for v in bx], "d", [round(v-u,1) if u > top-40 else None for u, v in zip(bx, by)])
print("== ilen by PNCH (type: {ilen: [PNCH..]})")
for ty in ("HAT", "CYMBAL"):
    d = {}
    for pn in range(128):
        d.setdefault(LV.Hit(LV.knobs(ty, PNCH=pn), 60.0, 1.0).ilen, []).append(pn)
    print(ty, {k: (v[0], v[-1]) for k, v in sorted(d.items())})
print("== charge injected at half rate / full rate, by ilen")
for il in (2,3,4,5,6,7,8,9,11):
    f = sum(np.sin(np.pi*(n+.5)/il)**2 for n in range(il)) * 2/il
    h = sum(np.sin(np.pi*(n+.5)/il)**2 for n in range(0, il, 2)) * 4/il
    print(il, round(h/f, 3), "%+.2f dB" % (20*np.log10(h/f)))
print("== HAT default: network alone and METAL alone (HALF False), first 0.25 s")
orig = LV.Voice.trig
for half in (False, True):
    LV.HALF = half
    for tag, fn in (("both", None), ("network only", lambda s: setattr(s, "mon", False)), ("metal only", lambda s: setattr(s, "mnq", True))):
        def trig(self, kn, note, vel, fn=fn):
            orig(self, kn, note, vel)
            if fn: fn(self)
        LV.Voice.trig = trig
        x = np.asarray(LV.render("HAT", secs=0.25), float)
        print("HALF", half, tag, "rms dB", round(10*np.log10(np.mean(x*x)+1e-30), 2), "peak", round(float(np.abs(x).max()), 3))
LV.Voice.trig = orig
