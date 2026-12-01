"""REVIEW-v0.41 S-B2: STRATA's FORM toward 0, from the init patch (note 60, vel 110, 0.3 s): the peak, in dB
against FORM 64 (the init patch). Run: PYTHONPATH=src python3 this."""
import numpy as np
from dnfw.strata import live as T
ref = float(np.max(np.abs(T.render(0.3))))
for f in (64, 48, 40, 32, 24, 16, 8, 0, 96, 127):
    pk = float(np.max(np.abs(T.render(0.3, FORM=f))))
    print(f"FORM {f:3d}: peak {pk:.5f}  {20 * np.log10(pk / ref):+6.1f} dB   bip {float(T.bip(f)):+.4f}", flush=True)
for sc in (0, 91):
    pk = float(np.max(np.abs(T.render(0.3, FORM=0, SCAN=sc))))
    print(f"FORM 0, SCAN {sc}: peak {pk:.5f}  {20 * np.log10(pk / ref):+6.1f} dB", flush=True)
