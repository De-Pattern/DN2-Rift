"""FASCIA 2's DSP program, in PERC's two-backend DSL (the same calls are the assembly text and, run in Python, its
exact model). In progress (2026-12-21): the modes' two block kernels, the engine's inner loops.

A body that is not fed back is run mode by mode over the block, not sample by sample over the modes: the sums are made
in the same order (mode 0, 1, ... into each sample), so the result is the same bit for bit, and each mode keeps its
state and coefficients in registers for the 32 samples.

  mode_ring   the exciter is silent: y = a1 y1 - a2 y2. Four instructions a sample.
  mode_drive  the exciter sounds:    y = (a1 y1 - a2 y2) + b x. Seven.

Each takes: I1 = I2 = the block's sums (32 words, added to in place), I3 = this mode's words a1, a2, b, y1, y2;
mode_drive also I4 = the exciter's 32 samples. Both leave y1, y2 flushed under FLOOR and held at SAT, once a block.
"""
from __future__ import annotations

from ..perc.dsl import Prog
from .live import BLOCK, FLOOR, SAT

A1, A2, B, Y1, Y2 = range(5)               # a mode's words
MODE_WORDS = 5
UNROLL = 4
assert BLOCK % UNROLL == 0 and UNROLL % 2 == 0


def _bound(p: Prog, reg: int) -> None:
    """live.fl(live.sat(y)) on the state, once a block: |y| <= SAT, and 0 under FLOOR. Uses F5, F6, F7."""
    p.fconst(5, float(SAT))
    p.fop(reg, reg, "MIN", 5)
    p.fconst(6, -float(SAT))
    p.fop(reg, reg, "MAX", 6)
    p.fconst(5, float(FLOOR))
    p.fconst(6, -float(FLOOR))

    def small():
        p.if_(reg, "GT", 6, lambda: p.fconst(reg, 0.0))
    p.if_(reg, "LT", 5, small)


def _load(p: Prog) -> None:
    p.ldi(0, A1, 3)
    p.ldi(1, A2, 3)
    p.ldi(4, Y1, 3)
    p.ldi(5, Y2, 3)
    p.fop(12, 1, "*", 5, "a2 y[n-2]")


def _save(p: Prog, prev: int) -> None:
    """y1 is F4; y2, the sample before it, F[prev]"""
    p.fpass(11, prev)
    _bound(p, 4)
    p.sti(Y1, 3, 4)
    _bound(p, 11)
    p.sti(Y2, 3, 11)


def mode_ring(p: Prog) -> None:
    _load(p)

    def four():
        for i in range(UNROLL):
            u, un = (12, 13) if i % 2 == 0 else (13, 12)
            if i == UNROLL - 1:
                p.fpass(14, 4, "y[n-1], kept for y2")
            p.par(("*", 8, 0, 4), ("ld", 9, 1))                 # a1 y[n-1]; the sum so far
            p.par(("*", un, 1, 4))                              # a2 y[n-1], for the next sample
            p.fop(4, 8, "-", u)                                 # y[n]
            p.fop(9, 9, "+", 4)
            p.stpost(2, 9)
    p.loop_par(2, BLOCK // UNROLL, four, one=3)
    _save(p, 14)


def mode_drive(p: Prog) -> None:
    _load(p)
    p.ldi(15, B, 3)

    def four():
        for i in range(UNROLL):
            u, un = (12, 13) if i % 2 == 0 else (13, 12)
            if i == UNROLL - 1:
                p.fpass(14, 4)
            p.ldpost(6, 4, "x[n]")
            p.par(("*", 8, 0, 4), ("ld", 9, 1))
            p.par(("*", un, 1, 4))
            p.fop(4, 8, "-", u)
            p.fop(6, 15, "*", 6)
            p.fop(4, 4, "+", 6)
            p.fop(9, 9, "+", 4)
            p.stpost(2, 9)
    p.loop_par(2, BLOCK // UNROLL, four, one=3)
    _save(p, 14)



# -- the fed-back bodies: every mode at every sample --------------------------------------------------------------
def sample_modes(p: Prog, n: int, bow: bool) -> None:
    """One sample of N modes: live.Modes.tick_bow, or with BOW False tick (G is then b).
    In: F7 = the input (bowed: x[n] - x[n-2]); I1 = the coefficients, a1, g, a2 (bowed: and phi) a mode; I3 = I2 = the
    states, y1, y2 a mode (read through I3, written through I2). Each pointer ends past its array.
    Out: F9 = the sum; bowed, F10 = the velocity at the contact."""
    p.fconst(9, 0.0)
    if bow:
        p.fconst(10, 0.0)

    def one():
        p.ldpost(4, 3, "y1")
        p.ldpost(0, 1, "a1")
        p.par(("*", 8, 0, 4), ("ld", 1, 1))             # a1 y1; g
        p.par(("*", 11, 1, 7), ("ld", 2, 1))            # g x; a2
        p.ldpost(5, 3, "y2")
        p.fop(12, 2, "*", 5)
        p.fop(12, 8, "-", 12)
        p.fop(5, 12, "+", 11, "y[n]")
        if bow:
            p.par(("+", 9, 9, 5), ("ld", 6, 1))         # the sum; phi
        else:
            p.fop(9, 9, "+", 5)
        p.stpost(2, 5)
        p.stpost(2, 4)
        if bow:
            p.fop(6, 6, "*", 5)
            p.fop(10, 10, "+", 6)
    p.loop_r(13, n, one, one=14)
