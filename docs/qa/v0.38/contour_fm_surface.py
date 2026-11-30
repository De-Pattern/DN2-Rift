import sys, numpy as np
sys.path.insert(0,'src')
exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'contour_tune_fdbk.py')).read().split("# TUNE's reachable")[0])
for s in (3,):
  for note in (36,48,59,60,72):
    row=[]
    for fd in (2,4,8,16,32,64,127):
        x,v=render(note, 1.0, SURF=s*16+8, FDBK=fd); t=x[len(x)*2//3:]
        row.append((fd, int(round(db(np.sqrt(np.mean(t**2))))), int(v.rs), round(float(v.z),3)))
    print(LV.SURFACES[s], 'note', note, '(FDBK, last-third dB, rescued, last z):', row)
# every surface, C3, FDBK 64: the first 500 ms and the last third of 1 s
for s in range(8):
    x,v=render(48, 1.0, SURF=s*16+8, FDBK=64)
    a=x[:24000]; t=x[len(x)*2//3:]
    print(LV.SURFACES[s], 'C3 FDBK 64: first 500 ms', int(round(db(np.sqrt(np.mean(a**2))))), 'dB, last third', int(round(db(np.sqrt(np.mean(t**2))))), 'dB, peak', round(float(np.abs(x).max()),2))
