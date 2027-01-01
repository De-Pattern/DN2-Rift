"""STRATA's DSP program (machine type 29): `dnfw.strata.live.Voice` on the SHARC, in PERC's two-backend DSL on
FASCIA's expression compiler with ORGAN's leaves, as SPALL's is. The same calls are the assembly text and, run in
Python, its exact model; test_strata_program holds the run mode to live.Voice bit for bit.

**Where it runs.** Inside FASCIA's program (fascia.asm): FASCIA's walk renders a slot whose frame type word is
29 with this, under the same guard. Its voice lives in the slot's FASCIA state; the walk's type change clears
its magic.

**The voice.** A header (the life words, the generators, the clocks, BLUR's all-passes) and twelve partial
records of RW words. Every loop over the partials walks the records with I3 (`recs`); a partial's partner
(COHE) and its neighbour (RING) are reached through their records' addresses, kept in the record (cpa, nxa),
with I0. Code room is short in fascia.asm, so nothing is unrolled over the partials.

**The tables** (DDR): the 24 knobs' records (KREC), the materials' log2 ratios (MAT, 8 x 12) and tilts, the
harmonic series' log2 (LOG2K), EROD's hash words (JK, CELLK) and SEED's 128 start words (SEEDW).
"""
from __future__ import annotations

import pathlib
import os
import re
import struct

import numpy as np

from ..fascia import program as FP_
from ..fascia.program import E, Kc, Mv, Fn, St, recip, ab, mx, _xs_leaf, STRIDE, BLOCK, BUFFERS
from ..organ import program as OP
from ..organ.program import exp2f, expf, sin_turns
from ..perc import guard as GD_
from ..perc import program as PP
from ..perc.dsl import Mem, f32, bits, flt
from . import live as LV
from .field_dsp import FieldGen

# 2026-12-30 (the owner: STRATA FIELD, docs on the bench): the events among the partials, in the program at all. "all": every STRATA voice plays FIELD
# (the cost trial). False: not a word or an instruction of it
# (DNFW_FIELD=0 in the environment leaves it out: the word layouts are made at import)
from .machines import FIELD                     # noqa: E402  (the switch is there: the ColdFire half reads it without numpy)

F = np.float32
TYPE = 29
NK = 24
N = LV.N
MAGIC = 0x53545241                     # 'STRA'
assert BLOCK == LV.BLOCK
CTRL = LV.CONTROLS

VOICE = St().w("on", "pending", "fading")
assert [VOICE[x] for x in ("on", "pending", "fading")] == [FP_.VOICE[x] for x in ("on", "pending", "fading")]
VOICE.w("magic", "rng", "nrng", "eseed", "t", "flow", "se", "vel").w("ap", n=8)
REC0 = VOICE.n
PR = St().w("ph", "sp", "spn", "amp", "da", "walk", "lvl", "off", "birth", "cpa", "nxa", "inc", "rel", "tgt",
            "lr", "kf", "l2k", "jk", "nz", "ew", "es").w("mr", n=4)      # (ew, es: live.ERO_HOLD, 1.0 or 0)
if FIELD:
    PR.w("fenv", "ftg", "fkick", "ffall", "fnow", "fpow")
    VOICE.w("frng", "fen", "fnext", "fd", "fref", "fge", "fgt", "fkm", "fkf", "fwas").w("fans", n=9)
RW = PR.n
VOICE.w("rec", n=N * RW)
# Off (2026-12-24): it saved 2,500 cycles a block of 17,700 and took the highs 15 to 28 dB down (HARM, STRING): too much sound for too little time
LIGHT = False                           # 2026-12-24 (the owner's two-day order): a note struck in a crowded frame (guard.if_crowded) sounds at most
LIGHT_N = LV.LIGHT_N                    # its first LIGHT_N partials for its whole length (DENS capped). False: as before
if LIGHT:
    VOICE.w("light")
if LV.LEV_LINE:
    VOICE.w("levp")                     # 0.62-t24 (live.LEV_LINE): the last block's level
VOICE_WORDS = VOICE.n
assert VOICE.n < FP_.VOICE["FO"] + FP_.FORM["wetok"]
assert 4 * VOICE_WORDS <= STRIDE

TAB = {}
_at = 0
for _nm, _n in (("KREC", 4 * NK), ("MAT", LV.NMAT * N), ("TILT", LV.NMAT), ("LOG2K", N), ("JK", N), ("CELLK", 64),
                ("SEEDW", 128)):
    TAB[_nm] = (_at, _n)
    _at += _n
TABLE_WORDS = _at


def _krec() -> list[int]:
    from . import machines as SM
    from ..fascia import machines as FM
    out = []
    for cn in SM.CONTROLS:
        _rid, slot, lo, top = SM.SLOTS[cn]               # (TUNE: stock's record with STOCK_TUNE; set again after the loop)
        assert lo == 0
        scale = 0 if top == 127 else bits(f32(254.0 / (200 if top == 100 else 240)))
        out += [168 + 2 * slot, top, 0, scale]
    return out


def _fine_knobs() -> tuple:
    """live.FINE: every knob on a whole 0..127 record but TUNE (read again below) and SEED"""
    from . import machines as SM
    return tuple(j for j, c in enumerate(CTRL) if LV.FINE and SM.SLOTS[c][3] == 127 and c not in ("TUNE", "SEED"))


def tables_bytes() -> bytes:
    ws = _krec()
    ws += [bits(x) for row in LV.MAT_LR for x in row]
    ws += [bits(x) for x in LV.MAT_TILT]
    ws += [bits(x) for x in LV.LOG2K]
    ws += list(LV.JK)
    ws += list(LV.CELLK)
    ws += [(0x2545F491 + s * LV.SEED_MUL) & 0xFFFFFFFF for s in range(128)]
    assert len(ws) == TABLE_WORDS
    return struct.pack(f"<{TABLE_WORDS}I", *ws)


def write_ddr_json() -> None:
    import json
    from . import ddr
    words = [f"{x:08x}" for x in struct.unpack(f"<{TABLE_WORDS}I", tables_bytes())]
    ddr.DDR_JSON.write_text(json.dumps({"note": "generated by scripts/gen_fascia_asm.py from dnfw.strata; do not edit",
                                        "words": words}) + "\n", encoding="utf-8", newline="\n")


def k(x) -> Kc:
    return Kc(float(F(x)))


SLEAF = {"tbi": _xs_leaf("tbi", 2, VOICE["rng"], "bi"), "tnb": _xs_leaf("tnb", 2, VOICE["nrng"], "bi"),
         "tnu": _xs_leaf("tnu", 2, VOICE["nrng"], "u01")}


if FIELD:
    SLEAF["tfu"] = _xs_leaf("tfu", 2, VOICE["frng"], "u01")


def v_bi() -> E:
    return Fn("tbi", Kc(0.0))


def n_bi() -> E:
    return Fn("tnb", Kc(0.0))


def n_u01() -> E:
    return Fn("tnu", Kc(0.0))


INV12 = float(F(F(1.0) / F(12.0)))
FS = float(F(LV.FS))
LN_60DB = float(F(6.9078))


def note_hz(n) -> E:
    return k(440.0) * exp2f((n - k(69.0)) * k(INV12))


def t60(t) -> E:
    return expf(k(0.0) - k(LN_60DB) * recip(t * k(FS)))


_SRC = pathlib.Path(__file__).read_text(encoding="utf-8")
if FIELD:
    _SRC += pathlib.Path(__file__).with_name("field_dsp.py").read_text(encoding="utf-8") + ' c("fs0") c("fs1") c("fs2") c("fdep") c("fdep1") c("fdep2") '
WORDS = tuple(sorted(set(re.findall(r'\bc\("([A-Za-z_0-9]+)"\)', _SRC))
                     | set(re.findall(r'\bci\("([A-Za-z_0-9]+)"\)', _SRC))
                     | set(re.findall(r'\bC\["([A-Za-z_0-9]+)"\]', _SRC))
                     | set(re.findall(r'\b(?:to_int|flag|bump)\("([A-Za-z_0-9]+)"', _SRC))
                     | {"trig", "nn", "k146", "cnt0", "cnt1", "cnt2", "krp", "kep", "vba", "outp", "rp", "tf", "bc0", "bc1", "bc2", "bc3"}))
# fresh-eyes (2026-12-18): TICK_L1. The sample loop on L1 and registers, bit for bit live.Voice's: the twelve partials'
# hot words (inc, ph, da, amp, rel, the partner's offset) are copied once a block from the voice's records (L2: about
# 4 cycles an access on the unit) into the scratch (L1), the last samples in two arrays that swap roles each sample
# (no copy of sp a sample), the sine inline (no leaf call), every loop value in a register, and ph, amp, sp, spn copied
# back after the 32 samples. The same float operations in the same order as `tick` (the old loop, kept: False).
# With it on, a record's nxa word holds 4 x its partner's index (set at the note), not its neighbour's address.
TICK_L1 = True
# fresh-eyes (2026-12-18): SKIP_SILENT (with TICK_L1). A partial whose level and ramp are both +0 adds +-0 to the
# sample's sum: on a block where nothing reads its sample (COHE, RING and BED all off) it gets its phase's step only,
# no sine, on the block's first 31 samples; the last sample runs every partial in full, so each partial's last sample
# (sp, which a later block's COHE or RING would read) is what it always was. The sum starts from +0, so leaving out a
# +-0 never changes it. The same output and state to the bit (live.py unchanged). The test costs four instructions a
# live partial, so it is only made on a block that has a silent partial at all (fsk, found once a block with the
# ramps); every other block runs the loop without it. DENS at its MACHINE SEL value leaves 4 of 12 silent.
SKIP_SILENT = True
# 2026-12-22 (the owner: slim STRATA, the same sound): BY_PARTIAL. With COHE, RING and BED off no partial reads another's sample, so the loops
# are turned round: a partial's 32 samples in registers, added to the slot's buffer, then the next partial. Each sample's sum is added in the
# same order from the same +0, so it is bit for bit the old loop's. The sine without a branch: a phase past 1 or a half turn less its truncation,
# and the fold at a quarter turn as 2 clip(r, 1/4) - r (r, 1/2 - r and -1/2 - r exactly). False: the loop as before
BY_PARTIAL = True
# 2026-12-23 (f23 on 0.62-t13; the owner's unit on 0.62-t4, GUARD OFF: our part 80,000 cycles past LIMIT on every block): DEADLINE. The guard
# asks before a voice runs, and OFF asks nothing of a sounding one, so a voice let in just under HARD ran whole. With COHE, RING or BED a block
# costs up to 45,983, over the reserve past HARD (P / 16, 41,667): ticks_coupled reads the clock every DL_EVERY samples, and past HARD the rest of
# the block fades out. Without them the dearest block is 26,514, inside the reserve: no check. Emit only: the model's clock never moves
OUT_REGS = True                    # 2026-12-23 (the owner's two-day order): the output stage in registers, bit for bit (False: level_out a sample at a time)
CUT_RAMP = True                          # 2026-12-23 (F124): a cut block of the FREE panel is a line to 0, not the partials that were in time
DEADLINE = True
DL_EVERY = 4
TREC = 6                               # a partial's words in the scratch: inc, ph, da, amp, rel, the partner's offset
ARRAYS = {"eff": NK, "trec": TREC * N, "tsa": N + 1, "tsb": N + 1, "tap": 8, "xa": 2 * BLOCK + 1, "sum": BLOCK}


IDLE_SKIP = True   # RIFT v0.53: an idle slot (no note, nothing sounding) skips its knobs' read

class Layout:
    def __init__(self, fascia: FP_.Layout, tables: int):
        self.fl = fascia
        self.state, self.state2 = fascia.state, fascia.state2
        self.t_word = fascia.C["t"]
        self.stolen, self.strikes = fascia.stolen, fascia.strikes
        self.quiet = fascia.quiet                # the slots' quiet counters (FP_.Layout)
        self.tables = tables
        from ..perc import hot as _H
        self.C, at = _H.place("strata", fascia, WORDS, fascia.arrays)
        self.A = {}
        for name, n in ARRAYS.items():
            self.A[name] = at
            at += 4 * n
        self.words_end = at
        assert at <= fascia.scratch_end, (at - fascia.scratch_end, "STRATA's words must fit in FASCIA's arrays")
        self.scratch, self.scratch_end, self.base5 = fascia.scratch, fascia.scratch_end, fascia.base5
        self.rets = fascia.rets

    def tab(self, name: str, j: int = 0) -> int:
        return self.tables + 4 * (TAB[name][0] + j)


class TG(OP.OG, FieldGen):
    """FASCIA's compiler with ORGAN's leaves and STRATA's generators"""

    def call_at(self, name: str, r: int) -> None:
        if name not in SLEAF:
            return super().call_at(name, r)
        p = self.p
        if r == 0:
            SLEAF[name](self)
            return
        p.fpass(r + 1, 0)
        p.fpass(0, r)
        SLEAF[name](self)
        p.fpass(r, 0)
        p.fpass(0, r + 1)

    def c(self, name) -> Mv:
        return Mv("a", self.L.C[name])

    def ci(self, name) -> Mv:
        return Mv("a", self.L.C[name], isint=True)

    def V(self, name, j: int = 0) -> Mv:
        return Mv("i", 2, VOICE[name] + j)

    def Vi(self, name, j: int = 0) -> Mv:
        return Mv("i", 2, VOICE[name] + j, isint=True)

    def R(self, name, j: int = 0) -> Mv:
        """this record's word (I3)"""
        return Mv("i", 3, PR[name] + j)

    def Ri(self, name) -> Mv:
        return Mv("i", 3, PR[name], isint=True)

    def O(self, name) -> Mv:
        """the record I0 points at (a partner or a neighbour)"""
        return Mv("i", 0, PR[name])

    def R0(self, name, j: int = 0) -> Mv:
        """record J's word, by the voice (I2)"""
        return Mv("i", 2, VOICE["rec"] + RW * j + PR[name])

    def e(self, cn) -> Mv:
        return Mv("a", self.L.A["eff"] + 4 * CTRL.index(cn))

    def q(self, cn) -> E:
        return self.e(cn) * k(LV.INV127)

    def bip(self, cn) -> E:
        return mx((self.e(cn) - k(64.0)) * k(LV.INV63), k(-1.0))

    def bump(self, word: str, by: int) -> None:
        p, C = self.p, self.L.C
        p.ld(13, C[word])
        p.iconst(12, by)
        p.iop(13, 12, "+", 13)
        p.st(C[word], 13)

    def ptr(self, ireg: int, word: str) -> None:
        self.p.ld(12, self.L.C[word])
        self.p.seti(ireg, 12)

    def ivloop(self, cnt: str, body) -> None:
        FP_.FP.ivloop(self, cnt, body)

    def wrap1(self, m: Mv, e) -> None:
        self.set(m, e)
        self.cmp(m, "GE", k(1.0), lambda: self.set(m, m - k(1.0)))

    def sat(self, dst: Mv, x: Mv) -> None:
        """dst = digidrum.live.sat(x)"""
        c = self.c

        def mid():
            self.set(c("x2"), x * x)
            self.set(dst, (x * (k(27.0) + c("x2"))) * recip(k(27.0) + k(9.0) * c("x2")))
        self.cmp(x, "GE", k(3.0), lambda: self.set(dst, k(1.0)),
                 lambda: self.cmp(x, "LE", k(-3.0), lambda: self.set(dst, k(-1.0)), mid))

    def to_int(self, word: str, e) -> None:
        """the int word WORD = trunc(e)"""
        p = self.p
        self.set(self.c("tf"), e)
        self.ld(0, self.c("tf"))
        p.trunc(0, 0)
        p.st(self.L.C[word], 0)

    def recs(self, body) -> None:
        """BODY() once a partial, I3 = its record (BODY may set I0, not I3)"""
        p, C = self.p, self.L.C
        p.ld(12, C["vba"])
        p.iconst(13, 4 * VOICE["rec"])
        p.iop(12, 12, "+", 13)
        p.st(C["rp"], 12)
        p.iconst(0, N)
        p.st(C["cnt1"], 0)

        def one():
            self.ptr(3, "rp")
            body()
            self.bump("rp", 4 * RW)
        self.ivloop("cnt1", one)

    def i0_from(self, word: str) -> None:
        """I0 = this record's int word WORD (an address)"""
        p = self.p
        p.ldi(12, PR[word], 3)
        p.seti(0, 12)

    # -- the voice's block ---------------------------------------------------------------------------
    def voice(self, t: int | None) -> None:
        p, C, L = self.p, self.L.C, self.L
        V = self.V
        if p.run:
            p.iconst(9, t)
            p.st(L.t_word, 9)
        self.vbase()
        self.read_note()
        self.ld(0, V("magic"))
        p.iconst(1, MAGIC)
        p.if_(0, "NE", 1, self.fresh, kind="i")
        self.stolen_check()
        if IDLE_SKIP:                           # RIFT v0.53 (optimization): an idle slot reads no knobs (JUNCTION's rule)
            self.ld(1, self.V("on"))
            self.p.ld(0, self.L.C["trig"])
            self.p.iop(0, 0, "OR", 1)
            if LV.RETRIG_FADE:                  # (F96: a note waiting out its fade block starts with this block's knobs)
                self.ld(1, self.V("pending"))
                self.p.iop(0, 0, "OR", 1)
            self.p.ifz(0, "NE", self.read_knobs)
        else:
            self.read_knobs()
        if not LV.RETRIG_FADE:
            p.ld(0, C["trig"])
            p.ifz(0, "NE", lambda: self.rt("st_on", self.note_on))
            self.icmp(V("on"), "EQ", 0, self.zeros, lambda: self.rt("st_render", self.render))
            return
        # 2026-12-20 (F96, live.RETRIG_FADE): a trig on a sounding voice: the old sound one more block under the ramp,
        # the trig's velocity + 1 kept in `pending` (0: no note waiting), the note started on the next block
        self.iset(self.c("fadef"), 0)

        def fade_start():
            p.ld(9, L.t_word)
            p.iop(10, 9, "+", 9)
            PP.half(p, 8, FP_.VEL_OFFSET, 10)
            p.lsh(8, 8, -8)
            p.iconst(12, 127)
            p.iop(8, 8, "MIN", 12)
            p.iconst(12, 1)
            p.iop(8, 8, "+", 12)
            self.st(V("pending"), 8)
            self.iset(self.c("fadef"), 1)

        def plain():
            self.iset(V("pending"), 0)
            self.rt("st_on", self.note_on)

        def waiting():
            self.rt("st_on", self.note_on)      # (its read_vel, the last thing it does, is replaced by the kept velocity)
            self.ld(8, V("pending"))
            p.iconst(12, 1)
            p.iop(8, 8, "-", 12)
            p.iconst(12, 0)
            p.float_(4, 8, 12)
            p.fconst(5, float(LV.INV127))
            p.fop(4, 4, "*", 5)
            self.st(V("vel"), 4)
            self.iset(V("pending"), 0)
        p.ld(0, C["trig"])
        p.ifz(0, "NE", lambda: self.icmp(V("on"), "EQ", 0, plain, fade_start),
              lambda: self.icmp(V("pending"), "NE", 0, waiting))
        self.icmp(V("on"), "EQ", 0, self.zeros, lambda: self.rt("st_render", self.render))

        def ramp():                             # the slot's block x (1 - (i + 1) / 32), exact in float32
            p.ld(9, L.t_word)
            p.lsh(12, 9, 2)
            p.iconst(11, BUFFERS)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ldi(0, 0, 1)
            p.seti(4, 0)
            p.fconst(2, 1.0)
            p.fconst(3, 1.0 / BLOCK)

            def one():
                p.fop(2, 2, "-", 3)
                p.ldi(1, 0, 4)
                p.fop(1, 1, "*", 2)
                p.stpost(4, 1)
            p.loop_r(10, BLOCK, one, one=11)
        self.icmp(self.c("fadef"), "NE", 0, ramp)

    def vbase(self) -> None:
        OP.OG.vbase(self)
        self.p.st(self.L.C["vba"], 12)

    def stolen_check(self) -> None:
        p = self.p
        self._slot_word(self.L.stolen)
        p.ldi(0, 0, 1)

        def rest():
            p.iconst(0, 0)
            p.sti(0, 1, 0)
            self.iset(self.V("on"), 0)
        p.ifz(0, "NE", rest)
        PP.quiet_rest(p, self.L.quiet, self._slot_word, lambda: self.iset(self.V("on"), 0))

    def fresh(self) -> None:
        """live.Voice(t): every word zero, the noise's seed 0x2545F491 + t, the magic"""
        p, L = self.p, self.L
        p.ld(12, L.C["vba"])
        p.seti(4, 12)
        p.fconst(5, 0.0)
        p.loop_r(10, VOICE_WORDS, lambda: p.stpost(4, 5), one=11)
        p.ld(9, L.t_word)
        p.iconst(12, 0x2545F491)
        p.iop(0, 12, "+", 9)
        self.st(self.Vi("rng"), 0)
        p.iconst(0, MAGIC)
        self.st(self.V("magic"), 0)

    def read_knobs(self) -> None:
        """the 24 knobs: SPALL's loop over KREC (no options)"""
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        PP.t146(p, 10, 9)
        p.st(C["k146"], 10)
        p.iconst(0, NK)
        p.st(C["cnt1"], 0)
        p.iconst(0, L.tab("KREC"))
        p.st(C["krp"], 0)
        p.iconst(0, L.A["eff"])
        p.st(C["kep"], 0)

        def in_regs():                               # OUT_REGS: the loop's pointers and count in registers (R8 KREC, R10 eff, R9 146 t, R11)
            p.ipass(9, 10)
            p.iconst(8, L.tab("KREC"))
            p.iconst(10, L.A["eff"])

            def one():
                p.seti(4, 8)
                p.ldi(3, 0, 4)
                p.ldi(6, 1, 4)
                p.ldi(5, 3, 4)
                p.iop(3, 9, "+", 3)
                PP.half(p, 4, 0, 3)
                p.lsh(4, 4, -8)
                p.iop(4, 4, "MIN", 6)
                p.iconst(12, 0)
                p.float_(4, 4, 12)

                def scaled():
                    p.fop(4, 4, "*", 5)
                    p.fconst(6, 0.502)
                    p.fop(4, 4, "+", 6)
                    p.trunc(4, 4)
                    p.float_(4, 4, 12)
                p.ifz(5, "NE", scaled)
                p.seti(4, 10)
                p.sti(0, 4, 4)
                p.iconst(12, 16)
                p.iop(8, 8, "+", 12)
                p.iconst(12, 4)
                p.iop(10, 10, "+", 12)
            p.loop_r(11, NK, one, one=2)

        def one():
            p.ld(12, C["krp"])
            p.seti(3, 12)
            p.ldi(10, 0, 3)
            p.ld(12, C["k146"])
            p.iop(10, 12, "+", 10)
            PP.half(p, 4, 0, 10)
            p.lsh(4, 4, -8)
            p.ld(12, C["krp"])
            p.seti(3, 12)
            p.ldi(12, 1, 3)
            p.iop(4, 4, "MIN", 12)
            p.ldi(5, 3, 3)

            def scaled():
                p.iconst(12, 0)
                p.float_(4, 4, 12)
                p.fop(4, 4, "*", 5)
                p.fconst(6, 0.502)
                p.fop(4, 4, "+", 6)
                p.trunc(4, 4)
            p.ifz(5, "NE", scaled)
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.ld(12, C["kep"])
            p.seti(3, 12)
            p.sti(0, 3, 4)
            self.bump("krp", 16)
            self.bump("kep", 4)
        if PP.KNOBS_FAST:
            p.ipass(9, 10)
            PP.knobs_fast(p, [_krec()[4 * j:4 * j + 4] for j in range(NK)], L.A["eff"], 9, L.t_word, fine=_fine_knobs())
        elif OUT_REGS:
            in_regs()
        else:
            self.ivloop("cnt1", one)
        from . import machines as SM
        if SM.STOCK_TUNE:                       # 2026-12-21: TUNE in semitones from stock's word (live.tune_semis)
            from ..fascia import machines as FM
            p.ld(10, C["k146"])
            PP.half(p, 4, 168 + 2 * SM.SLOTS["TUNE"][1], 10)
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
            p.st(L.A["eff"] + 4 * CTRL.index("TUNE"), 4)
        if LV.FINE:
            p.ld(9, C["k146"])
            _rid, slot, _lo, top = SM.SLOTS["SCAN"]
            PP.fine_scaled(p, 9, slot, top, _krec()[4 * CTRL.index("SCAN") + 3], L.A["eff"] + 4 * CTRL.index("SCAN"))
        if FIELD:
            self.f_choice()

    def zeros(self) -> None:
        OP.OG.zeros(self)

    def read_vel(self) -> None:
        """the trig's velocity (the frame's header word VEL_OFFSET + 2t, >> 8, at most 127) / 127"""
        p, L = self.p, self.L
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
        self.st(self.V("vel"), 4)

    # -- live.Voice.note_on ------------------------------------------------------------------------------
    def note_on(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, c, R = self.V, self.c, self.R
        self.new_note()
        self.iset(V("on"), 1)
        if LIGHT:
            self.iset(self.Vi("light"), 0)
            GD_.if_crowded(p, lambda: self.iset(self.Vi("light"), 1))
        # the seed's start word: SEEDW[SEED]
        self.to_int("si", self.e("SEED"))
        p.ld(0, C["si"])
        p.lsh(0, 0, 2)
        p.iconst(12, L.tab("SEEDW"))
        p.iop(0, 12, "+", 0)
        p.seti(0, 0)
        p.ldi(0, 0, 0)
        self.st(self.Vi("nrng"), 0)
        self.recs(lambda: self.set(R("off"), n_bi()))
        for m in range(4):
            self.recs(lambda m=m: self.set(R("mr", m), n_bi()))
        # the partners and neighbours (their records' addresses), each partial's constants
        p.iconst(0, 0)
        p.st(C["kj"], 0)

        def partner():
            self.set(c("tq"), n_u01() * k(N - 1))
            self.to_int("ci", c("tq"))
            p.ld(0, C["ci"])
            p.ld(8, C["kj"])
            p.iop(0, 8, "+", 0)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)                    # c = k + 1 + int(u x 11)
            p.iconst(12, N)
            p.if_(0, "GE", 12, lambda: p.iop(0, 0, "-", 12), kind="i")
            if TICK_L1:                       # the partner's place in the scratch's last-sample arrays (bytes)
                p.lsh(1, 0, 2)
                p.sti(PR["nxa"], 3, 1)
            self.rec_addr(0)
            p.sti(PR["cpa"], 3, 0)
            if not TICK_L1:
                p.ld(0, C["kj"])
                p.inc(0)                          # RIFT v0.56: was R12 = 1; R0 += R12
                p.iconst(12, N)
                p.if_(0, "GE", 12, lambda: p.iconst(0, 0), kind="i")
                self.rec_addr(0)
                p.sti(PR["nxa"], 3, 0)
            # kf, l2k, jk, nz
            p.ld(0, C["kj"])
            p.iconst(12, 0)
            p.float_(1, 0, 12)
            p.sti(PR["kf"], 3, 1)
            p.ifz(0, "NE", lambda: p.iconst(1, 1), lambda: p.iconst(1, 0))
            p.sti(PR["nz"], 3, 1)
            p.lsh(1, 0, 2)
            p.iconst(12, L.tab("LOG2K"))
            p.iop(12, 12, "+", 1)
            p.seti(0, 12)
            p.ldi(4, 0, 0)
            p.sti(PR["l2k"], 3, 4)
            p.iconst(12, L.tab("JK"))
            p.iop(12, 12, "+", 1)
            p.seti(0, 12)
            p.ldi(4, 0, 0)
            p.sti(PR["jk"], 3, 4)
            p.ld(0, C["kj"])
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(C["kj"], 0)
        self.recs(partner)
        self.recs(lambda: self.set(R("birth"), (n_bi() + k(1.0)) * k(0.5)))
        self.fz(self.R0("birth", 0))
        self.ld(0, self.Vi("nrng"))
        self.st(self.Vi("eseed"), 0)
        if FIELD:
            self.iset(self.Vi("fwas"), 0)

        def reset():
            for wd in ("ph", "sp", "amp", "walk"):
                self.fz(R(wd))
            self.set(R("lvl"), k(1.0))
            self.fz(R("ew"))
            self.fz(R("es"))
        self.recs(reset)
        for j in range(8):
            self.fz(V("ap", j))
        self.fz(V("t"))
        self.fz(V("flow"))
        self.set(V("se"), k(1.0))
        self.read_vel()

    def rec_addr(self, r: int) -> None:
        """Rr (a partial's index) -> its record's address (vba + 4 (REC + RW r)); uses R12, R13"""
        p, C = self.p, self.L.C
        p.iconst(12, 4 * RW)
        p.mul_ssi(r, r, 12)
        p.ld(13, C["vba"])
        p.iop(r, 13, "+", r)
        p.iconst(12, 4 * VOICE["rec"])
        p.iop(r, 12, "+", r)

    # -- live.Voice.block --------------------------------------------------------------------------------
    def render(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, c, q, e, R = self.V, self.c, self.q, self.e, self.R
        if FIELD:
            self.f_begin()
        # the material: i0, the fraction; MAT's row i0 (I0 in the pitch loop), the tilt
        self.set(c("pos"), q("SCAN") * k(LV.NMAT - 1))
        self.to_int("i0", c("pos"))
        p.ld(0, C["i0"])
        p.iconst(12, LV.NMAT - 2)
        p.iop(0, 0, "MIN", 12)
        p.st(C["i0"], 0)
        p.iconst(12, 0)
        p.float_(1, 0, 12)
        p.st(C["fi"], 1)
        self.set(c("fr"), c("pos") - c("fi"))
        p.ld(0, C["i0"])
        p.lsh(1, 0, 2)
        p.iconst(12, L.tab("TILT"))
        p.iop(12, 12, "+", 1)
        p.seti(0, 12)
        self.set(c("tilt"), Mv("i", 0, 0) + (Mv("i", 0, 1) - Mv("i", 0, 0)) * c("fr"))
        p.ld(0, C["i0"])
        p.iconst(12, 4 * N)
        p.mul_ssi(0, 0, 12)
        p.iconst(12, L.tab("MAT"))
        p.iop(0, 12, "+", 0)
        p.st(C["mrow"], 0)
        self.set(c("spread"), k(0.5) + q("SIZE") * k(1.1))
        # MRPH and FLOW
        p.iconst(0, 0)
        p.st(C["moving"], 0)
        self.cmp(e("MRPH"), "GT", k(0.0), lambda: (p.iconst(0, 1), p.st(C["moving"], 0)))

        def flow():
            p.iconst(0, 1)
            p.st(C["moving"], 0)
            self.set(c("rate"), (exp2f(q("FLOW") * k(6.0)) - k(1.0)) * k(0.05))
            self.set(V("flow"), V("flow") + c("rate") * k(LV.BDT))
            self.cmp(V("flow"), "GE", k(4.0), lambda: self.set(V("flow"), V("flow") - k(4.0)))
        self.cmp(e("FLOW"), "GT", k(0.0), flow)
        self.set(c("mp"), q("MRPH") * k(3.0) + V("flow"))
        self.cmp(c("mp"), "GE", k(4.0), lambda: self.set(c("mp"), c("mp") - k(4.0)))
        self.to_int("ma", c("mp"))
        p.ld(0, C["ma"])
        p.iconst(12, 0)
        p.float_(1, 0, 12)
        p.st(C["fi"], 1)
        self.set(c("mg"), c("mp") - c("fi"))
        p.ld(0, C["ma"])
        p.iconst(12, 1)
        p.iop(1, 12, "+", 0)
        p.iconst(12, 3)
        p.iop(1, 1, "AND", 12)
        p.iconst(12, 4 * PR["mr"])
        p.lsh(0, 0, 2)
        p.iop(0, 12, "+", 0)
        p.st(C["maof"], 0)
        p.lsh(1, 1, 2)
        p.iop(1, 12, "+", 1)
        p.st(C["mbof"], 1)
        self.set(c("w"), self.bip("WARP"))
        self.set(c("nw"), k(0.0) - c("w"))
        self.set(c("ow"), k(0.12) * c("w"))
        self.set(c("turb"), q("TURB") * q("TURB"))
        self.set(c("setl"), self.bip("SETL"))
        self.set(c("scat"), c("turb"))
        self.cmp(c("setl"), "LT", k(0.0),
                 lambda: self.set(c("scat"), c("turb") + (k(0.0) - c("setl")) * (k(0.6) * V("se"))),
                 lambda: self.cmp(c("setl"), "GT", k(0.0),
                                  lambda: self.set(c("scat"), c("turb") + c("setl") * (k(0.6) * (k(1.0) - V("se"))))))
        self.set(c("wsc"), k(0.06) * c("scat"))
        if LV.STOCK_TUNE:
            self.set(c("f0"), note_hz(c("nn") + self.e("TUNE")))
        else:
            self.set(c("f0"), note_hz(c("nn") + self.bip("TUNE") * k(24.0)))
        self.set(c("shift"), self.bip("SHFT") * k(300.0))
        if FIELD:
            self.f_depths()
        self.recs(self.pitch)
        # the levels
        self.set(c("vb"), ((V("vel") - k(0.5)) * self.bip("VELS")) * k(2.0))
        self.set(c("mass"), (k(2.2) - k(2.4) * q("MASS")) - c("vb"))
        self.cmp(c("mass"), "LT", k(-0.5), lambda: self.set(c("mass"), k(-0.5)))
        self.set(c("nmass"), k(0.0) - c("mass"))
        self.set(c("dens"), k(1.0) + q("DENS") * k(N - 1))
        if LIGHT:
            self.icmp(self.Vi("light"), "NE", 0, lambda: self.cmp(c("dens"), "GT", k(LIGHT_N), lambda: self.set(c("dens"), k(LIGHT_N))))
        self.set(c("fo"), k(1.5) + self.bip("FORM") * k(1.5))
        self.set(c("fw"), ab(self.bip("FORM")) * k(0.8))
        self.set(c("fw1"), k(1.0) - c("fw"))
        self.set(c("fw2"), c("fw") * k(2.5))
        self.set(c("atk"), k(0.002) + k(3.0) * (q("BRTH") * q("BRTH")))
        self.set(c("iatk"), recip(c("atk")))
        self.set(c("t60s"), k(0.08) * exp2f(q("DETH") * k(8.2288)))
        self.set(c("sprd"), (q("SPRD") * q("SPRD")) * k(3.0))
        self.set(c("ero"), q("EROD"))
        self.set(c("thr"), c("ero") * k(0.85))

        def cell():
            self.to_int("cell", V("t") * (k(4.0) + k(60.0) * c("ero")))
            p.ld(0, C["cell"])
            p.iconst(12, 63)
            p.iop(0, 0, "AND", 12)
            p.lsh(0, 0, 2)
            p.iconst(12, L.tab("CELLK"))
            p.iop(0, 12, "+", 0)
            p.seti(0, 0)
            p.ldi(1, 0, 0)
            self.ld(0, self.Vi("eseed"))
            self.xor(1, 0, 1)
            p.st(C["ckey"], 1)
        self.cmp(e("EROD"), "GT", k(0.0), cell)
        self.recs(self.level)
        # the coupling: amax and asum, then each partial's partner level and ramp
        self.fz(c("amax"))
        self.fz(c("asum"))

        def peaks():
            self.cmp(R("tgt"), "GT", c("amax"), lambda: self.set(c("amax"), R("tgt")))
            self.set(c("asum"), c("asum") + R("tgt"))
        self.recs(peaks)
        def ended():                             # v0.41 (the review's S-C1): decayed away, the voice ends
            self.iset(V("on"), 0)
            self.zeros()

        def go_on():
            if FIELD:
                # (as live: nothing to do in the note's silent first block)
                self.icmp(self.ci("ffld"), "NE", 0, lambda: self.cmp(V("t"), "GT", k(0.0), self.f_events))

                def resum():                     # BED's share of the levels, as the events left them
                    self.fz(c("asum"))
                    self.recs(lambda: self.set(c("asum"), c("asum") + R("tgt")))
                self.icmp(self.ci("ffld"), "NE", 0, lambda: self.cmp(e("BED"), "GT", k(0.0), resum))
            self.fz(c("ia"))                     # (2-S1: none under END_LEVEL, as live)
            self.cmp(c("amax"), "LT", k(LV.END_LEVEL), None, lambda: self.set(c("ia"), recip(c("amax"))))

            def ramps():
                self.i0_from("cpa")
                self.set(R("da"), (R("tgt") - R("amp")) * k(LV.INV_BLOCK))
                if LV.ERO_SLEW:
                    def slew():
                        self.set(R("da"), R("da") * k(0.25))
                    near = (lambda: self.fz(R("es"))) if LV.ERO_HOLD else None      # (arrived)
                    self.cmp(R("rel"), "GT", k(0.0), lambda: self.cmp(
                        R("da"), "GT", k(LV.ERO_LIM), slew, lambda: self.cmp(R("da"), "LT", k(0.0) - k(LV.ERO_LIM), slew, near)))
                self.set(R("rel"), self.O("tgt") * c("ia"))
            self.recs(ramps)
            # the samples' constants and flags
            self.set(c("cohe"), ((q("COHE") * q("COHE")) * k(2.2)) * k(0.159))
            if FIELD:
                self.icmp(self.ci("ffld"), "NE", 0, lambda: self.fz(c("cohe")))      # (its COHE is the answering)
            self.flag("fco", c("cohe"))
            self.set(c("ring"), q("RING"))
            self.flag("fri", c("ring"))
            self.set(c("rdry"), k(1.0) - c("ring"))
            self.set(c("rwet"), c("ring") * k(1.6))
            self.set(c("bed"), q("BED") * q("BED"))
            self.flag("fbe", c("bed"))
            self.set(c("blur"), q("BLUR") * k(0.85))
            self.flag("fbl", c("blur"))
            for j, m in enumerate((0.8, -0.3, 0.8, -0.5)):
                self.set(c(f"bc{j}"), c("blur") * k(m))
            self.set(c("bdry"), k(1.0) - c("blur") * k(0.6))
            self.set(c("bwet"), c("blur") * k(0.9))
            self.set(c("lev"), q("LEV") * k(0.7))
            if LV.LEV_LINE:
                assert OUT_REGS
                self.cmp(V("t"), "EQ", k(0.0), lambda: self.set(V("levp"), c("lev")))
                self.set(c("dlev"), (c("lev") - V("levp")) * k(LV.INV_BLOCK))
                self.set(c("lev0"), V("levp"))
                self.set(V("levp"), c("lev"))
            self.set(c("drv"), q("DRV"))
            self.flag("fdr", c("drv"))
            self.set(c("gdr"), k(1.0) + k(8.0) * c("drv"))
            self.sat(c("sg"), c("gdr"))
            self.set(c("dnorm"), k(0.8) * recip(c("sg")))
            if TICK_L1 and SKIP_SILENT:              # fsk: nothing reads samples (COHE, RING, BED off) and a partial
                p.iconst(0, 0)                       # is at level +0 with no ramp
                p.st(C["fsk"], 0)

                def look():
                    def silent():
                        self.ld(0, R("amp"))
                        self.ld(1, R("da"))
                        p.iop(0, 0, "OR", 1)
                        p.ifz(0, "EQ", lambda: (p.iconst(1, 1), p.st(C["fsk"], 1)))
                    self.recs(silent)
                p.ld(0, C["fco"])
                p.ld(1, C["fri"])
                p.iop(0, 0, "OR", 1)
                p.ld(1, C["fbe"])
                p.iop(0, 0, "OR", 1)
                p.ifz(0, "EQ", look)
            p.ld(9, L.t_word)
            p.lsh(12, 9, 2)
            p.iconst(11, BUFFERS)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ldi(0, 0, 1)
            p.st(C["outp"], 0)
            if TICK_L1 and BY_PARTIAL:
                p.ld(0, C["fco"])
                p.ld(1, C["fri"])
                p.iop(0, 0, "OR", 1)
                p.ld(1, C["fbe"])
                p.iop(0, 0, "OR", 1)
                p.ifz(0, "NE", lambda: self.rt("st_tick", self.ticks_coupled), lambda: self.rt("st_part", self.ticks_by_partial))
            elif TICK_L1:
                self.rt("st_tick", self.ticks_l1)
            else:
                p.loop(C["cnt0"], BLOCK, lambda: self.rt("st_tick", self.tick))
            # the clocks
            self.set(V("t"), V("t") + k(LV.BDT))

            def settle():
                self.set(c("tau"), k(0.3) + k(2.0) * ab(c("setl")))
                self.set(V("se"), V("se") * t60((c("tau") * k(0.14476)) * k(LV.INV_BLOCK)))
            self.cmp(c("setl"), "NE", k(0.0), settle)

        p.iconst(0, 0)
        p.st(C["fend"], 0)
        self.set(c("tend"), c("sprd") + c("atk"))   # (2-S1: every partial born and past its attack)
        self.cmp(e("DETH"), "LT", k(127.0),
                 lambda: self.cmp(V("t"), "GT", c("tend"),
                                  lambda: self.cmp(c("amax"), "LT", k(LV.END_LEVEL), lambda: (p.iconst(0, 1), p.st(C["fend"], 0)))))
        self.icmp(self.ci("fend"), "NE", 0, ended, go_on)

    def flag(self, word: str, x: Mv) -> None:
        """the int word WORD = 1 if x > 0 else 0"""
        p = self.p
        p.iconst(0, 0)
        p.st(self.L.C[word], 0)
        self.cmp(x, "GT", k(0.0), lambda: (p.iconst(0, 1), p.st(self.L.C[word], 0)))

    def xor(self, d: int, a: int, b: int) -> None:
        """Rd = Ra ^ Rb ((a | b) - (a & b)); uses R13, R14"""
        p = self.p
        p.iop(13, a, "AND", b)
        p.iop(14, a, "OR", b)
        p.iop(d, 14, "-", 13)

    def pitch(self) -> None:
        """one partial's pitch (I3): live.Voice.block's first loop"""
        p, C = self.p, self.L.C
        c, R = self.c, self.R
        self.set(R("walk"), (R("walk") + v_bi() * k(LV.WALK_STEP)) * k(LV.WALK_K))
        self.ptr(0, "mrow")
        self.set(R("lr"), (Mv("i", 0, 0) + (Mv("i", 0, N) - Mv("i", 0, 0)) * c("fr")) * c("spread"))
        self.bump("mrow", 4)

        def upper():
            def morph():
                self.rec_mr("maof", "m_a")
                self.rec_mr("mbof", "m_b")
                self.set(R("lr"), R("lr") + (c("m_a") + (c("m_b") - c("m_a")) * c("mg")) * k(LV.MRPH_DEPTH))
            self.icmp(self.ci("moving"), "NE", 0, morph)
            self.cmp(c("w"), "LT", k(0.0), lambda: self.set(R("lr"), R("lr") + (R("l2k") - R("lr")) * c("nw")),
                     lambda: self.set(R("lr"), R("lr") + R("off") * c("ow")))
            self.set(R("lr"), R("lr") + (R("walk") * c("wsc")) * (k(1.0) + R("kf") * k(float(F(F(1.0) / F(6.0))))))
            if FIELD:
                self.icmp(self.ci("ffld"), "NE", 0, self.f_lift)
        self.icmp(self.Ri("nz"), "NE", 0, upper)
        self.set(c("hz"), c("f0") * exp2f(R("lr")))
        self.icmp(self.Ri("nz"), "NE", 0, lambda: self.set(c("hz"), c("hz") + c("shift")))
        self.set(R("inc"), c("hz") * k(LV.DT))
        self.cmp(R("inc"), "LT", k(0.0), lambda: self.fz(R("inc")))

    def rec_mr(self, ofword: str, dst: str) -> None:
        """c(dst) = this record's mr[m] (m from the byte offset in OFWORD): I0 = rp + offset"""
        p, C = self.p, self.L.C
        p.ld(12, C["rp"])
        p.ld(13, C[ofword])
        p.iop(12, 12, "+", 13)
        p.seti(0, 12)
        self.set(self.c(dst), Mv("i", 0, 0))

    def level(self) -> None:
        """one partial's target level (I3): live.Voice.block's second loop"""
        p, C, L = self.p, self.L.C, self.L
        c, R, V, e = self.c, self.R, self.V, self.e
        self.set(c("a"), exp2f(c("nmass") * R("l2k")))
        self.set(c("d"), c("dens") - R("kf"))

        def thin():
            self.cmp(c("d"), "GT", k(0.0), lambda: self.set(c("a"), c("a") * c("d")), lambda: self.fz(c("a")))
        self.cmp(c("d"), "LT", k(1.0), thin)

        def form():
            self.set(c("dd"), R("lr") - c("fo"))
            self.set(c("a"), c("a") * (c("fw1") + c("fw2") * exp2f(k(-2.885) * (c("dd") * c("dd")))))
        self.cmp(c("fw"), "GT", k(0.0), form)

        def nyq():
            self.fz(c("a"))
            self.set(R("inc"), k(LV.INC_MAX))
        self.cmp(R("inc"), "GE", k(LV.INC_MAX), nyq)
        self.set(c("te"), V("t") - R("birth") * c("sprd"))

        def born():
            self.set(c("ev"), c("te") * c("iatk"))
            self.cmp(c("ev"), "GT", k(1.0), lambda: self.set(c("ev"), k(1.0)))

            def dying():
                self.set(c("life"), c("t60s") * recip(k(1.0) + (R("kf") * c("tilt")) * k(0.35)))
                self.set(R("lvl"), R("lvl") * t60(c("life") * k(LV.INV_BLOCK)))
            self.cmp(e("DETH"), "LT", k(127.0), lambda: self.cmp(c("te"), "GT", c("atk"), dying))
            self.set(c("ev"), c("ev") * R("lvl"))
        self.cmp(c("te"), "LT", k(0.0), lambda: self.fz(c("ev")), born)
        self.set(c("a"), c("a") * c("ev"))

        def erode():
            p.ld(0, C["ckey"])
            p.ldi(1, PR["jk"], 3)
            self.xor(0, 0, 1)
            # xorshift32 (13, 17, 5) of the key; 0 -> live's start word
            p.iconst(12, 0x2545F491)
            p.ifz(0, "EQ", lambda: p.ipass(0, 12))
            for sh in (13, -17, 5):
                p.lsh(14, 0, sh)
                p.xor(0, 0, 14, 13)
            p.lsh(0, 0, -8)
            p.iconst(12, -24)
            p.float_(0, 0, 12)
            p.st(C["u"], 0)
            if LV.ERO_HOLD:
                def turned(now: float):
                    def new():
                        self.set(R("ew"), k(now))
                        self.set(R("es"), k(1.0))
                    self.cmp(R("ew"), "NE", k(now), new)
                self.cmp(c("u"), "LE", c("thr"), lambda: (self.fz(c("a")), turned(1.0)), lambda: turned(0.0))
                self.set(R("rel"), R("es"))
            else:
                self.cmp(c("u"), "LE", c("thr"), lambda: self.fz(c("a")))
            if LV.ERO_SLEW:                          # (rel is the ramps' to write, after this: until then the partial's leave to slew)
                self.cmp(c("te"), "GT", c("atk"), lambda: self.set(R("rel"), k(1.0)))
        if LV.ERO_SLEW:
            # (es is 2 from a change of FIELD under the note until the level has arrived: leave to slew wherever erosion is not in play)
            self.set(R("rel"), R("es") - k(1.0)) if FIELD else self.fz(R("rel"))
        eroded = lambda: self.cmp(e("EROD"), "GT", k(0.0), lambda: self.icmp(self.Ri("nz"), "NE", 0, erode))      # noqa: E731
        self.icmp(self.ci("ffld"), "EQ", 0, eroded) if FIELD else eroded()
        self.set(R("tgt"), c("a"))

    def tick(self) -> None:
        """one sample: the twelve partials, BED, BLUR, LEV, DRV, the clip"""
        p, C, L = self.p, self.L.C, self.L
        V, c, R, O = self.V, self.c, self.R, self.O
        self.fz(c("y"))

        def partial():
            self.wrap1(R("ph"), R("ph") + R("inc"))
            self.set(R("amp"), R("amp") + R("da"))

            def coupled():
                self.i0_from("cpa")
                self.set(c("s"), sin_turns(R("ph") + (c("cohe") * O("sp")) * R("rel")))
            self.icmp(self.ci("fco"), "NE", 0, coupled, lambda: self.set(c("s"), sin_turns(R("ph"))))
            self.set(R("spn"), c("s"))

            def ringed():
                self.i0_from("nxa")
                self.set(c("s"), c("s") * c("rdry") + (c("s") * c("rwet")) * O("sp"))
            self.icmp(self.ci("fri"), "NE", 0, ringed)
            self.set(c("y"), c("y") + c("s") * R("amp"))
        self.recs(partial)
        self.tick_tail(self.R0("spn", 0), self.R0("amp", 0), self.R0("spn", 1), lambda j: V("ap", j),
                       lambda: self.recs(lambda: self.set(R("sp"), R("spn"))))

    def bed(self, s0: Mv, a0: Mv, s1: Mv) -> None:
        c = self.c
        self.set(c("nz"), v_bi())
        self.set(c("y"), c("y") + (c("bed") * c("nz")) * ((k(1.5) * s0) * a0 + (k(0.15) * c("asum")) * s1))

    def tick_tail(self, s0: Mv, a0: Mv, s1: Mv, ap, after_bed, blur_l1: bool = False) -> None:
        """a sample after its partials (y in the scratch): BED, BLUR, LEV, DRV, the clip, the output word. S0, S1: the
        first two partials' new samples, A0 the first's level, AP(j) BLUR's words; AFTER_BED runs once BED has read.
        BLUR_L1 (TICK_L1): the four all-passes as one register loop over the scratch's copy of ap (I4) and bc0..bc3
        (I1), the same operations in the same order"""
        p, C, L = self.p, self.L.C, self.L
        c = self.c

        self.icmp(self.ci("fbe"), "NE", 0, lambda: self.bed(s0, a0, s1))
        after_bed()

        def blur():
            self.set(c("x"), c("y"))
            for a_ in range(4):
                self.set(c("yv"), ((k(0.0) - c(f"bc{a_}") * c("x")) + ap(2 * a_)) + c(f"bc{a_}") * ap(2 * a_ + 1))
                self.set(ap(2 * a_), c("x"))
                self.set(ap(2 * a_ + 1), c("yv"))
                self.set(c("x"), c("yv"))
            self.set(c("y"), c("y") * c("bdry") + c("x") * c("bwet"))

        def blur_reg():
            assert [C[f"bc{j}"] for j in range(4)] == [C["bc0"] + 4 * j for j in range(4)]
            p.ld(0, C["y"])
            p.iconst(12, C["bc0"])
            p.seti(1, 12)
            p.iconst(12, L.A["tap"])
            p.seti(4, 12)

            def stage():
                p.ldpost(1, 1)                       # c
                p.fop(2, 1, "*", 0)                  # c x
                p.fconst(3, 0.0)
                p.fop(2, 3, "-", 2)                  # 0 - c x
                p.ldi(3, 0, 4)
                p.fop(2, 2, "+", 3)                  # + x1
                p.ldi(3, 1, 4)
                p.fop(3, 1, "*", 3)                  # c y1
                p.fop(2, 2, "+", 3)                  # yv
                p.stpost(4, 0)                       # x1 = x
                p.stpost(4, 2)                       # y1 = yv
                p.fpass(0, 2)                        # x = yv
            p.loop_r(10, 4, stage, one=12)
            p.st(C["x"], 0)
            self.set(c("y"), c("y") * c("bdry") + c("x") * c("bwet"))
        self.icmp(self.ci("fbl"), "NE", 0, blur_reg if blur_l1 else blur)
        self.level_out(blur_l1)

    def level_out(self, blur_l1: bool) -> None:
        """a sample's end, from the scratch's y: LEV, DRV, the output's clip, the output word (outp moves on)"""
        p, c = self.p, self.c
        self.set(c("y"), c("y") * c("lev"))

        def sat_y():                              # TICK_L1: one copy of the clip for DRV and the output (code room)
            if blur_l1:
                self.rt("st_sat", lambda: self.sat(c("y"), c("y")))
            else:
                self.sat(c("y"), c("y"))

        def drive():
            self.set(c("y"), c("y") * c("gdr"))
            sat_y()
            self.set(c("y"), c("y") * c("dnorm"))
        self.icmp(self.ci("fdr"), "NE", 0, drive)
        self.set(c("y"), c("y") * k(1.1))
        sat_y()
        self.set(c("y"), c("y") * k(LV.OUT_GAIN))
        self.ptr(4, "outp")
        self.ld(0, c("y"))
        p.sti(0, 4, 0)
        self.bump("outp", 4)


    def ticks_by_partial(self) -> None:
        """BY_PARTIAL (see the switch): the block's samples a partial at a time, in two passes: its phase folded for the sine (x) and its level into
        "xa"; then the sine two samples at once, one's product beside the other's sum. The sum in the scratch (L1): the slot's buffer is slow"""
        p, C, L = self.p, self.L.C, self.L
        SUM, XA = L.A["sum"], L.A["xa"]
        assert BLOCK % 2 == 0

        def at(i: int, a: int) -> None:
            p.iconst(12, a)
            p.seti(i, 12)
        at(4, SUM)
        p.iconst(0, 0)
        p.loop_par(10, BLOCK, lambda: p.stpost(4, 0), one=11)

        def phase():                                 # F3 the phase on by F0, less a whole turn past 1. R6 is 0
            p.fop(3, 3, "+", 0)
            if OUT_REGS:                             # (0 <= phase, step < 1: the whole turn is 0 or 1. F8 is 1.0)
                p.e("COMP(F3, F8);")
                p.e("IF GE F3 = F3 - F8;")
                if p.run and flt(p.r[3]) >= 1.0:
                    p.r[3] = bits(F(F(flt(p.r[3])) - F(1.0)))
                return
            p.trunc(12, 3)
            p.float_(12, 12, 6)
            p.fop(3, 3, "-", 12)

        def fold():                                  # F15 = the sine's argument
            p.fop(14, 3, "+", 4)
            p.trunc(12, 14)
            p.float_(12, 12, 6)
            p.fop(15, 3, "-", 12)
            p.fclip(13, 15, 5)
            p.fop(13, 13, "+", 13)
            p.fop(15, 13, "-", 15)
            p.fop(15, 15, "*", 7)

        def whole_in():                              # INT_PHASE: R8 the phase and R9 the step, in 2^-32 turn. F0, F3 theirs
            p.fconst(14, 2147483648.0)
            for d, x in ((8, 3), (9, 0)):
                p.fop(13, x, "*", 14)
                p.trunc(d, 13)
                p.lsh(d, d, 1)
            p.iconst(6, -32)

        def whole_out():
            p.lsh(12, 8, -8)
            p.iconst(13, -24)
            p.float_(3, 12, 13)
            p.sti(PR["ph"], 3, 3)

        def whole_args():                            # each sample's sine argument (F3) and level (F10) into XA, the ones before them stored beside
            whole_in()
            p.fpass(10, 2)
            p.fpass(12, 1)

            def one_(first: bool):
                p.iop(8, 8, "+", 9)
                p.float_(15, 8, 6)
                p.fclip(13, 15, 5)
                if first:
                    p.fop(13, 13, "+", 13)
                    p.fop(2, 13, "-", 15)
                else:
                    p.par(("+", 13, 13, 13), ("st", 1, 3))
                    p.par(("-", 2, 13, 15), ("st", 1, 10))
                p.par(("*", 3, 2, 7), ("+", 10, 10, 12))
            one_(True)
            one_(False)
            p.loop_par(11, BLOCK // 2 - 1, lambda: (one_(False), one_(False)), one=14)
            p.stpost(1, 3)
            p.stpost(1, 10)
            whole_out()
            p.sti(PR["amp"], 3, 10)

        def sounds():
            at(1, XA)

            def args():
                phase()
                fold()
                p.par(("+", 2, 2, 1), ("st", 1, 15))
            if LV.INT_PHASE:
                whole_args()
            else:
                p.loop_par(10, BLOCK, args, one=11, tail=("st", 1, 2))
                p.sti(PR["ph"], 3, 3)
                p.sti(PR["amp"], 3, 2)
            at(1, XA)
            at(2, SUM)
            at(4, SUM)
            p.fconst(1, float(OP.SIN_C[4]))
            for r, x in zip((12, 13, 14, 15), (OP.SIN_C[3], OP.SIN_C[2], OP.SIN_C[1], OP.SIN_C[0])):
                p.fconst(r, float(x))
            p.ldpost(2, 1)

            def two():                               # samples a (x F2, x2 F4, level F6) and b (F3, F5, F7)
                p.par(("*", 4, 2, 2), ("ld", 6, 1))
                p.par(("*", 8, 1, 4), ("ld", 3, 1))
                p.par(("*", 5, 3, 3), ("ld", 7, 1))
                p.par(("*", 8, 1, 5), ("+", 0, 8, 12))
                for c0, c1 in ((12, 13), (13, 14), (14, 15)):
                    p.par(("*", 8, 0, 4), ("+", 0, 8, c0))
                    p.par(("*", 8, 0, 5), ("+", 0, 8, c1))
                p.par(("*", 4, 2, 4), ("+", 9, 8, 15))
                p.par(("*", 4, 0, 4), ("ld", 0, 2))  # F0 the sum so far
                p.par(("*", 5, 3, 5), ("ld", 8, 2))
                p.fop(5, 9, "*", 5)
                p.fop(4, 2, "+", 4)
                p.fop(5, 3, "+", 5)                  # the sines: F4, F5
                p.fop(4, 4, "*", 6)
                p.fop(9, 5, "*", 7)
                p.fop(0, 0, "+", 4)
                p.fop(8, 8, "+", 9)
                p.stpost(4, 0)
                p.stpost(4, 8)
            p.loop_par(10, BLOCK // 2, two, one=11, tail=("ld", 2, 1))
            for w in ("sp", "spn"):
                p.sti(PR[w], 3, 5)

        def silent():                                # level and ramp +0: its phase's steps, and its last sample's sine
            if LV.INT_PHASE:
                whole_in()
                p.lsh(9, 9, 5)                       # (a block's steps at once)
                p.iop(8, 8, "+", 9)
                whole_out()
                p.float_(15, 8, 6)
                p.fclip(13, 15, 5)
                p.fop(13, 13, "+", 13)
                p.fop(15, 13, "-", 15)
                p.fop(15, 15, "*", 7)
            else:
                p.loop_par(10, BLOCK, phase, one=11)
                p.sti(PR["ph"], 3, 3)
                fold()
            p.fop(14, 15, "*", 15)
            OP._horner(p, 13, 14, OP.SIN_C)
            p.fop(14, 15, "*", 14)
            p.fop(14, 14, "*", 13)
            p.fop(15, 15, "+", 14)
            for w in ("sp", "spn"):
                p.sti(PR[w], 3, 15)

        def partial():
            for r, w in ((0, "inc"), (1, "da"), (2, "amp"), (3, "ph")):
                p.ldi(r, PR[w], 3)
            p.fconst(4, 0.5)
            p.fconst(5, 0.25)
            p.iconst(6, 0)
            p.fconst(7, float(OP.LV.TWO_PI))
            if OUT_REGS:
                p.fconst(8, 1.0)
            p.iop(12, 1, "OR", 2)
            p.ifz(12, "EQ", silent, sounds)
        if self.all_timed():
            # 2026-12-23 (guard.DL_ALL): past the deadline the block's remaining partials are not run (their phases wait), and BLUR is not (finish)
            from ..perc import guard as G
            self.iset(self.ci("dead"), 0)

            def in_time():
                self.icmp(self.ci("dead"), "EQ", 0, lambda: G.deadline_word(p, C["dead"]))
                self.icmp(self.ci("dead"), "EQ", 0, partial)
            self.recs(in_time)
        else:
            self.recs(partial)
        p.ld(12, C["vba"])                           # I2 back on the voice
        p.seti(2, 12)
        self.finish_or_ramp(True)

    def finish_or_ramp(self, whole: bool) -> None:
        """finish(); where the deadline cut the block (2026-12-23, the auditor's F124: a click into it and out of it), a line from the voice's last
        sample to 0 in its place. WHOLE: the block is made partial by partial, so a cut before finish has no good samples; not WHOLE (a sample at
        a time, faded where it was cut): only where finish itself was cut short, before BLUR"""
        fin = lambda: self.rt("st_fin", self.finish)                         # noqa: E731
        if not (self.all_timed() and CUT_RAMP):
            fin()
            return
        from ..perc import guard as G
        ramp = lambda: self.rt("st_ramp", lambda: G.cut_ramp(self.p, self.L.t_word))     # noqa: E731

        def then():
            fin()
            self.icmp(self.ci("dead"), "NE", 0, ramp)
        self.icmp(self.ci("dead"), "EQ", 0, then, ramp if whole else fin)

    def all_timed(self) -> bool:
        from ..perc import guard as G
        return G.DL_ALL and DEADLINE and not self.p.run

    def finish(self) -> None:
        """BY_PARTIAL: the block's sums ("sum") through BLUR, then the level, DRV and the output's clip, into the slot's buffer"""
        p, C, A = self.p, self.L.C, self.L.A
        SUM, XA = A["sum"], A["xa"]

        def at(i: int, a: int) -> None:
            p.iconst(12, a)
            p.seti(i, 12)

        def blur():                                  # an all-pass over the block, then the next: each reads only the one before
            at(4, SUM)
            at(1, XA)
            p.loop_par(10, BLOCK, lambda: (p.ldpost(0, 4), p.stpost(1, 0)), one=11)
            for a in range(4):
                at(1, XA)
                self.ld(1, self.V("ap", 2 * a))      # the last x
                self.ld(2, self.V("ap", 2 * a + 1))  # the last y
                p.ld(3, C[f"bc{a}"])
                p.fconst(4, 0.0)

                def stage():
                    p.ldi(0, 0, 1)
                    p.fop(12, 3, "*", 0)
                    p.fop(12, 4, "-", 12)
                    p.fop(12, 12, "+", 1)
                    p.fop(13, 3, "*", 2)
                    p.fop(2, 12, "+", 13)
                    p.fpass(1, 0)
                    p.stpost(1, 2)
                p.loop_par(10, BLOCK, stage, one=11)
                self.st(self.V("ap", 2 * a), 1)
                self.st(self.V("ap", 2 * a + 1), 2)
            at(4, SUM)
            at(1, XA)
            p.ld(1, C["bdry"])
            p.ld(2, C["bwet"])

            def mix():
                p.ldi(0, 0, 4)
                p.fop(0, 0, "*", 1)
                p.ldpost(12, 1)
                p.fop(12, 12, "*", 2)
                p.fop(0, 0, "+", 12)
                p.stpost(4, 0)
            p.loop_par(10, BLOCK, mix, one=11)
        if self.all_timed():
            from ..perc import guard as G
            self.icmp(self.ci("dead"), "EQ", 0, lambda: G.deadline_word(p, C["dead"]))
            self.icmp(self.ci("dead"), "EQ", 0, lambda: self.icmp(self.ci("fbl"), "NE", 0, blur))
        else:
            self.icmp(self.ci("fbl"), "NE", 0, blur)

        if OUT_REGS:
            self.out_regs()
            return
        at(1, SUM)

        def end():
            p.ldpost(0, 1)
            p.st(C["y"], 0)
            self.level_out(True)
        p.loop(C["cnt0"], BLOCK, end)

    def out_regs(self) -> None:
        """OUT_REGS: the block's sums through LEV, DRV and the output's clip in registers, level_out's operations in its order (its samples went
        through memory, with two calls of the clip). A loop with DRV and one without"""
        p, C, A = self.p, self.L.C, self.L.A
        if LV.LEV_LINE:                              # a moving LEV: the sums through its line first, then LEV as 1
            def line():
                p.ld(4, C["lev0"])
                p.ld(5, C["dlev"])
                p.iconst(12, A["sum"])
                p.seti(4, 12)

                def one():
                    p.fop(4, 4, "+", 5)
                    p.ldi(0, 0, 4)
                    p.fop(0, 0, "*", 4)
                    p.stpost(4, 0)
                p.loop_par(10, BLOCK, one, one=11)
                p.fconst(4, 1.0)
                p.st(C["lev"], 4)
            self.cmp(self.c("dlev"), "NE", k(0.0), line)

        for i, a in ((1, A["sum"]),):
            p.iconst(12, a)
            p.seti(i, 12)
        p.ld(12, C["outp"])
        p.seti(4, 12)

        def clip():                                  # F0 = sat(F0). F1 27, F9 3, F13 2, F14 -3; clobbers F2, F3, F12, F15
            def mid():
                p.fop(2, 0, "*", 0)                  # x2
                p.fop(12, 1, "+", 2)
                p.fop(0, 0, "*", 12)                 # x (27 + x2)
                p.fconst(12, 9.0)
                p.fop(2, 12, "*", 2)
                p.fop(2, 1, "+", 2)                  # 27 + 9 x2
                p.iconst(12, 0x7EF311C7)             # its reciprocal (fascia.program._recip_body)
                p.iop(3, 12, "-", 2)
                for _ in range(3):
                    p.fop(15, 2, "*", 3)
                    p.fop(15, 13, "-", 15)
                    p.fop(3, 3, "*", 15)
                p.fop(0, 0, "*", 3)
            p.if_(0, "GE", 9, lambda: p.fconst(0, 1.0),
                  lambda: p.if_(0, "LE", 14, lambda: p.fconst(0, -1.0), mid))

        def loop(drive: bool) -> None:
            p.ld(4, C["lev"])
            p.fconst(5, 1.1)
            p.fconst(6, float(LV.OUT_GAIN))
            for r, x in ((1, 27.0), (9, 3.0), (13, 2.0), (14, -3.0)):
                p.fconst(r, x)
            if drive:
                p.ld(7, C["gdr"])
                p.ld(8, C["dnorm"])

            def one():
                p.ldpost(0, 1)
                p.fop(0, 0, "*", 4)
                if drive:
                    p.fop(0, 0, "*", 7)
                    clip()
                    p.fop(0, 0, "*", 8)
                p.fop(0, 0, "*", 5)
                clip()
                p.fop(0, 0, "*", 6)
                p.stpost(4, 0)
            p.loop_par(10, BLOCK, one, one=11)
        self.icmp(self.ci("fdr"), "NE", 0, lambda: loop(True), lambda: loop(False))

    def ticks_coupled(self) -> None:
        """BY_PARTIAL, with COHE, RING or BED: a sample at a time, its twelve partials in three passes (none reads another's NEW sample). (a) the
        phase and level on, the partner's last sample into the phase, the sine's argument; (b) the sines, two at once; (c) RING and the sum, the
        samples kept as the last ones. The scratch: each partial's constants (inc, da, rel, its partner's address) and state (ph, amp)"""
        p, C, A = self.p, self.L.C, self.L.A
        KON, STA, SP_, NEW, XS = A["trec"], A["trec"] + 16 * N, A["tsa"], A["tsb"], A["xa"]
        assert TREC == 6

        def at(i: int, a: int) -> None:
            p.iconst(12, a)
            p.seti(i, 12)
        at(4, KON)

        def konst():
            for wd in ("inc", "da", "rel"):
                p.ldi(0, PR[wd], 3)
                p.stpost(4, 0)
            p.ldi(0, PR["nxa"], 3)                   # (4 x the partner's number)
            p.iconst(12, SP_)
            p.iop(0, 12, "+", 0)
            p.stpost(4, 0)
        self.recs(konst)
        at(1, SP_)

        def state():
            for wd in ("ph", "amp"):
                p.ldi(0, PR[wd], 3)
                p.stpost(4, 0)
            p.ldi(0, PR["sp"], 3)
            p.stpost(1, 0)
        self.recs(state)

        def args():
            p.ldpost(0, 1)                           # inc
            p.ldi(3, 0, 2)                           # ph
            p.par(("+", 3, 3, 0), ("ld", 1, 1))      # da
            p.trunc(12, 3)
            p.float_(12, 12, 6)
            p.fop(3, 3, "-", 12)
            p.ldi(2, 1, 2)                           # amp
            p.par(("+", 2, 2, 1), ("st", 2, 3))
            p.stpost(2, 2)
            p.ldpost(14, 1)                          # rel
            p.ldpost(12, 1)                          # the partner's last sample
            p.seti(0, 12)
            p.ldi(13, 0, 0)
            p.fop(13, 8, "*", 13)
            p.fop(13, 13, "*", 14)
            p.fop(3, 3, "+", 13)                     # (over -0.35: COHE's most, 0.3498, by a sine by a level's share: + 1/2 truncates as it floors)
            p.fop(14, 3, "+", 4)
            p.trunc(12, 14)
            p.float_(12, 12, 6)
            p.fop(15, 3, "-", 12)
            p.fclip(13, 15, 5)
            p.fop(13, 13, "+", 13)
            p.fop(15, 13, "-", 15)
            p.fop(15, 15, "*", 7)
            p.stpost(4, 15)

        def two():                                   # as ticks_by_partial's: a (x F2, x2 F4) and b (F3, F5)
            p.par(("*", 4, 2, 2), ("ld", 3, 1))
            p.fop(8, 1, "*", 4)
            p.fop(5, 3, "*", 3)
            p.par(("*", 8, 1, 5), ("+", 0, 8, 12))
            for c0, c1 in ((12, 13), (13, 14), (14, 15)):
                p.par(("*", 8, 0, 4), ("+", 0, 8, c0))
                p.par(("*", 8, 0, 5), ("+", 0, 8, c1))
            p.par(("*", 4, 2, 4), ("+", 9, 8, 15))
            p.fop(4, 0, "*", 4)
            p.fop(5, 3, "*", 5)
            p.fop(5, 9, "*", 5)
            p.fop(4, 2, "+", 4)
            p.fop(5, 3, "+", 5)
            p.stpost(4, 4)
            p.stpost(4, 5)

        def mix(ring: bool):
            def one():
                p.ldpost(0, 1)
                p.ldpost(1, 2)                       # the level
                if ring:
                    p.ldi(2, 1, 4)                   # the next partial's last sample
                    p.fop(12, 0, "*", 5)
                    p.fop(12, 12, "*", 2)
                    p.fop(8, 0, "*", 4)
                    p.fop(8, 8, "+", 12)
                    p.par(("*", 8, 8, 1), ("ld", 3, 2))
                else:
                    p.par(("*", 8, 0, 1), ("ld", 3, 2))
                p.fop(9, 9, "+", 8)
                p.stpost(4, 0)
            p.loop_par(10, N, one, one=11)

        def sample():
            p.ld(0, SP_)
            p.st(SP_ + 4 * N, 0)                     # RING: 11's neighbour is 0
            at(1, KON)
            at(2, STA)
            at(4, XS)
            p.fconst(4, 0.5)
            p.fconst(5, 0.25)
            p.iconst(6, 0)
            p.fconst(7, float(OP.LV.TWO_PI))
            p.ld(8, C["cohe"])
            p.loop_par(10, N, args, one=11)
            at(1, XS)
            at(4, NEW)
            p.fconst(1, float(OP.SIN_C[4]))
            for r, x in zip((12, 13, 14, 15), (OP.SIN_C[3], OP.SIN_C[2], OP.SIN_C[1], OP.SIN_C[0])):
                p.fconst(r, float(x))
            p.ldpost(2, 1)
            p.loop_par(10, N // 2, two, one=11, tail=("ld", 2, 1))
            at(1, NEW)
            at(2, STA + 4)
            at(4, SP_)
            p.fconst(9, 0.0)
            p.ld(4, C["rdry"])
            p.ld(5, C["rwet"])
            p.ld(0, C["fri"])
            p.ifz(0, "NE", lambda: mix(True), lambda: mix(False))
            p.st(C["y"], 9)
            p.ld(12, C["vba"])                       # I2 back on the voice
            p.seti(2, 12)
            self.icmp(self.ci("fbe"), "NE", 0, lambda: self.bed(Mv("a", NEW), Mv("a", STA + 4), Mv("a", NEW + 4)))
            p.ld(12, C["pva"])
            p.seti(4, 12)
            p.ld(0, C["y"])
            p.stpost(4, 0)
            p.iconst(1, 4)
            p.iop(12, 12, "+", 1)
            p.st(C["pva"], 12)
        def fade():                                  # past the deadline: the last sum, halved each sample
            p.ld(0, C["y"])
            p.fconst(1, 0.5)
            p.fop(0, 0, "*", 1)
            p.st(C["y"], 0)
            p.ld(12, C["pva"])
            p.seti(4, 12)
            p.sti(0, 4, 0)
            p.iconst(1, 4)
            p.iop(12, 12, "+", 1)
            p.st(C["pva"], 12)

        def in_time():
            self.deadline()
            self.icmp(self.ci("dead"), "EQ", 0, sample, fade)
        p.iconst(0, A["sum"])
        p.st(C["pva"], 0)
        timed = DEADLINE and not p.run
        if timed:
            self.iset(self.ci("dead"), 0)
        p.loop(C["cnt0"], BLOCK, in_time if timed else sample)
        at(4, STA)
        at(1, SP_)

        def back():
            for wd in ("ph", "amp"):
                p.ldpost(0, 4)
                p.sti(PR[wd], 3, 0)
            p.ldpost(0, 1)
            p.sti(PR["sp"], 3, 0)
            p.sti(PR["spn"], 3, 0)
        self.recs(back)
        self.finish_or_ramp(False)

    def deadline(self) -> None:
        """every DL_EVERY samples but the first, the clock against max(HARD, LIMIT); past it dead = 1. Emit only. Clobbers R0, R1, R8..R12"""
        from ..perc import guard as G
        p, C = self.p, self.L.C

        def check():
            p.e("R8 = EMUCLK;", "the deadline")
            p.ld(9, G.MARK0)
            p.e("R8 = R8 - R9;")
            p.ld(10, G.HARD)
            p.ld(11, G.LIMIT)
            p.iop(10, 10, "MAX", 11)
            p.if_(8, "GT", 10, lambda: (G.count_kill(p), self.iset(self.ci("dead"), 1)), kind="i")

        def due():
            p.ld(0, C["cnt0"])
            p.iconst(1, DL_EVERY - 1)
            p.iop(1, 0, "AND", 1)
            p.ifz(1, "EQ", lambda: (p.iconst(1, BLOCK), p.if_(0, "NE", 1, check, kind="i")))
        self.icmp(self.ci("dead"), "EQ", 0, due)

    def ticks_l1(self) -> None:
        """TICK_L1: the block's 32 samples (see the switch). I1 walks the scratch records, I4 writes the new samples,
        I2 reads the neighbour's last sample (RING) and is put back on the voice after each sample's partials, I0 the
        partner's (COHE); I3 only inside `recs`. Registers in the partials' loop: F15 the phase then the sample
        (the sine's F12..F15), F1 a ramp, F2 the level, R3 the last samples' base, R4 COHE on, F5 1.0, F6 cohe,
        F7 rdry, F8 rwet, F9 y, R10 the count, R11 RING on"""
        p, C, L = self.p, self.L.C, self.L
        A = L.A
        rec, sa, sb, tap = A["trec"], A["tsa"], A["tsb"], A["tap"]

        # in: the records' words, the last samples (and the first again after the last: RING's neighbour of 11)
        p.iconst(12, rec)
        p.seti(4, 12)
        p.iconst(12, sa)
        p.seti(1, 12)

        def rec_in():
            for wd in ("inc", "ph", "da", "amp", "rel", "nxa"):
                p.ldi(0, PR[wd], 3)
                p.stpost(4, 0)
            p.ldi(0, PR["sp"], 3)
            p.stpost(1, 0)
        self.recs(rec_in)
        p.ld(0, sa)
        p.st(sa + 4 * N, 0)
        p.iconst(0, sa)
        p.st(C["pva"], 0)
        p.iconst(0, sb)
        p.st(C["nwa"], 0)

        def ap_copy(out: bool) -> None:
            """BLUR's eight words, the voice's (L2) to the scratch or back"""
            p.ld(12, C["vba"])
            p.iconst(13, 4 * VOICE["ap"])
            p.iop(12, 12, "+", 13)
            p.seti(4 if not out else 1, 12)
            p.iconst(12, tap)
            p.seti(1 if not out else 4, 12)
            p.loop_r(10, 8, lambda: (p.ldpost(0, 4), p.stpost(1, 0)), one=12)
        ap_copy(False)

        def p_head():
            p.ldpost(1, 1)                           # inc
            p.ldi(15, 0, 1)                          # ph
            p.fop(15, 15, "+", 1)
            p.if_(15, "GE", 5, lambda: p.fop(15, 15, "-", 5))
            p.stpost(1, 15)
            p.ldpost(1, 1)                           # da
            p.ldi(2, 0, 1)                           # amp
            p.fop(2, 2, "+", 1)
            p.stpost(1, 2)

        def p_rest():
            p.ldpost(1, 1)                           # rel
            p.ldpost(12, 1)                          # the partner's offset

            def coupled():
                p.iop(12, 12, "+", 3)
                p.seti(0, 12)
                p.ldi(13, 0, 0)
                p.fop(13, 6, "*", 13)
                p.fop(13, 13, "*", 1)
                p.fop(15, 15, "+", 13)
            p.ifz(4, "NE", coupled)
            p.fconst(12, 0.5)                        # sin_turns (o_sint's operations, inline)
            p.fop(14, 15, "+", 12)
            OP._floor_f(p, 14, 13)
            p.fop(15, 15, "-", 13)
            OP._sin_r(p)
            p.stpost(4, 15)

            def ringed():
                p.ldpost(13, 2)
                p.fop(14, 15, "*", 8)
                p.fop(15, 15, "*", 7)
                p.fop(14, 14, "*", 13)
                p.fop(15, 15, "+", 14)
            p.ifz(11, "NE", ringed)
            p.fop(15, 15, "*", 2)
            p.fop(9, 9, "+", 15)

        def partial():
            p_head()
            p_rest()

        def partial_skip():                          # SKIP_SILENT: level (F2) and ramp (F1) both +0: the phase only
            p_head()
            p.iop(12, 2, "OR", 1)
            p.ifz(12, "NE", p_rest, lambda: (p.ldpost(12, 1), p.ldpost(12, 1), p.stpost(4, 2)))

        def sample():
            p.ld(3, C["pva"])
            p.ld(12, C["nwa"])
            p.seti(4, 12)
            p.iconst(12, 4)
            p.iop(12, 12, "+", 3)
            p.seti(2, 12)
            p.iconst(12, rec)
            p.seti(1, 12)
            p.ld(4, C["fco"])
            p.ld(11, C["fri"])
            p.ld(6, C["cohe"])
            p.ld(7, C["rdry"])
            p.ld(8, C["rwet"])
            p.fconst(5, 1.0)
            p.fconst(9, 0.0)
            if SKIP_SILENT:                          # fsk, and not the block's last sample: the testing loop
                p.ld(0, C["fsk"])                    # (two copies of the loop, not three: code room)
                p.ld(12, C["cnt0"])
                p.iconst(13, 1)
                p.if_(12, "EQ", 13, lambda: p.iconst(0, 0), kind="i")
                p.ifz(0, "NE", lambda: p.loop_r(10, N, partial_skip, one=12),
                      lambda: p.loop_r(10, N, partial, one=12))
            else:
                p.loop_r(10, N, partial, one=12)
            p.st(C["y"], 9)
            p.ld(12, C["nwa"])                       # the new samples: the first again after the last, and BED's two
            p.seti(0, 12)
            p.ldi(0, 0, 0)
            p.sti(N, 0, 0)
            p.st(C["n0"], 0)
            p.ldi(0, 1, 0)
            p.st(C["n1"], 0)
            p.st(C["pva"], 12)                       # the arrays swap
            p.st(C["nwa"], 3)
            p.ld(12, C["vba"])                       # I2 back on the voice
            p.seti(2, 12)
            self.tick_tail(self.c("n0"), Mv("a", rec + 4 * 3), self.c("n1"), None, lambda: None, blur_l1=True)
        p.loop(C["cnt0"], BLOCK, sample)

        # out: 32 samples swap the arrays an even number of times, so the last samples are in the first array
        assert BLOCK % 2 == 0
        p.iconst(12, rec)
        p.seti(4, 12)
        p.iconst(12, sa)
        p.seti(1, 12)

        def rec_out():
            p.ldpost(0, 4)
            p.ldpost(0, 4)
            p.sti(PR["ph"], 3, 0)
            p.ldpost(0, 4)
            p.ldpost(0, 4)
            p.sti(PR["amp"], 3, 0)
            p.ldpost(0, 4)
            p.ldpost(0, 4)
            p.ldpost(0, 1)
            p.sti(PR["sp"], 3, 0)
            p.sti(PR["spn"], 3, 0)
        self.recs(rec_out)

        ap_copy(True)


# 2026-12-22, BY_PARTIAL, rprof x 1.28 (the unit's clock against the emulated cycles): no COHE, RING or BED, its dearest panel (STRATA FREE) 26,514; with them (STRATA) 45,983
FLOOR_FREE, FLOOR_COUPLED = 34_000, 58_900
# STRATA FIELD without RING or BED (COHE does not couple there): its dearest panel (rprof STRATA F4, 2026-12-30) 21,621 x 1.28 = 27,675, with the margin of FLOOR_FREE (x 1.28)
FLOOR_FIELD = 36_000


def guard_floor(p, t_word: int, floor: int) -> None:
    """guard.around's floor_code: R13 = FLOOR, or FLOOR_FREE when COHE, RING and BED all read 0 in slot t's frame words, as the knobs are read.
    Clobbers R0, R1, R3, R4, R5, R12, I1, I12"""
    from . import machines as SM
    p.ld(5, t_word)
    PP.t146(p, 5, 5)
    p.iconst(4, 0)
    def on(c):
        PP.half(p, 3, 168 + 2 * SM.SLOTS[c][1], 5)
        p.iop(4, 4, "OR", 3)
    for c in ("COHE", "RING", "BED") if not FIELD else ("RING", "BED"):
        on(c)
    if FIELD:                                  # (R5, once the words are read: the floor when nothing couples)
        PP.half(p, 3, 168 + 2 * SM.FIELD_SLOT, 5)
        p.iconst(12, SM.FIELD_MARK)
        p.if_(3, "EQ", 12, lambda: p.iconst(5, FLOOR_FIELD), lambda: (on("COHE"), p.iconst(5, FLOOR_FREE)), kind="i")
    p.lsh(4, 4, -8)
    p.iconst(13, floor)
    p.ifz(4, "EQ", (lambda: (p.iconst(12, 0), p.iop(13, 12, "+", 5))) if FIELD else (lambda: p.iconst(13, FLOOR_FREE)))
    from ..perc import guard as G
    G.floor_to_hard(p)


def voice(p, L: Layout, t: int | None = None) -> TG:
    g = TG(p, L)
    saved = p.scr_on
    p.iconst(0, L.base5)
    p.seti(5, 0, "the scratch's base + WIN words")
    p.scr_on = True
    g.voice(t)
    p.scr_on = saved
    return g


def run_voice(L: Layout, read, t: int, mem=None):
    mem = mem or Mem(read)
    p = FP_.FProg("run", mem=mem)
    p.pool = {}
    p.spill = None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L, t)
    return p, mem


def layout() -> Layout:
    from ..waverider import dsp
    return Layout(FP_.layout(), dsp.STRATA_TABLES_DDR)
