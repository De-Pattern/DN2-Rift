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

import contextlib
import struct

import numpy as np

from ..fascia import live as L1
from ..fascia import program as FP_
from ..fascia.program import E, Fn, Kc, Mv, ab, cosp, exp2, fi, frac, mn, mx, recip, rsqrt, sin_t, sinp
from ..perc.dsl import Prog, bits, s32
from . import live as LV
from . import model as M
from .live import BLOCK, FLOOR, SAT

F = np.float32

A1, A2, B, Y1, Y2, FQ, TR, LR = range(8)   # a mode's words; FQ its frequency, TR 2 r, LR its ratio's log2
MODE_WORDS = 8
MODE_MOVES = (0, 3, 4)                     # A1 (a retune), Y1, Y2: all that a ringing block writes of them
UNROLL = 8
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


# The kernels (2026-12-25; 5 and 8 instructions a sample until then, the same sums in the same order). In: I3 = the mode's words, I1 = the sums
# read, I2 = the sums written, driven I4 = the input (alone: no transfer through I4 beside a compute, dsl.par; I0, I3, I5 are never moved). A sample's store waits for the next
# one's second multiply, the last one's for the loop's own count.
def mode_ring(p: Prog) -> None:
    _load(p)

    def some():
        for i in range(UNROLL):
            p.par(("*", 8, 0, 4), ("ld", 9, 1))                 # a1 y[n-1]; the sum so far
            if i == UNROLL - 1:
                p.fpass(14, 4, "y[n-1], kept for y2")
            p.par(("*", 12, 1, 4), ("-", 4, 8, 12), *([("st", 2, 10)] if i else []))       # a2 y[n-1], for the next; y[n]; the sum before's store
            p.fop(10, 9, "+", 4)
    p.loop_par(15, BLOCK // UNROLL, some, one=11, tail=("st", 2, 10))
    _save(p, 14)


def mode_drive(p: Prog) -> None:
    _load(p)
    p.ldi(2, B, 3)

    def some():
        for i in range(UNROLL):
            p.ldpost(5, 4, "x[n]")
            p.par(("*", 8, 0, 4), ("ld", 9, 1))                 # a1 y[n-1]; the sum so far
            p.par(("*", 13, 2, 5), ("-", 8, 8, 12))             # b x[n]; a1 y1 - a2 y2
            if i == UNROLL - 1:
                p.fpass(14, 4)
            p.par(("*", 12, 1, 4), ("+", 4, 8, 13), *([("st", 2, 10)] if i else []))       # a2 y[n-1]; y[n]
            p.fop(10, 9, "+", 4)
    p.loop_par(15, BLOCK // UNROLL, some, one=11, tail=("st", 2, 10))
    _save(p, 14)


# -- the fed-back bodies: every mode at every sample --------------------------------------------------------------
def sample_modes(p: Prog, n: int | None, bow: bool) -> None:
    """One sample of N modes: live.Modes.tick_bow, or with BOW False tick (G is then b).
    In: F7 = the input (bowed: x[n] - x[n-2]); I1 = the coefficients, a1, g, a2 (bowed: and phi) a mode; I4 = the states, y2, y1
    a mode; I2 = the word BEFORE them (written: junk). N None: the count, not 0, is in R3.
    Out: F9 = the sum; bowed, F10 = the velocity at the contact. All of R0..R15 but R7 are used.
    A mode's sums run beside the next one's loads (2026-12-22; 15 instructions a mode before, 18 bowed): y = (a1 y1 - a2 y2) + g x and
    the sums in the same order as before. No transfer through I4 beside a compute (dsl.par)."""
    for r in (8, 9, 10, 12, 13, 14, 15) if bow else (8, 9, 12, 13, 14):
        p.fconst(r, 0.0)                                             # (no mode before the first: its sums add 0)
    if bow:
        p.fconst(6, 0.0)

    def one():
        p.ldpost(5, 4, "y2")
        p.ldpost(4, 4, "y1")
        p.par(("-", 8, 8, 13), ("ld", 0, 1))                         # the mode before: a1 y1 - a2 y2; a1
        p.par(("*", 8, 0, 4), ("+", 14, 8, 12), ("ld", 1, 1))        # a1 y1; the mode before: y; g
        p.par(("*", 12, 1, 7), ("+", 9, 9, 14), ("ld", 2, 1))        # g x; the sum; a2
        if bow:
            p.par(("*", 15, 6, 14), ("ld", 6, 1))                    # the mode before: phi y; phi
            p.par(("*", 13, 2, 5), ("+", 10, 10, 15), ("st", 2, 14)) # a2 y2; the velocity; the mode before: its y1
        else:
            p.par(("*", 13, 2, 5), ("st", 2, 14))
    p.loop_par(3, n, one, one=11, tail=("st", 2, 4))                 # y2 = the y1 it had
    p.fop(8, 8, "-", 13)
    p.fop(14, 8, "+", 12)
    p.par(("+", 9, 9, 14), ("st", 2, 14))
    if bow:
        p.fop(15, 6, "*", 14)
        p.fop(10, 10, "+", 15)


# -- the voice: a struck or plucked BAR, TINE or MODAL with FDBK at 0 (live.Voice.by_block) ------------------------
YL_CLEARED = True               # 0.62-t15 (the auditor's F137): False: a retrigger's strike block, cut by the deadline, was a line from the OLD note's level: a click
GRAINS = True                              # DUST on a held note past its strike: a loop of its own, the same draws and samples (False: the whole exciter a sample, to 0.62-t18)
MET_LINE = True                            # a block the deadline cut ends in a line (0.62-t15), not a halving
NMODES, NCOUP = 12, 8                      # a body's modes at most; each of COUPLED's two sets
KNOBS = tuple(c for c in LV.CONTROLS if c not in LV.CHOICES)
MALLET, HAMMER, PLUCK, BOW, BLOW, DUST = range(6)
assert M.EXCITERS == ("MALLET", "HAMMER", "PLUCK", "BOW", "BLOW", "DUST")
BAR, TINE, STRING, TUBE, MODAL, COUPLED = range(6)
assert M.BODIES == ("BAR", "TINE", "STRING", "TUBE", "MODAL", "COUPLED")
INTERVALS = (7, 12, 19, 24, 5, 4, 3)       # the sympathetic string's (live._build), by SPRD
LINE2, PICK = 4 * LV.GUIDE_MAX, 8 * LV.GUIDE_MAX      # its line, and the pick's comb, past the string's
_BARS = (LV.BAR_TUNED_L, LV.VIBE_L, LV.BAR_FREE_L)
NBAR = len(LV.VIBE_L)
NMAT = len(M.MATERIALS)
assert all(len(t) == NBAR for t in _BARS) and NBAR <= NMODES <= 2 * NCOUP and all(len(LV.MATL_L[m]) >= NMODES for m in M.MATERIALS)
# the tables (words): the bars' and the materials' log2 ratios, 1 / (1 + 0.15 i), the exciters' gains into each body
TAB = {"BARS": 0, "MATL": 3 * NBAR}
TAB["ROLL"] = TAB["MATL"] + NMAT * NMODES
TAB["GAIN"] = TAB["ROLL"] + NMODES
PRES_SHARE, = {v[1] for v in M.BLOW_P.values()}      # (every body's the same)
NGAIN = 16                                           # a power of two (Gen.point)
T_STRUCK, T_PLUCK, T_BOW, T_BLOW, T_P0, T_DUST, T_REED, T_FB, T_BV, T_BU, T_BD, T_LK = range(12)      # GAIN's row for a body: into it struck and
# plucked, out of it bowed and blown, the breath's pressure at rest, a DUST grain's push, the reed's push, the feedback's gain,
# the bow's speed, its slip at PRES 127 and what PRES 0 adds (M.BOW_V, BOW_U)
TAB["IVAL"] = TAB["GAIN"] + NGAIN * len(M.BODIES)
TABLE_WORDS = TAB["IVAL"] + len(INTERVALS)

# a line's words (live.Guide): LAP the mask its reads are ANDed with, 0 until it has been written once round. live's apx is
# always the last lp x loss, and its sx the last apy: not kept
GUIDE = ("n", "i", "lap", "bright", "loss", "ap", "st", "lp", "apy", "sy")
G_N, G_I, G_LAP, G_BRIGHT, G_LOSS, G_AP, G_ST, G_LP, G_APY, G_SY = range(len(GUIDE))
STATE = ("t", "released", "done", "quiet", "exct", "body", "rng", "nm", "amp", "atk", "rel", "contact", "rebound", "noise_n",
         "c_inc", "c_gain", "n_inv", "n_gain", "pick_k", "pick_lp", "in_gain", "bark", "char_g", "char_n", "out_g", "fold_s",
         "trem_ph", "wander", "dc_x", "dc_y", "peak", "lpg", "vel", "line", "sym", "pn", "pi", "plap", "xend", "driven",
         "fb", "fb2", "fbh", "fb_g", "fb_lv", "dust_g", "g1", "g2", "bvel", "mvel", "bx1", "bx2", "bow_d", "out_mul", "og", "lvh",
         "light",                          # read by the strike alone (live.Voice's: fewer modes, one string), kept to be seen
         "yl",                             # the last sample out: a block the frame's deadline meets fades from it (guard.DL_ALL)
         # the late feedback (live.LATE): on; the note's f0, 1 / its tube's time and its body's gain (sum of amp x T60), kept by the strike for a FDBK
         # turned up later (its other words: SHARED)
         "tf", "tb_f", "tb_ti", "tb_gs",
         *[g + x for g in "gh" for x in GUIDE])
WORK = ("note", "semis", "matl", "f0", "dec_inv", "hard", "damp", "pos", "m", "ta", "tc", "tn", "cnt", "ip1", "mp", "f", "ti",
        "am", "h", "s", "c", "r", "x", "y", "y2", "sn", "loud", "e3", "cl", "mul", "nz", "jp", "tt", "dec", "hz", "per", "ln", "left", "seg",
        "lnw", "lna", "lni", "lno", "gat", "hat", "mb", "fb0", "fed", "bowed", "pc", "ps", "mn", "top", "lo", "vb", "bw_a", "bw_g", "pb", "vv",
        "fb_in", "fb_out", "xg", "cg", "cg2", "cx", "x0", "gs", "cs", "gx", "gy", "reed", "air", "og_d", "late", "rl")
# the late feedback's words in those of a driven voice's (never both): the tube's gain in, half the body's inverse gain, f0 / 110; the body's
# last peak; the delay: length, place, lap mask; the block's gain into the body and beside it
SHARED = {"tb_in": "fb", "tb_na": "fb2", "tb_rel": "fbh", "tb_lv": "bvel", "tb_d": "mvel", "tb_i": "bx1", "tb_lap": "bx2", "tb_out": "fb_out", "tb_mix": "fb_in"}
# MORPH live (live.MORPH_LIVE), in the string's guide words, which a body of modes never has: the note's material, and where MORPH stood when its modes
# were last set
SHARED.update({"mt": "gn", "mo": "gi"})
# a body of modes, this block: more of its modes than A1, Y1 and Y2 was written (a strike, MORPH moved), so slot.carry takes them whole. In a string's
# word that is not carried for such a body
SHARED.update({"full": "glap"})


def k(x) -> Kc:
    return Kc(float(F(x)))


def _soft(g) -> None:
    """live.soft: F15 to F15, with F12..F14"""
    p = g.p

    def body():
        p.fconst(12, -float(LV.SOFT_TOP))
        p.fop(15, 15, "MAX", 12)
        p.fconst(12, float(LV.SOFT_TOP))
        p.fop(15, 15, "MIN", 12)
        p.fop(14, 15, "*", 15)
        p.fconst(13, float(LV.SOFT_C[3]))
        for x in LV.SOFT_C[2::-1]:
            p.fop(13, 13, "*", 14)
            p.fconst(12, float(x))
            p.fop(13, 13, "+", 12)
        p.fop(15, 15, "*", 13)
    FP_._leaf(p, "f2soft", body)


FP_.LEAF["f2soft"] = _soft


def soft(x) -> E:
    return Fn("f2soft", x)


def tables_bytes() -> bytes:
    v = [x for t in _BARS for x in t] + [x for m in M.MATERIALS for x in LV.MATL_L[m][:NMODES]]
    v += [recip_c(F(1.0) + F(0.15) * F(i)) for i in range(NMODES)]
    for b in M.BODIES:
        v += [*LV.IN_GAIN[b], LV.DRIVEN_OUT[b], LV.DRIVEN_OUT_BLOW[b], F(M.BLOW_P["TUBE" if b == "TUBE" else "REST"][0]), LV.DUST_IN[b],
              F(M.BLOW_X[b]), LV.FB_PUSH[b], F(M.BOW_V[b]), F(M.BOW_U[b][1]), F(F(M.BOW_U[b][0]) - F(M.BOW_U[b][1])), LV.LATE_K[b], *[F(0.0)] * (NGAIN - 12)]
    v += [F(x / 12.0) for x in INTERVALS]
    assert len(v) == TABLE_WORDS
    return struct.pack(f"<{TABLE_WORDS}I", *[bits(float(x)) for x in v])


def recip_c(x):
    return F(L1.recip(x))


TUBE_WORDS = MODE_WORDS * LV.LATE_N


RETS = 31                                       # the routines' return words (FASCIA 1's 28 until the late feedback)


class Layout:
    """absolute words: the voice's state, the modes, the knobs, the block's work; to be placed in L1 by the walk"""

    def __init__(self, at: int, tables: int, sin: int):
        self.tables, self.sin = tables, sin
        self.C = {}
        self.base = at
        for name in STATE:
            self.C[name] = at
            at += 4
        self.modes = at
        at += 4 * MODE_WORDS * 2 * NCOUP              # (COUPLED: its second set after the first)
        self.back = at                                # COUPLED: body 2's last block, after its modes (slot.carry takes it too)
        at += 4 * BLOCK
        self.state_end = at
        for name in WORK + tuple("q_" + c for c in KNOBS):
            self.C[name] = at
            at += 4
        self.C.update({a: self.C[b] for a, b in SHARED.items()})
        self.xs, self.sums = at, at + 4 * BLOCK
        self.cf = at + 8 * BLOCK                 # the fed-back bodies' packed coefficients and states, both sets (sample_modes)
        self.ys = self.cf + 16 * (NMODES + NCOUP) + 8       # (the word before them is written: sample_modes)
        self.rets = self.ys + 8 * (NMODES + NCOUP)               # the routines' return words (Gen.rt)
        self.end = self.rets + 4 * RETS


class V2(FP_.Gen):
    """FASCIA's expression compiler, every word absolute; the pointers I1, I2, I4 for the kernels, I3 for tables"""
    RETS = RETS

    def c(self, n) -> Mv:
        return Mv("a", self.L.C[n])

    def i(self, n) -> Mv:
        return Mv("a", self.L.C[n], isint=True)

    def q(self, n) -> Mv:
        return Mv("a", self.L.C["q_" + n])

    def md(self, w: int) -> Mv:
        return Mv("i", 4, w)

    # the voice's own generator (live.XS), its word absolute
    # facts: int words that a stretch of code is only reached with, so that its tests on them are settled when it is generated.
    # {word's address: its value, or None for "not 0"}; run mode checks each against memory
    facts: dict = {}

    @contextlib.contextmanager
    def given(self, tag: str, **words):
        """the code made inside is reached only with these int words so; TAG names its own copies of routines (rtg)"""
        if self.p.run:
            for n, v in words.items():
                now = s32(self.p.mem.get(self.L.C[n]))
                assert (now != 0) if v is None else (now == v), (tag, n, now, v)
        was, wast = self.facts, self.tag
        self.facts, self.tag = {**was, **{self.L.C[n]: v for n, v in words.items()}}, wast + tag
        try:
            yield
        finally:
            self.facts, self.tag = was, wast
    tag = ""

    def rtg(self, name: str, body) -> None:
        """rt, a copy for the facts in hand (but nm's: TAG does not say it, so both kinds of body share the copy)"""
        facts, tag = {a: v for a, v in self.facts.items() if a != self.L.C["nm"]}, self.tag

        def with_facts():
            was = self.facts, self.tag
            self.facts, self.tag = facts, tag
            body()
            self.facts, self.tag = was
        self.rt(name + tag, with_facts)

    def icmp(self, m: Mv, cond: str, v: int, then, else_=None) -> None:
        known = self.facts.get(m.a, False) if m.kind == "a" else False
        if known is False or (known is None and (v != 0 or cond not in ("EQ", "NE"))):
            return super().icmp(m, cond, v, then, else_)
        x = 1 if known is None else known
        take = then if {"EQ": x == v, "NE": x != v, "LT": x < v, "LE": x <= v, "GT": x > v, "GE": x >= v}[cond] else else_
        if take is not None:
            take()

    def draw(self, dst: str, u01: bool = False) -> None:
        p, at = self.p, self.L.C["rng"]
        p.ld(15, at)
        for sh in (13, -17, 5):
            p.lsh(14, 15, sh)
            p.xor(15, 15, 14, 13)
        p.st(at, 15)
        if u01:
            p.lsh(15, 15, -8)
        p.iconst(12, -24 if u01 else -31)
        p.float_(15, 15, 12)
        p.st(self.L.C[dst], 15)

    def trunc_to(self, n: str, e: E, lo: int | None = None) -> None:
        p = self.p
        self.ev(e, 0)
        p.trunc(0, 0)
        if lo is not None:
            p.iconst(1, lo)
            p.iop(0, 0, "MAX", 1)
        p.st(self.L.C[n], 0)

    def point(self, ireg: int, base: int, word: str | None = None, stride: int = 0) -> None:
        """Ireg = BASE + STRIDE bytes (a power of two) x the int WORD"""
        p = self.p
        assert stride & (stride - 1) == 0, stride
        p.iconst(12, base)
        if word is not None:
            p.ld(11, self.L.C[word])
            p.lsh(11, 11, stride.bit_length() - 1)
            p.iop(12, 11, "+", 12)
        p.seti(ireg, 12)

    def flush(self, n: str) -> None:
        """live.fl on a word"""
        x = self.c(n)
        self.cmp(ab(x), "LT", k(FLOOR), lambda: self.fz(x))

    # -- note-on: live.Voice.__init__ ------------------------------------------------------------------------------
    def strike(self) -> None:
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i
        self.set(c("f0"), mn(mx(k(440.0) * exp2(((c("note") + c("semis")) - k(69.0)) * k(1.0 / 12.0)), k(8.0)), k(12000.0)))
        for n in ("t", "released", "done", "quiet"):
            self.iset(i(n), 0)
        if YL_CLEARED and not p.run:               # (the auditor's F137) a new note has no last sample: its strike block, cut, is silence
            p.iconst(0, 0)
            p.st(C["yl"], 0)
        self.set(c("s"), mx(q("DEC"), k(1e-6)))
        self.set(c("dec"), k(0.08) + k(12.0) * (c("s") * (c("s") * rsqrt(c("s")))))
        self.set(c("dec_inv"), recip(c("dec")))
        self.iset(i("pn"), 0)
        self.on_line(lambda: self.rt("f2_lines", self.lines), lambda: self.icmp(
            i("body"), "EQ", TINE, lambda: self.rt("f2_tine", self.tine), self.sets))
        self.iset(i("driven"), 0)
        if LV.LATE:
            self.iset(i("tf"), 0)
            p.ld(0, C["f0"])
            p.st(C["tb_f"], 0)
            self.set(c("tb_ti"), recip(mx(k(0.6), c("dec"))))

        def drive():
            self.iset(i("driven"), 1)
            self.icmp(i("nm"), "NE", 0, self.bowed)
        self.icmp(i("exct"), "GT", PLUCK, lambda: (
            self.iset(i("pn"), 0), self.icmp(i("exct"), "NE", DUST, drive)))        # (no comb: it is struck nowhere)
        v = c("vel")
        self.set(c("hard"), q("HARD") * ((k(0.5) + (k(0.5) * q("VEL")) * v) + k(0.5) * (k(1.0) - q("VEL"))))
        self.trunc_to("contact", k(M.RATE * 0.004) * exp2(c("hard") * k(np.log2(0.15 / 4.0))), 4)
        n = fi(i("contact"))
        self.set(c("c_inc"), recip(n) * k(0.5))
        self.set(c("c_gain"), v * recip(k(0.72) * n))
        self.trunc_to("rebound", k(2.2) * n)
        self.trunc_to("noise_n", k(M.RATE) * (k(0.020) - k(0.019) * q("HARD")))
        # the exciter's last sample; a string's or tube's comb holds it for its own length more
        self.icmp(i("exct"), "EQ", HAMMER, lambda: p.ld(13, C["rebound"]),
                  lambda: self.icmp(i("exct"), "EQ", PLUCK, lambda: p.ld(13, C["noise_n"]), lambda: p.ld(13, C["contact"])))
        p.ld(12, C["pn"])
        p.iop(13, 12, "+", 13)
        p.st(C["xend"], 13)
        self.icmp(i("exct"), "GT", PLUCK, lambda: self.iset(i("xend"), 0))
        nn = mx(fi(i("noise_n")), k(1.0))
        self.set(c("n_inv"), recip(nn))
        self.set(c("n_gain"), k(4.0) * rsqrt(nn))
        self.set(c("pick_k"), k(0.1) + k(0.9) * q("HARD"))
        for n_ in ("pick_lp", "lpg", "peak", "wander", "dc_x", "dc_y", "trem_ph",
                   "fb", "fb2", "fbh", "bvel", "mvel", "bx1", "bx2"):
            self.fz(c(n_))
        self.set(c("atk"), recip(mx(k(1.0), k(M.RATE * 0.25) * (q("ATK") * q("ATK")))))
        self.set(c("rel"), exp2(Kc(float(LV.K_T60)) * recip(k(0.02) + k(4.0) * (q("REL") * q("REL")))))
        self.set(c("amp"), k(1.0))
        self.cmp(q("ATK"), "GT", k(0.0), lambda: self.fz(c("amp")))
        self.set(c("char_g"), k(1.0) + k(8.0) * (q("CHAR") * q("CHAR")))
        self.set(c("char_n"), k(1.0))
        self.cmp(q("CHAR"), "GT", k(0.0), lambda: self.set(c("char_n"), recip(soft(c("char_g")))))
        self.set(c("out_g"), q("LEV") * k(0.5 / 0.787))
        self.set(c("fold_s"), (k(1.0) + k(6.0) * q("FOLD")) * k(0.25))
        self.set(c("bark"), k(2.0) * q("POS") + k(0.2))
        self.point(3, L.tables + 4 * TAB["GAIN"], "body", 4 * NGAIN)
        self.set(c("in_gain"), k(1.0))
        self.set(c("out_mul"), k(1.0))

        def out():
            self.icmp(i("exct"), "EQ", BOW, lambda: p.ldi(0, T_BOW, 3), lambda: p.ldi(0, T_BLOW, 3))
            p.st(C["out_mul"], 0)

        def into():
            self.icmp(i("exct"), "EQ", PLUCK, lambda: p.ldi(0, T_PLUCK, 3), lambda: p.ldi(0, T_STRUCK, 3))
            p.st(C["in_gain"], 0)

            def short():                       # a hard strike on a line (M.LINE_CONTACT)
                self.set(c("s"), fi(i("contact")) * k(1.0 / M.LINE_CONTACT))
                self.set(c("in_gain"), c("in_gain") * mn(c("s") * rsqrt(c("s")), k(1.0)))
            self.icmp(i("nm"), "EQ", 0, lambda: self.icmp(i("exct"), "LE", HAMMER, short))
        self.icmp(i("driven"), "NE", 0, out, into)

        # FDBK's push (live.Voice: fb_g)
        self.point(3, L.tables + 4 * TAB["GAIN"], "body", 4 * NGAIN)
        p.ldi(0, T_FB, 3)
        p.st(C["y"], 0)
        p.ldi(0, T_DUST, 3)
        p.st(C["x"], 0)
        self.set(c("s"), recip(c("in_gain") * c("out_mul")))
        self.set(c("fb_g"), c("y") * c("s"))
        self.set(c("dust_g"), (c("vel") * c("x")) * c("s"))
        self.fz(c("fb_lv"))
        self.fz(c("lvh"))
        self.set(c("og"), c("out_mul"))

    def sets(self) -> None:
        """the modes of a BAR or MODAL, or COUPLED's two sets"""
        c, q = self.c, self.q
        self.p.ld(0, self.L.C["matl"])
        self.p.st(self.L.C["mt"], 0)
        self.set(c("mo"), q("MORPH"))
        self.set(c("fb0"), c("f0"))
        self.word_is("mb", self.L.modes)
        self.rt("f2_modal", self.modal)
        if LV.LATE:
            self.set(c("tb_gs"), c("gs"))
        gain = lambda n: self.set(c(n), Kc(float(LV.COUP_G)) * recip(c("gs")))         # live.coup_gain

        def second():
            self.set(c("fb0"), c("f0") * exp2((q("SPRD") - k(0.5)) * k(2.0)))
            self.word_is("mb", self.L.modes + 4 * MODE_WORDS * NCOUP)
            gain("g1")
            self.rt("f2_modal", self.modal)
            gain("g2")
            self.point(4, self.L.back)
            self.p.fconst(5, 0.0)
            self.p.loop_r(10, BLOCK, lambda: self.p.stpost(4, 5), one=11)
        self.icmp(self.i("body"), "EQ", COUPLED, second)

    def both(self, name: str, body) -> None:
        """BODY for each mode of every set, as routine NAME"""
        def run():
            self.rt(name, lambda: self.each_mode(body))
        self.word_is("mb", self.L.modes)
        run()
        self.icmp(self.i("body"), "EQ", COUPLED, lambda: (self.word_is("mb", self.L.modes + 4 * MODE_WORDS * NCOUP), run()))

    def bowed(self) -> None:
        """live.Modes: B becomes bow_g, LR (the mode's amplitude since coef) phi; the first set alone is bowed"""
        c, md = self.c, self.md
        self.word_is("mb", self.L.modes)
        self.set(c("lo"), k(1e9))
        self.set(c("top"), k(1e-9))
        self.each_mode(lambda: (self.set(c("lo"), mn(c("lo"), md(FQ))), self.set(c("top"), mx(c("top"), ab(md(LR))))))
        self.set(c("top"), recip(c("top")))

        def one():
            self.set(c("x"), c("lo") * recip(md(FQ)))
            self.set(md(B), (md(LR) * k(0.5 * M.BOW_DRIVE)) * c("x"))
            self.set(md(LR), (md(LR) * c("top")) * c("x"))
        self.each_mode(one)

    def each_mode(self, body) -> None:
        """BODY for each of the voice's modes, I4 on its words, ip1 = its number from 1 as a float"""
        p, C, L = self.p, self.L.C, self.L
        p.ld(0, C["mb"])
        p.st(C["mp"], 0)
        self.fz(self.c("ip1"))
        # the count held to 1..NMODES whatever the word says: a bad one must not lock the DSP
        p.ld(0, C["nm"])
        p.iconst(1, 1)
        p.iop(0, 0, "MAX", 1)
        p.iconst(1, NMODES)
        p.iop(0, 0, "MIN", 1)
        p.st(C["cnt"], 0)
        top = p.label("mode")
        p.place(top)
        while True:
            self.set(self.c("ip1"), self.c("ip1") + k(1.0))
            p.ld(12, C["mp"])
            p.seti(4, 12)
            body()
            p.ld(13, C["mp"])
            p.iconst(12, 4 * MODE_WORDS)
            p.iop(13, 12, "+", 13)
            p.st(C["mp"], 13)
            p.ld(0, C["cnt"])
            p.iconst(12, 1)
            p.iop(0, 0, "-", 12)
            p.st(C["cnt"], 0)
            if not p.run:
                p.jump("NE", top)
                return
            if p.r[0] == 0:
                return

    def coef(self) -> None:
        """live.mode_coefs(f, ti, am) into the mode at I4, its state 0"""
        c, md = self.c, self.md
        self.set(c("h"), mn(md(FQ), k(0.45 * M.RATE)) * Kc(float(LV.H_SCALE)))
        self.set(c("s"), sinp(c("h")))
        self.set(c("c"), cosp(c("h")))
        self.set(c("r"), exp2(Kc(float(LV.K_T60)) * c("ti")))
        self.set(md(TR), k(2.0) * c("r"))
        self.set(md(A1), md(TR) * (k(1.0) - k(2.0) * (c("s") * c("s"))))
        self.set(md(A2), c("r") * c("r"))
        self.set(md(B), c("am") * ((k(2.0) * c("s")) * c("c")))
        self.set(md(LR), c("am"))                                    # (its ratio has served)
        self.fz(md(Y1))
        self.fz(md(Y2))

    def count(self, full: int, light: int) -> None:
        self.icmp(self.i("light"), "NE", 0, lambda: self.iset(self.i("nm"), light), lambda: self.iset(self.i("nm"), full))

    def materials(self) -> None:
        """ta, tc: the log2 ratios of the note's material and of the next"""
        p, C = self.p, self.L.C
        assert NMODES == 12
        for word, step in (("ta", 0), ("tc", 1)):
            p.ld(13, C["mt"])
            if step:
                p.iconst(12, 1)
                p.iop(13, 12, "+", 13)
                p.iconst(12, NMAT)
                p.if_(13, "GE", 12, lambda: p.iconst(13, 0), kind="i")
            p.lsh(12, 13, 5)                                         # x 48 bytes
            p.lsh(13, 13, 4)
            p.iop(13, 12, "+", 13)
            p.iconst(12, self.L.tables + 4 * TAB["MATL"])
            p.iop(13, 12, "+", 13)
            p.st(C[word], 13)

    def entry(self, word: str, dst: str) -> None:
        """DST = the table's word at WORD, WORD on to the next"""
        p, C = self.p, self.L.C
        p.ld(12, C[word])
        p.seti(3, 12)
        p.ldi(0, 0, 3)
        p.st(C[dst], 0)
        p.ld(13, C[word])
        p.iconst(12, 4)
        p.iop(13, 12, "+", 13)
        p.st(C[word], 13)

    def morph(self) -> None:
        """live._morph_block, MORPH moved: every mode of every set on by its part of the way, then the retune"""
        c, q, md, L = self.c, self.q, self.md, self.L
        self.set(c("m"), q("MORPH") - c("mo"))
        self.set(c("mo"), q("MORPH"))
        self.iset(self.i("full"), 1)

        def one():
            self.entry("ta", "x")
            self.entry("tc", "y")
            self.set(md(FQ), md(FQ) * exp2(c("m") * (c("y") - c("x"))))

        def run():
            self.rt("f2_morph1", lambda: (self.materials(), self.each_mode(one)))
        self.word_is("mb", L.modes)
        run()
        self.icmp(self.i("body"), "EQ", COUPLED, lambda: (self.word_is("mb", L.modes + 4 * MODE_WORDS * NCOUP), run()))
        self.rt("f2_retune", self.retune)

    def modal(self) -> None:
        """live._ratios and _mode_set: BAR and MODAL"""
        p, C, L, c, q, md = self.p, self.L.C, self.L, self.c, self.q, self.md
        T = L.tables

        def bar():
            self.count(NBAR, 4)
            p.iconst(0, T + 4 * TAB["BARS"])
            p.st(C["ta"], 0)
            self.set(c("m"), q("GEOM") * k(2.0))

            def free():
                p.iconst(0, T + 4 * (TAB["BARS"] + NBAR))
                p.st(C["ta"], 0)
                self.set(c("m"), (q("GEOM") - k(0.5)) * k(2.0))
            self.cmp(q("GEOM"), "GE", k(0.5), free)
            p.ld(13, C["ta"])
            p.iconst(12, 4 * NBAR)
            p.iop(13, 12, "+", 13)
            p.st(C["tc"], 13)

        def material():
            self.icmp(self.i("body"), "EQ", COUPLED, lambda: self.count(NCOUP, 4), lambda: self.count(NMODES, 6))
            self.set(c("m"), q("MORPH"))
            self.materials()
        self.icmp(self.i("body"), "EQ", BAR, bar, material)

        entry = self.entry

        def freq():
            entry("ta", "x")
            entry("tc", "y")
            self.set(md(LR), c("x") + c("m") * (c("y") - c("x")))
            self.draw("nz")
            self.set(md(FQ), (c("fb0") * exp2(md(LR))) * (k(1.0) + (c("nz") * k(0.02)) * q("VARY")))
        self.each_mode(freq)
        self.set(c("damp"), (k(0.3) + k(2.5) * (k(1.0) - q("DAMP"))) * k(0.5))
        self.set(c("pos"), k(0.03) + k(0.47) * q("POS"))
        p.iconst(0, T + 4 * TAB["ROLL"])
        p.st(C["ta"], 0)

        self.fz(c("gs"))

        def level():
            self.set(c("ti"), c("dec_inv") * exp2(c("damp") * md(LR)))
            self.set(c("am"), ab(sin_t(frac((c("ip1") * c("pos")) * k(0.5)))) * k(0.85) + k(0.15))
            entry("ta", "x")
            self.draw("nz")
            self.set(c("am"), (c("am") * c("x")) * (k(1.0) + (c("nz") * k(0.3)) * q("VARY")))
            self.set(c("gs"), c("gs") + c("am") * recip(c("ti")))
            self.rt("f2_coef", self.coef)
        self.each_mode(level)

    def tine(self) -> None:
        """live._build's TINE: the tine's three modes, the tonebar's two"""
        c, q, md = self.c, self.q, self.md
        ratios = [float(F(r)) for r in (*M.TINE_RATIOS, *M.TONEBAR_RATIOS)]
        decays = [float(F(1.0 / x)) for x in (1.2, 0.12, 0.05, 1.6, 0.6)]
        amps = [k(1.0), k(0.35) * (k(0.3) + q("GEOM")), k(0.2) * q("GEOM"), k(0.5), k(0.15)]
        assert len(ratios) == 5
        self.iset(self.i("nm"), 5)
        for j in range(5):
            self.point(4, self.L.modes + 4 * MODE_WORDS * j)
            self.set(md(FQ), c("f0") * Kc(ratios[j]))
            self.set(c("ti"), c("dec_inv") * Kc(decays[j]))
            self.set(c("am"), amps[j])
            if LV.LATE:
                self.set(c("tb_gs"), (c("tb_gs") if j else k(0.0)) + c("am") * recip(c("ti")))
            self.rt("f2_coef", self.coef)

    # -- STRING and TUBE: live.Guide, the lines in DDR at the word `line` ----------------------------------------------
    def on_line(self, then, else_) -> None:
        i = self.i
        self.icmp(i("body"), "EQ", STRING, then, lambda: self.icmp(i("body"), "EQ", TUBE, then, else_))

    def guide_on(self) -> None:
        """live.Guide.__init__ at the frequency `hz`, its words at `lnw`; `per` 1 or 0.5 (a TUBE's half period)"""
        p, C, c, q, md = self.p, self.L.C, self.c, self.q, self.md
        p.ld(12, C["lnw"])
        p.seti(4, 12)
        self.cmp(c("hz"), "LT", k(LV.GUIDE_MIN_HZ), lambda: self.set(c("hz"), c("hz") * k(2.0)))
        self.set(c("x"), ((k(M.RATE) * recip(c("hz"))) * c("per") - k(1.5)) - q("GEOM") * k(0.6))
        self.trunc_to("sn", c("x"), 2)
        p.ld(0, C["sn"])
        p.iconst(1, LV.GUIDE_MAX - 2)
        p.iop(0, 0, "MIN", 1)
        p.st(C["sn"], 0)
        p.sti(G_N, 4, 0)
        self.set(c("y"), mn(mx(c("x") - fi(self.i("sn")), k(0.0)), k(0.999)))
        self.set(md(G_AP), (k(1.0) - c("y")) * recip(k(1.0) + c("y")))
        self.set(md(G_ST), (q("GEOM") * k(-1.0)) * k(0.6))
        self.set(md(G_LOSS), c("r"))
        self.set(md(G_BRIGHT), k(0.15) + k(0.85) * q("DAMP"))
        p.iconst(0, 0)
        for w_ in (G_I, G_LAP, G_LP, G_APY, G_SY):
            p.sti(w_, 4, 0)

    def word_is(self, word: str, v: int) -> None:
        self.p.iconst(0, v)
        self.p.st(self.L.C[word], 0)

    def lines(self) -> None:
        """live._build: STRING, TUBE"""
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i
        self.iset(i("nm"), 0)
        self.set(c("r"), exp2(k(-3.0 * np.log2(10.0)) * recip(c("dec") * c("f0"))))
        self.set(c("per"), k(1.0))
        self.icmp(i("body"), "EQ", TUBE, lambda: (self.set(c("per"), k(0.5)), self.set(c("r"), c("r") * k(-1.0))))
        self.set(c("hz"), c("f0"))
        self.word_is("lnw", C["gn"])
        self.rt("f2_guide", self.guide_on)
        self.iset(i("sym"), 0)

        def second():
            self.iset(i("sym"), 1)
            self.trunc_to("sn", q("SPRD") * k(6.99))
            self.point(3, L.tables + 4 * TAB["IVAL"], "sn", 4)
            p.ldi(0, 0, 3)
            p.st(C["x"], 0)
            self.set(c("hz"), c("f0") * exp2(c("x")))
            self.word_is("lnw", C["hn"])
            self.rt("f2_guide", self.guide_on)
        self.icmp(i("body"), "EQ", STRING, lambda: self.icmp(i("light"), "EQ", 0, lambda: self.cmp(q("COUP"), "GT", k(0.0), second)))
        self.trunc_to("pn", (k(M.RATE) * recip(c("f0"))) * (k(0.05) + k(0.45) * q("POS")), 1)
        p.ld(13, C["pn"])
        p.iconst(12, 1)
        p.iop(13, 12, "+", 13)
        p.iconst(12, LV.PICK_MAX)
        p.iop(13, 13, "MIN", 12)
        p.st(C["pn"], 13)
        self.iset(i("pi"), 0)
        self.iset(i("plap"), 0)
        self.trunc_to("bow_d", fi(i("gn")) * (k(0.05) + k(0.45) * q("POS")), 2)

    def on_word(self, at: int, idx: str) -> None:
        """I4 = the line's base + AT + 4 x the int IDX"""
        p, C = self.p, self.L.C
        p.ld(11, C[idx])
        p.lsh(11, 11, 2)
        p.ld(12, C["line"])
        p.iop(12, 11, "+", 12)
        if at:
            p.iconst(11, at)
            p.iop(12, 11, "+", 12)
        p.seti(4, 12)

    def step(self, idx: str, n: str, lap: str, on: int = 1) -> None:
        """IDX one on; at N back to 0, LAP set to ON"""
        p, C = self.p, self.L.C
        p.ld(13, C[idx])
        p.iconst(12, 1)
        p.iop(13, 12, "+", 13)
        p.st(C[idx], 13)
        p.ld(12, C[n])
        p.if_(13, "EQ", 12, lambda: (self.iset(self.i(idx), 0), self.iset(self.i(lap), on)), kind="i")

    def comb(self) -> None:
        """x less the exciter PN samples ago"""
        p, C, c = self.p, self.L.C, self.c
        self.on_word(PICK, "pi")
        self.fz(c("ln"))
        self.icmp(self.i("plap"), "NE", 0, lambda: (p.ldi(0, 0, 4), p.st(C["ln"], 0)))
        p.ld(0, C["x"])
        p.sti(0, 4, 0)
        self.set(c("x"), c("x") - c("ln"))
        self.step("pi", "pn", "plap")

    def held_line(self) -> None:
        """the line's words at I3: R13 its length, R12 its place"""
        p = self.p
        # the length held to 2..GUIDE_MAX and the place to 0..length - 1 whatever the words say: a bad one must neither
        # lock the DSP nor write outside the line
        p.ldi(13, G_N, 3)
        p.iconst(8, 2)
        p.iop(13, 13, "MAX", 8)
        p.iconst(8, LV.GUIDE_MAX)
        p.iop(13, 13, "MIN", 8)
        p.sti(G_N, 3, 13)
        p.ldi(12, G_I, 3)
        p.iconst(8, 0)
        p.iop(12, 12, "MAX", 8)
        p.iconst(8, 1)
        p.iop(8, 13, "-", 8)
        p.iop(12, 12, "MIN", 8)
        p.sti(G_I, 3, 12)

    def guide_run(self) -> None:
        """live.Guide.tick over the block, in registers: the words at `lnw`, its line at `line` + `lna` bytes, the input at
        `lni`, the line's end to `lno` (which may be the input), `left` samples. In runs that stop at the line's end, so the loop has no
        wrap to ask for."""
        p, C = self.p, self.L.C

        def run():
            p.ld(12, C["lnw"])
            p.seti(3, 12)
            self.held_line()
            p.iop(8, 13, "-", 12)
            p.ld(9, C["left"])
            p.iop(8, 8, "MIN", 9)
            p.st(C["seg"], 8)
            p.iop(9, 9, "-", 8)
            p.st(C["left"], 9)
            p.lsh(12, 12, 2)
            p.ld(13, C["line"])
            p.iop(13, 13, "+", 12)
            p.ld(12, C["lna"])
            p.iop(13, 13, "+", 12)
            p.seti(4, 13)
            for ireg, word in ((1, "lni"), (2, "lno")):
                p.ld(12, C[word])
                p.seti(ireg, 12)
            for reg, w_ in ((0, G_BRIGHT), (1, G_LOSS), (2, G_AP), (3, G_ST), (7, G_LP), (8, G_APY), (12, G_SY), (9, G_LAP)):
                p.ldi(reg, w_, 3)
            p.fconst(4, float(LV.FLQ))
            p.fconst(5, -float(SAT))
            p.fconst(6, float(SAT))
            p.ld(10, C["seg"])

            def one():
                p.ldi(15, 0, 4)
                p.iop(15, 15, "AND", 9)                      # the line's end (0 on the first lap)
                p.fop(13, 15, "-", 7)
                p.fop(13, 0, "*", 13)
                p.fop(13, 7, "+", 13)
                p.fop(13, 13, "+", 4)
                p.fop(14, 7, "*", 1)                         # the last lp x loss
                p.fop(7, 13, "-", 4)                         # lp
                p.fop(13, 7, "*", 1)
                p.fop(13, 13, "-", 8)
                p.fop(13, 2, "*", 13)
                p.fop(13, 13, "+", 14)
                p.fop(13, 13, "+", 4)
                p.fop(13, 13, "-", 4)                        # the first all-pass (apy)
                p.fop(14, 13, "-", 12)
                p.fop(14, 3, "*", 14)
                p.fop(14, 14, "+", 8)
                p.fop(14, 14, "+", 4)
                p.fop(12, 14, "-", 4)                        # the second (sy)
                p.fpass(8, 13)
                p.ldpost(14, 1)
                p.fop(14, 12, "+", 14)
                p.fop(14, 14, "MAX", 5)
                p.fop(14, 14, "MIN", 6)
                p.stpost(4, 14)
                p.stpost(2, 15)
            p.loop_r(10, None, one, one=11)
            for reg, w_ in ((7, G_LP), (8, G_APY), (12, G_SY)):
                p.sti(w_, 3, reg)
            p.ld(8, C["seg"])
            p.lsh(9, 8, 2)
            for word in ("lni", "lno"):
                p.ld(12, C[word])
                p.iop(12, 12, "+", 9)
                p.st(C[word], 12)
            p.ldi(12, G_I, 3)
            p.iop(12, 12, "+", 8)
            p.ldi(13, G_N, 3)

            def round_():
                p.iconst(12, 0)
                p.iconst(13, -1)
                p.sti(G_LAP, 3, 13)
            p.if_(12, "GE", 13, round_, kind="i")
            p.sti(G_I, 3, 12)
        top = p.label("line")
        p.place(top)
        while True:
            run()
            p.ld(0, C["left"])
            p.ipass(0, 0)
            if not p.run:
                p.jump("GT", top)
                return
            if p.r[0] == 0:
                return

    def string(self) -> None:
        """the sums: the string's or tube's line, and the sympathetic string's, driven by it and never the other way"""
        p, C, L, q = self.p, self.L.C, self.L, self.q

        def over(a, b, body):
            self.point(1, a)
            self.point(2, b)
            p.loop_par(10, BLOCK, body, one=11)

        def guide(g, at, x, y):
            for word, v in (("lnw", C[g + "n"]), ("lna", at), ("lni", x), ("lno", y)):
                self.word_is(word, v)
            self.word_is("left", BLOCK)
            self.rt("f2_line", self.guide_run)
        guide("g", 0, L.xs, L.sums)

        def second():
            p.fconst(4, float(F(0.05)))
            over(L.sums, L.xs, lambda: (p.ldpost(0, 1), p.fop(0, 4, "*", 0), p.stpost(2, 0)))
            guide("h", LINE2, L.xs, L.xs)
            self.ev(k(0.3) * q("COUP"), 4)
            self.point(4, L.xs)
            over(L.sums, L.sums, lambda: (p.ldpost(1, 4), p.fop(1, 4, "*", 1), p.ldpost(0, 1), p.fop(0, 0, "+", 1), p.stpost(2, 0)))
        self.icmp(self.i("sym"), "NE", 0, second)

    # -- FDBK struck or plucked: the late loop (live.LATE) ------------------------------------------------------------
    def late_on(self) -> None:
        """live._build_late: on the block FDBK is first up (the note's first, or one it is turned up on)"""
        p, C, L, c, i, md = self.p, self.L.C, self.L, self.c, self.i, self.md
        self.iset(i("tf"), 1)
        for j in range(LV.LATE_N):
            p.ld(12, C["rl"])
            p.iconst(13, 4 * MODE_WORDS * j)
            p.iop(12, 12, "+", 13)
            p.seti(4, 12)
            self.set(md(FQ), c("tb_f") * Kc(float(LV.LATE_HARM[j])))
            self.set(c("ti"), c("tb_ti") * Kc(float(LV.LATE_T[j])))
            self.set(c("am"), Kc(float(LV.LATE_AMP[j])))
            self.set(c("gx"), (c("gx") if j else k(0.0)) + c("am") * recip(c("ti")))
            self.rt("f2_coef", self.coef)
        assert all(a > 0 for a in LV.LATE_AMP)
        self.set(c("tb_in"), recip(c("gx") * Kc(float(LV.PK))) * k(2.0))
        self.icmp(
            i("nm"), "EQ", 0, lambda: self.set(c("tb_na"), k(0.05)), lambda: self.set(c("tb_na"), recip(c("tb_gs") * Kc(float(LV.PK)))))
        self.set(c("tb_na"), k(0.5) * c("tb_na"))
        self.set(c("tb_rel"), c("tb_f") * k(1.0 / 110.0))
        self.set(c("x"), c("tb_f") * k((BLOCK - 0.5) / M.RATE) - Kc(float(LV.LATE_PH)))
        self.set(c("y"), Kc(float(LV.LATE_PH)))

        def turns():
            self.trunc_to("sn", c("x"))
            p.ld(13, C["sn"])
            p.iconst(12, 1)
            p.iop(13, 13, "+", 12)
            p.st(C["sn"], 13)
            self.set(c("y"), Kc(float(LV.LATE_PH)) + fi(i("sn")))
        self.cmp(c("x"), "GT", k(0.0), turns)
        self.trunc_to("tb_d", (c("y") * k(M.RATE)) * recip(c("tb_f")) + k(0.5))
        self.fz(c("tb_lv"))
        self.iset(i("tb_i"), 0)
        self.iset(i("tb_lap"), 0)

    def ring(self, buf: int, store: bool) -> None:
        """the block at BUF from the delay (0 where it has not been written since the note began), or into it there, and its place on"""
        p, C = self.p, self.L.C
        # the length held to BLOCK..LATE_MAX and the place inside it whatever the words say (held_line)
        p.ld(13, C["tb_d"])
        p.iconst(8, BLOCK)
        p.iop(13, 13, "MAX", 8)
        p.iconst(8, LV.LATE_MAX)
        p.iop(13, 13, "MIN", 8)
        p.ld(12, C["tb_i"])
        p.iconst(8, 0)
        p.iop(12, 12, "MAX", 8)
        p.iconst(8, 1)
        p.iop(8, 13, "-", 8)
        p.iop(12, 12, "MIN", 8)
        p.iop(10, 13, "-", 12)
        p.iconst(8, BLOCK)
        p.iop(10, 10, "MIN", 8)                                  # to the line's end, or the block
        p.iop(7, 8, "-", 10)                                     # and what is left, from its start
        if store:
            p.st(C["tb_d"], 13)
            p.iop(9, 12, "+", 8)
            p.st(C["tb_i"], 9)

            def back():
                p.iop(9, 9, "-", 13)
                p.st(C["tb_i"], 9)
                p.iconst(9, -1)
                p.st(C["tb_lap"], 9)
            p.if_(9, "GE", 13, back, kind="i")
        p.lsh(12, 12, 2)
        p.ld(13, C["rl"])                                        # the tube's words, then the delay, in the voice's own slot (L2, played in place)
        p.iconst(8, 4 * TUBE_WORDS)
        p.iop(13, 13, "+", 8)
        p.iop(12, 12, "+", 13)
        src, dst = (2, 4) if store else (4, 2)
        p.seti(4, 12)
        p.iconst(12, buf)
        p.seti(2, 12)
        p.ld(9, C["tb_lap"])

        def one():
            p.ldpost(0, src)
            if not store:
                p.iop(0, 0, "AND", 9)
            p.stpost(dst, 0)
        p.loop_r(10, None, one, one=11)

        def rest():
            p.seti(4, 13)
            p.iconst(9, -1)
            p.ipass(10, 7)
            p.loop_r(10, None, one, one=11)
        p.iconst(8, 0)
        p.if_(7, "GT", 8, rest, kind="i")

    def late_in(self) -> None:
        """the tube's block, late, held, into the body: xs = xs + soft(2 b) tb_out"""
        p, C, L, c, q = self.p, self.L.C, self.L, self.c, self.q
        self.point(3, L.tables + 4 * TAB["GAIN"], "body", 4 * NGAIN)
        p.ldi(0, T_LK, 3)
        p.st(C["y"], 0)
        self.set(c("tb_out"), ((q("FDBK") * c("y")) * c("tb_na")) * c("tb_rel"))
        self.set(c("tb_mix"), Kc(float(LV.LATE_MIX)) * mn(k(1.0), k(4.0) * q("FDBK")))
        self.set(c("tb_out"), c("tb_out") * k(2.0))
        self.ring(L.sums, False)
        p.ld(2, C["tb_out"])
        p.fconst(3, -0.5 * float(LV.SOFT_TOP))                   # soft(2 b), the 2 in its constants: powers of two, so the same bits
        p.fconst(4, 0.5 * float(LV.SOFT_TOP))
        for n_, (reg, x) in enumerate(zip((5, 6, 7, 8), LV.SOFT_C)):
            p.fconst(reg, float(x) * 4.0 ** n_)
        for ireg, at in ((1, L.sums), (4, L.xs), (2, L.xs)):
            self.point(ireg, at)

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "MAX", 3)
            p.fop(0, 0, "MIN", 4)
            p.fop(12, 0, "*", 0)
            p.fop(13, 8, "*", 12)
            for reg in (7, 6, 5):
                p.fop(13, 13, "+", reg)
                if reg != 5:
                    p.fop(13, 13, "*", 12)
            p.fop(0, 0, "*", 13)
            p.fop(0, 0, "*", 2)
            p.ldpost(1, 4)
            p.fop(0, 1, "+", 0)
            p.stpost(2, 0)
        p.loop_par(10, BLOCK, one, one=11)
        self.iset(self.i("loud"), 1)

    def late_out(self) -> None:
        """the body's block, held to 1, into the tube; the tube's into the delay and, by tb_mix, beside the body's; fb_lv the peak"""
        p, C, L, i = self.p, self.L.C, self.L, self.i
        buf = L.cf                                               # (a driven voice's: never both)
        assert 16 * (NMODES + NCOUP) >= 4 * BLOCK
        self.icmp(i("body"), "EQ", TINE, lambda: self.rt("f2_pick", self.pickup_sums))
        p.fconst(3, 0.0)
        p.fconst(1, -1.0)
        p.fconst(2, 1.0)
        p.fconst(5, -float(SAT))
        p.fconst(6, float(SAT))
        p.ld(7, C["tb_in"])
        for ireg, at in ((1, L.sums), (2, L.sums), (4, L.xs)):
            self.point(ireg, at)

        def held():                                              # live.sat on the body's (a TINE's is under it); its peak; held to 1, into the tube
            p.ldpost(0, 1)
            p.fop(0, 0, "MAX", 5)
            p.fop(0, 0, "MIN", 6)
            p.fabs(4, 0)
            p.fop(3, 3, "MAX", 4)
            p.stpost(2, 0)
            p.fop(0, 0, "MAX", 1)
            p.fop(0, 0, "MIN", 2)
            p.fop(0, 0, "*", 7)
            p.stpost(4, 0)
        p.loop_par(10, BLOCK, held, one=11)
        p.st(C["tb_lv"], 3)
        self.point(4, buf)
        p.fconst(5, 0.0)
        p.loop_r(10, BLOCK, lambda: p.stpost(4, 5), one=11)
        p.ld(0, C["rl"])
        p.st(C["mp"], 0)

        def one():
            p.ld(12, C["mp"])
            p.seti(3, 12)
            p.iconst(13, 4 * MODE_WORDS)
            p.iop(13, 12, "+", 13)
            p.st(C["mp"], 13)
            p.iconst(0, buf)
            p.seti(1, 0)
            p.seti(2, 0)
            p.iconst(0, L.xs)
            p.seti(4, 0)
            mode_drive(p)
        p.loop(C["cnt"], LV.LATE_N, one)
        self.ring(buf, True)
        p.ld(7, C["tb_mix"])
        p.fconst(3, 0.0)
        for ireg, at in ((1, buf), (4, L.sums), (2, L.sums)):
            self.point(ireg, at)

        p.ldpost(0, 1)

        def mix():
            p.ldpost(1, 4)
            p.par(("*", 8, 0, 7), ("ld", 0, 1))                  # (the next one's)
            p.fop(9, 1, "+", 8)
            p.fabs(4, 9)
            p.fop(3, 3, "MAX", 4)
            p.stpost(2, 9)
        p.loop_par(10, BLOCK, mix, one=11)
        p.st(C["fb_lv"], 3)
        self.iset(i("fed"), 1)                                   # (post: held already, and a TINE's pickup had)

    # -- a block: live.Voice.block -----------------------------------------------------------------------------------
    def retune(self) -> None:
        """live._retune_block: BEND's drop and WATR's wander on every mode"""
        c, q, md = self.c, self.q, self.md
        self.set(c("tt"), fi(self.i("t")) * k(1.0 / M.RATE))
        self.set(c("x"), (q("BEND") * k(0.06)) * exp2(c("tt") * k(-LV.LOG2E / 0.04)))
        self.draw("nz")
        self.set(c("wander"), (c("wander") + (c("nz") * (k(M.WATR_LO * 3.0 ** 0.5) + k(M.WATR_HI * 3.0 ** 0.5) * q("WATR"))) * q("WATR")) * k(0.995))
        self.set(c("mul"), (k(1.0) + c("x")) + c("wander"))
        if LV.LATE:
            self.icmp(self.i("tf"), "NE", 0, lambda: self.set(
                c("mul"), c("mul") * exp2(Kc(float(LV.LATE_BD)) * mn(c("tb_lv"), k(1.5)))))

        def one():
            self.set(c("s"), sinp(mn(md(FQ) * c("mul"), k(0.45 * M.RATE)) * Kc(float(LV.H_SCALE))))
            self.set(md(A1), md(TR) * (k(1.0) - k(2.0) * (c("s") * c("s"))))
        self.both("f2_retune1", one)

    def samples(self, body) -> None:
        """BODY for each of the block's samples, jp = its byte offset"""
        p, C = self.p, self.L.C
        self.iset(self.i("jp"), 0)

        def one():
            body()
            p.ld(13, C["jp"])
            p.iconst(12, 4)
            p.iop(13, 12, "+", 13)
            p.st(C["jp"], 13)
        p.loop(C["cnt"], BLOCK, one)

    def at_sample(self, base: int, store: str | None = None, load: str | None = None) -> None:
        p, C = self.p, self.L.C
        p.ld(12, C["jp"])
        p.iconst(11, base)
        p.iop(12, 11, "+", 12)
        p.seti(4, 12)
        if load:
            p.ldi(0, 0, 4)
            p.st(C[load], 0)
        if store:
            p.ld(0, C[store])
            p.sti(0, 4, 0)

    def excite(self) -> None:
        """live._excite x xg into xs; loud: any of them not 0. tt = the sample's time as an int"""
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i
        self.iset(i("loud"), 0)
        p.ld(0, C["t"])
        p.st(C["tt"], 0)

        def one():
            with self.given("s", driven=0):
                self.rtg("f2_x1", self.exciter)
            self.set(c("x"), c("x") * c("xg"))
            self.at_sample(L.xs, store="x")
            p.lsh(0, 0, 1)                                           # (its sign off: -0 is silent)
            p.ld(1, C["loud"])
            p.iop(0, 0, "OR", 1)
            p.st(C["loud"], 0)
            p.ld(13, C["tt"])
            p.iconst(12, 1)
            p.iop(13, 12, "+", 13)
            p.st(C["tt"], 13)

        # past the exciter's end with no DUST nothing can sound: the samples are not made at all
        def make():
            self.rt("f2_xs", lambda: self.samples(one))

        def over(then):
            p.ld(0, C["t"])
            p.ld(1, C["xend"])
            p.if_(0, "LT", 1, make, then, kind="i")

        def silence():
            self.point(4, L.xs)
            p.fconst(5, 0.0)
            p.loop_r(10, BLOCK, lambda: p.stpost(4, 5), one=11)
        if not GRAINS:
            self.cmp(q("DUST"), "GT", k(0.0), make, lambda: over(silence))
            return
        self.cmp(q("DUST"), "GT", k(0.0), lambda: over(lambda: self.icmp(i("released"), "NE", 0, silence, self.grains)), lambda: over(silence))

    def grains(self) -> None:
        """DUST past the exciter's end, the note held: nothing but its grains, the same draws in the same order (exciter's dust), into xs"""
        p, C, L, c, q = self.p, self.L.C, self.L, self.c, self.q
        self.set(c("s"), (q("DUST") * q("DUST")) * k(0.004))
        self.point(4, L.xs)
        p.ld(15, C["rng"])
        p.ld(1, C["s"])
        p.ld(2, C["dust_g"])
        p.ld(3, C["xg"])
        p.fconst(4, 0.6)
        p.fconst(5, 0.4)
        p.fconst(6, 0.0)
        p.iconst(7, 0)                                               # loud
        p.iconst(12, -24)

        def shift():
            for sh in (13, -17, 5):
                p.lsh(14, 15, sh)
                p.xor(15, 15, 14, 13)

        def one():
            shift()
            p.lsh(8, 15, -8)
            p.float_(8, 8, 12)
            p.fpass(0, 6)

            def hit():
                shift()
                p.iconst(8, -31)
                p.float_(8, 15, 8)
                p.fop(8, 5, "*", 8)
                p.fop(8, 4, "+", 8)
                p.fop(8, 2, "*", 8)
                p.fop(0, 8, "*", 3)
                p.lsh(8, 0, 1)                                       # (its sign off: -0 is silent)
                p.iop(7, 7, "OR", 8)
            p.if_(8, "LT", 1, hit)
            p.stpost(4, 0)
        p.loop_r(10, BLOCK, one, one=11)
        p.st(C["rng"], 15)
        p.st(C["loud"], 7)

    def exciter(self) -> None:
        """live._excite at the time tt, without its FDBK: x"""
        p, C, c, q, i = self.p, self.L.C, self.c, self.q, self.i

        def before(word, then):
            p.ld(0, C["tt"])
            p.ld(1, C[word])
            p.if_(0, "LT", 1, then, kind="i")

        def contact():
            self.set(c("s"), mx(sin_t(fi(i("tt")) * c("c_inc")), k(0.0)))
            self.set(c("x"), (c("s") * (c("s") * rsqrt(mx(c("s"), k(1e-20))))) * c("c_gain"))

        def rebound():
            p.ld(0, C["tt"])
            p.ld(1, C["contact"])

            def felt():
                p.ld(0, C["tt"])
                p.ld(1, C["contact"])
                p.iop(0, 0, "-", 1)
                p.st(C["sn"], 0)
                self.set(c("s"), sin_t((fi(i("sn")) * c("c_inc")) * k(1.0 / 1.2)))
                self.set(c("x"), ((k(0.25) * (c("s") * c("s"))) * c("c_gain")) * k(0.72 / 0.6))
            p.if_(0, "GE", 1, felt, kind="i")

        def pluck():
            self.draw("nz")
            self.set(c("y"), (c("nz") * c("vel")) * (k(1.0) - fi(i("tt")) * c("n_inv")))
            self.set(c("pick_lp"), c("pick_lp") + c("pick_k") * (c("y") - c("pick_lp")))
            self.set(c("x"), c("pick_lp") * c("n_gain"))

        def dust():
            def hit():
                self.draw("nz")
                self.set(c("x"), c("x") + c("dust_g") * (k(0.6) + k(0.4) * c("nz")))
            self.draw("nz", u01=True)
            self.cmp(c("nz"), "LT", (q("DUST") * q("DUST")) * k(0.004), hit)

        def ramp(e, seconds):
            return e * mn(k(1.0), fi(i("tt")) * k(1.0 / (M.RATE * seconds)))

        def bow():
            self.set(c("y"), ramp(c("vb"), 0.05) - c("bvel"))
            self.set(c("s"), ab(c("y") * c("bw_a")) + k(0.75))
            self.set(c("s"), c("s") * c("s"))
            self.set(c("s"), mn(mx(c("s") * c("s"), k(M.BOW_LO)), k(M.BOW_HI)))
            self.set(c("x"), ((c("y") * (k(0.25) * recip(c("s")))) * c("bw_g")) * c("vel"))

        def blow():
            self.draw("nz")
            self.set(c("s"), ramp(c("pb"), 0.03) * c("vv"))
            self.set(c("y"), c("s") - c("bvel"))
            self.set(c("x"), (c("y") * mx(k(0.0), k(1.0) - k(0.9) * ab(c("y")))) * c("reed") + (c("air") * c("nz")) * c("s"))

        def unless_released(then):
            return lambda: self.icmp(i("released"), "EQ", 0, then)

        def struck():
            before("contact", contact)
            self.icmp(i("exct"), "EQ", HAMMER, lambda: before("rebound", rebound))
        self.fz(c("x"))
        if self.facts[C["driven"]] == 0:                             # (its two copies: made ahead, and at each sample)
            self.icmp(i("exct"), "LE", HAMMER, struck, lambda: self.icmp(i("exct"), "EQ", PLUCK, lambda: before("noise_n", pluck)))
        else:
            self.icmp(i("exct"), "EQ", BOW, unless_released(bow), unless_released(blow))
        self.icmp(i("pn"), "NE", 0, self.comb)
        self.cmp(q("DUST"), "GT", k(0.0), lambda: self.icmp(i("released"), "EQ", 0, dust))

    # -- a body its exciter hears: live.Voice._fed_block -------------------------------------------------------------
    def fed(self) -> None:
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i

        # a struck or plucked exciter does not hear its body: made first, a pass of its own, and not at all once it is over
        def ahead():
            self.set(c("xg"), k(1.0))
            self.rt("f2_ex", self.excite)
        if not LV.LATE:
            self.icmp(i("driven"), "EQ", 0, ahead)

        def feedback():
            """fbh = fl(FB_R ((fbh + fb) - fb2)); fb2 = fb; x = x + soft(fbh fb_in) fb_out"""
            p.ld(0, C["fbh"])
            p.ld(1, C["fb"])
            p.ld(2, C["fb2"])
            p.st(C["fb2"], 1)
            p.fop(0, 0, "+", 1)
            p.fop(0, 0, "-", 2)
            p.fconst(3, float(F(M.FB_R)))
            p.fop(0, 3, "*", 0)
            p.iconst(4, 0x7FFFFFFF)
            p.iop(4, 0, "AND", 4)
            p.fconst(5, float(FLOOR))
            p.if_(4, "LT", 5, lambda: p.fconst(0, 0.0))
            p.st(C["fbh"], 0)
            p.ld(1, C["fb_in"])
            p.fop(0, 0, "*", 1)
            p.fconst(3, -float(LV.SOFT_TOP))
            p.fop(0, 0, "MAX", 3)
            p.fconst(3, float(LV.SOFT_TOP))
            p.fop(0, 0, "MIN", 3)
            p.fop(12, 0, "*", 0)
            c0, c1, c2, c3 = (float(x) for x in LV.SOFT_C)
            p.fconst(13, c3)
            p.fop(13, 13, "*", 12)
            for x in (c2, c1):
                p.fconst(14, x)
                p.fop(13, 13, "+", 14)
                p.fop(13, 13, "*", 12)
            p.fconst(14, c0)
            p.fop(13, 13, "+", 14)
            p.fop(0, 0, "*", 13)
            p.ld(1, C["fb_out"])
            p.fop(0, 0, "*", 1)
            p.ld(1, C["x"])
            p.fop(0, 1, "+", 0)
            p.st(C["x"], 0)
        # the block's constants
        self.point(3, L.tables + 4 * TAB["GAIN"], "body", 4 * NGAIN)
        for word, w_ in (("s", T_P0), ("reed", T_REED), ("vb", T_BV), ("bw_a", T_BU), ("bw_g", T_BD)):
            p.ldi(0, w_, 3)
            p.st(C[word], 0)
        self.set(c("pb"), c("s") + k(PRES_SHARE) * q("PRES"))
        self.set(c("fb_out"), (c("fb_g") * q("FDBK")) * mx(k(0.0), k(1.0) - (c("fb_lv") * c("out_mul")) * k(1.0 / M.FB_TOP)))
        self.fz(c("fb_lv"))
        self.set(c("fb_in"), k(1.0) + k(30.0) * q("FDBK"))
        self.set(c("vv"), k(0.5) + k(0.5) * c("vel"))
        self.set(c("vb"), mx(c("vb") * q("SPED"), k(M.BOW_SLOW)))
        self.set(c("s"), k(1.0) - q("PRES"))
        self.set(c("bw_a"), (c("bw_a") + ((c("bw_g") * c("s")) * c("s"))) * recip(c("vb")))
        self.set(c("bw_g"), k(M.BOW_G[0]) + k(M.BOW_G[1]) * q("PRES"))
        self.set(c("air"), q("AIR") * k(0.1))
        self.shares()
        self.set(c("cs"), k(0.3) * q("COUP"))
        p.ld(0, C["t"])
        p.st(C["tt"], 0)
        CF2, YS2 = L.cf + 16 * NMODES, L.ys + 8 * NMODES

        # the modes' words into the kernel's order, and back
        def pack():
            p.ld(12, C["pc"])
            p.seti(1, 12)
            p.ld(12, C["ps"])
            p.seti(2, 12)
            for w_ in (A1, B, A2):
                p.ldi(0, w_, 4)
                p.stpost(1, 0)

            def phi():
                p.ldi(0, LR, 4)
                p.stpost(1, 0)
            self.icmp(i("bowed"), "NE", 0, phi)
            for w_ in (Y2, Y1):
                p.ldi(0, w_, 4)
                p.stpost(2, 0)
            p.ld(13, C["bowed"])
            p.lsh(13, 13, 2)
            p.iconst(12, 12)
            p.iop(13, 13, "+", 12)
            p.ld(12, C["pc"])
            p.iop(13, 13, "+", 12)
            p.st(C["pc"], 13)
            for word, n in (("ps", 8),):
                p.ld(13, C[word])
                p.iconst(12, n)
                p.iop(13, 12, "+", 13)
                p.st(C[word], 13)

        def unpack():
            p.ld(12, C["ps"])
            p.seti(2, 12)
            for w_ in (Y2, Y1):
                p.ldpost(4, 2)
                _bound(p, 4)
                p.sti(w_, 4, 4)
            p.ld(13, C["ps"])
            p.iconst(12, 8)
            p.iop(13, 12, "+", 13)
            p.st(C["ps"], 13)

        def sets(name, body):
            def run():
                self.rt(name, lambda: self.each_mode(body))
            self.word_is("mb", L.modes)
            self.word_is("pc", L.cf)
            self.word_is("ps", L.ys)
            p.ld(0, C["driven"])
            p.st(C["bowed"], 0)
            run()
            self.iset(i("bowed"), 0)
            self.icmp(i("body"), "EQ", COUPLED, lambda: (
                self.word_is("mb", L.modes + 4 * MODE_WORDS * NCOUP), self.word_is("pc", CF2), self.word_is("ps", YS2), run()))

        def kernel(bow):
            """x (bowed: its difference over two samples) through the set at pc, ps: ln, and bowed mvel"""
            p.ld(8, C["pc"])
            p.seti(1, 8)
            p.ld(8, C["ps"])
            p.seti(4, 8)
            p.iconst(9, 4)
            p.iop(8, 8, "-", 9)
            p.seti(2, 8)
            p.ld(7, C["gx"])
            p.ld(3, C["mn"])
            sample_modes(p, None, bow)
            p.st(C["ln"], 9)
            if bow:
                p.st(C["mvel"], 10)

        def modal():
            def hears():
                self.set(c("x0"), c("x"))
                self.at_sample(L.back, load="gy")
                self.set(c("x"), c("x") + c("cg") * c("gy"))
            self.icmp(i("body"), "EQ", COUPLED, hears)
            self.set(c("gx"), c("x"))

            def rate():
                self.set(c("gx"), c("x") - c("bx2"))
                self.set(c("bx2"), c("bx1"))
                self.set(c("bx1"), c("x"))
            self.icmp(i("driven"), "NE", 0, rate)
            self.word_is("pc", L.cf)
            self.word_is("ps", L.ys)
            tick = lambda: self.rt("f2_ker", lambda: kernel(False))
            self.icmp(i("driven"), "NE", 0, lambda: self.rt("f2_kerb", lambda: kernel(True)), tick)

            def second():
                self.set(c("gx"), c("cx") * c("x0") + c("cg2") * c("ln"))
                self.set(c("x0"), c("ln"))
                self.word_is("pc", CF2)
                self.word_is("ps", YS2)
                tick()
                self.at_sample(L.back, store="ln")
                self.set(c("ln"), c("x0") + c("ln"))
            self.icmp(i("body"), "EQ", COUPLED, second, lambda: self.icmp(
                i("body"), "EQ", TINE, lambda: (self.set(c("y"), c("ln")), self.pickup(), self.set(c("ln"), c("y")))))

        def tap():
            """live.Guide.tick_bow before its tick: the velocity bow_d from the line's end, and the bow's push there"""
            self.fz(c("mvel"))

            def at_it():
                p.ld(12, C["gat"])
                p.ld(9, C["gi"])
                p.lsh(9, 9, 2)
                p.iop(9, 9, "+", 12)
                p.seti(4, 9)
                p.ldi(0, 0, 4)
                p.ld(9, C["glap"])
                p.iop(0, 0, "AND", 9)
                p.ifz(8, "LT", lambda: (p.ld(9, C["gn"]), p.iop(8, 8, "+", 9)))
                p.lsh(8, 8, 2)
                p.iop(8, 8, "+", 12)
                p.seti(4, 8)
                p.ldi(1, 0, 4)
                p.fop(0, 0, "-", 1)
                p.st(C["mvel"], 0)
                p.ld(2, C["x"])
                p.fop(1, 1, "-", 2)
                p.fconst(2, -float(SAT))
                p.fop(1, 1, "MAX", 2)
                p.fconst(2, float(SAT))
                p.fop(1, 1, "MIN", 2)
                p.sti(0, 4, 1)
            p.ld(8, C["gi"])
            p.ld(9, C["bow_d"])
            p.iop(8, 8, "-", 9)
            p.ld(9, C["glap"])
            p.ifz(8, "GE", at_it, lambda: p.ifz(9, "NE", at_it))

        def line(g, x, y):
            """live.Guide.tick, one sample, the words at their own addresses (held inside the line since the block's start)"""
            W = lambda w_: C[g + w_]
            p.ld(8, W("i"))
            p.lsh(9, 8, 2)
            p.ld(12, C[g + "at"])
            p.iop(12, 12, "+", 9)
            p.seti(4, 12)
            p.ldi(15, 0, 4)
            p.ld(9, W("lap"))
            p.iop(15, 15, "AND", 9)
            p.st(C[y], 15)
            p.fconst(4, float(LV.FLQ))
            p.ld(7, W("lp"))
            p.ld(1, W("loss"))
            p.fop(14, 7, "*", 1)                             # the last lp x loss
            p.fop(13, 15, "-", 7)
            p.ld(0, W("bright"))
            p.fop(13, 0, "*", 13)
            p.fop(13, 7, "+", 13)
            p.fop(13, 13, "+", 4)
            p.fop(7, 13, "-", 4)
            p.st(W("lp"), 7)
            p.fop(13, 7, "*", 1)
            p.ld(8, W("apy"))
            p.fop(13, 13, "-", 8)
            p.ld(2, W("ap"))
            p.fop(13, 2, "*", 13)
            p.fop(13, 13, "+", 14)
            p.fop(13, 13, "+", 4)
            p.fop(13, 13, "-", 4)
            p.st(W("apy"), 13)
            p.ld(12, W("sy"))
            p.fop(14, 13, "-", 12)
            p.ld(3, W("st"))
            p.fop(14, 3, "*", 14)
            p.fop(14, 14, "+", 8)
            p.fop(14, 14, "+", 4)
            p.fop(12, 14, "-", 4)
            p.st(W("sy"), 12)
            p.ld(14, C[x])
            p.fop(14, 12, "+", 14)
            p.fconst(5, -float(SAT))
            p.fop(14, 14, "MAX", 5)
            p.fconst(6, float(SAT))
            p.fop(14, 14, "MIN", 6)
            p.sti(0, 4, 14)
            self.step(g + "i", g + "n", g + "lap", -1)

        def guide():
            self.icmp(i("driven"), "NE", 0, lambda: self.icmp(i("body"), "EQ", STRING, lambda: self.rt("f2_tap", tap)))
            line("g", "x", "ln")

            def second():
                self.set(c("gx"), k(0.05) * c("ln"))
                line("h", "gx", "gy")
                self.set(c("ln"), c("ln") + c("cs") * c("gy"))
            self.icmp(i("sym"), "NE", 0, second)

        def heard():
            self.set(c("s"), c("mvel"))
            self.icmp(i("body"), "EQ", TUBE, lambda: self.icmp(
                i("exct"), "EQ", BLOW, lambda: self.set(c("s"), c("glp") * k(M.TUBE_K)), lambda: self.set(c("s"), c("ln") * k(M.TUBE_K))))
            self.icmp(i("exct"), "EQ", BLOW, lambda: self.set(c("bvel"), c("s")), lambda: self.set(c("bvel"), soft(c("s")) * k(0.5)))

        def one():
            self.icmp(i("driven"), "NE", 0, lambda: self.rtg("f2_x1", self.exciter), lambda: self.at_sample(L.xs, load="x"))
            self.cmp(q("FDBK"), "GT", k(0.0), feedback)
            self.set(c("x"), c("x") * c("in_gain"))
            self.icmp(i("nm"), "NE", 0, modal, guide)
            p.ld(0, C["ln"])
            p.fconst(1, -float(SAT))
            p.fop(0, 0, "MAX", 1)
            p.fconst(1, float(SAT))
            p.fop(0, 0, "MIN", 1)
            p.st(C["ln"], 0)
            p.st(C["fb"], 0)
            p.iconst(1, 0x7FFFFFFF)
            p.iop(0, 0, "AND", 1)
            p.ld(1, C["fb_lv"])
            p.fop(1, 1, "MAX", 0)
            p.st(C["fb_lv"], 1)
            self.icmp(i("driven"), "NE", 0, heard)
            self.at_sample(L.sums, store="ln")

            def later():                                             # (the time: a driven exciter's alone)
                p.ld(13, C["tt"])
                p.iconst(12, 1)
                p.iop(13, 12, "+", 13)
                p.st(C["tt"], 13)
            self.icmp(i("driven"), "NE", 0, later)

        def loops(nm):
            """the samples, a loop for each kind of exciter (2026-12-22: these tests were made at every sample)"""
            def loop(tag, **words):
                def run():
                    with self.given(tag, nm=nm, **words):
                        self.samples(one)
                return run
            if LV.LATE:                                               # (a struck one's FDBK is the late loop's)
                loop("d", driven=None, pn=0)()
                return
            self.icmp(i("driven"), "EQ", 0, loop("s", driven=0), loop("d", driven=None, pn=0))

        def lines():
            for g, at in (("g", 0), ("h", LINE2)):
                def one_line():
                    self.point(3, C[g + "n"])
                    self.held_line()
                    p.ld(12, C["line"])
                    p.iconst(8, at)
                    p.iop(12, 12, "+", 8)
                    p.st(C[g + "at"], 12)
                if g == "g":
                    one_line()
                else:
                    self.icmp(i("sym"), "NE", 0, one_line)
            p.ld(8, C["bow_d"])
            p.iconst(9, 0)
            p.iop(8, 8, "MAX", 9)
            p.ld(9, C["gn"])
            p.iop(8, 8, "MIN", 9)
            p.st(C["bow_d"], 8)

        def held():
            p.ld(0, C["nm"])
            p.iconst(1, 1)
            p.iop(0, 0, "MAX", 1)
            p.iconst(1, NMODES)
            p.iop(0, 0, "MIN", 1)
            p.st(C["mn"], 0)
            sets("f2_pack", pack)
        self.icmp(i("nm"), "NE", 0, lambda: (held(), loops(None), sets("f2_unpack", unpack)), lambda: (lines(), loops(0)))

    def pickup(self) -> None:
        """live._shape: a TINE's, on y"""
        c, y = self.c, self.c("y")
        self.set(y, mn(mx(y, k(-1.5)), k(1.5)))
        self.set(c("y2"), y * y)
        self.set(y, (y + c("bark") * c("y2")) - k(0.3) * (c("y2") * y))

    def shares(self) -> None:
        """live._body's COUPLED: what each body hears of the other, and body 2 of the strike"""
        c, q = self.c, self.q
        self.set(c("cg"), q("COUP") * c("g1"))
        self.set(c("cg2"), q("COUP") * c("g2"))
        self.fz(c("cx"))
        self.icmp(self.i("driven"), "EQ", 0, lambda: self.set(c("cx"), q("COUP") * k(M.COUP_X)))

    def pair(self) -> None:
        """a COUPLED with nothing fed back, by the block (live._body): body 1 over xs + cg back, body 2 over cx xs + cg2 y1; then
        back = y2 and the sums y1 + y2"""
        p, C, L = self.p, self.L.C, self.L

        def over(src, other, dst, body):               # BODY(R4 = src, R5 = other) -> R6 to dst, R7 to other, each sample
            for ireg, at in ((1, src), (2, dst), (4, other)):
                self.point(ireg, at)

            def one():
                p.ldpost(4, 1)
                p.ldi(5, 0, 4)
                body()
                p.stpost(2, 6)
                p.stpost(4, 7)
            p.loop_r(10, BLOCK, one, one=11)
        self.shares()
        self.iset(self.i("loud"), 1)
        p.ld(8, C["cg"])
        p.ld(9, C["cx"])
        over(L.xs, L.back, L.xs, lambda: (p.fop(6, 8, "*", 5), p.fop(6, 4, "+", 6), p.fop(7, 9, "*", 4)))    # back: cx x
        self.word_is("mb", L.modes)
        self.rt("f2_modes", self.modes)
        p.ld(8, C["cg2"])
        over(L.sums, L.back, L.xs, lambda: (p.fop(6, 8, "*", 4), p.fop(6, 5, "+", 6), p.fpass(7, 4)))        # back: y1
        self.word_is("mb", L.modes + 4 * MODE_WORDS * NCOUP)
        self.rt("f2_modes", self.modes)
        over(L.sums, L.back, L.sums, lambda: (p.fop(6, 5, "+", 4), p.fpass(7, 4)))                           # back: y2

    def modes(self) -> None:
        """the sums from 0, then each mode over the block"""
        p, C, L = self.p, self.L.C, self.L
        self.point(4, L.sums)
        p.fconst(5, 0.0)
        p.loop_r(10, BLOCK, lambda: p.stpost(4, 5), one=11)

        def run(kernel):
            def one():
                p.ld(12, C["mp"])
                p.seti(3, 12)
                p.iconst(0, L.sums)
                p.seti(1, 0)
                p.seti(2, 0)
                p.iconst(0, L.xs)
                p.seti(4, 0)
                kernel(p)
            self.each_mode(one)
        self.icmp(self.i("loud"), "EQ", 0, lambda: run(mode_ring), lambda: run(mode_drive))

    def post(self) -> None:
        """live._post on each sum, in place; e3 collects the block's largest |out|"""
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i
        y = c("y")
        self.fz(c("loud"))
        p.ld(0, C["t"])
        p.st(C["tt"], 0)

        def click():
            def on():
                self.draw("nz")
                self.set(y, y + (((q("CLIK") * c("vel")) * c("nz")) * (k(1.0) - fi(i("tt")) * k(1.0 / 96.0))) * k(0.5))
            self.icmp(i("tt"), "LT", 96, on)

        def gate_open():
            self.cmp(c("amp"), "LT", k(1.0), lambda: self.set(c("amp"), mn(k(1.0), c("amp") + c("atk"))))

        def gate_shut():
            self.set(c("amp"), c("amp") * c("rel"))
            self.flush("amp")

        # each stage that is on is its own pass over the block, its switch asked once (nothing in a stage reads another's
        # state, and only CLIK draws noise, so the order over the samples changes nothing)
        def each(body):
            self.point(4, L.sums)                                    # (the leaves use I1 and I12 alone)

            def one():
                p.ldi(0, 0, 4)
                p.st(C["y"], 0)
                body()
                p.ld(0, C["y"])
                p.stpost(4, 0)
            p.loop(C["cnt"], BLOCK, one)

        def timed(body):
            def one():
                body()
                p.ld(13, C["tt"])
                p.iconst(12, 1)
                p.iop(13, 12, "+", 13)
                p.st(C["tt"], 13)
            return one
        z = k(0.0)

        def fed():
            def stage():
                self.rt("f2_dc", self.dc_sums)

            self.icmp(i("driven"), "NE", 0, lambda: (self.rt("f2_ceil", self.ceiling), stage()),
                      lambda: self.icmp(i("body"), "EQ", TINE, lambda: (self.fz(c("og_d")), stage()), under))

        def under():                           # an undriven note under its ceiling: the gain is 1 and stays (no pass) until it goes over CEIL
            self.rt("f2_ceil", self.ceiling)
            self.icmp(i("og"), "NE", bits(1.0), self.gain_sums, lambda: self.icmp(i("og_d"), "NE", 0, self.gain_sums))
        self.icmp(i("fed"), "NE", 0, fed, lambda: self.icmp(
            i("body"), "EQ", TINE, lambda: (self.pickup_sums(), self.fz(c("og_d")), self.rt("f2_dc", self.dc_sums)),
            lambda: (self.clamp_sums(), under())))
        self.cmp(q("BUZZ"), "GT", z, self.buzz_sums)
        self.cmp(q("CLIK"), "GT", z, lambda: self.icmp(i("t"), "LT", 96, lambda: each(timed(click))))
        self.cmp(q("TREM"), "GT", z, lambda: self.icmp(i("body"), "EQ", BAR, self.trem_sums))
        self.cmp(q("FOLD"), "GT", z, self.fold_sums)

        # the peak follower feeds the LPG alone, but runs on so that LPG turned up mid-note finds it
        self.cmp(q("LPG"), "GT", z, self.lpg_sums, self.follow_sums)
        self.cmp(q("CHAR"), "GT", z, self.soft_sums)

        def ramp(gate):
            def one():
                gate()
                self.set(y, (y * c("amp")) * c("out_g"))
                self.set(c("loud"), mx(c("loud"), ab(y)))
            each(one)
        self.icmp(i("released"), "NE", 0, lambda: ramp(gate_shut), lambda: self.cmp(
            c("amp"), "LT", k(1.0), lambda: ramp(gate_open), self.level_sums))

    # the three passes every voice makes, in registers
    def _pass(self, body) -> None:
        p = self.p
        p.iconst(0, self.L.sums)
        p.seti(1, 0)
        p.seti(2, 0)
        p.loop_par(10, BLOCK, body, one=11)

    def ceiling(self) -> None:
        """live._ceiling: the gain out and its step, from the block's peak (fb_lv)"""
        c = self.c
        self.set(c("lvh"), mx(c("fb_lv") * c("out_mul"), c("lvh") * k(M.CEIL_FALL)))
        self.set(c("s"), c("out_mul"))
        self.set(c("y"), c("lvh") - k(M.CEIL))
        self.cmp(c("y"), "GT", k(0.0), lambda: self.set(
            c("s"), c("out_mul") * ((k(M.CEIL) + c("y") * recip(k(1.0) + k(M.CEIL_K) * c("y"))) * recip(c("lvh")))))
        self.cmp(c("fb_lv") * c("og"), "GT", k(M.CEIL_SNAP), lambda: self.set(c("og"), k(M.CEIL_SNAP) * recip(c("fb_lv"))))
        self.set(c("y"), c("s") - c("og"))
        self.cmp(c("lvh"), "GT", k(M.CEIL_SNAP), lambda: self.set(c("og_d"), c("y") * k(1.0 / BLOCK)),
                 lambda: self.set(c("og_d"), c("y") * k(M.CEIL_EASE / BLOCK)))

    def gain_sums(self) -> None:
        p, C = self.p, self.L.C
        p.ld(1, C["og"])
        p.ld(7, C["og_d"])

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "*", 1)
            p.fop(1, 1, "+", 7)
            p.stpost(2, 0)
        self._pass(one)
        p.st(C["og"], 1)

    def clamp_sums(self) -> None:
        """live.sat, and the block's peak into fb_lv"""
        p, C = self.p, self.L.C
        p.fconst(3, 0.0)
        p.fconst(1, -float(SAT))
        p.fconst(2, float(SAT))

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "MAX", 1)
            p.fop(0, 0, "MIN", 2)
            p.fabs(4, 0)
            p.fop(3, 3, "MAX", 4)
            p.stpost(2, 0)
        self._pass(one)
        p.st(C["fb_lv"], 3)

    def soft_sums(self) -> None:
        """CHAR: live.soft(y x char_g) x char_n"""
        p, C = self.p, self.L.C
        p.ld(1, C["char_g"])
        p.ld(2, C["char_n"])
        p.fconst(3, -float(LV.SOFT_TOP))
        p.fconst(4, float(LV.SOFT_TOP))
        for reg, x in zip((5, 6, 7, 8), LV.SOFT_C):
            p.fconst(reg, float(x))

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "*", 1)
            p.fop(0, 0, "MAX", 3)
            p.fop(0, 0, "MIN", 4)
            p.fop(12, 0, "*", 0)
            p.fop(13, 8, "*", 12)
            for reg in (7, 6, 5):
                p.fop(13, 13, "+", reg)
                if reg != 5:
                    p.fop(13, 13, "*", 12)
            p.fop(0, 0, "*", 13)
            p.fop(0, 0, "*", 2)
            p.stpost(2, 0)
        self._pass(one)

    def dc_sums(self) -> None:
        """live._post's first stage: y x the gain out (og, og_d a sample), then without its DC"""
        p, C = self.p, self.L.C
        p.ld(1, C["og"])
        p.ld(7, C["og_d"])
        p.ld(2, C["dc_x"])
        p.ld(3, C["dc_y"])
        p.fconst(4, float(LV.DC_R))
        p.fconst(5, float(LV.FLQ))

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "*", 1)
            p.fop(1, 1, "+", 7)
            p.fop(6, 0, "-", 2)
            p.fpass(2, 0)
            p.fop(3, 4, "*", 3)
            p.fop(3, 6, "+", 3)
            p.fop(3, 3, "+", 5)
            p.fop(3, 3, "-", 5)
            p.stpost(2, 3)
        self._pass(one)
        p.st(C["og"], 1)
        p.st(C["dc_x"], 2)
        p.st(C["dc_y"], 3)

    def pickup_sums(self) -> None:
        """live._shape over the block (its result is under 8: live's sat after it does nothing)"""
        p, C = self.p, self.L.C
        assert 1.5 + 2.2 * 2.25 + 0.3 * 3.375 < float(SAT)
        p.fconst(1, -1.5)
        p.fconst(2, 1.5)
        p.ld(3, C["bark"])
        p.fconst(4, float(F(0.3)))

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "MAX", 1)
            p.fop(0, 0, "MIN", 2)
            p.fop(5, 0, "*", 0)
            p.fop(6, 3, "*", 5)
            p.fop(5, 5, "*", 0)
            p.fop(5, 4, "*", 5)
            p.fop(6, 0, "+", 6)
            p.fop(0, 6, "-", 5)
            p.stpost(2, 0)
        self._pass(one)

    def follow_sums(self) -> None:
        p, at = self.p, self.L.C["peak"]
        p.ld(3, at)
        p.fconst(4, float(F(0.9995)))
        p.iconst(5, 0x7FFFFFFF)

        def one():
            p.ldpost(0, 1)
            p.iop(0, 0, "AND", 5)
            p.fop(3, 3, "*", 4)
            p.fop(3, 0, "MAX", 3)
        self._pass(one)
        p.st(at, 3)

    def buzz_sums(self) -> None:
        p, k_, q = self.p, k, self.q
        self.set(self.c("s"), q("BUZZ") * k_(0.5))
        self.set(self.c("cl"), k_(0.05) * (k_(1.0) - q("BUZZ")))
        p.ld(1, self.L.C["s"])
        p.ld(2, self.L.C["cl"])
        p.fconst(3, 0.0)

        def one():
            p.ldpost(0, 1)
            p.fop(4, 0, "-", 2)
            p.fop(4, 3, "MAX", 4)
            p.fop(4, 1, "*", 4)
            p.fop(0, 0, "+", 4)
            p.stpost(2, 0)
        self._pass(one)

    def lpg_sums(self) -> None:
        """live._post's peak and LPG (2026-12-22: in registers; the same arithmetic in the same order)"""
        p, C = self.p, self.L.C
        self.set(self.c("s"), k(1.0) - self.q("LPG"))
        p.ld(1, C["lpg"])
        p.ld(2, C["q_LPG"])
        p.ld(3, C["peak"])
        p.ld(4, C["s"])
        p.iconst(5, 0x7FFFFFFF)
        for reg, x in ((6, 0.9995), (7, 1.0), (8, FLOOR), (9, 0.98)):
            p.fconst(reg, float(F(x)))

        def one():
            p.ldpost(0, 1)
            p.iop(12, 0, "AND", 5)
            p.fop(3, 3, "*", 6)
            p.fop(3, 12, "MAX", 3)                       # the peak
            p.fconst(13, 3.0)
            p.fop(12, 3, "*", 13)
            p.fop(12, 7, "MIN", 12)                      # e3
            p.fop(13, 9, "*", 12)
            p.fop(13, 13, "*", 4)
            p.fconst(14, float(F(0.02)))
            p.fop(13, 14, "+", 13)
            p.fconst(14, float(F(0.3)))
            p.fop(14, 14, "*", 12)
            p.fop(14, 14, "*", 2)
            p.fop(13, 13, "+", 14)
            p.fop(13, 13, "MIN", 7)                      # how far it opens
            p.fop(14, 0, "-", 1)
            p.fop(14, 13, "*", 14)
            p.fop(1, 1, "+", 14)
            p.iop(14, 1, "AND", 5)
            p.if_(14, "LT", 8, lambda: p.fconst(1, 0.0))
            p.fconst(13, 4.0)
            p.fop(12, 3, "*", 13)
            p.fop(12, 7, "MIN", 12)
            p.fop(12, 2, "*", 12)
            p.fop(12, 4, "+", 12)
            p.fop(0, 1, "*", 12)
            p.stpost(2, 0)
        self._pass(one)
        p.st(C["lpg"], 1)
        p.st(C["peak"], 3)

    def _sine(self, d: int) -> None:
        """F[d] = sin_t(F15), F15 a phase in turns (the leaf tab, inline). In: F2 = 256, F3 = SIN_TOP, R4 = it as an int, R5 = 0,
        R8 = the table. The index is clamped as an int too: whatever F15 is, the read is in the table. Uses R12..R15, I4."""
        p = self.p
        p.fop(15, 15, "*", 2)
        p.fop(15, 15, "MAX", 5)
        p.fop(15, 15, "MIN", 3)
        p.trunc(14, 15)
        p.iop(14, 14, "MAX", 5)
        p.iop(14, 14, "MIN", 4)
        p.float_(13, 14, 5)
        p.fop(15, 15, "-", 13)
        p.lsh(14, 14, 2)
        p.iop(14, 8, "+", 14)
        p.seti(4, 14)
        p.ldi(13, 0, 4)
        p.ldi(12, 1, 4)
        p.fop(12, 12, "-", 13)
        p.fop(12, 15, "*", 12)
        p.fop(d, 13, "+", 12)

    def _sine_consts(self) -> None:
        p = self.p
        p.fconst(2, 256.0)
        p.fconst(3, FP_.kf("SIN_TOP"))
        p.iconst(4, int(FP_.kf("SIN_TOP")))
        p.iconst(5, 0)
        p.iconst(8, self.L.sin)

    def fold_sums(self) -> None:
        """y = sin_t(frac(y x fold_s))"""
        p = self.p
        p.ld(1, self.L.C["fold_s"])
        self._sine_consts()

        def one():
            p.ldpost(0, 1)
            p.fop(15, 0, "*", 1)
            FP_._floor(p, 13, 14)
            p.fop(15, 15, "-", 14)
            self._sine(0)
            p.stpost(2, 0)
        self._pass(one)

    def trem_sums(self) -> None:
        """y x (1 - TREM/2 (1 + sin_t(trem_ph)) / 2); the phase goes on, in 0..1"""
        p, C = self.p, self.L.C
        self.set(self.c("s"), k(0.5) * self.q("TREM"))
        p.ld(1, C["trem_ph"])
        p.ld(9, C["s"])
        p.fconst(6, 0.5)
        p.fconst(7, 1.0)
        self._sine_consts()
        if LV.TREM_LINE:                       # the block's two ends, and a line between
            def end(d):
                p.fpass(15, 1)
                self._sine(12)
                p.fop(12, 6, "*", 12)
                p.fop(12, 6, "+", 12)
                p.fop(12, 9, "*", 12)
                p.fop(d, 7, "-", 12)
            end(0)
            p.fconst(13, float(F(BLOCK * 5.5 / M.RATE)))
            p.fop(1, 1, "+", 13)
            p.if_(1, "GE", 7, lambda: p.fop(1, 1, "-", 7))
            p.st(C["trem_ph"], 1)
            end(9)
            p.fop(9, 9, "-", 0)
            p.fconst(13, 1.0 / BLOCK)
            p.fop(7, 9, "*", 13)
            p.fpass(1, 0)

            def line():
                p.ldpost(0, 1)
                p.fop(0, 0, "*", 1)
                p.fop(1, 1, "+", 7)
                p.stpost(2, 0)
            self._pass(line)
            return

        def one():
            p.fpass(15, 1)
            self._sine(12)
            p.fop(12, 6, "*", 12)
            p.fop(12, 6, "+", 12)
            p.fop(12, 9, "*", 12)
            p.fop(12, 7, "-", 12)
            p.ldpost(0, 1)
            p.fop(0, 0, "*", 12)
            p.stpost(2, 0)
            p.fconst(13, float(F(5.5 / M.RATE)))
            p.fop(1, 1, "+", 13)
            p.if_(1, "GE", 7, lambda: p.fop(1, 1, "-", 7))
        self._pass(one)
        p.st(C["trem_ph"], 1)

    def level_sums(self) -> None:
        """y x amp (1) x out_g, and the largest |y|"""
        p, C = self.p, self.L.C
        p.ld(1, C["amp"])
        p.ld(2, C["out_g"])
        p.fconst(3, 0.0)
        p.iconst(5, 0x7FFFFFFF)

        def one():
            p.ldpost(0, 1)
            p.fop(0, 0, "*", 1)
            p.fop(0, 0, "*", 2)
            p.stpost(2, 0)
            p.iop(0, 0, "AND", 5)
            p.fop(3, 3, "MAX", 0)
        self._pass(one)
        p.st(C["loud"], 3)

    def met(self) -> None:
        """the block's sums: a straight line from the last sample out to 0 (emit only: the model's clock never moves). Until 0.62-t15 it was halved each
        sample, whose first step was half the voice's level: a click on every cut (dlall, F124's check; MET_LINE False puts it back)"""
        p, C = self.p, self.L.C
        self.point(1, self.L.sums)
        p.ld(0, C["yl"])
        p.iconst(1, 0x7FFFFFFF)
        p.iop(1, 0, "AND", 1)
        p.st(C["loud"], 1)
        p.fconst(1, 1.0 / BLOCK if MET_LINE else 0.5)
        if MET_LINE:
            p.fop(1, 0, "*", 1)

        def one():
            p.fop(0, 0, "-" if MET_LINE else "*", 1)
            p.stpost(1, 0)
        p.loop_r(10, BLOCK, one, one=11)

    def block(self) -> None:
        p, C, L, c, q, i = self.p, self.L.C, self.L, self.c, self.q, self.i
        z = k(0.0)
        retune = lambda: self.rt("f2_retune", self.retune)                                                   # noqa: E731
        moving = lambda: self.cmp(q("BEND"), "GT", z, retune, lambda: self.cmp(q("WATR"), "GT", z, retune))  # noqa: E731
        if LV.LATE:
            def up():
                self.icmp(i("driven"), "EQ", 0, lambda: self.icmp(i("tf"), "EQ", 0, lambda: self.rt("f2_late0", self.late_on)))
            self.cmp(q("FDBK"), "GT", z, up, lambda: self.iset(i("tf"), 0))
            still_ = lambda: self.icmp(i("tf"), "NE", 0, lambda: self.cmp(c("tb_lv"), "GT", z, retune, moving), moving)   # noqa: E731
        else:
            still_ = moving
        turned = still_
        if LV.MORPH_LIVE:
            assert min(MODAL, COUPLED) == 4 and max(BAR, TINE, STRING, TUBE) == 3
            turned = lambda: self.icmp(i("body"), "GE", MODAL, lambda: self.cmp(                          # noqa: E731
                q("MORPH"), "NE", c("mo"), self.morph, still_), still_)
        self.icmp(i("nm"), "NE", 0, turned)                             # (a STRING or TUBE has no modes to retune)
        self.iset(i("fed"), 0)
        self.icmp(i("driven"), "NE", 0, lambda: self.iset(i("fed"), 1))
        if not LV.LATE:
            self.cmp(q("FDBK"), "GT", z, lambda: self.iset(i("fed"), 1))

        def whole():
            self.set(c("xg"), c("in_gain"))
            self.rt("f2_ex", self.excite)
            if LV.LATE:
                self.icmp(i("tf"), "NE", 0, lambda: self.rt("f2_late1", self.late_in))
            self.on_line(lambda: self.rt("f2_string", self.string), lambda: self.icmp(
                i("body"), "EQ", COUPLED, self.pair, lambda: (self.word_is("mb", L.modes), self.rt("f2_modes", self.modes))))
            if LV.LATE:
                self.icmp(i("tf"), "NE", 0, lambda: self.rt("f2_late2", self.late_out))
        self.icmp(i("fed"), "NE", 0, lambda: self.rt("f2_fed", self.fed), whole)
        from ..perc import guard as G_              # noqa: PLC0415
        if G_.DL_ALL and not p.run:                # past the frame's deadline once the body is done: no colours, a fade
            self.iset(i("late"), 0)
            G_.deadline_word(p, C["late"])
            self.icmp(i("late"), "EQ", 0, lambda: self.rt("f2_post", self.post), self.met)
        else:
            self.rt("f2_post", self.post)
        p.ld(0, L.sums + 4 * (BLOCK - 1))
        p.st(C["yl"], 0)
        p.ld(13, C["t"])
        p.iconst(12, BLOCK)
        p.iop(13, 12, "+", 13)
        p.st(C["t"], 13)

        def still():
            p.ld(13, C["quiet"])
            p.iconst(12, 1)
            p.iop(13, 12, "+", 13)
            p.st(C["quiet"], 13)
        self.cmp(c("loud"), "LT", k(float(LV.IDLE)), still, lambda: self.iset(i("quiet"), 0))
        self.icmp(i("t"), "GT", 4096, lambda: self.icmp(i("quiet"), "GT", LV.QUIET_BLOCKS, lambda: self.icmp(
            i("driven"), "EQ", 0, lambda: self.iset(i("done"), 1), lambda: self.icmp(
                i("released"), "NE", 0, lambda: self.iset(i("done"), 1)))))
