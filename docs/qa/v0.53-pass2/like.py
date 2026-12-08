import sys, json
RC = sys.argv[1]; ty = sys.argv[2]
sys.path.insert(0, RC + "/src")
import numpy as np
from dnfw.junction import live as LV
FS = float(LV.FS)
def bands(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/FS)
    out = []
    for lo in (187.5, 375, 750, 1500, 3000, 6000, 12000):
        m = (f >= lo) & (f < lo*2); out.append(10*np.log10(X[m].sum() + 1e-30))
    return out
def one(kw, note):
    r = {}
    for half in (False, True):
        LV.HALF = half
        x = np.asarray(LV.render(ty, secs=0.25, note=note, **kw), np.float64)
        r[half] = x
    h = LV.Hit(LV.knobs(ty, **kw), note, 1.0)
    rates = [float(v) for v in h.rate]
    a, b = r[False], r[True]
    la, lb = 10*np.log10(np.mean(a*a)+1e-30), 10*np.log10(np.mean(b*b)+1e-30)
    ba, bb = bands(a), bands(b)
    top = max(ba)
    d = [round(y - x, 1) if x > top - 40 else None for x, y in zip(ba, bb)]
    print(json.dumps(dict(ty=ty, kw=kw, note=note, ilen=h.ilen, E=h.E, rate_max=round(max(rates)), over12k=sum(v > 12000 for v in rates), over24k=sum(v > 24000 for v in rates),
          level_full=round(la,2), level_half=round(lb,2), dlevel=round(lb-la,2), peak_full=round(float(np.max(np.abs(a))),3), peak_half=round(float(np.max(np.abs(b))),3),
          band_full=[round(v - top,1) for v in ba], dband=d)), flush=True)
cases = [({}, 60), ({"QUAL": 0}, 60), ({"TUNE": 76}, 60), ({"TUNE": 88}, 60), ({"TUNE": 100}, 60), ({"TUNE": 127}, 60), ({"TUNE": 40}, 60), ({}, 72), ({}, 84),
         ({"PNCH": 127}, 60), ({"PNCH": 100}, 60), ({"PNCH": 0}, 60), ({"DEC": 127}, 60)]
for kw, note in cases:
    try: one(kw, float(note))
    except Exception as e: print("ERR", kw, note, repr(e)[:200], flush=True)
