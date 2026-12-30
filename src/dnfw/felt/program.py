# SPDX-License-Identifier: AGPL-3.0-or-later
"""FELT, a filter type beside stock's six (the owner, 2026-12-29: a rounder low-pass on Lowpass 4's page): felt.asm, in the DSL.

**The sound** (`dnfw.felt.design`, the owner's listening page, its defaults): stock Lowpass 4's ladder (four one-poles in a zero-delay loop, the
DC kept) with the four corners spread by R = 2.5 between neighbours, and each stage giving way on a big step: e = u - s; c = e/T held to +-1.5;
the step is T c (1 - 4/27 c^2). Scaled so its -3 dB point follows Lowpass 4's.

**Where it runs.** Stock's per-track chain jumps through two tables by the DSP's filter number (0: none, 1..6: stock's): one to set the filter up,
one to run it. FELT is number 7: both tables are copied here with an eighth entry, both bounds go from 7 to 8, and the map from the ColdFire's
filter type to that number, which holds a 0 for type 6, holds 7. Its setup is Lowpass 4's own (FREQ, the envelope, key tracking, RESO, their
smoothing, and the clearing when a track's type changes), so only the last step is ours. No instruction runs for a track on another type.

**What it reads**: Lowpass 4's record of the track, S (59 words): S[1] = G = g/(1+g), g = tan(pi f0/fs); S[14] = k, 3.4453 (RESO/127)^2.
**What it writes**: S[9..12] the four stages' states, S[5..8] the last block's G (all 0 after a change of type: then there is nothing to glide
from), S[17] and S[18] the last block's kx and kz, and the track's 32 floats in place. The states are kept divided by T.
S[17..19], S[24..26] and on by 7 are the last value, the next and the step of six coefficients of stock's Lowpass 4 loop, which doesn't run on a FELT
track. Stock's setup writes them at a strike and on the block a type change lands on, over our kx and kz, and clears S[5..12] with them: with S[5] at 0
there is no glide, so what it wrote is never read as ours. It reads none of ours (the runner's scene `felt`, REVIEW-v0.62-t20 B2, B3).

The coefficients are worked out once a block and stepped four times through it (every 8 samples, a straight line from the last block's).

The track's floats are written by DM(I4, M6): L4 = 0 and M6 = 1 as found, which stock's own filter arms rest on in the same function and none writes there
(audit report 93).

Registers: the C runtime's kept ones (R3, R5-R7, R9-R11, R13-R15) are saved in SAVE. I4 is the only index register, and it is the runtime's scratch."""

from __future__ import annotations

from ..perc.dsl import Mem, Prog, bits

N, SUB = 32, 4                       # a block, and the coefficients' steps in it
G_W, K_W, PREV_W, STATE_W = 1, 14, 5, 9      # words of S
R = 2.5
K_GAIN = 4.45 / 3.4442               # the page's k at RESO 127 over stock's
# the give: the page's SOFTNESS 55 at a peak of 0.9 is T = 0.175; a full-scale voice is 0.099 at the filter (docs/ping.md: x 1.585 x 0.0624)
T = 0.9 * 1.1 * 2.0 ** (-55 / 22) * 0.099 / 0.9
KNEE, CUBE = 1.5, 4.0 / 27.0
W_MAX = 1.5
# minimax fits, relative error: atan(G/(1-G))/G on 0..0.86 (3e-5); tan w/(1 + tan w)/w on 0..1.5 (9e-5); the corners' scale by stock's k (2.5e-4)
P_W = (1.0000288486480713, 0.9948245882987976, 0.8157885670661926, -1.5897798538208008, 7.16840124130249, -21.400754928588867, 22.40289878845215,
       -7.835052013397217)
P_G = (0.9999091625213623, -0.9932968020439148, 1.2477132081985474, -1.2216497659683228, 0.8709009885787964, -0.36218398809432983,
       0.06757532805204391)
P_C = (1.989052653312683, -1.5587573051452637, 1.430722713470459, -0.7839192152023315, 0.25026461482048035, -0.04287613555788994,
       0.003040303708985448)
SPREAD = tuple(R ** e for e in (-1.5, -0.5, 0.5, 1.5))
BIG = 0x49742400                     # 1e6: a state past it (or not a number) starts again from 0
KEPT = (3, 5, 6, 7, 9, 10, 11, 13, 14, 15)

_WORDS = ["sp", "bp", "sub", "kf", "wc"] + [f"g{i}" for i in range(4)] + [f"d{i}" for i in range(4)] + ["kx", "kz", "dkx", "dkz"]


class Layout:
    """the words at SCRATCH (L1, zeros at load): the saved registers, then _WORDS"""

    def __init__(self, at: int):
        self.at = at
        self.save = {r: at + 4 * k for k, r in enumerate(KEPT)}
        self.c = {n: at + 4 * (len(KEPT) + k) for k, n in enumerate(_WORDS)}
        self.end = at + 4 * (len(KEPT) + len(_WORDS))


def _poly(p: Prog, d: int, x: int, co, t: int) -> None:
    """Fd = co[0] + co[1] Fx + ... (Horner); Ft is used"""
    p.fconst(d, co[-1])
    for c in reversed(co[:-1]):
        p.fop(d, d, "*", x)
        p.fconst(t, c)
        p.fop(d, d, "+", t)


def _recip(p: Prog, d: int, x: int, t: int, two: int) -> None:
    """Fd = 1/Fx, Fx > 0 (perc.machines._recip_inline's seed and three steps)"""
    p.iconst(8, 0x7EF311C7)
    p.iop(d, 8, "-", x)
    p.fconst(two, 2.0)
    for _ in range(3):
        p.fop(t, x, "*", d)
        p.fop(t, two, "-", t)
        p.fop(d, d, "*", t)


def coefficients(p: Prog, L: Layout) -> None:
    """from S[1], S[14]: this block's G0..G3 (R4..R7), kx (R10) and kz (R11). I4 = S"""
    c = L.c
    p.ldi(1, K_W, 4, "k, stock's")
    p.fconst(2, 0.0)
    p.fop(1, 1, "MAX", 2)
    p.fconst(2, 3.4453125)
    p.fop(1, 1, "MIN", 2)
    _poly(p, 9, 1, P_C, 3)
    p.fconst(3, K_GAIN)
    p.fop(1, 1, "*", 3, "k, ours")
    p.st(c["kf"], 1)
    p.ldi(0, G_W, 4, "G, stock's")
    _poly(p, 2, 0, P_W, 3)
    p.fop(2, 2, "*", 0, "pi f0 / fs")
    p.fop(9, 9, "*", 2, "x the corners' scale")
    p.fconst(12, W_MAX)
    for i, m in enumerate(SPREAD):
        p.fconst(3, m)
        p.fop(0, 9, "*", 3)
        p.fop(0, 0, "MIN", 12)
        _poly(p, 4 + i, 0, P_G, 3)
        p.fop(4 + i, 4 + i, "*", 0)
    p.fop(0, 4, "*", 5)
    p.fop(0, 0, "*", 6)
    p.fop(0, 0, "*", 7)
    p.ld(1, c["kf"])
    p.fop(0, 0, "*", 1)
    p.fconst(3, 1.0)
    p.fop(0, 0, "+", 3, "1 + k G0 G1 G2 G3")
    _recip(p, 2, 0, 12, 13)
    p.fop(11, 1, "*", 2, "kz = k / that")
    p.fop(1, 1, "+", 3)
    p.fop(10, 1, "*", 2)
    p.fconst(0, 1.0 / T)
    p.fop(10, 10, "*", 0, "kx = (1 + k) / that / T")


def core(p: Prog, L: Layout) -> None:
    """one voice, one block. In: R1 = S, R12 = the 32 floats"""
    c = L.c
    p.st(c["sp"], 1)
    p.st(c["bp"], 12)
    p.seti(4, 1)
    coefficients(p, L)

    def glide():
        # the last block's G -> its kx and kz are kept too, in S's words 17 and 18
        p.fconst(12, 1.0 / SUB)
        for i in range(4):
            p.ldi(0, PREV_W + i, 4)
            p.fop(1, 4 + i, "-", 0)
            p.fop(1, 1, "*", 12)
            p.st(c[f"d{i}"], 1)
            p.st(c[f"g{i}"], 0)
        for r, n, w in ((10, "kx", 17), (11, "kz", 18)):
            p.ldi(0, w, 4)
            p.fop(1, r, "-", 0)
            p.fop(1, 1, "*", 12)
            p.st(c["d" + n], 1)
            p.st(c[n], 0)

    def start():
        p.iconst(0, 0)
        for i in range(4):
            p.st(c[f"d{i}"], 0)
            p.st(c[f"g{i}"], 4 + i)
        for r, n in ((10, "kx"), (11, "kz")):
            p.st(c["d" + n], 0)
            p.st(c[n], r)
    p.ldi(0, PREV_W, 4)
    p.ifz(0, "NE", glide, start)
    for i in range(4):
        p.sti(PREV_W + i, 4, 4 + i)
    p.sti(17, 4, 10)
    p.sti(18, 4, 11)
    for i in range(4):
        p.ldi(4 + i, STATE_W + i, 4)
    p.ld(12, c["bp"])
    p.seti(4, 12)
    p.fconst(8, CUBE)
    p.fconst(9, KNEE)

    def sub():
        for i in range(4):
            p.ld(i, c[f"g{i}"])
            p.ld(12, c[f"d{i}"])
            p.fop(i, i, "+", 12)
            p.st(c[f"g{i}"], i)
        for r, n in ((10, "kz"), (11, "kx")):                    # (the sample loop has these two the other way round from glide's)
            p.ld(r, c[n])
            p.ld(12, c["d" + n])
            p.fop(r, r, "+", 12)
            p.st(c[n], r)
        p.loop_r(15, N // SUB, sample)

    def sample():
        # what the four states alone would give at the ladder's end
        p.fop(12, 0, "*", 4)
        p.fop(12, 4, "-", 12)
        for i in (1, 2, 3):
            p.fop(12, 12, "-", 4 + i)
            p.fop(12, i, "*", 12)
            p.fop(12, 12, "+", 4 + i)
        p.fop(12, 10, "*", 12)
        p.ldi(13, 0, 4)
        p.fop(13, 11, "*", 13)
        p.fop(12, 13, "-", 12, "the ladder's input, over T")
        for i in range(4):
            s = 4 + i
            p.fop(13, 12, "-", s)
            p.fclip(13, 13, 9)
            p.fop(14, 13, "*", 13)
            p.fop(14, 14, "*", 8)
            p.fop(14, 14, "*", 13)
            p.fop(13, 13, "-", 14)
            p.fop(13, 13, "*", i)
            p.fop(12, s, "+", 13)
            p.fop(s, 12, "+", 13)
        p.fconst(13, T)
        p.fop(12, 12, "*", 13)
        p.stpost(4, 12)

    # the four steps are the outer loop's count in a word: loop() uses R0 (loaded again at each step)
    p.loop(c["sub"], SUB, sub)
    p.ld(1, c["sp"])
    p.seti(4, 1)
    p.iconst(12, 0x7FFFFFFF)
    p.iconst(13, BIG)

    def again():
        for i in range(4):
            p.iconst(4 + i, 0)
    p.iop(0, 4, "AND", 12)
    p.iop(1, 7, "AND", 12)
    p.iop(0, 0, "MAX", 1)
    p.if_(0, "GT", 13, again, kind="i")
    for i in range(4):
        p.sti(STATE_W + i, 4, 4 + i)


def run(mem: Mem, sp: int, buf: int, at: int) -> Prog:
    """the block on MEM, as the DSP does it"""
    p = Prog("run", mem=mem)
    p.fast = True
    p.r[1], p.r[12] = sp, buf
    core(p, Layout(at))
    return p


def program(at: int, back_sw: int) -> str:
    """felt.asm's text: wr_felt, the chain's eighth filter arm. BACK_SW: where stock's own arms go on"""
    L = Layout(at)
    p = Prog("emit", prefix="ft")
    p.fast = True
    p.lines += ["// felt.asm -- FELT, a filter type on Lowpass 4's page (written by scripts/gen_felt_asm.py from dnfw.felt.program).", "//",
                "// Our own code, assembled with selache's `selas` (GPL-3.0, used as a tool and never linked in).", "",
                ".SECTION/PM seg_pmco;", ""]
    p.place("wr_felt")
    for r, a in L.save.items():
        p.st(a, r)
    p.e("R8 = DM(-5, I6);", "the engine's Lowpass 4 records, as stock's own arm reads them")
    p.e("R2 = I11;", "the track's offset in them")
    p.e("R1 = R8 + R2;")
    p.e("R12 = I5;", "the track's 32 floats")
    core(p, L)
    for r, a in L.save.items():
        p.ld(r, a)
    p.e(f"JUMP {back_sw:#x};", "the chain goes on to the next track")
    return "\n".join(p.lines) + "\n"
