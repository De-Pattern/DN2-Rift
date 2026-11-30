import sys, numpy as np
sys.path.insert(0,'src'); 
from dnfw.contour import live as LV
FS=48000
def render(note, sec=0.5, **kw):
    k=dict(LV.DEFAULTS); k.update(kw)
    v=LV.Voice(); out=[]
    for b in range(int(sec*FS/32)):
        out.append(v.block(k, note, trig=(b==0)))
    return np.concatenate(out), v
def db(x): return 20*np.log10(max(float(x),1e-9))
# TUNE's reachable pitches
ks=[int(v*127/120+0.502) for v in range(121)]
semis=[(k-64)*0.375 for k in ks]
print('knob values never reached:', sorted(set(range(128))-set(ks)))
steps=[round(b-a,3) for a,b in zip(semis,semis[1:])]
print('step sizes:', {s:steps.count(s) for s in set(steps)})
for want in (-24,-12,-7,-5,-1,1,2,3,4,5,7,12,19,24):
    best=min(range(121), key=lambda v: abs(semis[v]-want))
    print('want',want,'record',best,'shown',best-60,'gets',semis[best],'cents off',round((semis[best]-want)*100,1))
print('top', semis[120], 'bottom', semis[0])
for note in (36,48,59,60,72):
    row=[]
    for fd in (1,2,3,4,6,8,12,16,24,32,48,64,80,96,112,127):
        x,v=render(note, FDBK=fd)
        t=x[len(x)*2//3:]
        row.append((fd, round(db(np.sqrt(np.mean(t**2))),0), int(v.rs)))
    print('note',note, row)
