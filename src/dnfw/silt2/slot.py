"""SILT 2 in the walk: one slot's block (docs/silt2/DESIGN.md). The voice is model.py's own source (translate.py) on words in L1; this copies
what a slot keeps there and back, reads the track's records, the trig and the note-off, and writes the slot's buffer. Not in the build yet.

A slot in L2 (STATE + STRIDE t, as every machine of the walk): SLOT's words, the voice's kept words (translate.STATE), the players' records
(read in place, never copied). Its lines in DDR, two sets: a voice begins on lines that read 0, so the set not playing is cleared, CLEAR words
a block, and a note takes it. A note that comes before it is clear (the first 16 ms after a machine is picked, a roll that fast) waits, at most 4.7 ms:
clearing a whole set in one block took 77,000 cycles, which the guard would refuse.
A trig while a voice sounds: one block more of it, faded out, and the new note after it (as FASCIA). A note is set up in a silent block of its
own (0.7 ms) and plays from the next: set up and first block together were the machine's dearest block by 12,000 cycles (2026-12-22)."""
from __future__ import annotations

import json
import pathlib
import struct

from ..fascia import program as FP_
from ..fascia.program import BLOCK, NOTE_OFFSET, OFF_WORD, STRIDE, TRIG_WORD, VEL_OFFSET, Mv, St
from ..fascia2 import program as F2P
from ..fascia2 import slot as F2S
from ..perc import guard as G
from ..perc import program as PP
from ..perc.dsl import bits, f32
from ..silt import machines as M1
from . import live as V
from . import model as M
from . import program as SP
from . import translate as TR

# the guard's least time for a note, by the players it can have (2026-12-22, rprof NOHOOK, each at its heaviest, x 1.28: the unit's clock): one line 31,778
# cycles at its first block, two players 36,222, four (an ensemble on DEEP) 47,161. Nothing else moves it by more than 2,000
FLOOR_SOLO, FLOOR_PAIR, FLOOR = 40_700, 46_400, 59_400
MAGIC = 0x53495432                         # 'SIT2'
SLOT = St().w("on", "pending", "fading", "magic", "off", "pnote", "pvel", "seed", "set", "dirty", "ran")
assert [SLOT[x] for x in ("on", "pending", "fading")] == [FP_.VOICE[x] for x in ("on", "pending", "fading")]
HOME = SLOT.n
PLAYERS = HOME + TR.STATE
SLOT_WORDS = PLAYERS + TR.stride(TR.record(TR.proto_player())) * M.PLAYERS
assert 4 * (PLAYERS + TR.stride(TR.record(TR.proto_player())) * M.PLAYERS) <= STRIDE
KNOBS, CH = M.CONTROLS[:24], M.CONTROLS[24:]
assert M.CONTROLS == M1.CONTROLS and all(len(M.CHOICES[c]) == len(M1.CHOICES[c]) for c in CH)
RECS = M.CONTROLS + ("GLISS",)             # (GLISS again, as an integer: 64 is none)
KREC = {c: j for j, c in enumerate(RECS)}
# the lines: a word before each holds its last one (the kernels read a pair)
LINES = (M.LINE,) + (M.PLINE,) * M.PLAYERS
SET_WORDS = sum(n + 1 for n in LINES)
LINES_STRIDE = 0xC080                      # a slot's two sets (SILT 1's 48 KB and 128 bytes)
assert 8 * SET_WORDS <= LINES_STRIDE
GAP = True                                 # 2026-12-22, the auditor's F117: a note that waits after blocks the guard left out drops the note before (it was
#                                            already silent: it came back at its full level for a block, a step 24 times the largest elsewhere). False: it sounds on, then fades
CLEAR, CLEAR_HELD, CLEAR_NOW = 256, 512, 1024   # a block; while the note before sounds on, a new one waiting (a roll under 19 ms a note); and while a note waits for it (all of a set: 7 blocks, 4.7 ms)
TUNE_SLOT, TUNE_ZERO = 25, 64 << 8         # the frame's word for TUNE as a destination: 256 a semitone


def records_bytes() -> bytes:
    """a record a control: its frame offset | options << 16 (0: a knob) | top << 24, then the scale to 0..127 or 0"""
    ws = []
    for c in RECS:
        _rid, slot, lo, top = M1.SLOTS[c]
        assert lo == 0
        ws += [168 + 2 * slot | len(M.CHOICES.get(c, ())) << 16 | top << 24, 0 if top == 127 else bits(f32(127.0 / top))]
    return struct.pack(f"<{len(ws)}I", *ws)


REC_WORDS = 2 * len(RECS)
_POOL = None


def pool() -> dict:
    global _POOL
    if _POOL is None:
        _POOL = TR.share(V.Voice(M.panel(), 60, 0.8))
    return _POOL


def least(c: str, names) -> int:
    """the first frame value (the word's high byte) whose option of choice C is one of NAMES: those are its last ones"""
    n, top = len(M.CHOICES[c]), M1.SLOTS[c][3]
    opt = [M.CHOICES[c][min((v if top == 127 else int(v * (127.0 / top) + 0.502)) * n >> 7, n - 1)] for v in range(top + 1)]
    at = [v for v, o in enumerate(opt) if o in names]
    assert at == list(range(at[0], top + 1)), (c, names)
    return at[0]


def guard_floor(p, t_word: int) -> None:
    """guard.around's floor_code: R13 = the patch's floor, from slot t's frame words. Clobbers R0, R3, R5, R12, I1, I12"""
    def from_(c, names, then, else_=None):
        PP.half(p, 3, 168 + 2 * M1.SLOTS[c][1], 5)
        p.lsh(3, 3, -8)
        p.iconst(12, least(c, names))
        p.if_(3, "GE", 12, then, else_, kind="i")
    p.ld(5, t_word)
    PP.t146(p, 5, 5)
    p.iconst(13, FLOOR_SOLO)
    from_("MODE", M.MODES[1:], lambda: from_("QUAL", ("DEEP",), lambda: p.iconst(13, FLOOR), lambda: p.iconst(13, FLOOR_PAIR)))
    from ..perc import guard as G
    G.floor_to_hard(p)


class Layout(TR.Words):
    """the voice's words in FASCIA 1's transient arrays, as FASCIA 2's"""

    def __init__(self, fascia: FP_.Layout, tables: int, lines: int, lines_stride: int):
        self.fl = fascia
        super().__init__(fascia.arrays, fascia.rets - 4 * TR.RETS, fascia.sin, fascia.rets - 4 * TR.RETS, pool())
        self.state, self.state2 = fascia.state, fascia.state2          # (the slots' homes: vbase)
        self.t_word = fascia.C["t"]
        self.stolen, self.strikes, self.quiet = fascia.stolen, fascia.strikes, fascia.quiet
        self.scratch, self.scratch_end, self.base5 = fascia.scratch, fascia.scratch_end, fascia.base5
        self.lines, self.lines_stride = lines, lines_stride
        assert 8 * SET_WORDS <= lines_stride, (8 * SET_WORDS, lines_stride)
        self.recs, self.tab_at = tables, tables + 4 * REC_WORDS
        first = self.reserve(24)
        for j, c in enumerate(KNOBS):                                  # (in the records' order: one loop reads them)
            self.C["self.k." + c] = first + 4 * j
        first = self.reserve(len(CH))
        for j, c in enumerate(CH):
            self.C["self.p." + c] = first + 4 * j
        for n in ("vba", "k146", "note", "vel"):
            self.word(n)


class Slot(TR.Gen):
    vbase_, _slot_word, new_note, zeros = F2S.Slot.vbase_, F2S.Slot._slot_word, F2S.Slot.new_note, F2S.Slot.zeros
    home, bit, stolen_check = F2S.Slot.home, F2S.Slot.bit, F2S.Slot.stolen_check
    voice_: V.Voice

    def S(self, n: str) -> Mv:
        return Mv("i", 2, SLOT[n], isint=True)

    def w(self, name: str) -> Mv:
        return Mv("a", self.L.word(name), isint=True)

    def fresh(self) -> None:
        """nothing sounding, neither set of lines clean; the slot's noise seeded"""
        p = self.p
        for n in ("on", "pending", "fading", "off", "pnote", "pvel", "set"):
            self.iset(self.S(n), 0)
        self.iset(self.S("dirty"), SET_WORDS)
        p.ld(9, self.L.t_word)
        p.iconst(12, 0x2545F491)
        p.iop(0, 9, "+", 12)
        self.st(self.S("seed"), 0)
        self.iset(self.S("magic"), MAGIC)

    # -- the records --------------------------------------------------------------------------------------------------
    def value(self) -> None:
        """R3 = the control's 0..127, or its option's number; I4 on to the next record. (machines.knob's rounding)"""
        p = self.p
        p.ldpost(5, 4)
        p.ldpost(6, 4)
        p.iconst(12, 0xFFFF)
        p.iop(8, 5, "AND", 12)
        p.ld(10, self.L.C["k146"])
        p.iop(10, 8, "+", 10)
        PP.half(p, 3, 0, 10)
        p.lsh(3, 3, -8)
        p.lsh(8, 5, -24)
        p.iop(3, 3, "MIN", 8)

        def scaled():
            p.iconst(12, 0)
            p.float_(3, 3, 12)
            p.fop(3, 3, "*", 6)
            p.fconst(12, 0.502)
            p.fop(3, 3, "+", 12)
            p.trunc(3, 3)
        p.ifz(6, "NE", scaled)
        p.lsh(8, 5, -16)
        p.iconst(12, 0xFF)
        p.iop(9, 8, "AND", 12)

        def option():
            p.mul_ssi(8, 3, 9)
            p.lsh(3, 8, -7)
            p.iconst(12, 1)
            p.iop(8, 9, "-", 12)
            p.iop(3, 3, "MIN", 8)
        p.ifz(9, "NE", option)

    def read_knobs(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        PP.t146(p, 10, 9)
        p.st(C["k146"], 10)
        self.point(4, L.recs)

        def knob():
            self.rt("s2_value", self.value)
            p.iconst(12, 0)
            p.float_(3, 3, 12)
            p.fconst(12, float(V.F(1.0 / 127.0)))
            p.fop(3, 3, "*", 12)
            p.stpost(2, 3)

        def choice():
            self.rt("s2_value", self.value)
            p.stpost(2, 3)
        self.point(2, C["self.k." + KNOBS[0]])
        p.loop_r(7, len(KNOBS), knob, one=11)
        self.point(2, C["self.p." + CH[0]])
        p.loop_r(7, len(CH), choice, one=11)
        self.rt("s2_value", self.value)
        p.st(L.word("self.p.GLISS"), 3)
        p.ld(10, C["k146"])
        PP.half(p, 4, 168 + 2 * TUNE_SLOT, 10)
        for op, x in (("MAX", 4 << 8), ("MIN", 124 << 8)):
            p.iconst(12, x)
            p.iop(4, 4, op, 12)
        p.iconst(12, -TUNE_ZERO)
        p.iop(4, 12, "+", 4)
        p.iconst(12, 0)
        p.float_(4, 4, 12)
        p.fconst(5, 100.0 / 256.0)
        p.fop(4, 4, "*", 5)
        p.st(L.word("self.k.CENT"), 4)
        p.fconst(4, 120.0)                                             # (SILT 1's: the DSP is not told the tempo)
        p.st(L.word("self.bpm"), 4)
        self.home()

    # -- the lines ------------------------------------------------------------------------------------------------------
    def set_at(self, other: bool) -> None:
        """R8 = the address of the set playing, or of the OTHER (worked out each time, never a kept address)"""
        p, L = self.p, self.L
        p.ld(8, L.t_word)
        p.iconst(12, 15)
        p.iop(8, 8, "AND", 12)
        p.iconst(12, L.lines_stride)
        p.mul_ssi(8, 8, 12)
        p.iconst(12, L.lines)
        p.iop(8, 8, "+", 12)
        self.ld(9, self.S("set"))
        p.iconst(12, 1)
        p.iop(9, 9, "AND", 12)
        if other:
            p.iop(9, 12, "-", 9)
        p.iconst(12, 4 * SET_WORDS)
        p.mul_ssi(9, 9, 12)
        p.iop(8, 8, "+", 9)

    def clear(self, most: int) -> None:
        """MOST words of the other set, or what is left of it"""
        p, S = self.p, self.S

        def some():
            self.ld(10, S("dirty"))
            p.iconst(12, SET_WORDS)
            p.iop(10, 10, "MIN", 12)                                   # (whatever the word holds: inside the set)
            p.iconst(12, most)
            p.iop(11, 10, "MIN", 12)
            p.iop(9, 10, "-", 11)
            self.st(S("dirty"), 9)
            p.lsh(9, 9, 2)
            p.iop(8, 8, "+", 9)
            p.seti(1, 8)
            p.ipass(10, 11)
            p.iconst(0, 0)
            p.loop_r(10, None, lambda: p.stpost(1, 0), one=11)
        self.icmp(S("dirty"), "GT", 0, lambda: (self.set_at(True), some()))

    def lines_at(self) -> None:
        """each line's place and length into its words, the players' records' place"""
        p, L = self.p, self.L
        size = TR.stride(TR.record(TR.proto_player()))
        p.ld(12, L.C["vba"])
        p.iconst(13, 4 * PLAYERS)
        p.iop(12, 12, "+", 13)
        p.st(L.players, 12)
        p.seti(1, 12)
        self.set_at(False)
        at = 1
        for j, n in enumerate(LINES):
            p.iconst(12, 4 * at)
            p.iop(0, 8, "+", 12)
            p.iconst(9, n)
            if j == 0:
                p.st(L.line + 4 * SP.Q_["base"], 0)
                p.st(L.line + 4 * SP.Q_["n"], 9)
            else:
                p.sti(size * (j - 1) + SP.Q_["base"], 1, 0)
                p.sti(size * (j - 1) + SP.Q_["n"], 1, 9)
            at += n + 1

    # -- the block ------------------------------------------------------------------------------------------------------
    def carry(self, out: bool) -> None:
        """the voice's kept words between L2 and L1"""
        p, L = self.p, self.L
        p.ld(12, L.C["vba"])
        p.iconst(13, 4 * HOME)
        p.iop(12, 12, "+", 13)
        p.seti(1 if out else 4, 12)
        p.iconst(12, L.kept)
        p.seti(4 if out else 1, 12)
        p.loop_r(10, TR.STATE, lambda: (p.ldpost(0, 4), p.stpost(1, 0)), one=11)

    def out(self, fade: bool) -> None:
        p = self.p
        p.ld(9, self.L.t_word)
        p.lsh(12, 9, 2)
        p.iconst(11, F2S.BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.seti(4, 0, "the slot's buffer")
        self.point(1, self.L.blocks + 4 * 3 * M.SUB)
        p.fconst(6, 1.0)
        p.fconst(7, 1.0 / BLOCK if fade else 0.0)

        def one():
            p.ldpost(5, 1)
            p.fop(6, 6, "-", 7)
            p.fop(5, 5, "*", 6)
            p.stpost(4, 5)
        p.loop_r(10, BLOCK, one, one=11)

    def tr(self) -> TR.T:
        return TR.T(self, self.L, self.voice_)

    def run_block(self) -> None:
        """a block of the voice in L1"""
        self.lines_at()
        self.ld(0, self.S("off"))
        self.p.ifz(0, "NE", lambda: self.iset(self.w("self.gate"), 0))
        t = self.tr()
        t.inline(None, t.method(self.voice_, "block"), [TR.Obj(self.voice_, "self.")])
        self.home()

    def note(self) -> None:
        """a voice begun: on the clean set of lines, the slot's noise going on"""
        p, S = self.p, self.S
        self.iset(S("pending"), 0)
        self.ld(9, S("set"))
        p.iconst(12, 1)
        p.xor(9, 9, 12, 13)
        self.st(S("set"), 9)
        self.iset(S("dirty"), SET_WORDS)
        self.lines_at()
        for a, b in (("pnote", "note"), ("pvel", "vel"), ("seed", "self.rng.s")):
            self.ld(0, S(a))
            p.st(self.L.word(b), 0)
        t = self.tr()
        TR.start(t, self.voice_, t.at("note"), t.at("vel"))
        self.lines_at()                                                # (the players' records were cleared)
        self.home()
        self.iset(S("on"), 1)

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
            p.fconst(5, float(V.F(1.0 / 127.0)))
            p.fop(4, 4, "*", 5)
            self.st(S("pvel"), 4)
            self.iset(S("pending"), 1)
            self.ld(0, S("on"))
            self.st(S("fading"), 0)
            self.iset(S("off"), 0)                       # (a trig and an off in one block: the note wins)
        self.bit(TRIG_WORD, -16)
        p.ifz(0, "NE", note_on)
        if GAP:
            def gap():                                       # (`ran`: the guard's block count when this slot last ran)
                p.ld(0, G.BLOCKS)
                self.ld(1, S("ran"))
                p.iop(0, 0, "-", 1)
                p.iconst(1, 1)
                p.if_(0, "GT", 1, lambda: self.iset(S("fading"), 0), kind="i")
            self.icmp(S("pending"), "NE", 0, gap)
            p.ld(0, G.BLOCKS)
            self.st(S("ran"), 0)

        def sounding():
            self.rt("s2_knobs", self.read_knobs)

            def fade():
                self.carry(False)
                self.rt("s2_run", self.run_block)
                self.out(True)
                self.home()
                self.ld(0, self.w("self.rng.s"))
                self.st(S("seed"), 0)
                self.iset(S("fading"), 0)
                self.iset(S("on"), 0)

            def begins():                                    # its lines are clear, or it waits; set up now, heard from the next block
                self.clear(CLEAR_NOW)

                def set_up():
                    self.note()
                    self.ld(0, self.w("self.rng.s"))
                    self.st(S("seed"), 0)
                    self.carry(True)
                    self.home()
                self.icmp(S("dirty"), "GT", 0, lambda: None, set_up)
                self.zeros()

            def plain():
                self.carry(False)
                self.home()
                self.rt("s2_run", self.run_block)
                self.out(False)
                self.home()
                self.ld(0, self.w("self.rng.s"))
                self.st(S("seed"), 0)
                self.icmp(self.w("self.rest"), "NE", 0, lambda: (self.iset(S("on"), 0), self.iset(S("fading"), 0)),
                          lambda: (self.carry(True), self.home()))

            def struck():                                    # the note before sounds on until the new one's lines are clear, then fades
                self.icmp(S("dirty"), "GT", 0, lambda: (self.clear(CLEAR_HELD), self.home(), self.rt("s2_plain", plain)), fade)
            self.icmp(S("fading"), "NE", 0, struck, lambda: self.icmp(S("pending"), "NE", 0, begins, lambda: self.rt("s2_plain", plain)))
        self.ld(0, S("on"))
        self.ld(1, S("pending"))
        p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", sounding, self.zeros)
        self.home()
        self.clear(CLEAR)


def voice(p, L: Layout, t: int | None = None) -> Slot:
    """one slot's block inside the walk (I5 the scratch's base, as every machine sets it)"""
    g = Slot(p, L)
    g.voice_ = V.Voice(M.panel(), 60, 0.8)
    saved = p.scr_on
    p.iconst(0, L.base5)
    p.seti(5, 0, "the scratch's base + WIN words")
    p.scr_on = True
    g.voice(t)
    p.scr_on = saved
    return g


_LAYOUT = None


def layout() -> Layout:
    """the build's (one: its tables' places are given as its code is made, and kept)"""
    global _LAYOUT
    if _LAYOUT is None:
        from ..waverider import dsp
        _LAYOUT = Layout(FP_.layout(), dsp.SILT2_TABLES_DDR, dsp.SILT_DELAY_DDR, LINES_STRIDE)
        tables_bytes(_LAYOUT)
    return _LAYOUT


def run_voice(L: Layout, t: int, mem):
    p = FP_.FProg("run", mem=mem)
    p.pool, p.spill = {}, None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L, t)
    return p


def words_of(L: Layout) -> list[int]:
    """the records, then every table the voice's code placed as it was made"""
    out = list(struct.unpack(f"<{REC_WORDS}I", records_bytes()))
    for a, w in sorted(L.table_words()):
        assert a == L.recs + 4 * len(out), "a gap in the tables"
        out.append(w)
    return out


def tables_bytes(L: Layout) -> bytes:
    p = FP_.FProg("emit")
    p.pool, p.spill = {}, None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L).emit_rts()
    ws = words_of(L)
    return struct.pack(f"<{len(ws)}I", *ws)


TABLES_JSON = pathlib.Path(__file__).parent / "tables.json"


def write_tables_json() -> None:
    """the tables as the build reads them (no numpy there: dsp._silt2_tables)"""
    from ..waverider import dsp
    data = tables_bytes(Layout(FP_.layout(), dsp.SILT2_TABLES_DDR, dsp.SILT_DELAY_DDR, LINES_STRIDE))
    ws = [f"{x:08x}" for x in struct.unpack(f"<{len(data) // 4}I", data)]
    TABLES_JSON.write_text(json.dumps({"note": "generated by scripts/gen_fascia_asm.py from dnfw.silt2.slot; do not edit", "words": ws}) + "\n",
                           encoding="utf-8", newline="\n")


def kept_tables() -> list[int]:
    return [int(w, 16) for w in json.loads(TABLES_JSON.read_text())["words"]]
