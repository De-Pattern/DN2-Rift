import sys, math, struct, time
import os; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."); sys.path.insert(0, os.path.join(R, "src")); sys.path.insert(0, os.path.join(R, "scripts"))
import numpy as np
import tape_likeness as T
from dnfw.perc.dsl import Mem
from dnfw.sampler import live as SL, machines as SM, program as SP
from dnfw.waverider import dsp
def run(blocks, knob_of, x_of, sets_of=None):
    L = SL.layout(); mem = Mem(lambda a: 0)
    sets = dsp.SMP_POOL_DDR + SM.SETS_AREA
    mem.put(sets, SM.SETS_MAGIC); mem.put(sets + 4, 1)
    out = []; steps = []
    for b in range(blocks):
        w = (2 | knob_of(b) << 8) if sets_of is None else sets_of(b)
        mem.put(sets + 8, w)
        x = x_of(b)
        for c in (0, 1):
            for j in range(32):
                mem.put(SM.MIX_BUF + 4 * (32 * c + j), T.fb(x[j, c]) if not isinstance(x[j,c], int) else x[j,c])
        r = SP.pvmix_run(L, mem)
        steps.append(r)
        out.append([[T.fv(mem.get(SM.MIX_BUF + 4 * (32 * c + j))) for c in (0, 1)] for j in range(32)])
    return np.array(out).reshape(-1, 2), steps, mem
def sine(amp, f=220.0):
    def x_of(b):
        n = np.arange(32) + 32 * b
        s = amp * np.sin(2 * math.pi * f * n / 48000)
        return np.stack([s, s], 1)
    return x_of
if __name__ == "__main__":
    t=time.time()
    o, st, _ = run(8, lambda b: 0, sine(0.25))
    print("steps return:", st[:3], "secs/block", (time.time()-t)/8)
