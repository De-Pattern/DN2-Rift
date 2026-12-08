import sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT + "/src")
import numpy as np
from dnfw.junction import live as LV
d = {}
base = [int(x) for x in LV.knobs("HAT")]; base[30] = 0
def go(tag, kn, note, vel=1.0):
    v = LV.Voice(); n = int(0.2 * LV.FS) // LV.SUB
    d[tag] = np.concatenate([v.block(kn, trig=(b == 0), note=note, vel=vel) for b in range(n)]).astype(np.float32)
for i in range(1, 32):
    for val in (0, 32, 96, 127):
        if base[i] == val: continue
        kn = list(base); kn[i] = val
        for note in (60.0, 96.0):
            go(f"{LV.KNOBS[i]}={val}|n{int(note)}", kn, note)
np.savez(OUT, **d)
