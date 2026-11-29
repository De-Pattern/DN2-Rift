"""The review of rc/v0.33 as re-cut (a1befe8): CONTOUR's centred feedback (contour.live.CENTRED), the model only.
192 held notes (8 SURF x 6 notes x 4 FDBK), 60 blocks each, the tail's level: how many go silent (the commit's
claim: none; v0.20..v0.32's model: 119 of its own 192), the largest sample, and the tail's mean (DC).
Run: python3 docs/qa/v0.33/recut_contour_feedback.py [old]   (old: CENTRED off, the model kept for comparison)
live.Voice only: not the DSP's program, not the SHARC, not the unit."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
import numpy as np
from dnfw.contour import bench as B, live as L

if "old" in sys.argv:
    L.CENTRED = False
silent, worst, dc, n = [], 0.0, 0.0, 0
for surf in range(0, 128, 16):
    for note in (36.0, 48.0, 60.0, 72.0, 84.0, 96.0):
        for fb in (4, 40, 90, 127):
            kn = B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(SURF=surf, FDBK=fb))))
            v = L.Voice()
            o = np.concatenate([v.block(kn, B.FB.note_seen(note), k == 0) for k in range(60)])
            tail = o[-640:].astype(np.float64)
            n += 1
            worst = max(worst, float(np.abs(o).max()))
            dc = max(dc, abs(float(tail.mean())))
            if not np.isfinite(o).all() or np.abs(tail).max() < 1e-4:
                silent.append((surf, note, fb))
print(f"CENTRED {L.CENTRED}: {n} cases, silent or not finite in the tail: {len(silent)}; largest sample {worst:.3f}; largest tail mean {dc:.4f}")
print("silent:", silent[:40])
