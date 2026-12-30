"""The Stability Auditor (2026-12-30, report 93): how far FELT gives way on a sine, a saw and a square at a full voice (0.099) and a quarter of it,
against the same program where nothing gives way (the input x 0.001).
    python3 scripts/audit_felt_levels.py OUT.json    (from the tree, CPython)"""
import sys, json, math, struct
sys.path.insert(0,'src')
import numpy as np
from dnfw.felt import program as P, design as D
from dnfw.perc.dsl import Mem, bits
S, BUF, AT = 0x100000, 0x110000, 0x120000
def model(x,G,k):
    mem=Mem(); y=[]
    for b in range(len(x)//32):
        mem.put(S+4*P.G_W, bits(G)); mem.put(S+4*P.K_W, bits(k))
        for i in range(32): mem.put(BUF+4*i, bits(float(x[32*b+i])))
        P.run(mem,S,BUF,AT)
        y+=[struct.unpack("<f", struct.pack("<I", mem.get(BUF+4*i)))[0] for i in range(32)]
    return np.array(y)
rms=lambda v: float(np.sqrt(np.mean(np.square(v-np.mean(v)))))
db=lambda a,b: 20*math.log10(max(a,1e-12)/max(b,1e-12))
n=32*120; t=np.arange(n)/48000
res=[]
for G,k,lab in ((0.8837,0.0,"wide open, RESO 0"),(0.7653,3.4455,"FREQ 100, RESO 127 (the scene's)"),(0.3279,0.875,"FREQ 80, RESO 64 (the scene's)")):
    print(lab)
    for shape in ("sine","saw","square"):
        row=[]
        for f in (110,440,1760,5000):
            for A in (0.099,0.025):
                ph=(t*f)%1
                x={"sine":np.sin(2*np.pi*ph),"saw":2*ph-1,"square":np.where(ph<0.5,1.0,-1.0)}[shape]*A
                y=model(x,G,k)[n//2:]
                ysm=model(x*1e-3,G,k)[n//2:]/1e-3      # the same filter where nothing gives way
                row.append(f"{f} Hz at {A}: {db(rms(y),rms(ysm)):+5.1f} dB")
                res.append(dict(setting=lab,shape=shape,hz=f,amp=A,db_re_small_signal=db(rms(y),rms(ysm)),out_rms=rms(y),small_rms=rms(ysm),mean=float(np.mean(y))))
        print("  ",shape,"| "+" | ".join(row))
json.dump(res,open(sys.argv[1],'w'),indent=0)
