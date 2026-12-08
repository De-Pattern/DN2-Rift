import sys, wave
RC = sys.argv[1]; out = sys.argv[2]
sys.path.insert(0, RC + "/src")
import numpy as np
from dnfw.junction import live as LV
cases = [("CYMBAL_default_ECO_C4", {}, 60), ("CYMBAL_NORM_C4", {"QUAL": 0}, 60), ("CYMBAL_ECO_C5_octave_up", {}, 72), ("CYMBAL_ECO_C6_two_octaves_up", {}, 84),
         ("CYMBAL_ECO_PNCH100_C4", {"PNCH": 100}, 60), ("HAT_default_ECO_C4", {}, 60)]
for name, kw, note in cases:
    ty = name.split("_")[0]
    segs = []
    for half in (False, True):
        LV.HALF = half
        x = np.asarray(LV.render(ty, secs=1.2, note=float(note), **kw), np.float64)
        segs.append(x)
        print(name, "HALF", half, "rms dB", round(10*np.log10(np.mean(x[:12000]**2)+1e-30), 2), "peak", round(float(np.max(np.abs(x))), 3), flush=True)
    for tag, x in (("1_v052_full_rate", segs[0]), ("2_v053_half_rate", segs[1])):
        w = wave.open(f"{out}/{name}__{tag}.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(LV.FS))
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()); w.close()
