"""Audition: SATR, a soft even-harmonic saturation after VESSEL. y = x + a x^2 shaped (x + k x^2 / (1 + k|x|): only even harmonics, the 2nd
first, soft at the top), then a 12 Hz DC blocker (an asymmetric curve makes DC, which would
thump on a decaying note). At SATR 0 the curve is a straight line: bit-for-bit the dry note."""
import sys, math, numpy as np
sys.path.insert(0, "/home/claude/work/reso")
import reso_model as R
import pd_aud as P
import transplant as T
FS = R.FS
def satr(x, amt):
    if amt <= 0:
        return x
    pk = np.max(np.abs(x)) + 1e-12; x = x / pk
    k = 0.9 * amt                                      # even only: x + k x^2 / (1 + k|x|) (2nd and 4th, no odd)
    y = x + k * x * x / (1 + k * np.abs(x))
    r = 1 - 2 * math.pi * 12 / FS; out = np.zeros_like(y); xm = ym = 0.0
    for i, v in enumerate(y):
        ym = v - xm + r * ym; xm = v; out[i] = ym
    return out * pk
def seq(notes, L, amt, piano=False):
    out = np.zeros(int(L * FS))
    for st, n, v in notes:
        y = P.vessel_pd(n, L - st, v, 0.0, 0, piano=piano); a = int(st * FS); out[a:a + len(y)] += y[:len(out) - a]
    return satr(out, amt)
O = "/home/claude/out-silt/vessel_sat"
for nm, ph, L, pn in (("low", P.low, 4, False), ("high", P.high, 4.5, False), ("piano", P.high, 4.5, True)):
    for amt in (0.0, 0.4, 0.8):
        T.wavw(f"{O}/{nm}_satr{int(amt*100):03d}.wav", seq(ph, L, amt, pn))
# the harmonic it adds: a 220 Hz sine through SATR 0.8
t = np.arange(FS) / FS; s = satr(0.8 * np.sin(2 * np.pi * 220 * t), 0.8)[FS // 2:]
S = np.abs(np.fft.rfft(s * np.hanning(len(s)))); f = np.fft.rfftfreq(len(s), 1 / FS)
h = [20 * math.log10(S[np.argmin(abs(f - 220 * k))] / S[np.argmin(abs(f - 220))]) for k in (2, 3, 4, 5)]
print("SATR 0.8 on a sine: 2nd %.1f 3rd %.1f 4th %.1f 5th %.1f dB" % tuple(h))
