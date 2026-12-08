import numpy as np
a = np.load(__import__("sys").argv[1]); b = np.load(__import__("sys").argv[2])
FS = 48000.0
def bands(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/FS)
    return [10*np.log10(X[(f >= lo) & (f < lo*2)].sum() + 1e-30) for lo in (187.5, 375, 750, 1500, 3000, 6000, 12000)]
for k in a.files:
    x = a[k].astype(np.float64); y = b[k].astype(np.float64)
    same = np.array_equal(a[k], b[k])
    lx, ly = 10*np.log10(np.mean(x*x)+1e-30), 10*np.log10(np.mean(y*y)+1e-30)
    bx, by = bands(x), bands(y); top = max(by)
    d = [round(p-q, 2) for p, q in zip(bx, by) if q > top - 40]
    print(k, "IDENT" if same else "diff", "dlevel %.2f" % (lx-ly), "maxband %.2f" % max(abs(v) for v in d), d if not same else "")
