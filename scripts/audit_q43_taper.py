"""Q-R-43 (a), trial BF (2026-12-24, report 69; the model only): FDBK's push scaled by the body's own least loss, so the knob value
where a held note first sustains itself does not move with DEC, MATL and the note. BF=0: the tip's model. Prints, per cell, the first
FDBK (bisection, 1..127) at which the level at 3 s is at least 0.7 of the level at 2 s and over 1e-4.
    BF=1 PYTHONPATH=src python3 scripts/audit_q43_taper.py"""
import os, sys, itertools, numpy as np
from multiprocessing import Pool
from dnfw.fascia2 import model as M
BF = os.environ.get("BF") == "1"
def scale(v):
    m = v.modes
    return float(np.min(((1.0 - np.sqrt(m.a2)) / np.maximum(np.abs(m.amp0), 1e-9))[m.live]))
def holds(matl, dec, note, fd, ref):
    v = M.Voice({"EXCT": 0, "BODY": M.BODIES.index("MODAL"), "MATL": matl, "DEC": dec, "FDBK": fd}, note, 0.8, seed=1)
    if BF:
        v.fb_g *= scale(v) / ref
    y = v.render(3.0, gate=10); r = lambda w: float(np.sqrt(np.mean(w * w)))
    a, b = r(y[91200:96000]), r(y[-4800:])
    return b > 1e-4 and b >= 0.7 * a
def cell(a):
    matl, dec, note, ref = a
    lo, hi = 0, 128
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if holds(matl, dec, note, mid, ref): hi = mid
        else: lo = mid
    return (matl, dec, note, hi)
if __name__ == "__main__":
    ref = scale(M.Voice({"EXCT": 0, "BODY": M.BODIES.index("MODAL"), "MATL": 0, "DEC": 0}, 60, 0.8))
    cells = [(m, d, n, ref) for m in range(5) for d in (0, 32, 64, 96) for n in (36, 60, 84)]
    with Pool(2) as p: r = p.map(cell, cells, chunksize=1)
    for m in range(5):
        print(M.MATERIALS[m], " ".join(f"DEC{d}:" + "/".join(str(h if h < 128 else "-") for mm, dd, n, h in r if mm == m and dd == d) for d in (0, 32, 64, 96)))
