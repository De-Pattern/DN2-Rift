"""JUNCTION, the model (live.Voice): every TOPO x INJ x PICK x BEHV panel of a type (the other knobs at the type's defaults),
one hit at note 60, velocity 1.0, NB blocks: peak and RMS. Lists the panels 40 dB or more under the type's median peak."""
import sys, json, itertools, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import live as L
C = L.CHOICES
at = lambda c, i: next(k for k in range(128) if L.option(c, k) == i)
NB = int(sys.argv[1]); extra = sys.argv[2:]          # extra: NAME=option-name pairs held for the whole scan
hold = dict(e.split("=") for e in extra)
res = {}
for ty in ("KICK", "SNARE", "HAT", "CLAP", "TOM"):
    rows = []
    for t, i, q, b in itertools.product(range(len(C["TOPO"])), range(len(C["INJ"])), range(len(C["PICK"])), range(len(C["BEHV"]))):
        kw = dict(TOPO=at("TOPO", t), INJ=at("INJ", i), PICK=at("PICK", q), BEHV=at("BEHV", b))
        for n, v in hold.items():
            kw[n] = at(n, C[n].index(v))
        kn = [int(x) for x in L.knobs(ty, **kw)]
        v = L.Voice(0)
        a = np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=1.0) for k in range(NB)])
        rows.append((C["TOPO"][t], C["INJ"][i], C["PICK"][q], C["BEHV"][b], float(np.max(np.abs(a))), float(np.sqrt(np.mean(a.astype(np.float64) ** 2))), bool(np.all(np.isfinite(a)))))
    med = float(np.median([r[4] for r in rows]))
    low = [r for r in rows if r[4] < med * 0.01]
    res[ty] = {"median_peak": med, "panels": len(rows), "not_finite": sum(not r[6] for r in rows), "max_peak": max(r[4] for r in rows), "low": low, "rows": rows}
    print(ty, "median", round(med, 3), "max", round(res[ty]["max_peak"], 4), "not finite", res[ty]["not_finite"], "40 dB under:", len(low), flush=True)
    for r in low:
        print("   ", r[:4], "%.2e" % r[4], flush=True)
json.dump(res, open('out/audit_jscan_%s.json' % ("_".join(extra) or "defaults"), 'w'))
