import sys, random
RC = sys.argv[1]; ty = sys.argv[2]; N = int(sys.argv[3])
sys.path.insert(0, RC + "/src")
import numpy as np
from dnfw.junction import bench as DB, live as LV
JN = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)
def run(kn, trigs=(1,), blocks=3, note=60.0):
    d = DB.Dsp(); words = DB.knobs_words(kn); st = []
    for b in range(blocks):
        fr = DB.Frame(); fr.dd(0, words, note, b in trigs)
        d.block(fr, [0]); st.append(d.steps)
    return st
heavy = [int(x) for x in LV.knobs(ty, **JN)]
h = run(heavy)[1]
print(ty, "heavy strike", h, flush=True)
r = run(heavy, trigs=(1, 2, 3, 6), blocks=8); print(ty, "heavy retrig rows", r, flush=True)
for note in (36.0, 84.0, 108.0):
    print(ty, "heavy note", note, run(heavy, note=note)[1], flush=True)
rng = random.Random(53); worst = (0, None); over = 0
for i in range(N):
    kn = [rng.randrange(128) for _ in range(32)]; kn[0] = heavy[0]; kn[30] = 0
    try:
        r = run(kn, trigs=(1, 2), blocks=3); s = max(r[1], r[2])
    except Exception as e:
        print("ERR", repr(e)[:200]); continue
    if s > h: over += 1
    if s > worst[0]: worst = (s, kn)
print(ty, "random", N, "worst strike", worst[0], "ratio %.3f" % (worst[0] / h), "over heavy:", over, worst[1], flush=True)
