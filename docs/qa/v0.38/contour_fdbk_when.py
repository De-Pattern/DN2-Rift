import sys, numpy as np
sys.path.insert(0,'src')
exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'contour_tune_fdbk.py')).read().split("# TUNE's reachable")[0])
def when(x, thr=-40):
    # first 20 ms window after which every later 20 ms window's rms is under thr dB
    w=960; r=[db(np.sqrt(np.mean(x[i:i+w]**2))) for i in range(0,len(x)-w,w)]
    last=max([i for i,v in enumerate(r) if v>thr], default=-1)
    return None if last==len(r)-1 else round((last+1)*w/FS*1000)
cases=[(36,dict(FDBK=32)),(48,dict(FDBK=64)),(48,dict(FDBK=127)),(60,dict(FDBK=127)),
       (48,dict(FDBK=64,RATIO=48)),(48,dict(FDBK=64,RATIO=80)),(48,dict(FDBK=64,DRFT=40)),
       (48,dict(FDBK=64,SURF=24)),(48,dict(FDBK=64,SURF=56)),(48,dict(FDBK=64,SURF=72)),(48,dict(FDBK=64,SURF=88)),(48,dict(FDBK=64,SURF=104)),(48,dict(FDBK=64,SURF=120)),(48,dict(FDBK=64,SURF=40))]
for note,kw in cases:
    x,v=render(note, 1.0, **kw); t=x[len(x)*2//3:]
    print(note, kw, 'last third', round(db(np.sqrt(np.mean(t**2))),1), 'dB; under -40 dB for good after', when(x), 'ms; peak', round(float(np.abs(x).max()),3))
