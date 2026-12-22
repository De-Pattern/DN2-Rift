"""SILT 2 on the DSP, in PERC's language (perc/dsl.py): the kernels equal live.py bit for bit (test_silt2_kernels.py)."""
from __future__ import annotations

from ..fascia.program import _recip_body
from ..fascia2 import live as L2
from . import model as M

BLOCK = M.SUB
FLQ = float(L2.FLQ)

# a player's line, the words at I3
Q_WORDS = ("d", "dd", "w", "mask", "base", "c", "g", "dx", "dy", "lp", "bow", "tq", "att", "slope", "offset", "scn", "touch")
Q_ = {n: i for i, n in enumerate(Q_WORDS)}
ABS = 0x7FFFFFFF


def player(p, rub: bool) -> None:
    """model.player over the block. I3: its words; I1: the drive U, the noise Z a block past it; I2: the sum S. Moves I1, I2, I4.
    Held: F0 the loss, F1 the gain, F2 the glide, F3 the flush, F4 the loss's state, F6 the drain's, F7 the length, R8 the write place,
    R9 the line's mask, R10 and R11 the loop's."""
    def flush(r):
        p.fop(r, r, "+", 3)
        p.fop(r, r, "-", 3)

    def at(d, word=None):                                   # I4 to the line's word Rd
        p.lsh(d, d, 2)
        p.ldi(15, Q_["base"], 3)
        p.iop(d, d, "+", 15)
        p.seti(4, d)

    p.fconst(3, FLQ)
    if rub:
        p.ldi(12, Q_["bow"], 3)
        flush(12)
        p.sti(Q_["bow"], 3, 12)
    for reg, w in ((0, "c"), (1, "g"), (2, "dd"), (4, "lp"), (6, "dy"), (7, "d"), (8, "w"), (9, "mask")):
        p.ldi(reg, Q_[w], 3)
    flush(6)

    def one():
        p.fop(7, 7, "+", 2)                                 # the length, gliding
        p.trunc(12, 7)
        p.iop(13, 8, "-", 12)
        p.iop(14, 13, "-", 11)
        p.iop(13, 13, "AND", 9)
        p.iop(14, 14, "AND", 9)
        p.iconst(15, 0)
        p.float_(12, 12, 15)
        p.fop(12, 7, "-", 12)
        at(13)
        p.ldi(13, 0, 4)
        at(14)
        p.ldi(14, 0, 4)
        p.fop(14, 14, "-", 13)
        p.fop(14, 14, "*", 12)
        p.fop(14, 13, "+", 14)                              # what comes round
        p.ldi(15, 0, 2)
        p.fop(15, 15, "+", 14)
        p.stpost(2, 15)
        p.fop(13, 14, "-", 4)
        p.fop(13, 13, "*", 0)
        p.fop(4, 4, "+", 13)
        flush(4)
        p.fop(13, 4, "*", 1)
        p.ldi(15, Q_["dx"], 3)
        p.sti(Q_["dx"], 3, 13)
        p.fop(14, 13, "-", 15)
        p.fconst(12, 0.995)
        p.fop(12, 12, "*", 6)
        p.fop(6, 14, "+", 12)                               # v
        if rub:
            p.ldi(12, Q_["bow"], 3)
            p.ldi(13, Q_["tq"], 3)
            p.fop(13, 13, "-", 12)
            p.ldi(14, Q_["att"], 3)
            p.fop(13, 13, "*", 14)
            p.fop(12, 12, "+", 13)
            p.sti(Q_["bow"], 3, 12)
            p.fop(5, 12, "-", 6)                            # the slip
            p.iconst(13, ABS)
            p.iop(14, 5, "AND", 13)
            p.ldi(13, Q_["slope"], 3)
            p.fop(14, 14, "*", 13)
            p.ldi(13, Q_["offset"], 3)
            p.fop(14, 14, "+", 13)
            p.fop(14, 14, "*", 14)
            p.fop(14, 14, "*", 14)
            p.fconst(13, 1.0)
            p.fop(14, 14, "MAX", 13)
            _recip_body(p, 14, 13, 15)                      # the grip
            p.fop(15, 5, "*", 13)
            p.ldi(12, BLOCK, 1)
            p.ldi(14, Q_["scn"], 3)
            p.fop(12, 12, "*", 14)
            p.fconst(14, 1.0)
            p.fop(13, 14, "-", 13)
            p.fop(12, 12, "*", 13)
            p.fop(15, 15, "+", 12)
            p.ldi(12, Q_["bow"], 3)
            p.iconst(13, ABS)
            p.iop(12, 12, "AND", 13)
            p.ldi(13, Q_["touch"], 3)
            p.fop(12, 12, "*", 13)
            p.fop(12, 12, "MIN", 14)
            p.fop(15, 15, "*", 12)
            p.ldpost(12, 1)
            p.fop(15, 12, "+", 15)
        else:
            p.ldpost(15, 1)
        p.fop(15, 6, "+", 15)
        p.fconst(12, 2.0)
        p.fop(15, 15, "MIN", 12)
        p.fconst(12, -2.0)
        p.fop(15, 15, "MAX", 12)
        flush(15)
        p.ipass(14, 8)
        p.lsh(14, 14, 2)
        p.ldi(12, Q_["base"], 3)
        p.iop(14, 14, "+", 12)
        p.seti(4, 14)
        p.sti(0, 4, 15)
        p.iop(8, 8, "+", 11)
        p.iop(8, 8, "AND", 9)
    p.loop_par(10, BLOCK, one, one=11)
    for reg, w in ((4, "lp"), (6, "dy"), (7, "d"), (8, "w")):
        p.sti(Q_[w], 3, reg)
