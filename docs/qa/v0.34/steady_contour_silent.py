"""QA v0.34 STEADY: which FDBK settings leave CONTOUR silent at its defaults (the model, live.py), surface by
surface, at C2, C3, B3 and C4: the last 1,600 samples of 200 blocks under 0.001 RMS.
Run from the root:  PYTHONPATH=src python3 docs/qa/v0.34/steady_contour_silent.py"""
import numpy as np
from dnfw.contour import live as L
def tail(patch, fd, note, bl=200):
    k = dict(L.DEFAULTS); k.update(patch, FDBK=fd); v = L.Voice()
    y = np.concatenate([v.block(k, float(note), trig=(b == 0)) for b in range(bl)])[-1600:]
    return float(np.sqrt((y * y).mean()))
silent = {}
for s in range(8):
    for note in (36, 48, 59, 60):
        silent[(s, note)] = [fd for fd in (1, 2, 3, 4, 5, 6, 10, 20, 40, 80, 127) if tail(dict(SURF=s * 16), fd, note) < 1e-3]
        print(L.SURFACES[s], note, "silent at knob", silent[(s, note)], flush=True)
