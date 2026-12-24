import sys, json, itertools, numpy as np
from multiprocessing import Pool
sys.path.insert(0, 'src')
from dnfw.fascia2 import model as M
def cell(a):
    matl, ex, note, fd, vel, seed, dec, gate, secs = a
    v=M.Voice({"EXCT":M.EXCITERS.index(ex),"BODY":M.BODIES.index("MODAL"),"MATL":matl,"DEC":dec,"FDBK":fd},note,vel,seed=seed)
    y=v.render(secs,gate=gate)
    w=y[-9600:]
    rms=float(np.sqrt(np.mean(w*w)))
    sp=np.abs(np.fft.rfft(w*np.hanning(len(w))))
    f=float(np.argmax(sp)*48000/len(w))
    return list(a)+[rms,f,float(np.abs(y[:4800]).max())]
if __name__=="__main__":
    notes=[int(x) for x in sys.argv[2].split(",")]; fds=range(*[int(x) for x in sys.argv[3].split(",")])
    vels=[float(x) for x in sys.argv[4].split(",")]; dec=int(sys.argv[5]); gate=float(sys.argv[6]); secs=float(sys.argv[7])
    cells=list(itertools.product(range(5),("MALLET","HAMMER","PLUCK"),notes,fds,vels,range(1,5),[dec],[gate],[secs]))
    with Pool(2) as p: r=p.map(cell,cells,chunksize=8)
    json.dump(r,open(sys.argv[1],"w"))
