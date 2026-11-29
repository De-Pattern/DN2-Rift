"""The review of rc/v0.33 as re-cut: CONTOUR's block in the DSL's steps, the centred feedback against the model kept
(live.CENTRED False: 2 or 4 steps a sample above B3 with feedback). Run: python3 docs/qa/v0.33/recut_contour_steps.py [old]
The DSP's program in the DSL's run mode (contour.bench.Dsp). Steps are the DSL's, not the unit's cycles."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "src"))
from dnfw.contour import live as L
if "old" in sys.argv:
    L.CENTRED = False
from dnfw.contour import bench as B
for note in (48.0, 66.0, 90.0):
    for fb in (0, 64):
        d = B.Dsp()
        words = B.knobs_words(B.panel_knobs(FDBK=fb))
        st = []
        for k in range(6):
            f = B.Frame()
            f.dd(0, words, note, k == 1)
            d.block(f, [0])
            st.append(getattr(d, "steps", None))
        print(f"CENTRED {L.CENTRED} note {note} FDBK {fb}: steps a held block {st[-1]}, the note's block {st[1]}")
