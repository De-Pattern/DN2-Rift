"""FASCIA 2 in the walk: one slot's block (docs/fascia2/DESIGN.md). program.V2 is the voice, its words absolute in L1; this
copies a slot's voice there from its L2 home and back, reads the track's records, the trig, the note-off, and writes the
slot's buffer. Not in the build yet (2026-12-21).

A slot in L2 (STATE + STRIDE t, as every machine of the walk): SLOT's words, then the voice's (program.STATE and its modes).
A trig while a voice sounds: one block more of it, faded out, and the new note struck on the next (as FASCIA 1).
"""
from __future__ import annotations

import struct

from ..fascia import machines as FM
from ..fascia import program as FP_
from ..fascia.program import BLOCK, BUFFERS, NOTE_OFFSET, OFF_WORD, STRIDE, TRIG_WORD, VEL_OFFSET, Mv, St
from ..organ import program as OP
from ..perc import program as PP
from ..perc.dsl import bits, f32
from . import machines as M2
from . import model as M
from . import program as P

MAGIC = 0x46534332                         # 'FSC2'
SLOT = St().w("on", "pending", "fading", "magic", "off", "pnote", "pvel", "seed")
assert [SLOT[x] for x in ("on", "pending", "fading")] == [FP_.VOICE[x] for x in ("on", "pending", "fading")]
HOME = SLOT.n                              # the voice's own words, after them
assert 4 * (HOME + len(P.STATE) + P.MODE_WORDS * 2 * P.NCOUP) <= STRIDE
CH = ("EXCT", "BODY", "MATL")
RECS = P.KNOBS + CH
WORK = ("trig", "vv", "k146", "vba", "pick0", "pick1", "pick2")
# the option a knob picks -> model.py's index
PERM = {c: [getattr(M, a).index(n) for n in M2.CHOICES[c]] for c, a in zip(CH, ("EXCITERS", "BODIES", "MATERIALS"))}
NOPT = 8                                   # words a choice in the PERM table
TAB = {"KREC": P.TABLE_WORDS, "PERM": P.TABLE_WORDS + 2 * len(RECS)}
TABLE_WORDS = TAB["PERM"] + NOPT * len(CH)


def tables_bytes() -> bytes:
    """the voice's tables, then a record a control (its frame offset | top << 16, the scale to 0..127 or 0), then PERM"""
    ws = []
    for c in RECS:
        _rid, slot, lo, top = M2.SLOTS[c]
        assert lo == 0
        ws += [168 + 2 * slot | top << 16, 0 if top == 127 else bits(f32(127.0 / top))]
    for c in CH:
        ws += (PERM[c] + [0] * NOPT)[:NOPT]
    out = P.tables_bytes() + struct.pack(f"<{len(ws)}I", *ws)
    assert len(out) == 4 * TABLE_WORDS
    return out


class Layout(P.Layout):
    """the voice's words in FASCIA 1's transient arrays (after the pool's constants, which every machine reads)"""

    def __init__(self, fascia: FP_.Layout, tables: int, lines: int, lines_stride: int):
        super().__init__(fascia.arrays, tables, fascia.sin)
        self.fl = fascia
        self.state, self.state2 = fascia.state, fascia.state2
        self.t_word = fascia.C["t"]
        self.stolen, self.strikes, self.quiet = fascia.stolen, fascia.strikes, fascia.quiet
        self.scratch, self.scratch_end, self.base5 = fascia.scratch, fascia.scratch_end, fascia.base5
        self.lines, self.lines_stride = lines, lines_stride
        at = self.end
        for n in WORK:
            self.C[n] = at
            at += 4
        self.end = at
        assert self.end <= fascia.rets, (hex(self.end), hex(fascia.rets))


class Slot(P.V2):
    vbase_, _slot_word, new_note, zeros = OP.OG.vbase, OP.OG._slot_word, OP.OG.new_note, OP.OG.zeros

    def S(self, n: str) -> Mv:
        return Mv("i", 2, SLOT[n], isint=True)

    def home(self) -> None:
        self.p.ld(12, self.L.C["vba"])
        self.p.seti(2, 12, "the slot's words")

    def bit(self, word: int, shift: int) -> None:
        """R0 = the slot's bit of the frame's mask WORD"""
        p = self.p
        p.ld(0, word)
        if shift:
            p.lsh(0, 0, shift)
        p.iconst(1, 1)
        p.ld(9, self.L.t_word)
        PP._shift_by(p, 1, 9)
        p.iop(0, 0, "AND", 1)

    def fresh(self) -> None:
        """nothing sounding; the slot's noise seeded"""
        p = self.p
        for n in ("on", "pending", "fading", "off", "pnote", "pvel"):
            self.iset(self.S(n), 0)
        p.ld(9, self.L.t_word)
        p.iconst(12, 0x2545F491)
        p.iop(0, 9, "+", 12)
        self.st(self.S("seed"), 0)
        self.iset(self.S("magic"), MAGIC)

    def stolen_check(self) -> None:
        """the guard's word: it left this voice out, so it rests; and a released voice under the AMP rests when quiet"""
        p = self.p

        def rest():
            self.iset(self.S("on"), 0)
            self.iset(self.S("fading"), 0)
        self._slot_word(self.L.stolen)
        p.ldi(0, 0, 1)
        p.ifz(0, "NE", lambda: (p.iconst(0, 0), p.sti(0, 1, 0), rest()))
        PP.quiet_rest(p, self.L.quiet, self._slot_word, rest)

    def read_knobs(self) -> None:
        """every record: 0..127 rounded as machines.knob; a knob x 1/127 into its q word, a choice's int into its pick word"""
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        PP.t146(p, 10, 9)
        p.st(C["k146"], 10)
        self.point(4, L.tables + 4 * TAB["KREC"])

        def value():
            """R4 = the control's 0..127; I4 on to the next record"""
            p.ldpost(5, 4)
            p.ldpost(6, 4)
            p.iconst(12, 0xFFFF)
            p.iop(8, 5, "AND", 12)
            p.ld(10, C["k146"])
            p.iop(10, 8, "+", 10)
            PP.half(p, 3, 0, 10)
            p.lsh(3, 3, -8)
            p.lsh(5, 5, -16)
            p.iop(3, 3, "MIN", 5)

            def scaled():
                p.iconst(12, 0)
                p.float_(3, 3, 12)
                p.fop(3, 3, "*", 6)
                p.fconst(12, 0.502)
                p.fop(3, 3, "+", 12)
                p.trunc(3, 3)
            p.ifz(6, "NE", scaled)

        def knob():
            value()
            p.iconst(12, 0)
            p.float_(3, 3, 12)
            p.fconst(12, float(P.LV.INV127))
            p.fop(3, 3, "*", 12)
            p.stpost(2, 3)
        self.point(2, C["q_" + P.KNOBS[0]])
        p.loop_r(7, len(P.KNOBS), knob, one=11)
        self.point(2, C["pick0"])
        p.loop_r(7, len(CH), lambda: (value(), p.stpost(2, 3)), one=11)
        self.home()

    def pick(self, j: int, to: str) -> None:
        """TO = model.py's index of the option choice J's knob picks"""
        p, C = self.p, self.L.C
        n = len(M2.CHOICES[CH[j]])
        p.ld(8, C[f"pick{j}"])
        p.iconst(12, n)
        p.mul_ssi(8, 8, 12)
        p.lsh(8, 8, -7)
        p.iconst(12, n - 1)
        p.iop(8, 8, "MIN", 12)
        p.lsh(8, 8, 2)
        p.iconst(12, self.L.tables + 4 * (TAB["PERM"] + NOPT * j))
        p.iop(12, 12, "+", 8)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.st(C[to], 0)

    def tune(self) -> None:
        """semis from stock's word (live.Voice: tw)"""
        p, C = self.p, self.L.C
        p.ld(10, C["k146"])
        PP.half(p, 4, 168 + 2 * M2.SLOTS["TUNE"][1], 10)
        p.iconst(12, FM.TUNE_LO)
        p.iop(4, 4, "MAX", 12)
        p.iconst(12, FM.TUNE_HI)
        p.iop(4, 4, "MIN", 12)
        p.iconst(12, -FM.TUNE_ZERO)
        p.iop(4, 12, "+", 4)
        p.iconst(12, 0)
        p.float_(4, 4, 12)
        p.fconst(5, 1.0 / 256.0)
        p.fop(4, 4, "*", 5)
        p.st(C["semis"], 4)

    def carry(self, out: bool) -> None:
        """the voice's words between L2 and L1: STATE and the modes it has (two sets for COUPLED; the count bounded, so a
        damaged word copies no further than its room)"""
        p, C, L = self.p, self.L.C, self.L
        n_at, b_at = HOME + P.STATE.index("nm"), HOME + P.STATE.index("body")
        self.home()
        if out:
            p.ld(8, C["nm"])
            p.ld(9, C["body"])
        else:
            p.ldi(8, n_at, 2)
            p.ldi(9, b_at, 2)
        p.iconst(12, P.COUPLED)
        p.if_(9, "EQ", 12, lambda: p.lsh(8, 8, 1), kind="i")
        p.iconst(12, 0)
        p.iop(8, 8, "MAX", 12)
        p.iconst(12, 2 * P.NCOUP)
        p.iop(8, 8, "MIN", 12)
        p.lsh(8, 8, P.MODE_WORDS.bit_length() - 1)
        p.iconst(12, len(P.STATE))
        p.iop(10, 8, "+", 12)
        p.ld(12, C["vba"])
        p.iconst(13, 4 * HOME)
        p.iop(12, 12, "+", 13)
        p.seti(1 if out else 4, 12)
        p.iconst(12, L.base)
        p.seti(4 if out else 1, 12)
        p.loop_r(10, None, lambda: (p.ldpost(0, 4), p.stpost(1, 0)), one=11)

    def line_at(self) -> None:
        """the slot's lines (worked out each block, so never a kept address)"""
        p, L = self.p, self.L
        p.ld(8, L.t_word)
        p.iconst(12, 15)
        p.iop(8, 8, "AND", 12)
        p.iconst(12, L.lines_stride)
        p.mul_ssi(8, 8, 12)
        p.iconst(12, L.lines)
        p.iop(8, 8, "+", 12)
        p.st(L.C["line"], 8)

    def out(self, fade: bool) -> None:
        p = self.p
        p.ld(9, self.L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.seti(4, 0, "the slot's buffer")
        self.point(1, self.L.sums)
        if fade:
            p.fconst(6, 1.0)
            p.fconst(7, 1.0 / BLOCK)

        def one():
            p.ldpost(5, 1)
            if fade:
                p.fop(6, 6, "-", 7)
                p.fop(5, 5, "*", 6)
            p.stpost(4, 5)
        p.loop_r(10, BLOCK, one, one=11)

    def run_block(self) -> None:
        """a block of the voice in L1"""
        self.line_at()
        self.ld(0, self.S("off"))
        self.p.ifz(0, "NE", lambda: self.iset(self.i("released"), 1))
        self.block()
        self.home()

    def voice(self, t: int | None = None) -> None:
        p, C, L, S = self.p, self.L.C, self.L, self.S
        if p.run:
            p.iconst(9, t)
            p.st(L.t_word, 9)
        self.vbase_()
        p.st(C["vba"], 12)
        self.ld(0, S("magic"))
        p.iconst(1, MAGIC)
        p.if_(0, "NE", 1, self.fresh, kind="i")
        self.stolen_check()
        self.bit(OFF_WORD, 0)
        p.ifz(0, "NE", lambda: self.iset(S("off"), 1))

        def note_on():
            self.new_note()
            p.ld(9, L.t_word)
            p.iop(10, 9, "+", 9)
            PP.half(p, 8, NOTE_OFFSET, 10)
            p.iconst(12, -8)
            p.float_(8, 8, 12)
            self.st(S("pnote"), 8)
            p.ld(9, L.t_word)
            p.iop(10, 9, "+", 9)
            PP.half(p, 4, VEL_OFFSET, 10)
            p.lsh(4, 4, -8)
            p.iconst(12, 127)
            p.iop(4, 4, "MIN", 12)
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.fconst(5, float(P.LV.INV127))
            p.fop(4, 4, "*", 5)
            self.st(S("pvel"), 4)
            self.iset(S("pending"), 1)
            self.ld(0, S("on"))
            self.st(S("fading"), 0)
            self.iset(S("off"), 0)                       # (a trig and an off in one block: the note wins)
        self.bit(TRIG_WORD, -16)
        p.ifz(0, "NE", note_on)

        def sounding():
            self.rt("f2_knobs", self.read_knobs)
            self.icmp(S("on"), "NE", 0, lambda: self.carry(False))

            def fade():
                self.rt("f2_run", self.run_block)
                self.out(True)
                self.home()
                self.ld(0, self.i("rng"))
                self.st(S("seed"), 0)
                self.iset(S("fading"), 0)
                self.iset(S("on"), 0)

            def plain():
                def strike():
                    self.iset(S("pending"), 0)
                    for j, to in enumerate(("exct", "body", "matl")):
                        self.pick(j, to)
                    self.tune()
                    self.line_at()
                    for a, b in (("pnote", "note"), ("pvel", "vel"), ("seed", "rng")):
                        self.ld(0, S(a))
                        p.st(C[b], 0)
                    self.rt("f2_strike", self.strike)
                    self.home()
                    self.iset(S("on"), 1)
                self.icmp(S("pending"), "NE", 0, strike)
                self.rt("f2_run", self.run_block)
                self.out(False)
                self.home()
                self.ld(0, self.i("rng"))
                self.st(S("seed"), 0)
                self.icmp(self.i("done"), "NE", 0, lambda: self.iset(S("on"), 0), lambda: self.carry(True))
            self.icmp(S("fading"), "NE", 0, fade, plain)
        self.ld(0, S("on"))
        self.ld(1, S("pending"))
        p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", sounding, self.zeros)


def voice(p, L: Layout, t: int | None = None) -> Slot:
    """one slot's block inside the walk (I5 the scratch's base, as every machine sets it)"""
    g = Slot(p, L)
    saved = p.scr_on
    p.iconst(0, L.base5)
    p.seti(5, 0, "the scratch's base + WIN words")
    p.scr_on = True
    g.voice(t)
    p.scr_on = saved
    return g


def run_voice(L: Layout, t: int, mem):
    p = FP_.FProg("run", mem=mem)
    p.pool, p.spill = {}, None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L, t)
    return p


def layout() -> Layout:
    from ..waverider import dsp
    fl = FP_.layout()
    return Layout(fl, fl.tables, dsp.FSC2_LINES_DDR, dsp.FSC2_LINES_STRIDE)
