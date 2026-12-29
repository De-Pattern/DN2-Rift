"""The Stability Auditor (report 90, addendum): SPALL's COUP_HOLD attacked in the model: the level before the output's clip
with FRQB on and near FRQA, COUP 127, over the knobs' travel; hold on and off. Nothing here touches firmware."""
import sys, time, json
from dnfw.spall import live as SL
from dnfw.spall import machines as DM
base = {c: v for c, v in DM.KNOB_DEFAULTS.items()}
base.update({c: (DM.OPT_DEFAULTS[c] * 128 + 64) // len(DM.CHOICES[c]) for c in DM.OPT_DEFAULTS})
if SL.STOCK_TUNE:
    base["TUNE"] = getattr(SL._FM, "TUNE_CENTRE", base["TUNE"])
sat0 = SL.sat
def worst(on, secs, **kw):
    k = dict(base); k.update(kw); seen = [0.0]
    def s(x):
        v = abs(float(x))
        if not (v == v) or v > seen[0]: seen[0] = v if v == v else float("inf")
        return sat0(x)
    SL.sat, SL.COUP_HOLD = s, on
    try: SL.render(secs, **k)
    finally: SL.sat, SL.COUP_HOLD = sat0, True
    return seen[0]
rows = []; t0 = time.time()
secs = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
for ring in (90, 127):
    for fa in (0, 16, 32, 48, 60, 80, 100, 127):
        for d in (0, 1, 2, 4, 8, 12, -2, -8):
            fb = fa + d
            if not 0 <= fb <= 127: continue
            w = worst(True, secs, FRQA=fa, FRQB=fb, COUP=127, RING=ring)
            rows.append((ring, fa, fb, round(w, 3)))
            print(ring, fa, fb, round(w, 3), round(time.time() - t0), flush=True)
json.dump(rows, open("/home/claude/runs/coup.json", "w"))
bad = [r for r in rows if not r[3] < 1.0]
print("rows", len(rows), "max", max(r[3] for r in rows), "at or over 1.0:", bad)
