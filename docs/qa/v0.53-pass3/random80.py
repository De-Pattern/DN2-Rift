import sys, random
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT + "/src")
import numpy as np
from dnfw.junction import live as LV
rng = random.Random(533); d = {}
base = LV.knobs("HAT")
for i in range(80):
    kn = [rng.randrange(128) for _ in range(32)]; kn[0] = base[0]
    note = float(rng.choice((36, 48, 60, 72, 84, 96))); vel = rng.choice((0.3, 1.0))
    v = LV.Voice(); n = int(0.25 * LV.FS) // LV.SUB
    d[f"{i}|n{int(note)}|v{vel}|T{kn[1]}P{kn[2]}Q{kn[30]}"] = np.concatenate([v.block(kn, trig=(b == 0), note=note, vel=vel) for b in range(n)]).astype(np.float32)
np.savez(OUT, **d)
