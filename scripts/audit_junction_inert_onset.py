"""Audit (report 53, 2026-12-21): HAT's and CYMBAL's marked controls at the hit's onset (the band measure in
audit_junction_inert_ear.py is Hann-windowed and hides the first milliseconds). The default panel, one hit, 133 ms; the
control at 0 against 64 and 127: the difference signal's level against the hit's own in the first 1.3 ms, 5 ms and the
whole render, and the hit's peak. Model only (live.Voice; the DSP equals it).
    PYTHONPATH=src python3 -I scripts/audit_junction_inert_onset.py   (from a worktree's root)"""
import sys; sys.path.insert(0, "src")
import numpy as np
from dnfw.junction import live as L, machines as M
def r(kn):
    v = L.Voice(0)
    return np.concatenate([np.asarray(v.block(list(kn), trig=(b == 0), note=60.0, vel=0.79)).ravel() for b in range(200)]).astype(np.float64)
db = lambda x: 10 * np.log10(np.mean(x * x) + 1e-30)
pk = lambda x: 20 * np.log10(np.max(np.abs(x)) + 1e-30)
for t in ("HAT", "CYMBAL"):
    base = [int(x) for x in L.knobs(t)]
    for c in M.INERT[t]:
        j = L.KNOBS.index(c); k0 = list(base); k0[j] = 0; a = r(k0); rows = []
        for v in (64, 127):
            k1 = list(base); k1[j] = v; b = r(k1); d = a - b
            rows.append("the same bit for bit" if not d.any() else
                        f"largest sample difference {np.max(np.abs(d)):.3f}; against the hit: first 1.3 ms {db(d[:64]) - db(a[:64]):6.1f} dB, first 5 ms {db(d[:256]) - db(a[:256]):6.1f} dB, 133 ms {db(d) - db(a):6.1f} dB; peak {pk(b) - pk(a):+.1f} dB")
        print(f"{t:6s} {c:5s}: at 64: {rows[0]}\n{'':14s}at 127: {rows[1]}", flush=True)
