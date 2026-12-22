"""SILT 2 on the DSP, in PERC's language (perc/dsl.py): the kernels equal live.py bit for bit (test_silt2_kernels.py)."""
from __future__ import annotations

from ..fascia2 import live as L2
from . import model as M

BLOCK = M.SUB
FLQ = float(L2.FLQ)

# a player's line, the words at I3. BASE: its first sample; the word before it holds its last (a read there needs no wrap)
Q_WORDS = ("d", "dd", "w", "n", "base", "c", "g", "dx", "dy", "lp", "bow", "tq", "att", "slope", "offset", "scn", "touch", "db", "on", "left")
Q_ = {n: i for i, n in enumerate(Q_WORDS)}
ABS = 0x7FFFFFFF


def player(p, rub: bool) -> None:
    """model.player over the block. I3: its words; I1: the drive U, then the noise Z and the sum S, a block each. Moves I1, I2, I4.
    Held: F0 the loss, F1 the gain, F2 the glide, F3 the flush, F4 the loss's state, F6 the drain's, F7 the length, R8 the write place,
    R9 the line's mask, R10 and R11 the loop's. In runs that stop at the line's end, so the write place has no wrap to ask for."""
    def flush(r):
        p.fop(r, r, "+", 3)
        p.fop(r, r, "-", 3)

    def ld(r, w):
        p.ldi(r, Q_[w], 3)

    def st(w, r):
        p.sti(Q_[w], 3, r)

    p.fconst(3, FLQ)
    if rub:
        ld(12, "bow")
        flush(12)
        st("bow", 12)
        ld(13, "tq")
        p.fop(13, 13, "-", 12)
        ld(14, "att")
        p.fop(13, 13, "*", 14)
        st("db", 13)
        p.iconst(13, ABS)
        p.iop(12, 12, "AND", 13)
        ld(13, "touch")
        p.fop(12, 12, "*", 13)
        p.fconst(13, 1.0)
        p.fop(12, 12, "MIN", 13)
        st("on", 12)
    for reg, w in ((0, "c"), (1, "g"), (2, "dd"), (4, "lp"), (6, "dy"), (7, "d"), (8, "w")):
        ld(reg, w)
    flush(6)
    p.iconst(12, BLOCK)
    st("left", 12)

    def one():
        p.fop(7, 7, "+", 2)                                 # the length, gliding
        p.trunc(12, 7)
        p.iop(13, 8, "-", 12)
        p.iop(13, 13, "AND", 9)
        p.lsh(13, 13, 2)
        ld(15, "base")
        p.iop(13, 13, "+", 15)
        p.seti(2, 13)
        p.iconst(15, 0)
        p.float_(12, 12, 15)
        p.fop(12, 7, "-", 12)
        p.ldi(14, -1, 2)
        p.ldi(13, 0, 2)
        p.fop(14, 14, "-", 13)
        p.fop(14, 14, "*", 12)
        p.fop(14, 13, "+", 14)                              # what comes round
        p.ldi(15, 2 * BLOCK, 1)
        p.fop(15, 15, "+", 14)
        p.sti(2 * BLOCK, 1, 15)
        p.fop(13, 14, "-", 4)
        p.fop(13, 13, "*", 0)
        p.fop(4, 4, "+", 13)
        flush(4)
        p.fop(13, 4, "*", 1)
        ld(15, "dx")
        st("dx", 13)
        p.fop(14, 13, "-", 15)
        p.fconst(12, 0.995)
        p.fop(12, 12, "*", 6)
        p.fop(6, 14, "+", 12)                               # v
        if rub:
            ld(12, "bow")
            ld(13, "db")
            p.fop(12, 12, "+", 13)
            st("bow", 12)
            p.fop(5, 12, "-", 6)                            # the slip
            p.iconst(13, ABS)
            p.iop(14, 5, "AND", 13)
            ld(13, "slope")
            p.fop(14, 14, "*", 13)
            ld(13, "offset")
            p.fop(14, 14, "+", 13)
            p.fop(14, 14, "*", 14)
            p.fop(14, 14, "*", 14)
            p.fconst(13, 1.0)
            p.fop(14, 14, "MAX", 13)
            p.iconst(12, 0x7EF311C7)                        # the grip: its reciprocal, two steps
            p.iop(13, 12, "-", 14)
            p.fconst(12, 2.0)
            for _ in range(2):
                p.fop(15, 14, "*", 13)
                p.fop(15, 12, "-", 15)
                p.fop(13, 13, "*", 15)
            p.fop(15, 5, "*", 13)
            p.fconst(14, 1.0)
            p.fop(13, 14, "-", 13)
            p.ldi(12, BLOCK, 1)
            ld(14, "scn")
            p.fop(12, 12, "*", 14)
            p.fop(12, 12, "*", 13)
            p.fop(15, 15, "+", 12)
            ld(12, "on")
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
        p.stpost(4, 15)
        p.iop(8, 8, "+", 11)

    def run():
        ld(9, "n")
        p.iop(12, 9, "-", 8)
        ld(13, "left")
        p.iop(10, 12, "MIN", 13)
        p.iop(13, 13, "-", 10)
        st("left", 13)
        p.iconst(12, 1)
        p.iop(9, 9, "-", 12)
        p.lsh(13, 8, 2)
        ld(12, "base")
        p.iop(13, 13, "+", 12)
        p.seti(4, 13)
        p.loop_par(10, None, one, one=11)

        def round_():                                       # the end: its last sample before the first too
            p.sti(-1, 2, 15)
            p.iconst(8, 0)
        ld(14, "base")
        p.seti(2, 14)
        p.iop(12, 9, "+", 11)
        p.if_(8, "GE", 12, round_, kind="i")
    top = p.label("player")
    p.place(top)
    while True:
        run()
        ld(12, "left")
        p.ipass(12, 12)
        if not p.run:
            p.jump("GT", top)
            break
        if p.r[12] == 0:
            break
    for reg, w in ((4, "lp"), (6, "dy"), (7, "d"), (8, "w")):
        st(w, reg)
