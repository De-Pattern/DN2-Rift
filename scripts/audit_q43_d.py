import sys, json, itertools, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/dn2/rift/src')
from dnfw.fascia2 import model as M
def cell(a):
    matl, note, fd, dec = a
    v=M.Voice({"EXCT":0,"BODY":M.BODIES.index("MODAL"),"MATL":matl,"DEC":dec,"FDBK":fd},note,0.8,seed=1)
    y=v.render(4.0,gate=10); r=lambda w: float(np.sqrt(np.mean(w*w)))
    return list(a)+[r(y[91200:96000]), r(y[-4800:])]
if __name__=="__main__":
    cells=list(itertools.product(range(5),(60,),(0,1,2,3,4,6,8,12,16,24),(32,64,96)))
    with Pool(2) as p: r=p.map(cell,cells,chunksize=2)
    json.dump(r,open("/home/claude/q43_d.json","w"))
    import collections
    g=collections.defaultdict(dict)
    for matl,note,fd,dec,a,b in r: g[(matl,dec)][fd]=(a,b)
    for k in sorted(g):
        print(k, " ".join(f"F{fd}:{a:.4f}/{b:.4f}" for fd,(a,b) in sorted(g[k].items())))
