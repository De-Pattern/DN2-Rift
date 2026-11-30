"""QA v0.35 KEEP: CONTOUR's block in the DSL's steps with the rescue's watch (live.RESCUE) and without it
(argument: off). The DSP's program in the DSL's run mode (contour.bench.Dsp). Steps are the DSL's, not the unit's
cycles. Run from the root: python3 docs/qa/v0.35/keep_contour_steps.py [off]
Run from the root of rc/v0.35 (c012075), the package installed (pip install -e .) and the Machinedrum image in place."""
import sys
from dnfw.contour import live as L
if "off" in sys.argv:
    L.RESCUE = False
from dnfw.contour import bench as B
for name, kn in (("init", {}), ("init FDBK 4", dict(FDBK=4)), ("SINE FDBK 4 (rescued)", dict(SURF=0, FDBK=4))):
    for note in (48.0, 66.0):
        d = B.Dsp()
        words = B.knobs_words(B.panel_knobs(**kn))
        st = []
        for k in range(40):
            f = B.Frame()
            f.dd(0, words, note, k == 1)
            d.block(f, [0])
            st.append(getattr(d, "steps", None))
        print(f"RESCUE {L.RESCUE} {name} note {note}: steps a held block: block 5 {st[5]}, block 39 {st[39]}, the note's block {st[1]}")
