"""JUNCTION's DSP program against live.Voice, bit for bit (junction.bench.compare), on panels the build's tests do not name:
(1) every EVEN_TYPES panel (INJ SCATTER, BEHV COLL), two hits; (2) N random panels with INJ SCATTER and BEHV COLL held and
every other knob, note and velocity random; (3) the panels F163 names (TOPO LAM at QUAL ECO)."""
import sys, json, random, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import bench as B, live as L
C = L.CHOICES
def at(c, n):                             # the middle of the option's span: a frame word can read one under the knob (26 -> 25, 92 -> 91 on page 4)
    ks = [k for k in range(128) if L.option(c, k) == C[c].index(n)]
    return ks[len(ks) // 2]
def seen(kn):                             # what compare() gives the DSP and the model
    s_ = B.knobs_seen(B.knobs_words(kn))
    return {nm: C[nm][L.option(nm, int(s_[24 + i]))] for i, nm in enumerate(L.STRUCT)}
out = {"even": [], "random": [], "lam": []}
for ty, picks in L.EVEN_TYPES.items():
    for q in picks:
        kn = [int(x) for x in L.knobs(ty, INJ=at("INJ", "SCATTER"), PICK=at("PICK", C["PICK"][q]), BEHV=at("BEHV", "COLL"))]
        a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=110)
        assert seen(kn)["INJ"] == "SCATTER" and seen(kn)["BEHV"] == "COLL" and seen(kn)["PICK"] == C["PICK"][q]
        out["even"].append([ty, C["PICK"][q], first, float(np.max(np.abs(a))), bool(np.all(np.isfinite(a)))]); print(out["even"][-1], flush=True)
random.seed(163)
for i in range(int(sys.argv[1])):
    ty = random.choice(list(L.EVEN_TYPES))
    kn = [random.randint(0, 127) for _ in range(32)]
    kn[0] = L.TYPES.index(ty) * 128 // len(L.TYPES) + 5
    kn[24 + L.STRUCT.index("INJ")] = at("INJ", "SCATTER"); kn[24 + L.STRUCT.index("BEHV")] = at("BEHV", "COLL")
    assert seen(kn)["INJ"] == "SCATTER" and seen(kn)["BEHV"] == "COLL"
    n1, n2, vel = random.choice([36.0, 60.0, 84.0]), random.choice([48.0, 72.0]), random.randint(20, 127)
    a, b, first = B.compare(lambda k: kn, {1: n1, 14: n2}, 26, vel=vel)
    out["random"].append([ty, seen(kn)["PICK"], kn, n1, n2, vel, first, float(np.max(np.abs(a))), bool(np.all(np.isfinite(a)))]); print(i, ty, first, out["random"][-1][1], round(out["random"][-1][7], 4), flush=True)
for ty, kw in (("SNARE", dict(INJ="SINGLE", PICK="EDGE")), ("TOM", dict(PICK="EDGE")), ("TOM", dict(INJ="SINGLE", PICK="EDGE")), ("SNARE", dict(INJ="OPPOS", PICK="BUS")),
               ("SNARE", dict(INJ="SCATTER", PICK="EDGE", BEHV="COLL")), ("TOM", dict(INJ="SCATTER", PICK="EDGE", BEHV="COLL"))):
    kn = [int(x) for x in L.knobs(ty, TOPO=at("TOPO", "LAM"), **{k: at(k, v) for k, v in kw.items()})]
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=127)
    sk = seen(kn); assert sk["TOPO"] == "LAM" and sk["QUAL"] == "ECO" and all(sk[k] == v for k, v in kw.items()), sk
    out["lam"].append([ty, kw, first, float(np.max(np.abs(a))), float(np.max(np.abs(b)))]); print(out["lam"][-1], flush=True)
json.dump(out, open(sys.argv[2], 'w'), indent=0)
