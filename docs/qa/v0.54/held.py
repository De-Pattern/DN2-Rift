"""REVIEW-v0.54 Part 2: what a held note of the init patch does over seconds (the models, not the DSP).
QA's check of 2026-12-08 held a note for 130 blocks (87 ms); "fades shortly after selection" (Q-R-13) is slower.
usage: held.py TREE.  rms of each half second, dB against the loudest half second."""
import sys, time
import numpy as np
sys.path.insert(0, sys.argv[1] + "/src")
def rows(name, y, sr=48000):
    y = np.asarray(y, float)
    if y.ndim > 1: y = y.mean(axis=-1) if y.shape[-1] <= 2 else y.mean(axis=0)
    h = sr // 2; r = [float(np.sqrt(np.mean(y[i:i + h] ** 2))) for i in range(0, len(y) - h + 1, h)]
    top = max(r) or 1e-12
    print(name, "peak", round(float(np.abs(y).max()), 3), "| half seconds, dB re the loudest:",
          " ".join(f"{20 * np.log10(max(x, 1e-9) / top):+.1f}" for x in r), flush=True)
from dnfw.strata import live as SL
t = time.time()
for note in (48.0, 60.0):
    rows(f"STRATA default, note {note:.0f}, held 4 s:", SL.render(4.0, note))
print("strata", round(time.time() - t), "s", flush=True)
from dnfw.fascia import live as FL, machines as FM
t = time.time()
for note in (48.0, 60.0, 72.0):
    rows(f"FASCIA MACHINE SEL default (the vibraphone), note {note:.0f}, held 4 s:", FL.render_voice(dict(FM.DEFAULTS), note, seconds=4.0))
print("fascia", round(time.time() - t), "s", flush=True)
