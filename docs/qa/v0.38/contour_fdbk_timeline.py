import sys, numpy as np
sys.path.insert(0,'src')
exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'contour_tune_fdbk.py')).read().split("# TUNE's reachable")[0])
for note,kw in [(48,dict(FDBK=64)),(60,dict(FDBK=127)),(36,dict(FDBK=32)),(48,dict(FDBK=127)),(48,dict(FDBK=32)),(72,dict(FDBK=127))]:
    x,v=render(note, 2.0, **kw); w=4800
    r=[int(round(db(np.sqrt(np.mean(x[i:i+w]**2))))) for i in range(0,len(x)-w+1,w)]
    quiet=sum(1 for a in r if a<-40)
    print(note, kw, 'rms dB each 100 ms:', r, '| windows under -40 dB:', quiet, 'of', len(r))
