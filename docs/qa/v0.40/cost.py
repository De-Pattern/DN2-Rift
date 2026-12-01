"""REVIEW-v0.40: each changed machine's DSL program for one voice, run as its model: the block's steps (the
model's, not the unit's instructions), its memory accesses by region (L1 < 0x20000000, L2 0x2000_0000..0x2020_0000,
DDR from 0x8000_0000), the output's hash and the first block that differs from live.py. Run under two trees and
compare the JSON (cost_cmp.py). The 'est' column is steps + 4 L2 + 8 DDR: the weights are READ off the plan's own
rows (docs: rift-v040-speed-plan), not measured here; it is an estimate, never a gate number.
usage: PYTHONPATH=<tree>/src MD_OS_BIN=... python cost.py out.json"""
import sys, json, hashlib
import numpy as np
from dnfw.perc import dsl
cnt = {"L1": 0, "L2": 0, "DDR": 0}
def reg(a):
    a &= 0xFFFFFFFF
    return "DDR" if a >= 0x80000000 else "L2" if 0x20000000 <= a < 0x20200000 else "L1"
_g, _p = dsl.Mem.get, dsl.Mem.put
def get(self, a):
    cnt[reg(a)] += 1
    return _g(self, a)
def put(self, a, v):
    cnt[reg(a)] += 1
    return _p(self, a, v)
dsl.Mem.get, dsl.Mem.put = get, put

class Tap:
    """a bench Dsp that keeps every block's steps and accesses"""
    def __init__(self, d):
        self.d, self.rows = d, []
    def __getattr__(self, k):
        return getattr(self.d, k)
    def block(self, f, slots):
        for k in cnt: cnt[k] = 0
        r = self.d.block(f, slots)
        self.rows.append((self.d.steps, cnt["L1"], cnt["L2"], cnt["DDR"]))
        return r

out = {}
def rec(name, a, b, first, rows):
    a = np.asarray(a, np.float32)
    pick = {f"b{k}": rows[k] for k in (0, 1, 2, 10, 20, len(rows) - 1) if k < len(rows)}
    worst = max(rows, key=lambda r: r[0] + 4 * r[2] + 8 * r[3])
    out[name] = {"dsl": hashlib.sha256(a.view(np.uint32).tobytes()).hexdigest()[:16], "first_mismatch": first,
                 "blocks": pick, "worst": worst, "est_worst": worst[0] + 4 * worst[2] + 8 * worst[3],
                 "est_b20": rows[20][0] + 4 * rows[20][2] + 8 * rows[20][3] if len(rows) > 20 else None}
    print(name, out[name], flush=True)

def go(name, fn):
    try:
        fn()
    except Exception as e:                     # a tree without the case
        out[name] = {"error": repr(e)[:200]}
        print(name, "ERROR", repr(e)[:200], flush=True)

from dnfw.organ import bench as OB
for nm, panel in (("init", {}), ("heavy R16 R1 CELESTE MIXT", {"R16": 90, "R1": 100, "CELESTE": 70, "MIXT": 127}),
                  ("TREM 127", {"TREM": 127, "TRATE": 127}), ("BLOM EDGE", {"BLOM": 110, "EDGE": 127})):
    def f(nm=nm, panel=panel):
        d = Tap(OB.Dsp()); a, b, first = OB.compare(lambda k: panel, {1: 60.0, 14: 67.0}, 30, dsp=d); rec("ORGAN " + nm, a, b, first, d.rows)
    go("ORGAN " + nm, f)

from dnfw.digidrum import bench as DB, machines as DM
for tk in range(len(DM.TYPES)):
    def f(tk=tk):
        d = Tap(DB.Dsp()); a, b, first = DB.compare(lambda k: DB.panel_knobs(TYPE=int(tk * 128 / 6) + 5), {1: 60.0, 14: 48.0}, 30, dsp=d); rec("DIGIDRUM " + DM.TYPES[tk], a, b, first, d.rows)
    go("DIGIDRUM " + DM.TYPES[tk], f)

from dnfw.silt import bench as SB
def f():
    d = Tap(SB.Dsp()); a, b, first = SB.compare(lambda k: SB.panel_knobs(), {1: 60.0, 14: 48.0}, 30, dsp=d); rec("SILT init", a, b, first, d.rows)
go("SILT init", f)

from dnfw.ligature import bench as LB
for pt in (0, 40, 90, 127):
    def f(pt=pt):
        d = Tap(LB.Dsp()); a, b, first = LB.compare(lambda k: [pt] + LB.panel_knobs()[1:], {1: 60.0, 14: 48.0}, 30, dsp=d); rec(f"LIGATURE PATCH {pt}", a, b, first, d.rows)
    go(f"LIGATURE PATCH {pt}", f)

from dnfw.fascia import bench as FB, machines as FM
D = dict(FM.DEFAULTS)
cases = {"init": D}
for c in ("TYPA", "TYPB", "BODA", "XMOD"):
    if c in FM.CHOICES:
        for j, o in enumerate(FM.CHOICES[c]):
            cases[f"{c}={o}"] = {**D, c: j}
for c in ("ATK", "MORPH", "BUZZ", "COUP", "DUST", "HARD", "CLIK"):
    if c in D:
        cases[f"{c}=127"] = {**D, c: 127}
for nm, p in cases.items():
    def f(nm=nm, p=p):
        d = Tap(FB.Dsp()); a, b, first = FB.compare_voice(p, [(0.0, 60, 1.0), (0.0093, 67, 0.7)], 30, dsp=d); rec("FASCIA " + nm, a, b, first, d.rows)
    go("FASCIA " + nm, f)
json.dump(out, open(sys.argv[1], "w"), indent=0)
