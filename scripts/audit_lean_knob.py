"""LEAN: is a knob moved in a held note heard? model only (dnfw.fascia.live). For each knob: the same note twice,
once with the knob stepped at block 100, once without; the level of the difference after the step, LEAN off and on."""
import sys, numpy as np
sys.path.insert(0, 'src'); sys.path.insert(0, 'scripts')
from dnfw.fascia import live as L
from dnfw.fascia import machines as MC
import fascia_audition as FA
def run(p, p2, lean, nb=400, at=100):
    L.LEAN = lean
    v = L.Voice(seed=1); v.note_on(60, 1.0, None)
    out = np.zeros(nb*32, np.float32)
    for i in range(nb):
        out[i*32:(i+1)*32] = v.block(p if i < at else p2)
    return out
name = sys.argv[1] if len(sys.argv) > 1 else '03_vibraphone'
pp = FA.PATCHES[name][0]
base = {**MC.DEFAULTS, **L.expand(pp)} if hasattr(L,'expand') else {**MC.DEFAULTS, **pp}
db = lambda x: 10*np.log10(max(float(np.mean(x**2)), 1e-30))
for knob, val in (("POS", 100), ("TILT", 110), ("MATL", 30), ("DAMP", 90), ("GEOM", 70), ("TUNE", 66), ("COUP", 0), ("LPG", 100)):
    row = []
    for lean in (False, True):
        try:
            p2 = dict(base); p2[knob] = val
            a = run(base, base, lean); b = run(base, p2, lean)
            seg = slice(110*32, 400*32)
            row.append(f"{'LEAN' if lean else 'today'}: note {db(a[seg]):6.1f} dB, moved - unmoved {db((b-a)[seg]):6.1f} dB")
        except Exception as e:
            row.append(f"error {type(e).__name__}: {e}")
    print(f"{name} {knob:5s} {base.get(knob,'?')}->{val}: " + " | ".join(row), flush=True)
