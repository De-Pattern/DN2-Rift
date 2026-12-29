import sys, json, time, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import live as L
at = lambda c, n: next(k for k in range(128) if L.option(c, k) == L.CHOICES[c].index(n))
def ren(kn, nb, vel=1.0, note=60.0):
    v = L.Voice(0)
    return np.concatenate([v.block(kn, trig=k == 1, note=note, vel=vel) for k in range(nb)])
NB = int(sys.argv[1]) if len(sys.argv) > 1 else 60
INJ = L.CHOICES["INJ"]; PICK = L.CHOICES["PICK"]
print("INJ", INJ, "PICK", PICK, "BEHV", L.CHOICES["BEHV"])
out = []
t0 = time.time()
for ty, picks in L.EVEN_TYPES.items():
    for q in picks:
        row = {"ty": ty, "pick": PICK[q]}
        for vel in (1.0, 0.3):
            lv = {}
            for inj in INJ:
                kn = [int(x) for x in L.knobs(ty, INJ=at("INJ", inj), PICK=at("PICK", PICK[q]), BEHV=at("BEHV", "COLL"))]
                a = ren(kn, NB, vel)
                lv[inj] = (float(np.max(np.abs(a))), float(np.sqrt(np.mean(a.astype(np.float64) ** 2))), bool(np.all(np.isfinite(a))))
            keep = L.EVEN_PUSH; L.EVEN_PUSH = 0.0
            kn = [int(x) for x in L.knobs(ty, INJ=at("INJ", "SCATTER"), PICK=at("PICK", PICK[q]), BEHV=at("BEHV", "COLL"))]
            a = ren(kn, NB, vel); L.EVEN_PUSH = keep
            lv["SCATTER_old"] = (float(np.max(np.abs(a))), float(np.sqrt(np.mean(a.astype(np.float64) ** 2))), True)
            row[str(vel)] = lv
        out.append(row); print(json.dumps(row), flush=True)
print("s", time.time() - t0)
json.dump(out, open('/home/claude/aud/jsweep.json', 'w'), indent=1)
