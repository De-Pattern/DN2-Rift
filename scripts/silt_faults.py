"""SILT's three faults (the owner, 2027-01-01): FLUID's drips and MORPH's fragments clicked, TREMO on FIBER was near silent, until 0.62-t25. The model (silt.live) as the DN2 drives it.
A click: the largest second difference of the output against its own 99.9th percentile. python scripts/silt_faults.py"""
import sys, numpy as np
sys.path.insert(0, "src")
from dnfw.silt import live as LV, bench as B
def play(secs=1.5, rel=0.3, note=60.0, seed=0, **kw):
    v = LV.SlotVoice(seed); k = B.panel_knobs(**kw); out = []
    for _ in range(20): v.dsp_block(k, False, note, 127, False)
    n, m = int(secs * 1500), int(rel * 1500)
    for b in range(n + m): out.append(np.asarray(v.dsp_block(k, b == 0, note, 127, b == n), dtype=np.float64).reshape(-1))
    return np.concatenate(out)
def click(y):
    d = np.abs(np.diff(y, 2)); return d.max() / max(np.percentile(d, 99.9), 1e-9), d.max()
def db(x): return 20 * np.log10(max(x, 1e-9))
if __name__ == "__main__":
    for name, kw in (("FLUID", dict(MAT="FLUID")), ("FLUID DENS 100", dict(MAT="FLUID", DENS=100)), ("FLUID DENS 127 COHE 100", dict(MAT="FLUID", DENS=127, COHE=100)), ("SKIN", dict(MAT="SKIN")),
                     *((f"{m} MORPH {x}", dict(MAT=m, MORPH=x)) for m in ("FIBER", "SKIN", "FLUID") for x in (0, 40, 80, 110)),
                     *((f"FIBER {g}", dict(GEST=g)) for g in ("BOW", "TREMO", "SPICC")), *((f"{m} TREMO", dict(MAT=m, GEST="TREMO")) for m in ("SILT", "SKIN", "FLUID"))):
        y = play(**kw); r, d = click(y); print(f"{name:26} peak {db(np.abs(y).max()):6.1f} dB  rms {db(np.sqrt((y*y).mean())):6.1f}  corner {r:7.1f}x  ({d:.4f})", flush=True)
