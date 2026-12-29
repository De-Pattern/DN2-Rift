"""TOPO LAM at QUAL ECO, every INJ x PICK x BEHV, per type: peak; run from a tree's root (the tip, or the trial copy)"""
import sys, json, itertools, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import live as L
C = L.CHOICES
at = lambda c, i: next(k for k in range(128) if L.option(c, k) == i)
res = {}
for ty in ("SNARE", "HAT", "CLAP", "TOM", "KICK"):
    rows = []
    for i, q, b in itertools.product(range(5), range(7), range(5)):
        kn = [int(x) for x in L.knobs(ty, TOPO=at("TOPO", 6), INJ=at("INJ", i), PICK=at("PICK", q), BEHV=at("BEHV", b))]
        h = L.Hit(kn, 60.0, 1.0); v = L.Voice(0)
        a = np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=1.0) for k in range(60)])
        rows.append([C["INJ"][i], C["PICK"][q], C["BEHV"][b], float(np.max(np.abs(a))), float(np.sqrt(np.mean(a.astype(np.float64) ** 2))), int(h.E)])
    res[ty] = rows
    pk = np.array([r[3] for r in rows])
    print(ty, "E", rows[0][5], "panels", len(rows), "exactly 0:", int((pk == 0).sum()), "under 1e-3:", int((pk < 1e-3).sum()), "under 0.01:", int((pk < 0.01).sum()), "median %.3f max %.3f" % (np.median(pk), pk.max()))
json.dump(res, open(sys.argv[1], 'w'))
