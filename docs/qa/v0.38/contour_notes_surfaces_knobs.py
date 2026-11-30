import sys, numpy as np, json
sys.path.insert(0, 'src')   # run from the tree's root
from dnfw.contour import live as LV
FS=48000
def render(note, sec=0.4, **kw):
    k=dict(LV.DEFAULTS); k.update(kw)
    v=LV.Voice(); out=[]
    nb=int(sec*FS/32)
    for b in range(nb):
        out.append(v.block(k, note, trig=(b==0)))
    return np.concatenate(out)
def db(x): return 20*np.log10(max(float(x),1e-9))
def pitch(x, f0):
    # fundamental by FFT peak near harmonics; return strongest partial freq and cents of nearest-to-f0 peak
    w=x[len(x)//4:]*np.hanning(len(x)-len(x)//4)
    S=np.abs(np.fft.rfft(w, 1<<18)); fr=np.fft.rfftfreq(1<<18, 1/FS)
    lo,hi=np.searchsorted(fr,f0*0.7),np.searchsorted(fr,f0*1.4)
    i=lo+np.argmax(S[lo:hi]); 
    return fr[i], 1200*np.log2(fr[i]/f0), db(S[i]/S.max())
def stats(x, f0=None):
    t=x[len(x)//3:]
    r=dict(rms=round(db(np.sqrt(np.mean(t**2))),1), peak=round(float(np.max(np.abs(x))),3), first=round(float(x[0]),3), nan=bool(np.isnan(x).any()))
    if f0:
        f,c,rel=pitch(x,f0); r.update(cents=round(float(c),1), fund_rel=round(float(rel),1))
    return r
def hz(n): return 440*2**((n-69)/12)
mode=sys.argv[1]
if mode=='notes':
    for n in (12,24,36,48,60,72,84,96,108):
        print('note',n, stats(render(n, 0.5 if n>30 else 1.0), hz(n)))
if mode=='surf':
    for s in range(8):
        for n in (48,72):
            print(LV.SURFACES[s], n, stats(render(n, SURF=s*16+8), hz(n)))
if mode=='knobs':
    for c in LV.CONTROLS:
        if c=='SURF': continue
        for val in (0,127):
            print(c, val, stats(render(48, **{c:val}), hz(48)))
