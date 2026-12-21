"""Audit (2026-12-21, report 58): each STOCK_TUNE machine's DSP program (run on the host, the benches' own compare)
against its float32 live model, at TUNE words outside the old knob's reach. The unit tests' panels keep the old knob's
pitches (word 0x4000 + 96 (k - 64)); the runner compares the assembled code with this same program.

    PYTHONPATH=src python3 scripts/audit_tune_live.py [--json OUT]
"""
import sys, json, importlib
import numpy as np
from dnfw.fascia import machines as FM, bench as FB
LO, HI, Z = FM.TUNE_LO, FM.TUNE_HI, FM.TUNE_ZERO
CELLS = [(0, LO), (24, LO), (60, LO), (60, Z + 0x55), (60, Z - 1), (60, Z + 36 * 256 + 0x80), (60, HI), (108, HI), (127, HI),
         (36, Z - 37 * 256 - 3), (96, Z + 49 * 256 + 255)]
FORCE = {}
res = {}
for name in ("contour", "spall", "strata", "junction"):
    B = importlib.import_module(f"dnfw.{name}.bench")
    old = B.DM.word_of
    B.DM.word_of = lambda c, k, old=old: FORCE["w"] if c == "TUNE" else old(c, k)
    variants = [("default", {})]
    if name == "junction":
        variants = [(t, t) for t in ("KICK", "SNARE", "HAT", "CYMBAL")]
    if name == "contour":
        variants.append(("FDBK 127", {"FDBK": 127}))
    for vn, kw in variants:
        for note, w in CELLS:
            FORCE["w"] = w
            kn = B.panel_knobs(kw) if name == "junction" else B.panel_knobs(**kw)
            a, b, first = B.compare(lambda k, kn=kn: kn, {1: float(note), 7: float(note)}, 12)
            a, b = np.asarray(a), np.asarray(b)
            key = f"{name} {vn} note {note} word {w:#06x}"
            res[key] = dict(first_mismatch=first, finite=bool(np.all(np.isfinite(a))), peak=float(np.max(np.abs(a))) if a.size else 0.0)
            print(f"{key} ({(w - Z) / 256:+.3f} st): first mismatching block {first}, finite {res[key]['finite']}, peak {res[key]['peak']:.5f}", flush=True)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fascia_audition as FA  # noqa: E402
for pname in ("03_vibraphone", "23_bowed_string_resin", "01_tubular_bell", "30_water_glass"):
    for note, w in CELLS:
        panel = dict(FA.PATCHES[pname][0]); panel["TUNE_W"] = w
        a, b, first = FB.compare_voice(panel, [(0.0, float(note), 0.9)], 10)
        key = f"fascia {pname} note {note} word {w:#06x}"
        res[key] = dict(first_mismatch=first, finite=bool(np.all(np.isfinite(a))), peak=float(np.max(np.abs(a))))
        print(f"{key} ({(w - Z) / 256:+.3f} st): first mismatching block {first}, finite {res[key]['finite']}, peak {res[key]['peak']:.5f}", flush=True)
bad = {k: v for k, v in res.items() if v["first_mismatch"] is not None or not v["finite"]}
print(f"cells {len(res)}, with a mismatch or a non-finite sample: {len(bad)}", *bad.items(), sep="\n")
if "--json" in sys.argv:
    pathlib.Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(res, indent=1))
