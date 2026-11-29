"""QA v0.34 STEADY: CONTOUR's seam at B3 (the model, src/dnfw/contour/live.py; no emulator).
Run from the repository's root:  PYTHONPATH=src python3 docs/qa/v0.34/steady_contour_seam.py
1. the pitch a held note sounds at, semitone by semitone across B3 / C4, the centred model and the kept one;
2. a held note moved across the seam (the note argument, as a bend or a TUNE LFO would move it): the largest
   step between two samples at the crossing block against the largest anywhere else in the same render."""
import sys
import numpy as np
from dnfw.contour import live as L

REF = dict(SURF=80, FDBK=4, RATIO=95, FM=89, SIZX=53, SIZY=47, CNTX=64, CNTY=64, ROT=126, DRFT=18, MORPH=78,
           WARP=119, FOLD=58, GRIT=0)
PLAIN = dict(SURF=0)          # SINE at its defaults: the simplest patch


def render(patch, fd, notes, centred=True):
    L.CENTRED = centred
    try:
        k = dict(L.DEFAULTS); k.update(patch, FDBK=fd)
        v = L.Voice()
        return np.concatenate([v.block(k, float(n), trig=(b == 0)) for b, n in enumerate(notes)])
    finally:
        L.CENTRED = True


def pitch(x):
    """the period by autocorrelation (the first peak past the first dip), in semitones re A4"""
    x = x[len(x) // 2:].astype(np.float64); x -= x.mean()
    if np.sqrt((x * x).mean()) < 1e-4:
        return None
    n = len(x); f = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n // 2]
    ac /= ac[0]
    d = np.argmax(ac < 0.0) if (ac < 0).any() else 1
    p = d + int(np.argmax(ac[d:2000]))
    if 1 < p < len(ac) - 1:
        a, b, c = ac[p - 1], ac[p], ac[p + 1]; p = p + 0.5 * (a - c) / (a - 2 * b + c)
    return 69 + 12 * np.log2(48000.0 / p / 440.0)


def rms_db(x):
    x = x[len(x) // 2:]; return 20 * np.log10(max(np.sqrt(float((x * x).mean())), 1e-9))


BL = 400
print("1. a held note's pitch (MIDI note heard) and level, semitone by semitone")
for name, patch in (("reference patch", REF), ("SINE defaults", PLAIN)):
    for fd in (2, 4, 6, 20):
        row = []
        for note in (57, 58, 59, 60, 61, 62):
            y = render(patch, fd, [note] * BL)
            p = pitch(y)
            row.append(f"{note}:{'silent' if p is None else f'{p:6.2f}'} {rms_db(y):6.1f}dB")
        print(f"  {name:16s} FDBK {fd:3d}  " + "  ".join(row), flush=True)
print("2. a held note moved across the seam: 59.0 -> 60.0 -> 59.0 over 300 blocks (one step a block)")
for name, patch in (("reference patch", REF), ("SINE defaults", PLAIN)):
    for fd in (4, 20):
        notes = [59.0] * 100 + list(np.linspace(59.0, 60.0, 50)) + [60.0] * 50 + list(np.linspace(60.0, 59.0, 50)) + [59.0] * 50
        for centred in (True, False):
            y = render(patch, fd, notes, centred)
            hz = [L.note_hz(L.F(n)) * L.DT > L.IXREF for n in notes]
            flips = [b for b in range(1, len(notes)) if hz[b] != hz[b - 1]]
            d = np.abs(np.diff(y.astype(np.float64)))
            at = [float(d[b * 32 - 2:b * 32 + 34].max()) for b in flips]
            segs = [(rms_db(y[a * 32:b * 32]), pitch(y[a * 32:b * 32])) for a, b in ((60, 100), (160, 200), (260, 300))]
            print(f"  {name:16s} FDBK {fd:3d} {'centred' if centred else 'kept   '} flips at blocks {flips}; "
                  f"largest step at a flip {max(at) if at else 0:.4f}, anywhere {d.max():.4f}; "
                  f"before/above/after (dB, note): " + ", ".join(f"{a:.1f} {'-' if p is None else f'{p:.2f}'}" for a, p in segs), flush=True)
