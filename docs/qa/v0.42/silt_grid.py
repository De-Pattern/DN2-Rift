"""the review of v0.42, Part 2: SILT's model (dnfw.silt.live) on its start panel, one note (60, vel 0.8, gate 0.3 s, 1.2 s),
at every MAT x GEST x MODE (160 cases): finite, peak, the first sample over -60 dB, the mean, the peak 0.8 s after the release.
PYTHONPATH=src python3 docs/qa/v0.42/silt_grid.py PROCESSES OUT.json"""
import sys, json, numpy as np
from multiprocessing import Pool
from dnfw.silt import live as L
SECS, GATE = 1.2, 0.3
def run(a):
    mat, gest, mode = a
    P = L.panel()
    i = {n: k for k, n in enumerate(L.CONTROLS)}
    P[i["MAT"]] = mat; P[i["GEST"]] = gest; P[i["MODE"]] = mode
    o = L.render(P, [(0.0, 60, 0.8, GATE)], SECS)
    fin = bool(np.isfinite(o).all())
    ab = np.abs(np.nan_to_num(o))
    on = np.nonzero(ab > 1e-3)[0]
    tail = ab[int(1.1 * 48000):]
    return dict(mat=mat, gest=gest, mode=mode, finite=fin, peak=float(ab.max()), onset_ms=(float(on[0]) / 48 if len(on) else None),
                dc=float(np.nan_to_num(o).mean()), tail_peak=float(tail.max()))
if __name__ == "__main__":
    combos = [(m, g, md) for m in range(4) for g in range(10) for md in range(4)]
    with Pool(int(sys.argv[1])) as p:
        res = p.map(run, combos, chunksize=2)
    json.dump(res, open(sys.argv[2], "w"))
