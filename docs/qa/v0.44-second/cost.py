import random, sys
import numpy as np
from dnfw.junction import bench as B, live as L
JN_PANEL = dict(DEC=127, LAYER=127, DIFF=127, QUAL=0, PULS=127, MORPH=127, JUNC=64, INJ=127, PICK=127, RAIL=127)
def run(kn, blocks=6, note=60.0):
    d = B.Dsp(); st=[]
    for k in range(blocks):
        f = B.Frame(); f.dd(0, B.knobs_words(kn), note, k==0, 127)
        d.block(f,[0]); st.append(d.steps)
    return st
print("defaults HAT", L.knobs("HAT")[:8])
for ty in ("HAT","CYMBAL"):
    print(ty, "default", run(B.panel_knobs(ty)))
    print(ty, "heavy  ", run(B.panel_knobs(ty, **JN_PANEL)))
random.seed(11); worst=(0,None); wr=0
for _ in range(int(sys.argv[1]) if len(sys.argv)>1 else 60):
    kn=[random.randint(0,127) for _ in range(32)]; kn[0]=L.TYPES.index("HAT")*128//6+5
    s=run(kn,3,random.choice([36.0,60.0,84.0]))
    if s[0]>worst[0]: worst=(s[0],kn)
    wr=max(wr,max(s[1:]))
print("HAT random worst strike", worst[0], "worst ringing", wr)
