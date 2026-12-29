"""run from a tree's root: TOPO LAM (QUAL ECO, the default), every INJ x PICK x BEHV, velocities 127, 32 and 8: the panels with a silent hit (peak under 1e-4)"""
import sys, json, itertools, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import live as L
C = L.CHOICES
def at(c, i):
    ks = [k for k in range(128) if L.option(c, k) == i]; return ks[len(ks) // 2]
res = {}
for ty in ("KICK", "SNARE", "HAT", "CLAP", "TOM"):
    rows = []
    for i, q, b in itertools.product(range(5), range(7), range(5)):
        kn = [int(x) for x in L.knobs(ty, TOPO=at("TOPO", 6), INJ=at("INJ", i), PICK=at("PICK", q), BEHV=at("BEHV", b))]
        pk = []
        for vel in (127, 32, 8):
            v = L.Voice(0); a = np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=L.F(L.F(vel) * L.INV127)) for k in range(40)]); pk.append(float(np.max(np.abs(a))))
        rows.append([C["INJ"][i], C["PICK"][q], C["BEHV"][b]] + pk)
    res[ty] = rows
    print(ty, "of 175 panels, silent (under 1e-4) at velocity 127:", sum(r[3] < 1e-4 for r in rows), "| at 32:", sum(r[4] < 1e-4 for r in rows), "| at 8:", sum(r[5] < 1e-4 for r in rows),
          "| silent at 8 but heard at 127:", sorted({(r[0], r[1]) for r in rows if r[5] < 1e-4 and r[3] >= 1e-4}))
json.dump(res, open(sys.argv[1], 'w'))
