import numpy as np, sys
from dnfw.junction import live as L
for nm,kw in (("default",{}),("OPEN 127",dict(OPEN=127)),("OPEN 127 DEC 127",dict(OPEN=127,DEC=127))):
    kn=L.knobs("HAT",**kw); v=L.Voice(); b=0
    v.block(kn,trig=True,note=60.0,vel=1.0)
    while v.on and b<7000:
        v.block(kn,trig=False,note=60.0,vel=1.0); b+=1
    print(nm, "rests after %.2f s"%(b*L.SUB/float(L.FS)), flush=True)
