"""QA v0.35 KEEP: keep_contour_false_rescue.py's question away from the defaults: small surfaces, RATIO at 0, GRIT full,
notes 0, 12, 24 (the model; RESCUE off against on, 300 blocks).
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import numpy as np
from dnfw.contour import live as L
def run(on, patch, fd, note, bl=300):
    L.RESCUE = on
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice(); at = None; out = []
    for b in range(bl):
        out.append(v.block(k, float(note), trig=(b == 0)))
        if at is None and v.rs: at = (b + 1) * L.BLOCK
    return np.concatenate(out), at
bad = n = 0
for name, var in (("SIZX 10 SIZY 10", dict(SIZX=10, SIZY=10)), ("RATIO 0", dict(RATIO=0)), ("GRIT 127", dict(GRIT=127))):
    for s in range(8):
        for note in (0, 12, 24):
            for fd in (6, 40):
                p = dict(var, SURF=s * 16)
                off, _ = run(False, p, fd, note); on, at = run(True, p, fd, note); n += 1
                r_off = float(np.sqrt((off[-1600:] ** 2).mean())); r_on = float(np.sqrt((on[-1600:] ** 2).mean()))
                if at is not None and r_off > 1e-3:
                    bad += 1
                    print(name, L.SURFACES[s], note, "FDBK", fd, f"MOVING (tail {r_off:.4f}) yet rescued at sample {at}: tail after {r_on:.4f}",
                          f"({20*np.log10(max(r_on,1e-9)/r_off):+.1f} dB), largest difference {np.abs(on-off).max():.3f}", flush=True)
print("cases", n, "moving voices rescued", bad)
