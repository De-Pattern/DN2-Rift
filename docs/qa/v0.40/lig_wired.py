"""REVIEW-v0.40: LIGATURE on a wired slot (the WIRE table present): the DSL's steps and accesses a block, and
the test's own edit mid-note. usage: PYTHONPATH=<tree>/src:<tree>/test python lig_wired.py"""
import sys, random, json
sys.argv = sys.argv[:1] + ["/dev/null"]
import cost as C
import test_ligature_program as T
from dnfw.ligature import bench as B, live as L
r = random.Random(11)
tb0 = list(T.SEED)
tb0[L.WHDR: L.WHDR + L.WWORDS] = T._random_wiring(r)
tb0[L.WHDR + L.WWORDS: L.WHDR + 2 * L.WWORDS] = T._random_wiring(r)
tb1 = list(tb0); tb1[L.WHDR + L.WWORDS - 1] ^= 0x305
d = C.Tap(B.Dsp())
a, b, first = B.compare(lambda k: [0] + B.panel_knobs()[1:], {1: 48.0}, 30, table_of=lambda k: tb0 if k < 12 else tb1, dsp=d)
print("wired slot 0, edited at block 12: first mismatch", first)
for k in (1, 2, 5, 11, 12, 13, 20):
    s = d.rows[k]; print("  block", k, "steps, L1, L2, DDR:", s, "est", s[0] + 4 * s[2] + 8 * s[3])
