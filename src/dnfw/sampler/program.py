"""The sample machines' DSP program (docs/sampler.md), in PERC's two-backend DSL
(dnfw.perc.dsl): the same calls are the SHARC assembly and its exact model.

Entered from PERC's tail; loops the 16 slots and renders every track whose machine type
is a sample machine with an engine, then jumps on to RESONATOR (and so to CZ and PING,
whose tail restores the registers PERC saved).

A voice plays one pool slot (dnfw.sampler.machines.POOL_*): float32 mono frames in DDR,
read with linear interpolation at an integer position plus a fraction, forward or
backward, once or looping. A note latches the machine, the slot and the region; the
pitch (the note, TUNE, the slot's own rate) and the level follow the knobs every block.
"""

from __future__ import annotations

import math

from ..perc import machines as PM
from ..perc import program as PP
from ..perc.dsl import Prog, s32
from . import machines as SM
from ..fascia import machines as _FSC

# v0.45: FASCIA (type 18) has its own program, chained after this one (dnfw.fascia.program,
# fascia.asm: smp.asm's tail jumps to it); until it was, this program wrote a FASCIA voice's
# buffer silence (FASCIA_MUTE, now off: a type-18 slot is "not a sample machine" here)
FASCIA_TYPES = (_FSC.TYPE,)
FASCIA_MUTE = False

V = dict(on=0, mach=1, pos=2, frac=3, lo=4, hi=5, loop=6, mode=7, base=8, frames=9, rate=10,
         last=11, low=12, fmt=13,
         # v0.15, the time machines: STRETCH's source position and two grains (phase,
         # position); WERP's segment, its sample count, and the position in it
         spos=14, ph0=15, gp0=16, ph1=17, gp1=18, seg=19, wacc=20, rel=21,
         # v0.18: the block's end fade (the DT2's: a voice that ends inside a block fades
         # over it), and STRETCH's jump (source frames, signed by the play direction)
         fade=22, fg=23, dg=24, jj=25,
         fixed=26,                       # GRID's NOTE mode: the note picks the slice, not the pitch
         walive=27,                      # WERP: its run of segments goes on (V['on'] is its segment)
         fin=28, fig=29,                 # the note's first block fades in (the DT2's 0x17c), its gain
         nsl=30,                         # v0.19: the sample's slices (its entry's format word, bits 8..15)
         sla=31)                         # v0.23: its slice table's address when edited on the instrument (0: after its frames)
STATE_WORDS = 16
STATE_STRIDE = 128                       # v0.15: 32 words (the time machines)
SC_WORDS = ("t", "count", "tr", "trig", "sbase", "type", "rate", "kill",
            "tune", "play", "samp", "a", "b", "c", "lev", "x", "y", "n", "tmp",
            "pph", "pix", "pbad", "pres", "pcnt",   # v0.22: the RAM check (probe); before, v0.14..v0.19's mailbox
            # v0.25: the recorder's preview (pvmix): its next word's address, the words left,
            # the loop's count and its save area (R0..R3, R12, R13, I1, ASTAT)
            "pva", "pvn", "pvk", "pvs0", "pvs1", "pvs2", "pvs3", "pvs12", "pvs13", "pvsi", "pvsa",
            "pvl0", "pvln",                 # v0.30: the preview's start and length, the latter + LOOP_BIT to loop
            "sr", "dir", "add", "smode", "nseg", "nin", "nout", "acc", "pass", "lp",   # v0.15; v0.18 kill, add, pass, lp
            "xfn", "xfa", "xfi", "xfs",                # CFAD: its length, where it starts, 1/length, the shift
            # the recorder: its state (0 idle, 1 armed, 2 recording, 3 full), slot entry,
            # frames so far, their limit, source, threshold, its frames' base, the track
            "rst", "rent", "rpos", "rmax", "rsrc", "rthr", "rbase", "rchan", "rpk",
            "rseq", "rmode",                           # v0.15: the last command's sequence; armed on 0 THRES, 1 PLAY
            "tr0", "note", "segnext")                  # v0.18: TUNE's transposition alone; the note; WERP's boundary
# (RIFT v0.53..v0.55 had MSTR DRIVE's glide words here, past the 64 words the scratch has: on REC_STAGE. v0.56: SM.MDRV_AT)
assert len(SC_WORDS) * 4 <= 0x100 + 4, "the scratch's words: SEGNEXT, the last, shares REC_STAGE's first (set and read within a voice's call)"
GRAIN = 2048                              # STRETCH's grain, output samples (43 ms); two, half apart
TEMPO_OFFSET = 216                        # the frame's tempo word: BPM x 120 (docs/modulation-display.md)


class Layout:
    def __init__(self, state: int, scratch: int, pool: int, exp2: int, tables: int = 0, dec: int = 0, fast: int = 0):
        self.state, self.pool, self.exp2, self.dec, self.fast = state, pool, exp2, dec, fast     # FAST: READ_WORDS words of L1 (read_block)
        self.C = {w: scratch + 4 * k for k, w in enumerate(SC_WORDS)}
        self.C.update(SM.MDRV_AT)                 # RIFT v0.56: MSTR DRIVE's words (and pvmix's extra saves) in L2
        # PM.exp2 reads the table through L.T; v0.18: the DT2 reader's tables (tables_bytes)
        self.T = {"exp2": exp2, "poly": tables, "decim": tables + 4 * POLY_ROWS * POLY_TAPS,
                  "gain": tables + 4 * POLY_ROWS * POLY_TAPS + 16}


# -- v0.18: the DT2's sample reader (docs/sampler.md) -------------------------------------
# its 6-tap, 256-phase interpolator at 96 kHz and its 2:1 all-pass decimator, with the
# coefficients read from the owner's DT2 image at build time (dnfw.dt2.rom)
POLY_ROWS, POLY_TAPS = 256, 6
DEC_WORDS = 12                            # a voice's decimator: 4 even inputs, 4 outputs, 4 odd
DEC_STRIDE = 4 * DEC_WORDS


PLAY_GO = True   # 2026-12-19 (the owner, Q-R-29: a PLAY take starts at the PLAY press): CMD_GO starts an armed R.STRT PLAY take;
                 # False: v0.61's (only the first note starts it; rec.c's REC_PLAY_PRESS 0 sends no CMD_GO)

def tables_l2(p) -> None:
    """RIFT v0.49 (the owner, 2026-12-05: "free up cpu in any way you can"; DN2 mk2 v0.86's LEAN, ported): the DT2
    reader's coefficient table, read six taps a sample by every sample voice, out of DDR into L2 (dsp.SMP_TABLES_L2,
    in the Monomachine scratch's free head, which loads as zeros): copied from its link copy (dsp.SMP_TABLES_DDR)
    on the first block the link's tables are in, then a flag word after it holds TABLE_MAGIC. Same words, so
    the voices are bit for bit as before; each tap read costs an L2 access instead of a DDR one. A reloaded
    DSP image zeroes the flag and copies again. Clobbers R0, R10..R12, I1, I4."""
    from ..waverider import dsp as _dsp
    n = len(tables_bytes()) // 4
    flag = _dsp.SMP_TABLES_L2 + 4 * n
    assert flag + 4 <= _dsp.SMP_TABLES_L2_END
    p.ld(0, flag)
    p.iconst(12, SM.TABLE_MAGIC)

    def copy():
        p.iconst(12, _dsp.SMP_TABLES_DDR)
        p.seti(4, 12)
        p.iconst(12, _dsp.SMP_TABLES_L2)
        p.seti(1, 12)
        p.loop_par(10, n, lambda: p.ldpost(0, 4), one=11, tail=("st", 1, 0))
        p.iconst(0, SM.TABLE_MAGIC)
        p.st(flag, 0)
    p.if_(0, "NE", 12, copy, kind="i")


def tables_bytes() -> bytes:
    """the interpolator's 256 x 6 coefficients, then the decimator's four, as float32;
    then the gain that makes LEV 100 play a sample at its own level (the interpolator's
    rows sum to about 0.4045, -7.9 dB, which the DT2 makes up after it)"""
    import struct
    from ..dt2 import rom
    rows = rom.polyphase()
    g = sum(sum(r) for r in rows) / len(rows)
    return struct.pack(f"<{POLY_ROWS * POLY_TAPS}f", *(c for r in rows for c in r)) + \
        struct.pack("<4f", *rom.decimator()) + struct.pack("<f", 1.0 / g)


def v(p: Prog, d: int, w: str) -> None:
    p.ldi(d, V[w], 2, w)


def vs(p: Prog, w: str, s: int) -> None:
    p.sti(V[w], 2, s, w)


def ctl(p: Prog, d: int, rec: int, k146: int) -> None:
    """Rd = the control on record REC as an integer 0..top. Clobbers R0, R1, R12, I1."""
    slot, lo, top = SM.RECORDS[rec]
    PP.half(p, d, PM.frame_offset(slot), k146)
    p.lsh(d, d, -8)
    p.iconst(12, -lo)
    p.iop(d, 12, "+", d)
    p.iconst(12, 0)
    p.iop(d, d, "MAX", 12)
    p.iconst(12, top)
    p.iop(d, d, "MIN", 12)


# v0.28 (a user's report: "when I trigger the next slice, sometimes a small section of the
# slice before plays"): SLICE and GRID take their slice when the note comes (SLCE, or the
# note itself in NOTE mode). If the step's SLCE lock or its note reaches the DSP a block
# after the trigger, the note latches the slice before and plays it. So for the note's
# first RELATCH_BLOCKS blocks, a change of SLCE or of the note is taken as the note again
# (C['trig'] = 1: the old start fades over the block, the right slice starts). Each slot:
# SLCE, the note cell's word, the blocks since its note (in the room W2's random table
# had, which v0.28 left free). The owner's account of it (2026-10-27): in KEYBOARD mode,
# the first press of a new key plays the slice before "real quick", then its own; later
# presses of that key are right: the key's note reaches the DSP after its trigger. 24
# blocks (16 ms) covers that; a turn of SLCE that soon after a note means that note.
RELATCH = 0x2E0100
RELATCH_BLOCKS = 24
# RIFT v0.31 (the owner, 2026-11-27: SLICE "a little shaky ... as if it lags a step behind", a slice
# "doesn't always make the sound it should"; measured: each slice-locked trig reaches the DSP on its
# own block, but on a fresh voice, and the step before's slice played on under it). As the DT2's
# SLICE and GRID, one voice a track: a SLICE or GRID note claims its track (OWNER + 4 track = voice +
# 1); every other SLICE or GRID voice of that track then fades out over its next block (the
# retrigger's own fade, C['kill']) and ends. The words lie in the recorder GAIN span's zeros (after
# RELATCH's 256 bytes; nothing else reads 0x2e0200..0x2e0240); an owner outside 1..16 is none.
OWNER = 0x2E0200
ONE_VOICE = True
BLOCKS_DM = 0x2DE118                     # block_count.asm's running count of blocks (mod 2^32)


def relatch(p: Prog, L: Layout) -> None:
    C = L.C
    p.ld(9, C["t"])
    p.lsh(12, 9, 4)
    p.iconst(11, RELATCH)
    p.iop(12, 11, "+", 12)
    p.seti(5, 12, "this slot's latch words")
    PP.t146(p, 10, 9)
    ctl(p, 6, SM.SLICE_REC, 10)              # SLCE now (R6)
    p.ld(9, C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, PP.NOTE_CELLS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(7, 0, 1)                           # the note cell's word now (R7)
    p.ld(0, C["trig"])

    def remember():
        p.sti(0, 5, 6)
        p.sti(1, 5, 7)
        p.iconst(8, 0)
        p.sti(2, 5, 8)

    def young():                             # no note this block: within its first blocks?
        p.ldi(8, 2, 5)
        p.iconst(12, RELATCH_BLOCKS)

        def check():
            p.inc(8)                          # RIFT v0.56: was R12 = 1; R8 += R12
            p.sti(2, 5, 8)
            p.ld(0, C["type"])               # SLICE or GRID now, and its note still on
            p.iconst(1, 0)
            p.iconst(12, SM.TYPE_OF["SLICE"])
            p.if_(0, "EQ", 12, lambda: p.iconst(1, 1), kind="i")
            p.iconst(12, SM.TYPE_OF["GRID"])
            p.if_(0, "EQ", 12, lambda: p.iconst(1, 1), kind="i")

            def sliced():
                v(p, 0, "on")

                def on():
                    p.ldi(0, 0, 5)
                    p.ldi(1, 1, 5)
                    p.e("R0 = R0 - R6;")
                    p.e("R1 = R1 - R7;")
                    if p.run:
                        p.r[0] = (p.r[0] - p.r[6]) & 0xFFFFFFFF
                        p.r[1] = (p.r[1] - p.r[7]) & 0xFFFFFFFF
                    p.iop(0, 0, "OR", 1)

                    def again():
                        p.iconst(0, 1)
                        p.st(C["trig"], 0)
                        remember()
                    p.ifz(0, "NE", again)
                p.ifz(0, "NE", on)
            p.ifz(1, "NE", sliced)
        p.if_(8, "LT", 12, check, kind="i")
    p.ifz(0, "NE", remember, young)


def tofloat(p: Prog, d: int, a: int, scale: float = 1.0) -> None:
    """Fd = float(Ra) * scale. Clobbers R12."""
    p.iconst(12, 0)
    p.float_(d, a, 12)
    if scale != 1.0:
        p.fconst(12, scale)
        p.fop(d, d, "*", 12)


# 2026-12-29 (8 RIFT beside 8 samples): a sample track with nothing sounding and no note this block writes its 32 zeros and is done. Until now it worked
# out its note, TUNE, level and machine first, every block (about 1,800 cycles a silent track): scratch words, written again before anything reads them.
# SMEAR (rendered elsewhere) and a WERP run (its clock counts while it rests) take the whole way. False: every track does
REST_FAST = True


def resting(p: Prog, L: Layout, full) -> None:
    """after relatch (C['trig'] is this block's): the zeros alone, or FULL()"""
    p.ld(13, L.C["trig"])
    v(p, 0, "on")
    p.iop(13, 13, "OR", 0)
    p.iconst(12, SM.TYPE_OF["WERP"])
    p.ld(0, L.C["type"])
    p.if_(0, "EQ", 12, lambda: p.iconst(13, 1), kind="i")
    v(p, 0, "mach")
    p.if_(0, "EQ", 12, lambda: p.iconst(13, 1), kind="i")

    def zeros():
        buffer(p, L)
        p.iconst(6, 0)
        p.loop_par(10, 8, lambda: [p.stpost(4, 6) for _ in range(4)], one=12)
    p.ifz(13, "EQ", zeros, full)


def voice(p: Prog, L: Layout, t: int | None = None) -> None:
    C = L.C
    if p.run:
        p.iconst(9, t)
        p.st(C["t"], 9)
    p.ld(9, C["t"])
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12, "this slot's state")
    # the trigger bit
    p.ld(0, PP.TRIG_WORD)
    p.lsh(0, 0, -16)
    p.iconst(1, 1)
    p.ld(9, C["t"])
    PP._shift_by(p, 1, 9)
    p.iop(0, 0, "AND", 1)
    p.st(C["trig"], 0)
    relatch(p, L)                            # v0.28: a SLICE/GRID note whose slice came a block late
    if REST_FAST:
        resting(p, L, lambda: controls(p, L))
    else:
        controls(p, L)


def controls(p: Prog, L: Layout) -> None:
    """voice, past its trigger: a voice that sounds, or starts"""
    C = L.C
    # the controls this block
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    # v0.51 (a tester: "sample tune is truncated to int though shows decimal places .. -0.01 plays one
    # semitone lower, 0.5 plays the same as 0.0"; a 0.01-deep TUNE LFO stepped a semitone at a time):
    # the whole word, its low byte the semitone's fraction in 1/256 (what the screen shows and the
    # LFO moves), not the word >> 8 that floored it. 0x4000 is 0 (record 238: value 64 - lo 4 = 60)
    slot = SM.RECORDS[SM.TUNE_REC][0]
    PP.half(p, 4, PM.frame_offset(slot), 10)
    p.iconst(12, 4 << 8)
    p.iop(4, 4, "MAX", 12)
    p.iconst(12, 124 << 8)
    p.iop(4, 4, "MIN", 12)
    p.iconst(12, -(64 << 8))
    p.iop(4, 12, "+", 4)                     # semitones x 256, -60.00..+60.00
    tofloat(p, 5, 4, 1.0 / (12.0 * 256.0))
    p.st(C["tune"], 5)
    ctl(p, 4, SM.LEV_REC, 10)
    tofloat(p, 5, 4, 1.0 / SM.LEV_UNITY)
    p.st(C["lev"], 5)
    # the note, as PERC reads it: tr = 2^((note - 60) / 12 + tune / 12)
    p.ld(9, C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, PP.NOTE_CELLS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(8, 0, 1)
    p.lsh(12, 8, -23)
    p.iconst(13, 0xFF)
    p.iop(12, 12, "AND", 13)
    p.if_(12, "EQ", 13, lambda: p.iconst(8, 0), kind="i")
    p.ifz(8, "LT", lambda: p.iconst(8, 0))
    p.st(C["note"], 8)
    p.fconst(12, 60.0)
    p.fop(8, 8, "-", 12)
    p.fconst(12, 1.0 / 12.0)
    p.fop(8, 8, "*", 12)
    p.ld(5, C["tune"])
    p.fop(8, 8, "+", 5)
    PM.exp2(p, L, 9, 8)
    p.st(C["tr"], 9)
    p.ld(8, C["tune"])                       # v0.18: TUNE alone (GRID's NOTE mode)
    PM.exp2(p, L, 9, 8)
    p.st(C["tr0"], 9)
    # RIFT v0.16: SMEAR (type 9): its mailbox for smear.asm, which renders it (dnfw.smear.stage)
    p.ld(0, C["type"])
    p.iconst(12, SM.TYPE_OF["WERP"])

    def rest():
        # v0.18: a note while the voice sounds: the old note is rendered first, fading out over
        # the block, and the new one is added to it (the DT2 gives a retrigger a second voice,
        # and fades the first): two passes, the first only for that
        p.iconst(0, 0)
        p.st(C["kill"], 0)
        p.st(C["add"], 0)
        p.st(C["pass"], 0)
        p.st(C["segnext"], 0)
        p.ld(0, C["trig"])
        p.ifz(0, "NE", lambda: (v(p, 0, "on"), p.ifz(0, "NE", lambda: (p.iconst(0, 1), p.st(C["kill"], 0)))),
              lambda: werp_clock(p, L))
        if ONE_VOICE:
            one_voice(p, L)

        def a_pass():
            p.ld(0, C["pass"])
            p.ld(1, C["kill"])
            p.iop(0, 0, "OR", 1)
            p.ifz(0, "NE", lambda: (v(p, 0, "on"), p.ifz(0, "NE", sounding, lambda: silence(p, L))))
            p.ld(0, C["pass"])

            def first():                          # a note: latch the machine, the slot and the region
                p.ld(0, C["trig"])

                p.ifz(0, "NE", lambda: start(p, L))
                p.ld(0, C["segnext"])                 # WERP: the next segment starts (a note of its own)
                p.ifz(0, "NE", lambda: werp_next(p, L))
                p.ld(0, C["kill"])
                p.st(C["add"], 0)
                p.iconst(0, 0)
                p.st(C["kill"], 0)
            p.ifz(0, "EQ", first)
            p.iconst(0, 1)
            p.st(C["pass"], 0)

        def sounding():
            live(p, L)
            v(p, 0, "on")
            p.ifz(0, "NE", sounding_on, lambda: silence(p, L))

        def sounding_on():
            p.ld(4, C["tr"])
            v(p, 0, "fixed")
            p.ifz(0, "NE", lambda: p.ld(4, C["tr0"]))
            v(p, 5, "rate")
            p.fop(4, 4, "*", 5)
            p.st(C["rate"], 4)
            # the time machines (WERP 9, STRETCH 10, REPITCH 11) take the tempo
            v(p, 0, "mach")
            p.iconst(12, SM.TYPE_OF["WERP"])

            def maybe_timed():
                p.iconst(12, SM.TYPE_OF["REPITCH"])
                p.if_(0, "LE", 12, lambda: tempo(p, L), kind="i")
            p.if_(0, "GE", 12, maybe_timed, kind="i")
            v(p, 0, "mach")
            p.iconst(12, SM.TYPE_OF["REPITCH"])
            # REPITCH: the region in BARS, no TUNE, no note (as the DT2's)
            p.if_(0, "EQ", 12, lambda: (p.ld(4, C["sr"]), p.st(C["rate"], 4)), kind="i")
            # (2026-12-29: until now a WERP latch had a second copy of `render` here, the same code: 319 instructions)
            v(p, 0, "mach")
            p.iconst(12, SM.TYPE_OF["STRETCH"])
            p.e("COMP(R0, R12);")
            p._branch(lambda: p.r[0] == p.r[12], "EQ", lambda: render_stretch(p, L), lambda: render(p, L))
        p.loop(C["lp"], 2, a_pass)
    p.if_(0, "EQ", 12, lambda: smear_glue(p, L), rest, kind="i")


def one_voice(p: Prog, L: Layout) -> None:
    """RIFT v0.31: SLICE and GRID, one voice a track (OWNER, above). A note of either stamps its track's
    word and its own (RELATCH's fourth word of its slot) with the DSP's block count; a voice of either
    that is on, with no note, and whose track was stamped on a later block than its own note (and before
    this block), is given C['kill'] (faded over this block, then off). Notes on one block (a chord) keep
    each other.
    Clobbers R0, R8..R15, I1."""
    from ..smear.route import _route        # (numpy-free: the ColdFire emulator's venv has none)
    C = L.C
    lo_t, hi_t = SM.TYPE_OF["GRID"], SM.TYPE_OF["SLICE"]
    assert hi_t == lo_t + 1

    def owner_word():                           # I1 = the voice's track's word
        p.ld(9, C["t"])
        _route(p, 14, 9)
        p.lsh(12, 14, 2)
        p.iconst(11, OWNER)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12, "its track's stamp")

    def own_word():                             # I1 = the voice's own stamp (RELATCH slot word 3)
        p.ld(9, C["t"])
        p.lsh(12, 9, 4)
        p.iconst(11, RELATCH + 12)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12, "its own stamp")

    def ours(then):                             # R0 = a machine type: SLICE or GRID -> then()
        p.iconst(12, lo_t)
        p.if_(0, "GE", 12, lambda: (p.iconst(12, hi_t), p.if_(0, "LE", 12, then, kind="i")), kind="i")

    def claim():
        p.ld(15, BLOCKS_DM)
        owner_word()
        p.sti(0, 1, 15)
        own_word()
        p.sti(0, 1, 15)

    def check_on():
        def stale():
            owner_word()
            p.ldi(8, 0, 1)                      # the track's stamp
            own_word()
            p.ldi(10, 0, 1)                     # its own
            p.ld(13, BLOCKS_DM)
            p.iop(13, 13, "-", 8)               # now less the track's stamp: > 0 when stamped on an earlier
            p.iop(8, 8, "-", 10)                # block (a stamp this block waits a block: the voices run in any
            p.iconst(12, 0)                     # order, each on the memory as it entered); the track's less its own

            def later():
                p.if_(13, "GT", 12, lambda: (p.iconst(0, 1), p.st(C["kill"], 0)), kind="i")
            p.if_(8, "GT", 12, later, kind="i")
        v(p, 0, "mach")
        ours(stale)

    def check():
        v(p, 0, "on")
        p.ifz(0, "NE", check_on)
    p.ld(0, C["trig"])
    p.ifz(0, "NE", lambda: (p.ld(0, C["type"]), ours(claim)), check)


def smear_latch(p: Prog, L: Layout) -> None:
    """RIFT v0.16: a SMEAR note: the slot SAMP names latched (start()'s pool and buffer reading,
    without the regions and slices): base, frames, rate, format, checked by entry_check; on = a
    playable slot."""
    C = L.C
    p.iconst(0, 0)
    vs(p, "on", 0)
    vs(p, "frames", 0)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 4, SM.SAMP_REC, 10)
    p.iconst(12, -1)
    p.iop(4, 12, "+", 4)                     # SAMP 0 is OFF
    p.st(C["samp"], 4)
    p.ld(0, L.pool)
    p.iconst(12, SM.POOL_MAGIC)

    def found():
        p.ld(0, L.pool + 4)
        p.ld(4, C["samp"])
        p.iconst(12, SM.REC_FIRST)
        p.if_(4, "GE", 12, lambda: p.iconst(0, SM.BUF_SLOT0 + SM.BUF_HALVES), kind="i")

        def have():
            p.ld(4, C["samp"])
            p.iconst(12, SM.BUF_SLOT0)

            def pool_entry():
                p.lsh(4, 4, 4)
                p.iconst(12, L.pool + 8)
                p.iop(4, 12, "+", 4)
                p.seti(1, 4)
                p.ldi(5, 0, 1)
                p.ldi(6, 1, 1)
                p.ldi(7, 2, 1)
                p.ldi(8, 3, 1)

            def buf_entry():
                p.iconst(12, -SM.BUF_SLOT0)
                p.iop(4, 12, "+", 4)
                p.lsh(5, 4, 3)
                p.lsh(4, 4, 2)
                p.ipass(12, 5)
                p.iop(4, 12, "+", 4)
                p.iconst(12, L.pool + SM.BUF_DIR)
                p.iop(4, 12, "+", 4)
                p.seti(1, 4)
                p.ldi(5, 0, 1)
                p.ldi(6, 1, 1)
                p.fconst(7, 1.0)
                p.iconst(8, SM.FMT_I16)
            p.if_(4, "GE", 12, buf_entry, pool_entry, kind="i")
            vs(p, "rate", 7)
            entry_check(p, L)
            vs(p, "base", 5)
            vs(p, "frames", 6)
            p.iconst(12, 0xFF)
            p.iop(8, 8, "AND", 12)
            vs(p, "fmt", 8)
            p.iconst(0, 0)
            p.ifz(6, "GT", lambda: p.iconst(0, 1))
            vs(p, "on", 0)

        def inrange():
            p.ld(4, C["samp"])
            p.ifz(4, "GE", have)
        p.ld(4, C["samp"])
        p.e("COMP(R4, R0);")
        p._branch(lambda: s32(p.r[4]) < s32(p.r[0]), "LT", inrange, None)
    p.e("COMP(R0, R12);")
    p._branch(lambda: p.r[0] == p.r[12], "EQ", found, None)


def smear_glue(p: Prog, L: Layout) -> None:
    """RIFT v0.16: a SMEAR track: at a note the slot latched as every sample machine's (start:
    base, frames, rate, format, checked against the pool; an empty or bad slot: on 0); then its
    mailbox (dnfw.smear.stage): on, the trig, TR (the note and TUNE x the slot's rate), the rate,
    base, frames (0 when the voice is off), format and the twelve knobs (0..127)."""
    from ..smear import stage as SG
    from ..waverider import dsp as _dsp
    C = L.C
    p.ld(0, C["trig"])
    p.ifz(0, "NE", lambda: smear_latch(p, L))
    p.ld(9, C["t"])
    p.lsh(9, 9, 7)
    p.iconst(12, _dsp.SMEAR_MBOX)
    p.iop(9, 12, "+", 9)
    p.seti(5, 9, "the track's mailbox")
    p.ld(0, C["trig"])
    p.ifz(0, "NE", lambda: p.iconst(0, 1))
    p.sti(SG.MB_TRIG, 5, 0)
    v(p, 4, "rate")
    p.ld(0, C["tr"])
    p.fop(0, 0, "*", 4)
    p.sti(SG.MB_TR, 5, 0)
    p.sti(SG.MB_RATE, 5, 4)
    v(p, 0, "base")
    p.sti(SG.MB_BASE, 5, 0)
    v(p, 1, "on")
    v(p, 0, "frames")
    p.ifz(1, "EQ", lambda: p.iconst(0, 0))
    p.sti(SG.MB_FRAMES, 5, 0)
    v(p, 0, "fmt")
    p.sti(SG.MB_FMT, 5, 0)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    from ..smear import live as SLV
    for k, name in enumerate(SLV.CONTROLS):
        rec = SM.SMEAR_RECORDS[name]
        if rec in (SM.TUNE_REC, SM.SAMP_REC):
            continue                         # (TUNE is in TR, the slot latched: the voice reads neither)
        ctl(p, 4, rec, 10)
        top = SM.SMEAR_TOPS.get(name, SM.RECORDS[rec][2])
        if top != 127:                     # STRT, SIZE 0..120: to 0..127
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.fconst(12, 127.0 / top)
            p.fop(4, 4, "*", 12)
            p.trunc(4, 4)
            # RIFT v0.29: never past 127 (a coarse 121..127, saved before STRT and SIZE were fine,
            # indexed past SMEAR's 128-entry tables: a tester's "other divisions")
            p.iconst(12, 127)
            p.iop(4, 4, "MIN", 12)
        p.sti(SG.MB_KN + k, 5, 4)
    p.iconst(0, SG.MB_MAGIC)
    p.sti(SG.MB_ON, 5, 0)


def out(p: Prog, L: Layout, x: int) -> None:
    """the next sample of the slot's buffer (I4) = Fx, or + Fx when C['add'] (a retrigger's
    second pass, v0.18). Clobbers R13."""
    p.ld(13, L.C["add"])
    p.ifz(13, "NE", lambda: (p.ldi(13, 0, 4), p.fop(x, x, "+", 13)))
    p.stpost(4, x)


def silence(p: Prog, L: Layout) -> None:
    """32 zeros (nothing, on a retrigger's second pass: the old note's fade is there)"""
    p.ld(0, L.C["add"])

    def zeros():
        buffer(p, L)
        p.iconst(6, 0)
        p.loop(L.C["count"], 32, lambda: p.stpost(4, 6))
    p.ifz(0, "EQ", zeros)


def zero_block(p: Prog, L: Layout) -> None:
    """v0.45: the slot's buffer, 32 zeros, unconditionally (FASCIA's voices until its program)"""
    buffer(p, L)
    p.iconst(6, 0)
    p.loop(L.C["count"], 32, lambda: p.stpost(4, 6))


def buffer(p: Prog, L: Layout) -> None:
    p.ld(9, L.C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, PP.BUFFERS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, 0, 1)
    p.seti(4, 0, "the slot's buffer")


def start(p: Prog, L: Layout) -> None:
    """A note: the machine from the record, the pool slot from SAMP, the region and the
    play mode from the machine's controls. A slot the pool does not hold leaves the
    voice off."""
    C = L.C
    dec_reset(p, L)
    p.iconst(0, 0)
    vs(p, "on", 0)
    vs(p, "fixed", 0)
    p.ld(0, C["type"])
    # v0.49: FLEX is ONESHOT on its buffer (the ColdFire writes the buffer's SAMP; v0.44..v0.47
    # BOUNCE was STRETCH, fitted to the take's steps)
    p.iconst(12, SM.TYPE_OF["FLEX"])
    p.if_(0, "EQ", 12, lambda: p.iconst(0, SM.TYPE_OF["ONESHOT"]), kind="i")
    vs(p, "mach", 0)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 4, SM.SAMP_REC, 10)               # 0..127; v0.44: to 144 (a buffer half)
    p.st(C["samp"], 4)
    ctl(p, 4, SM.PLAY_REC, 10)               # 0..127 -> 0..3
    p.lsh(4, 4, -5)
    vs(p, "mode", 4)
    # the pool: its magic, its count, the slot's entry
    p.ld(0, L.pool)
    p.iconst(12, SM.POOL_MAGIC)

    def found():
        p.ld(0, L.pool + 4)                  # count
        p.ld(4, C["samp"])
        p.iconst(12, -1)
        p.iop(4, 12, "+", 4)                 # SAMP 0 is OFF: slot = SAMP - 1
        p.st(C["samp"], 4)
        # the recorder's slots are the DSP's own, whatever count the pool has; v0.44: so are
        # BOUNCE's buffer halves (slots BUF_SLOT0..: the buffer directory, SM.BUF_DIR)
        p.iconst(12, SM.REC_FIRST)
        p.if_(4, "GE", 12, lambda: p.iconst(0, SM.BUF_SLOT0 + SM.BUF_HALVES), kind="i")
        p.e("COMP(R4, R0);")

        def have():
            p.ld(4, C["samp"])
            p.iconst(13, 0)                  # R13: a buffer half's steps (0: a pool slot)
            p.iconst(12, SM.BUF_SLOT0)

            def pool_entry():
                p.lsh(4, 4, 4)               # 16 bytes an entry
                p.iconst(12, L.pool + 8)
                p.iop(4, 12, "+", 4)
                p.seti(1, 4)
                p.ldi(5, 0, 1)
                p.ldi(6, 1, 1)
                p.ldi(7, 2, 1)
                p.ldi(8, 3, 1)               # the format: 0 float32, 1 int16 (v0.14)

            def buf_entry():                 # v0.44: address, frames, steps; rate 1, int16
                p.iconst(12, -SM.BUF_SLOT0)
                p.iop(4, 12, "+", 4)
                p.lsh(5, 4, 3)
                p.lsh(4, 4, 2)
                p.ipass(12, 5)
                p.iop(4, 12, "+", 4)         # x 12
                p.iconst(12, L.pool + SM.BUF_DIR)
                p.iop(4, 12, "+", 4)
                p.seti(1, 4)
                p.ldi(5, 0, 1)
                p.ldi(6, 1, 1)
                p.ldi(13, 2, 1)
                p.iconst(12, SM.MAIN_MARK)
                p.iop(10, 13, "AND", 12)     # RIFT v0.14: a MAIN take's mark, kept with the steps
                p.iconst(12, 0x7FFF)
                p.iop(13, 13, "AND", 12)
                p.iconst(12, 1)
                p.iop(13, 13, "MAX", 12)     # 1..32767 steps (0 would divide by it)
                p.iop(13, 13, "OR", 10)
                p.fconst(7, 1.0)
                p.iconst(8, SM.FMT_I16)
            p.if_(4, "GE", 12, buf_entry, pool_entry, kind="i")
            vs(p, "base", 5)
            vs(p, "frames", 6)
            vs(p, "rate", 7)
            p.st(C["x"], 13)                 # the steps, for below (entry_check clobbers R9..R13)
            entry_check(p, L)                # v0.33: an entry that does not lie in the pool plays as empty
            vs(p, "base", 5)
            vs(p, "frames", 6)
            p.lsh(9, 8, -8)                  # v0.19: bits 8..15 the slices it has
            p.iconst(12, 0xFF)
            p.iop(9, 9, "AND", 12)
            vs(p, "nsl", 9)
            # v0.23: bit 16, the slices were made on the instrument: their table is the
            # slot's in the slice area (SM.SLICE_AREA + SM.SLICE_TABLE_BYTES slot)
            p.lsh(9, 8, -16)
            p.iconst(12, 1)
            p.iop(9, 9, "AND", 12)

            def area():
                p.ld(4, C["samp"])
                p.lsh(5, 4, 9)
                p.lsh(4, 4, 8)
                p.ipass(12, 5)
                p.iop(4, 12, "+", 4)          # slot x 768
                p.iconst(12, L.pool + SM.SLICE_AREA)
                p.iop(9, 12, "+", 4)
            p.ifz(9, "NE", area)
            # v0.44: a BOUNCE take (steps in C['x']) has no slices; its steps go in 'sla',
            # tagged negative (as the slice area's address is: a take is told by having no slices), for tempo(): STRETCH fits the take to
            # them. (slice_bounds reads 'sla' only with slices, which a take never has)
            p.ld(13, C["x"])
            p.ifz(13, "NE", lambda: (p.iconst(12, -0x80000000), p.iop(9, 13, "OR", 12), p.iconst(12, 0), vs(p, "nsl", 12)))
            vs(p, "sla", 9)
            p.iconst(12, 0xFF)
            p.iop(10, 8, "AND", 12)
            p.lsh(8, 8, -16)                 # 0.62-t23: a slot saved from FLEX (its entry's byte 14, bits 1 and 2): 2, 4 in fmt (its readers ask only
            p.iconst(12, 6)                  # whether it is 0: float32, which a take never is), for render()
            p.iop(8, 8, "AND", 12)
            p.ifz(10, "NE", lambda: p.iop(10, 10, "OR", 8))
            vs(p, "fmt", 10)
            region(p, L)
        def inrange():
            p.ld(4, C["samp"])
            p.ifz(4, "GE", have)             # and not OFF (-1)
        p._branch(lambda: s32(p.r[4]) < s32(p.r[0]), "LT", inrange, None)
    p.e("COMP(R0, R12);")
    p._branch(lambda: p.r[0] == p.r[12], "EQ", found, None)


def entry_check(p: Prog, L: Layout) -> None:
    """v0.33 (the freeze and silence reports): a slot's entry is trusted only if its frames lie
    inside the pool: base at least DATA_OFFSET in, 1 .. POOL_BYTES/4 frames, int16 or float32,
    and its end within POOL_BYTES. Anything else (an entry half-written by the link, a stale
    one, garbage) plays as an empty slot (base 0, frames 0) instead of reading DDR at an
    arbitrary address -- which on the unit can return NaN (one NaN in a feedback state, the
    send FX, silences everything until a restart) or worse. R5 base, R6 frames, R8 the format
    word (all three cleared when it is not trusted); clobbers R9..R13."""
    p.iconst(13, 0)                           # bad
    bad = lambda: p.iconst(13, 1)             # noqa: E731
    p.iconst(12, L.pool)
    p.iop(10, 5, "-", 12)                     # base's offset into the pool (signed: below it < 0)
    p.iconst(12, SM.DATA_OFFSET)
    p.if_(10, "LT", 12, bad, kind="i")
    p.iconst(12, SM.POOL_BYTES)
    p.if_(10, "GE", 12, bad, kind="i")
    p.ifz(6, "LE", bad)
    p.iconst(12, SM.POOL_BYTES // 4)
    p.if_(6, "GT", 12, bad, kind="i")
    p.lsh(11, 6, 1)                           # int16: 2 bytes a frame
    p.iconst(12, 0xFF)
    p.iop(9, 8, "AND", 12)
    p.ifz(9, "EQ", lambda: p.lsh(11, 11, 1))  # float32: 4
    p.iconst(12, 1)
    p.if_(9, "GT", 12, bad, kind="i")
    p.iop(11, 10, "+", 11)                    # its end's offset
    p.iconst(12, SM.POOL_BYTES)
    p.if_(11, "GT", 12, bad, kind="i")
    # (the format word too: its slice count and area bit are as untrusted as the rest, and a
    # SLICE track would read its slice table from base + ... = near 0; the independent review)
    p.ifz(13, "NE", lambda: (p.iconst(5, 0), p.iconst(6, 0), p.iconst(8, 0)))


# RIFT: what the guard expects a SMEAR slot's glue to cost (smear_glue and, at a note, smear_latch):
# a few times its instruction count, far under a voice's FLOOR. To be measured in the runner (rprof)
SMEAR_GLUE = 6_000

MIN_REGION = 32                                # v0.22: the shortest ONESHOT region, frames


POS_TOP = 120 << 8                       # v0.48: STRT, LEN, LOOP as the DT2's: 0.00..120.00, 1/256 a step


def ctl_pos(p: Prog, d: int, rec: int, k146: int) -> None:
    """v0.48 (a tester, the owner: the DT2's resolution): Rd = the position control on REC as its
    whole 16-bit word, 0..POS_TOP (120.00 in 1/256), for STRT, LEN and LOOP only: the DT2's own
    records for them are fine-resolution (records 0x401eb844.. in its 1.17 OS: range 0x7800,
    the fine flag set), and the ColdFire gives ours the same (fmt.c smp_fine), so a step under
    a whole number reaches playback. v0.15..v0.47 read them through ctl() (the word >> 8: 121
    places across a sample). A word over POS_TOP (an older project's LEN at 127) is 120.00.
    Clobbers R0, R1, R12, I1."""
    slot, lo, top = SM.RECORDS[rec]
    assert lo == 0, rec
    PP.half(p, d, PM.frame_offset(slot), k146)
    p.iconst(12, 0)
    p.iop(d, d, "MAX", 12)
    p.iconst(12, POS_TOP)
    p.iop(d, d, "MIN", 12)


def oneshot_bounds(p: Prog, L: Layout) -> None:
    """lo, hi and loop from STRT, LEN and LOOP (R10: the track's frame slot base, F13: the
    sample's frames). Clobbers R4..R7, R12, R14, R15, I1."""
    ctl_pos(p, 4, SM.STRT_REC, 10)       # v0.48: 0..120.00 in 1/256 (was 0..120 whole)
    tofloat(p, 14, 4, 1.0 / POS_TOP)
    p.fop(14, 14, "*", 13)               # lo = STRT frames
    ctl_pos(p, 4, SM.LEN_REC, 10)        # v0.48: 0..120.00 (was 0..127 whole, as WDTH's record)
    tofloat(p, 15, 4, 1.0 / POS_TOP)
    p.fop(15, 15, "*", 13)
    # v0.22: never an empty region (an empty one ended the note, and a held note stayed
    # silent when the knob came back): at least MIN_REGION frames, or a 508th of the
    # sample (LEN 0: a quarter of LEN 1's), so LEN at its lowest loops a short stretch as
    # fast as it goes (the owner's "markers touching"); STRT at its end keeps that much
    p.fconst(12, 1.0 / 508.0)
    p.fop(12, 12, "*", 13)
    p.fconst(7, float(MIN_REGION))
    p.fop(12, 12, "MAX", 7)
    p.fop(12, 12, "MIN", 13)              # a sample shorter than that: all of it
    p.fop(15, 15, "MAX", 12)
    p.fop(7, 13, "-", 12)
    p.fop(14, 14, "MIN", 7)              # lo <= frames - that
    p.fop(15, 15, "+", 14)               # hi = lo + LEN frames
    p.trunc(4, 14)
    p.trunc(5, 15)
    v(p, 6, "frames")
    p.iop(5, 5, "MIN", 6)
    vs(p, "lo", 4)
    vs(p, "hi", 5)
    ctl_pos(p, 7, SM.LOOP_REC, 10)       # v0.48: 0..120.00: the loop point, in the whole sample
    tofloat(p, 7, 7, 1.0 / POS_TOP)
    p.fop(7, 7, "*", 13)
    p.trunc(6, 7)
    v(p, 4, "lo")
    v(p, 5, "hi")
    p.iop(6, 6, "MAX", 4)                # kept inside lo .. hi - 1
    p.iconst(12, -1)
    p.iop(12, 12, "+", 5)
    p.iop(6, 6, "MIN", 12)
    vs(p, "loop", 6)
    v(p, 0, "mach")                       # v0.18: STRETCH has no LOOP: it loops at STRT (the DT2's)
    p.iconst(12, SM.TYPE_OF["STRETCH"])
    p.if_(0, "EQ", 12, lambda: (v(p, 4, "lo"), vs(p, "loop", 4)), kind="i")


SLICE_WORDS = 3                                # a slice: start, end, loop (frames), after the frames


def slice_number(p: Prog, r: int) -> None:
    """R(r), SLCE's record 0..127 -> 0 NOTE, 1..64 the slice: 127, the knob's end, is 64 (pages.py: smp_slice_number). Clobbers R12"""
    p.iconst(12, 127)
    p.if_(r, "GE", 12, lambda: p.iconst(r, 128), kind="i")
    p.lsh(r, r, -1)


def slice_bounds(p: Prog, L: Layout) -> None:
    """v0.19, SLICE (the DT2's, its type 5 handler): lo, hi, loop from the sample's own slice
    table (V['nsl'] slices of start, end, loop in frames, after its frames, on a word:
    dn2samples.py writes it). SLCE (0..127 -> 0..63): 0 NOTE, the note picks the slice
    from C1 up, wrapping after the last, and the sample keeps its pitch; else slice SLCE,
    past the last held at it. LEN (0..127 -> 1..64) slices play on from it. No slices: the
    region is the whole sample (v0.23; v0.19..v0.22: empty, nothing played). Clobbers
    R0-R15, I1."""
    C = L.C
    p.iconst(4, 0)
    vs(p, "lo", 4)
    vs(p, "loop", 4)
    v(p, 5, "frames")
    vs(p, "hi", 5)
    v(p, 6, "nsl")

    def some():
        ctl(p, 4, SM.SLICE_REC, 10)           # 0..127 -> 0..64
        slice_number(p, 4)
        v(p, 6, "nsl")

        def by_note():                         # (note - 24) mod nsl: from C1, as the DT2 (v0.33; C0 before)
            p.iconst(0, 1)
            vs(p, "fixed", 0)
            p.ld(5, C["note"])
            p.trunc(4, 5)
            p.iconst(12, -SM.SLICE_NOTE_BASE)
            p.iop(4, 12, "+", 4)
            tofloat(p, 2, 4)
            tofloat(p, 3, 6)
            PM._recip_inline(p, 5, 3, 13)
            p.fop(2, 2, "*", 5)
            p.trunc(7, 2)                      # toward 0; then one step either way
            tofloat(p, 2, 7)
            p.fop(2, 2, "*", 3)
            p.trunc(7, 2)                      # q nsl
            p.ipass(12, 4)
            p.iop(4, 12, "-", 7)
            v(p, 6, "nsl")
            p.iconst(12, 0)
            p.if_(4, "LT", 12, lambda: (p.ipass(12, 4), p.iop(4, 12, "+", 6)), kind="i")
            p.if_(4, "GE", 6, lambda: (p.ipass(12, 4), p.iop(4, 12, "-", 6)), kind="i")
            p.if_(4, "LT", 12, lambda: (p.ipass(12, 4), p.iop(4, 12, "+", 6)), kind="i")

        def by_knob():                         # min(s, nsl) - 1
            p.iop(4, 4, "MIN", 6)
            p.iconst(12, -1)
            p.iop(4, 12, "+", 4)
        p.ifz(4, "EQ", by_note, by_knob)
        p.st(C["a"], 4)                        # k
        p.ld(9, C["t"])
        PP.t146(p, 10, 9)
        ctl(p, 5, SM.SLEN_REC, 10)             # 0..127 -> 1..64 slices
        p.lsh(5, 5, -1)
        p.ld(4, C["a"])
        p.ipass(12, 4)
        p.iop(5, 12, "+", 5)                   # k + len - 1
        v(p, 6, "nsl")
        p.iconst(12, -1)
        p.iop(12, 12, "+", 6)
        p.iop(5, 5, "MIN", 12)
        p.st(C["b"], 5)                        # the last slice
        # the table: after the frames (2 or 4 bytes each), on a word
        v(p, 6, "frames")
        v(p, 8, "fmt")
        p.lsh(7, 6, 2)
        p.ifz(8, "NE", lambda: p.lsh(7, 6, 1))
        p.iconst(12, 3)
        p.iop(7, 12, "+", 7)
        p.iconst(12, -4)
        p.iop(7, 7, "AND", 12)
        v(p, 9, "base")
        p.iop(7, 9, "+", 7)
        v(p, 9, "sla")                         # v0.23: or the slice area's
        p.ifz(9, "NE", lambda: p.ipass(7, 9))
        p.st(C["c"], 7)                        # the table's address
        # slice k's start and loop, the last's end: k 12 bytes in = (k << 3) + (k << 2)
        def entry(word, kname):
            p.ld(4, C[kname])
            p.lsh(5, 4, 3)
            p.lsh(4, 4, 2)
            p.ipass(12, 5)
            p.iop(4, 12, "+", 4)
            p.ld(5, C["c"])
            p.ipass(12, 5)
            p.iop(4, 12, "+", 4)
            p.seti(1, 4)
            p.ldi(0, word, 1)
        entry(0, "a")
        p.iconst(12, 0)
        p.iop(0, 0, "MAX", 12)
        v(p, 6, "frames")
        p.iop(0, 0, "MIN", 6)
        vs(p, "lo", 0)
        entry(1, "b")
        v(p, 6, "frames")
        p.iop(0, 0, "MIN", 6)
        vs(p, "hi", 0)
        entry(2, "a")
        v(p, 4, "lo")
        v(p, 5, "hi")
        p.iop(0, 0, "MAX", 4)
        p.iconst(12, -1)
        p.iop(12, 12, "+", 5)
        p.iop(0, 0, "MIN", 12)
        vs(p, "loop", 0)
    p.ifz(6, "GT", some)


def live(p: Prog, L: Layout) -> None:
    """v0.15: ONESHOT, STRETCH and REPITCH follow STRT, LEN, LOOP and PLAY while the note
    sounds, as the DT2's do (GRID's slice and WERP's segments are taken at the note). The
    position stays where it is unless the region moved past it: then it is put at the
    region's start (forward) or end (backward); a region with nothing in it ends the note."""
    C = L.C
    v(p, 0, "mach")
    p.iconst(12, SM.TYPE_OF["GRID"])
    p.e("COMP(R0, R12);")

    def follow():
        p.ld(9, C["t"])
        PP.t146(p, 10, 9)
        v(p, 6, "frames")
        tofloat(p, 13, 6)
        oneshot_bounds(p, L)
        p.ld(9, C["t"])
        PP.t146(p, 10, 9)
        ctl(p, 4, SM.PLAY_REC, 10)
        p.lsh(4, 4, -5)
        vs(p, "mode", 4)
        v(p, 4, "lo")
        vs(p, "low", 4)
        v(p, 0, "mode")
        p.iconst(12, 1)
        p.if_(0, "EQ", 12, lambda: (v(p, 4, "loop"), vs(p, "low", 4)), kind="i")
        v(p, 4, "lo")
        v(p, 5, "hi")
        p.e("COMP(R4, R5);")

        # v0.49 (a tester, the owner: "the start indicator should move with the start knob, but
        # the sample playhead ... should accurately show where the playhead is"): the position
        # is never moved here. A note keeps reading where it is; the new STRT/LEN/LOOP take
        # effect at the next trig or the next loop pass (the wrap reads them), and a region
        # whose end has passed the position ends or wraps it as it would anyway. Before, the
        # position jumped to the region's start when STRT moved past it. (Safe: the position
        # is inside the slot, 0..frames, from the note's start, and the region never leaves it.)
        def empty():
            p.iconst(0, 0)
            vs(p, "on", 0)
        p._branch(lambda: s32(p.r[4]) - s32(p.r[5]) >= 0, "GE", empty, None)

    def not_grid():
        p.iconst(12, SM.TYPE_OF["WERP"])
        p.e("COMP(R0, R12);")

        def not_werp():                      # v0.19: SLICE takes its slices at the note too
            p.iconst(12, SM.TYPE_OF["SLICE"])
            p.e("COMP(R0, R12);")
            p._branch(lambda: p.r[0] != p.r[12], "NE", follow, None)
        p._branch(lambda: p.r[0] != p.r[12], "NE", not_werp, None)
    p._branch(lambda: p.r[0] != p.r[12], "NE", not_grid, None)


def region(p: Prog, L: Layout) -> None:
    """lo, hi (exclusive), loop and the start position for the latched machine, then on."""
    C = L.C
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    v(p, 6, "frames")
    tofloat(p, 13, 6)                        # F13 = frames
    p.ld(0, C["type"])
    p.iconst(12, SM.TYPE_OF["GRID"])
    p.e("COMP(R0, R12);")

    def grid():
        ctl(p, 4, SM.GRID_REC, 10)           # 0..120 -> 0..4
        # g = min(v // 24, 4) by repeated compare: (v >= 24) + (v >= 48) + ...
        p.iconst(5, 0)
        for k in (24, 48, 72, 96):
            p.iconst(12, k)
            p.if_(4, "GE", 12, lambda: (p.iconst(12, 1), p.iop(5, 12, "+", 5)), kind="i")
        p.iconst(6, 4)
        PP._shift_by(p, 6, 5)                # n = 4 << g
        p.iconst(12, -2)
        p.iop(7, 12, "-", 5)                 # -(2 + g)
        p.ipass(8, 7)                        # (kept: a shift right by log2 n)
        p.ld(9, C["t"])
        PP.t146(p, 10, 9)
        ctl(p, 4, SM.SLICE_REC, 10)          # 0..127 -> 0 NOTE, 1..64 the slice (v0.18, the DT2's SLCE)
        slice_number(p, 4)
        p.iconst(0, 0)
        vs(p, "fixed", 0)

        def by_note():                       # NOTE: (note - 24) mod n picks it (from C1, as the DT2; v0.33), the pitch stays
            p.iconst(0, 1)
            vs(p, "fixed", 0)
            p.ld(5, C["note"])
            p.trunc(4, 5)
            p.iconst(12, -SM.SLICE_NOTE_BASE)
            p.iop(4, 12, "+", 4)
            p.iconst(12, -1)
            p.iop(12, 12, "+", 6)            # n - 1 (n is a power of two)
            p.iop(4, 4, "AND", 12)

        def by_knob():                       # min(n, s) - 1
            p.iop(4, 4, "MIN", 6)
            p.iconst(12, -1)
            p.iop(4, 12, "+", 4)
        p.ifz(4, "EQ", by_note, by_knob)
        p.st(C["a"], 4)
        ctl(p, 5, SM.SLEN_REC, 10)           # 0..127 -> slices 1..64
        p.lsh(5, 5, -1)
        # the bounds are floor(cell x frames / n) in integers: a cell ends on the frame the next begins at (float32 products could miss
        # it by one on a long sample; DN2 mk2 v1.13). (cell <= 64, frames < 2^25: the product fits 32 bits unsigned)
        p.iconst(12, 1)
        p.iop(5, 12, "+", 5)
        p.ld(4, C["a"])
        p.ipass(12, 4)
        p.iop(5, 12, "+", 5)
        p.iop(5, 5, "MIN", 6)                # the cell after the last, at most n
        v(p, 6, "frames")
        for r_ in (4, 5):
            p.mul_ssi(r_, r_, 6)
            p.e(f"R{r_} = LSHIFT R{r_} BY R8;")
            if p.run:
                p.setR(r_, (p.r[r_] & 0xFFFFFFFF) >> (256 - (p.r[8] & 0xFF)))
        vs(p, "lo", 4)
        vs(p, "loop", 4)
        v(p, 6, "frames")
        p.iop(5, 5, "MIN", 6)
        vs(p, "hi", 5)

    def oneshot():
        oneshot_bounds(p, L)

    def slice_():                             # v0.19: the sample's own slices
        slice_bounds(p, L)

    def whole():                              # WERP: the whole sample, segment by segment
        p.iconst(4, 0)
        vs(p, "lo", 4)
        vs(p, "loop", 4)
        v(p, 5, "frames")
        vs(p, "hi", 5)

    def not_grid():
        p.ld(0, C["type"])
        p.iconst(12, SM.TYPE_OF["WERP"])
        p.e("COMP(R0, R12);")
        def not_werp():
            p.ld(0, C["type"])
            p.iconst(12, SM.TYPE_OF["SLICE"])
            p.e("COMP(R0, R12);")
            p._branch(lambda: p.r[0] == p.r[12], "EQ", slice_, oneshot)
        p._branch(lambda: p.r[0] == p.r[12], "EQ", whole, not_werp)
    p._branch(lambda: p.r[0] == p.r[12], "EQ", grid, not_grid)
    # an empty region plays nothing
    v(p, 4, "lo")
    v(p, 5, "hi")
    p.e("COMP(R4, R5);")

    def go():
        v(p, 0, "mode")
        p.iconst(12, 2)
        p.e("COMP(R0, R12);")

        def fwd():
            v(p, 4, "lo")
            vs(p, "pos", 4)

        def rev():
            v(p, 5, "hi")
            p.iconst(12, -1)
            p.iop(5, 12, "+", 5)
            vs(p, "pos", 5)
        p._branch(lambda: s32(p.r[0]) - s32(p.r[12]) >= 0, "GE", fwd, rev)
        # the backward floor: LOOP in REVERSE LOOP (it loops between LEN's end and LOOP),
        # the region's start otherwise
        v(p, 4, "lo")
        vs(p, "low", 4)
        v(p, 0, "mode")
        p.iconst(12, 1)
        p.e("COMP(R0, R12);")
        p._branch(lambda: p.r[0] == p.r[12], "EQ", lambda: (v(p, 4, "loop"), vs(p, "low", 4)), None)
        p.fconst(0, 0.0)
        vs(p, "frac", 0)
        # the time machines start here (v0.18): STRETCH's grain counter at 0, its new head
        # silent and its second head whole (the DT2 fades a note in from the second head);
        # WERP before its first segment, which the note's block starts (`werp_next`)
        p.fconst(0, 0.0)
        vs(p, "gp0", 0)
        p.fconst(0, 1.0)
        vs(p, "gp1", 0)
        p.iconst(0, 0)
        vs(p, "ph0", 0)
        vs(p, "wacc", 0)
        p.iconst(0, -1)
        vs(p, "seg", 0)
        p.iconst(0, 1)
        vs(p, "on", 0)
        p.ld(0, C["type"])
        p.iconst(12, SM.TYPE_OF["WERP"])
        p.if_(0, "EQ", 12, lambda: (p.iconst(0, 1), vs(p, "walive", 0), p.st(C["segnext"], 0),
                                    p.iconst(0, 0), vs(p, "on", 0)), kind="i")
        # the first block fades in -- but for ONESHOT from STRT 0, whose attack stays (the
        # DT2's ColdFire sends the declick flag, frame +0x73c, 0 only then)
        p.fconst(0, 0.0)
        vs(p, "fig", 0)
        p.iconst(0, 1)
        vs(p, "fin", 0)
        p.ld(0, C["type"])
        p.iconst(12, SM.TYPE_OF["ONESHOT"])

        def oneshot():
            p.ld(9, C["t"])
            PP.t146(p, 10, 9)
            ctl_pos(p, 4, SM.STRT_REC, 10)   # v0.48: 0 only at 0.00 (a fraction is a start past 0)
            p.ifz(4, "EQ", lambda: (p.iconst(0, 0), vs(p, "fin", 0)))
        p.if_(0, "EQ", 12, oneshot, kind="i")
    p._branch(lambda: s32(p.r[4]) - s32(p.r[5]) < 0, "LT", go, None)


def fetch(p: Prog, d: int, k: int) -> None:
    """Fd = the latched sample's frame Rk (R10 = its base): a float32, or (fmt 1) an
    int16 / 32768, read as the half of its 32-bit word. Clobbers R8, R12, R13, I1."""
    v(p, 8, "fmt")

    def f32():
        p.lsh(12, k, 2)
        p.ipass(13, 10)
        p.iop(12, 13, "+", 12)
        p.seti(1, 12)
        p.ldi(d, 0, 1)

    def i16():
        p.lsh(12, k, 1)
        p.ipass(13, 10)
        p.iop(13, 13, "+", 12)           # the frame's byte address
        p.iconst(12, -4)
        p.iop(12, 13, "AND", 12)
        p.seti(1, 12)
        p.ldi(d, 0, 1)                   # its 32-bit word
        p.iconst(12, 2)
        p.iop(13, 13, "AND", 12)
        p.ifz(13, "EQ", lambda: p.lsh(d, d, 16))    # the low half to the top
        p.iconst(12, 0xFFFF0000 - (1 << 32))
        p.iop(d, d, "AND", 12)           # the half alone, on top: a signed 32-bit value
        p.iconst(12, -31)
        p.float_(d, d, 12)               # / 2^31 = the int16 / 32768 (no ASHIFT: the runner lacks it)
    p.ifz(8, "NE", i16, f32)


def window(p: Prog, L: Layout) -> None:
    """C['b'], C['c']: the interpolator's tap window, [loop, hi) in the loop modes and
    [lo, hi) otherwise (the DT2's circular buffer over [w64, w68)). Clobbers R0, R4, R12."""
    C = L.C
    v(p, 4, "lo")
    v(p, 0, "mode")
    p.iconst(12, 1)
    p.if_(0, "EQ", 12, lambda: v(p, 4, "loop"), kind="i")
    p.iconst(12, 2)
    p.if_(0, "EQ", 12, lambda: v(p, 4, "loop"), kind="i")
    p.st(C["b"], 4)
    v(p, 4, "hi")
    p.st(C["c"], 4)


def tick(p: Prog, L: Layout, word: str) -> None:
    """One 96 kHz sample of the DT2's reader into C[word]: the six taps from pos (forward:
    s[pos..pos+5]; backward: s[pos-5..pos]) wrapping inside the window, against the
    coefficient row floor(frac 256). One copy of the code (a leaf subroutine).
    Clobbers R0-R3, R5-R15, I1, I3, I12."""
    p.call("tick", lambda: _tick(p, L))
    p.st(L.C[word], 7)


def _tick(p: Prog, L: Layout) -> None:
    C = L.C
    v(p, 2, "frac")
    p.fconst(12, 256.0)
    p.fop(2, 2, "*", 12)
    p.trunc(3, 2)
    p.iconst(12, POLY_ROWS - 1)
    p.iop(3, 3, "MIN", 12)
    p.iconst(12, 0)
    p.iop(3, 3, "MAX", 12)
    p.lsh(5, 3, 4)
    p.lsh(3, 3, 3)
    p.ipass(12, 5)
    p.iop(3, 12, "+", 3)                     # row * 24 bytes
    p.iconst(12, L.T["poly"])
    p.iop(3, 12, "+", 3)
    p.seti(3, 3)
    p.fconst(7, 0.0)
    v(p, 9, "pos")
    v(p, 10, "base")
    p.ld(14, C["b"])
    p.ld(15, C["c"])
    p.ipass(12, 15)
    p.iop(6, 12, "-", 14)                    # the window's length
    v(p, 0, "mode")
    p.iconst(12, 2)

    def fwd():
        for k in range(POLY_TAPS):
            fetch(p, 0, 9)
            p.ldi(1, k, 3)
            p.fop(0, 0, "*", 1)
            p.fop(7, 7, "+", 0)
            if k < POLY_TAPS - 1:
                p.iconst(12, 1)
                p.iop(9, 12, "+", 9)
                p.if_(9, "GE", 15, lambda: p.iop(9, 9, "-", 6), kind="i")

    def rev():
        for k in range(POLY_TAPS):
            fetch(p, 0, 9)
            p.ldi(1, POLY_TAPS - 1 - k, 3)
            p.fop(0, 0, "*", 1)
            p.fop(7, 7, "+", 0)
            if k < POLY_TAPS - 1:
                p.iconst(12, -1)
                p.iop(9, 12, "+", 9)
                p.if_(9, "LT", 14, lambda: (p.ipass(12, 9), p.iop(9, 12, "+", 6)), kind="i")
    def slow():                              # the taps wrap at the window's edge
        v(p, 0, "mode")
        p.iconst(12, 2)
        p.if_(0, "GE", 12, fwd, rev, kind="i")

    # v0.18: where the six taps lie inside the window, s[st .. st + 5] (st = pos forward,
    # pos - 5 backward: both are the row against six frames in order) are read in a row
    p.iconst(11, 0)
    p.if_(0, "LT", 12, lambda: p.iconst(11, -(POLY_TAPS - 1)), kind="i")
    p.iop(11, 11, "+", 9)                    # st
    p.iconst(13, 0)                          # inside: st >= lo and st + 5 < hi
    p.if_(11, "LT", 14, lambda: p.iconst(13, 1), kind="i")
    p.iconst(12, POLY_TAPS - 1)
    p.iop(12, 12, "+", 11)
    p.if_(12, "GE", 15, lambda: p.iconst(13, 1), kind="i")

    def fast():
        v(p, 8, "fmt")

        def f32():
            p.lsh(12, 11, 2)
            p.iop(12, 10, "+", 12)
            p.seti(1, 12)
            for k in range(POLY_TAPS):
                p.ldpost(5, 1)
                p.ldi(6, k, 3)
                p.fop(5, 5, "*", 6)
                p.fop(7, 7, "+", 5)

        def i16():
            p.lsh(12, 11, 1)
            p.iop(12, 10, "+", 12)           # s[st]'s byte address
            p.iconst(13, 2)
            p.iop(13, 12, "AND", 13)         # 2: it is a word's upper half
            p.iconst(14, -4)
            p.iop(12, 12, "AND", 14)
            p.seti(1, 12)
            for r in range(3):
                p.ldpost(r, 1)               # three words: six frames from the aligned one (RIFT v0.40: a fourth
                                             # only when s[st] is a word's upper half: the packed reader's saving)
            p.iconst(8, -31)
            p.iconst(14, 0xFFFF0000 - (1 << 32))

            def taps(halves):
                for k, (w, upper) in enumerate(halves):
                    if upper:
                        p.iop(5, w, "AND", 14)
                    else:
                        p.lsh(5, w, 16)
                    p.float_(5, 5, 8)        # the frame / 32768
                    p.ldi(6, k, 3)
                    p.fop(5, 5, "*", 6)
                    p.fop(7, 7, "+", 5)
            even = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)]
            odd = [(0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0)]
            p.ifz(13, "EQ", lambda: taps(even), lambda: (p.ldpost(3, 1), taps(odd)))
        p.ifz(8, "NE", i16, f32)
    p.ifz(13, "EQ", fast, slow)
    # the DT2's MAC keeps the sum's whole 16-bit steps, toward -inf: floor(32768 y) / 32768
    p.fconst(12, 32768.0)
    p.fop(7, 7, "*", 12)
    p.trunc(0, 7)
    p.iconst(12, 0)
    p.float_(1, 0, 12)
    p.if_(7, "LT", 1, lambda: (p.iconst(12, -1), p.iop(0, 12, "+", 0)))
    p.iconst(12, -15)
    p.float_(7, 0, 12)


def decimate(p: Prog, L: Layout, ye: str, yo: str, d: int) -> None:
    """(one copy: a leaf subroutine, F0 its output) -- see _decimate"""
    p.call(f"decim_{ye}_{yo}", lambda: _decimate(p, L, ye, yo, 0))
    if d != 0:
        p.fpass(d, 0)


def _decimate(p: Prog, L: Layout, ye: str, yo: str, d: int) -> None:
    """Fd = the DT2's 2:1 decimator's next output from the 96 kHz pair C[ye], C[yo]: half
    the sum of a fourth-order all-pass of the even samples and the odd ones four outputs
    late (its 0xb80000), in its order of operations. The voice's twelve words at I5: the
    even inputs e1..e4, the all-pass's outputs h1..h4, the odd ring r0..r3.
    Clobbers R0-R3, R5-R7, R12, I0."""
    C = L.C
    p.iconst(12, L.T["decim"])
    p.seti(0, 12)                            # c0..c3 at DM(k, I0)
    p.ld(0, C[ye])
    p.ldi(1, 3, 0)
    p.fop(2, 0, "*", 1)                      # xe c3
    for e, k, first in ((0, 2, True), (1, 1, False), (2, 0, False)):
        p.ldi(5, e, 5)                       # e1, e2, e3
        p.ldi(1, k, 0)
        p.fop(5, 5, "*", 1)
        if first:
            p.fop(2, 2, "+", 5)
        else:
            p.fop(2, 5, "+", 2)
    p.ldi(5, 3, 5)                           # + e4
    p.fop(2, 5, "+", 2)
    for h, k in ((4, 0), (5, 1), (6, 2), (7, 3)):
        p.ldi(5, h, 5)                       # - h1 c0 .. - h4 c3
        p.ldi(1, k, 0)
        p.fop(5, 5, "*", 1)
        p.fop(2, 2, "-", 5)
    p.ldi(6, 11, 5)                          # the odd sample four outputs back
    for a, b in ((3, 2), (2, 1), (1, 0), (7, 6), (6, 5), (5, 4), (11, 10), (10, 9), (9, 8)):
        p.ldi(5, b, 5)
        p.sti(a, 5, 5)
    p.sti(0, 5, 0)                           # e1 = xe
    p.sti(4, 5, 2)                           # h1 = the all-pass's output
    p.ld(7, C[yo])
    p.sti(8, 5, 7)                           # r0 = xo
    p.fop(2, 2, "+", 6)
    p.fconst(12, 0.5)
    p.fop(d, 2, "*", 12)


def dec_reset(p: Prog, L: Layout) -> None:
    """the voice's decimator cleared (the DT2 resets it at each note). Clobbers R0, R5,
    R6, R12, I5."""
    dec_at(p, L)
    p.iconst(0, 0)
    for k in range(DEC_WORDS):
        p.sti(k, 5, 0)


def dec_at(p: Prog, L: Layout) -> None:
    """I5 = this voice's decimator words: dec + t (32 + 16). Clobbers R5, R6, R9, R12."""
    p.ld(9, L.C["t"])
    p.lsh(5, 9, 5)
    p.lsh(6, 9, 4)
    p.ipass(12, 5)
    p.iop(5, 12, "+", 6)
    p.iconst(12, L.dec)
    p.iop(5, 12, "+", 5)
    p.seti(5, 5)


# 2026-12-29 (the owner's goal, 8 RIFT machines beside 8 sample machines): the reader a block at a time. A ringing ONESHOT took 8,300 instructions and
# 224 DDR reads a block (six taps each from DDR for each of 64 points, and a leaf's setup every time). Here the block's frames are read from DDR
# once, as floats, into L1; then the 64 points; then the decimator over lines with their history before them (no shifting). The same operations in
# the same order: the same samples, bit for bit. Only for a block that plays forward inside its window, that no note or end fades and that adds to
# nothing: any other goes through `sample` below, as before. False: always `sample`
READ_BLOCK = True
# ... and the block a note starts on, a retrigger's two and an end's fade too: rendered into a line, then the ramps and the sum over it
# (ramped_out), in `sample`'s order. False: those go sample by sample
READ_RAMPS = True
READ_FRAMES = 136                         # the frames a block may span: 64 points at up to 2 frames each (TUNE up two octaves at 48 kHz)
READ_WORDS = READ_FRAMES + 2 + 2 * 36 + 36 + 32     # frames (and a pair's spare half), the points with 4 pairs before them, the all-pass's outputs with 4, a line for the ramps


FAST_L = ("L0", "L3")                     # the length registers of the pointers read_block post-modifies; their two words lie after READ_WORDS


def read_frames(p: Prog, L: Layout) -> None:
    """R11 of the latched sample's frames from R9 (inside it), as floats, into L1 at L.fast (READ_FRAMES + 2 words): R3 = where s[R9] lies.
    Clobbers R0, R1, R8, R10-R14, I1, I3."""
    v(p, 10, "base")
    v(p, 8, "fmt")
    p.iconst(3, L.fast)
    p.seti(3, 3)

    def f32():
        p.lsh(12, 9, 2)
        p.iop(12, 10, "+", 12)
        p.seti(1, 12)
        p.ipass(10, 11)
        p.ldpost(0, 1)
        p.loop_par(10, None, lambda: p.stpost(3, 0), one=12, tail=("ld", 0, 1))

    def i16():
        p.lsh(12, 9, 1)
        p.iop(12, 10, "+", 12)            # s[pos]'s byte address
        p.iconst(13, 2)
        p.iop(13, 12, "AND", 13)          # 2: a word's upper half, one float on
        p.lsh(13, 13, 1)
        p.iop(3, 13, "+", 3)
        p.iconst(14, -4)
        p.iop(12, 12, "AND", 14)
        p.seti(1, 12)
        p.iconst(12, 2)
        p.iop(11, 11, "+", 12)
        p.lsh(10, 11, -1)                 # words: the frames, and one for the half before
        p.iconst(8, -31)
        p.iconst(14, 0xFFFF0000 - (1 << 32))

        def two():
            p.ldpost(0, 1)
            p.lsh(1, 0, 16)
            p.float_(1, 1, 8)
            p.stpost(3, 1)
            p.iop(0, 0, "AND", 14)
            p.float_(0, 0, 8)
            p.stpost(3, 0)
        p.loop_par(10, None, two, one=12)
    p.ifz(8, "NE", i16, f32)


def ramped_out(p: Prog, L: Layout, line: int) -> None:
    """LINE's 32 samples into the slot's buffer: x V['fg'] (1 -> 0 when V['fade']), x V['fig'] (0 -> 1 when V['fin']), + the buffer when C['add']: faded,
    render's fade_in and out over a block. A ramp that is not on is 1 with a step of 0. Clobbers R0-R15, I1, I4."""
    buffer(p, L)
    p.iconst(0, line)
    p.seti(1, 0)
    p.fconst(14, 0.0)
    p.fconst(15, 1.0)
    p.fconst(13, 1.0 / 31.0)

    def ramp(gain: int, step: int, on: str, at: str):
        p.fpass(gain, 15)
        p.fpass(step, 14)
        v(p, 0, on)
        p.ifz(0, "NE", lambda: (v(p, gain, at), p.fpass(step, 13)))
    ramp(5, 7, "fade", "fg")
    ramp(6, 8, "fin", "fig")
    p.iconst(9, 0)
    p.ld(0, L.C["add"])
    p.ifz(0, "NE", lambda: p.iconst(9, -1))

    def one():
        p.ldpost(0, 1)
        p.fop(0, 0, "*", 5)
        p.fop(0, 0, "*", 6)
        p.ldi(1, 0, 4)
        p.iop(1, 1, "AND", 9)
        p.fop(0, 0, "+", 1)
        p.stpost(4, 0)
        p.fop(5, 5, "-", 7)
        p.fop(5, 5, "MAX", 14)
        p.fop(6, 6, "+", 8)
        p.fop(6, 6, "MIN", 15)
    p.loop_par(10, 32, one, one=11)
    vs(p, "fg", 5)
    v(p, 0, "fin")
    p.ifz(0, "NE", lambda: vs(p, "fig", 6))


def read_block(p: Prog, L: Layout, slow) -> None:
    """render's 32 output samples, C['tmp'] their gain, C['rate'] frames a point, I4 the slot's buffer: here if they can be, else SLOW()."""
    C = L.C
    X = L.fast + 4 * (READ_FRAMES + 2)
    H = X + 4 * 72
    # -- may it? R11 = the frames it will read; R13 stays 0 if so
    p.iconst(13, 0)
    v(p, 0, "on")
    p.ifz(0, "EQ", lambda: p.iconst(13, 1))
    p.iconst(14, 0)                           # R14: a ramp or a sum, over the block's line
    for w in ("fade", "fin"):
        v(p, 0, w)
        p.iop(14, 14, "OR", 0)
    p.ld(0, C["add"])
    p.iop(14, 14, "OR", 0)
    if not READ_RAMPS:
        p.iop(13, 13, "OR", 14)
    p.st(C["y"], 14)
    v(p, 0, "mode")
    p.iconst(12, 2)
    p.if_(0, "LT", 12, lambda: p.iconst(13, 1), kind="i")
    p.ld(0, C["rate"])
    p.fconst(12, 64.0)
    p.fop(0, 0, "*", 12)
    p.fconst(12, float(READ_FRAMES))
    p.fop(0, 0, "MIN", 12)                    # (a rate past any int is past the room too)
    p.trunc(11, 0)
    p.ifz(11, "LT", lambda: p.iconst(13, 1))   # (0.62-t21, REVIEW-v0.62-t20 C2: a rate under 0 never counts frames here)
    p.iconst(12, 8)
    p.iop(11, 11, "+", 12)
    p.iconst(12, READ_FRAMES)
    p.if_(11, "GT", 12, lambda: p.iconst(13, 1), kind="i")
    v(p, 9, "pos")
    p.ld(12, C["b"])
    p.if_(9, "LT", 12, lambda: p.iconst(13, 1), kind="i")
    p.iop(12, 11, "+", 9)
    p.ld(0, C["c"])
    p.if_(12, "GT", 0, lambda: p.iconst(13, 1), kind="i")

    def fast():
        read_frames(p, L)                     # R3 = where s[pos] lies in L1
        # -- the 64 points: _tick and advance
        p.iconst(0, X + 32)
        p.seti(0, 0)
        v(p, 14, "frac")
        p.ld(7, C["rate"])
        p.fconst(5, 256.0)
        p.fconst(6, 32768.0)
        p.iconst(9, L.T["poly"])
        p.iconst(15, 24)
        p.iconst(2, 0)
        p.ipass(13, 3)
        p.seti(1, 13)

        def point():
            p.fop(1, 14, "*", 5)
            p.trunc(1, 1)
            p.mul_ssi(1, 1, 15)               # the row: 24 bytes each
            p.iop(1, 9, "+", 1)
            p.seti(3, 1)
            p.ldpost(0, 1)
            p.ldpost(4, 3)
            p.par(("*", 8, 0, 4), ("ld", 0, 1))
            p.ldpost(4, 3)
            p.par(("*", 12, 0, 4), ("ld", 0, 1))
            for _ in range(3):
                p.ldpost(4, 3)
                p.par(("*", 12, 0, 4), ("+", 8, 8, 12), ("ld", 0, 1))
            p.ldpost(4, 3)
            p.par(("*", 12, 0, 4), ("+", 8, 8, 12))
            p.fop(8, 8, "+", 12)
            p.fop(8, 8, "*", 6)
            p.trunc(1, 8)
            p.float_(3, 1, 2)
            p.if_(8, "LT", 3, lambda: p.dec(1))
            p.iconst(3, -15)
            p.float_(1, 1, 3)
            p.stpost(0, 1)
            p.fop(14, 14, "+", 7)
            p.trunc(1, 14)
            p.float_(3, 1, 2)
            p.fop(14, 14, "-", 3)
            p.lsh(1, 1, 2)
            p.iop(13, 13, "+", 1)
            p.seti(1, 13)
        p.ipass(12, 13)
        p.st(C["x"], 12)                      # (where it began)
        p.loop_par(10, 64, point, one=11)
        vs(p, "frac", 14)
        p.ld(1, C["x"])
        p.iop(13, 13, "-", 1)
        p.lsh(13, 13, -2)
        v(p, 9, "pos")
        p.iop(9, 9, "+", 13)
        vs(p, "pos", 9)
        # -- the decimator: _decimate over lines. I5: its twelve words (dec_at), e1..e4, h1..h4, r0..r3, the newest first
        p.iconst(0, X)
        p.seti(1, 0)
        p.iconst(0, H)
        p.seti(3, 0)
        for k in range(4):
            p.ldi(0, 3 - k, 5)
            p.stpost(1, 0)
            p.ldi(0, 11 - k, 5)
            p.stpost(1, 0)
            p.ldi(0, 7 - k, 5)
            p.stpost(3, 0)                    # (I3 ends at the first output's place)
        p.iconst(0, X)
        p.seti(1, 0)
        p.iconst(12, L.T["decim"])
        p.seti(0, 12)
        for k in range(4):
            p.ldi(4 + k, k, 0)
        p.fconst(15, 0.5)
        if READ_RAMPS:
            p.ld(0, C["y"])
            p.ifz(0, "NE", lambda: (p.iconst(0, H + 4 * 36), p.seti(4, 0)))
        p.ld(9, C["tmp"])

        def one():
            p.ldi(0, 8, 1)                    # xe
            p.fop(8, 0, "*", 7)
            p.ldi(0, 6, 1)                    # e1
            p.fop(12, 0, "*", 6)
            p.ldi(0, 4, 1)                    # e2
            p.par(("*", 12, 0, 5), ("+", 8, 8, 12))
            p.ldi(0, 2, 1)                    # e3
            p.par(("*", 12, 0, 4), ("+", 8, 8, 12), ("ld", 14, 1))       # e4
            p.ldi(0, -1, 3)                   # h1
            p.par(("*", 12, 0, 4), ("+", 8, 8, 12), ("ld", 13, 1))       # the odd sample four outputs back
            p.ldi(1, -2, 3)
            p.fop(8, 8, "+", 14)
            p.ldi(2, -3, 3)
            p.par(("*", 12, 1, 5), ("-", 8, 8, 12))
            p.ldi(3, -4, 3)
            p.par(("*", 12, 2, 6), ("-", 8, 8, 12))
            p.par(("*", 12, 3, 7), ("-", 8, 8, 12))
            p.fop(8, 8, "-", 12)
            p.stpost(3, 8)
            p.fop(8, 8, "+", 13)
            p.fop(8, 8, "*", 15)
            p.fop(8, 8, "*", 9)
            p.stpost(4, 8)
        p.loop_par(10, 32, one, one=11)
        for k in range(4):                    # (I1 at the last four pairs, I3 past the last output)
            p.ldi(0, 6 - 2 * k, 1)
            p.sti(k, 5, 0)
            p.ldi(0, 7 - 2 * k, 1)
            p.sti(8 + k, 5, 0)
            p.ldi(0, -1 - k, 3)
            p.sti(4 + k, 5, 0)
        if READ_RAMPS:
            p.ld(0, C["y"])
            p.ifz(0, "NE", lambda: ramped_out(p, L, H + 4 * 36))
    p.ifz(13, "EQ", fast, slow)


def kept_level(p: Prog, L: Layout) -> None:
    """0.62-t23: a slot saved from a FLEX buffer (link.c KEEP_LEVEL; V['fmt'] bits 1, 2) plays as loud as the buffer does, sliced or not: C['tmp'], the
    level a renderer multiplies by, times it. Clobbers R0, R1, R9, R12"""
    C = L.C
    v(p, 9, "fmt")
    p.iconst(12, 6)
    p.iop(9, 9, "AND", 12)

    def kept():
        p.fconst(1, 10.0 ** (SM.FLEX_PLAY_DB / 20.0))
        p.iconst(12, 4)
        p.iop(9, 9, "AND", 12)
        p.ifz(9, "NE", lambda: p.fconst(1, 10.0 ** ((SM.FLEX_PLAY_DB + SM.MAIN_PLAY_DB) / 20.0)))
        p.ld(0, C["tmp"])
        p.fop(0, 0, "*", 1)
        p.st(C["tmp"], 0)
    p.ifz(9, "NE", kept)


def render(p: Prog, L: Layout) -> None:
    """ONESHOT, REPITCH and GRID (v0.18): the DT2's reader. Each output sample is two
    96 kHz samples of the six-tap interpolator (`tick`), stepping half the block's rate,
    through the 2:1 decimator; a voice that ends inside the next two blocks fades out
    over this one and ends (`end_fade`)."""
    C = L.C
    buffer(p, L)
    v(p, 0, "on")

    def setup():
        end_fade(p, L, 64)
        window(p, L)
        p.ld(0, C["rate"])
        p.fconst(12, 0.5)
        p.fop(0, 0, "*", 12)
        p.st(C["rate"], 0)                    # frames a 96 kHz sample
    p.ifz(0, "NE", setup)
    p.iconst(12, L.T["gain"])
    p.seti(0, 12)
    p.ldi(1, 0, 0)
    p.ld(0, C["lev"])
    p.fop(0, 0, "*", 1)
    p.st(C["tmp"], 0)                         # LEV with the make-up (C['lev'] stays: a retrigger renders twice)
    # RIFT v0.14: a FLEX take of MAIN or IN (sla negative: a take; MAIN_MARK in its steps) plays
    # MAIN_PLAY_DB louder: it was recorded as it is, never boosted into the clamp
    v(p, 9, "sla")

    def take():
        p.iconst(12, SM.MAIN_MARK)
        p.iop(9, 9, "AND", 12)
        p.fconst(12, 10.0 ** (SM.FLEX_PLAY_DB / 20.0))       # 0.62-t22: every take; a marked one MAIN_PLAY_DB more
        p.ifz(9, "NE", lambda: p.fconst(12, 10.0 ** ((SM.FLEX_PLAY_DB + SM.MAIN_PLAY_DB) / 20.0)))
        p.ld(0, C["tmp"])
        p.fop(0, 0, "*", 12)
        p.st(C["tmp"], 0)
    # (0.62-t22: and no slices: a slot sliced on the instrument has its table's address in sla, DDR, negative too)
    v(p, 10, "nsl")
    p.ifz(10, "EQ", lambda: p.ifz(9, "LT", take))
    kept_level(p, L)
    dec_at(p, L)

    def sample():
        for word in ("x", "y"):
            v(p, 0, "on")

            def play(word=word):
                tick(p, L, word)
                advance(p, L)

            p.ifz(0, "NE", play, lambda word=word: (p.fconst(0, 0.0), p.st(C[word], 0)))
        decimate(p, L, "x", "y", 0)
        p.ld(3, C["tmp"])
        p.fop(0, 0, "*", 3)
        faded(p, L, 0)
        v(p, 5, "fin")

        def fade_in():                       # 0, 1/31, .. 1 over the note's first block
            v(p, 6, "fig")
            p.fop(0, 0, "*", 6)
            p.fconst(12, 1.0 / 31.0)
            p.fop(6, 6, "+", 12)
            p.fconst(12, 1.0)
            p.fop(6, 6, "MIN", 12)
            vs(p, "fig", 6)
        p.ifz(5, "NE", fade_in)
        out(p, L, 0)
    if READ_BLOCK and L.fast:
        read_block(p, L, lambda: p.loop(C["count"], 32, sample))
    else:
        p.loop(C["count"], 32, sample)
    p.iconst(0, 0)
    vs(p, "fin", 0)
    v(p, 0, "fade")
    p.ifz(0, "NE", lambda: (p.iconst(0, 0), vs(p, "on", 0)))


def advance(p: Prog, L: Layout) -> None:
    """frac += rate; pos moves by its whole part in the play direction; at the region's
    end the voice loops (from loop forward, or from hi - 1 back to loop backward) or stops."""
    C = L.C
    v(p, 2, "frac")
    p.ld(3, C["rate"])
    p.fop(2, 2, "+", 3)
    p.trunc(5, 2)                            # whole frames
    p.iconst(12, 0)
    p.float_(6, 5, 12)
    p.fop(2, 2, "-", 6)
    vs(p, "frac", 2)
    v(p, 9, "pos")
    v(p, 7, "mode")
    p.iconst(12, 2)
    p.e("COMP(R7, R12);")

    def fwd():
        p.ipass(12, 9)
        p.iop(9, 12, "+", 5)
        v(p, 10, "hi")
        p.e("COMP(R9, R10);")

        def end():
            v(p, 7, "mode")
            p.iconst(12, 2)
            p.e("COMP(R7, R12);")

            def loop():                       # pos = loop + (pos - hi), kept inside
                p.ipass(12, 9)
                p.iop(9, 12, "-", 10)
                v(p, 11, "loop")
                p.ipass(12, 11)
                p.iop(9, 12, "+", 9)
                p.iconst(12, -1)
                p.iop(12, 12, "+", 10)
                p.iop(9, 9, "MIN", 12)
                vs(p, "pos", 9)

            def stop():
                p.iconst(0, 0)
                vs(p, "on", 0)
            p._branch(lambda: p.r[7] == p.r[12], "EQ", loop, stop)
        p._branch(lambda: s32(p.r[9]) - s32(p.r[10]) >= 0, "GE", end,
                  lambda: vs(p, "pos", 9))

    def rev():
        p.ipass(12, 9)
        p.iop(9, 12, "-", 5)
        v(p, 10, "low")
        p.e("COMP(R9, R10);")

        def end():
            v(p, 7, "mode")
            p.iconst(12, 1)
            p.e("COMP(R7, R12);")

            def loop():                       # back to hi - 1 less what overshot
                p.ipass(12, 10)
                p.iop(9, 12, "-", 9)          # overshoot = low - pos
                v(p, 11, "hi")
                p.iconst(12, -1)
                p.iop(12, 12, "+", 11)
                p.iop(9, 12, "-", 9)
                p.iop(9, 9, "MAX", 10)        # never below the floor
                vs(p, "pos", 9)

            def stop():
                p.iconst(0, 0)
                vs(p, "on", 0)
            p._branch(lambda: p.r[7] == p.r[12], "EQ", loop, stop)
        p._branch(lambda: s32(p.r[9]) - s32(p.r[10]) < 0, "LT", end,
                  lambda: vs(p, "pos", 9))
    p._branch(lambda: s32(p.r[7]) - s32(p.r[12]) >= 0, "GE", fwd, rev)


def tempo(p: Prog, L: Layout) -> None:
    """C['sr'] = the region's frames over BARS at the tempo, in output samples: the
    source frames a sample. BARS (0..100) picks 1, 2, 4 or 8 bars; the tempo is the frame's
    word at 216, BPM x 120 (120 BPM if it reads 0). Also C['dir'] (+1 or -1, PLAY), C['play']
    and, for WERP, C['nseg'], C['smode'], and the DT2's segment clock: C['nin'] its step a
    block ((BPM x 120 x 16) >> BARS) and C['nout'] a segment's length (691,200,000 >>
    log2(nseg)). One copy (a leaf subroutine). Clobbers R0-R15, I1, I12."""
    p.call("tempo", lambda: _tempo(p, L))


def _tempo(p: Prog, L: Layout) -> None:
    C = L.C
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 4, SM.BARS_REC, 10)               # 0..100 -> 0..3: 1, 2, 4, 8 bars (v0.18, the DT2's)
    p.iconst(5, 0)
    for k in SM.BARS_STEPS[:len(SM.BARS) - 1]:
        p.iconst(12, k)
        p.if_(4, "GE", 12, lambda: (p.iconst(12, 1), p.iop(5, 12, "+", 5)), kind="i")
    p.st(C["b"], 5)                          # BARS' index (WERP's segments, below)
    p.iconst(8, 1)
    p.float_(8, 8, 5)                        # bars = 2^idx
    p.fconst(12, 4 * 60 * 48000 * 120.0)
    p.fop(8, 8, "*", 12)                     # bars x 1.3824e9
    # v0.44 BOUNCE: a take (sla negative: its steps in the low bits) lasts its steps at the
    # tempo, not BARS: steps x 60 x 48000 x 120 / 4
    v(p, 11, "sla")

    def steps():
        p.iconst(12, 0x7FFF)
        p.iop(11, 11, "AND", 12)
        tofloat(p, 8, 11)
        p.fconst(12, 60 * 48000 * 120.0 / 4)
        p.fop(8, 8, "*", 12)
    # (0.62-t22: not a slot sliced on the instrument: its slice table's address is negative too, and was read as a take's steps)
    v(p, 10, "nsl")
    p.ifz(10, "EQ", lambda: p.ifz(11, "LT", steps))
    p.iconst(10, 0)
    PP.half(p, 6, TEMPO_OFFSET, 10)
    p.ifz(6, "EQ", lambda: p.iconst(6, 120 * 120))
    tofloat(p, 7, 6)
    p.st(C["nin"], 6)                        # BPM x 120, for WERP's clock below
    PM._recip_inline(p, 9, 7, 13)
    p.fop(8, 8, "*", 9)                      # the output samples BARS lasts
    PM._recip_inline(p, 9, 8, 13)
    v(p, 4, "hi")
    v(p, 5, "lo")
    v(p, 0, "mach")                          # v0.18: WERP's lo..hi is its segment: the whole sample
    p.iconst(12, SM.TYPE_OF["WERP"])
    p.if_(0, "EQ", 12, lambda: (v(p, 4, "frames"), p.iconst(5, 0)), kind="i")
    p.ipass(12, 4)
    p.iop(4, 12, "-", 5)
    tofloat(p, 6, 4)
    p.fop(6, 6, "*", 9)
    p.st(C["sr"], 6)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 0, SM.PLAY_REC, 10)               # PLAY (v0.18: from the record; WERP's V['mode'] is its segment's)
    p.lsh(0, 0, -5)
    p.st(C["play"], 0)
    p.iconst(1, 1)
    p.iconst(12, 2)
    p.if_(0, "LT", 12, lambda: p.iconst(1, -1), kind="i")
    p.st(C["dir"], 1)
    # WERP (v0.18, the DT2's): SEG (0..120) -> a segment of 1/32, 1/16 or 1/8 bar, so
    # (32 >> SEG) << BARS segments: 2^(5 - SEG + BARS); MODE (0..127) -> 0..3
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 4, SM.SEG_REC, 10)
    p.ld(5, C["b"])
    p.iconst(12, 5)
    p.iop(5, 12, "+", 5)
    for k in SM.SEG_STEPS[:len(SM.SEGS) - 1]:
        p.iconst(12, k)
        p.if_(4, "GE", 12, lambda: (p.iconst(12, -1), p.iop(5, 12, "+", 5)), kind="i")
    p.iconst(6, 1)
    PP._shift_by(p, 6, 5)                    # nseg = 2^(5 - SEG + BARS)
    p.st(C["nseg"], 6)
    # the DT2's segment clock (its ColdFire, each frame): the step (BPM x 120 x 16) >> BARS,
    # a segment 691,200,000 >> log2(nseg); a boundary when the sum reaches it
    p.iconst(6, 691200000 >> 3)                # log2(nseg) is 3 (1/8, 1 bar) .. 8 (1/32, 8 bars)
    for k in (4, 5, 6, 7, 8):
        p.iconst(12, k)
        p.if_(5, "GE", 12, lambda: p.lsh(6, 6, -1), kind="i")
    p.st(C["nout"], 6)
    p.ld(6, C["nin"])
    p.lsh(6, 6, 4)
    p.ld(4, C["b"])
    for k in (1, 2, 3):
        p.iconst(12, k)
        p.if_(4, "GE", 12, lambda: p.lsh(6, 6, -1), kind="i")
    p.st(C["nin"], 6)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    ctl(p, 4, SM.MODE_REC, 10)
    p.lsh(4, 4, -5)
    p.st(C["smode"], 4)


def read_at(p: Prog, L: Layout, d: int, x: int) -> None:
    """Fd = the latched sample at frame position Fx (float), linear, held inside
    0 .. frames - 1. Clobbers R0-R13, I1."""
    C = L.C
    p.fpass(11, x)
    p.trunc(9, 11)
    p.iconst(12, 0)
    p.iop(9, 9, "MAX", 12)
    v(p, 6, "frames")
    p.iconst(12, -2)
    p.iop(12, 12, "+", 6)
    p.iconst(13, 0)
    p.iop(12, 12, "MAX", 13)
    p.iop(9, 9, "MIN", 12)                   # i in 0 .. frames - 2
    tofloat(p, 2, 9)
    p.fop(2, 11, "-", 2)                     # frac (may leave 0..1 at the ends: held)
    p.fconst(12, 0.0)
    p.fop(2, 2, "MAX", 12)
    p.fconst(12, 1.0)
    p.fop(2, 2, "MIN", 12)
    p.st(C["x"], 2)
    v(p, 10, "base")
    fetch(p, 3, 9)
    p.iconst(12, 1)
    p.iop(11, 12, "+", 9)
    v(p, 10, "base")
    fetch(p, 4, 11)
    p.ld(2, C["x"])
    p.fop(4, 4, "-", 3)
    p.fop(4, 4, "*", 2)
    p.fop(d, 3, "+", 4)


GRAIN_XF = 128                            # STRETCH's crossfade after a jump, output samples
T_MIN, T_MAX = 0.125, 4.0                 # STRETCH's time rate, clamped (the DT2's 0x3e000000 .. 0x40800000)


def read2(p: Prog, L: Layout, d: int, i: int, f: int) -> None:
    """Fd = s[Ri] (1 - Ff) + s[Ri + 1] Ff, the next frame held at the sample's end: the
    DT2 STRETCH's two-tap read (one copy: a leaf subroutine on R9, F3 -> F4). Ri inside
    0 .. frames - 1. Clobbers R0-R3, R6, R8-R13, I1, I12; keeps Ri in C['x'], Ff in C['y']."""
    assert (d, i, f) == (4, 9, 3)
    p.call("read2", lambda: _read2(p, L, d, i, f))


def _read2(p: Prog, L: Layout, d: int, i: int, f: int) -> None:
    C = L.C
    p.st(C["x"], i)
    p.st(C["y"], f)
    v(p, 10, "base")
    fetch(p, 0, i)
    p.ld(9, C["x"])
    p.iconst(12, 1)
    p.iop(11, 12, "+", 9)
    v(p, 6, "frames")
    p.iconst(12, -1)
    p.iop(12, 12, "+", 6)
    p.iop(11, 11, "MIN", 12)
    v(p, 10, "base")
    fetch(p, 1, 11)
    p.ld(2, C["y"])
    p.fop(1, 1, "-", 0)
    p.fop(1, 1, "*", 2)
    p.fop(d, 0, "+", 1)


def end_fade(p: Prog, L: Layout, ahead: int = 64) -> None:
    """V['fade'] = 1 when the voice, not looping, passes its region's end within AHEAD
    output samples (the DT2's look-ahead, two blocks: such a block is faded 1 -> 0 and the
    voice ends after it); V['fg'] = 1, the block's first gain. Rate in C['rate'] (frames
    an output sample, > 0). Clobbers R0-R7, R12."""
    C = L.C
    p.iconst(0, 0)
    vs(p, "fade", 0)
    p.fconst(0, 1.0)
    vs(p, "fg", 0)
    v(p, 7, "mode")
    p.iconst(12, 3)

    def once():                                # FWD: pos + 32 rate >= hi
        v(p, 4, "pos")
        tofloat(p, 4, 4)
        v(p, 5, "frac")
        p.fop(4, 4, "+", 5)
        p.ld(5, C["rate"])
        p.fconst(12, float(ahead))
        p.fop(5, 5, "*", 12)
        p.fop(4, 4, "+", 5)
        v(p, 6, "hi")
        tofloat(p, 6, 6)
        p.if_(4, "GE", 6, lambda: (p.iconst(0, 1), vs(p, "fade", 0)))

    def rev_once():                            # REV: pos - 32 rate < low
        v(p, 4, "pos")
        tofloat(p, 4, 4)
        v(p, 5, "frac")
        p.fop(4, 4, "+", 5)
        p.ld(5, C["rate"])
        p.fconst(12, float(ahead))
        p.fop(5, 5, "*", 12)
        p.fop(4, 4, "-", 5)
        v(p, 6, "low")
        tofloat(p, 6, 6)
        p.if_(4, "LT", 6, lambda: (p.iconst(0, 1), vs(p, "fade", 0)))
    p.if_(7, "EQ", 12, once, kind="i")
    p.ifz(7, "EQ", rev_once)
    p.ld(0, C["kill"])                        # a retrigger's first pass: the old note fades out
    p.ifz(0, "NE", lambda: (p.iconst(0, 1), vs(p, "fade", 0)))


def faded(p: Prog, L: Layout, x: int) -> None:
    """Fx *= V['fg'], which steps 1 -> 0 over the block when V['fade'] is set (1/31 a
    sample, as the DT2's). Clobbers R5, R6, R12."""
    v(p, 5, "fade")

    def ramp():
        v(p, 6, "fg")
        p.fop(x, x, "*", 6)
        p.fconst(12, 1.0 / 31.0)
        p.fop(6, 6, "-", 12)
        p.fconst(12, 0.0)
        p.fop(6, 6, "MAX", 12)
        vs(p, "fg", 6)
    p.ifz(5, "NE", ramp)


def stretch_block(p: Prog, L: Layout, slow) -> None:
    """2026-12-29: STRETCH between two crossfades (15 blocks of 16), as read_block: the old head's gain is 0, so one head, two taps, 32 samples. 5,739
    instructions and 128 DDR reads a block before. Forward inside the region, not fading, adding to nothing; else SLOW(). Same samples (a zero's sign
    aside: the old head's silence was added)."""
    C = L.C
    p.iconst(13, 0)
    v(p, 0, "on")
    p.ifz(0, "EQ", lambda: p.iconst(13, 1))
    for w in ("fade", "dg", "gp1"):               # (0.0 is the word 0)
        v(p, 0, w)
        p.iop(13, 13, "OR", 0)
    p.ld(0, C["add"])
    p.iop(13, 13, "OR", 0)
    v(p, 0, "mode")
    p.iconst(12, 2)
    p.if_(0, "LT", 12, lambda: p.iconst(13, 1), kind="i")
    p.ld(0, C["rate"])
    p.fconst(12, 32.0)
    p.fop(0, 0, "*", 12)
    p.fconst(12, float(READ_FRAMES))
    p.fop(0, 0, "MIN", 12)
    p.trunc(11, 0)
    p.ifz(11, "LT", lambda: p.iconst(13, 1))   # (0.62-t21, REVIEW-v0.62-t20 C2: a rate under 0 never counts frames here)
    p.iconst(12, 4)
    p.iop(11, 11, "+", 12)
    p.iconst(12, READ_FRAMES)
    p.if_(11, "GT", 12, lambda: p.iconst(13, 1), kind="i")
    v(p, 9, "pos")
    p.ifz(9, "LT", lambda: p.iconst(13, 1))
    p.iop(12, 11, "+", 9)
    v(p, 0, "hi")
    p.if_(12, "GT", 0, lambda: p.iconst(13, 1), kind="i")

    def fast():
        read_frames(p, L)
        v(p, 14, "frac")
        p.ld(7, C["rate"])
        p.ld(5, C["tmp"])
        p.iconst(2, 0)
        p.ipass(13, 3)
        p.st(C["x"], 13)
        p.seti(1, 13)

        def one():
            p.ldpost(0, 1)
            p.ldpost(1, 1)
            p.fop(1, 1, "-", 0)
            p.fop(1, 1, "*", 14)
            p.fop(0, 0, "+", 1)
            p.fop(0, 0, "*", 5)
            p.stpost(4, 0)
            p.fop(14, 14, "+", 7)
            p.trunc(1, 14)
            p.float_(3, 1, 2)
            p.fop(14, 14, "-", 3)
            p.lsh(1, 1, 2)
            p.iop(13, 13, "+", 1)
            p.seti(1, 13)
        p.loop_par(10, 32, one, one=11)
        vs(p, "frac", 14)
        p.ld(1, C["x"])
        p.iop(13, 13, "-", 1)
        p.lsh(13, 13, -2)
        v(p, 9, "pos")
        p.iop(9, 9, "+", 13)
        vs(p, "pos", 9)
    p.ifz(13, "EQ", fast, slow)


def render_stretch(p: Prog, L: Layout) -> None:
    """STRETCH as the DT2's (its reader at 0x1c5576, docs/sampler.md): one read head moves
    at the note's pitch (C['rate'] frames a sample); every 2048 samples it jumps by
    (T - rate) 2048 frames, T the time rate that makes the region last BARS (C['sr'],
    clamped to 1/8 .. 4), so that on average it moves at T; for 128 samples after a jump
    the old head (where the head would have been) crossfades linearly into the new one.
    Two-tap linear reads, the old head with the new one's fraction. The region loops at
    its own start (the DT2's STRETCH has no LOOP)."""
    C = L.C
    buffer(p, L)
    p.ld(0, C["lev"])
    p.st(C["tmp"], 0)
    kept_level(p, L)
    # the jump this block: (T - rate) 2048, by the play direction
    p.ld(0, C["sr"])
    p.fconst(12, T_MIN)
    p.fop(0, 0, "MAX", 12)
    p.fconst(12, T_MAX)
    p.fop(0, 0, "MIN", 12)
    p.ld(1, C["rate"])
    p.fop(0, 0, "-", 1)
    p.fconst(12, float(GRAIN))
    p.fop(0, 0, "*", 12)
    p.ld(9, C["dir"])
    p.ifz(9, "LT", lambda: (p.fconst(12, 0.0), p.fop(0, 12, "-", 0)))
    vs(p, "jj", 0)
    v(p, 0, "on")

    def grain():
        v(p, 4, "ph0")                          # the grain counter
        p.iconst(12, GRAIN)

        def jump():
            p.iconst(12, -GRAIN)
            p.iop(4, 12, "+", 4)
            vs(p, "ph0", 4)
            v(p, 2, "jj")                       # pos + frac += jj, then into [low, hi)
            v(p, 1, "frac")
            p.fop(2, 2, "+", 1)
            p.fpass(3, 2)
            PM.frac(p, 2)                       # F2: the new fraction (R0, R1, R12)
            vs(p, "frac", 2)
            p.fop(2, 3, "-", 2)                 # whole frames moved
            p.fconst(12, 0.5)
            p.ifz(2, "LT", lambda: p.fconst(12, -0.5), kind="f")
            p.fop(2, 2, "+", 12)
            p.trunc(2, 2)
            v(p, 9, "pos")
            p.iop(9, 9, "+", 2)
            v(p, 10, "hi")
            v(p, 11, "low")
            p.ipass(12, 10)
            p.iop(12, 12, "-", 11)              # the span
            v(p, 7, "mode")                     # PLAY 1, 2 are the loops: (mode + 1) & 2
            p.iconst(13, 1)
            p.iop(13, 13, "+", 7)
            p.iconst(14, 2)
            p.iop(13, 13, "AND", 14)
            p.st(C["a"], 13)

            def over():
                p.iop(9, 9, "-", 12)
                p.ld(13, C["a"])
                p.ifz(13, "EQ", lambda: (p.iconst(0, 0), vs(p, "on", 0)))

            def under():
                p.iop(9, 9, "+", 12)
                p.ld(13, C["a"])
                p.ifz(13, "EQ", lambda: (p.iconst(0, 0), vs(p, "on", 0)))
            p.if_(9, "GE", 10, over, kind="i")
            p.if_(9, "LT", 11, under, kind="i")
            p.iop(9, 9, "MAX", 11)
            p.iconst(12, -1)
            p.iop(12, 12, "+", 10)
            p.iop(9, 9, "MIN", 12)
            vs(p, "pos", 9)
            p.fconst(0, 0.0)
            vs(p, "gp0", 0)                     # the new head's gain
            p.fconst(0, 1.0)
            vs(p, "gp1", 0)                     # the old head's
        p.if_(4, "GE", 12, jump, kind="i")
        v(p, 4, "ph0")
        p.iconst(12, GRAIN_XF)

        def ramping():
            p.fconst(0, 1.0 / (GRAIN_XF - 1))
            vs(p, "dg", 0)

        def steady():
            p.fconst(0, 0.0)
            vs(p, "dg", 0)
            vs(p, "gp1", 0)
            p.fconst(0, 1.0)
            vs(p, "gp0", 0)
        p.if_(4, "LT", 12, ramping, steady, kind="i")
        v(p, 4, "ph0")
        p.iconst(12, 32)
        p.iop(4, 12, "+", 4)
        vs(p, "ph0", 4)
        end_fade(p, L)
    p.ifz(0, "NE", grain)

    def sample():
        v(p, 0, "on")

        def play():
            v(p, 9, "pos")
            v(p, 3, "frac")
            read2(p, L, 4, 9, 3)                # the head
            v(p, 0, "gp0")
            p.fop(4, 4, "*", 0)
            p.st(C["acc"], 4)
            # the old head: floor(pos + frac - jj), the head's fraction; into 0 .. frames - 1
            v(p, 0, "frac")
            v(p, 1, "jj")
            p.fop(0, 0, "-", 1)
            p.fpass(2, 0)
            PM.frac(p, 2)                       # F2 = x - floor(x) (R0, R1, R12)
            v(p, 0, "frac")
            v(p, 1, "jj")
            p.fop(0, 0, "-", 1)
            p.fop(0, 0, "-", 2)                 # floor(x), whole
            p.fconst(12, 0.5)
            p.ifz(0, "LT", lambda: p.fconst(12, -0.5), kind="f")
            p.fop(0, 0, "+", 12)
            p.trunc(0, 0)
            v(p, 9, "pos")
            p.iop(9, 9, "+", 0)
            v(p, 6, "frames")
            p.iconst(12, 0)
            p.if_(9, "LT", 12, lambda: p.iop(9, 9, "+", 6), kind="i")
            p.if_(9, "GE", 6, lambda: p.iop(9, 9, "-", 6), kind="i")
            p.iconst(12, 0)
            p.iop(9, 9, "MAX", 12)
            p.iconst(12, -1)
            p.iop(12, 12, "+", 6)
            p.iop(9, 9, "MIN", 12)
            v(p, 3, "frac")
            read2(p, L, 4, 9, 3)
            v(p, 0, "gp1")
            p.fop(4, 4, "*", 0)
            p.ld(5, C["acc"])
            p.fop(4, 4, "+", 5)
            # the gains move on every sample (held inside 0 .. 1)
            v(p, 0, "gp0")
            v(p, 1, "dg")
            p.fop(0, 0, "+", 1)
            p.fconst(12, 1.0)
            p.fop(0, 0, "MIN", 12)
            vs(p, "gp0", 0)
            v(p, 0, "gp1")
            p.fop(0, 0, "-", 1)
            p.fconst(12, 0.0)
            p.fop(0, 0, "MAX", 12)
            vs(p, "gp1", 0)
            p.ld(3, C["tmp"])
            p.fop(4, 4, "*", 3)
            faded(p, L, 4)
            out(p, L, 4)
            advance(p, L)

        def rest():
            p.iconst(6, 0)
            out(p, L, 6)
        p.ifz(0, "NE", play, rest)
    if READ_BLOCK and L.fast:
        stretch_block(p, L, lambda: p.loop(C["count"], 32, sample))
    else:
        p.loop(C["count"], 32, sample)
    v(p, 0, "fade")
    p.ifz(0, "NE", lambda: (p.iconst(0, 0), vs(p, "on", 0)))


def werp_clock(p: Prog, L: Layout) -> None:
    """WERP's segment clock (v0.18, the DT2's ColdFire, a block at a time): while its run of
    segments goes on, add the block's step; when the sum reaches a segment's length, take it
    off and start the next segment this block (C['segnext']), the one sounding fading out
    under it (C['kill']), as the DT2's retrigger does. Clobbers R0-R15, I1, I12."""
    C = L.C
    v(p, 0, "mach")
    p.iconst(12, SM.TYPE_OF["WERP"])

    def werp():
        v(p, 0, "walive")

        def run():
            tempo(p, L)
            v(p, 4, "wacc")
            p.ld(5, C["nin"])
            p.ipass(12, 4)
            p.iop(4, 12, "+", 5)
            p.ld(6, C["nout"])

            def boundary():
                p.iop(4, 4, "-", 6)
                p.iconst(0, 1)
                p.st(C["segnext"], 0)
                v(p, 0, "on")
                p.st(C["kill"], 0)
            p.if_(4, "GE", 6, boundary, kind="i")
            vs(p, "wacc", 4)
        p.ifz(0, "NE", run)
    p.if_(0, "EQ", 12, werp, kind="i")


def werp_next(p: Prog, L: Layout) -> None:
    """WERP's next segment, as the DT2 plays one (dt2-coldfire-werp.md): in PLAY's
    direction (REV, REV LOOP from the last); past the end the loop modes start again and
    the others end the run. The segment k of n is the region [k/n, (k+1)/n) of the sample,
    played as a note in MODE from its start (FWD, FWD LOOP) or its end, through a fresh
    decimator. Clobbers R0-R15, I1, I5, I12."""
    C = L.C
    p.iconst(0, 0)
    p.st(C["segnext"], 0)
    tempo(p, L)
    p.ld(9, C["dir"])
    v(p, 7, "seg")
    p.ld(6, C["nseg"])

    def first():                               # -1: the first segment of the direction
        p.iconst(7, 0)
        p.ifz(9, "LT", lambda: (p.iconst(12, -1), p.iop(7, 12, "+", 6)))

    def step():
        p.ipass(12, 7)
        p.iop(7, 12, "+", 9)
    p.ifz(7, "LT", first, step)
    p.iconst(8, 0)
    p.if_(7, "GE", 6, lambda: p.iconst(8, 1), kind="i")
    p.ifz(7, "LT", lambda: p.iconst(8, 1))
    p.iconst(0, 1)
    p.st(C["a"], 0)                            # the run goes on

    def wrap():
        p.ld(0, C["play"])
        p.iconst(12, 1)

        def again():
            p.iconst(7, 0)
            p.ifz(9, "LT", lambda: (p.iconst(12, -1), p.iop(7, 12, "+", 6)))

        def end():                             # FWD, REV: the run is over
            p.iconst(0, 0)
            p.st(C["a"], 0)
            vs(p, "walive", 0)
            p.iconst(7, 0)
        p.if_(0, "EQ", 12, again,
              lambda: (p.iconst(12, 2), p.if_(0, "EQ", 12, again, end, kind="i")), kind="i")
    p.ifz(8, "NE", wrap)

    def segment():
        vs(p, "seg", 7)
        p.ld(6, C["nseg"])
        tofloat(p, 3, 6)
        PM._recip_inline(p, 2, 3, 13)          # 1 / n (exact: n is a power of two)
        v(p, 6, "frames")
        tofloat(p, 4, 6)
        p.fop(4, 4, "*", 2)                    # frames / n
        tofloat(p, 3, 7)
        p.fop(3, 3, "*", 4)                    # k frames / n
        p.fop(5, 3, "+", 4)                    # (k + 1) frames / n
        p.trunc(4, 3)                          # lo
        p.trunc(5, 5)                          # hi
        v(p, 6, "frames")
        p.iop(5, 5, "MIN", 6)
        p.iconst(12, 1)
        p.iop(12, 12, "+", 4)
        p.iop(5, 5, "MAX", 12)                 # at least a frame
        p.iop(5, 5, "MIN", 6)
        vs(p, "lo", 4)
        vs(p, "loop", 4)
        vs(p, "low", 4)
        vs(p, "hi", 5)
        p.ld(0, C["smode"])
        vs(p, "mode", 0)
        p.iconst(12, 2)
        p.if_(0, "LT", 12, lambda: (p.iconst(12, -1), p.iop(4, 12, "+", 5)), kind="i")
        vs(p, "pos", 4)
        p.fconst(0, 0.0)
        vs(p, "frac", 0)
        p.iconst(0, 1)
        vs(p, "on", 0)
        vs(p, "fin", 0)                        # a segment's first block fades in (+0x73c is 1)
        p.fconst(0, 0.0)
        vs(p, "fig", 0)
        dec_reset(p, L)
    p.ld(0, C["a"])
    p.ifz(0, "NE", segment)


# v0.38, THRES 0 (a tester on v0.37: "it registers 0 threshold as an actual threshold, so
# whenever you arm the sampler it automatically catches everything"; v0.30's fixed -60 dB
# floor was not enough on his unit). The DT2 starts "when the incoming audio exceeds the
# threshold" and asks for THR "just above the background noise" (its manual, Sampling);
# at 0 it would start on any noise. Ours at 0 waits for sound above the source's own noise
# instead (docs/sampler.md, "THRES 0"):
REC_AUTO_BELOW = 64                       # a threshold word under this is THRES 0 (the ColdFire's floor, 33)
# 2026-12-26: at 64,000 against LIMIT a track's sample never played once our part began about 150,000 cycles into the frame
# (measured: ENTRY 150,000, K 1.28, one ONESHOT, all three notes silent), and from 200,000 on even an idle slot was left out. A
# voice now costs 11,200 ringing, 11,700 struck, 23,000 struck over itself (ONESHOT, GRID; the pitch makes no difference)
SMP_TWICE = True                   # 2026-12-26 (F143): the cost word of a block that rendered the voice twice is one render's (guard.around)
SMP_FIT = True                               # ... asked 30,000 on a strike and held to HARD, as RIFT's other voices. False: as before
SMP_FLOOR = 30_000 if SMP_FIT else 64_000    # RIFT v0.28 (64,000): a sample voice's least cost on its trigger block. rprof's worst single render:
                                             # ONESHOT 30,827, GRID 30,711, REPITCH 31,094, SLICE 30,719, STRETCH 12,411; a note on a
                                             # voice still sounding renders twice (the old note's fade, then the new: QA's addendum, B1)
SMP_SLOW = 25_000                            # 2026-12-29: a sounding voice's sample-by-sample block (~20,000 at the unit's memory prices, F160) x 1.25
SLOW_NEXT = True                             # 0.62-t21 (the auditor's F166, F167): SMP_SLOW asked only of the block that will go sample by sample, not of
                                             # every ringing one (7,000 cycles, refused and ended with 17,000 free); and OFF asks what SAFE does. False: as in 0.62-t20
REC_AUTO_FLOOR = 33.0 / 32767.0           # never under -60 dB (v0.30's floor)
REC_AUTO_MARGIN = 4.0                     # 12 dB over the quietest recent block's peak
REC_AUTO_RISE = 1.0005                    # how fast the floor creeps up: +6.5 dB a second at 1500 blocks
REC_AUTO_EPS = 1e-6                       # ... and from nothing
# v0.39 (the owner on v0.38: "THRES 0 still triggers"): a 32-frame block is 0.7 ms, a 50 Hz
# hum's or a reverb tail's cycle 20 ms and more. Its quietest blocks are its zero crossings,
# a tenth of its crest, so v0.38's floor (dropping AT ONCE to the quietest block) sat at its
# crossings and the next crest started the take. Now the floor is learnt over the first
# REC_AUTO_LEARN blocks after ARM (their loudest block: a whole cycle down to 31 Hz; nothing
# starts while it learns), and then falls by REC_AUTO_FALL a block at most (-26 dB a second:
# a quieter source is followed within a second or so, a hum's crossing moves it a few
# hundredths of a dB). rmode counts the blocks learnt: 2 .. 2 + REC_AUTO_LEARN.
REC_AUTO_LEARN = 48                       # 32 ms
REC_AUTO_FALL = 0.998
# v0.39: the commands whose words 2..4 are the recorder's source, channel and threshold
# (ARM, NOW, STOP, MONITOR, ARM_PLAY: consecutive); every other command's are the link's
REC_SETTING_CMDS = (SM.CMD_ARM, SM.CMD_NOW, SM.CMD_STOP, SM.CMD_MONITOR, SM.CMD_ARM_PLAY)
assert REC_SETTING_CMDS == tuple(range(REC_SETTING_CMDS[0], REC_SETTING_CMDS[-1] + 1))


def recorder(p: Prog, L: Layout) -> None:
    """The recorder (docs/sampler.md, v0.15). The ColdFire drives it with commands it writes,
    through the sample link, into the pool's command block (SM.CMD_OFFSET): sequence,
    command, source, channel, threshold, and dest << 24 | frames. A new sequence acts:
    ARM empties the slot and waits for the block's peak to exceed the threshold (v0.38: THRES 0,
    for one above the source's noise: REC_AUTO_*); NOW
    empties it and records at once; STOP ends a recording (or cancels an arm); every
    command sets the source and channel the peak is measured on (MONITOR only that).
    Sources: IN (the codec's input as the engine converts it, 0x268538), MAIN (v0.37: the
    previous block's whole mix, as pvmix copies it to SM.MAIN_TAP at the master mix call;
    MIX_BUF itself is empty while this runs), TRK1..16 (track t's audio, panned, the last block's: the
    buffer Overbridge sends, SM.TRK_BUF + 0x100 t); channels MONO L+R, L, R. Recording
    appends 32 frames a block as int16 to the slot (SAMP 124..127, 2 MB each) and keeps
    its directory entry current, so it plays at once; it stops at the frame count. Each
    block the state, the command echoed, the frames so far and the peak go to the
    ColdFire in the SPI reply's unused tail (SM.REPLY_TAIL), in both reply pages."""
    C = L.C
    cmd = L.pool + SM.CMD_OFFSET
    p.ld(0, cmd)                              # the command's sequence
    p.ld(1, C["rseq"])

    def settings():
        p.ld(4, cmd + 8)                      # source: 0 IN, 1 MAIN, 2 + t a track, 18 BUS
        p.lsh(5, 4, -16)                      # RIFT v0.17: BUS's tracks, bits 16..31
        p.st(SM.BUS_MASK_DM, 5)
        p.iconst(9, SM.BUS_BLK)               # (its sum, silence until fascia.asm makes one)
        p.seti(4, 9)
        p.iconst(5, 0)
        p.loop_r(15, 64, lambda: p.stpost(4, 5))
        p.iconst(12, 0xFF)
        p.iop(4, 4, "AND", 12)
        p.iconst(12, 0)
        p.iop(4, 4, "MAX", 12)
        p.iconst(12, SM.SRC_BUS)
        p.iop(4, 4, "MIN", 12)
        p.st(C["rsrc"], 4)
        p.ld(4, cmd + 12)                     # channel: 0 L+R, 1 L, 2 R (bits 0..1; v0.22: the
        p.iconst(12, 3)                       # recording's place in bits 8..23)
        p.iop(4, 4, "AND", 12)
        p.iconst(12, 2)
        p.iop(4, 4, "MIN", 12)
        p.st(C["rchan"], 4)
        p.ld(4, cmd + 16)                     # the threshold, 0..32767 for a peak 0..1
        tofloat(p, 5, 4, 1.0 / 32767.0)
        p.st(C["rthr"], 5)
        # v0.50: a FLEX take's GAIN, the channel word's bits 24..29: 0 none (the RECORDER: v0.49's
        # scaling, exactly), 1..63 GAIN_ZERO - 24 .. + 38 dB, its factor made here once:
        # 10^((g - GAIN_ZERO) / 20) as a product over g's bits
        p.ld(4, cmd + 12)
        p.lsh(4, 4, -24)
        p.iconst(12, 0x3F)
        p.iop(4, 4, "AND", 12)
        p.st(SM.REC_GAIN, 4)
        p.fconst(5, 10.0 ** (-SM.GAIN_ZERO / 20.0))
        for bit in range(6):
            p.iconst(12, 1 << bit)
            p.iop(6, 4, "AND", 12)
            p.ifz(6, "NE", lambda bit=bit: (p.fconst(12, 10.0 ** ((1 << bit) / 20.0)), p.fop(5, 5, "*", 12)))
        p.st(SM.REC_GAIN + 4, 5)
        # v0.75 (a tester, 2026-11-25: "FLEX is recording pre-level of the track"): a track's
        # buffer (TRK_BUF) is the track before its LEVEL, which stock applies after it as
        # (LEVEL / 127)^2 (measured on the SHARC runner, 2026-11-25: LEVEL 127, 100, 64, 20
        # leave TRK_BUF the same and scale the track's stereo buffer by the square). A FLEX
        # take of a track is scaled by (LEVEL / 100)^2, LEVEL the source track's as the
        # ColdFire's frame had it before MUTE SRC (src word bits 8..14, bit 15 set): at 100,
        # GAIN 0 is as before (the unity a tester set TRK_HW_DB by); a quieter track's take is
        # as much quieter as the track sounds. Without bit 15 (the RECORDER, IN, MAIN) x 1.
        p.ld(4, cmd + 8)
        p.lsh(6, 4, -8)
        p.iconst(12, 0x80)
        p.iop(7, 6, "AND", 12)
        p.iconst(12, 0x7F)
        p.iop(6, 6, "AND", 12)

        def level():
            tofloat(p, 9, 6, 1.0 / SM.TRK_LEVEL_UNITY)
            p.fop(9, 9, "*", 9)
            p.ld(5, SM.REC_GAIN + 4)
            p.fop(5, 5, "*", 9)
            p.st(SM.REC_GAIN + 4, 5)
        p.ifz(7, "NE", level)
        # v0.59 MON: bit MON_BIT of the channel word (the RECORDER's C; FLEX REC sends 0)
        p.ld(4, cmd + 12)
        p.lsh(4, 4, -SM.MON_BIT)
        p.iconst(12, 1)
        p.iop(4, 4, "AND", 12)
        p.st(SM.REC_MON, 4)

    def new_command():
        p.ld(0, cmd)
        p.st(C["rseq"], 0)
        # v0.39: only the recorder's own commands (ARM .. ARM_PLAY: REC_SETTING_CMDS) carry
        # its source, channel and threshold. Words 2..4 of the link's (SEND, VERIFY, PROBE,
        # PREVIEW, SCAN) are offsets and counts: taken as settings (v0.15..v0.38) they moved
        # a running take to IN, R, threshold 0 -- since v0.38's count fix at every take's
        # start (K_HEAD's VERIFY), so a take kept its first blocks and then IN's silence,
        # and an armed one started on the input's hiss (a tester, the owner on v0.38)
        p.ld(2, cmd + 4)
        p.iconst(12, REC_SETTING_CMDS[0])
        p.if_(2, "GE", 12, lambda: (p.iconst(12, REC_SETTING_CMDS[-1]),
                                    p.if_(2, "LE", 12, settings, kind="i")), kind="i")
        p.ld(2, cmd + 4)                      # the command

        def start(state):
            def body():                       # the slot, emptied
                # v0.22: where the frames go, in the recordings' area: REC_OFFSET + 512 u,
                # u = bits 8..23 of the channel word (the ColdFire's allocation); and
                # never past the pool's end
                p.ld(6, cmd + 12)
                p.lsh(6, 6, -8)
                p.iconst(12, 0xFFFF)
                p.iop(6, 6, "AND", 12)
                p.iconst(12, (SM.REC_BYTES - SM.REC_MIN_BYTES) // SM.REC_UNIT)
                p.iop(6, 6, "MIN", 12)
                p.lsh(6, 6, 9)                # x 512 bytes
                p.st(C["tmp"], 6)             # the offset into the area
                p.iconst(12, SM.REC_BYTES)
                p.ipass(13, 6)
                p.iop(7, 12, "-", 13)         # the room left, bytes
                p.lsh(7, 7, -1)               # .. as int16 frames
                p.ld(4, cmd + 20)
                p.iconst(12, 0x00FFFFFF)
                p.iop(8, 4, "AND", 12)        # frames: 32 .. the room, the DT2's 66 s at most
                p.iconst(12, 32)
                p.iop(8, 8, "MAX", 12)
                p.iconst(12, SM.REC_FRAMES)
                p.iop(8, 8, "MIN", 12)
                p.iop(8, 8, "MIN", 7)
                p.st(C["rmax"], 8)
                p.ld(6, C["tmp"])
                p.iconst(13, L.pool + SM.REC_OFFSET)
                p.iop(6, 13, "+", 6)
                p.st(C["rbase"], 6)
                p.lsh(5, 4, -24)              # dest: the slot, 0 .. POOL_SLOTS - 2 (SAMP 1..),
                p.iconst(12, SM.BUF_SLOT0)    # or v0.44 a buffer half BUF_SLOT0.. (its entry in
                                              # the buffer directory: address, frames, steps)

                def pool_dest():
                    p.iconst(12, SM.POOL_SLOTS - 2)
                    p.iop(5, 5, "MIN", 12)
                    p.lsh(5, 5, 4)
                    p.iconst(13, L.pool + 8)
                    p.iop(5, 13, "+", 5)
                    p.st(C["rent"], 5)
                    p.seti(1, 5)
                    p.sti(0, 1, 6)            # address
                    p.iconst(7, 0)
                    p.sti(1, 1, 7)            # frames: none yet
                    p.fconst(7, 1.0)
                    p.sti(2, 1, 7)            # rate 1
                    p.iconst(7, SM.FMT_I16)
                    p.sti(3, 1, 7)

                def buf_dest():
                    p.iconst(12, SM.BUF_SLOT0 + SM.BUF_HALVES - 1)
                    p.iop(5, 5, "MIN", 12)
                    p.iconst(12, -SM.BUF_SLOT0)
                    p.iop(5, 12, "+", 5)
                    p.lsh(7, 5, 3)
                    p.lsh(5, 5, 2)
                    p.ipass(12, 7)
                    p.iop(5, 12, "+", 5)      # x 12
                    p.iconst(13, L.pool + SM.BUF_DIR)
                    p.iop(5, 13, "+", 5)
                    p.st(C["rent"], 5)
                    p.seti(1, 5)
                    p.sti(0, 1, 6)            # address
                    p.iconst(7, 0)
                    p.sti(1, 1, 7)            # frames: none yet
                    p.ld(7, cmd + 16)         # the take's steps: the threshold word's bits 16..30
                    p.lsh(7, 7, -16)
                    p.iconst(12, 0x7FFF)
                    p.iop(7, 7, "AND", 12)

                    def main_take():          # RIFT v0.14: a FLEX take (GAIN set) of MAIN or IN: marked
                        p.ld(8, SM.REC_GAIN)
                        p.ifz(8, "NE", lambda: (p.iconst(12, SM.MAIN_MARK), p.iop(7, 7, "OR", 12)))
                    p.ld(8, C["rsrc"])
                    p.iconst(12, 2)
                    p.if_(8, "LT", 12, main_take, kind="i")
                    p.sti(2, 1, 7)
                p.if_(5, "GE", 12, buf_dest, pool_dest, kind="i")
                p.iconst(7, 0)
                p.st(C["rpos"], 7)
                p.iconst(7, state)
                p.st(C["rst"], 7)
            return body
        p.iconst(12, SM.CMD_ARM)

        def arm():
            start(1)()
            p.iconst(7, 0)
            p.st(C["rmode"], 7)
            # v0.38: THRES 0 (the ColdFire sends its floor, 33, under REC_AUTO_BELOW) arms on
            # the first sound above the source's own noise (rmode 2, armed() below): rthr
            # becomes that noise's level x REC_AUTO_MARGIN, learnt from the blocks after ARM;
            # 1.0 for the first block, so it never starts on the block it learns from
            p.ld(4, cmd + 16)
            p.iconst(12, REC_AUTO_BELOW)
            # (v0.39: 0.0, the loudest block's level gathered over REC_AUTO_LEARN blocks)
            p.if_(4, "LT", 12, lambda: (p.iconst(7, 2), p.st(C["rmode"], 7),
                                        p.fconst(5, 0.0), p.st(C["rthr"], 5)), kind="i")
        p.if_(2, "EQ", 12, arm, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_ARM_PLAY)
        p.if_(2, "EQ", 12, lambda: (start(1)(), p.iconst(7, 1), p.st(C["rmode"], 7)), kind="i")
        if PLAY_GO:                           # 2026-12-19 (the owner, Q-R-29): rec.c's CMD_GO on PLAY's press: a take
            def go():                         # armed on R.STRT PLAY (rst 1, rmode 1) starts now, as on_play's first note
                p.ld(3, C["rst"])
                p.iconst(12, 1)

                def armed_play():
                    p.ld(7, C["rmode"])
                    p.if_(7, "EQ", 12, lambda: (p.iconst(0, 2), p.st(C["rst"], 0)), kind="i")
                p.if_(3, "EQ", 12, armed_play, kind="i")
            p.ld(2, cmd + 4)
            p.iconst(12, SM.CMD_GO)
            p.if_(2, "EQ", 12, go, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_NOW)
        p.if_(2, "EQ", 12, start(2), kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_STOP)

        def stop():
            p.ld(3, C["rst"])
            p.iconst(12, 1)
            p.if_(3, "EQ", 12, lambda: (p.iconst(7, 0), p.st(C["rst"], 7)), kind="i")
            p.ld(3, C["rst"])
            p.iconst(12, 2)
            p.if_(3, "EQ", 12, lambda: (p.iconst(7, 3), p.st(C["rst"], 7)), kind="i")
        p.if_(2, "EQ", 12, stop, kind="i")

        # v0.48 (a tester: THRES changed while armed did nothing until re-armed): MONITOR,
        # which the ColdFire now sends when THRES moves while armed, has set rthr from its
        # threshold word (settings(), above); an armed take on a threshold (rmode 0, or 2..:
        # THRES 0's learning) takes the new one's rule as ARM sets it: under REC_AUTO_BELOW,
        # THRES 0 (learn the noise again from 0.0), else that level. R.STRT PLAY (rmode 1)
        # is left as it is
        def retune():
            p.ld(3, C["rst"])
            p.iconst(12, 1)

            def armed_now():
                p.ld(7, C["rmode"])
                p.iconst(12, 1)

                def rule():
                    p.ld(4, cmd + 16)
                    p.iconst(12, REC_AUTO_BELOW)
                    p.if_(4, "LT", 12, lambda: (p.iconst(7, 2), p.st(C["rmode"], 7),
                                                p.fconst(5, 0.0), p.st(C["rthr"], 5)),
                          lambda: (p.iconst(7, 0), p.st(C["rmode"], 7)), kind="i")
                p.if_(7, "NE", 12, rule, kind="i")
            p.if_(3, "EQ", 12, armed_now, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_MONITOR)
        p.if_(2, "EQ", 12, retune, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_SEND)

        def send():                           # v0.16: pool words back over the TDM link
            K = LK
            p.ld(4, cmd + 8)
            p.st(K["spos"], 4)
            p.ld(5, cmd + 12)
            p.ipass(12, 4)
            p.iop(5, 12, "+", 5)
            p.iconst(12, SM.POOL_WORDS)
            p.iop(5, 5, "MIN", 12)
            p.st(K["send"], 5)
            p.iconst(6, 1)
            p.st(K["sbusy"], 6)
        p.if_(2, "EQ", 12, send, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_VERIFY)

        def verify():                         # v0.16: a word range's sums, a chunk a block
            K = LK
            p.ld(4, cmd + 8)
            p.st(K["vpos"], 4)
            p.ld(5, cmd + 12)
            p.ipass(12, 4)
            p.iop(5, 12, "+", 5)
            p.iconst(12, SM.POOL_WORDS)
            p.iop(5, 5, "MIN", 12)
            p.st(K["vend"], 5)
            p.iconst(6, 0)
            p.st(K["vsum"], 6)
            p.st(K["vsum2"], 6)
            p.st(K["vdone"], 6)
            p.st(K["vmode"], 6)
            p.ld(6, cmd)                      # its own sequence, for vdone
            p.st(K["vseq"], 6)
        p.if_(2, "EQ", 12, verify, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_SCAN)

        def scan():                           # v0.34: non-finite words in [src, src + 4 chan)
            K = LK
            p.ld(4, cmd + 8)                  # the address itself (any memory), 4-aligned
            p.iconst(12, -4)
            p.iop(4, 4, "AND", 12)
            p.st(K["vpos"], 4)
            p.st(K["vstart"], 4)
            p.ld(5, cmd + 12)
            p.iconst(12, 0)
            p.iop(5, 5, "MAX", 12)
            p.iconst(12, 1 << 20)             # at most 4 MB a scan
            p.iop(5, 5, "MIN", 12)
            p.lsh(5, 5, 2)
            p.ipass(12, 4)
            p.iop(5, 12, "+", 5)
            p.st(K["vend"], 5)
            p.iconst(6, 0)
            p.st(K["vsum"], 6)
            p.st(K["vdone"], 6)
            p.iconst(6, SM.SCAN_NONE)
            p.st(K["vsum2"], 6)
            p.iconst(6, 1)
            p.st(K["vmode"], 6)
            p.ld(6, cmd)
            p.st(K["vseq"], 6)
        p.if_(2, "EQ", 12, scan, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_PROBE)

        def probe_start():                    # v0.22: the RAM check, from its first word
            p.iconst(6, 1)
            p.st(C["pph"], 6)
            p.iconst(6, 0)
            p.st(C["pix"], 6)
            p.st(C["pbad"], 6)
            p.iconst(6, 3)
            p.st(C["pres"], 6)
        p.if_(2, "EQ", 12, probe_start, kind="i")
        p.ld(2, cmd + 4)
        p.iconst(12, SM.CMD_PREVIEW)

        def preview():                        # v0.25: frames [first, end) of the slot, to pvmix
            p.ld(5, cmd + 8)

            def of_slot():
                p.iconst(12, 0)
                p.iop(5, 5, "MAX", 12)
                p.iconst(12, SM.POOL_SLOTS - 1)
                p.iop(5, 5, "MIN", 12)
                p.lsh(5, 5, 4)
                p.iconst(13, L.pool + 8)
                p.iop(5, 13, "+", 5)
                p.seti(1, 5)
                if PREVIEW_CHECK:
                    # 0.62-t3 (DN2 mk2's Q-D-28 / its audit F26, v1.04): the entry went to pvmix unchecked: a
                    # stale, half-written or garbage entry set the preview reading DDR at an arbitrary address
                    # (as int16, at full scale: loud). Now entry_check, as playback's (v0.33): a bad entry
                    # previews nothing. (RIFT has one pool page, no banks: mk2's other half does not apply)
                    p.ldi(8, 3, 1)            # its format word
                    p.ldi(6, 1, 1)            # its frames
                    p.ldi(5, 0, 1)            # their address
                    entry_check(p, L)         # bad: address, frames and format all 0 (clobbers R9..R13)
                    p.ipass(7, 6)             # their count
                    p.ipass(6, 5)             # the frames' address
                else:
                    p.ldi(6, 0, 1)            # the frames' address
                    p.ldi(7, 1, 1)            # their count
                p.ld(8, cmd + 12)             # first
                p.ld(9, cmd + 16)             # end

            def at_offset():                  # v0.33: +DRIVE's preview, sent to a free stretch
                p.ld(6, cmd + 12)             # of the pool: its offset, its frames; from 0
                p.iconst(12, SM.DATA_OFFSET)
                p.iop(6, 6, "MAX", 12)
                p.iconst(12, SM.POOL_BYTES - PREVIEW_BYTES)
                p.iop(6, 6, "MIN", 12)
                p.iconst(12, -2)
                p.iop(6, 6, "AND", 12)
                p.iconst(13, L.pool)
                p.iop(6, 13, "+", 6)
                p.ld(7, cmd + 16)
                p.iconst(12, PREVIEW_BYTES // 2)
                p.iop(7, 7, "MIN", 12)
                p.iconst(12, 0)
                p.iop(7, 7, "MAX", 12)
                p.iconst(8, 0)                # the window: [0, count)
                p.ipass(9, 7)
            p.iconst(12, PREVIEW_AT)
            p.if_(5, "EQ", 12, at_offset, of_slot, kind="i")
            p.iconst(12, -2)                  # first, on a word
            p.iop(8, 8, "AND", 12)
            p.iop(9, 9, "MIN", 7)             # end, at most the count
            p.iop(9, 9, "-", 8)
            p.iconst(12, 0)
            p.iop(9, 9, "MAX", 12)            # none if end <= first
            p.lsh(9, 9, -1)                   # words, two frames each
            p.lsh(8, 8, 1)
            p.iop(6, 8, "+", 6)
            p.st(C["pva"], 6)
            p.st(C["pvn"], 9)
            p.st(C["pvl0"], 6)                # v0.30: where it starts again if it loops
            p.ld(8, cmd + 20)                 # (the command's last word: nonzero, loop)
            p.ifz(8, "NE", lambda: (p.iconst(12, PV_LOOP), p.iop(9, 9, "OR", 12)))
            p.st(C["pvln"], 9)
        p.if_(2, "EQ", 12, preview, kind="i")
    p.e("COMP(R0, R1);")
    p._branch(lambda: p.r[0] != p.r[1], "NE", new_command, None)

    # the source's block, mono, staged as floats; and its peak (for the meter)
    p.fconst(0, 0.0)
    p.st(C["rpk"], 0)
    p.ld(8, C["rsrc"])                        # its L (R at + 0x80)
    p.iconst(9, SM.IN_BUF)
    p.iconst(12, 1)
    p.if_(8, "EQ", 12, lambda: p.iconst(9, SM.MAIN_TAP), kind="i")    # v0.37: the tap, not MIX_BUF
    p.iconst(12, 2)

    def track():
        # v0.22: track t's audio is bucket t of the buffer 0x1c244d fills. The routing
        # halves (TRK_ROUTE + 2v) say which TRACK each DSP voice v plays: 0x1c244d sums
        # voice v into bucket route[v]. v0.15..v0.21 read bucket route[t], which is track
        # t's bucket only while voice t belongs to track t (the owner's v0.21 report: a
        # silent track's meter moved, recordings of a track were another's or silence).
        p.ld(8, C["rsrc"])
        p.iconst(12, -2)
        p.iop(8, 12, "+", 8)                  # t
        p.iconst(12, 15)
        p.iop(8, 8, "MIN", 12)
        p.lsh(10, 8, 8)                       # 0x100 a bucket
        p.iconst(12, SM.TRK_BUF)
        p.iop(9, 12, "+", 10)
    p.if_(8, "GE", 12, track, kind="i")

    p.ld(8, C["rsrc"])
    p.iconst(12, SM.SRC_BUS)                  # RIFT v0.17: BUS, the sum fascia.asm made last block
    p.if_(8, "EQ", 12, lambda: p.iconst(9, SM.BUS_BLK), kind="i")
    p.st(C["a"], 9)
    p.iconst(6, 0)
    p.st(C["x"], 6)

    def frame():
        p.ld(6, C["x"])
        p.lsh(7, 6, 2)
        p.ld(9, C["a"])
        p.ipass(12, 9)
        p.iop(9, 12, "+", 7)
        p.seti(1, 9)
        p.ldi(3, 0, 1)                        # L
        p.ldi(4, 32, 1)                       # R
        p.ld(8, C["rchan"])
        p.iconst(12, 1)
        p.if_(8, "EQ", 12, lambda: p.fpass(4, 3), kind="i")
        p.iconst(12, 2)
        p.if_(8, "EQ", 12, lambda: p.fpass(3, 4), kind="i")
        p.fop(3, 3, "+", 4)
        p.fconst(12, 0.5)
        p.fop(3, 3, "*", 12)                  # mono
        p.ld(8, C["rsrc"])
        p.iconst(12, 2)
        p.if_(8, "GE", 12, lambda: (p.fconst(12, 1.0 / SM.TRK_GAIN), p.fop(3, 3, "*", 12)),
              kind="i")                       # a track's slot carries it x TRK_GAIN

        def gained():                         # v0.50: a FLEX take's GAIN (settings()), and a track's
            p.ld(12, SM.REC_GAIN + 4)         # unity: x TRK_UNITY, the sample voice's -21.9 dB
            p.fop(3, 3, "*", 12)              # at its defaults made up
            p.ld(8, C["rsrc"])
            p.iconst(12, 2)
            p.if_(8, "GE", 12, lambda: (p.fconst(12, SM.TRK_UNITY * 10.0 ** (SM.TRK_HW_DB / 20.0)),
                                        p.fop(3, 3, "*", 12)), kind="i")   # v0.63: + TRK_HW_DB (the unit's)
        p.ld(8, SM.REC_GAIN)
        p.ifz(8, "NE", gained)
        p.fconst(12, 0.999969)
        p.fop(3, 3, "MIN", 12)
        p.fconst(12, -1.0)
        p.fop(3, 3, "MAX", 12)
        p.ld(5, C["rpk"])                     # the block's peak
        p.fconst(12, 0.0)
        p.fop(6, 12, "-", 3)
        p.fop(6, 6, "MAX", 3)
        p.fop(5, 5, "MAX", 6)
        p.st(C["rpk"], 5)
        p.ld(6, C["x"])
        p.lsh(7, 6, 2)
        p.iconst(12, SM.REC_STAGE)
        p.iop(7, 12, "+", 7)
        p.seti(1, 7)
        p.sti(0, 1, 3)                        # staged as floats
        p.iconst(12, 1)
        p.iop(6, 12, "+", 6)
        p.st(C["x"], 6)
    if REC_REGS:
        # the choices made once, a factor not wanted being 1.0 (x * 1.0 is x): the same product in the same order
        p.ld(9, C["a"])
        p.ipass(10, 9)
        p.iconst(12, 128)
        p.iop(10, 10, "+", 12)                # R9 the left block, R10 the right
        p.ld(8, C["rchan"])
        p.iconst(12, 1)
        p.if_(8, "EQ", 12, lambda: p.ipass(10, 9), kind="i")
        p.iconst(12, 2)
        p.if_(8, "EQ", 12, lambda: p.ipass(9, 10), kind="i")
        p.seti(1, 9)
        p.seti(2, 10)                         # (I2, not I0: stock's L0 may stand, and a stepped I0 would wrap in it)
        p.iconst(12, SM.REC_STAGE)
        p.seti(4, 12)
        p.fconst(1, 1.0)                      # a track's slot carries it x TRK_GAIN
        p.fconst(2, 1.0)                      # GAIN
        p.fconst(7, 1.0)                      # and a track's unity with it
        p.ld(8, C["rsrc"])
        p.iconst(12, 2)
        p.if_(8, "GE", 12, lambda: p.fconst(1, 1.0 / SM.TRK_GAIN), kind="i")

        def gains():
            p.ld(2, SM.REC_GAIN + 4)
            p.if_(8, "GE", 12, lambda: p.fconst(7, SM.TRK_UNITY * 10.0 ** (SM.TRK_HW_DB / 20.0)), kind="i")
        p.ld(9, SM.REC_GAIN)
        p.ifz(9, "NE", gains)
        p.fconst(0, 0.5)
        p.fconst(8, 0.999969)
        p.fconst(9, -1.0)
        p.fconst(13, 0.0)
        p.ld(5, C["rpk"])

        def fast():
            p.ldpost(3, 1)
            p.ldpost(4, 2)
            p.fop(3, 3, "+", 4)
            p.fop(3, 3, "*", 0)               # mono
            p.fop(3, 3, "*", 1)
            p.fop(3, 3, "*", 2)
            p.fop(3, 3, "*", 7)
            p.fop(3, 3, "MIN", 8)
            p.fop(3, 3, "MAX", 9)
            p.fop(6, 13, "-", 3)
            p.fop(6, 6, "MAX", 3)
            p.fop(5, 5, "MAX", 6)
            p.stpost(4, 3)
        p.loop_r(10, 32, fast, one=11)
        p.st(C["rpk"], 5)
    else:
        p.loop(C["n"], 32, frame)

    p.ld(1, C["rst"])
    p.iconst(12, 1)

    def armed():
        p.ld(7, C["rmode"])

        def on_thres():                       # the peak exceeds the threshold: record (v0.38:
            p.ld(5, C["rpk"])                 # "exceeds", the DT2 manual's word; was reaches)
            p.ld(6, C["rthr"])
            p.if_(5, "GT", 6, lambda: (p.iconst(0, 2), p.st(C["rst"], 0)))

        def on_auto():                        # v0.38, THRES 0: the first sound above the noise
            # v0.39: learning (rmode 2 .. 2 + REC_AUTO_LEARN - 1): rthr gathers the loudest
            # block x REC_AUTO_MARGIN, and nothing starts
            def learn():
                p.ld(5, C["rpk"])
                p.fconst(12, REC_AUTO_MARGIN)
                p.fop(5, 5, "*", 12)
                p.ld(6, C["rthr"])
                p.fop(6, 6, "MAX", 5)
                p.fconst(12, REC_AUTO_FLOOR)
                p.fop(6, 6, "MAX", 12)        # never under the -60 dB floor (v0.30)
                p.st(C["rthr"], 6)
                p.ld(7, C["rmode"])
                p.iconst(12, 1)
                p.iop(7, 12, "+", 7)
                p.st(C["rmode"], 7)

            # learnt: the peak exceeds it, the take starts; else it follows the noise: up by
            # REC_AUTO_RISE a block at most, down by REC_AUTO_FALL a block at most, toward
            # REC_AUTO_MARGIN x this block's peak; never under the -60 dB floor
            def follow():
                on_thres()
                p.ld(5, C["rpk"])
                p.fconst(12, REC_AUTO_MARGIN)
                p.fop(5, 5, "*", 12)
                p.ld(6, C["rthr"])
                p.fconst(12, REC_AUTO_FALL)
                p.fop(8, 6, "*", 12)
                p.fop(5, 5, "MAX", 8)         # not lower than a block's fall
                p.fconst(12, REC_AUTO_RISE)
                p.fop(6, 6, "*", 12)
                p.fconst(12, REC_AUTO_EPS)
                p.fop(6, 6, "+", 12)
                p.fop(6, 6, "MIN", 5)         # not higher than a block's rise
                p.fconst(12, REC_AUTO_FLOOR)
                p.fop(6, 6, "MAX", 12)
                p.st(C["rthr"], 6)
            p.ld(7, C["rmode"])
            p.iconst(12, 2 + REC_AUTO_LEARN)
            p.if_(7, "LT", 12, learn, follow, kind="i")

        def on_play():                        # R.STRT PLAY: the first note any track plays
            p.ld(5, PP.TRIG_WORD)
            p.lsh(5, 5, -16)
            p.ifz(5, "NE", lambda: (p.iconst(0, 2), p.st(C["rst"], 0)))
        p.iconst(12, 2)
        p.if_(7, "GE", 12, on_auto, lambda: p.ifz(7, "EQ", on_thres, on_play), kind="i")
    p.if_(1, "EQ", 12, armed, kind="i")
    p.ld(1, C["rst"])
    p.iconst(12, 2)

    def record():                             # 32 frames as int16, two a word
        p.ld(5, C["rpos"])
        p.lsh(5, 5, 1)
        p.ld(6, C["rbase"])
        p.ipass(12, 6)
        p.iop(5, 12, "+", 5)
        p.seti(4, 5)
        p.iconst(6, 0)
        p.st(C["x"], 6)

        def pair():
            p.ld(6, C["x"])
            p.lsh(7, 6, 3)
            p.iconst(12, SM.REC_STAGE)
            p.iop(7, 12, "+", 7)
            p.seti(1, 7)
            p.ldi(3, 0, 1)
            p.ldi(4, 1, 1)
            p.fconst(12, 32768.0)
            p.fop(3, 3, "*", 12)
            p.fop(4, 4, "*", 12)
            p.trunc(8, 3)
            p.trunc(9, 4)
            p.iconst(12, 0xFFFF)
            p.iop(8, 8, "AND", 12)
            p.lsh(9, 9, 16)
            p.ipass(12, 9)
            p.iop(8, 12, "+", 8)
            p.stpost(4, 8)
            p.iconst(12, 1)
            p.iop(6, 12, "+", 6)
            p.st(C["x"], 6)
        p.loop(C["n"], 16, pair)
        p.ld(5, C["rpos"])
        p.iconst(12, 32)
        p.iop(5, 12, "+", 5)
        p.st(C["rpos"], 5)
        p.ld(6, C["rent"])
        p.seti(1, 6)
        p.sti(1, 1, 5)                        # the slot plays what is there
        p.ld(6, C["rmax"])
        p.if_(5, "GE", 6, lambda: (p.iconst(0, 3), p.st(C["rst"], 0)), kind="i")
    p.if_(1, "EQ", 12, record, kind="i")
    status(p, L)


LK = {w: SM.LINK_DM + 4 * k for k, w in enumerate(SM.LINK_WORDS)}


def tdm_rx(p: Prog, L: Layout) -> None:
    """The fast link in (v0.16, dnfw.sampler.machines): the ColdFire's packet in slots 8..15
    of the TDM receive page the engine read this block. 256 units of 16 bits, each under
    the tag byte in either justification: MAGIC, sequence, a word offset (low, high), 248
    units of data (124 words, low half first), the count of words, two spare, a check
    (0x1D0F + the 255 before it). A packet that checks out, whose words lie in the pool,
    either clear of the command block or within it from its start (v0.20: the commands
    come this way too; the frame's words are the DSP's routing, never ours), is written;
    anything else -- stock's zeros included -- writes nothing."""
    K = LK
    p.ld(0, SM.TDM_PAGE)
    p.iconst(12, 1)
    p.iop(0, 0, "AND", 12)
    p.lsh(0, 0, 11)
    p.iconst(12, SM.TDM_RX + 32)              # slot 8 of frame 0
    p.iop(0, 12, "+", 0)
    p.st(K["pg"], 0)

    def unit(d):
        """Rd = the unit at C(a) (an address), or K['bad'] set. Clobbers R1..R3, R12, I1."""
        p.ld(1, K["a"])
        p.seti(1, 1)
        p.ldi(1, 0, 1)
        p.lsh(2, 1, -24)
        p.iconst(12, SM.TDM_TAG)

        def high():
            p.lsh(d, 1, -8)
        def low():
            p.lsh(2, 1, -16)
            p.iconst(12, 0xFF)
            p.iop(2, 2, "AND", 12)
            p.iconst(12, SM.TDM_TAG)
            p.if_(2, "EQ", 12, lambda: p.ipass(d, 1),
                  lambda: (p.iconst(3, 1), p.st(K["bad"], 3)), kind="i")
        p.if_(2, "EQ", 12, high, low, kind="i")
        p.iconst(12, 0xFFFF)
        p.iop(d, d, "AND", 12)

    p.iconst(0, 0)
    p.st(K["bad"], 0)
    p.ld(0, K["pg"])
    p.st(K["a"], 0)
    unit(4)
    p.ld(0, K["bad"])
    p.iconst(12, SM.RX_MAGIC)

    def packet():
        # every unit into the buffer, and the sum of the first 255
        p.iconst(0, SM.LINK_SEED)
        p.st(K["sum"], 0)
        p.iconst(0, 0)
        p.st(K["u"], 0)

        def each():
            p.ld(0, K["u"])                   # its address: page + 64 (u >> 3) + 4 (u & 7)
            p.lsh(1, 0, -3)
            p.lsh(1, 1, 6)
            p.iconst(12, 7)
            p.iop(2, 0, "AND", 12)
            p.lsh(2, 2, 2)
            p.ld(3, K["pg"])
            p.ipass(12, 3)
            p.iop(3, 12, "+", 1)
            p.ipass(12, 3)
            p.iop(3, 12, "+", 2)
            p.st(K["a"], 3)
            unit(4)
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, SM.LINK_BUF)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.sti(0, 1, 4)
            p.iconst(12, SM.RX_UNITS - 1)
            p.e("COMP(R0, R12);")

            def add():
                p.ld(5, K["sum"])
                p.ipass(12, 5)
                p.iop(5, 12, "+", 4)
                p.st(K["sum"], 5)
            p._branch(lambda: s32(p.r[0]) < s32(p.r[12]), "LT", add, None)
            p.ld(0, K["u"])
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], SM.RX_UNITS, each)
        p.ld(0, K["bad"])

        def tagged():
            p.ld(5, K["sum"])
            p.iconst(12, 0xFFFF)
            p.iop(5, 5, "AND", 12)
            p.ld(6, SM.LINK_BUF + 4 * 255)
            p.e("COMP(R5, R6);")

            def checked():
                p.ld(7, SM.LINK_BUF + 4 * 252)    # count
                p.iconst(12, SM.RX_WORDS)
                p.e("COMP(R7, R12);")

                def counted():
                    p.ld(8, SM.LINK_BUF + 4 * 3)  # the offset, words
                    p.lsh(8, 8, 16)
                    p.ld(9, SM.LINK_BUF + 4 * 2)
                    p.ipass(12, 8)
                    p.iop(8, 12, "+", 9)
                    p.st(K["off"], 8)
                    p.ld(7, SM.LINK_BUF + 4 * 252)
                    p.ipass(12, 8)
                    p.iop(9, 12, "+", 7)          # its end
                    # anywhere in the pool: wholly before the command block, wholly after
                    # it, or (v0.20, the recorder's commands) starting at it and ending
                    # within it; nothing that runs over it from one side
                    lo = SM.CMD_OFFSET // 4
                    hi = SM.CMD_OFFSET // 4 + 6
                    top = SM.POOL_WORDS
                    p.iconst(12, lo)
                    p.e("COMP(R9, R12);")

                    def write():
                        p.ld(8, K["off"])
                        p.lsh(8, 8, 2)
                        p.iconst(12, L.pool)
                        p.iop(8, 12, "+", 8)
                        p.seti(4, 8)
                        p.ld(0, SM.LINK_BUF + 4 * 252)
                        p.st(K["cnt"], 0)
                        p.iconst(0, SM.LINK_BUF + 16)
                        p.st(K["a"], 0)

                        def word():
                            p.ld(0, K["a"])
                            p.seti(1, 0)
                            p.ldi(5, 0, 1)
                            p.ldi(6, 1, 1)
                            p.lsh(6, 6, 16)
                            p.ipass(12, 6)
                            p.iop(5, 12, "+", 5)
                            p.ld(7, K["cnt"])
                            p.ifz(7, "GT", lambda: p.stpost(4, 5))
                            p.ld(7, K["cnt"])
                            p.iconst(12, -1)
                            p.iop(7, 12, "+", 7)
                            p.st(K["cnt"], 7)
                            p.iconst(12, 8)
                            p.iop(0, 12, "+", 0)
                            p.st(K["a"], 0)
                        p.loop(K["w"], SM.RX_WORDS, word)
                        p.ld(0, K["good"])
                        p.iconst(12, 1)
                        p.iop(0, 12, "+", 0)
                        p.st(K["good"], 0)
                        p.ld(0, SM.LINK_BUF + 4)
                        p.st(K["lseq"], 0)

                    def above():
                        p.ld(8, K["off"])
                        p.iconst(12, hi)
                        p.e("COMP(R8, R12);")

                        def below_top():
                            p.iconst(12, top)
                            p.e("COMP(R9, R12);")
                            p._branch(lambda: s32(p.r[9]) <= s32(p.r[12]), "LE", write, None)

                        def command():            # v0.20: exactly the command block's words
                            p.iconst(12, lo)
                            p.e("COMP(R8, R12);")

                            def at_lo():
                                p.iconst(12, hi)
                                p.e("COMP(R9, R12);")
                                p._branch(lambda: s32(p.r[9]) <= s32(p.r[12]), "LE", write, None)
                            p._branch(lambda: p.r[8] == p.r[12], "EQ", at_lo, None)
                        p._branch(lambda: s32(p.r[8]) >= s32(p.r[12]), "GE", below_top, command)
                    p._branch(lambda: s32(p.r[9]) <= s32(p.r[12]), "LE", write, above)
                p._branch(lambda: s32(p.r[7]) <= s32(p.r[12]), "LE", counted, None)

            def failed():
                p.ld(0, K["nbad"])
                p.iconst(12, 1)
                p.iop(0, 12, "+", 0)
                p.st(K["nbad"], 0)
            p._branch(lambda: p.r[5] == p.r[6], "EQ", checked, failed)
        p.ifz(0, "EQ", tagged)
    # the first unit decides: our MAGIC (stock's zeros are not tagged)
    p.ifz(0, "EQ", lambda: (p.iconst(12, SM.RX_MAGIC), p.if_(4, "EQ", 12, packet, kind="i")))


def probe(p: Prog, L: Layout) -> None:
    """v0.22, the RAM check (CMD_PROBE, dnfw.sampler.machines.PROBE_*): PROBE_STEP words a
    block of four phases -- fill the low area, fill the high one, check the low, check the
    high -- then pres = 1 (every word as written) or 2. A phase or index out of range (the
    words as the DSP's memory holds them before any check) stops it, writing nothing."""
    C = L.C
    n = SM.PROBE_BYTES // 4
    p.ld(0, C["pph"])

    def stop():                               # out of range: stop, writing nothing
        p.iconst(6, 0)
        p.st(C["pph"], 6)

    def work():
        for ph, base, pat, check in ((1, SM.PROBE_LO, SM.PROBE_PAT[0], False),
                                     (2, SM.PROBE_HI, SM.PROBE_PAT[1], False),
                                     (3, SM.PROBE_LO, SM.PROBE_PAT[0], True),
                                     (4, SM.PROBE_HI, SM.PROBE_PAT[1], True)):
            def phase(base=base, pat=pat, check=check):
                p.ld(8, C["pix"])
                p.lsh(6, 8, 2)
                p.iconst(12, L.pool + base)
                p.iop(6, 12, "+", 6)
                p.seti(4, 6)

                def word():
                    p.ld(8, C["pix"])
                    p.iconst(9, pat)
                    p.iop(7, 8, "+", 9)               # word i: i + the pattern
                    if check:
                        p.ldpost(5, 4)

                        def wrong():
                            p.ld(10, C["pbad"])
                            p.iconst(11, 1)
                            p.iop(10, 10, "+", 11)
                            p.st(C["pbad"], 10)
                        p.if_(5, "NE", 7, wrong, kind="i")
                    else:
                        p.stpost(4, 7)
                    p.ld(8, C["pix"])
                    p.iconst(9, 1)
                    p.iop(8, 8, "+", 9)
                    p.st(C["pix"], 8)
                p.loop(C["pcnt"], SM.PROBE_STEP, word)
            p.ld(0, C["pph"])
            p.iconst(12, ph)
            p.if_(0, "EQ", 12, phase, kind="i")
        # the phase's end: on to the next; after the fourth, the verdict
        p.ld(8, C["pix"])
        p.iconst(12, n)

        def next_phase():
            p.iconst(6, 0)
            p.st(C["pix"], 6)
            p.ld(8, C["pph"])
            p.iconst(9, 1)
            p.iop(8, 8, "+", 9)
            p.st(C["pph"], 8)
            p.iconst(12, 5)

            def verdict():
                p.iconst(6, 0)
                p.st(C["pph"], 6)
                p.ld(5, C["pbad"])
                p.iconst(6, 1)
                p.ifz(5, "NE", lambda: p.iconst(6, 2))
                p.st(C["pres"], 6)
            p.if_(8, "EQ", 12, verdict, kind="i")
        p.if_(8, "GE", 12, next_phase, kind="i")

    def running():
        p.ld(8, C["pix"])
        p.iconst(12, 0)

        def nonneg():
            p.iconst(13, n - SM.PROBE_STEP)

            def below():
                p.ld(0, C["pph"])
                p.iconst(12, 4)
                p.if_(0, "LE", 12, work, stop, kind="i")
            p.if_(8, "LE", 13, below, stop, kind="i")
        p.if_(8, "GE", 12, nonneg, stop, kind="i")
    p.ifz(0, "NE", running)


def tdm_tx(p: Prog, L: Layout) -> None:
    """The fast link out (v0.16): while a SEND is running, the next 29 pool words in slots
    14..15 of the TDM transmit page this block (64 units: MAGIC, sequence, the word
    offset, 58 units of data, the count, a check), each as TAG << 24 | v << 8. v0.25:
    idle, the voices' play positions instead (POS_MAGIC, then a unit a track: POS_NONE, or
    the position as a fraction of the sample x POS_ONE; zeros; the check), which the
    ColdFire draws as the sample pages' playhead."""
    K = LK
    p.ld(0, SM.TDM_PAGE)
    p.iconst(12, 1)
    p.iop(0, 0, "AND", 12)
    p.lsh(0, 0, 11)
    p.iconst(12, SM.TDM_TX + 56)              # slot 14 of frame 0
    p.iop(0, 12, "+", 0)
    p.st(K["pg"], 0)
    p.ld(0, K["sbusy"])

    def idle():                               # v0.25: the play positions
        p.iconst(6, SM.POS_MAGIC)
        p.st(SM.LINK_BUF, 6)
        p.iconst(0, 0)
        p.st(K["u"], 0)

        def track():
            p.ld(0, K["u"])
            p.lsh(1, 0, 7)                    # the track's state: state + 128 t
            p.iconst(12, L.state)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.iconst(5, SM.POS_NONE)
            p.ldi(2, V["on"], 1)
            p.ldi(3, V["frames"], 1)

            def playing():
                p.ldi(4, V["pos"], 1)
                p.iconst(12, 0)
                p.float_(3, 3, 12)
                p.float_(4, 4, 12)
                PM._recip_inline(p, 6, 3, 7)  # F6 = 1 / frames
                p.fop(4, 4, "*", 6)
                p.fconst(12, float(SM.POS_ONE))
                p.fop(4, 4, "*", 12)
                p.fconst(12, 0.0)
                p.fop(4, 4, "MAX", 12)
                p.fconst(12, float(SM.POS_ONE))
                p.fop(4, 4, "MIN", 12)
                p.trunc(5, 4)
            p.ifz(2, "NE", lambda: p.ifz(3, "GT", playing))
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, SM.LINK_BUF + 4)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.sti(0, 1, 5)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], 16, track)
        from ..perc import guard as G          # v0.30: unit 17, the slots the guard skipped since
        p.ld(6, G.SKIPMASK)                    # the last packet (the pages' CPU flag); then cleared
        p.iconst(12, 0xFFFF)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 17, 6)
        p.iconst(6, 0)
        p.st(G.SKIPMASK, 6)
        G.meter(p, SM.LINK_BUF + 4 * 18)       # v0.32: unit 18, the DSP's load (permille)
        # v0.34: units 19..22, the output guard's record (docs/timing-model.md): the slots
        # wiped since the last packet (then cleared), the last one's slot | type << 8,
        # where its memory first held a non-finite word, and the count
        p.ld(6, G.BLOWN_MASK)
        p.iconst(12, 0xFFFF)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 19, 6)
        p.iconst(6, 0)
        p.st(G.BLOWN_MASK, 6)
        p.ld(6, G.BLOWN_INFO)
        p.iconst(12, 0xFFFF)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 20, 6)
        p.ld(6, G.BLOWN_WHERE)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 21, 6)
        p.ld(6, G.BLOWN_COUNT)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 22, 6)
        # RIFT v0.42 (QA's deep read of v0.39, A3): the unit's own timing, for RIFT SETTINGS with FUNC held. Units
        # 23..38 each slot's last cost (its machine's COST word, its stamp dropped) / 4; 39 LIMIT / 16; 40 our
        # entry (MARK - MARK0) / 16; 41 the stock's tail / 16; 42 the worst headroom since the last packet / 16,
        # signed (+ 0x8000), which then starts again from the largest
        p.iconst(0, 0)
        p.st(K["u"], 0)

        # (v0.42's review, B1: the cost word is the slot's machine's: a sample machine's (types 8..13, 17) at
        # COST_SMP, any other walk's at the shared walk's word, its stamp dropped. Until then it read PERC's
        # COST_PERC, which nothing in RIFT writes: TRK 0K on every track.)
        from ..fascia import program as _FP     # noqa: PLC0415  (the walk's layout; imported here, not at the top)
        walk_cost = _FP.layout().cost
        assert tuple(SM.TYPES) == (8, 9, 10, 11, 12, 13, 17), SM.TYPES

        def cost():
            p.ld(9, K["u"])
            p.iop(10, 9, "+", 9)               # 2 u
            PP.half(p, 2, 148, 10)             # the slot's type (half() clobbers R0, R1, R12, I1)
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, walk_cost)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.ldi(8, 0, 1)
            p.iconst(12, G.COST_MASK)
            p.iop(8, 8, "AND", 12)

            def smp_word():
                p.ld(0, K["u"])
                p.lsh(1, 0, 2)
                p.iconst(12, G.COST_SMP)
                p.iop(1, 12, "+", 1)
                p.seti(1, 1)
                p.ldi(8, 0, 1)
                p.iconst(12, G.COST_MASK)
                p.iop(8, 8, "AND", 12)
            p.iconst(11, -8)
            p.iop(11, 11, "+", 2)              # type - 8: 0..5 a sample machine
            p.iconst(12, 6)
            p.if_(11, "LT", 12, lambda: p.ifz(11, "GE", smp_word), kind="i")
            p.iconst(11, 17)
            p.if_(2, "EQ", 11, smp_word, kind="i")
            p.ld(0, K["u"])
            p.lsh(8, 8, -2)
            p.iconst(12, 0xFFFF)
            p.iop(8, 8, "MIN", 12)
            p.iconst(12, SM.LINK_BUF + 4 * 23)
            p.lsh(1, 0, 2)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.sti(0, 1, 8)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], 16, cost)

        def word16(src, unit, sub=None):
            p.ld(8, src)
            if sub is not None:
                p.ld(12, sub)
                p.iop(8, 8, "-", 12)
            p.iconst(12, 0)
            p.iop(8, 8, "MAX", 12)
            p.lsh(8, 8, -4)
            p.iconst(12, 0xFFFF)
            p.iop(8, 8, "MIN", 12)
            p.st(SM.LINK_BUF + 4 * unit, 8)
        word16(G.LIMIT, 39)
        word16(G.MARK, 40, G.MARK0)
        word16(G._fx().TAILX if G._fx() else G.TAIL, 41)      # (0.62-t15: with the send effects that may run: what the limit is made from)
        # (v0.42's review, B2: WORST signed, so a frame past LIMIT reads as its overrun, not 0: unit 42 =
        # WORST / 16 + 0x8000, held in 0x0000..0xFFFE; 0xFFFF: no reading since the last packet)
        p.ld(8, G.WORST)
        p.ash(8, 8, -4)
        p.iconst(12, 0x8000)
        p.iop(8, 12, "+", 8)
        p.iconst(12, 0)
        p.iop(8, 8, "MAX", 12)
        p.iconst(12, 0xFFFF)
        p.iop(8, 8, "MIN", 12)
        p.st(SM.LINK_BUF + 4 * 42, 8)
        p.iconst(6, 0x7FFFFFFF)
        p.st(G.WORST, 6)
        # RIFT v0.51 (the v0.50 review's D-B4): unit 43, the voices the deadline has ended since power-on (KILLS),
        # its low 16 bits, for RIFT SETTINGS with FUNC held
        p.ld(8, G.KILLS)
        p.iconst(12, 0xFFFF)
        p.iop(8, 8, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 43, 8)
        # stabilization (the Stability Auditor's F4): unit 44, the struck notes dropped since power-on (DROPS), low 16 bits
        p.ld(8, G.DROPS)
        p.iconst(12, 0xFFFF)
        p.iop(8, 8, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 44, 8)
        # stabilization (the Stability Auditor's report 11, Ask 3): unit 45, the stock's tail's last reading / 16
        # (guard.TAIL_R1, raw: TAIL is its held peak, eased), so the FUNC line shows the peak and what a frame reads now
        if G.TAIL_RAW:
            word16(G.TAIL_R1, 45)
        p.iconst(0, 46 if G.TAIL_RAW else 45)
        p.st(K["u"], 0)

        def zero():
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, SM.LINK_BUF)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.iconst(6, 0)
            p.sti(0, 1, 6)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], SM.TX_UNITS - 1 - (45 if G.TAIL_RAW else 44), zero)
        _tx_out(p, K)

    def busy():
        # the units: build into the buffer, then write them out tagged
        p.ld(4, K["spos"])
        p.ld(5, K["send"])
        p.ipass(12, 5)
        p.iop(5, 12, "-", 4)                  # what is left
        p.iconst(12, SM.TX_WORDS)
        p.iop(5, 5, "MIN", 12)
        p.st(K["cnt"], 5)
        p.iconst(6, SM.TX_MAGIC)
        p.st(SM.LINK_BUF, 6)
        p.ld(6, K["sseq"])
        p.iconst(12, 0xFFFF)
        p.iop(6, 6, "AND", 12)
        p.st(SM.LINK_BUF + 4, 6)
        p.iop(7, 4, "AND", 12)
        p.st(SM.LINK_BUF + 8, 7)
        p.lsh(7, 4, -16)
        p.st(SM.LINK_BUF + 12, 7)
        p.st(SM.LINK_BUF + 4 * 62, 5)
        p.lsh(8, 4, 2)                        # the words, from pool + 4 spos
        p.iconst(12, L.pool)
        p.iop(8, 12, "+", 8)
        p.st(K["a"], 8)
        p.iconst(0, 0)
        p.st(K["u"], 0)

        def word():
            p.ld(0, K["u"])
            p.ld(8, K["a"])
            p.seti(1, 8)
            p.ldi(5, 0, 1)
            p.ld(7, K["cnt"])
            p.e("COMP(R0, R7);")
            p._branch(lambda: s32(p.r[0]) >= s32(p.r[7]), "GE", lambda: p.iconst(5, 0), None)
            p.lsh(1, 0, 3)
            p.iconst(12, SM.LINK_BUF + 16)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.iconst(12, 0xFFFF)
            p.iop(6, 5, "AND", 12)
            p.sti(0, 1, 6)
            p.lsh(6, 5, -16)
            p.sti(1, 1, 6)
            p.ld(8, K["a"])
            p.iconst(12, 4)
            p.iop(8, 12, "+", 8)
            p.st(K["a"], 8)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], SM.TX_WORDS, word)
        _tx_out(p, K)
        # on
        p.ld(4, K["spos"])
        p.ld(5, K["cnt"])
        p.ipass(12, 4)
        p.iop(4, 12, "+", 5)
        p.st(K["spos"], 4)
        p.ld(6, K["sseq"])
        p.iconst(12, 1)
        p.iop(6, 12, "+", 6)
        p.st(K["sseq"], 6)
        p.ld(5, K["send"])
        p.e("COMP(R4, R5);")
        p._branch(lambda: s32(p.r[4]) >= s32(p.r[5]), "GE",
                  lambda: (p.iconst(6, 0), p.st(K["sbusy"], 6)), None)
    p.ifz(0, "EQ", idle, busy)


# the owner's two-day order, item 3 (2026-12-23): the block's status packet and the recorder's input meter with their counts,
# addresses and factors in registers, the same words written. False: each read back from memory every turn
TX_REGS = True
REC_REGS = True


def _tx_out(p: Prog, K) -> None:
    """LINK_BUF's 64 units: unit 63 the check of the first 63, then each out tagged, unit i
    at frame i >> 1, slot 14 + (i & 1), in this block's page (K['pg'])."""
    if TX_REGS:
        p.iconst(1, SM.LINK_BUF)
        p.seti(1, 1)
        p.iconst(8, SM.LINK_SEED)

        def add():
            p.ldpost(2, 1)
            p.iop(8, 8, "+", 2)
        p.loop_r(10, SM.TX_UNITS - 1, add, one=11)
        p.iconst(12, 0xFFFF)
        p.iop(5, 8, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 63, 5)
        p.iconst(1, SM.LINK_BUF)
        p.seti(1, 1)
        p.ld(9, K["pg"])                      # frame 0's slot 14
        p.iconst(12, SM.TDM_TAG << 24)
        p.iconst(13, 64)                      # a frame on

        def two():
            p.seti(4, 9)
            for _ in range(2):
                p.ldpost(2, 1)
                p.lsh(2, 2, 8)
                p.iop(2, 12, "+", 2)
                p.stpost(4, 2)
            p.iop(9, 9, "+", 13)
        p.loop_r(10, SM.TX_UNITS // 2, two, one=11)
        return
    if True:
        p.iconst(5, SM.LINK_SEED)             # the check
        p.iconst(0, 0)
        p.st(K["u"], 0)

        def sumup():
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, SM.LINK_BUF)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.ldi(2, 0, 1)
            p.ipass(12, 5)
            p.iop(5, 12, "+", 2)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], SM.TX_UNITS - 1, sumup)
        p.iconst(12, 0xFFFF)
        p.iop(5, 5, "AND", 12)
        p.st(SM.LINK_BUF + 4 * 63, 5)
        # out: unit i at frame i >> 1, slot 14 + (i & 1), tagged
        p.iconst(0, 0)
        p.st(K["u"], 0)

        def out():
            p.ld(0, K["u"])
            p.lsh(1, 0, 2)
            p.iconst(12, SM.LINK_BUF)
            p.iop(1, 12, "+", 1)
            p.seti(1, 1)
            p.ldi(2, 0, 1)
            p.lsh(2, 2, 8)
            p.iconst(12, SM.TDM_TAG << 24)
            p.iop(2, 12, "+", 2)
            p.lsh(3, 0, -1)
            p.lsh(3, 3, 6)
            p.iconst(12, 1)
            p.iop(4, 0, "AND", 12)
            p.lsh(4, 4, 2)
            p.ld(5, K["pg"])
            p.ipass(12, 5)
            p.iop(5, 12, "+", 3)
            p.ipass(12, 5)
            p.iop(5, 12, "+", 4)
            p.seti(1, 5)
            p.sti(0, 1, 2)
            p.iconst(12, 1)
            p.iop(0, 12, "+", 0)
            p.st(K["u"], 0)
        p.loop(K["v"], SM.TX_UNITS, out)


def verify_step(p: Prog, L: Layout) -> None:
    """VERIFY's work this block: up to VERIFY_CHUNK words of [vpos, vend) into two sums
    (a += w, b += a, mod 2^32); at the end, vdone = the command's sequence. v0.34, SCAN
    (vmode 1): vpos and vend are byte addresses; vsum counts the words whose exponent is
    all ones, vsum2 keeps the first one's index."""
    K, C = LK, L.C
    p.ld(4, K["vpos"])
    p.ld(5, K["vend"])
    p.e("COMP(R4, R5);")

    def work():
        p.ld(0, K["vmode"])

        def verify_words():
            p.lsh(6, 4, 2)
            p.iconst(12, L.pool)
            p.iop(6, 12, "+", 6)
            p.seti(4, 6)

            def word():
                p.ld(4, K["vpos"])
                p.ld(5, K["vend"])
                p.e("COMP(R4, R5);")

                def add():
                    p.ldpost(6, 4)
                    p.ld(7, K["vsum"])
                    p.ipass(12, 7)
                    p.iop(7, 12, "+", 6)
                    p.st(K["vsum"], 7)
                    p.ld(8, K["vsum2"])
                    p.ipass(12, 8)
                    p.iop(8, 12, "+", 7)
                    p.st(K["vsum2"], 8)
                    p.iconst(12, 1)
                    p.iop(4, 12, "+", 4)
                    p.st(K["vpos"], 4)
                p._branch(lambda: s32(p.r[4]) < s32(p.r[5]), "LT", add, None)
            p.loop(K["v"], SM.VERIFY_CHUNK, word)

        def scan_words():
            p.seti(4, 4)                      # vpos is the address

            def word():
                p.ld(4, K["vpos"])
                p.ld(5, K["vend"])
                p.e("COMP(R4, R5);")

                def look():
                    p.ldpost(6, 4)
                    p.lsh(7, 6, -23)
                    p.iconst(12, 0xFF)
                    p.iop(7, 7, "AND", 12)

                    def bad():
                        p.ld(8, K["vsum"])
                        p.inc(8)                          # RIFT v0.56: was R12 = 1; R8 += R12
                        p.st(K["vsum"], 8)
                        p.ld(8, K["vsum2"])
                        p.iconst(12, SM.SCAN_NONE)

                        def first():
                            p.ld(8, K["vstart"])
                            p.ld(4, K["vpos"])
                            p.iop(8, 4, "-", 8)       # the word's offset
                            p.lsh(8, 8, -2)
                            p.st(K["vsum2"], 8)
                        p.if_(8, "EQ", 12, first, kind="i")
                    p.if_(7, "EQ", 12, bad, kind="i")
                    p.ld(4, K["vpos"])
                    p.iconst(12, 4)
                    p.iop(4, 12, "+", 4)
                    p.st(K["vpos"], 4)
                p._branch(lambda: s32(p.r[4]) < s32(p.r[5]), "LT", look, None)
            p.loop(K["v"], SM.VERIFY_CHUNK, word)
        p.ifz(0, "NE", scan_words, verify_words)
        p.ld(4, K["vpos"])
        p.ld(5, K["vend"])
        p.e("COMP(R4, R5);")
        p._branch(lambda: s32(p.r[4]) >= s32(p.r[5]), "GE",
                  lambda: (p.ld(6, K["vseq"]), p.st(K["vdone"], 6)), None)
    p._branch(lambda: s32(p.r[4]) < s32(p.r[5]), "LT", work, None)


def status(p: Prog, L: Layout) -> None:
    """The recorder's and the fast link's state to the ColdFire: 16 halves in the SPI
    reply's tail, a 32-bit store putting its low half first (docs/sampler.md):
    STATUS_MAGIC | state, the last command's sequence, frames / 32, the peak x 32767,
    the link's packet count; v0.16: TDM packets in (good), the last one's sequence, TDM
    packets out, a SEND running, TDM packets refused; five zeros; a check (0x1D0F + the
    fifteen, 16 bits). Into both reply pages."""
    C, K = L.C, LK
    h = []
    for k, (addr, scale) in enumerate(((C["rst"], None), (C["rseq"], None), (C["rpos"], -6),
                                       (C["rpk"], "peak"), (C["pres"], None), (K["good"], None),
                                       (K["lseq"], None), (K["sseq"], None), (K["sbusy"], None),
                                       (K["nbad"], None), (K["vsum"], None), (K["vsum"], -16),
                                       (K["vsum2"], None), (K["vsum2"], -16), (K["vdone"], None))):
        p.ld(0, addr)
        if scale == "peak":
            p.fconst(12, 32767.0)
            p.fop(0, 0, "*", 12)
            p.trunc(0, 0)
        elif scale is not None:
            p.lsh(0, 0, scale)
        if k == 0:
            p.iconst(12, SM.STATUS_MAGIC)
            p.iop(0, 12, "+", 0)
            p.ld(1, C["pvn"])                     # v0.25: + 16 while a preview plays
            p.iconst(12, 0)
            p.iop(1, 1, "MAX", 12)
            p.iconst(12, 1)
            p.iop(1, 1, "MIN", 12)
            p.lsh(1, 1, 4)
            p.ipass(12, 0)
            p.iop(0, 12, "+", 1)
        p.iconst(12, 0xFFFF)
        p.iop(0, 0, "AND", 12)
        p.st(SM.LINK_BUF + 0x300 + 4 * k, 0)      # staged halves (the buffer's spare end)
        h.append(SM.LINK_BUF + 0x300 + 4 * k)
    p.iconst(5, SM.LINK_SEED)
    for a in h:
        p.ld(0, a)
        p.ipass(12, 5)
        p.iop(5, 12, "+", 0)
    p.iconst(12, 0xFFFF)
    p.iop(5, 5, "AND", 12)                      # h15
    words = []
    for k in range(8):
        lo = h[2 * k] if 2 * k < len(h) else None
        hi = h[2 * k + 1] if 2 * k + 1 < len(h) else None
        words.append((lo, hi))
    for page in SM.REPLY_PAGES:
        a = page + SM.REPLY_TAIL
        for k, (lo, hi) in enumerate(words):
            if k == 7:                            # h14, then h15 = the check
                p.ld(6, lo)
                p.lsh(7, 5, 16)
                p.ipass(12, 7)
                p.iop(6, 12, "+", 6)
            else:
                p.iconst(6, 0)
                if lo is not None:
                    p.ld(6, lo)
                if hi is not None:
                    p.ld(7, hi)
                    p.lsh(7, 7, 16)
                    p.ipass(12, 7)
                    p.iop(6, 12, "+", 6)
            p.st(a + 4 * k, 6)


def run_recorder(L: Layout, mem):
    """the block's front, as the DSP runs it before the voices: the fast link in, the
    recorder (and its status), the fast link out"""
    p = Prog("run", mem=mem)
    tdm_rx(p, L)
    verify_step(p, L)
    recorder(p, L)
    probe(p, L)
    tdm_tx(p, L)
    return p


def program(L: Layout, next_sw: int, prefix: str = "sm") -> str:
    """smp.asm: entered by PERC's tail; on to NEXT_SW (RESONATOR) when done."""
    p = Prog("emit", prefix=prefix)
    p.raw("// smp.asm -- the Digitakt II's sample machines on the DN2 (docs/sampler.md).")
    p.raw("// GENERATED by scripts/gen_smp_asm.py from dnfw.sampler (one program for this")
    p.raw("// text and its model); do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_smp.;")
    p.raw("wr_smp.:")
    # 2026-12-29: read_block post-modifies I0 and I3 (until then this program only pre-modified them): their L registers, stock's as we find them, are
    # made 0 for it (else a circular buffer's wrap: the emulator starts them at 0, a unit need not), and given back at the end, as smear.asm does
    for k, r in enumerate(FAST_L):
        p.e(f"DM({L.fast + 4 * (READ_WORDS + k):#x}) = {r};", "as found")
        p.e(f"{r} = 0;")
    tdm_rx(p, L)
    verify_step(p, L)
    recorder(p, L)
    probe(p, L)
    tdm_tx(p, L)
    p.iconst(0, 0)
    p.st(PP.MNM_SCRATCH + PP.SMP_I, 0)
    top = p.label("slot")
    nxt = p.label("next")
    p.place(top)
    PP.order_slot(p, PP.MNM_SCRATCH + PP.SMP_I)  # v0.29: the newest first (PERC's entry ordered them)
    p.st(L.C["t"], 9)
    p.lsh(12, 9, 9)
    p.lsh(13, 9, 5)
    p.iop(12, 12, "+", 13)
    p.lsh(13, 9, 4)
    p.iop(12, 12, "+", 13)
    p.lsh(13, 9, 2)
    p.iop(12, 12, "+", 13)
    p.iconst(11, PP.RECORDS)
    p.iop(12, 11, "+", 12)
    p.seti(4, 12, "record: 0x2554b8 + 0x234 t")
    PP.raw_type(p, 2)                        # the frame's type: the record's is 5 for us all
    p.ipass(0, 2)
    p.st(L.C["type"], 0)
    other = p.label("other")
    ours = [SM.TYPE_OF[n] for n in SM.ENGINED]
    body = p.label("body")
    for ty in ours:
        p.iconst(12, ty)
        p.e("COMP(R0, R12);")
        p.jump("EQ", body)
    # a sample machine with no renderer yet: its engine slot (PERC's) writes nothing, so
    # the buffer is cleared here rather than left holding an old block (v0.44: the types
    # are no longer one run, 8..13 and BOUNCE's 17, so each is named; every one is engined)
    for ty in SM.TYPES:
        if ty not in ours:
            p.iconst(12, ty)
            p.e("COMP(R0, R12);")
            p.jump("EQ", mute := p.label("mute"))
    # v0.45: FASCIA (type 18): the hook for its own program (planned: fascia.asm, a chained L2
    # program of its own, docs/fascia-integration-plan.md). Until it lands, a FASCIA voice is
    # silence: its engine slot (PERC's) writes nothing, so its buffer is zeroed here, never left
    # holding another machine's block. When fascia.asm is chained, it renders these slots and
    # this branch goes (FASCIA_MUTE False).
    if FASCIA_MUTE:
        for ty in FASCIA_TYPES:
            p.iconst(12, ty)
            p.e("COMP(R0, R12);")
            p.jump("EQ", fmute := p.label("fmute"))
    p.jump("", other)
    p.place(body)
    # RIFT v0.44: the voices' tables (PERC's exp2, the DT2 reader's coefficients) come over the link at
    # power-on (dnfw.waverider.dsp.PERC_TABLES_DDR, SMP_TABLES_DDR): until READY's magic, no voice is
    # rendered; its block is zeroed and its voice off, as a machine without a renderer
    from ..fascia import program as _FP_
    _FP_.tables_in(p, nrdy := p.label("nrdy"))
    tables_l2(p)                             # RIFT v0.49: the DT2 reader's coefficients into L2, once
    from ..perc import guard as G
    def stop():                              # v0.49: left out twice in a note: ended until the next
        def end():
            p.ld(9, L.C["t"])
            p.lsh(12, 9, 7)
            p.iconst(11, L.state)
            p.iop(12, 11, "+", 12)
            p.seti(2, 12)
            p.iconst(0, 0)
            vs(p, "on", 0)
        # RIFT (the owner, 2026-11-26, v0.27: SMEAR "cuts out completely" for 30 to 50 s and comes back
        # only with more triggers): never a SMEAR slot. Here a SMEAR slot is only its glue (the mailbox
        # for smear.asm, which renders it under its own guard), and a SMEAR note has no end: one note
        # loops for minutes, so two blocks left out anywhere in it ended the voice (on 0: its mailbox
        # says no frames) until a later note's block happened to fit
        p.ld(0, L.C["type"])
        p.iconst(12, SM.TYPE_OF["WERP"])
        p.if_(0, "NE", 12, end, kind="i")

    def sounds(p):
        """R11: the slot's voice is on (guard.around; keeps R8, R9, I5). A SMEAR slot is its glue: 0"""
        p.ld(10, L.C["t"])
        p.lsh(12, 10, 7)
        p.iconst(11, L.state)
        p.iop(12, 11, "+", 12)
        p.seti(2, 12)
        v(p, 11, "on")
        p.ld(10, L.C["type"])
        p.iconst(12, SM.TYPE_OF["WERP"])
        p.if_(10, "EQ", 12, lambda: p.iconst(11, 0), kind="i")

    def slow_next(p):
        """0.62-t21 (F166, the auditor's trial BV by hand): the voice has run, R8 its cost. If it sounds and its NEXT block can't be read a block at a time
        (read_block's own window test from the scratch the voice has just left, POS already moved on; STRETCH: always, its crossfades), the word kept is at
        least 4/5 of SMP_SLOW, so that block is asked SMP_SLOW; any other asks its own cost x 1.25. Keeps R8 else, I5; clobbers R9..R12, I2"""
        sounds(p)

        def sounding():
            p.iconst(11, 0)
            v(p, 10, "mach")
            p.iconst(12, SM.TYPE_OF["STRETCH"])
            p.if_(10, "EQ", 12, lambda: p.iconst(11, 1), kind="i")

            def reader():
                p.ld(9, L.C["rate"])
                p.fconst(12, 64.0)
                p.fop(9, 9, "*", 12)
                p.fconst(12, float(READ_FRAMES))
                p.fop(9, 9, "MIN", 12)
                p.trunc(10, 9)
                p.iconst(12, 8)
                p.iop(10, 10, "+", 12)
                v(p, 9, "pos")
                p.iop(10, 10, "+", 9)
                p.ld(12, L.C["c"])
                p.if_(10, "GT", 12, lambda: p.iconst(11, 1), kind="i")
                p.ld(12, L.C["b"])
                p.if_(9, "LT", 12, lambda: p.iconst(11, 1), kind="i")
            p.ifz(11, "EQ", reader)

            def keep():
                p.iconst(10, SMP_SLOW * 4 // 5)
                p.iop(8, 8, "MAX", 10)
            p.ifz(11, "NE", keep)
        p.ifz(11, "NE", sounding)

    def expect(p):
        if READ_BLOCK and not SLOW_NEXT:
            # 2026-12-29: a ringing voice costs a quarter of what it did, but the block that reaches its loop or its end still goes sample by sample: one
            # that sounds asks for that much (as its last cost x 1.25 did until now), so such a block never begins where it does not fit
            sounds(p)

            def slow():
                p.iconst(10, SMP_SLOW)
                p.iop(9, 9, "MAX", 10)
            p.ifz(11, "NE", slow)
        # RIFT (the same report): the glue is expected to cost SMEAR_GLUE, not a voice's FLOOR. It was
        # held to 60,000 free cycles for about a thousand instructions (the latch and fifteen words),
        # so with the frame short it was left out: its block zeroed, and a note on that block lost
        # (the trigger is only in that block's frame), with smear.asm's own guard never asked.
        # Keeps R8; R9 the expected cost
        p.ld(10, L.C["type"])
        p.iconst(11, SM.TYPE_OF["WERP"])
        p.if_(10, "EQ", 11, lambda: p.iconst(9, SMEAR_GLUE), kind="i")
    # RIFT v0.28 (testers, 2026-11-25: the sample machines laggy, glitching, "sound quality isn't as
    # before"): a sample voice was expected to cost at least 60,000 cycles on every block, twice what one
    # costs (ONESHOT and GRID about 30,000, the runner's rprof), so with a few tracks playing and the plate's
    # longer tail, voices were left out (and, twice in a note, stopped) with time to spare. As the RIFT
    # machines' (v0.27): its last cost x 1.25, at least SMP_FLOOR on the block that triggers it and
    # G.IDLE_FLOOR on any other
    # RIFT v0.28 (QA, qa/v0.27-smear-guard, taken by hand): a SMEAR slot's glue is expected to cost SMEAR_GLUE
    # (expect) and is never stopped
    G.around(p, L.C["t"], G.COST_SMP, PP.BUFFERS, lambda: voice(p, L),   # v0.27: if it fits in the frame
             struck=G.STRUCK, stop=stop, grow=2, trig=PP.TRIG_WORD, floor=SMP_FLOOR, expect=expect, to_hard=SMP_FLOOR if SMP_FIT else 0,
             twice=L.C["add"] if SMP_TWICE else None, sounds=sounds if READ_BLOCK else None,
             after=slow_next if READ_BLOCK and SLOW_NEXT else None, off_ask=L.C["x"] if SMP_FIT and SLOW_NEXT else None)
    if G.CHANGE_LINE:
        G.sample_keep(p, L.C["t"], L.C["type"], PP.BUFFERS)
    p.jump("", nxt)
    if FASCIA_MUTE:
        p.place(fmute)
        zero_block(p, L)
        p.jump("", other)                    # then its sample voice off, as any other machine
    p.place(nrdy)                            # RIFT v0.44: the link's tables not in yet
    # RIFT v0.49 (the v0.49 review's 2M-C1): and the L2 copy's flag cleared, so tables sent again are copied again
    from ..waverider import dsp as _dsp2
    p.iconst(0, 0)
    p.st(_dsp2.SMP_TABLES_L2 + len(tables_bytes()), 0)
    zero_block(p, L)
    p.jump("", other)
    if any(ty not in ours for ty in SM.TYPES):
        p.place(mute)
        silence(p, L)
    p.place(other)                           # not a sample machine: its voice off
    p.ld(9, L.C["t"])
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12)
    p.iconst(0, 0)
    vs(p, "on", 0)
    if G.CHANGE_LINE:
        G.sample_hand(p, L.C["t"])
    p.place(nxt)
    p.ld(0, PP.MNM_SCRATCH + PP.SMP_I)
    p.inc(0)                          # RIFT v0.56: was R12 = 1; R0 += R12
    p.st(PP.MNM_SCRATCH + PP.SMP_I, 0)
    p.iconst(12, 16)
    p.e("COMP(R0, R12);")
    p.jump("LT", top)
    if G.END_MARK_TWICE:                     # (0.62-t15, the auditor's F130: the walk's end marks on every frame; marked here too, the walk's strikes
        G.end_mark(p)                        # read this frame's mark for the last frame's end, and every note was LIGHT)
    from ..waverider import dsp as _dsp      # noqa: PLC0415
    for k, r in enumerate(FAST_L):
        p.e(f"{r} = DM({L.fast + 4 * (READ_WORDS + k):#x});", "given back")
    p.e(f"JUMP {next_sw:#x};", "smear.asm's wr_smr (RIFT v0.16), then fascia.asm's wr_fsc" if next_sw == _dsp.SMEAR_SW
        else "fascia.asm's wr_fsc (v0.45), then ping.asm's tail (which restores)")
    p.emit_subs()
    p.raw(".wr_smp..end:")
    p.raw("      .type wr_smp.,STT_FUNC;")
    return p.text()


def run_voice(L: Layout, read, t: int, mtype: int, mem=None):
    from ..perc.dsl import Mem
    mem = mem or Mem(read)
    p = Prog("run", mem=mem)
    p.iconst(0, mtype)
    p.st(L.C["type"], 0)
    voice(p, L, t)
    return p, mem


# -- v0.25: the recorder's preview, after the engine's mix -----------------------------------
# The per-block driver calls 0x1c9d3f (the master mix at MIX_BUF into the SPORT page) at
# sw 0x1c9fd2 with `CJUMP 0x1c9d3f (DB)` and its two delay-slot instructions (the C call's
# pushes). The build puts `JUMP wr_pvmix` there (dnfw.waverider.dsp.PVMIX_SITE_SW);
# wr_pvmix adds the preview's next 32 frames to both sides of the mix, then performs the
# displaced call itself: its last three instructions are the stock's own, copied in by the
# build over PVMIX_TAIL (dsp.pvmix_object), so the call, its pushes and its return are the
# stock's. Every register it uses is saved first and restored after; not ASTAT, dead at a call (F155: the save was assembled as MMASK's).
PVMIX_TAIL = (0x5A5A0001, 0x5A5A0002, 0x5A5A0003)    # `R0 = TAIL[k];`: 48-bit placeholders
PVMIX_SAVE = (0, 1, 2, 3, 12, 13)
PVMIX_SAVE_TAPE = (4, 5, 6, 7, 8, 9, 10, 11)   # RIFT v0.56: MSTR DRIVE TAPE's (their words in SM.MDRV)


PV_LOOP = 1 << 30                           # v0.30: pvln's loop bit
# 0.62-t3 (DN2 mk2's Q-D-28 / audit F26): a slot's preview takes its entry through entry_check. False: unchecked (v0.25..)
PREVIEW_CHECK = True
PREVIEW_AT = 0xFFFF                         # v0.33: CMD_PREVIEW's slot word for +DRIVE's preview
PREVIEW_BYTES = 10 * 48000 * 2              # its longest: the DT2's ten seconds, int16 mono


# RIFT v0.53 (the owner, 2026-12-08: v0.51's MASTER CLIP "sounds really bad"; of the renders airwindows' Longhand "sounds
# great"; "it should be the master overdrive knob", with STOCK kept to go back): RIFT SETTINGS' second row, MSTR DRIVE,
# STOCK (0) or LONGHAND (the SETS words' third: 1 | the master overdrive knob << 8; rectrig.c ms_frame reads the knob
# from each frame and gives the stock master 0). On MIX_BUF, the master mix after the stock overdrive (held at 0) and
# volume, each sample:
#   knob 0      v0.51's clip: untouched under -6 dBFS (CLIP_T), above it a quarter sine's rise to full scale;
#   knob k > 0  Longhand (airwindows, MIT, Chris Johnson): sin(x g), g = A^2 7.72, A = 0.36 + 0.14 k / 127 (g 1.00 at
#               k 0 to 1.93 at 127), its argument held to +-pi/2 (it never folds back, never passes full scale),
#               faded in over k 1..16 from the clip: y = (1 - w) clip + w sin(x g), w = min(1, k / 16).
# STOCK (0, or no SETS words yet): MIX_BUF untouched, the stock overdrive and path bit for bit. Before the MAIN tap.
CLIP = True                                                  # False: no MSTR DRIVE code (v0.50's pvmix)
CLIP_T = 0.5
CLIP_SIN = (2.5925266982085304e-06, -0.00019802140013780445, 0.008332922123372555, -0.16666646301746368,
            0.9999997615814209)   # sin u, |u| <= pi/2: odd degree 9, least squares held to 1 at pi/2 and scaled by
                                  # 1 - 2e-7 so float32's run never passes 1.0 (error 3.8e-7; v0.53: Taylor to u^9 passed
                                  # full scale by 3.5e-6, to u^7 it fell 1.6e-4 short)
CLIP_TOP = 1.5707963705062866                                # pi / 2 in float32
DRIVE_A0, DRIVE_A_SPAN, DRIVE_FADE = 0.36, 0.14, 16.0


def drive_gain(k: int) -> float:
    a = DRIVE_A0 + DRIVE_A_SPAN * k / 127.0
    return a * a * 7.72


def clip51_value(x: float) -> float:
    import math
    a, t = abs(x), CLIP_T
    if a <= t:
        return x
    u = (a - t) / (1.0 - t)
    y = 1.0 if u >= math.pi / 2 else t + (1.0 - t) * math.sin(u)
    return y if x >= 0 else -y


def clip_value(x: float, k: int = 0) -> float:
    """MSTR DRIVE LONGHAND's curve at knob K, float64 (the model's reference; the DSP's is mclip's float32 run mode)"""
    import math
    w = min(1.0, k / DRIVE_FADE)
    u = max(-math.pi / 2, min(math.pi / 2, x * drive_gain(k)))
    return (1.0 - w) * clip51_value(x) + w * math.sin(u)


def mclip(p: Prog, L: Layout) -> None:
    """MSTR DRIVE LONGHAND on MIX_BUF's 64 floats, when the ColdFire's SETS words say so (the third word's bit 0; the
    knob in bits 8..15). Uses R0..R3, R12, R13, I1, pvk, pvg, pvw, pvdg, pvdw."""
    from ..waverider import dsp as D
    C = L.C
    p.iconst(13, D.SMP_POOL_DDR + SM.SETS_AREA)
    p.seti(1, 13)
    p.ldi(0, 0, 1)
    p.ldi(1, 2, 1)
    p.iconst(12, SM.SETS_MAGIC)
    p.if_(0, "NE", 12, lambda: p.iconst(1, 0), kind="i")

    def on():
        p.lsh(1, 1, -8)
        p.iconst(12, 127)
        p.iop(1, 1, "MIN", 12)                 # the knob, 0..127
        p.iconst(12, 0)
        p.float_(2, 1, 12)
        p.fconst(12, DRIVE_A_SPAN / 127.0)
        p.fop(3, 2, "*", 12)
        p.fconst(12, DRIVE_A0)
        p.fop(3, 3, "+", 12)                   # A
        p.fop(3, 3, "*", 3)
        p.fconst(12, 7.72)
        p.fop(3, 3, "*", 12)
        p.fconst(12, 1.0 / DRIVE_FADE)         # F3 = g
        p.fop(2, 2, "*", 12)
        p.fconst(12, 1.0)
        p.fop(2, 2, "MIN", 12)                 # F2 = w
        # (REVIEW-v0.53 M-B2) g and w glide from the last block's to these over the block's 64 samples, so a knob
        # that jumps (a pattern change, a busy link) is no click; on the first block (pvg never set) they start here
        p.ld(13, C["pvg"])
        p.ld(1, C["pvw"])
        p.fconst(12, 0.0)

        def first():
            p.fpass(13, 3)
            p.fpass(1, 2)
        p.if_(13, "EQ", 12, first)
        p.st(C["pvg"], 13)
        p.st(C["pvw"], 1)
        p.fconst(0, 1.0 / 64.0)
        p.fop(3, 3, "-", 13)
        p.fop(3, 3, "*", 0)
        p.st(C["pvdg"], 3)
        p.fop(2, 2, "-", 1)
        p.fop(2, 2, "*", 0)
        p.st(C["pvdw"], 2)
        p.iconst(1, 0)
        p.st(C["pvk"], 1)

        def word():
            p.ld(1, C["pvk"])
            p.lsh(12, 1, 2)
            p.iconst(13, SM.MIX_BUF)
            p.iop(13, 13, "+", 12)
            p.seti(1, 13)
            p.ldi(0, 0, 1)                    # x

            def sin_of(r):                     # Fr = sin Fr (|Fr| <= pi/2); uses F3, F12, F13
                p.fop(3, r, "*", r)
                p.fconst(13, CLIP_SIN[0])
                for c in CLIP_SIN[1:]:
                    p.fop(13, 13, "*", 3)
                    p.fconst(12, c)
                    p.fop(13, 13, "+", 12)
                p.fop(r, 13, "*", r)
            # Longhand: F1 = sin(clamp(x g))
            p.ld(1, C["pvg"])
            p.ld(12, C["pvdg"])
            p.fop(1, 1, "+", 12)
            p.st(C["pvg"], 1)
            p.fop(1, 0, "*", 1)
            p.fconst(12, CLIP_TOP)
            p.fop(1, 1, "MIN", 12)
            p.fconst(13, -CLIP_TOP)
            p.fop(1, 1, "MAX", 13)
            sin_of(1)
            # v0.51's clip: F2 = x under the knee, the quarter sine's rise above it
            p.fconst(12, 0.0)
            p.fop(2, 12, "-", 0)
            p.fop(2, 0, "MAX", 2)             # |x|
            p.fconst(12, CLIP_T)

            def bend():
                p.fop(2, 2, "-", 12)
                p.fconst(12, 1.0 / (1.0 - CLIP_T))
                p.fop(2, 2, "*", 12)          # u
                p.fconst(12, CLIP_TOP)

                def rise():
                    sin_of(2)
                    p.fconst(12, 1.0 - CLIP_T)
                    p.fop(2, 2, "*", 12)
                    p.fconst(12, CLIP_T)
                    p.fop(2, 2, "+", 12)
                p.if_(2, "LT", 12, rise, lambda: p.fconst(2, 1.0))
                p.fconst(12, 0.0)
                p.if_(0, "LT", 12, lambda: p.fop(2, 12, "-", 2))
            p.if_(2, "GT", 12, bend, lambda: _keep_x(p))
            # y = clip + w (longhand - clip)
            p.fop(1, 1, "-", 2)
            p.ld(3, C["pvw"])
            p.ld(12, C["pvdw"])
            p.fop(3, 3, "+", 12)
            p.st(C["pvw"], 3)
            p.fop(1, 1, "*", 3)
            p.fop(2, 2, "+", 1)
            p.sti(0, 1, 2)
            p.ld(1, C["pvk"])
            p.iconst(12, 1)
            p.iop(1, 12, "+", 1)
            p.st(C["pvk"], 1)
        _loop16(p, C, word, 64)
    def longhand():
        p.lsh(12, 1, 31)                       # bit 0 -> the sign bit: on
        p.iconst(13, 0)
        p.if_(12, "NE", 13, on, kind="i")
    if TAPE:
        p.lsh(12, 1, 30)                       # RIFT v0.56: bit 1 -> the sign bit: TAPE (the word 2 | knob << 8)
        def not_tape():                        # (REVIEW-v0.56 T-B1: pvg 0, so TAPE's next first block zeroes its state)
            p.iconst(13, 0)
            p.st(C["pvg"], 13)
            if LONGHAND:
                longhand()
        p.ifz(12, "LT", lambda: mtape(p, L), not_tape)
    elif LONGHAND:
        longhand()


# RIFT v0.56 MSTR DRIVE TAPE (the owner, 2026-12-09, of the renders jungle_tapeclip2_*: "it sounds amazing"; LONGHAND
# replaced or a third choice, his call left to the build: replaced, since both do not fit the DSP's 1 MiB image):
# airwindows' Tape into ClipSoftly on the master, the overdrive knob for both (dnfw.sampler.tape has the reference and
# the constants). TAPE False: no TAPE code (v0.55's mclip). LONGHAND: v0.53..v0.55's Longhand (the SETS word's bit 0),
# kept here to put back (with TAPE False it fits as before)
TAPE = True
LONGHAND = False


def _spoly(p: Prog) -> None:
    """F13 = sin(u) / u, F3 = u^2 (|u| <= pi/2): CLIP_SIN by Horner; uses F12"""
    p.fconst(13, CLIP_SIN[0])
    for c in CLIP_SIN[1:]:
        p.fop(13, 13, "*", 3)
        p.fconst(12, c)
        p.fop(13, 13, "+", 12)


def _tsin(p: Prog) -> None:
    """F1 = sin(F1 held to +-pi/2); uses F3, F12, F13"""
    p.fconst(12, CLIP_TOP)
    p.fop(1, 1, "MIN", 12)
    p.fconst(13, -CLIP_TOP)
    p.fop(1, 1, "MAX", 13)
    p.fop(3, 1, "*", 1)
    _spoly(p)
    p.fop(1, 13, "*", 1)


def _tasin(p: Prog) -> None:
    """F1 = arcsin(F1 held to +-1): pi/2 - sqrt(1 - |x|) P(|x|), the sign put back (Abramowitz and Stegun 4.4.45; the
    root by 1/sqrt's seed and three Newton steps, w held over 1e-20 so its steps stay finite); uses F2, F3, F7, F8,
    F11, F12, F13"""
    from . import tape as TP
    p.fconst(12, 1.0)
    p.fop(1, 1, "MIN", 12)
    p.fconst(13, -1.0)
    p.fop(1, 1, "MAX", 13)
    p.fconst(12, 0.0)
    p.fop(2, 12, "-", 1)
    p.fop(2, 1, "MAX", 2)                      # |x|
    p.fconst(12, 1.0)
    p.fop(3, 12, "-", 2)
    p.fconst(12, 1e-20)
    p.fop(3, 3, "MAX", 12)                     # w = 1 - |x|
    p.lsh(13, 3, -1)
    p.iconst(12, 0x5F3759DF)
    p.iop(13, 12, "-", 13)                     # 1/sqrt(w)'s seed
    p.fconst(12, 0.5)
    p.fop(7, 3, "*", 12)                       # F7 = w / 2, F8 = 1.5 (the caller sets F7..F10 afresh after)
    p.fconst(8, 1.5)
    for _ in range(3):
        p.fop(11, 13, "*", 13)
        p.fop(11, 11, "*", 7)
        p.fop(11, 8, "-", 11)
        p.fop(13, 13, "*", 11)
    p.fop(3, 3, "*", 13)                       # sqrt(w)
    a = TP.ASIN_POLY
    p.fconst(13, a[-1])
    for c in a[-2::-1]:
        p.fop(13, 13, "*", 2)
        p.fconst(12, c)
        p.fop(13, 13, "+", 12)
    p.fop(3, 3, "*", 13)
    p.fconst(12, math.pi / 2)
    p.fop(3, 12, "-", 3)                       # arcsin |x|
    p.fconst(12, 0.0)
    p.if_(1, "LT", 12, lambda: p.fop(3, 12, "-", 3))
    p.fpass(1, 3)


def _tbq(p: Prog, k: int, c) -> None:
    """F1 = Tape's biquad (b1 0) of F1, its two state words at DM(k, I1), DM(k + 1, I1); uses F2, F3, F12, F13"""
    p.ldi(2, k, 1)
    p.ldi(3, k + 1, 1)
    p.fconst(12, c[0])
    p.fop(13, 1, "*", 12)
    p.fop(13, 13, "+", 2)                      # t = x b0 + s0
    p.fconst(12, c[3])
    p.fop(2, 13, "*", 12)
    p.fop(2, 3, "-", 2)                        # s0 = s1 - t a1
    p.sti(k, 1, 2)
    p.fconst(12, c[2])
    p.fop(3, 1, "*", 12)
    p.fconst(12, c[4])
    p.fop(2, 13, "*", 12)
    p.fop(3, 3, "-", 2)                        # s1 = x b2 - t a2
    p.sti(k + 1, 1, 3)
    p.fpass(1, 13)


def _tape_zero(p: Prog, at: int, n: int) -> None:
    """N words from AT zeroed; uses R0, R2, I1"""
    p.iconst(2, at)
    p.seti(1, 2)
    p.iconst(0, 0)
    p.loop_r(2, n, lambda: p.stpost(1, 0))


def mtape(p: Prog, L: Layout) -> None:
    """MSTR DRIVE TAPE on MIX_BUF's 64 floats (L 32 then R 32): R1 the SETS word (2 | the knob << 8). Tape's input gain
    and ClipSoftly's glide in pvg and pvw (their steps pvdg, pvdw) from the last block's to the knob's over the 64
    words, as Longhand's g and w do. Each word, as dnfw.sampler.tape.sample. Uses R0..R13, I1, I4, pvk, MDRV."""
    from . import tape as TP
    C = L.C
    p.lsh(1, 1, -8)
    p.iconst(12, 127)
    p.iop(1, 1, "MIN", 12)                     # the knob, 0..127
    p.iconst(12, 0)
    p.float_(2, 1, 12)
    p.fconst(12, 1.0 / 127.0)
    p.fop(2, 2, "*", 12)                       # m

    def poly(d, cs):
        p.fconst(d, cs[-1])
        for c in cs[-2::-1]:
            p.fop(d, d, "*", 2)
            p.fconst(12, c)
            p.fop(d, d, "+", 12)
    poly(4, TP.PG_POLY)                        # F4 = the clip's gain, 10^(0.15 m)
    p.fop(3, 4, "*", 4)                        # F3 = Tape's, 10^(0.3 m)
    p.ld(13, C["pvg"])
    p.ld(1, C["pvw"])
    p.fconst(12, 0.0)

    def first():                               # (REVIEW-v0.56 T-B1: and its state from zero, both channels)
        p.fpass(13, 3)
        p.fpass(1, 4)
        _tape_zero(p, SM.MDRV_CH, 2 * SM.MDRV_CH_BYTES // 4)
    p.if_(13, "EQ", 12, first)
    p.st(C["pvg"], 13)
    p.st(C["pvw"], 1)
    p.fconst(0, 1.0 / 64.0)
    p.fop(3, 3, "-", 13)
    p.fop(3, 3, "*", 0)
    p.st(C["pvdg"], 3)
    p.fop(4, 4, "-", 1)
    p.fop(4, 4, "*", 0)
    p.st(C["pvdw"], 4)
    p.iconst(1, 0)
    p.st(C["pvk"], 1)

    def word():
        p.ld(1, C["pvk"])
        p.lsh(12, 1, 2)
        p.iconst(13, SM.MIX_BUF)
        p.iop(13, 13, "+", 12)
        p.seti(1, 13)
        p.ldi(0, 0, 1)                         # F0 = x
        p.lsh(2, 1, -5)
        p.lsh(2, 2, 6)
        p.iconst(13, SM.MDRV_CH)
        p.iop(2, 13, "+", 2)
        p.seti(4, 2)                           # I4: the channel's state
        p.iconst(12, 1)
        p.iop(3, 1, "AND", 12)
        p.lsh(12, 3, 4)
        p.lsh(3, 3, 3)
        p.iop(3, 12, "+", 3)                   # 24 bytes on odd samples: A
        p.ipass(12, 3)
        p.iop(2, 12, "+", 2)
        p.seti(1, 2)                           # I1: this sample's half (B or A)
        # the mid roller; F4 = the highs
        p.ldi(1, 0, 1)
        p.fconst(12, 1.0 - TP.ROLL)
        p.fop(1, 1, "*", 12)
        p.fconst(12, TP.ROLL)
        p.fop(2, 0, "*", 12)
        p.fop(1, 1, "+", 2)
        p.sti(0, 1, 1)
        p.fop(4, 0, "-", 1)
        # the head bump
        p.ldi(1, 1, 1)
        p.fconst(12, 0.05)
        p.fop(2, 0, "*", 12)
        p.fop(1, 1, "+", 2)
        p.fop(2, 1, "*", 1)
        p.fop(2, 2, "*", 1)
        p.fconst(12, TP.HEAD_BUMP_FREQ)
        p.fop(2, 2, "*", 12)
        p.fop(1, 1, "-", 2)
        p.call("tsin", lambda: _tsin(p))
        _tbq(p, 2, TP.BQ_HEAD)
        p.call("tasin", lambda: _tasin(p))
        p.sti(1, 1, 1)
        # the input: F5 = y, F6 = the ground (UnBox)
        p.fpass(1, 0)
        p.call("tsin", lambda: _tsin(p))
        _tbq(p, 4, TP.BQ_IN)
        p.call("tasin", lambda: _tasin(p))
        p.fop(6, 0, "-", 1)
        p.ld(12, C["pvg"])
        p.ld(13, C["pvdg"])
        p.fop(12, 12, "+", 13)
        p.st(C["pvg"], 12)
        p.fop(5, 1, "*", 12)                   # Slam
        # Soften: y -= sign(highs) (1 - cos(min(|highs| pi/2, pi/2)))
        p.fconst(12, 0.0)
        p.fop(2, 12, "-", 4)
        p.fop(2, 4, "MAX", 2)
        p.fconst(12, 1.57079633)
        p.fop(2, 2, "*", 12)
        p.fop(2, 2, "MIN", 12)
        p.fop(2, 2, "*", 2)                    # t = a^2
        o = TP.OMC_POLY
        p.fconst(13, o[-1])
        for c in o[-2::-1]:
            p.fop(13, 13, "*", 2)
            p.fconst(12, c)
            p.fop(13, 13, "+", 12)
        p.fop(1, 13, "*", 2)                   # 1 - cos a
        p.fconst(12, 0.0)
        p.if_(4, "LT", 12, lambda: p.fop(1, 12, "-", 1))
        p.fop(5, 5, "-", 1)
        # Spiral: sin(y |y|) / |y| = y sinc(y^2), y held to +-sqrt(pi/2)
        p.fconst(12, TP.SPIRAL_TOP)
        p.fop(5, 5, "MIN", 12)
        p.fconst(12, -TP.SPIRAL_TOP)
        p.fop(5, 5, "MAX", 12)
        p.fop(2, 5, "*", 5)
        p.fop(3, 2, "*", 2)
        p.call("spoly", lambda: _spoly(p))
        p.fop(5, 5, "*", 13)
        # the head bumps held back: s = (1 - |y|) 0.00013 off each, A and B
        p.fconst(12, 0.0)
        p.fop(2, 12, "-", 5)
        p.fop(2, 5, "MAX", 2)
        p.fconst(12, 1.0)
        p.fop(2, 12, "-", 2)
        p.fconst(12, TP.SUPPRESS)
        p.fop(2, 2, "*", 12)
        p.fconst(12, 0.0)
        p.fop(3, 12, "-", 2)                   # -s
        for k in (1, 7):                       # (h > s: h - s; h < -s: h + s; else 0: h - clamp(h, -s, s))
            p.ldi(1, k, 4)
            p.fop(13, 1, "MIN", 2)
            p.fop(13, 13, "MAX", 3)
            p.fop(1, 1, "-", 13)
            p.sti(k, 4, 1)
        # UnBox's ground back, and the head bump
        p.fop(5, 5, "+", 6)
        p.ldi(1, 1, 4)
        p.ldi(2, 7, 4)
        p.fop(1, 1, "+", 2)
        p.fconst(12, TP.BUMP_GAIN)
        p.fop(1, 1, "*", 12)
        p.fop(5, 5, "+", 1)
        # ADClip: F1 = last; F7 0.99 soft, F8 1 - soft, F9 0.99, F10 -0.99
        p.ldi(1, 12, 4)
        p.fconst(7, TP.ADC * TP.SOFT)
        p.fconst(8, 1.0 - TP.SOFT)
        p.fconst(9, TP.ADC)
        p.fconst(10, -TP.ADC)
        p.if_(1, "GE", 9, lambda: (p.fop(2, 5, "*", 8), p.fop(2, 2, "+", 7), p.fop(1, 2, "MIN", 9)))
        p.if_(1, "LE", 10, lambda: (p.fop(2, 5, "*", 8), p.fop(2, 2, "-", 7), p.fop(1, 2, "MAX", 10)))
        p.if_(5, "GT", 9, lambda: (p.fop(2, 1, "*", 8), p.fop(2, 2, "+", 7), p.fop(5, 2, "MIN", 9)))
        p.if_(5, "LT", 10, lambda: (p.fop(2, 1, "*", 8), p.fop(2, 2, "-", 7), p.fop(5, 2, "MAX", 10)))
        p.sti(12, 4, 5)                        # (within +-0.99 now: Tape's last clamp changes nothing)
        # ClipSoftly: s = y pg; sp = 1 / |s| over 1; s = sin(s) 0.955; s = cs + sp (s - cs)
        p.ld(12, C["pvw"])
        p.ld(13, C["pvdw"])
        p.fop(12, 12, "+", 13)
        p.st(C["pvw"], 12)
        p.fop(1, 5, "*", 12)
        p.fconst(12, 0.0)
        p.fop(2, 12, "-", 1)
        p.fop(2, 1, "MAX", 2)                  # |s|
        p.fconst(4, 1.0)

        def recip():                           # F4 = 1 / F2 (F2 > 1): seed, three Newton steps
            p.iconst(12, 0x7EF311C7)
            p.iop(4, 12, "-", 2)
            for _ in range(3):
                p.fop(3, 2, "*", 4)
                p.fconst(12, 2.0)
                p.fop(3, 12, "-", 3)
                p.fop(4, 4, "*", 3)
        p.if_(2, "GT", 4, recip)
        p.call("tsin", lambda: _tsin(p))
        p.fconst(12, TP.CLIP_SCALE)
        p.fop(1, 1, "*", 12)
        p.ldi(2, 13, 4)
        p.fop(1, 1, "-", 2)
        p.fop(1, 1, "*", 4)
        p.fop(1, 1, "+", 2)
        p.sti(13, 4, 1)
        p.ld(2, C["pvk"])
        p.lsh(12, 2, 2)
        p.iconst(13, SM.MIX_BUF)
        p.iop(13, 13, "+", 12)
        p.seti(1, 13)
        p.sti(0, 1, 1)
        p.iconst(12, 1)
        p.iop(2, 12, "+", 2)
        p.st(C["pvk"], 2)
    _loop16(p, C, word, 64)
    # REVIEW-v0.56 T-B1: TAPE's state carries from block to block, so one non-finite sample in the master mix would
    # keep its channel non-finite for good (a power cycle to clear). Once a block a channel: ClipSoftly's last output
    # (state word 13, never past 0.955) tested as fascia.program.sanitize tests a sample (exponent field 133 or more:
    # at or over 64, or not finite); if so the channel's state and its 32 words of the mix are zeroed: a block of
    # silence on that channel, then TAPE from zero
    for c in (0, 1):
        base = SM.MDRV_CH + c * SM.MDRV_CH_BYTES
        p.ld(1, base + 4 * 13)
        p.lsh(1, 1, -23)
        p.iconst(12, 0xFF)
        p.iop(1, 1, "AND", 12)
        p.iconst(12, 133)
        p.if_(1, "GE", 12, lambda base=base, c=c: (_tape_zero(p, base, SM.MDRV_CH_BYTES // 4),
                                                    _tape_zero(p, SM.MIX_BUF + 128 * c, 32)), kind="i")


def _keep_x(p: Prog) -> None:
    """F2 = x (under the knee: the clip leaves it)"""
    p.fpass(2, 0)


def metro(p: Prog, L: Layout) -> None:
    """2026-12-23: the metronome's click (metro.asm had stock's player write METRO_BUF) into MIX_BUF, after the recorder's
    tap: heard, in no take, and no start for THRES. Nothing when the player wrote nothing. Uses R1..R3, R12, R13, I1, pvk."""
    from ..waverider import dsp as D
    if not D.METRO:
        return
    C = L.C
    p.ld(1, D.METRO_FLAG)
    p.iconst(12, 0)

    def add():
        p.iconst(1, 0)
        p.st(D.METRO_FLAG, 1)
        p.st(C["pvk"], 1)

        def word():
            p.ld(1, C["pvk"])
            p.lsh(12, 1, 2)
            p.iconst(13, D.METRO_BUF)
            p.iop(13, 13, "+", 12)
            p.seti(1, 13)
            p.ldi(2, 0, 1)
            p.iconst(3, 0)
            p.sti(0, 1, 3)
            p.iconst(13, SM.MIX_BUF)
            p.iop(13, 13, "+", 12)
            p.seti(1, 13)
            p.ldi(3, 0, 1)
            p.fop(3, 3, "+", 2)
            p.iconst(13, 0x3F7FFFFF)          # the click no longer goes through stock's limiter: held under full scale
            p.fclip(3, 3, 13)
            p.sti(0, 1, 3)
            p.iconst(12, 1)
            p.iop(1, 12, "+", 1)
            p.st(C["pvk"], 1)
        _loop16(p, C, word, 64)
    p.if_(1, "NE", 12, add, kind="i")


def pvmix(p: Prog, L: Layout) -> None:
    """MIX_BUF += frames [pva, pva + 2 min(pvn, 16)) of the preview (int16 pairs, the low
    half first) at a quarter level (v0.47; half from v0.37), on L and R alike; pva and pvn move on. Uses R0..R3,
    R12, R13, I1."""
    C = L.C
    if CLIP:
        mclip(p, L)                           # RIFT v0.51: MASTER CLIP first (what is heard is what MAIN records)
    # v0.37: first the whole mix, as the master mix call takes it, to the recorder's MAIN tap
    # (sampler.machines.MAIN_TAP), before the preview goes in
    p.iconst(1, 0)
    p.st(C["pvk"], 1)

    def tap_word():                           # MAIN_TAP[k] = MIX_BUF[k], k = pvk, then pvk + 1
        p.ld(1, C["pvk"])
        p.lsh(12, 1, 2)
        p.iconst(13, SM.MIX_BUF)
        p.iop(13, 13, "+", 12)
        p.seti(1, 13)
        p.ldi(2, 0, 1)
        p.iconst(13, SM.MAIN_TAP)
        p.iop(13, 13, "+", 12)
        p.seti(1, 13)
        p.sti(0, 1, 2)
        p.iconst(12, 1)
        p.iop(1, 12, "+", 1)
        p.st(C["pvk"], 1)
    _loop16(p, C, tap_word, 64)
    metro(p, L)
    mon(p, L)
    p.ld(0, C["pvn"])
    p.iconst(12, 0)

    def some():
        p.iconst(0, 0)
        p.st(C["pvk"], 0)

        def word():
            p.ld(1, C["pvk"])
            p.ld(2, C["pvn"])

            def one():
                p.lsh(12, 1, 2)
                p.ld(13, C["pva"])
                p.iop(13, 13, "+", 12)
                p.seti(1, 13)
                p.ldi(2, 0, 1)                # two frames
                p.lsh(3, 2, 16)               # the first (low half) on top
                p.iconst(12, 0xFFFF0000 - (1 << 32))
                p.iop(2, 2, "AND", 12)        # the second, on top
                # v0.37: at half (-6 dB): int16 / 65536. At full scale the preview sat ~6 dB
                # over a sample track at its default VOL and LEVEL ((0.78)^2 x 0.79 = 0.48),
                # which the preview skips (testers: "really high", "at least 6dB").
                # v0.47: a quarter (-12 dB): int16 / 131072. v0.40 normalised every take to full
                # scale (it was -6 dBFS since v0.30), which put TRIM's preview of a take 6 dB
                # over where it sat from v0.37 to v0.39 (the owner: "too loud again", "blown
                # out"; L2: the +DRIVE preview "roughly 12 dB louder" than the sample on a
                # track). A take's preview peaks at -12 dBFS again, as on v0.37..v0.39
                p.iconst(12, -33)
                p.float_(3, 3, 12)            # int16 / 131072
                p.float_(2, 2, 12)
                p.lsh(12, 1, 3)
                p.iconst(13, SM.MIX_BUF)
                p.iop(13, 13, "+", 12)        # frames 2k and 2k + 1, L; R at + 32 words
                p.seti(1, 13)
                for k, x in ((0, 3), (1, 2), (32, 3), (33, 2)):
                    p.ldi(0, k, 1)
                    p.fop(0, 0, "+", x)
                    p.sti(k, 1, 0)
                p.ld(1, C["pvk"])
            p.if_(1, "LT", 2, one, kind="i")
            p.iconst(12, 1)
            p.ipass(13, 1)
            p.iop(1, 13, "+", 12)
            p.st(C["pvk"], 1)
        _loop16(p, C, word)
        p.ld(0, C["pvn"])                     # on: 16 words, or what was left
        p.iconst(12, 16)
        p.iop(1, 0, "MIN", 12)
        p.iop(0, 0, "-", 1)
        p.st(C["pvn"], 0)
        p.lsh(1, 1, 2)
        p.ld(13, C["pva"])
        p.iop(13, 13, "+", 1)
        p.st(C["pva"], 13)
        # v0.30: at its end, a looping preview starts again (the slice editor's D)
        p.ld(0, C["pvn"])

        def again():
            p.ld(1, C["pvln"])
            p.iconst(12, PV_LOOP)
            p.iop(2, 1, "AND", 12)

            def loop():
                p.iconst(12, PV_LOOP - 1)
                p.iop(1, 1, "AND", 12)
                p.st(C["pvn"], 1)
                p.ld(13, C["pvl0"])
                p.st(C["pva"], 13)
            p.ifz(2, "NE", loop)
        p.ifz(0, "EQ", again)
    p.if_(0, "GT", 12, some, kind="i")


def mon(p: Prog, L: Layout) -> None:
    """v0.59 MON: with REC_MON on, SRC IN (rsrc 0) and the recorder armed or recording (rst 1,
    2), MIX_BUF[k] += IN_BUF[k] for the block's 32 frames, L and R (both laid out as 32 floats
    then 32): the input heard at unity, as it is recorded. Uses R0..R3, R12, R13, I1, pvk."""
    C = L.C

    def live():
        p.iconst(1, 0)
        p.st(C["pvk"], 1)

        def word():
            p.ld(1, C["pvk"])
            p.lsh(12, 1, 2)
            p.iconst(13, SM.IN_BUF)
            p.iop(13, 13, "+", 12)
            p.seti(1, 13)
            p.ldi(2, 0, 1)
            p.iconst(13, SM.MIX_BUF)
            p.iop(13, 13, "+", 12)
            p.seti(1, 13)
            p.ldi(3, 0, 1)
            p.fop(3, 3, "+", 2)
            p.sti(0, 1, 3)
            p.iconst(12, 1)
            p.iop(1, 12, "+", 1)
            p.st(C["pvk"], 1)
        _loop16(p, C, word, 64)

    def armed_or_recording():
        p.ld(0, C["rst"])
        p.iconst(12, 1)
        p.if_(0, "GE", 12, lambda: (p.iconst(12, 2), p.if_(0, "LE", 12, live, kind="i")), kind="i")

    def src_in():
        p.ld(0, C["rsrc"])
        p.ifz(0, "EQ", armed_or_recording)
    p.ld(0, SM.REC_MON)
    p.ifz(0, "NE", src_in)


def _loop16(p: Prog, C, body, n: int = 16) -> None:
    """for n (16) times body(); the count in pvk (body() counts it up from 0)"""
    top = p.label("pv")
    p.place(top)
    if p.run:
        while True:
            body()
            if p.mem.get(C["pvk"]) >= n:
                return
    body()
    p.ld(0, C["pvk"])
    p.iconst(12, n)
    p.e("COMP(R0, R12);")
    p.jump("LT", top)


def pvmix_program(L: Layout, prefix: str = "pv") -> str:
    """pvmix.asm: the driver's JUMP at PVMIX_SITE_SW comes here; on to the stock call."""
    C = L.C
    p = Prog("emit", prefix=prefix)
    p.raw("// pvmix.asm -- the recorder's preview, added to the main mix after the engine")
    p.raw("// (docs/sampler.md, v0.25). GENERATED by scripts/gen_smp_asm.py from")
    p.raw("// dnfw.sampler.program.pvmix; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_pvmix.;")
    p.raw("wr_pvmix.:")
    save = PVMIX_SAVE + (PVMIX_SAVE_TAPE if CLIP and TAPE else ())
    for r in save:
        p.st(C[f"pvs{r}"], r)
    p.e(f"DM({C['pvsi']:#x}) = I1;")
    if CLIP and TAPE:                         # RIFT v0.56: TAPE's index registers and its subroutines' return
        p.e(f"DM({C['pvsi4']:#x}) = I4;")
        p.e(f"DM({C['pvsi12']:#x}) = I12;")
    pvmix(p, L)
    if p.subs:                                 # RIFT v0.56: TAPE's subroutines here, jumped over: the stock call and the
        over = p.label("subs")                 # JUMP back stay the object's last four (dsp.pvmix_object, the runner)
        p.jump("", over)
        p.emit_subs()
        p.subs.clear()
        p.place(over)
    if CLIP and TAPE:
        p.e(f"I12 = DM({C['pvsi12']:#x});")
        p.e(f"I4 = DM({C['pvsi4']:#x});")
    p.e(f"I1 = DM({C['pvsi']:#x});")
    for r in save:
        p.ld(r, C[f"pvs{r}"])
    for w in PVMIX_TAIL:                      # the stock call, copied in by the build
        p.e(f"R0 = {w:#x};", "placeholder: the stock instruction")
    # the call returns here when it returns through the PC stack (a CJUMP's return
    # address is the instruction after its delay slots): on as stock, after them
    p.e("JUMP 0x1c9fdb;", "the driver, after its call of 0x1c9d3f")
    p.emit_subs()
    p.raw(".wr_pvmix..end:")
    p.raw("      .type wr_pvmix.,STT_FUNC;")
    return p.text()


def pvmix_run(L: Layout, mem) -> Prog:
    p = Prog("run", mem=mem)
    pvmix(p, L)
    return p


def emit_bus(p: Prog) -> None:
    """RIFT v0.17: BUS (SM.SRC_BUS): SM.BUS_BLK = the sum of the tracks in SM.BUS_MASK_DM's bits, each
    its block as TRK<t> reads it (SM.TRK_BUF + TRK_STRIDE t: L 32 floats, R at + 0x80). fascia.asm
    makes it each block the recorder's source is BUS; the recorder reads it the next block"""
    p.iconst(9, SM.BUS_BLK)
    p.seti(4, 9)
    p.iconst(0, 0)
    p.loop_r(15, 64, lambda: p.stpost(4, 0))
    p.iconst(0, 1)
    p.st(SM.BUS_T_DM, 0)                      # the track's bit
    p.iconst(0, SM.TRK_BUF)
    p.st(SM.BUS_SRC_DM, 0)                    # its block

    def one():
        p.ld(9, SM.BUS_MASK_DM)
        p.ld(10, SM.BUS_T_DM)
        p.iop(9, 9, "AND", 10)

        def add():
            p.ld(9, SM.BUS_SRC_DM)
            p.seti(1, 9)
            p.iconst(9, SM.BUS_BLK)
            p.seti(4, 9)

            def acc():
                p.ldpost(0, 1)
                p.ldi(3, 0, 4)
                p.fop(3, 3, "+", 0)
                p.stpost(4, 3)
            p.loop_r(15, 64, acc)
        p.ifz(9, "NE", add)
        p.ld(10, SM.BUS_T_DM)
        p.iop(10, 10, "+", 10)
        p.st(SM.BUS_T_DM, 10)
        p.ld(9, SM.BUS_SRC_DM)
        p.iconst(12, SM.TRK_STRIDE)
        p.iop(9, 12, "+", 9)
        p.st(SM.BUS_SRC_DM, 9)
    p.loop(SM.BUS_CNT_DM, 16, one)
