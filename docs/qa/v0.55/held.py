"""REVIEW-v0.55 Part 2: does a held note of what MACHINE SEL gives stop by itself (the models, not the DSP)?
usage: held.py TREE SECONDS.  rms of each second, dB against the loudest second."""
import sys, time
import numpy as np
sys.path.insert(0, sys.argv[1] + "/src")
secs = float(sys.argv[2])
def rows(name, y, sr=48000):
    y = np.asarray(y, float)
    if y.ndim > 1: y = y.mean(axis=-1) if y.shape[-1] <= 2 else y.mean(axis=0)
    r = [float(np.sqrt(np.mean(y[i:i + sr] ** 2))) for i in range(0, len(y) - sr + 1, sr)]
    top = max(r) or 1e-12
    print(name, "peak", round(float(np.abs(y).max()), 3), "| seconds, dB re the loudest:",
          " ".join(f"{20 * np.log10(max(x, 1e-9) / top):+.1f}" for x in r), flush=True)
from dnfw.strata import live as SL
t = time.time()
for note in (36.0, 60.0, 84.0):
    rows(f"STRATA v0.55 default (DETH 127), note {note:.0f}:", SL.render(secs, note))
rows("STRATA DETH 126, note 60:", SL.render(secs, 60.0, DETH=126))
rows("STRATA v0.54 default (DETH 70), note 60:", SL.render(min(secs, 4.0), 60.0, DETH=70))
print("strata", round(time.time() - t), "s", flush=True)
