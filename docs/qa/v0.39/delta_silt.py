"""REVIEW-v0.39, the second firing: SILT, the DSL program against live.py, every MAT x GEST and random panels,
struck twice; 'pulse' says live's pulse (p_n) was set in the case. usage as delta.py"""
import sys, json, hashlib, random
import numpy as np
from dnfw.silt import bench as SB, live as SL
from dnfw.fascia import bench as FB
r = random.Random(39); out = {}
cases = {"init": {}}
for m in range(len(SL.CHOICES["MAT"])):
    for g in range(len(SL.CHOICES["GEST"])):
        cases[f"MAT={SL.CHOICES['MAT'][m]} GEST={SL.CHOICES['GEST'][g]}"] = {"MAT": m, "GEST": g, SL.CONTROLS[6]: 100}
for i in range(24):
    cases[f"random {i}"] = {c: (r.randrange(len(SL.CHOICES[c])) if c in SL.CHOICES else r.randrange(128)) for c in SL.CONTROLS}
class StepDsp:
    def __init__(self, dsp): self.d, self.st = dsp, []
    def __getattr__(self, k): return getattr(self.d, k)
    def block(self, f, slots):
        x = self.d.block(f, slots); self.st.append(self.d.steps); return x
EV, OFFS, NB = {26: 60.0, 50: 43.0}, (40, 64), 72
for n, kw in cases.items():
    d = StepDsp(SB.Dsp()); kn = SB.panel_knobs(**kw)
    a, b, first = SB.compare(lambda k: kn, EV, NB, dsp=d, offs=OFFS, stop_at_first=False)
    v = SL.SlotVoice(0); words = SB.knobs_words(kn); pulse = 0
    for k in range(NB):
        v.dsp_block(SB.knobs_seen(words), k in EV, FB.note_seen(EV.get(k, 60.0)), 127, k in OFFS)
        s = getattr(v, "s", v)
        pulse += int(getattr(s, "p_n", 0) > 0 and getattr(s, "p_i", 0) < getattr(s, "p_n", 0))
    a = np.asarray(a, np.float32)
    out["silt/" + n] = {"dsl": hashlib.sha256(a.view(np.uint32).tobytes()).hexdigest()[:16],
                        "live": hashlib.sha256(np.asarray(b, np.float32).view(np.uint32).tobytes()).hexdigest()[:16],
                        "first_mismatch": first, "steps": d.st, "peak": float(np.max(np.abs(a))), "finite": bool(np.isfinite(a).all()),
                        "pulse_blocks": pulse}
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(out), "cases;", sum(1 for v in out.values() if v["first_mismatch"] is not None), "differ from live;",
      sum(1 for v in out.values() if v["peak"] == 0), "silent;", sum(1 for v in out.values() if v["pulse_blocks"]), "with a pulse")
