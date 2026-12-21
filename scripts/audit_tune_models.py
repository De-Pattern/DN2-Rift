"""Host sweep (float32 models, no DSP): each STOCK_TUNE machine at the ends of stock's TUNE range.
finite? peak? over notes x TUNE words. The models are what the DSP equals bit for bit (the runner holds that)."""
import sys, json, importlib, warnings
import numpy as np
warnings.simplefilter("error")           # an overflow or invalid op in numpy raises
from dnfw.fascia import machines as FM
NOTES = (0, 24, 36, 48, 60, 72, 84, 96, 108, 127)
WORDS = {"-60": FM.TUNE_LO, "-24": 0x4000 - 24 * 256, "0": 0x4000, "+24": 0x4000 + 24 * 256, "+36": 0x4000 + 36 * 256,
         "+48": 0x4000 + 48 * 256, "+60": FM.TUNE_HI}
NB = int(sys.argv[2]) if len(sys.argv) > 2 else 60
def knobs(M, **over):
    k = {**M.KNOB_DEFAULTS, **M.OPT_DEFAULTS}
    k = {c: k[c] for c in M.CONTROLS}; k.update(over); return k
def run(name, variant, over):
    M = importlib.import_module(f"dnfw.{name}.machines"); L = importlib.import_module(f"dnfw.{name}.live")
    rows = []
    for note in NOTES:
        for lab, w in WORDS.items():
            k = knobs(M, **over); k["TUNE"] = w
            v = L.Voice(); pk = 0.0; bad = None; rms = 0.0; n = 0
            try:
                for b in range(NB):
                    o = v.block(k, float(note), b == 0)
                    if not np.all(np.isfinite(o)): bad = f"non-finite at block {b}"; break
                    pk = max(pk, float(np.max(np.abs(o)))); rms += float(np.sum(o.astype(np.float64) ** 2)); n += len(o)
            except Exception as e:
                bad = f"{type(e).__name__}: {e} at block {b}"
            rows.append(dict(machine=name, variant=variant, note=note, tune=lab, peak=round(pk, 4),
                             rms=round((rms / max(n, 1)) ** 0.5, 5), bad=bad, on=bool(getattr(v, "on", True))))
    return rows
CASES = {
 "contour": [("default", {}), ("FDBK 127", {"FDBK": 127}), ("FDBK 127 FM 127 FOLD 127", {"FDBK": 127, "FM": 127, "FOLD": 127}),
             ("FDBK 40 RATIO 127", {"FDBK": 40, "RATIO": 127})],
 "strata": [("default", {}), ("COHE 127 RING 127 DRV 127", {"COHE": 127, "RING": 127, "DRV": 127}), ("SHFT 127 SIZE 127", {"SHFT": 127, "SIZE": 127})],
 "spall": [("default", {}), ("TONE COUP 127 RING 127", {"TYPE": 2, "COUP": 127, "RING": 127}), ("CHIP SPRD 127", {"TYPE": 3, "SPRD": 127})],
}
out = []
for name in sys.argv[1].split(","):
    for variant, over in CASES[name]:
        r = run(name, variant, over); out += r
        bad = [x for x in r if x["bad"]]
        print(f"{name:8s} {variant:28s} cells {len(r)}  bad {len(bad)}  max peak {max(x['peak'] for x in r):.3f}", flush=True)
        for x in bad[:6]: print("   ", x)
json.dump(out, open(f"docs/audit/data/r58_tune_models_{sys.argv[1].replace(',', '_')}.json", "w"), indent=0)
