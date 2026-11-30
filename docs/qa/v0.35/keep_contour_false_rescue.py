"""QA v0.35 KEEP: is a voice that is not silent ever rescued (the model)? Low notes, every surface at its defaults:
the same note with live.RESCUE off and on, 300 blocks (0.2 s). 'moving' = RESCUE off, the last 1,600 samples over
0.001 RMS (v0.30's voice sounds: it had not stalled). A moving voice that RESCUE on rescues is changed while it
sounds: the largest difference between the two renders, and the level after against before.
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import sys, numpy as np
from dnfw.contour import live as L
def run(on, patch, fd, note, bl=300):
    L.RESCUE = on
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice(); at = None; out = []
    for b in range(bl):
        out.append(v.block(k, float(note), trig=(b == 0)))
        if at is None and v.rs: at = (b + 1) * L.BLOCK
    return np.concatenate(out), at
notes = [int(a) for a in sys.argv[1:]] or [12, 18, 24, 30, 36]
bad = n = 0
for s in range(8):
    for note in notes:
        for fd in (2, 6, 20, 80):
            off, _ = run(False, dict(SURF=s * 16), fd, note)
            on, at = run(True, dict(SURF=s * 16), fd, note)
            n += 1
            r_off = float(np.sqrt((off[-1600:] ** 2).mean())); r_on = float(np.sqrt((on[-1600:] ** 2).mean()))
            if at is not None and r_off > 1e-3:
                bad += 1
                print(L.SURFACES[s], note, "FDBK", fd, f"MOVING (tail {r_off:.4f}) yet rescued at sample {at}: tail after {r_on:.4f}",
                      f"({20*np.log10(max(r_on,1e-9)/r_off):+.1f} dB), largest difference {np.abs(on-off).max():.3f}", flush=True)
print("cases", n, "moving voices rescued", bad)
