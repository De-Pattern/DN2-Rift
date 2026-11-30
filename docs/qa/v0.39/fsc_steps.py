"""REVIEW-v0.39: (1) the DSL program's steps for one FASCIA voice's block (the model's steps, not the unit's
instructions), init patch and the heaviest audition patch by state; (2) a loop that holds itself under SAT:
XMOD TRADE, FDBK 64, COUP 127, C4, note-off at 1 s: its level and state at 1.5 s.
usage: PYTHONPATH=<tree>/src python fsc_steps.py"""
import sys, numpy as np
from dnfw.fascia import live as LV, bench as B, machines as FM
D = dict(FM.DEFAULTS)
for name, p in (("init", D), ("BEND=127 (runs away)", {**D, "BEND": 127})):
    dsp = B.Dsp(); st = []
    for k in range(12):
        f = B.Frame(); f.slot(0, B.panel_words(p), 1.0, 60.0, k == 1)
        dsp.block(f, [0]); st.append(dsp.steps)
    print("steps a block,", name, st)
if "--trade" in sys.argv:
    p = {**D, "XMOD": FM.CHOICES["XMOD"].index("TRADE"), "FDBK": 64, "COUP": 127}
    v = LV.Voice(seed=1); v.note_on(B.note_seen(60), B.vel_seen(1.0)); seen = B.panel_seen(p); out = []; sm = []
    for k in range(2250):
        if k == 1500 and hasattr(v, "note_off"): v.note_off()
        out.append(np.asarray(v.block(seen), np.float32))
        sm.append(max(float(np.max(np.abs(v.a.y))), float(np.max(np.abs(v.b.y))) if v.b is not None else 0.0))
    x = np.concatenate(out)
    db = lambda a: round(20 * np.log10(float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) + 1e-30), 1)
    print("TRADE FDBK 64 COUP 127: rms 0-100 ms", db(x[:4800]), "900-1000 ms", db(x[43200:48000]), "1400-1500 ms (0.4 s after the note-off)", db(x[67200:72000]),
          "| largest |y| by 0.25 s:", [round(max(sm[i:i + 375]), 1) for i in range(0, 2250, 375)], "| on", v.on, "sat", getattr(v, "sat", None))
