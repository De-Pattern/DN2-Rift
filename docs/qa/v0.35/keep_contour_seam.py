"""QA v0.35 KEEP: a rescued CONTOUR voice's level, settled (600 blocks, 0.4 s; the last 4,800 samples), against
the same patch at FDBK 0, at B3 (59: rescued if it stalls) and C4 (60: the centred feedback, never watched).
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import numpy as np
from dnfw.contour import live as L
def run(patch, fd, note, bl=600):
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice()
    y = np.concatenate([v.block(k, float(note), trig=(b == 0)) for b in range(bl)])
    return float(np.sqrt((y[-4800:] ** 2).mean())), float(np.sqrt((y[3360:3840] ** 2).mean())), v
def db(a, b): return 20 * np.log10(max(a, 1e-9) / max(b, 1e-9))
for s in range(8):
    r0 = {n: run(dict(SURF=s * 16), 0, n)[0] for n in (59, 60)}
    for fd in (4, 20, 80):
        a, a80, va = run(dict(SURF=s * 16), fd, 59)
        b, b80, vb = run(dict(SURF=s * 16), fd, 60)
        print(L.SURFACES[s], "FDBK", fd, f"B3 {db(a, r0[59]):+.1f} dB vs FDBK 0 ({'rescued' if va.rs else 'not rescued'}; at 80 ms {db(a80, r0[59]):+.1f}),",
              f"C4 {db(b, r0[60]):+.1f} dB, the step B3 to C4 {db(b, a):+.1f} dB", flush=True)
