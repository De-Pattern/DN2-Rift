"""QA v0.35 KEEP: how long a rescued CONTOUR note takes to come up (the model): 2 s held (3,000 blocks), RMS in
10 ms windows; the first window within 6 dB of the last 200 ms's level. C4 (60) beside it: centred, never stalled.
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import numpy as np
from dnfw.contour import live as L
def run(patch, fd, note, bl=3000):
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice(); at = None; out = []
    for b in range(bl):
        out.append(v.block(k, float(note), trig=(b == 0)))
        if at is None and v.rs: at = (b + 1) * L.BLOCK
    y = np.concatenate(out)
    w = np.sqrt((y[: len(y) // 480 * 480].reshape(-1, 480) ** 2).mean(axis=1))
    end = float(w[-20:].mean())
    up = int(np.argmax(w > end / 2)) * 10 if end > 0 else -1
    return end, up, at
for s in (0, 1, 4, 5):
    for note in (24, 36, 48, 59, 60):
        for fd in (6, 20, 80):
            end, up, at = run(dict(SURF=s * 16), fd, note)
            print(L.SURFACES[s], note, "FDBK", fd, f"settled {20*np.log10(max(end,1e-9)):.1f} dBFS, within 6 dB of it after {up} ms,",
                  f"rescued by sample {at}" if at else "not rescued", flush=True)
