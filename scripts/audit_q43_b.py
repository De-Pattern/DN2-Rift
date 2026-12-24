import sys, json, itertools, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/dn2/rift/src')
from dnfw.fascia2 import model as M
def cell(a):
    matl, ex, note, fd, vel, seed, dec = a
    v=M.Voice({"EXCT":M.EXCITERS.index(ex),"BODY":M.BODIES.index("MODAL"),"MATL":matl,"DEC":dec,"FDBK":fd},note,vel,seed=seed)
    y=v.render(1.5,gate=10)
    e=np.sqrt(np.mean(y[:71520].reshape(-1,480)**2,axis=1))   # 10 ms frames
    fin=float(e[-10:].mean())
    on=None
    if fin>1e-4:
        idx=np.where(e[3:]>=0.5*fin)[0]
        # first frame from which it stays over half the final level
        below=np.where(e<0.5*fin)[0]
        on=int(below[-1]+1)*10 if len(below) else 0
    return list(a)+[fin,on,float(e[:3].max()),float(e.min())]
if __name__=="__main__":
    cells=[]
    for matl,thr in ((0,29),(3,15),(2,21)):
        cells+=list(itertools.product([matl],("MALLET","PLUCK"),[60],range(thr,thr+12,1),(0.3,0.65,1.0),range(1,5),[0]))
    with Pool(2) as p: r=p.map(cell,cells,chunksize=4)
    json.dump(r,open(sys.argv[1],"w"))
    import collections
    g=collections.defaultdict(list)
    for matl,ex,note,fd,vel,seed,dec,fin,on,pk,mn in r: g[(matl,ex,fd)].append((vel,seed,fin,on,mn))
    for k in sorted(g):
        v=g[k]; ons=[x[3] for x in v]
        print(k, "final %.4f"%max(x[2] for x in v), "onset ms by vel:", {vel:[x[3] for x in v if x[0]==vel] for vel in (0.3,0.65,1.0)}, "min %.1e"%min(x[4] for x in v))
