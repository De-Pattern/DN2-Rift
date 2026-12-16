"""LEAN against today's model: one voice per patch and note, its SNR and log-spectral distance"""
import sys, numpy as np, importlib
sys.path.insert(0, '' + __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'src') + ''); sys.path.insert(0, '' + __import__('os').path.dirname(__file__) + '')
from dnfw.fascia import live as L
import fascia_audition as FA
from dnfw.fascia import machines as MC
def run(p, note, sec, lean, R=4):
    L.LEAN, L.LEAN_R = lean, R
    v = L.Voice(seed=1); v.note_on(note, 1.0, None)
    nb = int(sec*L.RATE)//32; out=np.zeros(nb*32,np.float32)
    for i in range(nb):
        out[i*32:(i+1)*32]=v.block(p)
        if v.idle: break
    return out
def lsd(a, b):
    n=2048; h=np.hanning(n); d=[]
    for s in range(0,len(a)-n,n//2):
        A=np.abs(np.fft.rfft(a[s:s+n]*h)); B=np.abs(np.fft.rfft(b[s:s+n]*h))
        if A.max()<1e-2: continue
        m=A>A.max()*1e-3
        d.append(np.sqrt(np.mean((20*np.log10((A[m]+1e-9)/(B[m]+1e-9)))**2)))
    return np.mean(d) if d else 0.0
def snr(a,b): return 10*np.log10(np.sum(a**2)/max(np.sum((a-b)**2),1e-30))
R=int(sys.argv[1]) if len(sys.argv)>1 else 4
names=sys.argv[2:] or None
pats={'default':dict(MC.DEFAULTS)}
for k,(pp,*_) in FA.PATCHES.items(): pats[k]={**MC.DEFAULTS, **L.expand(pp)} if hasattr(L,'expand') else pp
for k,p in pats.items():
    if names and k not in names: continue
    for note in (48,72):
        a=run(p,note,2.0,False); b=run(p,note,2.0,True,R)
        print(f"{k:22s} {note}  snr {snr(a,b):6.1f} dB  lsd {lsd(a,b):5.2f} dB", flush=True)
