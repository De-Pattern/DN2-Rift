import sys
sys.path.insert(0, sys.argv[1] + "/src")
import numpy as np
from dnfw.junction import bench as DB, live as LV
from dnfw.fascia import bench as FB
def lvl(ty, half, **kw):
    LV.HALF = half
    x = np.asarray(LV.render(ty, secs=0.25, **kw), float); return 10*np.log10(np.mean(x*x)), float(np.abs(x).max())
for ty, kw in (("CYMBAL", dict(PNCH=100)), ("CYMBAL", dict(PNCH=118)), ("CYMBAL", dict(PNCH=65)), ("CYMBAL", {}), ("HAT", {}), ("HAT", dict(PNCH=10))):
    a, b = lvl(ty, False, **kw), lvl(ty, True, **kw)
    print(ty, kw, "ilen", LV.Hit(LV.knobs(ty, **kw), 60.0, 1.0).ilen, "level full %.2f half %.2f (%+.2f dB) peak %.3f -> %.3f" % (a[0], b[0], b[0]-a[0], a[1], b[1]), flush=True)
LV.HALF = True
for ty, kw in (("CYMBAL", dict(PNCH=100)), ("CYMBAL", dict(PNCH=65)), ("CYMBAL", {}), ("HAT", {}), ("HAT", dict(QUAL=0, PNCH=10)), ("KICK", {}), ("SNARE", {}), ("CLAP", {}), ("TOM", {})):
    kn = [int(x) for x in LV.knobs(ty, **kw)]; d = DB.Dsp(); v = LV.Voice(); words = DB.knobs_words(kn); seen = DB.knobs_seen(words); same = True; st = []
    for b in range(24):
        tr = b in (1, 14); fr = DB.Frame(); fr.dd(0, words, 60.0, tr); o = d.block(fr, [0])[0]; st.append(d.steps)
        w = np.asarray(v.block(seen, tr, FB.note_seen(60.0), LV.F(1.0)), np.float32)
        same &= np.array_equal(w.view(np.uint32), o.view(np.uint32))
    print(ty, kw, "run mode == live, 24 blocks, two strikes:", bool(same), "strike steps", st[1], flush=True)
