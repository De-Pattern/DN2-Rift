"""REVIEW-v0.41 I-B1: SILT's MORPH from the init patch, one note (60, vel 0.9) held 1.5 s of 2 s: the peak, in dB
against MORPH 0 (the init patch), and the silent blocks (peak under 2^-16) while the note is held.
Run: PYTHONPATH=src python3 this."""
import numpy as np
from dnfw.silt import live as S
def run(**kn):
    d = dict(S.DEFAULTS); d.update(kn)
    y = np.asarray(S.render([d[c] for c in S.CONTROLS], [(0.0, 60, 0.9, 1.5)], 2.0), np.float32)
    pk = np.max(np.abs(y.reshape(-1, 32)), axis=1)
    return float(pk.max()), int(np.sum(pk[:2250] < 2.0 ** -16)), float(np.sqrt(np.mean(y[:72000] ** 2)))
ref = run()
for m in (0, 32, 64, 80, 96, 112, 120, 127):
    pk, sil, rms = run(MORPH=m)
    print(f"MORPH {m:3d}: peak {pk:.5f} {20 * np.log10(pk / ref[0]):+6.1f} dB   rms held {20 * np.log10(rms / ref[2]):+6.1f} dB   silent blocks while held {sil} of 2250", flush=True)
