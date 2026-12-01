"""REVIEW-v0.40: ORGAN renders from live.py for the owner's ear (not in the tree). usage: PYTHONPATH=<tree>/src python organ_wav.py outdir"""
import sys, wave, os
import numpy as np
from dnfw.organ import live as LV, machines as OM
TAB = LV.tables(); D = dict(OM.DEFAULTS)
def play(kw, notes, blocks):
    d = dict(D); d.update(kw); kn = [int(d[c]) for c in OM.CONTROLS]
    v = LV.Voice(TAB, 0); out = []
    for b in range(blocks):
        out.append(v.block(kn, True, notes[b], 127) if b in notes else v.block(kn, False, 60.0))
    return np.concatenate(out)
os.makedirs(sys.argv[1], exist_ok=True)
for name, kw, sc in (("organ_init_C3_C4", {}, 1.0), ("organ_BRTH127_TURB70_C3_C4", {"BRTH": 127}, 1.0), ("organ_BRTH127_TURB127_C3_C4", {"BRTH": 127, "TURB": 127}, 1.0),
                     ("organ_BRTH64_TURB70_C3_C4", {"BRTH": 64}, 1.0), ("organ_BRTH127_MIXT127_C3_C4_as_is_clips_in_a_wav", {"BRTH": 127, "MIXT": 127}, 1.0)):
    x = play(kw, {0: 48.0, 3000: 60.0}, 6000)
    w = wave.open(os.path.join(sys.argv[1], name + ".wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes((np.clip(x * sc, -1, 1) * 32767).astype("<i2").tobytes()); w.close()
    print(name, "peak", float(np.max(np.abs(x))))
