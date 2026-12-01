"""REVIEW-v0.41, second pass: STRATA's own end against SPRD (partials born up to 3 s after the note) and DETH.
Each cell: the block the voice ends at, and with the rule off the peak the same note makes from there on.
Run: PYTHONPATH=src python3 this."""
import sys, warnings
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from strata_end import run
warnings.simplefilter("ignore")
NB = 4800                                                      # 3.2 s
bad = n = 0
for deth in (0, 20, 40, 60):
    for sprd in (16, 48, 80, 127):
        kn = dict(DETH=deth, SPRD=sprd)
        ended, pk = run(kn, nb=NB)
        n += 1
        if ended is None:
            print(f"DETH {deth:3d} SPRD {sprd:3d}: no end in {NB} blocks", flush=True)
            continue
        _, pk2 = run(kn, nb=NB, end=False)
        after = float(np.nanmax(pk2[ended:]))
        late = [b for b in range(ended, NB) if pk2[b] >= 2.0 ** -16]
        flag = f"  <-- sound to come: {len(late)} blocks over -96 dB, the last at {late[-1] * 32 / 48000:.2f} s" if late else ""
        bad += bool(late)
        print(f"DETH {deth:3d} SPRD {sprd:3d}: ends at block {ended} ({ended * 32 / 48000:.3f} s); rule off, peak after {after:.3e}{flag}", flush=True)
print("cells:", n, "ended with sound to come:", bad, flush=True)
