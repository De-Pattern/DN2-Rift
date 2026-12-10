import sys, math
import os; S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,S)
from tape_probe import *
def rms(a): return 20*math.log10(max(1e-30, float(np.sqrt(np.mean(np.square(a))))))
# 1 steps
for name, sets in (("STOCK (word 0)", lambda b: 0), ("TAPE knob 0", lambda b: 2), ("TAPE knob 127", lambda b: 2 | 127 << 8)):
    o, st, _ = run(6, None, sine(0.5), sets_of=sets)
    print(name, "steps a block:", [p.steps for p in st][-3:])
# 2 level: knob 0/64/127 at several input levels
for amp_db in (-30, -6, 6):
    amp = 10 ** (amp_db / 20)
    row = []
    for k in (0, 64, 127):
        o, _, _ = run(60, lambda b: k, sine(amp))
        seg = o[32*40:, 0]
        row.append(f"k{k}: rms {rms(seg) - (amp_db - 3.01):+.2f} dB re in, peak {20*math.log10(np.abs(seg).max()):+.2f} dBFS")
    print(f"sine 220 Hz at {amp_db:+d} dBFS ->", "; ".join(row))
# 3 a NaN / Inf block, then the sine again
for bad, nm in ((float("nan"), "NaN"), (float("inf"), "Inf"), (1e30, "1e30")):
    def x_of(b, bad=bad):
        x = sine(0.25)(b)
        if b == 20: x = x.copy(); x[5, 0] = bad
        return x
    try:
        o, _, mem = run(120, lambda b: 64, x_of)
        tail = o[32*100:, 0]; tailR = o[32*100:, 1]
        ok, _, _ = run(120, lambda b: 64, sine(0.25))
        d = o[32*100:,0] - ok[32*100:,0]
        print(nm, "one sample in L at block 20; 100 blocks (67 ms) later: L finite", bool(np.isfinite(tail).all()), "L rms", rms(np.nan_to_num(tail)), "R finite", bool(np.isfinite(tailR).all()), "; L differs from an undisturbed run by", rms(np.nan_to_num(d, nan=1.0)), "dB")
    except Exception as e:
        print(nm, "model raised", type(e).__name__, e)
# 4 silence after a loud block: the tail
def x_of(b):
    return sine(1.0, 60.0)(b) if b < 40 else np.zeros((32, 2))
o, _, _ = run(460, lambda b: 127, x_of)
for at in (41, 90, 240, 420):
    print("after a full-scale 60 Hz stops, block", at - 40, "later: peak", 20*math.log10(max(1e-30, np.abs(o[32*at:32*(at+32), 0]).max())), "dBFS")
# 5 switching TAPE on in mid-signal with old state, and STOCK <-> TAPE
def sets(b): return (2 | 64 << 8) if (b < 50 or b >= 100) else 0
o, _, _ = run(140, None, sine(0.5), sets_of=sets)
d = np.abs(np.diff(o[:, 0]))
print("largest sample step: steady TAPE", d[32*20:32*49].max(), "at TAPE->STOCK", d[32*50-2:32*50+2].max(), "at STOCK->TAPE", d[32*100-2:32*100+34].max())
