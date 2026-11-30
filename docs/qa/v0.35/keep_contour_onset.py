"""QA v0.35 KEEP: what a rescued CONTOUR note sounds like at its start (the model). For every case of keep_contour_sweep.py
that is rescued: the first sample over 10 % of the render's peak (the onset), the same with FDBK 0 (never
stalls), the level of the last 1,600 samples against FDBK 0's and against the same patch with RESCUE off.
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import numpy as np
from dnfw.contour import live as L
def run(patch, fd, note, bl=120):
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice()
    y = np.concatenate([v.block(k, float(note), trig=(b == 0)) for b in range(bl)])
    return y, v
def onset(y):
    p = np.abs(y).max()
    return int(np.argmax(np.abs(y) > 0.1 * p)) if p > 0 else -1
def db(a, b): return 20 * np.log10(max(a, 1e-9) / max(b, 1e-9))
on, lv = [], []
for s in range(8):
    for note in (24, 36, 47, 48, 59):
        y0, _ = run(dict(SURF=s * 16), 0, note)
        r0 = float(np.sqrt((y0[-1600:] ** 2).mean()))
        for fd in (1, 2, 3, 4, 5, 6, 10, 20, 40, 80, 127):
            y, v = run(dict(SURF=s * 16), fd, note)
            if not v.rs: continue
            r = float(np.sqrt((y[-1600:] ** 2).mean()))
            pre = float(np.abs(y[:256]).max())
            on.append(onset(y) - onset(y0)); lv.append(db(r, r0))
            print(L.SURFACES[s], note, fd, "onset", onset(y), "fdbk0 onset", onset(y0), f"first 256 peak {pre:.4f}",
                  f"tail vs FDBK 0 {db(r, r0):+.1f} dB", flush=True)
on, lv = np.array(on), np.array(lv)
print("rescued", len(on), "onset later than FDBK 0 by (samples): median", np.median(on), "max", on.max(), "over 480 (10 ms):", int((on > 480).sum()))
print("tail level vs FDBK 0 (dB): median", round(float(np.median(lv)), 1), "min", round(float(lv.min()), 1), "max", round(float(lv.max()), 1),
      "more than 20 dB down:", int((lv < -20).sum()), "more than 40 dB down:", int((lv < -40).sum()))
