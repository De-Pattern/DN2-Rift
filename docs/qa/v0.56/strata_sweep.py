import sys, os, random, time, math
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(R, "src"))
import numpy as np
from dnfw.strata import live as L, machines as M
knobs = [c for c in M.KNOB_DEFAULTS]
budget = float(sys.argv[1]) if len(sys.argv) > 1 else 150.0
t0 = time.time(); n = 0; worst = (0.0, None); over1 = 0; bad = []
r = random.Random(56)
while time.time() - t0 < budget:
    kn = {c: r.choice([0, 127, r.randrange(128), M.KNOB_DEFAULTS[c]]) for c in knobs}
    kn["LEV"] = r.choice([100, 127])
    note = r.choice([24.0, 36.0, 48.0, 60.0, 72.0, 96.0]); vel = r.choice([127, 100, 40])
    try:
        y = L.render(1.5, note, vel, **kn)
    except Exception as e:
        bad.append(("raised " + type(e).__name__ + ": " + str(e)[:80], note, vel, kn)); n += 1; continue
    pk = float(np.abs(np.nan_to_num(y, nan=1e9, posinf=1e9, neginf=1e9)).max())
    n += 1; over1 += pk > 1.0
    if pk > worst[0]: worst = (pk, (note, vel, kn))
    if pk >= 64.0: bad.append((pk, note, vel, kn))
print(f"STRATA model, {n} random panels, 1.5 s held each: peak over 1.0 in {over1}; largest peak {worst[0]:.3f} ({20*math.log10(max(worst[0],1e-9)):+.1f} dB re 1.0) at {worst[1]}")
print(f"peak at or over 64 (the output guard's wipe), non-finite, or the model raising: {len(bad)}")
for b in bad[:6]: print("  ", b)
