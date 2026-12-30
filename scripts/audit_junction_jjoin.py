"""live.LAM_JOIN (e6b61132, the build session's fix for F163) on the DSP: JUNCTION's program against live.Voice, bit for bit
(junction.bench.compare), on every panel the switch changes and on controls it must not change. Run from a tree's root (PyPy,
the SHARC emulator):

  (1) TOPO LAM, QUAL ECO, PICK EDGE: SNARE, CLAP, TOM, every INJ x BEHV, velocity 127; two hits (blocks 1 and 18);
  (2) the same at velocity 8 for INJ AUTO and SINGLE (the soft CLAP that was silent);
  (3) SNARE on PICK BUS, every INJ x BEHV (its BUS leans now);
  (4) controls: KICK and HAT on LAM/ECO/EDGE; SNARE, TOM on LAM with QUAL HI (the switch asks QUAL ECO) and on TOPO other than LAM
      with PICK EDGE.

Every option is set from the middle of its span and read back as the DSP's frame word gives it (F164).

    DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/audit_junction_jjoin.py OUT.json [part,...]
"""
import sys, json, itertools, numpy as np
sys.path.insert(0, 'src')
from dnfw.junction import bench as B, live as L
C = L.CHOICES
parts = set((sys.argv[2] if len(sys.argv) > 2 else "1,2,3,4").split(","))


def at(c, n):
    ks = [k for k in range(128) if L.option(c, k) == C[c].index(n)]
    return ks[len(ks) // 2]


def seen(kn):
    s_ = B.knobs_seen(B.knobs_words(kn))
    return {nm: C[nm][L.option(nm, int(s_[24 + i]))] for i, nm in enumerate(L.STRUCT)}


def one(tag, ty, vel, **kw):
    kn = [int(x) for x in L.knobs(ty, **{k: at(k, v) for k, v in kw.items()})]
    sk = seen(kn)
    assert all(sk[k] == v for k, v in kw.items()), (sk, kw)
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=vel)
    row = [tag, ty, vel, kw, sk["QUAL"], first, float(np.max(np.abs(a))), float(np.max(np.abs(b))), bool(np.all(np.isfinite(a)))]
    out.append(row)
    print(row, flush=True)
    with open(sys.argv[1], "w") as fh_:
        json.dump(out, fh_, indent=0)


out = []
INJ, BEHV = C["INJ"], C["BEHV"]
QUALS = [q for q in C["QUAL"] if q != "ECO"]
if "1" in parts:
    for ty, i, b in itertools.product(("SNARE", "TOM", "CLAP"), INJ, BEHV):
        one("edge", ty, 127, TOPO="LAM", PICK="EDGE", INJ=i, BEHV=b)
if "2" in parts:
    for ty, i in itertools.product(("SNARE", "TOM", "CLAP"), ("AUTO", "SINGLE")):
        one("soft", ty, 8, TOPO="LAM", PICK="EDGE", INJ=i)
if "3" in parts:
    for i, b in itertools.product(INJ, BEHV):
        one("bus", "SNARE", 127, TOPO="LAM", PICK="BUS", INJ=i, BEHV=b)
if "4" in parts:
    for ty in ("KICK", "HAT"):
        one("control", ty, 127, TOPO="LAM", PICK="EDGE", INJ="SINGLE")
    for ty in ("SNARE", "TOM"):
        one("control", ty, 127, TOPO="LAM", PICK="EDGE", INJ="SINGLE", QUAL=QUALS[0])
        for t in [x for x in C["TOPO"] if x != "LAM"][:2]:
            one("control", ty, 127, TOPO=t, PICK="EDGE", INJ="SINGLE")
print("panels", len(out), "bit for bit", sum(r[5] is None or r[5] == -1 for r in out), "first differences", sorted({str(r[5]) for r in out}))
