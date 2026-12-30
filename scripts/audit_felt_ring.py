"""The Stability Auditor (2026-12-30, report 93): FELT (dnfw.felt.program.run, the DSP program) after a burst: does anything ring on in silence?
88 cases (stock G 0.05 to 0.999, RESO 90 to 127, a burst at a full voice and at 0.0005, then 0.27 s of silence).
    python3 scripts/audit_felt_ring.py OUT.json    (from the tree, CPython)"""
import sys, math, struct, json
sys.path.insert(0,'src')
import numpy as np
from multiprocessing import Pool
from dnfw.felt import program as P
from dnfw.perc.dsl import Mem, bits
S, BUF, AT = 0x100000, 0x110000, 0x120000
def blk(mem, xs, G, k):
    mem.put(S+4*P.G_W, bits(G)); mem.put(S+4*P.K_W, bits(k))
    for i,x in enumerate(xs): mem.put(BUF+4*i, bits(float(x)))
    P.run(mem,S,BUF,AT)
    return [struct.unpack("<f", struct.pack("<I", mem.get(BUF+4*i)))[0] for i in range(32)]
def case(a):
    G, reso, amp = a
    k = 3.4453 * (reso/127)**2
    mem=Mem(); rng=np.random.default_rng(3); y=[]
    for b in range(20): y+=blk(mem, rng.uniform(-amp,amp,32), G, k)
    burst=max(abs(v) for v in y)
    y=[]
    for b in range(400): y+=blk(mem, [0.0]*32, G, k)
    y=np.array(y); tail=y[-3200:]
    pk=float(abs(tail).max()); f=0.0
    if pk>0:
        sp=abs(np.fft.rfft(tail*np.hanning(len(tail)))); f=float(np.argmax(sp)*48000/len(tail))
    # time to fall 60 dB below burst
    env=abs(y); idx=np.nonzero(env>burst*1e-3)[0]
    t60=float((idx[-1]+1)/48000) if len(idx) else 0.0
    return dict(G=G,reso=reso,amp=amp,burst=burst,tail_peak=pk,tail_hz=f,t60=t60)
if __name__=="__main__":
    Gs=[0.05,0.2,0.4,0.6,0.7,0.8,0.86,0.9,0.95,0.99,0.999]
    cases=[(G,r,a) for G in Gs for r in (90,110,120,127) for a in (0.099,0.0005)]
    with Pool(4) as p: res=p.map(case,cases)
    json.dump(res,open(sys.argv[1],'w'),indent=0)
    for r in res: print("G %.3f RESO %3d amp %.4f burst %.4f tail %.3e at %6.0f Hz t60 %.3f s"%(r['G'],r['reso'],r['amp'],r['burst'],r['tail_peak'],r['tail_hz'],r['t60']))
