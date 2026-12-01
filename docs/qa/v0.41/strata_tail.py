"""REVIEW-v0.41 S-B1: STRATA's model deep in its tail. DETH 0 (T60 0.08 s), the note left running (the model
has no end): once the levels fall into float32's denormal range, recip(amax) overflows and rel = target * ia
is inf or NaN; with COHE > 0 rel reaches the phase. The first block that is not finite, and the levels there.
Run: PYTHONPATH=src python3 this."""
import warnings
import numpy as np
from dnfw.strata import live as T
warnings.simplefilter("ignore")
for kn in (dict(DETH=0, COHE=64), dict(DETH=0, COHE=64, DENS=40), dict(DETH=0, COHE=0), dict(DETH=20, COHE=100, EROD=60)):
    k = dict(T.DEFAULTS); k.update(kn)
    v = T.Voice(); bad = None; last_loud = 0
    for b in range(6000):
        y = v.block(k, 60.0, trig=(b == 0), vel=110)
        if not np.all(np.isfinite(y)):
            bad = b; break
        if float(np.max(np.abs(y))) >= 2.0 ** -16:
            last_loud = b
    print(kn, "-> last block over 2^-16:", last_loud, f"({last_loud * 32 / 48000:.2f} s);",
          "never NaN in 4 s" if bad is None else f"NOT FINITE from block {bad} ({bad * 32 / 48000:.2f} s), "
          f"{bad - last_loud} blocks after the last audible one; lvl[0] {float(v.lvl[0]):.3e}", flush=True)
