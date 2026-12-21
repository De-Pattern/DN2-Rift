"""Audit (report 53, 2026-12-21): how large is what JUNCTION's marked controls change? Bit for bit they change the
samples (audit_junction_inert_dsp.py); a noise voice can differ in every sample and sound the same, so this measures
level: third-octave band levels (50 Hz to 16 kHz, bands within 40 dB of the loudest) and the whole RMS of a hit and of a
second hit 0.2 s later, the control at 0, 64, 127, against the control at 0. The yardstick beside each: the same panel on
another slot (another noise seed, the same knobs). Model only (live.Voice, which the DSP equals bit for bit).

    PYTHONPATH=src python3 -I scripts/audit_junction_inert_ear.py [--note 60]   (from a worktree's root)
"""
import sys
sys.path.insert(0, "src")
import numpy as np
from dnfw.junction import live as L, machines as M
NOTE = float(sys.argv[sys.argv.index("--note") + 1]) if "--note" in sys.argv else 60.0
NB, RE = 300, 150
def render(kn, slot=0):
    v = L.Voice(slot)
    x = np.concatenate([np.asarray(v.block(list(kn), trig=(b == 0 or b == RE), note=NOTE, vel=0.79)).ravel() for b in range(NB)])
    n = len(x) * RE // NB
    return x[:n], x[n:]
fc = 50.0 * 2 ** (np.arange(26) / 3.0)
def bands(x):
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = np.fft.rfftfreq(len(x), 1 / 48000.0)
    return np.array([10 * np.log10(X[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-30) for c in fc])
def far(a, b):
    A, B = bands(a), bands(b); keep = (A > A.max() - 40) | (B > B.max() - 40)
    rms = lambda z: 10 * np.log10(np.mean(z.astype(np.float64) ** 2) + 1e-30)
    return float(np.max(np.abs(A - B)[keep])), float(abs(rms(a) - rms(b)))
masks = M.inert_masks()
print(f"note {NOTE}, velocity 100; dB: the largest third-octave band difference / the whole RMS difference, against the control at 0")
for ti, t in enumerate(M.TYPES):
    base = [int(x) for x in L.knobs(t)]
    r0 = render(base); rs = render(base, 1)
    y1, y2 = far(r0[0], rs[0]), far(r0[1], rs[1])
    print(f"TYPE {t}: the yardstick (another slot's noise seed, the same knobs): first hit {y1[0]:.1f} / {y1[1]:.1f} dB, second hit {y2[0]:.1f} / {y2[1]:.1f} dB")
    for j, c in enumerate(M.CONTROLS):
        if not masks[ti] >> j & 1:
            continue
        kn0 = list(base); kn0[j] = 0; a = render(kn0); w1 = w2 = (0.0, 0.0)
        for v in (64, 127):
            kn = list(base); kn[j] = v; b = render(kn)
            w1 = max(w1, far(a[0], b[0])); w2 = max(w2, far(a[1], b[1]))
        print(f"    {c:5s}: first hit {w1[0]:5.1f} / {w1[1]:4.1f} dB, second hit {w2[0]:5.1f} / {w2[1]:4.1f} dB", flush=True)
