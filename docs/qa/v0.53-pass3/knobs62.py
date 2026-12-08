import sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT + "/src")
import numpy as np
from dnfw.junction import live as LV
d = {}
for metl in (0, 20, 40, 64, 127):
  for tune in (40, 64, 88, 100, 127):
    for pn in (30, 100):
        d[f"METL{metl}|TUNE{tune}|PNCH{pn}"] = np.asarray(LV.render("HAT", secs=0.25, note=60.0, METL=metl, TUNE=tune, PNCH=pn), np.float32)
for nm in ("OPEN", "WOSH", "DISS"):
    for v in (0, 127):
        d[f"{nm}{v}|-|-"] = np.asarray(LV.render("HAT", secs=0.25, note=60.0, **{nm: v}), np.float32)
        d[f"{nm}{v}|TUNE100|-"] = np.asarray(LV.render("HAT", secs=0.25, note=60.0, TUNE=100, **{nm: v}), np.float32)
np.savez(OUT, **d)
