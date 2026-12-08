import sys, random
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.junction import live as LV
orig = LV.Voice.trig
def trig(self, kn, note, vel):
    orig(self, kn, note, vel); self.mon = False
LV.Voice.trig = trig
IDLE = float(LV.IDLE)
def quiet(kn, note=60.0, nb=400):
    v = LV.Voice(); q = None; back = 0
    for b in range(nb):
        o = v.block(kn, trig=(b == 0), note=note); p = float(np.abs(o).max())
        if not v.on: break
        if q is None and p < IDLE: q = b
        elif q is not None and p >= IDLE: back = max(back, p)
    return q, back
print("default", quiet(LV.knobs("HAT")), "OPEN/DEC 127", quiet(LV.knobs("HAT", OPEN=127, DEC=127)), "NORM", quiet(LV.knobs("HAT", QUAL=0)))
random.seed(7); qs = []; backs = 0
for i in range(60):
    kn = LV.knobs("HAT"); 
    for k in range(1, 32): kn[k] = random.randrange(128)
    q, back = quiet(kn, note=random.choice([36, 48, 60, 72, 84]), nb=220)
    qs.append(q if q is not None else 999); backs += back > 0
    if back > 0: print("  comes back over IDLE after first quiet block", q, "to", round(back, 5), kn)
qs = sorted(qs)
print("60 random HAT panels: first block the network alone is under IDLE: min", qs[0], "median", qs[30], "90%", qs[54], "max", qs[-1], "; came back over IDLE:", backs)
