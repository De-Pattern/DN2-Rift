"""ORGAN's DSP program (machine type 19): `dnfw.organ.live.Voice` on the SHARC, in PERC's two-backend
DSL (dnfw.perc.dsl) on FASCIA's expression compiler (dnfw.fascia.program.Gen): the same calls are the
assembly text and, run in Python, its exact model. test_organ_program holds the run mode to live.Voice
bit for bit; the SHARC runner's `organ` part holds the assembled code to the run mode.

**Where it runs.** Inside FASCIA's program (fascia.asm, `wr_fsc`): FASCIA's walk over the slots (PERC's
voice order, the newest note first) renders a slot whose frame type word is 19 with this, under the
same frame guard (perc.guard.around) and with the same steal bookkeeping. A slot is one machine or the
other, so an ORGAN voice lives in the slot's FASCIA state (STATE + STRIDE t): its life words (on,
pending, fading) are FASCIA's first three, so FASCIA's `off` turns it off too, and the walk clears both
when a slot's type changes (fascia.program LASTTYPE).

**The voice** is live.Voice, statement for statement, with Ravel's own maths as leaves (exp2f,
sin_turns, sinf, sqrtf: rv_math.h) and FASCIA's `recip` for every divide. It plays until the next
note, as the Monomachine's machines (the DN2's amp envelope shapes what is heard): about one table read
or two per sample for each rank sounding, the SVF and the noise per sample, the rest once a block.

**Memory.** The voice's words at the slot's state; the block's words and its 32-sample sum in FASCIA's
transient scratch arrays (FASCIA writes them before it reads them in every block: never its constant
pool), addressed from I5 as FASCIA's are; the pipes (org_tab as floats), the stops' gains and the
steal's ramp in DDR (ORGAN_TABLES).
"""

from __future__ import annotations

import struct

import numpy as np

from ..fascia import program as FP_
from ..fascia.program import (E, Kc, Mv, Fn, Gen, FProg, St, w, fi, recip, ab, LEAF, _leaf, _horner,
                              _recip_body, _xs_leaf, STRIDE, BLOCK, BUFFERS, TRIG_WORD, NOTE_OFFSET)
from ..perc import program as PP
from ..perc.dsl import Mem, f32, bits, flt
from . import live as LV

F = np.float32
TYPE = 19
NK = len(LV.CONTROLS)
from ..perc import guard as G_   # noqa: E402
assert NK == 32 and BLOCK == LV.SUB

# -- the voice's words (in the slot's FASCIA state: the life words are FASCIA's first three) -----
VOICE = St().w("on", "pending", "fading", "pnote", "f", "magic", "ns", "t", "chiff", "air_lp", "wind",
               "wind_v", "trem_ph", "ic1", "ic2").w("ph", n=8).w("dly", n=8).w("cents", n=8) \
    .w("tvel", "pvel", "pe", "pph", "kc", "kprev", "rph", "rhz", "rlp", "cel_g", "rs", "kns", "mph0", "mph1",
       "jns", "jv1", "jv2", "bk", "hph", "blp", "jj", "press", "dep", "eic1", "eic2") \
    .w("lflp", "lfpad")                               # v0.41: the breath's gain at the last block's end (LV.Organ.lflp)
assert [VOICE[k] for k in ("on", "pending", "fading")] == [FP_.VOICE[k] for k in ("on", "pending", "fading")]
assert VOICE.n < FP_.VOICE["FO"] + FP_.FORM["wetok"]          # fascia.program.off's other word is past ours
VOICE_WORDS = VOICE.n
# 2026-12-18 (the engine work, ORGAN step 1): a sample's noise SVF, air and mix kept in registers (core_reg); the
# same float operations on the same values in the same order, so the same bits. False: the expression compiler's
# words (tmp0, tmp1, g, lv stored and reloaded every sample)
CORE_REG = True
MAGIC = LV.MAGIC

# -- the block's words (FASCIA's transient arrays) -------------------------------------------
WORDS = ("k146", "trig", "nn", "stop", "nr", "bad", "cnt0", "cnt1", "ybp", "outp", "dead",
         *[f"q{j}" for j in range(NK)], *[f"e{j}" for j in range(NK)],
         "speech", "chiffk", "air", "windk", "trem", "trem_hz", "celeste", "tot", "onset", "tr", "wob",
         "lv", "age", "g", "cents", "fr", "room", "sh", "lvl", "inc", "lo", "ons", "ka", "tmp0", "tmp1",
         "a1", "a2", "a3", "gt", "cc", "sq_x", "spread", "windn", "hz", "mk", "rat", "cx", "fade",
         # v0.5, pages 3 and 4
         "rot", "rotc", "tgt", "bb", "brk", "edge", "fc", "aa", "perc", "pf", "pinc", "tau", "pcoef", "kk",
         "mlv0", "mlv1", "minc0", "minc1", "vg", "am", "rsw", "lfl", "bdark", "tb", "gb", "eg", "ea1", "ea2",
         "ea3", "hinc", "hn", "x", "yv", "nz", "tnew", "mtab",
         "mt", "mf", "mtab2", "bpost", "fpon", "fkon", "fm0", "fm1", "fxon", "fvon", "fb", "fblon", "feon", "fhon", "frot",
         "lfp", "dlf", "fgl", "gi", "ba", "bu")     # v0.41: the breath's glide, the bound

# -- the tables (DDR) ------------------------------------------------------------------------
# 2026-12-18 (the engine work, ORGAN step 2): each 256-word pipe table carries a 257th word, its first, so a sample's
# second read is the next word (no wrap mask, no second address). The same values are read: bit-exact. False: v0.16's
# 256-word tables
TAB_GUARD = True
TAB_STRIDE = LV.ORG_N + 1 if TAB_GUARD else LV.ORG_N
TAB_WORDS = 5 * 3 * TAB_STRIDE
GAIN_AT = TAB_WORDS
RAMP_AT = GAIN_AT + 5
TABLE_WORDS = RAMP_AT + BLOCK
# 2026-12-31 (the owner's 8 + 8 goal; docs/organ-l2.md): the pipes' samples read from an L2 copy of the tables (dsp.ORGAN_TABLES_L2).
# The copy is made a chunk a block and never trusted before it is whole: until then, and whenever the link's READY word lacks its
# magic, the pipes read the link's own words in DDR, as with this off. The same words either way: bit for bit.
# OFF until the owner's word (it is the kind of copy that once left FASCIA silent after a warm restart, 2026-12-18)
from .machines import PIPES_L2   # noqa: E402
PIPES_CHUNK = 16                                 # words a block: the whole copy in 244 blocks (163 ms), then again and again


def tables_values() -> bytes:
    """org_tab[5][3][256] as floats, the stops' gains, the steal's ramp: what live.Voice reads"""
    t = LV.tables()
    if TAB_GUARD:
        t = np.concatenate([t, t[..., :1]], axis=-1)
    vals = [float(F(int(v))) for v in t.reshape(-1)] + [float(g) for g in LV.GAIN] + \
        [float(x) for x in LV.fade_ramp()]
    assert len(vals) == TABLE_WORDS
    return struct.pack(f"<{TABLE_WORDS}I", *[bits(f32(v)) for v in vals])


def write_ddr_json() -> None:
    import json
    from . import ddr
    words = [f"{w:08x}" for w in struct.unpack(f"<{TABLE_WORDS}I", tables_values())]
    ddr.DDR_JSON.write_text(json.dumps({"note": "generated by scripts/gen_fascia_asm.py from dnfw.organ.live; do not edit",
                                        "words": words}) + "\n", encoding="utf-8", newline="\n")


def tables_bytes() -> bytes:
    from . import ddr
    return ddr.tables_bytes()


def _tab_off(p, r: int, tmp: int) -> None:
    """Rr = table Rr's byte offset: x 4 TAB_STRIDE (x 1028 with TAB_GUARD: x 1024 + x 4; else x 1024). Clobbers R<tmp>"""
    if TAB_GUARD:
        p.lsh(tmp, r, 2)
        p.lsh(r, r, 10)
        p.iop(r, tmp, "+", r)
    else:
        p.lsh(r, r, 10)


def k(x) -> Kc:
    """a float32 constant, as live.py computes it"""
    return Kc(float(F(x)))


def kd(a, b) -> Kc:
    """F(F(a) / F(b)), live.py's constant quotients"""
    return Kc(float(F(F(a) / F(b))))


def pipes_l2(p) -> None:
    """PIPES_L2, at the walk's entry on every block, before any machine: the next chunk of the tables into L2, and the block's
    base for pipe_base(). Control words (zero-loaded at every start of the DSP image, warm or cold): the next chunk, 1 once every
    chunk has been copied since READY last came, the base. Clobbers R0, R11..R14, I1, I4"""
    from ..sampler import machines as _SM
    from ..waverider import dsp as _dsp
    n = -(-TABLE_WORDS // PIPES_CHUNK)
    kw, whole, base = (_dsp.ORGAN_L2_CTL + 4 * k for k in range(3))
    assert 4 * TABLE_WORDS <= _dsp.ORGAN_TABLES_L2_BYTES and PIPES_CHUNK == 16

    def step():
        p.ld(0, kw)
        p.ifz(0, "LT", lambda: p.iconst(0, 0))
        p.iconst(13, n)
        p.if_(0, "GE", 13, lambda: p.iconst(0, 0), kind="i")       # never outside the copy, whatever the word holds
        p.lsh(13, 0, 4)
        p.iconst(14, TABLE_WORDS - PIPES_CHUNK)
        p.iop(13, 14, "MIN", 13)                                   # its first word (the last chunk ends at the tables' end)
        p.lsh(13, 13, 2)
        p.iconst(14, _dsp.ORGAN_TABLES_DDR)
        p.iop(14, 14, "+", 13)
        p.seti(4, 14)
        p.iconst(14, _dsp.ORGAN_TABLES_L2)
        p.iop(14, 14, "+", 13)
        p.seti(1, 14)
        p.iconst(13, 1)
        p.iop(0, 13, "+", 0)

        def last():
            p.iconst(0, 1)
            p.st(whole, 0)
            p.iconst(0, 0)
        p.iconst(13, n)
        p.if_(0, "GE", 13, last, kind="i")
        p.st(kw, 0)
        p.loop_par(13, PIPES_CHUNK, lambda: p.ldpost(0, 4), one=14, tail=("st", 1, 0))
        p.iconst(13, _dsp.ORGAN_TABLES_L2)
        p.ld(0, whole)
        p.iconst(14, _dsp.ORGAN_TABLES_DDR)
        p.ifz(0, "NE", lambda: p.ipass(14, 13))
        p.st(base, 14)

    def unready():
        p.iconst(0, 0)
        p.st(kw, 0)
        p.st(whole, 0)
        p.iconst(0, _dsp.ORGAN_TABLES_DDR)
        p.st(base, 0)
    p.ld(0, _dsp.LINK_READY_DDR)
    p.iconst(12, _SM.TABLE_MAGIC)
    p.if_(0, "EQ", 12, step, unready, kind="i")


def pipe_base(p, L, d: int) -> None:
    """Rd = where this block's pipes read their tables"""
    if PIPES_L2 and not p.run:                   # (the model's runs have no walk: the link's words)
        from ..waverider import dsp as _dsp
        p.ld(d, _dsp.ORGAN_L2_CTL + 8)
    else:
        p.iconst(d, L.tables)


class Layout:
    def __init__(self, fascia: FP_.Layout, tables: int):
        self.fl = fascia
        self.state, self.state2 = fascia.state, fascia.state2
        self.t_word = fascia.C["t"]
        self.stolen, self.strikes = fascia.stolen, fascia.strikes
        self.quiet = fascia.quiet                # RIFT v0.41: the slots' quiet counters (FP_.Layout)
        self.tables = tables
        from ..perc import hot as _H
        self.C, at = _H.place("organ", fascia, WORDS, fascia.arrays)
        self.A = {"yb": at}
        at += 4 * BLOCK
        self.A["mir"] = at                     # v0.40: the voice's copy in L1 while it renders (render)
        at += 4 * VOICE_WORDS
        self.words_end = at
        assert at <= fascia.scratch_end, "ORGAN's words must fit in FASCIA's arrays"
        # I5 and the scratch range are FASCIA's: the leaves are emitted once, for both machines,
        # and address their words (sq_x) and the constant pool from FASCIA's I5
        self.scratch, self.scratch_end, self.base5 = fascia.scratch, fascia.scratch_end, fascia.base5
        self.rets = fascia.rets                # ORGAN calls no routines (Gen.rt): unused


# -- Ravel's maths, as leaves (F15 in and out; R12-R15, I1, I12 clobbered) -----------------------
EXP2_C = [1.0, 0.693146929, 0.240230502, 0.0554804263, 0.00968458045, 0.00123878215, 0.000218775048]
SIN_C = [-1.66666667e-1, 8.33333333e-3, -1.98412698e-4, 2.75573192e-6, -2.50521084e-8]


def _floor(p, src: int, dst: int, ri: int, tmp: int) -> None:
    """Fdst = floorf(Fsrc) (Ravel: the truncation, one less when above), Rri = it as an int"""
    p.trunc(ri, src)
    p.iconst(tmp, 0)
    p.float_(dst, ri, tmp)

    def down():
        p.fconst(tmp, 1.0)
        p.fop(dst, dst, "-", tmp)
        p.iconst(tmp, 1)
        p.iop(ri, ri, "-", tmp)
    p.if_(src, "LT", dst, down)


def _floor_f(p, src: int, dst: int) -> None:
    """Fdst = floorf(Fsrc), R12 clobbered. v0.5: o_sint and o_sinf called _floor with its int and
    its scratch register both R12, so the scale overwrote the truncation and floorf gave 0 for
    1 <= x < 2: sin_turns(ph) for ph in 0.75..1 left the polynomial's range (an error up to about
    1e-4, what the DSP's tremolo computed in v0.4, against live's exact maths; inaudible). Here the
    truncation stays in R12 and the scale is Fdst's own register, read before it is written."""
    p.trunc(12, src)
    p.iconst(dst, 0)
    p.float_(dst, 12, dst)

    def down():
        p.fconst(12, 1.0)
        p.fop(dst, dst, "-", 12)
    p.if_(src, "LT", dst, down)


def _sin_r(p) -> None:
    """F15 = _sin_r(F15) (turns, folded into -0.25..0.25)"""
    def hi():
        p.fconst(12, 0.5)
        p.fop(15, 12, "-", 15)

    def lo():
        p.fconst(12, -0.25)

        def neg():
            p.fconst(12, -0.5)
            p.fop(15, 12, "-", 15)
        p.if_(15, "LT", 12, neg)
    p.fconst(12, 0.25)
    p.if_(15, "GT", 12, hi, lo)
    p.fconst(12, float(LV.TWO_PI))
    p.fop(15, 15, "*", 12)                     # x
    p.fop(14, 15, "*", 15)                     # x2
    _horner(p, 13, 14, SIN_C)                  # p
    p.fop(14, 15, "*", 14)                     # x x2
    p.fop(14, 14, "*", 13)
    p.fop(15, 15, "+", 14)


def _o_exp2(g) -> None:
    p = g.p

    def body():
        def rest():
            p.fconst(12, 127.0)
            p.fop(15, 15, "MIN", 12)
            _floor(p, 15, 14, 13, 12)          # F14 = n, R13 = n
            p.fop(15, 15, "-", 14)             # f
            _horner(p, 14, 15, EXP2_C)
            p.iconst(12, 127)
            p.iop(13, 13, "+", 12)
            p.lsh(13, 13, 23)                  # 2^n
            p.fop(15, 14, "*", 13)
        p.fconst(12, -126.0)
        p.if_(15, "LT", 12, lambda: p.fconst(15, 0.0), rest)
    _leaf(p, "o_exp2", body)


def _o_sint(g) -> None:
    """sin_turns: _sin_r(ph - floorf(ph + 0.5))"""
    p = g.p

    def body():
        p.fconst(12, 0.5)
        p.fop(14, 15, "+", 12)
        _floor_f(p, 14, 13)
        p.fop(15, 15, "-", 13)
        _sin_r(p)
    _leaf(p, "o_sint", body)


def _o_sinf(g) -> None:
    p = g.p

    def body():
        p.fconst(12, 0.159154943)
        p.fop(14, 15, "*", 12)
        p.fconst(12, 0.5)
        p.fop(14, 14, "+", 12)
        _floor_f(p, 14, 13)                    # F13 = k
        p.fconst(12, 6.28125)
        p.fop(14, 13, "*", 12)
        p.fop(15, 15, "-", 14)
        p.fconst(12, 1.93530718e-3)
        p.fop(14, 13, "*", 12)
        p.fop(15, 15, "-", 14)
        p.fconst(12, 0.159154943)
        p.fop(15, 15, "*", 12)
        _sin_r(p)
    _leaf(p, "o_sinf", body)


def _o_sqrt(g) -> None:
    """Ravel's sqrtf: 0 for x <= 0; the seed 0x1fbd1df5 + bits >> 1, three Newton steps (recip)"""
    p, C = g.p, g.L.C

    def body():
        def rest():
            p.st(C["sq_x"], 15)
            p.lsh(14, 15, -1)
            p.iconst(12, 0x1FBD1DF5)
            p.iop(14, 12, "+", 14)             # y
            for _ in range(3):
                _recip_body(p, 14, 13, 15)     # F13 = recip(y)
                p.ld(15, C["sq_x"])
                p.fop(13, 15, "*", 13)
                p.fop(13, 14, "+", 13)
                p.fconst(12, 0.5)
                p.fop(14, 12, "*", 13)
            p.fpass(15, 14)
        p.fconst(12, 0.0)
        p.if_(15, "LE", 12, lambda: p.fconst(15, 0.0), rest)
    _leaf(p, "o_sqrt", body)


OLEAF = {"o_exp2": _o_exp2, "o_sint": _o_sint, "o_sinf": _o_sinf, "o_sqrt": _o_sqrt,
         "obi": _xs_leaf("obi", 2, VOICE["ns"], "bi"),
         "okb": _xs_leaf("okb", 2, VOICE["kns"], "bi"),        # v0.5: the key click's own noise
         "ojb": _xs_leaf("ojb", 2, VOICE["jns"], "bi")}        # v0.5: the jet's own noise


def exp2f(x) -> E:
    return Fn("o_exp2", x)


def expf(x) -> E:
    return Fn("o_exp2", w(x) * k(LV.LOG2E))


def sin_turns(x) -> E:
    return Fn("o_sint", x)


def sinf(x) -> E:
    return Fn("o_sinf", x)


def sqrtf(x) -> E:
    return Fn("o_sqrt", x)


def bi() -> E:
    return Fn("obi", Kc(0.0))


def kbi() -> E:
    return Fn("okb", Kc(0.0))


def jbi() -> E:
    return Fn("ojb", Kc(0.0))


class OG(Gen):
    """FASCIA's compiler with ORGAN's leaves"""

    def call_at(self, name: str, r: int) -> None:
        if name not in OLEAF:
            return super().call_at(name, r)
        p = self.p
        if r == 0:
            OLEAF[name](self)
            return
        p.fpass(r + 1, 0)
        p.fpass(0, r)
        OLEAF[name](self)
        p.fpass(r, 0)
        p.fpass(0, r + 1)

    def V(self, name, j: int = 0) -> Mv:
        return Mv("i", 2, VOICE[name] + j)

    # -- the voice's block ------------------------------------------------------------------
    def voice(self, t: int | None) -> None:
        p, C, L = self.p, self.L.C, self.L
        V = self.V
        if p.run:
            p.iconst(9, t)
            p.st(L.t_word, 9)
        self.vbase()
        self.stolen_check()
        self.read_note()
        # the life words: exactly 1, or 0; and the state's magic, or the voice is off
        for f in ("on", "pending", "fading"):
            self.ld(0, V(f))
            p.iconst(1, 1)
            p.if_(0, "NE", 1, lambda f=f: (p.iconst(0, 0), self.st(V(f), 0)), kind="i")
        self.ld(0, V("magic"))
        p.iconst(1, MAGIC)
        p.if_(0, "NE", 1, lambda: (self.iset(V("on"), 0), self.iset(V("fading"), 0)), kind="i")

        def note_on():
            self.new_note()
            p.ld(0, C["nn"])
            self.st(V("pnote"), 0)
            # v0.5: the trig's velocity (the frame's header word 52 + 2t, >> 8, at most 127, / 127)
            p.ld(9, L.t_word)
            p.iop(10, 9, "+", 9)
            PP.half(p, 4, FP_.VEL_OFFSET, 10)
            p.lsh(4, 4, -8)
            p.iconst(12, 127)
            p.iop(4, 4, "MIN", 12)
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.fconst(5, float(LV.INV127))
            p.fop(4, 4, "*", 5)
            self.st(V("tvel"), 4)
            self.iset(V("pending"), 1)
            self.ld(0, V("on"))
            self.st(V("fading"), 0)
        p.ld(0, C["trig"])
        p.ifz(0, "NE", note_on)
        self.ld(0, V("on"))
        self.ld(1, V("pending"))
        p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", self.read_knobs)
        self.ld(0, V("fading"))
        self.ld(1, V("on"))
        p.iop(0, 0, "AND", 1)

        def fade():
            self.iset(V("fading"), 0)
            self.iset(V("on"), 0)
            self.iset(self.c("fade"), 1)
            self.rt("o_render", self.render)

        def normal():
            self.icmp(V("pending"), "EQ", 1, self.strike)
            self.iset(self.c("fade"), 0)
            self.iflag(V("on"), lambda: self.rt("o_render", self.render), self.zeros)
        p.ifz(0, "NE", fade, normal)

    def vbase(self) -> None:
        """I2 = the slot's state: STATE + STRIDE t (t < 8), STATE2 + STRIDE (t - 8)"""
        p, L = self.p, self.L
        assert STRIDE == 4096 - 128
        p.ld(9, L.t_word)
        p.iconst(12, 7)
        p.iop(13, 9, "AND", 12)
        p.lsh(12, 13, 12)
        p.lsh(13, 13, 7)
        p.iop(12, 12, "-", 13)
        p.iconst(11, L.state)
        p.iconst(13, 8)
        p.if_(9, "GE", 13, lambda: p.iconst(11, L.state2), kind="i")
        p.iop(12, 11, "+", 12)
        p.seti(2, 12, "this slot's ORGAN voice")

    def _slot_word(self, base: int) -> None:
        p = self.p
        p.ld(9, self.L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, base)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)

    def stolen_check(self) -> None:
        """the guard left this voice out twice in one note (perc.guard.around): it rests"""
        p = self.p
        self._slot_word(self.L.stolen)
        p.ldi(0, 0, 1)

        def rest():
            p.iconst(0, 0)
            p.sti(0, 1, 0)
            self.iset(self.V("on"), 0)
            self.iset(self.V("fading"), 0)
        p.ifz(0, "NE", rest)
        PP.quiet_rest(p, self.L.quiet, self._slot_word,
                      lambda: (self.iset(self.V("on"), 0), self.iset(self.V("fading"), 0)))

    def new_note(self) -> None:
        """a trig: the guard's strikes against this slot start again"""
        p = self.p
        self._slot_word(self.L.strikes)
        p.iconst(0, 0)
        p.sti(0, 1, 0)

    def read_note(self) -> None:
        """the trig bit and the note (the frame's header word 2 + 2t, / 256), as FASCIA's"""
        p, C, L = self.p, self.L.C, self.L
        p.ld(0, TRIG_WORD)
        p.lsh(0, 0, -16)
        p.iconst(1, 1)
        p.ld(9, L.t_word)
        PP._shift_by(p, 1, 9)
        p.iop(0, 0, "AND", 1)
        p.st(C["trig"], 0)
        p.ld(9, L.t_word)
        p.iop(10, 9, "+", 9)
        PP.half(p, 8, NOTE_OFFSET, 10)
        p.iconst(12, -8)
        p.float_(8, 8, 12)
        p.st(C["nn"], 8)

    def read_knobs(self) -> None:
        """the 16 knobs from FASCIA's records' frame words (live.knob_of), and eff (live.eff_of)"""
        from ..fascia import machines as FM
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        PP.t146(p, 10, 9)
        p.st(C["k146"], 10)
        for j, ride in enumerate(LV.RIDES):
            _rid, slot, lo, top = FM.SLOTS[ride]
            assert lo == 0
            p.ld(10, C["k146"])
            PP.half(p, 4, 168 + 2 * slot, 10)
            p.lsh(4, 4, -8)
            p.iconst(12, top)
            p.iop(4, 4, "MIN", 12)
            if top != 127:
                p.iconst(12, 0)
                p.float_(4, 4, 12)
                p.fconst(6, 254.0 / (200 if top == 100 else 240))
                p.fop(4, 4, "*", 6)
                p.fconst(6, 0.502)
                p.fop(4, 4, "+", 6)
                p.trunc(4, 4)
            p.st(C[f"q{j}"], 4)
            if j == 0:                         # STOP: the option, (k 5) >> 7, at most 4
                p.lsh(12, 4, 2)
                p.iop(4, 12, "+", 4)
                p.lsh(4, 4, -7)
                p.iconst(12, 4)
                p.iop(4, 4, "MIN", 12)
                p.st(C["stop"], 4)
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.st(C[f"e{j}"], 4)
        # v0.5: a v0.4 sound (stock's defaults on pages 3 and 4's records: live.LEGACY): both pages at 0
        p.iconst(0, 1)
        p.st(C["fxon"], 0)
        for j, want in enumerate(LV.LEGACY):
            p.ld(4, C[f"q{16 + j}"])
            p.iconst(12, want)
            p.if_(4, "NE", 12, lambda: (p.iconst(0, 0), p.st(C["fxon"], 0)), kind="i")

        def legacy():
            p.fconst(4, 0.0)
            for j in range(16, 32):
                p.st(C[f"e{j}"], 4)
        p.ld(0, C["fxon"])
        p.ifz(0, "NE", legacy)

    # -- the strike (live.Voice: organ_note) ------------------------------------------------
    def strike(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, c = self.V, self.c
        self.iset(V("pending"), 0)
        self.ld(0, V("pnote"))
        p.lsh(12, 0, -23)
        p.iconst(13, 0xFF)
        p.iop(12, 12, "AND", 13)
        p.if_(12, "EQ", 13, lambda: p.fconst(0, 0.0), kind="i")
        p.st(C["tmp0"], 0)
        # note_hz: 440 exp2f((n - 69) (1/12))
        self.set(V("f"), k(440.0) * exp2f((c("tmp0") - k(69.0)) * kd(1.0, 12.0)))

        def fresh():                           # Organ(): every word zero, then the magic
            p.iconst(0, 0)
            for name in ("ns", "t", "chiff", "air_lp", "wind", "wind_v", "trem_ph", "ic1", "ic2",
                         "pe", "pph", "kc", "kprev", "rph", "rhz", "rlp", "cel_g", "rs", "kns", "mph0", "mph1",
                         "jns", "jv1", "jv2", "bk", "hph", "blp", "jj", "press", "dep", "eic1", "eic2"):
                self.st(V(name), 0)
            p.fconst(0, 1.0)
            self.st(V("pvel"), 0)
            self.st(V("lflp"), 0)                  # v0.41: Organ(): lflp 1.0
            p.iconst(0, 0)
            for name in ("ph", "dly", "cents"):
                for j in range(8):
                    self.st(V(name, j), 0)
            p.iconst(0, MAGIC)
            self.st(V("magic"), 0)
        self.ld(0, V("magic"))
        p.iconst(1, MAGIC)
        p.if_(0, "NE", 1, fresh, kind="i")
        # organ_note
        e = lambda j: c(f"e{j}")              # noqa: E731
        self.set(c("spread"), e(10) * kd(0.035, 127.0))
        self.set(c("windn"), e(12) * kd(4.0, 127.0))

        def seed():                            # ns = rng | 1, rng = 0x2545f491 + slot
            p.ld(9, L.t_word)
            p.iconst(12, 0x2545F491)
            p.iop(0, 12, "+", 9)
            p.iconst(12, 1)
            p.iop(0, 0, "OR", 12)
            self.st(V("ns"), 0)
        self.ld(0, V("ns"))
        p.ifz(0, "EQ", seed)
        self.fz(V("t"))
        p.fconst(0, 1.0)
        self.st(V("chiff"), 0)
        for j in range(8):
            self.set(V("dly", j), c("spread") * (bi() * k(0.5) + k(0.5)))
            self.set(V("cents", j), (c("windn") * k(0.5)) * bi())
            self.set(V("ph", j), bi() * k(0.5) + k(0.5))
        # v0.5: pages 3 and 4's strike (their own noises seeded once; no draw from the pipes')
        for name, add in (("kns", 0x3C6EF372), ("jns", 0x7F4A7C15)):
            def seed2(name=name, add=add):
                p.ld(9, L.t_word)
                p.iconst(12, (0x2545F491 + add) & 0xFFFFFFFF)
                p.iop(0, 12, "+", 9)
                p.iconst(12, 1)
                p.iop(0, 0, "OR", 12)
                self.st(V(name), 0)
            self.ld(0, V(name))
            p.ifz(0, "EQ", seed2)
        self.fz(V("hph"))
        p.fconst(0, 1.0)
        self.st(V("pe"), 0)
        self.st(V("kc"), 0)
        self.fz(V("pph"))
        self.fz(V("kprev"))
        self.fz(V("mph0"))
        self.fz(V("mph1"))
        self.cmp(c("e15") * kd(14.0, 127.0), "GT", k(0.01), lambda: self.set(V("cel_g"), k(1.0)),
                 lambda: self.fz(V("cel_g")))
        self.set(V("pvel"), V("tvel"))
        self.iset(V("on"), 1)

    # -- a block (live.Organ.render, x TRIM, and the steal's ramp) ----------------------------
    def render(self) -> None:
        """a block: live.Organ.render x TRIM (x the steal's ramp when the word `fade` is 1)"""
        p, C, L = self.p, self.L.C, self.L
        V, c = self.V, self.c
        e = lambda j: c(f"e{j}")              # noqa: E731
        dt = k(F(F(LV.SUB) * LV.DT))
        # v0.40 (the speed pass): the voice's 64 words in L1 while it renders (about 660 L2 accesses a
        # block: the ranks' phases and the block's state, every sample), then back. Every access to the
        # voice in here is I2's, or I0's from _i0 (the copy's address then): the same words, the same bits
        self.mirror(True)
        self.set(c("speech"), k(0.01) * exp2f(e(9) * kd(3.9, 127.0)))
        self.set(c("chiffk"), e(8) * kd(1.0, 127.0))
        self.set(c("air"), e(11) * kd(0.06, 127.0))
        self.set(c("windk"), e(12) * kd(1.0, 127.0))
        self.set(c("trem"), e(13) * kd(1.0, 127.0))
        self.set(c("trem_hz"), k(3.0) * exp2f(e(14) * kd(1.6, 127.0)))
        self.set(c("celeste"), e(15) * kd(14.0, 127.0))
        self.fz(c("tot"))
        self.fz(c("onset"))
        p.iconst(0, 0)
        p.st(C["nr"], 0)
        self.set(V("wind_v"), V("wind_v") + ((bi() - V("wind_v")) * dt) * k(3.0))
        self.set(V("wind"), V("wind") + ((V("wind_v") - V("wind")) * dt) * k(1.5))
        self.set(V("trem_ph"), V("trem_ph") + c("trem_hz") * dt)
        self.set(c("tmp0"), V("trem_ph"))
        self.ld(0, c("tmp0"))
        p.fpass(15, 0)
        _floor(p, 15, 14, 13, 12)
        p.fop(0, 0, "-", 14)
        self.st(V("trem_ph"), 0)
        self.set(c("tr"), c("trem") * sin_turns(V("trem_ph")))
        self.set(c("wob"), V("wind") * c("windk"))
        self.blocks_v05(dt)
        # the 32-sample sum: zeros
        p.iconst(0, L.A["yb"])
        p.seti(4, 0)
        p.fconst(5, 0.0)
        p.loop_r(10, BLOCK, lambda: p.stpost(4, 5), one=11)
        # the ranks, in order: their coefficients, and each one sounding summed into yb at once
        # (live: every coefficient first, then the ranks in the same order: the same sums)
        for kk in range(8):
            self.rank_timed(kk)
        # the level
        def big():
            self.set(c("tot"), (k(0.55) * recip(sqrtf(c("tot")))))
        self.cmp(c("tot"), "GT", k(1.0), big, lambda: self.set(c("tot"), k(0.55)))
        p.ld(0, C["stop"])
        p.iconst(12, 4)
        p.iop(0, 0, "MIN", 12)
        p.iconst(12, 0)
        p.iop(0, 0, "MAX", 12)
        p.lsh(0, 0, 2)
        p.iconst(12, L.tables + 4 * GAIN_AT)
        p.iop(0, 12, "+", 0)
        p.seti(1, 0)
        p.ldi(1, 0, 1)
        self.ld(0, c("tot"))
        p.fop(0, 0, "*", 1)
        p.st(C["tot"], 0)
        # the chiff's SVF: set(min(f 3, 9000), 5)
        self.set(c("hz"), V("f") * k(3.0))
        self.cmp(c("hz"), "LT", k(9000.0), None, lambda: self.set(c("hz"), k(9000.0)))
        # clampf(hz, 10, 0.9 NYQ): hz if 10 < hz < top, else top if hz > 10, else 10
        top = float(F(LV.NYQ * F(0.9)))

        def clamp_out():
            self.cmp(c("hz"), "GT", k(10.0), lambda: self.set(c("hz"), k(top)),
                     lambda: self.set(c("hz"), k(10.0)))
        self.cmp(c("hz"), "GT", k(10.0), lambda: self.cmp(c("hz"), "LT", k(top), None, clamp_out), clamp_out)
        self.set(c("tmp0"), (k(3.14159265) * c("hz")) * k(LV.DT))
        self.tanf("gt", "tmp0")
        self.set(c("a1"), recip(k(1.0) + c("gt") * (c("gt") + kd(1.0, 5.0))))
        self.set(c("a2"), c("gt") * c("a1"))
        self.set(c("a3"), c("gt") * c("a2"))
        # the onset's mean
        p.ld(0, C["nr"])

        def mean():
            p.ld(0, C["nr"])
            p.st(C["lo"], 0)
            self.set(c("ons"), c("onset") * recip(fi(self.ci("lo"))))
        p.ifz(0, "NE", mean, lambda: self.fz(c("ons")))
        self.set(c("ka"), k(0.3) + k(0.7) * c("ons"))
        self.post_setup(dt)
        # the samples: the noise, the chiff, the air, the level, TRIM, the ramp; the output test
        p.iconst(0, 0)
        p.st(C["bad"], 0)
        p.iconst(0, L.A["yb"])
        p.st(C["ybp"], 0)
        p.ld(9, L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.st(C["outp"], 0)
        p.iconst(0, L.tables + 4 * RAMP_AT)
        p.st(C["lo"], 0)

        def sample():
            p.ld(12, C["ybp"])
            p.seti(4, 12)
            if CORE_REG:
                self.core_reg()
            else:
                self.core_words()
            self.post_sample()
            p.ld(0, C["yv"])

            def ramp():
                p.ld(12, C["lo"])
                p.seti(3, 12)
                p.ldi(1, 0, 3)
                p.fop(0, 0, "*", 1)
            p.ld(1, C["fade"])
            p.ifz(1, "NE", ramp)
            self.bound_out()
        G_.timed_loop(p, C["cnt0"], C["outp"], C["dead"], BLOCK, sample, prev=lambda: self.ld(0, V("lfpad")))
        p.ld(12, C["outp"])                    # the block's last sample kept, for a block the deadline meets before its first
        p.seti(4, 12)
        p.ldi(0, -1, 4)
        self.st(V("lfpad"), 0)
        self._render_end(dt)

    def core_words(self) -> None:
        """a sample's first part through the block words (v0.40..): yv = the ranks' sum, the noise SVF's
        chiff and the air, x tot x TRIM (I4: this sample's yb word)"""
        p, C = self.p, self.L.C
        V, c = self.V, self.c
        if True:
            self.set(c("tmp0"), bi())
            # the SVF's band-pass on the noise
            self.set(c("tmp1"), c("tmp0") - V("ic2"))                                  # v3
            self.set(c("g"), c("a1") * V("ic1") + c("a2") * c("tmp1"))                 # v1
            self.set(c("lv"), (V("ic2") + c("a2") * V("ic1")) + c("a3") * c("tmp1"))  # v2
            self.set(V("ic1"), k(2.0) * c("g") - V("ic1"))
            self.set(V("ic2"), k(2.0) * c("lv") - V("ic2"))
            self.set(V("air_lp"), V("air_lp") + (c("tmp0") - V("air_lp")) * k(0.08))
            y = Mv("i", 4, 0) * kd(1.0, 127.0)
            y = y + ((((c("g") * c("chiffk")) * V("chiff")) * k(0.5)) + (V("air_lp") * c("air")) * c("ka"))
            y = (y * c("tot")) * k(LV.TRIM)
            self.ev(y, 0)
            p.st(C["yv"], 0)

    def core_reg(self) -> None:
        """core_words' operations in registers (CORE_REG): the noise (F0, the leaf's), then F1 ic2, F2 v3, F3 a1,
        F4 ic1, F5 v1 (g), F6 a2, F7 v2 (lv); every product and sum as the expression compiler's tree
        (a product's or a sum's two operands may swap: IEEE's x * y and x + y are the same bits either way, and
        a NaN operand gives the DSL's all-ones in either place). tmp0, tmp1, g and lv are not stored: every
        later reader (post_sample's edge and mix_pipe, the next block's ranks) sets them first. yv as before"""
        p, C = self.p, self.L.C
        V, c = self.V, self.c
        self.ev(bi(), 0)                       # F0 = tmp0 (the leaf: F0 and R12..R15 only)
        self.ld(1, V("ic2"))
        p.fop(2, 0, "-", 1)                    # v3 = tmp0 - ic2
        self.ld(3, c("a1"))
        self.ld(4, V("ic1"))
        p.fop(5, 3, "*", 4)                    # a1 ic1
        self.ld(6, c("a2"))
        p.fop(7, 6, "*", 2)                    # a2 v3
        p.fop(5, 5, "+", 7)                    # v1 = a1 ic1 + a2 v3
        p.fop(7, 6, "*", 4)                    # a2 ic1
        p.fop(7, 1, "+", 7)                    # ic2 + a2 ic1
        self.ld(8, c("a3"))
        p.fop(8, 8, "*", 2)                    # a3 v3
        p.fop(7, 7, "+", 8)                    # v2
        p.fconst(9, 2.0)
        p.fop(10, 9, "*", 5)
        p.fop(10, 10, "-", 4)
        self.st(V("ic1"), 10)                  # ic1 = 2 v1 - ic1
        p.fop(11, 9, "*", 7)
        p.fop(11, 11, "-", 1)
        self.st(V("ic2"), 11)                  # ic2 = 2 v2 - ic2
        self.ld(1, V("air_lp"))
        p.fop(2, 0, "-", 1)                    # tmp0 - air_lp
        p.fconst(3, 0.08)
        p.fop(2, 2, "*", 3)
        p.fop(1, 1, "+", 2)
        self.st(V("air_lp"), 1)                # air_lp += (tmp0 - air_lp) 0.08
        p.ldi(4, 0, 4)                         # this sample's yb
        p.fconst(6, kd(1.0, 127.0).v)
        p.fop(4, 4, "*", 6)                    # y = yb / 127
        self.ld(6, c("chiffk"))
        p.fop(6, 5, "*", 6)                    # g chiffk
        self.ld(8, V("chiff"))
        p.fop(6, 6, "*", 8)
        p.fconst(8, 0.5)
        p.fop(6, 6, "*", 8)                    # ((g chiffk) chiff) 0.5
        self.ld(8, c("air"))
        p.fop(8, 1, "*", 8)                    # air_lp air
        self.ld(10, c("ka"))
        p.fop(8, 8, "*", 10)                   # (air_lp air) ka
        p.fop(6, 6, "+", 8)
        p.fop(4, 4, "+", 6)                    # y + (... + ...)
        self.ld(8, c("tot"))
        p.fop(4, 4, "*", 8)
        p.fconst(8, k(LV.TRIM).v)
        p.fop(0, 4, "*", 8)                    # (y tot) TRIM
        p.st(C["yv"], 0)

    def bound_out(self) -> None:
        """a sample's end (F0: its value after the ramp): the bound, the store to the slot's buffer, the
        output test, the chiff's decay, the three pointers on"""
        p, C = self.p, self.L.C
        V, c = self.V, self.c
        # v0.41: the bound (LV.Voice.bound): past BOUND_K, K + (1 - K) u / (1 + u); NaN passes to the test
        p.st(C["yv"], 0)

        def over():
            self.set(c("bu"), (c("ba") - k(LV.BOUND_K)) * k(LV.BOUND_IR))
            self.set(c("ba"), k(LV.BOUND_K) + k(LV.BOUND_R) * (c("bu") * recip(k(1.0) + c("bu"))))
            self.cmp(c("yv"), "GT", k(0.0), lambda: self.set(c("yv"), c("ba")),
                     lambda: self.set(c("yv"), k(0.0) - c("ba")))
        self.set(c("ba"), ab(c("yv")))
        self.cmp(c("ba"), "GT", k(LV.BOUND_K), over)
        p.ld(0, C["yv"])
        p.ld(12, C["outp"])
        p.seti(3, 12)
        p.sti(0, 3, 0)
        p.iconst(1, 0x7F800000)
        p.iop(2, 0, "AND", 1)
        p.if_(2, "EQ", 1, lambda: (p.iconst(3, 1), p.st(C["bad"], 3)), kind="i")
        self.set(V("chiff"), V("chiff") * k(0.9992))
        self.cmp(V("chiff"), "LT", k(LV.CHIFF_FLOOR), lambda: self.fz(V("chiff")))
        for word in ("ybp", "outp", "lo"):
            p.ld(13, C[word])
            p.iconst(12, 4)
            p.iop(13, 12, "+", 13)
            p.st(C[word], 13)

    def _render_end(self, dt) -> None:
        """after the samples: t on, a blown voice cleared, the copy back"""
        p, C = self.p, self.L.C
        V = self.V
        self.set(V("t"), V("t") + dt)

        def blown():                           # live._check: silence, the voice off, its state cleared
            self.zeros()
            self.iset(V("on"), 0)
            self.iset(V("fading"), 0)
            self.iset(V("magic"), 0)
        p.ld(0, C["bad"])
        p.ifz(0, "NE", blown)
        self.mirror(False)                     # v0.40: the copy back (blown's words too), I2 the voice

    # -- v0.5: pages 3 and 4, the block's part (live.Organ.render after `wob`) ---------------
    def blocks_v05(self, dt) -> None:
        p, C = self.p, self.L.C
        V, c = self.V, self.c
        e = lambda j: c(f"e{j}")              # noqa: E731
        # CELESTE's fade
        def cel_on():
            def up():
                self.set(V("cel_g"), V("cel_g") + k(LV.CEL_STEP))
                self.cmp(V("cel_g"), "GT", k(1.0), lambda: self.set(V("cel_g"), k(1.0)))
            self.cmp(V("cel_g"), "LT", k(1.0), up)

        def cel_off():
            def down():
                self.set(V("cel_g"), V("cel_g") - k(LV.CEL_STEP))
                self.cmp(V("cel_g"), "LT", k(0.0), lambda: self.fz(V("cel_g")))
            self.cmp(V("cel_g"), "GT", k(0.0), down)
        self.cmp(c("celeste"), "GT", k(0.01), cel_on, cel_off)
        # the rotor
        self.set(c("rot"), e(22) * kd(1.0, 127.0))
        self.fz(c("rotc"))
        self.fz(V("rs"))

        def rotor():
            self.set(c("tgt"), k(0.6) * exp2f(e(23) * kd(3.55, 127.0)))
            self.cmp(V("rhz"), "LE", k(0.0), lambda: self.set(V("rhz"), c("tgt")),
                     lambda: self.set(V("rhz"), V("rhz") + ((c("tgt") - V("rhz")) * dt) * k(LV.ROT_SLEW)))
            self.set(V("rph"), V("rph") + V("rhz") * dt)
            self.wrap(V("rph"))
            self.set(V("rs"), sin_turns(V("rph")))
            self.set(c("rotc"), (c("rot") * k(8.0)) * sin_turns(V("rph") + k(0.25)))
        self.cmp(c("rot"), "GT", k(0.0), rotor)
        # the jet, the pressure, the break
        self.set(c("bb"), e(24) * kd(1.0, 127.0))
        self.set(c("brk"), e(26) * kd(1.0, 127.0))
        self.set(c("edge"), e(30) * kd(1.0, 127.0))
        self.set(c("tgt"), (e(28) * kd(1.0, 127.0)) + (e(31) * kd(1.0, 127.0)) * (V("pvel") - k(0.5)))
        self.clamp01("tgt")
        self.set(V("press"), c("tgt"))
        self.fz(V("jj"))

        def jet():
            self.set(c("fc"), k(1.5) * exp2f(e(25) * kd(5.3, 127.0)))
            self.set(c("aa"), (c("fc") * k(LV.TWO_PI)) * dt)
            self.cmp(c("aa"), "GT", k(1.0), lambda: self.set(c("aa"), k(1.0)))
            self.set(V("jv1"), V("jv1") + (jbi() - V("jv1")) * c("aa"))
            self.set(V("jv2"), V("jv2") + (V("jv1") - V("jv2")) * c("aa"))
            self.set(V("jj"), (V("jv2") * sqrtf(recip(c("aa")))) * k(3.5))
            self.clamp("jj", -float(LV.J_CLIP), float(LV.J_CLIP), voice=True)
        self.any_gt0(("bb", "brk", "edge"), jet)
        self.set(c("rotc"), c("rotc") + ((c("bb") * k(50.0)) * V("jj") + V("press") * k(15.0)))

        def brk_on():
            self.set(c("tgt"), ((V("jj") + V("press") * k(1.5)) - (k(2.2) - c("brk") * k(2.4))) * k(2.0))
            self.clamp01("tgt")
            self.cmp(c("tgt"), "GT", V("bk"), lambda: self.set(V("bk"), V("bk") + (c("tgt") - V("bk")) * k(LV.BK_UP)),
                     lambda: self.set(V("bk"), V("bk") + (c("tgt") - V("bk")) * k(LV.BK_DOWN)))
        self.cmp(c("brk"), "GT", k(0.0), brk_on, lambda: self.fz(V("bk")))
        self.set(V("dep"), V("bk") * (k(0.35) + e(27) * kd(1.0, 127.0)))

    # -- v0.5: live.Organ.post (pages 3 and 4, after the level and TRIM) ---------------------
    def flag(self, name: str, val: int) -> None:
        self.p.iconst(0, val)
        self.p.st(self.L.C[name], 0)

    def post_setup(self, dt) -> None:
        """post's block part. live runs it after render, when t is t + dt: tnew"""
        p, C, L = self.p, self.L.C, self.L
        V, c = self.V, self.c
        e = lambda j: c(f"e{j}")              # noqa: E731
        self.set(c("tnew"), V("t") + dt)
        # the percussion
        self.set(c("perc"), e(16) * kd(0.9, 127.0))
        self.flag("fpon", 0)

        def perc_on():
            self.set(c("pf"), V("f") * k(2.0))          # v0.6: the 2nd harmonic
            self.cmp(c("pf"), "LT", k(F(F(0.45) * F(LV.FS))), lambda: self.flag("fpon", 1))
            self.set(c("pinc"), c("pf") * k(LV.DT))
            self.set(c("tau"), k(0.04) * exp2f(e(17) * kd(5.2, 127.0)))
            self.set(c("pcoef"), expf(k(F(-LV.DT)) * recip(c("tau"))))
        self.cmp(c("perc"), "GT", k(0.0), perc_on, lambda: self.fz(V("pe")))
        # the key click
        self.set(c("kk"), e(19) * kd(0.48, 127.0))
        self.cmp(c("tnew"), "GT", k(LV.KC_TIME), lambda: self.fz(V("kc")))
        self.flag("fkon", 0)
        self.cmp(c("kk"), "GT", k(0.0), lambda: self.cmp(V("kc"), "GT", k(0.0), lambda: self.flag("fkon", 1)))
        # the mixture: its two pipes, if under 0.42 FS (live: fr < 0.42 FS)
        self.flag("fm0", 0)
        self.flag("fm1", 0)

        def mixt():
            # v0.6: MTUN, the mixture down 0..36 semitones: mt = exp2f(-floorf(e18 36/127 + 0.5)/12)
            self.set(c("tmp1"), e(LV.MTUN) * kd(36.0, 127.0) + k(0.5))
            self.ld(0, c("tmp1"))
            p.fpass(15, 0)
            _floor_f(p, 15, 14)
            p.fpass(0, 14)
            self.st(c("tmp1"), 0)
            self.set(c("mt"), exp2f((-c("tmp1")) * kd(1.0, 12.0)))
            for j, (ratio, gain) in enumerate(((6.0, 0.55), (16.0, 0.35))):
                def on(j=j, ratio=ratio, gain=gain):
                    self.flag(f"fm{j}", 1)
                    self.set(c(f"minc{j}"), (c("tmp0") * k(LV.DT)) * k(float(LV.ORG_N)))
                    self.set(c(f"mlv{j}"), (e(21) * kd(gain, 127.0)) * kd(1.0, 127.0))
                self.set(c("tmp0"), (V("f") * k(ratio)) * c("mt"))
                self.cmp(c("tmp0"), "LT", k(F(F(0.42) * F(LV.FS))), on)
        self.cmp(e(21), "GT", k(0.0), mixt)
        # the mixture's table: tables + 4 x 256 (3 stop + 1)
        p.ld(0, C["stop"])
        p.iconst(12, 4)
        p.iop(0, 0, "MIN", 12)
        p.iconst(12, 0)
        p.iop(0, 0, "MAX", 12)
        p.lsh(1, 0, 1)
        p.ipass(12, 1)
        p.iop(0, 12, "+", 0)                   # 3 stop
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)                   # + 1: the middle table
        _tab_off(p, 0, 12)
        pipe_base(p, L, 12)
        p.iop(0, 12, "+", 0)
        p.st(C["mtab"], 0)
        # v0.6: MCHR's target, the TRUMPET's middle table (the FLUTE's on a TRUMPET): 3 x 4 + 1, or 1
        p.ld(0, C["stop"])
        p.iconst(12, 4)
        p.iconst(1, 13)
        p.if_(0, "GE", 12, lambda: p.iconst(1, 1), kind="i")
        _tab_off(p, 1, 12)
        pipe_base(p, L, 12)
        p.iop(1, 12, "+", 1)
        p.st(C["mtab2"], 1)
        # the sum's flag: pon or kon or a mixture pipe
        p.ld(0, C["fpon"])
        p.ld(1, C["fkon"])
        p.iop(0, 0, "OR", 1)
        p.ld(1, C["fm0"])
        p.iop(0, 0, "OR", 1)
        p.ld(1, C["fm1"])
        p.iop(0, 0, "OR", 1)
        p.st(C["fxon"], 0)
        # the velocity's gain
        self.flag("fvon", 0)
        self.set(c("vg"), k(1.0))

        # v0.6: VELO is MCHR (the mixture's character, mix_pipe): no velocity gain
        self.set(c("mf"), e(LV.MCHR) * kd(1.0, 127.0))
        # the rotor's part
        self.flag("frot", 0)

        def rot_on():
            self.flag("frot", 1)
            self.set(c("am"), k(1.0) - (c("rot") * k(0.3)) * (k(0.5) + k(0.5) * V("rs")))
            self.set(c("rsw"), (c("rot") * k(0.5)) * (k(0.5) - k(0.5) * V("rs")))
        self.cmp(c("rot"), "GT", k(0.0), rot_on)
        # the bloom (v0.8: the breath's attack, so first): gb, and the breath's amount bpost = bb gb
        self.flag("fblon", 0)
        self.set(c("bpost"), c("bb"))

        def bl_on():
            self.flag("fblon", 1)
            self.set(c("tb"), k(0.03) * exp2f(e(29) * kd(6.7, 127.0)))
            self.set(c("gb"), k(1.0) - expf((-c("tnew")) * recip(c("tb"))))
            self.set(c("bpost"), c("bb") * c("gb"))
        self.cmp(e(29), "GT", k(0.0), bl_on)
        # page 4: the breath's level and darkening
        self.flag("fb", 0)
        self.set(c("lfl"), k(1.0))                 # v0.41: 1 without the breath (LV.Organ.post)

        def b_on():
            self.flag("fb", 1)
            self.set(c("lfl"), k(1.0) + (c("bpost") * k(0.45)) * V("jj"))
            self.cmp(c("lfl"), "LT", k(LV.LFL_MIN), lambda: self.set(c("lfl"), k(LV.LFL_MIN)))
            self.set(c("tmp1"), k(0.5) - k(0.5) * V("jj"))
            self.clamp01("tmp1")
            self.set(c("bdark"), (c("bpost") * k(0.5)) * c("tmp1"))
        self.cmp(c("bpost"), "GT", k(0.0), b_on)
        # v0.41: the breath's gain glides from lflp to lfl over the block (fgl: the breath on, or lflp not 1)
        self.set(c("lfp"), V("lflp"))
        self.set(c("dlf"), c("lfl") - c("lfp"))
        self.flag("fgl", 0)
        p.ld(0, C["fb"])
        p.ifz(0, "NE", lambda: self.flag("fgl", 1),
              lambda: self.cmp(c("lfp"), "NE", k(1.0), lambda: self.flag("fgl", 1)))
        self.set(V("lflp"), c("lfl"))
        self.fz(c("gi"))
        # the edge (and, v0.6, the bloom's breath scaled by it): its level and its SVF at f, q 6
        self.flag("feon", 0)
        self.cmp(c("edge"), "GT", k(0.0), lambda: self.flag("feon", 1))

        def e_on():
            self.set(c("eg"), c("edge") * k(2.0))
            p.ld(0, C["fblon"])
            p.ifz(0, "NE", lambda: self.set(c("eg"), c("eg") * c("gb")))
            self.set(c("eg"), ((c("eg") * (k(1.0) + (c("bpost") * k(0.5)) * V("jj"))) * c("tot")) * k(LV.TRIM))
            self.set(c("hz"), V("f"))
            top = float(F(LV.NYQ * F(0.9)))

            def clamp_out():
                self.cmp(c("hz"), "GT", k(10.0), lambda: self.set(c("hz"), k(top)),
                         lambda: self.set(c("hz"), k(10.0)))
            self.cmp(c("hz"), "GT", k(10.0), lambda: self.cmp(c("hz"), "LT", k(top), None, clamp_out), clamp_out)
            self.set(c("tmp0"), (k(3.14159265) * c("hz")) * k(LV.DT))
            self.tanf("gt", "tmp0")
            self.set(c("ea1"), recip(k(1.0) + c("gt") * (c("gt") + kd(1.0, 6.0))))
            self.set(c("ea2"), c("gt") * c("ea1"))
            self.set(c("ea3"), c("gt") * c("ea2"))
        p.ld(0, C["feon"])
        p.ifz(0, "NE", e_on)
        # the break's half-pitch
        self.flag("fhon", 0)

        def h_on():
            self.flag("fhon", 1)
            self.set(c("hinc"), (V("f") * k(0.5)) * k(LV.DT))
            self.set(c("hn"), recip(k(1.0) + V("dep") * k(0.5)))
        self.cmp(V("dep"), "GT", k(0.0), h_on)

    def post_sample(self) -> None:
        """post's sample part, on the block word yv"""
        p, C = self.p, self.L.C
        V, c = self.V, self.c

        def xsum():
            self.fz(c("x"))

            def perc():
                self.set(c("x"), c("x") + (sin_turns(V("pph")) * V("pe")) * c("perc"))
                self.set(V("pph"), V("pph") + c("pinc"))
                self.wrap(V("pph"))
                self.set(V("pe"), V("pe") * c("pcoef"))
                self.cmp(V("pe"), "LT", k(LV.CHIFF_FLOOR), lambda: self.fz(V("pe")))
            p.ld(0, C["fpon"])
            p.ifz(0, "NE", perc)

            def click():
                self.set(c("nz"), kbi())
                self.set(c("x"), c("x") + ((c("nz") - V("kprev")) * V("kc")) * c("kk"))
                self.set(V("kprev"), c("nz"))
                self.set(V("kc"), V("kc") * k(LV.KC_COEF))
            p.ld(0, C["fkon"])
            p.ifz(0, "NE", click)
            for j in range(2):
                p.ld(0, C[f"fm{j}"])
                p.ifz(0, "NE", lambda j=j: self.mix_pipe(j))
            self.set(c("yv"), c("yv") + (c("x") * k(0.45)) * c("vg"))
        p.ld(0, C["fxon"])
        p.ifz(0, "NE", xsum)
        p.ld(0, C["fvon"])
        p.ifz(0, "NE", lambda: self.set(c("yv"), c("yv") * c("vg")))
        def glide():                           # v0.41: v (lfp + dlf ((i + 1) / 32)), i + 1 counted in gi
            self.set(c("gi"), c("gi") + k(1.0))
            self.set(c("yv"), c("yv") * (c("lfp") + c("dlf") * (c("gi") * k(0.03125))))
        p.ld(0, C["fgl"])
        p.ifz(0, "NE", glide)

        def half():
            self.set(c("yv"), (c("yv") * (k(1.0) + V("dep") * sin_turns(V("hph")))) * c("hn"))
            self.set(V("hph"), V("hph") + c("hinc"))
            self.wrap(V("hph"))
        p.ld(0, C["fhon"])
        p.ifz(0, "NE", half)

        def dark():
            self.set(V("blp"), V("blp") + (c("yv") - V("blp")) * k(0.12))
            self.set(c("yv"), c("yv") + c("bdark") * (V("blp") - c("yv")))
        p.ld(0, C["fb"])
        p.ifz(0, "NE", dark)

        def edge():
            self.set(c("nz"), jbi())
            self.set(c("tmp1"), c("nz") - V("eic2"))                                    # v3
            self.set(c("g"), c("ea1") * V("eic1") + c("ea2") * c("tmp1"))               # v1
            self.set(c("lv"), (V("eic2") + c("ea2") * V("eic1")) + c("ea3") * c("tmp1"))
            self.set(V("eic1"), k(2.0) * c("g") - V("eic1"))
            self.set(V("eic2"), k(2.0) * c("lv") - V("eic2"))
            self.set(c("yv"), c("yv") + c("g") * c("eg"))
        p.ld(0, C["feon"])
        p.ifz(0, "NE", edge)

        def rotor():
            self.set(V("rlp"), V("rlp") + (c("yv") - V("rlp")) * k(0.15))
            self.set(c("yv"), c("yv") * c("am") + c("rsw") * (V("rlp") - c("yv")))
        p.ld(0, C["frot"])
        p.ifz(0, "NE", rotor)

    def mix_pipe(self, j: int) -> None:
        """a mixture pipe's sample: live.post's table read, x += a lv"""
        p, C = self.p, self.L.C
        V, c = self.V, self.c
        self.set(c("tmp0"), V(f"mph{j}") + c(f"minc{j}"))
        self.cmp(c("tmp0"), "GE", k(float(LV.ORG_N)), lambda: self.set(c("tmp0"), c("tmp0") - k(float(LV.ORG_N))))
        self.set(V(f"mph{j}"), c("tmp0"))
        p.ld(0, C["tmp0"])
        p.trunc(12, 0)
        p.iconst(13, LV.ORG_N - 1)
        p.iop(12, 12, "AND", 13)               # i0
        p.iconst(13, 0)
        p.float_(4, 12, 13)
        p.fop(4, 0, "-", 4)                    # fr
        p.iconst(13, 1)
        p.iop(13, 13, "+", 12)
        p.iconst(14, LV.ORG_N - 1)
        p.iop(13, 13, "AND", 14)               # i1
        p.lsh(12, 12, 2)
        p.lsh(13, 13, 2)
        p.ld(8, C["mtab"])
        p.iop(14, 8, "+", 12)
        p.seti(1, 14)
        p.ldi(5, 0, 1)
        p.iop(14, 8, "+", 13)
        p.seti(1, 14)
        p.ldi(6, 0, 1)
        p.fop(6, 6, "-", 5)
        p.fop(6, 6, "*", 4)
        p.fop(5, 5, "+", 6)                    # a

        def morph():                           # v0.6: MCHR: a + (b - a) mf, b the target's table
            p.ld(8, C["mtab2"])
            p.iop(14, 8, "+", 12)
            p.seti(1, 14)
            p.ldi(6, 0, 1)
            p.iop(14, 8, "+", 13)
            p.seti(1, 14)
            p.ldi(7, 0, 1)
            p.fop(7, 7, "-", 6)
            p.fop(7, 7, "*", 4)
            p.fop(6, 6, "+", 7)                # b
            p.fop(6, 6, "-", 5)
            p.ld(7, C["mf"])
            p.fop(6, 6, "*", 7)
            p.fop(5, 5, "+", 6)
        p.ld(6, C["mf"])
        p.fconst(7, 0.0)
        p.if_(6, "GT", 7, morph)
        p.st(C["tmp1"], 5)
        self.set(c("x"), c("x") + c("tmp1") * c(f"mlv{j}"))

    def wrap(self, mv) -> None:
        """MV = MV - floorf(MV)"""
        p, c = self.p, self.c
        self.set(c("tmp0"), mv)
        self.ld(0, c("tmp0"))
        p.fpass(15, 0)
        _floor(p, 15, 14, 13, 12)
        p.fop(0, 0, "-", 14)
        self.st(mv, 0)

    def clamp01(self, name: str) -> None:
        self.clamp(name, 0.0, 1.0)

    def clamp(self, name: str, lo: float, hi: float, voice: bool = False) -> None:
        """live.clampf(x, lo, hi): hi if x > hi, lo if x < lo"""
        m = self.V(name) if voice else self.c(name)
        self.cmp(m, "LT", k(lo), lambda: self.set(m, k(lo)),
                 lambda: self.cmp(m, "GT", k(hi), lambda: self.set(m, k(hi))))

    def any_gt0(self, names, fn) -> None:
        """FN if any of the block words NAMES is above 0 (live: a > 0 or b > 0 ...)"""
        p, C = self.p, self.L.C
        p.iconst(0, 0)
        p.st(C["fxon"], 0)
        for n_ in names:
            self.cmp(self.c(n_), "GT", k(0.0), lambda: (self.p.iconst(0, 1), self.p.st(C["fxon"], 0)))
        p.ld(0, C["fxon"])
        p.ifz(0, "NE", fn)

    def tanf(self, dst: str, src: str) -> None:
        """Ravel's tanf: sinf(x) / cosf(x), the cosine kept at least 1e-7 from 0"""
        c, p = self.c, self.p
        self.set(c("cc"), sinf(c(src) + k(1.57079633)))
        self.set(c("tmp1"), FP_.ab(c("cc")))

        def small():
            self.cmp(c("cc"), "LT", k(0.0), lambda: self.set(c("cc"), k(-1e-7)),
                     lambda: self.set(c("cc"), k(1e-7)))
        self.cmp(c("tmp1"), "LT", k(1e-7), small)
        self.set(c(dst), sinf(c(src)) * recip(c("cc")))

    def rank_timed(self, kk: int) -> None:
        """rank_call(kk) unless the deadline has passed (guard.DL_ALL, emit only): the ranks not run are never heard, as the
        samples' loop then fades from its first sample on"""
        p, C = self.p, self.L.C
        if not G_.DL_ALL or p.run:
            self.rank_call(kk)
            return
        if kk == 0:
            p.iconst(0, 0)
            p.st(C["dead"], 0)
        else:
            p.ld(0, C["dead"])
            p.ifz(0, "EQ", lambda: G_.deadline_word(p, C["dead"]))
        p.ld(0, C["dead"])
        p.ifz(0, "EQ", lambda: self.rank_call(kk))

    def rank_call(self, kk: int) -> None:
        """rank KK: its level, its constants and I0 = the voice + KK words, then the routine"""
        p, c = self.p, self.c
        e = lambda j: c(f"e{j}")              # noqa: E731
        if kk < 7:
            self.set(c("lv"), e(1 + kk) * kd(1.0, 127.0))
        else:
            self.cmp(self.V("cel_g"), "GT", k(0.0), lambda: self.set(c("lv"), (e(2) * kd(0.8, 127.0)) * self.V("cel_g")),
                     lambda: self.fz(c("lv")))
        self.set(c("mk"), k(F(F(1.0) - F(F(kk if kk < 7 else 1) * F(0.07)))))
        self.set(c("rat"), k(LV.RATIO[kk]))
        if kk < 7:
            self.fz(c("cx"))
        else:
            self.set(c("cx"), c("celeste"))
        self._i0(kk)
        self.rt("o_rank", self.rank)

    def mirror(self, into: bool) -> None:
        """the voice (vbase's address, L2) into A['mir'] (L1) and I2 there, or back and I2 the voice"""
        p, L = self.p, self.L
        assert VOICE_WORDS % 2 == 0
        self.vbase()                           # I2 = the voice; R12 its address
        if into:                               # read through I4, written through I1 (dsl.par: never I4's)
            p.seti(4, 12)
            p.iconst(12, L.A["mir"])
            p.seti(1, 12)
        else:
            p.seti(1, 12)
            p.iconst(12, L.A["mir"])
            p.seti(4, 12)

        def two():
            p.ldpost(0, 4)
            p.ldpost(13, 4)
            p.stpost(1, 0)
        if p.LW_COPY and L.A["mir"] % 8 == 0:
            p.copy_lw(VOICE_WORDS)
        else:
            p.loop_par(10, VOICE_WORDS // 2, two, one=11, tail=("st", 1, 13))
        if into:
            p.iconst(12, L.A["mir"])
            p.seti(2, 12, "this slot's ORGAN voice: its copy in L1")

    def _i0(self, kk: int) -> None:
        """I0 = I2 + KK words: v0.40, inside render, the voice's copy (A['mir']) + 4 KK"""
        p = self.p
        p.iconst(12, self.L.A["mir"] + 4 * kk)
        p.seti(0, 12, "rank's words (the copy's)")

    def rank(self) -> None:
        """a rank's coefficients (live.render's first loop) and, if it sounds, its samples (I0: the
        voice + the rank's index in words; lv, mk, rat, cx its level and constants)"""
        p, C, L = self.p, self.L.C, self.L
        V, c = self.V, self.c
        R = lambda name: Mv("i", 0, VOICE[name])      # noqa: E731  (this rank's word)
        self.set(c("age"), V("t") - R("dly"))
        self.set(c("tmp1"), c("speech") * c("mk"))                                       # sp

        def sounds():
            def onset():
                self.set(c("g"), k(1.0) - expf((-c("age")) * recip(c("tmp1"))))
            self.cmp(c("age"), "LE", k(0.0), lambda: self.fz(c("g")), onset)
            cents = ((((R("cents") - (k(1.0) - c("g")) * k(18.0)) + c("wob") * k(3.0)) + c("tr") * k(6.0)) + c("cx")) + c("rotc")
            self.set(c("cents"), cents)
            self.set(c("fr"), (V("f") * c("rat")) * exp2f(c("cents") * kd(1.0, 1200.0)))
            self.cmp(c("fr"), "GT", k(F(F(0.45) * F(LV.FS))), None, keep)

        def keep():
            self.set(c("lvl"), (c("lv") * c("g")) * ((k(1.0) + c("tr") * k(0.22)) + c("wob") * k(0.03)))
            self.set(c("inc"), (c("fr") * k(LV.DT)) * k(float(LV.ORG_N)))
            self.set(c("room"), k(F(F(0.45) * F(LV.FS))) * recip(c("fr")))

            def mid():
                self.set(c("sh"), (k(24.0) - c("room")) * k(LV.INV20))

            def low():
                self.set(c("tmp0"), (k(4.0) - c("room")) * k(LV.INV3))

                def pos():
                    self.cmp(c("tmp0"), "LT", k(1.0), None, lambda: self.set(c("tmp0"), k(1.0)))
                self.cmp(c("tmp0"), "GT", k(0.0), pos, lambda: self.fz(c("tmp0")))
                self.set(c("sh"), k(1.0) + c("tmp0"))
            self.cmp(c("room"), "GE", k(24.0), lambda: self.fz(c("sh")),
                     lambda: self.cmp(c("room"), "GE", k(4.0), mid, low))
            self.set(c("tot"), c("tot") + c("lv"))
            self.set(c("onset"), c("onset") + c("g"))
            p.ld(0, C["nr"])
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(C["nr"], 0)
            p.iconst(0, 0)
            p.st(C["lo"], 0)
            self.cmp(c("sh"), "LT", k(1.0), None, lambda: (p.iconst(0, 1), p.st(C["lo"], 0)))
            self.set(c("sh"), c("sh") - fi(self.ci("lo")))
            self.samples()
        self.cmp(c("lv"), "LT", k(0.002), None, sounds)

    def samples(self) -> None:
        """the rank's 32 samples (I0: its words) into yb: the table read (and the next table's, crossfaded)"""
        p, C, L = self.p, self.L.C, self.L
        # R8 = ta, R9 = tb: tables + 4 x 256 (3 stop + lo), + 1024
        p.ld(0, C["stop"])
        p.iconst(12, 4)
        p.iop(0, 0, "MIN", 12)
        p.iconst(12, 0)
        p.iop(0, 0, "MAX", 12)
        p.lsh(1, 0, 1)
        p.ipass(12, 1)
        p.iop(0, 12, "+", 0)                   # 3 stop
        p.ld(1, C["lo"])
        p.ipass(12, 1)
        p.iop(0, 12, "+", 0)
        _tab_off(p, 0, 12)
        pipe_base(p, L, 12)
        p.iop(8, 12, "+", 0)
        p.iconst(12, 4 * TAB_STRIDE)
        p.iop(9, 8, "+", 12)
        p.ldi(0, VOICE["ph"], 0)               # ph
        p.ld(1, C["inc"])                      # dp
        p.ld(2, C["lvl"])                      # lv
        p.ld(3, C["sh"])                       # sh

        def fast():
            """v0.40: the loop below without the crossfade (three ranks of four, every block), its
            constants out of the loop: F15 = 256.0, R7 = 0xFF, R3 = 0 (sh, unused here), R11 = 1
            (the loop's), and the store done in the count's instruction (dsl.loop_par). The same
            operations on the same values, in the same order: the same bits."""
            p.fconst(15, float(LV.ORG_N))
            p.iconst(7, LV.ORG_N - 1)
            p.iconst(3, 0)

            def one():
                p.fop(0, 0, "+", 1)
                p.if_(0, "GE", 15, lambda: p.fop(0, 0, "-", 15))
                p.trunc(12, 0)
                p.iop(12, 12, "AND", 7)        # i0
                p.float_(4, 12, 3)
                p.fop(4, 0, "-", 4)            # fr
                if TAB_GUARD:                  # i1's word is i0's next (the 257th: the first again)
                    p.lsh(12, 12, 2)
                    p.iop(14, 8, "+", 12)
                    p.seti(4, 14)              # (the table through I4, yb through I1)
                    p.ldi(5, 0, 4)
                    p.ldi(6, 1, 4)
                else:
                    p.iop(13, 11, "+", 12)
                    p.iop(13, 13, "AND", 7)    # i1
                    p.lsh(12, 12, 2)
                    p.lsh(13, 13, 2)
                    p.iop(14, 8, "+", 12)
                    p.seti(4, 14)              # (the table through I4, yb through I1: the store beside
                    p.ldi(5, 0, 4)             # the count is I1's, dsl.par never I4's)
                    p.iop(14, 8, "+", 13)
                    p.seti(4, 14)
                    p.ldi(6, 0, 4)
                p.fop(6, 6, "-", 5)
                p.ldi(13, 0, 1)                # out
                p.fop(6, 6, "*", 4)
                p.fop(5, 5, "+", 6)            # a
                p.fop(5, 5, "*", 2)
                p.fop(13, 13, "+", 5)
            p.iconst(12, L.A["yb"])
            p.seti(1, 12)
            p.loop_par(10, BLOCK, one, one=11, tail=("st", 1, 13))

        def body(xf: bool):
            if not xf:
                return fast()

            def one():
                p.fop(0, 0, "+", 1)
                p.fconst(4, float(LV.ORG_N))
                p.if_(0, "GE", 4, lambda: p.fop(0, 0, "-", 4))
                p.trunc(12, 0)
                p.iconst(13, LV.ORG_N - 1)
                p.iop(12, 12, "AND", 13)       # i0
                p.iconst(13, 0)
                p.float_(4, 12, 13)
                p.fop(4, 0, "-", 4)            # fr
                if TAB_GUARD:                  # i1's word is i0's next (the 257th: the first again)
                    p.lsh(12, 12, 2)
                    p.iop(14, 8, "+", 12)
                    p.seti(1, 14)
                    p.ldi(5, 0, 1)
                    p.ldi(6, 1, 1)
                else:
                    p.iconst(13, 1)
                    p.iop(13, 13, "+", 12)
                    p.iconst(14, LV.ORG_N - 1)
                    p.iop(13, 13, "AND", 14)   # i1
                    p.lsh(12, 12, 2)
                    p.lsh(13, 13, 2)
                    p.iop(14, 8, "+", 12)
                    p.seti(1, 14)
                    p.ldi(5, 0, 1)
                    p.iop(14, 8, "+", 13)
                    p.seti(1, 14)
                    p.ldi(6, 0, 1)
                p.fop(6, 6, "-", 5)
                p.fop(6, 6, "*", 4)
                p.fop(5, 5, "+", 6)            # a
                # (v0.40: the crossfade's loop: without one, fast())
                p.iop(14, 9, "+", 12)
                p.seti(1, 14)
                p.ldi(6, 0, 1)
                if TAB_GUARD:
                    p.ldi(7, 1, 1)
                else:
                    p.iop(14, 9, "+", 13)
                    p.seti(1, 14)
                    p.ldi(7, 0, 1)
                p.fop(7, 7, "-", 6)
                p.fop(7, 7, "*", 4)
                p.fop(6, 6, "+", 7)        # b
                p.fop(6, 6, "-", 5)
                p.fop(6, 6, "*", 3)
                p.fop(5, 5, "+", 6)        # a + (b - a) sh
                p.fop(5, 5, "*", 2)
                p.ldi(6, 0, 4)
                p.fop(6, 6, "+", 5)
                p.stpost(4, 6)
            p.iconst(12, L.A["yb"])
            p.seti(4, 12)
            p.loop_r(10, BLOCK, one, one=11)
        p.fconst(4, 0.001)
        p.if_(3, "GT", 4, lambda: body(True), lambda: body(False))
        p.sti(VOICE["ph"], 0, 0)

    def zeros(self) -> None:
        p, L = self.p, self.L
        p.ld(9, L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.seti(4, 0, "the slot's buffer")
        p.fconst(5, 0.0)
        p.loop_r(10, BLOCK, lambda: p.stpost(4, 5), one=11)


def voice(p, L: Layout, t: int | None = None) -> OG:
    """one slot's ORGAN block, inside FASCIA's walk: I5 is FASCIA's scratch base (+ WIN words), as
    FASCIA's own voice sets it; constants may come from FASCIA's pool (filled at the walk's entry)"""
    g = OG(p, L)
    saved = p.scr_on
    p.iconst(0, L.base5)
    p.seti(5, 0, "the scratch's base + WIN words")
    p.scr_on = True
    g.voice(t)
    p.scr_on = saved
    return g


def run_voice(L: Layout, read, t: int, mem=None):
    """the model: one slot's block on memory READ (and MEM's earlier writes). -> (Prog, mem)"""
    mem = mem or Mem(read)
    p = FProg("run", mem=mem)
    p.pool = {}
    p.spill = None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L, t)
    return p, mem


def layout() -> Layout:
    from ..waverider import dsp
    return Layout(FP_.layout(), dsp.ORGAN_TABLES_DDR)
