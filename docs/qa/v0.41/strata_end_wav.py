"""REVIEW-v0.41, second pass: for the owner's ear. STRATA, DETH 0, SPRD 127, one note, 2.4 s: as the model played it
before its own end rule (END_LEVEL 0: the partials born later bloom), and as rc/v0.41 at e34ead9 plays it (the voice
ends at 0.21 s). Run: PYTHONPATH=src python3 this OUTDIR."""
import sys, wave, warnings
import numpy as np
from dnfw.strata import live as T
warnings.simplefilter("ignore")
out = sys.argv[1]
for name, end in (("strata_sprd127_deth0_rule_off", False), ("strata_sprd127_deth0_rc_e34ead9", True)):
    k = dict(T.DEFAULTS); k.update(DETH=0, SPRD=127)
    keep = T.END_LEVEL
    if not end:
        T.END_LEVEL = T.F(0.0)
    v = T.Voice(); ys = []
    for b in range(3600):
        ys.append(np.array(v.block(k, 60.0, trig=(b == 0), vel=110), np.float32) if (v.on or b == 0) else np.zeros(32, np.float32))
    T.END_LEVEL = keep
    y = np.nan_to_num(np.concatenate(ys))
    with wave.open(f"{out}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    print(name, "peak", float(np.abs(y).max()), "last sample over -96 dB at", float(np.nonzero(np.abs(y) >= 2.0 ** -16)[0][-1] / 48000), "s", flush=True)
