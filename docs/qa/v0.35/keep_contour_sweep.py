"""QA v0.35 KEEP: CONTOUR's rescue (live.RESCUE), the model: last review's 264 cases again, and for each
rescued voice: when the rescue came (samples after the note), how long the voice had been under 0.001 before it,
and the largest sample-to-sample step in the 512 samples after the rescue against the render's peak.
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import sys, numpy as np
from dnfw.contour import live as L
FDS = (1, 2, 3, 4, 5, 6, 10, 20, 40, 80, 127)
def run(patch, fd, note, bl=200):
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice()
    out, at = [], None
    for b in range(bl):
        out.append(v.block(k, float(note), trig=(b == 0)))
        if at is None and v.rs:
            at = b
    y = np.concatenate(out)
    return y, at, v
rows = []
for s in range(8):
    for note in (36, 48, 59, 60, 24, 47):
        for fd in FDS:
            y, at, v = run(dict(SURF=s * 16), fd, note)
            tail = float(np.sqrt((y[-1600:] ** 2).mean()))
            rows.append((s, note, fd, tail, at, float(np.abs(y).max())))
            print(L.SURFACES[s], note, fd, f"tail {tail:.5f}", "rescued at block", at, f"peak {np.abs(y).max():.3f}", flush=True)
n = len(rows); sil = [r for r in rows if r[3] < 1e-3]; res = [r for r in rows if r[4] is not None]
print("cases", n, "silent", len(sil), "rescued", len(res), "silent though rescued", len([r for r in sil if r[4] is not None]),
      "silent never rescued", len([r for r in sil if r[4] is None]))
print("rescue block: min", min(r[4] for r in res), "max", max(r[4] for r in res), "BLOCK", L.BLOCK)
