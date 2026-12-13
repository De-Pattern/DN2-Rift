"""Audit, the model only (2026-12-13, the sixteenth report): contour.live's rescue on the owner's patch (EDGE, WARP 104,
FOLD 22, FM 17, GRIT 27, RATIO 1, FDBK 3 to 6; the runner's own scene's knobs, sharc_waverider_m5.py's `ko`), three
rules: v0.56's (RESCUE_RANGE off), 512 samples (RESCUE_RANGE, RESCUE_PERIOD off: b6f663c), the tip's (both on).

    PYTHONPATH=src python3 scripts/audit_rescue_owner.py [--blocks 600] [--json OUT.json]

Per note and FDBK: the block each rule rescues at (None: never), and the output's peak to peak over the first 20 ms,
20 to 100 ms and 100 ms to the end. Reads the tree, changes nothing on disk.
"""
import json, sys, pathlib
import numpy as np
sys.path.insert(0, "src")
from dnfw.contour import live as L, bench as B
args = sys.argv[1:]
NB = int(args[args.index("--blocks") + 1]) if "--blocks" in args else 600
OUT = args[args.index("--json") + 1] if "--json" in args else ""
RULES = (("v0.56", False, False), ("512", True, False), ("tip", True, True))
rows = []
for note in (60.0, 48.0, 36.0, 24.0):
    for fdbk in (2, 3, 4, 5, 6, 8):
        kw = dict(RATIO=40, SIZX=90, SIZY=90, SURF=80, WARP=104, FOLD=22, FM=17, FDBK=fdbk, GRIT=27)
        k = B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(**kw))))
        r = dict(note=note, FDBK=fdbk)
        for name, rr, rp in RULES:
            L.RESCUE_RANGE, L.RESCUE_PERIOD = rr, rp
            v = L.Voice(); out = []; at = None
            for b in range(NB):
                out.append(v.block(k, note, trig=(b == 0)))
                if at is None and v.rs:
                    at = b
            o = np.concatenate(out)
            a, c = 960, 4800
            r[name] = dict(rescue=at, pp=[round(float(np.ptp(x)), 5) for x in (o[:a], o[a:c], o[c:])])
        rows.append(r)
        print(f"note {note:3.0f} FDBK {fdbk}: " + "; ".join(f"{n}: rescue {r[n]['rescue']}, p-p {r[n]['pp']}" for n, _, _ in RULES), flush=True)
if OUT:
    pathlib.Path(OUT).write_text(json.dumps(rows, indent=1))
