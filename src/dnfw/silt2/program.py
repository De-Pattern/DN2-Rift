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


# the voice's end, the words at I3
O_WORDS = ("dx", "dy", "f1", "f2", "amp", "da", "fg", "fa", "dry", "wet", "gain", "pk", "ex",
           "m00", "m01", "cr0", "ci0", "g0", "m10", "m11", "cr1", "ci1", "g1", "m20", "m21", "cr2", "ci2", "g2")
O_ = {n: i for i, n in enumerate(O_WORDS)}


def _over(p, body) -> None:
    p.loop_par(10, BLOCK, body, one=11)


def _load(p, words, *regs) -> None:
    for r, w in regs:
        p.ldi(r, words[w], 3)


def _flq(p, r: int, c: int) -> None:
    p.fop(r, r, "+", c)
    p.fop(r, r, "-", c)



def drain(p) -> None:
    """Y without its offset. I1: Y (R9 its address, kept). F4 dx, F5 dy"""
    p.fconst(3, FLQ)
    _load(p, O_, (4, "dx"), (5, "dy"))
    _flq(p, 5, 3)
    p.fconst(6, M.DC_R)
    p.fpass(12, 5)                                          # held in the multifunctions' places: F12 dy

    def one():
        p.ldi(8, 0, 1)
        p.fop(13, 6, "*", 12)
        p.fop(14, 8, "-", 4)
        p.fpass(4, 8)
        p.fop(12, 14, "+", 13)
        p.stpost(1, 12)
    _over(p, one)
    p.sti(O_["dx"], 3, 4)
    p.sti(O_["dy"], 3, 12)


def body(p, j: int) -> None:
    """a body mode, driven by the copy B and added to Y. I1: Y; I2: B"""
    p.fconst(3, FLQ)
    _load(p, O_, (8, f"m{j}0"), (9, f"m{j}1"), (4, f"cr{j}"), (5, f"ci{j}"), (6, f"g{j}"))
    _flq(p, 8, 3)
    _flq(p, 9, 3)
    p.fpass(0, 8)
    p.fpass(1, 9)

    def one():
        p.fop(8, 0, "*", 4)
        p.fop(12, 1, "*", 5)
        p.par(("*", 9, 0, 5), ("-", 8, 8, 12), ("ld", 2, 2))
        p.fop(12, 2, "*", 6)
        p.par(("*", 13, 1, 4), ("+", 0, 8, 12))
        p.fop(1, 9, "+", 13)
        p.ldi(14, 0, 1)
        p.fop(14, 14, "+", 1)
        p.stpost(1, 14)
    _over(p, one)
    p.sti(O_[f"m{j}0"], 3, 0)
    p.sti(O_[f"m{j}1"], 3, 1)


def form(p) -> None:
    """FORM's band. I1: Y"""
    p.fconst(3, FLQ)
    _load(p, O_, (8, "f1"), (9, "f2"), (4, "fg"), (5, "fa"), (6, "dry"), (7, "wet"))
    _flq(p, 8, 3)
    _flq(p, 9, 3)
    p.fconst(2, 2.0)

    def one():
        p.ldi(0, 0, 1)
        p.fop(12, 0, "-", 9)
        p.fop(12, 4, "*", 12)
        p.fop(12, 8, "+", 12)
        p.fop(1, 5, "*", 12)                                # v1
        p.fop(13, 1, "*", 4)
        p.fop(13, 9, "+", 13)                               # v2
        p.fop(12, 2, "*", 1)
        p.fop(8, 12, "-", 8)
        p.fop(13, 2, "*", 13)
        p.fop(9, 13, "-", 9)
        p.fop(12, 0, "*", 6)
        p.fop(13, 1, "*", 7)
        p.fop(12, 12, "+", 13)
        p.stpost(1, 12)
    _over(p, one)
    p.sti(O_["f1"], 3, 8)
    p.sti(O_["f2"], 3, 9)


def ceiling(p) -> None:
    """the ceiling (fascia2.live.soft) and the fade, the block's peaks to PK and EX. I1: Y; I2: X"""
    _load(p, O_, (0, "amp"), (1, "da"), (2, "gain"))
    for r, x in zip((4, 5, 6, 7), L2.SOFT_C):
        p.fconst(r, float(x))
    p.iconst(8, 0)
    p.iconst(9, 0)
    p.fconst(3, float(L2.SOFT_TOP))

    def one():
        p.fop(0, 0, "+", 1)
        p.ldi(12, 0, 1)
        p.fop(12, 2, "*", 12)
        p.fconst(13, -float(L2.SOFT_TOP))
        p.fop(12, 12, "MAX", 13)
        p.fop(12, 12, "MIN", 3)
        p.fop(13, 12, "*", 12)
        p.fop(14, 7, "*", 13)
        p.fop(14, 14, "+", 6)
        p.fop(14, 14, "*", 13)
        p.fop(14, 14, "+", 5)
        p.fop(14, 14, "*", 13)
        p.fop(14, 14, "+", 4)
        p.fop(14, 12, "*", 14)
        p.fop(14, 14, "*", 0)
        p.stpost(1, 14)
        p.iconst(12, ABS)
        p.iop(14, 14, "AND", 12)
        p.fop(8, 8, "MAX", 14)
        p.ldpost(13, 2)
        p.iop(13, 13, "AND", 12)
        p.fop(9, 9, "MAX", 13)
    _over(p, one)
    p.sti(O_["amp"], 3, 0)
    p.sti(O_["pk"], 3, 8)
    p.sti(O_["ex"], 3, 9)
