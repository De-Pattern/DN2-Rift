import sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT + "/src")
import numpy as np
from dnfw.junction import live as LV
CASES = [({}, 60), ({"TUNE": 76}, 60), ({"TUNE": 88}, 60), ({"TUNE": 100}, 60), ({"TUNE": 127}, 60), ({"TUNE": 40}, 60), ({}, 72), ({}, 84),
         ({"PNCH": 127}, 60), ({"PNCH": 100}, 60), ({"PNCH": 0}, 60), ({"DEC": 127}, 60), ({"TUNE": 0}, 36)]
d = {}
for ty in ("HAT", "CYMBAL"):
    for q in (0, 95):
        for i, (kw, note) in enumerate(CASES):
            k = dict(kw); k["QUAL"] = q
            d[f"{ty}|{q}|{i}"] = np.asarray(LV.render(ty, secs=0.25, note=float(note), **k), np.float32)
np.savez(OUT, **d)
print("done", ROOT, getattr(LV, "HALF", None), getattr(LV, "HALF_TYPES", None))
