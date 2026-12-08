"""rc against v0.52 without a window: level of 0-1 ms, 1-5 ms, 5-20 ms and the rest (argv: rc.npz v052.npz)"""
import sys
import numpy as np
r = np.load(sys.argv[1]); v = np.load(sys.argv[2])


def db(s, a, b):
    s = s[a:b].astype(float)
    return 10 * np.log10(np.mean(s * s) + 1e-30)


for k in r.files:
    print(k, ["%.2f" % (db(r[k], a, b) - db(v[k], a, b)) for a, b in ((0, 48), (48, 240), (240, 960), (960, len(r[k])))],
          "ceiling %d / %d" % ((np.abs(r[k]) >= 0.8999).sum(), (np.abs(v[k]) >= 0.8999).sum()))
