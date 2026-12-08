import sys
RC = sys.argv[1]
sys.path.insert(0, RC + "/src")
import numpy as np
from dnfw.junction import bench as DB, live as LV
from dnfw.fascia import bench as FB
JN_PANEL = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)
def panel(ty, **kw):
    """the runner's JN_PANEL on a type: the names that type has (the others are reported)"""
    ok = {}
    for nm, v in kw.items():
        try:
            LV.knobs(ty, **{nm: v}); ok[nm] = v
        except ValueError:
            print(f"  ({ty} has no {nm})")
    return [int(x) for x in LV.knobs(ty, **ok)]


def run(ty, kn, blocks=12, check=True):
    d = DB.Dsp(); v = LV.Voice(); words = DB.knobs_words(kn); seen = DB.knobs_seen(words)
    steps, same = [], True
    for b in range(blocks):
        fr = DB.Frame(); fr.dd(0, words, 60.0, b == 1)
        o = d.block(fr, [0])[0]; steps.append(d.steps)
        if check:
            w = v.block(seen, b == 1, FB.note_seen(60.0), LV.F(1.0)) if hasattr(FB, "note_seen") else None
            if w is not None and not np.array_equal(np.asarray(w, np.float32).view(np.uint32), o.view(np.uint32)): same = False
    return steps, same
for half in (False, True):
    LV.HALF = half
    for ty in ("HAT", "CYMBAL", "KICK"):
        for name, kn in (("default(ECO)", [int(x) for x in LV.knobs(ty)]), ("NORM", [int(x) for x in LV.knobs(ty, QUAL=0)]),
                         ("heavy", panel(ty, **JN_PANEL)), ("heavy+O4 120", panel(ty, **JN_PANEL, O4=120))):
            try:
                s, same = run(ty, kn)
                print(f"HALF={half} {ty:6s} {name:13s} idle {s[0]:6d} strike {s[1]:6d} ring {s[3]:6d} {s[8]:6d}  dsp==live {same}", flush=True)
            except Exception as e:
                print("ERR", half, ty, name, repr(e)[:300], flush=True)
