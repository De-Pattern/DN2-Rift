"""The Stability Auditor (report 83): junction.program.BACK_LEAN (rc/v0.62-t18 09417f7e) attacked in the run mode: the program against live.Voice
with the knobs moving on every block that has no hit (all but TYPE; TYPE too; a new panel every 7 blocks), BACK_LEAN on and off, the two outputs compared.

    cd TREE; PYTHONPATH=src python3 scripts/audit_junction_back.py [SEED]       # about 90 s
"""
import random, sys, time
import numpy as np
from dnfw.junction import bench as B, live as L, program as P
rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
def run(ty, mode, lean):
    P.BACK_LEAN = lean
    base = B.panel_knobs(ty)
    def kn_of(k, _c={}):
        if k not in _c:
            if mode == "fixed":
                kn = list(base)
            elif mode == "all":           # every knob but TYPE random on every block
                kn = [rnd.randint(0, 127) for _ in range(32)]; kn[0] = base[0]
            elif mode == "type":          # TYPE too
                kn = [rnd.randint(0, 127) for _ in range(32)]
            elif mode == "step":          # a new panel every 7 blocks, TYPE kept
                kn = _c.get(k - 1, base) if k % 7 else [rnd.randint(0, 127) for _ in range(32)]
                kn = list(kn); kn[0] = base[0]
            _c[k] = kn
        return _c[k]
    ev = {1: 60.0, 45: 48.0, 46: 72.0, 80: 60.0}
    return B.compare(kn_of, ev, 110, vel=rnd.randint(30, 127))
t0 = time.time()
for ty in L.TYPES:
    for mode in ("all", "type", "step"):
        st = rnd.getstate()
        a, b, first = run(ty, mode, True)
        rnd.setstate(st)
        a0, b0, first0 = run(ty, mode, False)
        same = np.array_equal(a.view(np.uint32), a0.view(np.uint32))
        print(f"{ty:8s} {mode:5s} lean: first mismatch vs live {first}; full: {first0}; lean==full {same}; peak {np.abs(b).max():.3f}  {time.time()-t0:.0f}s", flush=True)
