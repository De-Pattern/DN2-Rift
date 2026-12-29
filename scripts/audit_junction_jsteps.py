"""run from a tree's root: TOPO LAM, QUAL ECO, the type's defaults else: the DSP against the model and the program's instruction count a block (bench.Dsp.steps)"""
import sys, json, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import bench as B, live as L
C = L.CHOICES
def at(c, n):
    ks = [k for k in range(128) if L.option(c, k) == C[c].index(n)]
    return ks[len(ks) // 2]
res = []
for ty in ("SNARE", "HAT", "CLAP", "TOM"):
    for kw in (dict(), dict(INJ="SINGLE", PICK="EDGE"), dict(INJ="SCATTER", PICK="EDGE", BEHV="COLL"), dict(INJ="OPPOS", PICK="BUS")):
        kn = [int(x) for x in L.knobs(ty, TOPO=at("TOPO", "LAM"), **{k: at(k, v) for k, v in kw.items()})]
        dsp, v = B.Dsp(), L.Voice(0); steps = []; first = None; pk = 0.0
        for k in range(24):
            words = B.knobs_words(kn); f = B.Frame(); f.dd(0, words, 60.0, k == 1, 127)
            got = dsp.block(f, [0])[0]; want = v.block(B.knobs_seen(words), k == 1, B.FB.note_seen(60.0), L.F(L.F(127) * L.INV127))
            steps.append(dsp.steps); pk = max(pk, float(np.max(np.abs(got))))
            if first is None and not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
                first = k
        res.append([ty, kw, L.Hit(kn, 60.0, 1.0).E, first, pk, steps[1], max(steps[2:12])]); print(res[-1], flush=True)
json.dump(res, open(sys.argv[1], 'w'))
