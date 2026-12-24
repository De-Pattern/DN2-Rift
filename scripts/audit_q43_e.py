import sys, json, itertools, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/dn2/rift/src')
from dnfw.fascia2 import model as M
def cell(a):
    matl, dec, fd, vary, seed = a
    v=M.Voice({"EXCT":0,"BODY":M.BODIES.index("MODAL"),"MATL":matl,"DEC":dec,"FDBK":fd,"VARY":vary},60,0.8,seed=seed)
    y=v.render(3.0,gate=10); r=lambda w: float(np.sqrt(np.mean(w*w)))
    return list(a)+[r(y[-4800:])]
if __name__=="__main__":
    cells=list(itertools.product((0,),(32,),(10,12,14,16,18),(0,64,127),range(1,9)))+list(itertools.product((0,),(0,),(26,28,30,32,34),(64,127),range(1,9)))+list(itertools.product((3,),(32,),(2,3,4,5,6),(64,127),range(1,9)))
    with Pool(2) as p: r=p.map(cell,cells,chunksize=2)
    json.dump(r,open("/home/claude/q43_e.json","w"))
    import collections
    g=collections.defaultdict(list)
    for matl,dec,fd,vary,seed,a in r: g[(matl,dec,vary,fd)].append(a)
    for k in sorted(g):
        print(k, " ".join(f"{20*np.log10(max(a,1e-9)):.0f}" for a in g[k]))
