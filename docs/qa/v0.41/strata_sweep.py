"""REVIEW-v0.41: STRATA's model (strata.live), every control at 0 and 127 from the init patch, one note
(60, vel 110), 1.5 s: peak, the peak of the first 64 blocks (43 ms: the quiet rest's window is 64 blocks
under 2^-16 AFTER the track's chain, so a model peak under it here means the voice would rest unheard),
finite or not, and the share of samples past 0.8 (deep in the soft clip). Run: PYTHONPATH=src python3 this."""
import sys, time
import numpy as np
from dnfw.strata import live as T
Q = 2.0 ** -16
def row(name, **kn):
    y = T.render(1.5, **kn)
    pk = float(np.max(np.abs(y))); p64 = float(np.max(np.abs(y[:64 * 32])))
    # the longest run of whole blocks under Q
    b = np.max(np.abs(y.reshape(-1, 32)), axis=1) < Q
    run = best = 0
    for v in b:
        run = run + 1 if v else 0
        best = max(best, run)
    print(f"{name:14s} peak {pk:8.5f}  first-43ms {p64:10.3e}  finite {bool(np.all(np.isfinite(y)))}  "
          f">0.8: {100 * float(np.mean(np.abs(y) > 0.8)):5.1f} %  quiet-run {best} blocks{'  ** RESTS' if best >= 64 else ''}", flush=True)
row("init")
for c in T.CONTROLS:
    for v in (0, 127):
        if T.DEFAULTS[c] != v:
            row(f"{c}={v}", **{c: v})
for kn in (dict(FORM=0, DETH=127), dict(BRTH=127, SPRD=127), dict(MASS=127, DENS=127, LEV=127, DRV=127),
           dict(EROD=127, DENS=0), dict(COHE=127, RING=127, BED=127, BLUR=127, TURB=127)):
    row(",".join(f"{a}={b}" for a, b in kn.items()), **kn)
for n in (0, 24, 108, 127):
    y = T.render(0.5, note=float(n)); print("note", n, "peak", float(np.max(np.abs(y))), bool(np.all(np.isfinite(y))))
