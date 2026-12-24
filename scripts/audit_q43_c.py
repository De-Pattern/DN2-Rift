import sys, json, itertools, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/dn2/rift/src')
from dnfw.fascia2 import model as M
def cell(a):
    body, matl, note, fd, dec = a
    v=M.Voice({"EXCT":0,"BODY":M.BODIES.index(body),"MATL":matl,"DEC":dec,"FDBK":fd},note,0.8,seed=1)
    y=v.render(1.5,gate=10); w=y[-4800:]
    return list(a)+[float(np.sqrt(np.mean(w*w)))]
if __name__=="__main__":
    cells=list(itertools.product(["MODAL"],range(5),(36,48,60,72,84),range(4,64,3),(0,64,127)))
    cells+=list(itertools.product(["BAR","STRING","TUBE","COUPLED"],[0],(36,60,84),range(4,64,3),(0,64,127)))
    with Pool(2) as p: r=p.map(cell,cells,chunksize=4)
    json.dump(r,open("/home/claude/q43_c.json","w"))
    import collections
    g=collections.defaultdict(dict)
    for body,matl,note,fd,dec,rms in r: g[(body,matl,dec,note)][fd]=rms
    for k in sorted(g):
        thr=[fd for fd in sorted(g[k]) if g[k][fd]>1e-3]
        print(k, "first FDBK that holds:", thr[0] if thr else "none to 61", "level at 61: %.3f"%g[k][61])
