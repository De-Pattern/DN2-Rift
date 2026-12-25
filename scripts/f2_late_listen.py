import sys,os; sys.path[:0]=["src",os.path.expanduser("~/dn2/dn2-rift-bench/renders/fascia2/2026-12-24-feedback")]
import numpy as np, wave, math
from multiprocessing import Pool
from dnfw.fascia2 import live as LV, model as M
R=48000
def feat(y,a=1.0,b=2.3):
    s=np.asarray(y,float)[int(a*R):int(b*R)]; W=4096; H=1024; w=np.hanning(W)
    S=np.array([np.abs(np.fft.rfft(s[i:i+W]*w)) for i in range(0,len(s)-W,H)])+1e-9
    n=S/np.linalg.norm(S,axis=1,keepdims=True); flux=float(np.mean(1-(n[4:]*n[:-4]).sum(1)))
    e=np.sqrt(np.mean(s[:len(s)//960*960].reshape(-1,960)**2,1))+1e-9; wob=float(np.std(20*np.log10(e)))
    A=S.mean(0); fr=np.fft.rfftfreq(W,1/R); L=20*np.log10(A/A.max()); pk=[i for i in range(2,len(L)-1) if L[i]>L[i-1] and L[i]>=L[i+1] and L[i]>-36]
    top=sorted(sorted(pk,key=lambda i:-L[i])[:7]); return dict(rms=round(20*math.log10(float(np.sqrt(np.mean(s**2)))+1e-9)),flux=round(flux,3),wob=round(wob,1),npk=len(pk),top=[(round(fr[i]),round(L[i])) for i in top])
def g(a):
    b,f,n=a; p=dict(LV.DEFAULTS); p.update(BODY=LV.BODIES.index(b),FDBK=f,DEC=50); np.seterr(all="ignore")
    return a, LV.Voice(p,n,1.0,seed=1).render(3.6,gate=2.4)
if __name__=="__main__":
    w=wave.open(os.path.expanduser("~/dn2/dn2-rift-bench/renders/fascia2/2026-12-24-feedback/5 FASCIA 2 old-style MODAL.wav")); d=np.frombuffer(w.readframes(1<<30),"<i2")/32768
    n=int(3.85*R); print("approved", w.getframerate(), len(d)/R, feat(d[2*n:3*n]))
    J=[("MODAL",f,45) for f in (14,50,110)]+[("MODAL",110,n) for n in (33,57,69)]+[("BAR",110,45),("BAR",50,45),("STRING",60,45),("TUBE",60,45),("TINE",60,45),("COUPLED",110,45)]
    with Pool(2) as P:
        for a,y in P.imap(g,J): print(a,"peak",round(float(np.abs(y).max()),2),feat(y),"tail",round(20*math.log10(float(np.sqrt(np.mean(y[int(3.3*R):int(3.5*R)].astype(float)**2)))+1e-9)),flush=True); np.save(f"out/fb_{a[0]}_{a[1]}_{a[2]}.npy",y)
