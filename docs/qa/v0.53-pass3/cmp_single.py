import numpy as np, sys
a = np.load(sys.argv[1]); b = np.load(sys.argv[2]); FS = 48000.0
def lb(x, lo, hi):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/FS)
    return 10*np.log10(X[(f >= lo) & (f < hi)].sum() + 1e-30)
rows = []
for k in a.files:
    x = a[k].astype(np.float64); y = b[k].astype(np.float64)
    dl = 10*np.log10(np.mean(x*x)+1e-30) - 10*np.log10(np.mean(y*y)+1e-30)
    rows.append((round(abs(dl), 2), k, round(dl, 2), "LF<60 rc %.1f v052 %.1f" % (lb(x, 0, 60), lb(y, 0, 60)), ">187 rc %.1f v052 %.1f" % (lb(x, 187.5, 24000), lb(y, 187.5, 24000)),
                 "ceil rc %d v052 %d" % ((np.abs(x) >= 0.8999).sum(), (np.abs(y) >= 0.8999).sum())))
rows.sort(reverse=True)
print(len(rows), "cases; over 0.5 dB:", sum(r[0] > 0.5 for r in rows), "over 0.1:", sum(r[0] > 0.1 for r in rows))
for r in rows[:14]: print(r[1:])
