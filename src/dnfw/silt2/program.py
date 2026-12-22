"""SILT 2 on the DSP, in PERC's language (perc/dsl.py): the kernels equal live.py bit for bit (test_silt2_kernels.py)."""
from __future__ import annotations

from ..fascia2 import live as L2
from . import model as M

BLOCK = M.SUB
FLQ = float(L2.FLQ)

# a player's line, the words at I3. BASE: its first sample; the word before it holds its last (a read there needs no wrap)
Q_WORDS = ("d", "dd", "w", "n", "base", "c", "g", "dx", "dy", "lp", "bow", "tq", "att", "slope", "offset", "scn", "touch", "db", "on", "left",
           "k", "x0", "y0", "x1", "y1", "tap", "rough", "nl", "nli", "force")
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
            p.fabs(14, 5)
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
        p.fclip(15, 15, 12)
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
O_WORDS = ("dx", "dy", "f1", "f2", "amp", "da", "fg", "fa", "dry", "wet", "gain", "pk", "ex")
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


def mode(p) -> None:
    """model.mode_pass: a mode driven by I2 at F6, added to I1. F0, F1: its state (kept), F4, F5: its rotation"""
    p.fconst(3, FLQ)
    _flq(p, 0, 3)
    _flq(p, 1, 3)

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
        p.fclip(12, 12, 3)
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
        p.fabs(14, 14)
        p.fop(8, 8, "MAX", 14)
        p.ldpost(13, 2)
        p.fabs(13, 13)
        p.fop(9, 9, "MAX", 13)
    _over(p, one)
    p.sti(O_["amp"], 3, 0)
    p.sti(O_["pk"], 3, 8)
    p.sti(O_["ex"], 3, 9)


def _ld(p, r, w):
    p.ldi(r, Q_[w], 3)


def _st(p, w, r):
    p.sti(Q_[w], 3, r)


def _bow(p, touch: bool) -> None:
    """the bow's step over the block, and (TOUCH) how far it lies on: DB, ON. Uses R12 to R14"""
    _ld(p, 12, "bow")
    _ld(p, 13, "tq")
    p.fop(13, 13, "-", 12)
    _ld(p, 14, "att")
    p.fop(13, 13, "*", 14)
    _st(p, "db", 13)
    if touch:
        p.iconst(13, ABS)
        p.iop(12, 12, "AND", 13)
        _ld(p, 13, "touch")
        p.fop(12, 12, "*", 13)
        p.fconst(13, 1.0)
        p.fop(12, 12, "MIN", 13)
        _st(p, "on", 12)


def _round(p, nap: int) -> None:
    """model.Line.read, no drain: F14 = the line (a), F13 = through the loss, the gain and NAP all-passes (v). Uses R12, R15, I2"""
    p.fop(7, 7, "+", 2)
    p.trunc(12, 7)
    p.iop(13, 8, "-", 12)
    p.iop(13, 13, "AND", 9)
    p.lsh(13, 13, 2)
    _ld(p, 15, "base")
    p.iop(13, 13, "+", 15)
    p.seti(2, 13)
    p.iconst(15, 0)
    p.float_(12, 12, 15)
    p.fop(12, 7, "-", 12)
    p.ldi(14, -1, 2)
    p.ldi(13, 0, 2)
    p.fop(14, 14, "-", 13)
    p.fop(14, 14, "*", 12)
    p.fop(14, 13, "+", 14)
    p.fop(13, 14, "-", 4)
    p.fop(13, 13, "*", 0)
    p.fop(4, 4, "+", 13)
    _flq(p, 4, 3)
    p.fop(13, 4, "*", 1)
    for j in range(nap):
        _ld(p, 12, f"y{j}")
        p.fop(12, 13, "-", 12)
        _ld(p, 15, "k")
        p.fop(12, 15, "*", 12)
        _ld(p, 15, f"x{j}")
        p.fop(12, 12, "+", 15)
        _st(p, f"x{j}", 13)
        _st(p, f"y{j}", 12)
        p.fpass(13, 12)


def _grip(p, y: int, r: int, t: int) -> None:
    """Fr = the friction at the slip |Fy|: 1 / max(1, (|y| slope + offset)^4). Uses R12; moves Fy"""
    p.fabs(y, y)
    _ld(p, 12, "slope")
    p.fop(y, y, "*", 12)
    _ld(p, 12, "offset")
    p.fop(y, y, "+", 12)
    p.fop(y, y, "*", y)
    p.fop(y, y, "*", y)
    p.fconst(12, 1.0)
    p.fop(y, y, "MAX", 12)
    p.iconst(12, 0x7EF311C7)
    p.iop(r, 12, "-", y)
    p.fconst(12, 2.0)
    for _ in range(2):
        p.fop(t, y, "*", r)
        p.fop(t, 12, "-", t)
        p.fop(r, r, "*", t)


def _limit(p, r: int) -> None:
    """to +-2, flushed: a line's write. Uses R12"""
    p.fconst(12, 2.0)
    p.fclip(r, r, 12)
    _flq(p, r, 3)


def _runs(p, one, tap: bool = False) -> None:
    """ONE a sample over the block, in runs that stop at the line's end: R8 the write place, I4 its word, R9 the line's mask, R10, R11.
    TAP: at the tapped place's end too, and R6 + 4 R8 is the tapped word's address over the run. Neither place wraps inside a run, so the
    line's last word is written only by a run's last sample, and the copy before the first word, made at each run's end, is never old"""
    p.iconst(12, BLOCK)
    _st(p, "left", 12)
    top = p.label("line")
    p.place(top)
    while True:
        _ld(p, 9, "n")
        p.iop(12, 9, "-", 8)
        if tap:
            _ld(p, 14, "tap")
            p.iop(13, 8, "-", 14)
            p.iconst(15, 1)
            p.iop(15, 9, "-", 15)
            p.iop(13, 13, "AND", 15)                        # the tapped place
            p.iop(15, 9, "-", 13)
            p.iop(12, 12, "MIN", 15)
            p.iop(13, 13, "-", 8)
            p.lsh(13, 13, 2)
            _ld(p, 14, "base")
            p.iop(13, 13, "+", 14)
            p.ipass(6, 13)
        _ld(p, 13, "left")
        p.iop(10, 12, "MIN", 13)
        p.iop(13, 13, "-", 10)
        _st(p, "left", 13)
        p.iconst(12, 1)
        p.iop(9, 9, "-", 12)
        p.lsh(13, 8, 2)
        _ld(p, 12, "base")
        p.iop(13, 13, "+", 12)
        p.seti(4, 13)
        p.loop_par(10, None, one, one=11)
        _ld(p, 14, "base")
        p.seti(2, 14)
        p.lsh(13, 9, 2)
        p.iop(14, 14, "+", 13)
        p.seti(4, 14)
        p.ldi(15, 0, 4)
        p.sti(-1, 2, 15)                                    # the last word before the first too
        p.iop(12, 9, "+", 11)

        def round_():
            p.iconst(8, 0)
        p.if_(8, "GE", 12, round_, kind="i")
        _ld(p, 12, "left")
        p.ipass(12, 12)
        if not p.run:
            p.jump("GT", top)
            return
        if p.r[12] == 0:
            return


def _line_in(p) -> None:
    p.fconst(3, FLQ)
    for reg, w in ((0, "c"), (1, "g"), (2, "dd"), (4, "lp"), (7, "d"), (8, "w")):
        _ld(p, reg, w)


def _line_out(p) -> None:
    for reg, w in ((4, "lp"), (7, "d"), (8, "w")):
        _st(p, w, reg)


# the blocks at I1: the drive U, the noise Z, the scratch G (FIBER), the sound Y, the excitation X
U_, Z_, G_, Y_, X_ = (j * BLOCK for j in range(5))


def string(p, nap: int) -> None:
    """model.string: FIBER's line, bowed part-way along"""
    _line_in(p)
    _bow(p, True)

    def one():
        _round(p, nap)
        p.fconst(12, 0.0)
        p.fop(14, 12, "-", 14)
        p.sti(Y_, 1, 14)                                    # -a
        p.fpass(5, 13)                                      # v
        p.lsh(12, 8, 2)
        p.iop(12, 12, "+", 6)
        p.seti(2, 12)                                       # the bow's place
        _ld(p, 12, "bow")
        _ld(p, 13, "db")
        p.fop(12, 12, "+", 13)
        _st(p, "bow", 12)
        p.fop(15, 12, "-", 5)
        p.ldi(14, 0, 2)
        p.fop(15, 15, "+", 14)                              # the slip
        p.sti(X_, 1, 15)                                    # (kept there while the friction needs the registers)
        p.fabs(14, 15)
        _ld(p, 12, "slope")
        p.fop(14, 14, "*", 12)
        _ld(p, 12, "offset")
        p.fop(14, 14, "+", 12)
        p.fop(14, 14, "*", 14)
        p.fop(14, 14, "*", 14)
        p.fconst(12, 1.0)
        p.fop(14, 14, "MAX", 12)
        p.iconst(12, 0x7EF311C7)
        p.iop(13, 12, "-", 14)
        p.fconst(12, 2.0)
        for _ in range(2):
            p.fop(15, 14, "*", 13)
            p.fop(15, 12, "-", 15)
            p.fop(13, 13, "*", 15)
        _ld(p, 12, "rough")
        p.ldi(14, Z_, 1)
        p.fop(14, 12, "*", 14)
        p.fconst(12, 1.0)
        p.fop(14, 12, "+", 14)
        p.fop(13, 13, "*", 14)                              # q
        p.fop(14, 13, "MIN", 12)
        p.ldi(15, X_, 1)
        p.fop(15, 15, "*", 14)
        p.fop(13, 12, "-", 13)
        p.ldi(14, G_, 1)
        _ld(p, 12, "scn")
        p.fop(14, 14, "*", 12)
        p.fop(14, 14, "*", 13)
        p.fop(15, 15, "+", 14)
        _ld(p, 12, "on")
        p.fop(15, 15, "*", 12)
        p.ldi(14, U_, 1)
        p.fop(15, 15, "+", 14)                              # what the friction and the strike push in
        p.sti(X_, 1, 15)
        p.ldi(14, 0, 2)
        p.fop(14, 14, "-", 15)
        p.fconst(12, 2.0)
        p.fclip(14, 14, 12)
        _flq(p, 14, 3)
        p.sti(0, 2, 14)
        p.fop(15, 5, "+", 15)
        p.fclip(15, 15, 12)
        _flq(p, 15, 3)
        p.stpost(4, 15)
        p.ldpost(12, 1)                                     # (on to the next sample)
        p.iop(8, 8, "+", 11)
    _runs(p, one, True)
    _line_out(p)


def elastic(p, skin: bool, rub: bool) -> None:
    """model.elastic: SKIN's line (SKIN: through its ceiling) or FLUID's"""
    _line_in(p)
    for w in ("dy", "x0", "y0", "x1", "y1"):
        _ld(p, 12, w)
        _flq(p, 12, 3)
        _st(p, w, 12)
    if rub:
        _bow(p, False)

    def one():
        _round(p, 2)
        p.sti(Y_, 1, 14)
        _ld(p, 12, "dx")
        _st(p, "dx", 13)
        p.fop(13, 13, "-", 12)
        _ld(p, 12, "dy")
        p.fconst(14, 0.995)
        p.fop(12, 14, "*", 12)
        p.fop(6, 13, "+", 12)
        _st(p, "dy", 6)
        if skin:
            _ld(p, 12, "nl")
            p.fop(12, 6, "*", 12)
            p.fconst(13, -float(L2.SOFT_TOP))
            p.fop(12, 12, "MAX", 13)
            p.fconst(13, float(L2.SOFT_TOP))
            p.fop(12, 12, "MIN", 13)
            p.fop(13, 12, "*", 12)
            p.fconst(14, float(L2.SOFT_C[3]))
            for x in L2.SOFT_C[2::-1]:
                p.fop(14, 14, "*", 13)
                p.fconst(15, float(x))
                p.fop(14, 14, "+", 15)
            p.fop(14, 12, "*", 14)
            _ld(p, 12, "nli")
            p.fop(6, 14, "*", 12)
        if rub:
            _ld(p, 12, "bow")
            _ld(p, 13, "db")
            p.fop(12, 12, "+", 13)
            _st(p, "bow", 12)
            p.fconst(13, 0.5)
            p.fop(13, 13, "*", 6)
            p.fop(5, 12, "-", 13)
            p.fpass(14, 5)
            _grip(p, 14, 13, 15)
            _ld(p, 12, "force")
            p.fop(15, 12, "*", 5)
            p.fop(15, 15, "*", 13)
            p.fconst(12, 1.0)
            p.fop(13, 12, "-", 13)
            _ld(p, 12, "scn")
            p.ldi(14, Z_, 1)
            p.fop(14, 12, "*", 14)
            p.fop(14, 14, "*", 13)
            p.fop(15, 15, "+", 14)
            p.ldi(14, U_, 1)
            p.fop(15, 14, "+", 15)
        else:
            p.ldi(15, U_, 1)
        p.sti(X_, 1, 15)
        p.fop(15, 6, "+", 15)
        _limit(p, 15)
        p.stpost(4, 15)
        p.ldpost(12, 1)
        p.iop(8, 8, "+", 11)
    _runs(p, one)
    _line_out(p)


# ---- the small passes: their numbers in registers (the block's set-up puts them there), their blocks at I1, I2 ----
def noise(p) -> None:
    """model.Rng.bi over a block, to I1. R0: the state (kept). Uses R8 to R15"""
    p.iconst(8, 0)
    p.fconst(9, 4.656612873077393e-10)

    def one():
        for n in (13, -17, 5):
            p.lsh(12, 0, n)
            p.xor(0, 0, 12, 13)
        p.float_(14, 0, 8)
        p.fop(14, 14, "*", 9)
        p.stpost(1, 14)
    _over(p, one)


def arch(p) -> None:
    """model.arch, added to I1. F0: x, F1: its step, F2: four times the height"""
    p.fconst(3, 1.0)
    p.iconst(9, 0)

    def one():
        p.fop(12, 3, "-", 0)
        p.fop(12, 0, "*", 12)
        p.fop(12, 12, "MAX", 9)
        p.fop(12, 2, "*", 12)
        p.ldi(13, 0, 1)
        p.fop(13, 13, "+", 12)
        p.stpost(1, 13)
        p.fop(0, 0, "+", 1)
    _over(p, one)


def mix(p) -> None:
    """model.mix: I1 = I1 x F0 + I2 x F1"""
    def one():
        p.ldi(4, 0, 1)
        p.ldpost(5, 2)
        p.fop(8, 0, "*", 4)
        p.fop(12, 1, "*", 5)
        p.fop(13, 8, "+", 12)
        p.stpost(1, 13)
    _over(p, one)


def hiss(p, dry: bool) -> None:
    """model.Voice.hiss: I1 the sound, I2 the noise. F0: the slow part (kept), F1: its rate, F2: the gain"""
    p.fconst(3, FLQ)
    _flq(p, 0, 3)

    def one():
        p.ldpost(12, 2)
        p.fop(13, 12, "-", 0)
        p.fop(13, 13, "*", 1)
        p.fop(0, 0, "+", 13)
        if dry:
            p.fop(13, 12, "-", 0)
            p.fop(13, 2, "*", 13)
        else:
            p.fop(13, 2, "*", 0)
        p.ldi(14, 0, 1)
        p.fop(14, 14, "+", 13)
        p.stpost(1, 14)
    _over(p, one)


def bridge(p) -> None:
    """model.bridge at I1. F0: h, F1: hx (both kept), F2: k"""
    p.fconst(3, FLQ)
    _flq(p, 0, 3)

    def one():
        p.ldi(12, 0, 1)
        p.fop(13, 0, "+", 12)
        p.fop(13, 13, "-", 1)
        p.fop(0, 2, "*", 13)
        p.fpass(1, 12)
        p.stpost(1, 0)
    _over(p, one)


def opened(p) -> None:
    """model.opened at I1, the noise at I2. F0, F1: s1, s2 (kept), F2: sa, F4: sg, F5: hs. F6: the peak"""
    p.fconst(3, FLQ)
    _flq(p, 0, 3)
    _flq(p, 1, 3)
    p.iconst(6, 0)
    p.fconst(7, 2.0)
    p.fconst(8, 2.2)
    p.iconst(9, ABS)

    def one():
        p.ldi(12, 0, 1)
        p.fop(12, 12, "-", 1)
        p.fop(12, 4, "*", 12)
        p.fop(12, 0, "+", 12)
        p.fop(12, 2, "*", 12)                               # v1
        p.fop(13, 4, "*", 12)
        p.fop(13, 1, "+", 13)                               # v2
        p.fop(12, 7, "*", 12)
        p.fop(0, 12, "-", 0)
        p.fop(14, 7, "*", 13)
        p.fop(1, 14, "-", 1)
        p.fop(13, 8, "*", 13)
        p.ldpost(14, 2)
        p.fop(14, 5, "*", 14)
        p.fop(13, 13, "+", 14)
        p.stpost(1, 13)
        p.iop(13, 13, "AND", 9)
        p.fop(6, 6, "MAX", 13)
    _over(p, one)


def steps(p) -> None:
    """model.steps: the noise at I2, held, to I1. F0: the value, R1: its count (both kept), R2: how long"""
    p.fconst(3, 1.4)

    def one():
        p.ldpost(12, 2)
        p.iop(9, 1, "-", 11)
        p.ipass(1, 9)

        def new():
            p.fop(0, 3, "*", 12)
            p.ipass(1, 2)
        p.ifz(1, "LE", new)
        p.stpost(1, 0)
    _over(p, one)


def _draw(p) -> None:
    """F14 = model.Rng.u: R0 the state, R8 = 0, F9 = 2^-31, F7 = 0.5. Uses R12, R13"""
    for n in (13, -17, 5):
        p.lsh(12, 0, n)
        p.xor(0, 0, 12, 13)
    p.float_(14, 0, 8)
    p.fop(14, 14, "*", 9)
    p.fop(14, 7, "*", 14)
    p.fop(14, 14, "+", 7)


def _draws(p) -> None:
    p.iconst(8, 0)
    p.fconst(9, 4.656612873077393e-10)
    p.fconst(7, 0.5)


def strew(p, z: int = BLOCK) -> None:
    """model.strew: the strike at I2, the noise Z words on; X to I1. R0: the random state (kept), F1: GO, F2: GA. R6: the grains"""
    _draws(p)
    p.iconst(6, 0)
    p.fconst(3, 0.08)

    def one():
        _draw(p)
        p.ldi(15, 0, 2)
        p.fop(15, 3, "*", 15)

        def grain():
            p.ldi(12, z, 2)
            p.iconst(13, ABS)
            p.iop(12, 12, "AND", 13)
            p.fconst(13, 0.7)
            p.fop(12, 13, "*", 12)
            p.fconst(13, 0.3)
            p.fop(12, 13, "+", 12)
            p.fop(12, 2, "*", 12)
            p.fop(15, 15, "+", 12)
            p.iop(12, 11, "+", 6)
            p.ipass(6, 12)
        p.if_(14, "LT", 1, grain)
        p.ldpost(12, 2)
        p.stpost(1, 15)
    _over(p, one)


def cloud(p) -> None:
    """model.cloud: added to I1, the noise at I2. R0: the random state, F1: its level, F2: its slow noise (all kept); at I3: NEAR, UP, DOWN,
    K, G"""
    p.fconst(3, FLQ)
    _flq(p, 1, 3)
    _flq(p, 2, 3)
    _draws(p)
    p.ldi(3, 0, 3)
    p.ldi(4, 2, 3)
    p.ldi(5, 3, 3)
    p.ldi(6, 4, 3)

    def one():
        _draw(p)

        def near():
            p.ldi(12, 1, 3)
            p.fop(1, 1, "+", 12)
            p.fconst(12, 1.5)
            p.fop(1, 1, "MIN", 12)
        p.if_(14, "LT", 3, near)
        p.fop(1, 1, "*", 4)
        p.ldpost(12, 2)
        p.fop(12, 12, "-", 2)
        p.fop(12, 12, "*", 5)
        p.fop(2, 2, "+", 12)
        p.fop(12, 6, "*", 2)
        p.fop(12, 12, "*", 1)
        p.ldi(13, 0, 1)
        p.fop(13, 13, "+", 12)
        p.stpost(1, 13)
    _over(p, one)


def clear(p) -> None:
    p.fconst(0, 0.0)
    _over(p, lambda: p.stpost(1, 0))


def scaled(p) -> None:
    """model.scaled: I1 = I2 x F0"""
    def one():
        p.ldpost(4, 2)
        p.fop(8, 0, "*", 4)
        p.stpost(1, 8)
    _over(p, one)


def grit(p) -> None:
    """model.grit: I1 += I2 x F0 over R10 samples"""
    def one():
        p.ldpost(4, 2)
        p.fop(12, 0, "*", 4)
        p.ldi(8, 0, 1)
        p.fop(8, 8, "+", 12)
        p.stpost(1, 8)
    p.loop_par(10, None, one, one=11)


def peak(p) -> None:
    """model.peak of I2, to F0"""
    p.iconst(0, 0)
    p.iconst(9, ABS)

    def one():
        p.ldpost(8, 2)
        p.iop(8, 8, "AND", 9)
        p.fop(0, 0, "MAX", 8)
    _over(p, one)


def product(p) -> None:
    """model.product: I1 += I2 x (the block after I1) x F0"""
    def one():
        p.ldpost(4, 2)
        p.ldi(1, BLOCK, 1)
        p.fop(12, 1, "*", 4)
        p.fop(12, 12, "*", 0)
        p.ldi(8, 0, 1)
        p.fop(8, 8, "+", 12)
        p.stpost(1, 8)
    _over(p, one)
