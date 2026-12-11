"""Audit (F19): how long a FASCIA voice goes on running after it has stopped being heard (the model, live.Voice).
For each audition patch: one note (55, velocity 0.9), released at 10 ms. Per block the peak; the block the voice
ends (IDLE, 1e-5 = -100 dB); the last block within 60 dB of the note's own peak."""
import sys, json, math, pathlib
REPO = pathlib.Path(sys.argv[1]); OUT = sys.argv[2] if len(sys.argv) > 2 else ""
sys.path.insert(0, str(REPO / "scripts")); sys.path.insert(0, str(REPO / "src"))
import numpy as np
from dnfw.fascia import live as LV, bench as FB
import fascia_audition as FA
MAXB = 1500 * 8
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
rows = {}
for name in sorted(FA.PATCHES):
    if ONLY and name not in ONLY: continue
    panel = FA.PATCHES[name][0]
    v = LV.Voice(seed=1)
    ctl = FB.panel_seen(panel)
    v.note_on(FB.note_seen(55.0), FB.vel_seen(0.9))
    pk, end = [], None
    for b in range(MAXB):
        if b == 15:
            v.note_off()
        y = v.block(ctl)
        pk.append(float(np.max(np.abs(y))))
        if b > 2 and not v.on:
            end = b
            break
    top = max(pk)
    last60 = max((b for b, p in enumerate(pk) if p >= top * 1e-3), default=0)
    rows[name] = {"peak": round(top, 4), "ended block": end, "ended s": None if end is None else round(end / 1500, 2),
                  "last block within 60 dB of its peak": last60, "s": round(last60 / 1500, 2),
                  "share of its life under -60 dB": None if not end else round(1 - last60 / end, 2)}
    print(name, rows[name], flush=True)
if OUT: pathlib.Path(OUT).write_text(json.dumps(rows, indent=1))
