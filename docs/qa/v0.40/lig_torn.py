"""REVIEW-v0.40, V-C1: LIGATURE's kept wiring when the slot's words change between decode's read and the
second read that keeps them (a write landing inside the voice's block). Block 12 starts with edit A in the
table; after the DSP's 50th read of the slot's words in that block (the compare's 25, decode's 25) the table
holds edit B, as it does from block 13 on. live.py plays A on block 12 and B after. v0.39 decodes every block
and follows; v0.40 keeps B's words beside A's rows. Whether the unit's link can write inside a block was NOT
established: this shows only what follows if it can.
usage: PYTHONPATH=<tree>/src:<tree>/test python lig_torn.py"""
import random
import numpy as np
import test_ligature_program as T
from dnfw.ligature import bench as B, live as L, program as P
from dnfw.fascia import bench as FB
r = random.Random(11)
tb0 = list(T.SEED)
tb0[L.WHDR: L.WHDR + L.WWORDS] = T._random_wiring(r)
tbA = list(tb0); tbA[L.WHDR + L.WWORDS - 1] ^= 0x305
tbB = list(tb0); tbB[L.WHDR: L.WHDR + L.WWORDS] = T._random_wiring(r)

class Torn(B.Dsp):
    blk, n, late = 0, 0, None
    def _read(self, a):
        lo = self.L.wire + 4 * L.WHDR
        if self.blk == 12 and lo <= a < lo + 4 * L.WWORDS:
            self.n += 1
            if self.n > 50:
                return int(self.late[(a - self.L.wire) // 4]) & 0xFFFFFFFF
        return super()._read(a)

d = Torn(); d.late = tbB
v = L.SlotVoice(0)
words = B.knobs_words([0] + B.panel_knobs()[1:])
bad = []
for k in range(40):
    tb = tb0 if k < 12 else tbA if k == 12 else tbB
    d.blk = k
    d.set_table(tb); v.table = list(tb)
    f = B.Frame(); f.lig(0, words, 48.0, k == 1, 127, False); f.half(P.TEMPO_OFF, 14400)
    got = d.block(f, [0])[0]
    want = v.dsp_block(B.knobs_seen(words), k == 1, FB.note_seen(48.0), 127, False, 14400)
    if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
        bad.append(k)
print("reads of the slot's words in block 12:", d.n)
print("blocks that differ from live.py (of 40):", len(bad), bad[:6], "..." if len(bad) > 6 else "")
