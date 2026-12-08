import sys, random
RC = sys.argv[1]; ty = sys.argv[2]; N = int(sys.argv[3])
sys.path.insert(0, RC + "/src")
from dnfw.junction import bench as DB, live as LV, program as JP
JN = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)
def run(kn, trigs=(1,), blocks=3, note=60.0):
    d = DB.Dsp(); words = DB.knobs_words(kn); st = []
    for b in range(blocks):
        fr = DB.Frame(); fr.dd(0, words, note, b in trigs)
        d.block(fr, [0]); st.append(d.steps)
    return st
def kn_of(**kw):
    ok = {}
    for nm, v in kw.items():
        try: LV.knobs(ty, **{nm: v}); ok[nm] = v
        except ValueError: pass
    return [int(x) for x in LV.knobs(ty, **ok)]
hn = run(kn_of(**JN))[1]
he = run(kn_of(**dict(JN, QUAL=95)))[1]
dn = run(kn_of(QUAL=0))[1]; de = run(kn_of())[1]
lay = JP.LAYER_EXPECT.get(ty)
ln = le = None
if lay:
    ln = run(kn_of(**dict(JN, **{lay[0]: 127})))[1]; le = run(kn_of(**dict(JN, QUAL=95, **{lay[0]: 127})))[1]
rng = random.Random(54); worst = 0; worstl = 0
for i in range(N):
    kn = [rng.randrange(128) for _ in range(32)]; kn[0] = kn_of()[0]; kn[30] = 95
    lk = lay and kn[LV.KNOBS.index(lay[0])] > lay[1]
    s = run(kn, blocks=2)[1]
    if lk: worstl = max(worstl, s)
    else: worst = max(worst, s)
print(f"{ty:6s} EXPECT {JP.EXPECT[ty]:7d} heavy NORM {hn} ECO {he} ({he/hn:.3f}) default NORM {dn} ECO {de} ({de/hn:.3f} of heavy NORM) random ECO worst {worst} ({worst/hn:.3f})"
      + (f" | layer EXPECT {lay[2]} heavy NORM {ln} ECO {le} ({le/ln:.3f}) random ECO worst {worstl} ({worstl/ln:.3f})" if lay else ""), flush=True)
