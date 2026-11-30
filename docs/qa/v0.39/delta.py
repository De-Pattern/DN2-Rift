"""REVIEW-v0.39, the second firing: CONTOUR, LIGATURE (CDIV, DUST) and SILT, the DSL program against live.py,
case by case, with the program's steps a block; run under two trees and compare the JSON (delta_cmp.py).
usage: PYTHONPATH=<tree>/src MD_OS_BIN=... python delta.py out.json"""
import sys, json, hashlib, random
import numpy as np
out = {}
def rec(name, a, b, first, steps):
    a = np.asarray(a, np.float32)
    out[name] = {"dsl": hashlib.sha256(a.view(np.uint32).tobytes()).hexdigest()[:16],
                 "live": hashlib.sha256(np.asarray(b, np.float32).view(np.uint32).tobytes()).hexdigest()[:16],
                 "first_mismatch": first, "steps": steps, "peak": float(np.max(np.abs(a))) if len(a) else 0.0,
                 "finite": bool(np.isfinite(a).all())}

class StepDsp:
    """a bench Dsp that keeps every block's steps"""
    def __init__(self, dsp):
        self.d, self.st = dsp, []
    def __getattr__(self, k):
        return getattr(self.d, k)
    def block(self, f, slots):
        r = self.d.block(f, slots); self.st.append(self.d.steps); return r

# ---- CONTOUR
from dnfw.contour import bench as CB, machines as CM
r = random.Random(39)
cases = {"init": {}}
for s in range(0, 128, 8):
    cases[f"SURF knob {s}"] = {"SURF": s}
for d in (0, 1, 64, 127):
    cases[f"DRFT {d}"] = {"DRFT": d}
for c in CM.CONTROLS:
    for v in (0, 127):
        cases[f"{c}={v}"] = {c: v}
for i in range(30):
    kw = {c: r.randrange(128) for c in CM.CONTROLS}
    if i % 2: kw["DRFT"] = 0
    cases[f"random {i}"] = kw
for n, kw in cases.items():
    d = StepDsp(CB.Dsp())
    a, b, first = CB.compare(lambda k: CB.panel_knobs(**kw), {1: 60.0, 9: 43.0}, 16, dsp=d, stop_at_first=False)
    rec("contour/" + n, a, b, first, d.st)

# ---- SILT
from dnfw.silt import bench as SB, live as SL
cases = {"init": {}}
for c, opts in SL.CHOICES.items():
    for o in range(len(opts)):
        cases[f"{c}={opts[o]}"] = {c: o}
for c in SL.CONTROLS:
    if c not in SL.CHOICES:
        for v in (0, 127):
            cases[f"{c}={v}"] = {c: v}
for i in range(30):
    cases[f"random {i}"] = {c: (r.randrange(len(SL.CHOICES[c])) if c in SL.CHOICES else r.randrange(128)) for c in SL.CONTROLS}
for n, kw in cases.items():
    d = StepDsp(SB.Dsp())
    a, b, first = SB.compare(lambda k: SB.panel_knobs(**kw), {1: 60.0, 9: 43.0}, 16, dsp=d, offs=(13,), stop_at_first=False)
    rec("silt/" + n, a, b, first, d.st)

# ---- LIGATURE: CDIV and DUST alone (no factory patch has either)
from dnfw.ligature import bench as LB, live as L
SEED = L.seed_table()
def wiring(ty, sa, sb, d1, d2):
    rows = [(L.TICK, 0, 0, 0, 0, 9, 110), (L.PHASE, 0, 0, 0, 0, 2, 64), (L.WAVE, 2, 100, 0, 0, 0, 64),
            (ty, sa, 100, sb, 100, d1, d2)]
    return L.encode(rows, len(rows), 0)
lc = {}
for d1 in (0, 10, 20, 28, 60, 127):                 # RATIO: -4, -3, -2, 1, ...
    for sa, sb in ((3, 0), (3, L.S_TRIG), (1, 0), (0, 0)):
        lc[f"CDIV d1={d1} A={sa} B={sb}"] = (L.CDIV, sa, sb, d1, 90)
for d1 in (0, 64, 127):
    for d2 in (0, 64, 127):
        for sa, sb in ((0, 0), (3, 0), (3, L.S_TRIG), (L.S_LFO1, 1)):
            lc[f"DUST d1={d1} d2={d2} A={sa} B={sb}"] = (L.DUST, sa, sb, d1, d2)
for n, (ty, sa, sb, d1, d2) in lc.items():
    tb = list(SEED); tb[L.WHDR: L.WHDR + L.WWORDS] = wiring(ty, sa, sb, d1, d2)
    d = StepDsp(LB.Dsp())
    kn = [0] + LB.panel_knobs()[1:]
    nb = 60 if ty == L.CDIV else 24
    a, b, first = LB.compare(lambda k: kn, {1: 60.0, nb // 2: 67.0}, nb, dsp=d, offs=(nb - 6,), stop_at_first=False,
                             table_of=lambda k: tb)
    rec("ligature/" + n, a, b, first, d.st)
for p in range(L.NP):
    d = StepDsp(LB.Dsp())
    a, b, first = LB.compare(lambda k: LB.panel_knobs(PATCH=p), {1: 55.0}, 10, dsp=d, stop_at_first=False)
    rec(f"ligature/patch {L.PATCHES[p][0]}", a, b, first, d.st)
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(out), "cases;", sum(1 for v in out.values() if v["first_mismatch"] is not None), "differ from live;",
      sum(1 for v in out.values() if not v["finite"]), "not finite")
