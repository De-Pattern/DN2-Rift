import numpy as np, random
from dnfw.junction import bench as B, live as L
from dnfw.fascia import bench as FB
F=np.float32
def two(kn_of, ev, blocks, slots=(0,1)):
    d=B.Dsp(); vs={s:L.Voice(s) for s in slots}; first=None
    for k in range(blocks):
        f=B.Frame()
        for s in slots:
            w=B.knobs_words(kn_of(s,k)); f.dd(s,w,ev.get((s,k),60.0),(s,k) in ev,127)
        got=d.block(f,list(slots))
        for s in slots:
            w=B.knobs_words(kn_of(s,k))
            want=vs[s].block(B.knobs_seen(w),(s,k) in ev,FB.note_seen(ev.get((s,k),60.0)),F(F(127)*L.INV127))
            if first is None and not np.array_equal(got[s].view(np.uint32),want.view(np.uint32)): first=(s,k)
    return first
hat=B.panel_knobs("HAT"); hat2=B.panel_knobs("HAT",METL=127,WOSH=10,DISS=127,OPEN=127); kick=B.panel_knobs("KICK")
print("two HATs at once:", two(lambda s,k: hat if s==0 else hat2, {(0,1):60.0,(1,1):67.0,(0,9):60.0,(1,14):50.0}, 30))
print("HAT beside KICK:", two(lambda s,k: hat if s==0 else kick, {(0,1):60.0,(1,1):36.0,(1,8):36.0,(0,12):60.0}, 30))
print("slots 3 and 15:", two(lambda s,k: hat if s==3 else hat2, {(3,1):60.0,(15,2):67.0}, 20, (3,15)))
a,b,first=B.compare(lambda k: hat if k<30 else kick, {1:60.0,31:60.0,45:60.0}, 60); print("HAT then KICK on one slot:", first)
a,b,first=B.compare(lambda k: hat if k<10 else kick, {1:60.0,31:60.0}, 50); print("TYPE turned to KICK while the hat sounds:", first)
a,b,first=B.compare(lambda k: kick if k<30 else hat, {1:60.0,31:60.0}, 60); print("KICK then HAT:", first)
for nm,kw,note in (("TUNE 127 note 96",dict(TUNE=127),96.0),("TUNE 127 note 60",dict(TUNE=127),60.0),("TUNE 0 note 24",dict(TUNE=0),24.0),
                   ("METL WOSH 127",dict(METL=127,WOSH=127),60.0),("METL WOSH 0",dict(METL=0,WOSH=0),60.0),
                   ("DISS 0",dict(DISS=0),60.0),("DISS 63",dict(DISS=63),60.0),("DISS 127",dict(DISS=127),60.0),
                   ("OPEN 127 DEC 127",dict(OPEN=127,DEC=127),60.0),("OPEN 0 DEC 0",dict(OPEN=0,DEC=0),60.0)):
    kn=B.panel_knobs("HAT",**kw)
    a,b,first=B.compare(lambda k: kn, {1:note, 20:note}, 40)
    print(f"{nm:22s} first mismatch {first}  peak {np.abs(b).max():.3f}  rms {np.sqrt(np.mean(b**2)):.4f} finite {np.isfinite(b).all()}")
