import numpy as np, sys
from dnfw.silt import live as L, bench as B
def db(x): return -200.0 if x <= 0 else round(20*np.log10(x), 1)
def run(v, kn, notes, n, vel=127):
    out = []
    words = B.knobs_words(kn); seen = B.knobs_seen(words)
    for k in range(n):
        out.append(v.dsp_block(seen, k in notes, B.FB.note_seen(notes.get(k, 60.0)), vel, False).copy())
    return np.concatenate(out).astype(np.float64)
def rms(y): return float(np.sqrt(np.mean(y**2))) if len(y) else 0.0
def band(y, lo, hi):
    Y = np.fft.rfft(y * np.hanning(len(y))); f = np.fft.rfftfreq(len(y), 1/48000)
    return float(np.sqrt(np.sum(np.abs(Y[(f >= lo) & (f < hi)])**2)) / len(y))
for mat in ("FIBER", "FLUID", "SKIN"):
    kn = B.panel_knobs(MAT=mat, GEST="BOW")
    kq = B.panel_knobs(MAT=mat, GEST="STACC")
    res = {}
    for tag, old in (("old lines", True), ("cleared", False)):
        clean = [0] * 16
        v = L.SlotVoice(0, clean=clean)
        run(v, kn, {30: 50.0} if old else {}, 330)        # a held loud D3 (147 Hz), or nothing: the same blocks, the same rng
        v3 = L.SlotVoice(0, clean=clean, prev=v)
        res[tag] = run(v3, kq, {0: 86.0}, 300, vel=30)     # then a quiet D6 (1175 Hz)
    a, c = res["old lines"], res["cleared"]
    print(mat, "| whole rms: old", db(rms(a)), "cleared", db(rms(c)), "| under 600 Hz: old", db(band(a, 60, 600)), "cleared", db(band(c, 60, 600)),
          "| first 20 ms rms: old", db(rms(a[:960])), "cleared", db(rms(c[:960])), "| 100-200 ms: old", db(rms(a[4800:9600])), "cleared", db(rms(c[4800:9600])), "| diff", db(rms(a - c)))
    sys.stdout.flush()
