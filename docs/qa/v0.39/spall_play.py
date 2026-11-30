"""REVIEW-v0.39, Part 2: SPALL played in live.py (the model the DSP is held to bit for bit), 48 kHz.
usage: PYTHONPATH=<tree>/src python spall_play.py <out.json>
The init patch, every knob at 0 and 127, every TYPE x ALG, notes C1..C7, DENS as a level, a note played again
over its own ring. Per case: RMS (dB), the peak, the share of samples at the clip's ceiling, the mean (DC),
the RMS of each quarter second."""
import sys, json
import numpy as np
from dnfw.spall import live as LV
D = dict(LV.DEFAULTS)
def db(a):
    a = float(np.sqrt(np.mean(np.square(np.asarray(a, np.float64))))) if len(a) else 0.0
    return round(20 * np.log10(a), 1) if a > 1e-12 else None
def play(k, note=60.0, secs=1.0, trigs=(0,)):
    v = LV.Voice(); nb = int(secs * 48000) // 32
    return np.concatenate([v.block(k, note, trig=(b in trigs)) for b in range(nb)]), v
def facts(x):
    pk = float(np.max(np.abs(x)))
    return {"rms": db(x), "peak": round(pk, 4), "at_ceiling": round(float(np.mean(np.abs(x) >= 0.999 * CEIL)), 4),
            "dc": round(float(np.mean(x)), 5), "nan": bool(not np.all(np.isfinite(x))),
            "quarters": [db(x[i:i + 12000]) for i in range(0, len(x) - 11999, 12000)], "first": round(float(x[0]), 4)}
CEIL = float(LV.F(LV.sat(LV.F(1e6)) * LV.OUT_GAIN))
res = {"ceiling": CEIL}
x, v = play(D, secs=2.0); res["init C4"] = facts(x); res["init C4"]["on_after_2s"] = bool(v.on)
for n in (24, 36, 48, 72, 84, 96):
    res[f"init note {n}"] = facts(play(D, note=float(n))[0])
for c in LV.CONTROLS:
    if c in ("TYPE", "ALG"):
        continue
    for val in (0, 127):
        res[f"{c}={val}"] = facts(play({**D, c: val})[0])
for ty in range(4):
    for al in range(3):
        res[f"TYPE={LV.TYPES[ty]} ALG={LV.ALGS[al]}"] = facts(play({**D, "TYPE": ty * 32, "ALG": al * 43})[0])
for dn in (0, 16, 32, 64, 96, 112, 127):
    for ty in (0, 2):
        res[f"TYPE={LV.TYPES[ty]} DENS={dn}"] = facts(play({**D, "TYPE": ty * 32, "DENS": dn})[0])
# the rings driven hard: TONE, dense, long RING, all ring
for rg in (60, 96, 127):
    for dn in (56, 127):
        res[f"TONE SUM RING={rg} DENS={dn} MIX=127"] = facts(play({**D, "TYPE": 64, "ALG": 0, "RING": rg, "DENS": dn, "MIX": 127})[0])
        res[f"IMP RING={rg} DENS={dn} MIX=127"] = facts(play({**D, "RING": rg, "DENS": dn, "MIX": 127})[0])
# a note played again over its own ring: the step at the second trig's first sample against the largest step before it
for rg in (60, 96, 127):
    for dn in (0, 56):
        k = {**D, "RING": rg, "MIX": 127, "DENS": dn}
        tb = 375                                      # 250 ms
        x, _ = play(k, secs=0.5, trigs=(0, tb))
        d = np.abs(np.diff(x)); at = 32 * tb
        res[f"retrig RING={rg} DENS={dn}"] = {"before_last_sample": round(float(x[at - 1]), 4), "first_after": round(float(x[at]), 4),
                                      "step_at_trig": round(float(d[at - 1]), 4), "largest_step_in_100ms_before": round(float(d[at - 4800:at - 1].max()), 4),
                                      "rms_50ms_before": db(x[at - 2400:at]), "rms_50ms_after": db(x[at:at + 2400])}
json.dump(res, open(sys.argv[1], "w"), indent=1)
for k_, v_ in res.items():
    print(k_, v_)
