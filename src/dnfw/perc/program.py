"""PERC's whole DSP program: the type-5 loop (in Waverider's former place), one voice a
slot, the machines (dnfw.perc.machines), written once for both backends (dnfw.perc.dsl).

`voice(p, L, t)` is one slot's block -- what run mode executes as the model, and what the
SHARC runner holds the assembled code to. `program(L, ...)` adds the loop around it: the
register save the per-track chain expects (PING's tail restores it), the 16 slots, and the
jump on to RESONATOR's entry.
"""

from __future__ import annotations

import math

from . import machines as M
from .dsl import Prog
from ..md import voice as MDV
from ..md import core as MDK

MD_LEVEL = 1.4                            # the Machinedrum's full scale on a DN2 track: v0.22 +6 dB (0.7 in v0.17..v0.21),
                                          # its default hits as loud as WaveTone's and FM Tone's default notes

SAVE = 0x2DDE00                          # the save area PING's tail restores from
SAVE_REGS = [f"R{k}" for k in range(16)] + ["I0", "I1", "I2", "I3", "I4", "I5", "I12",
                                            "M0", "M1", "M2", "M3", "M4"]
NOTE_CELLS = 0x254B14
TRIG_WORD = 0x25C4AC
BUFFERS = 0x254A60
RECORDS, RECORD_STRIDE = 0x2554B8, 0x234
MACHINE_TYPE = 5
# RIFT (owner, 2026-11-13: "remove md and mm"): no Machinedrum or Monomachine voice. This program
# is only the DSP chain's head: the register save, the voice order (mnm_ages, which FASCIA and
# the sample machines read), the guard's frame bookkeeping, then the jump to smp.asm. Their
# code, tables and state are not in the image (dnfw.waverider.dsp). One constant: False puts
# the mod's PERC loop back.
RIFT = True
# v0.26: the Monomachine's synth machines (docs/mnm.md), each its own machine type, in PERC's
# voice: type -> index in dnfw.mnm.machines.MACHINES
from ..mnm import machines as _mnm_types   # noqa: E402
MNM_TYPES = {t: k for k, t in enumerate(_mnm_types.TYPES)}   # 6, 7 (CZ's and RESONATOR's until v0.25), 14..
MNM_LEVEL = 0.25                         # a Monomachine machine's full scale on a DN2 track
# v0.27: each machine's own (owner: MNM-1 was quiet). 0.25 put SID's default sound at a peak
# of 0.046 on its track's buffer, DPRO Wave's 0.022, DDRW's 0.26, DENS's 0.13, VO-6's 0.015,
# where the Machinedrum machines peak at 1.0..1.4 (the model, 2026-10-27); each now peaks
# about 1.0 at its defaults. MODULES order (SID, WAVE, DDRW, DENS, VO-6).
MNM_LEVELS = (5.4, 11.5, 0.95, 2.0, 16.5)
# v0.26: the DSP's room for the Monomachine voices. They never go quiet (as on the
# Monomachine, a voice plays until the next note), and one costs as much as two to ten of
# the Machinedrum's, so each block they are rendered in track order while their cost (the
# instructions a DN2 block takes, measured in the model at the most each can take,
# test_perc_live) fits MNM_BUDGET; a track past it plays silence that block. About half of
# what the SHARC has free beside the stock engines (docs/sharc-load.md: ~250,000 cycles).
MNM_COST = {"SID 6581": 60_000, "DPRO-WAVE": 34_000, "DPRO-DDRW": 78_000, "DPRO-DENS": 70_000,
            "VO-6": 75_000}
# v0.36: no longer the limit (the owner and a tester: two voices at most on a Monomachine
# track). 150,000 fitted 2 SID / VO-6 / DENS and 1 DDRW whatever the DSP's real time; it came
# before the frame guard (v0.27), which measures the frame and leaves out (v0.36: steals) the
# oldest voices that do not fit. Kept as a ceiling far above what sixteen voices can reach.
MNM_BUDGET = 1_000_000
# v0.29: which Monomachine voices get the budget: the newest first (the owner, 2026-10-28:
# with the DN2's dynamic voice allocation each note lands on a new voice; the older ones,
# which never go quiet, kept the budget in slot order, so most new notes were silent --
# CZ's v0.10 bug again, docs/cz.md). At PERC's entry every slot gets a key, its age in
# blocks (0 the block it is triggered) times 16 plus the slot, or NONE for a slot not on a
# Monomachine machine; a voice plays if the costs of the voices with smaller keys, and its
# own, fit the budget. In the Monomachine scratch's free tail (dnfw.mnm.core uses < 4 KB).
MNM_KEYS_OFF, MNM_COSTS_OFF = 0x3000, 0x3040
# v0.29: and every voice of ours (PERC, the Monomachine's, the sample machines') is rendered
# newest first: the owner's PERC test (TRX-CY, dynamic allocation) heard voices 1-8 and
# then silence -- the ringing older voices took the frame in slot order and the guard
# skipped every newer one. ORDER: the slots by key, the newest first (the ones not ours
# last); PERC's loop and the sample machines' loop walk it (their own index words).
ORDER_OFF, RANK_U, RANK_N, PERC_I, SMP_I = 0x3080, 0x30C0, 0x30C4, 0x30C8, 0x30CC
# v0.29: a Monomachine voice rests once its sound has died away after the AMP envelope (the
# owner: two Monomachine tracks sounding, a third stayed silent -- the budget held by voices
# whose notes had ended long before). At PERC's entry a type-5 track's buffer still holds
# its last block as the chain left it, after AMP (measured in the runner); QUIET_BLOCKS
# blocks under QUIET_LEVEL there, no note, and the voice rests: no cost, silent, until its
# next note. QUIET counts each slot's blocks at RESTS_OFF.
RESTS_OFF = 0x3100
# v0.36: the frame guard's strikes against each slot since its note: a voice left out a second
# time in one note is stolen (rests until its next note); once is a one-block gap (a note's
# first blocks cost the most: DDRW's chord lost three of its four voices to the attack alone)
STRIKES_OFF = 0x3140
STEAL_STRIKES = 2
# RIFT v0.11 (a tester's report, 2026-11-19: on a CPU-limited track a held chord lost its
# notes to a melody played over it, and to one of its own notes re-struck on REUSE): each slot's
# note-off (the frame's mask 36, low half, bit u: OFF_WORD) sets its RELEASED word, its next
# note clears it; a released voice's key gets RELEASED_BIAS, so every voice still held is
# rendered (and so kept) before any released one's tail. Among the held, and among the
# released, the newest first, as v0.29. Power-on garbage reads as released until the slot's
# first note: only the order changes.
RELS_OFF = 0x3180                          # 16 words; FASCIA's MISC_OFF starts at 0x3200
SORTS_OFF = 0x31C0                         # 16 words: each slot's key as ORDER sorts it
OFF_WORD = 0x25C4B0                        # the frame's mask 36: the note-off, low half, bit u
RELEASED_BIAS = 1 << 30                    # above every age key (< 2^30), below MNM_NONE
MNM_QUIET_LEVEL = 2.0 ** -16                # -96 dB: an AMP envelope's tail and a filter's are under it
MNM_QUIET_BLOCKS = 64                      # 43 ms
# stabilization (the Stability Auditor's F18, 2026-12-11): RIFT's quiet_rest waits 1,500 blocks (1 s) of post-AMP silence,
# not 64: a level, a filter or an LFO that dips the track for 43 ms no longer ends a released tail for good. The
# Monomachine's own rests keep MNM_QUIET_BLOCKS. QUIET_REST_64 = True puts v0.56's 64 back.
QUIET_REST_64 = False
RIFT_QUIET_BLOCKS = MNM_QUIET_BLOCKS if QUIET_REST_64 else 1500


# the owner's two-day order, item 3 (2026-12-23): the quiet meter (is a slot's block, as the chain left it, under
# MNM_QUIET_LEVEL?) as one leaf that compares magnitudes as integers and stops at the first 8 samples that are not quiet:
# the same answer on every finite block. False: a loop for each of the 16 slots, its count in L2 (18 cycles a sample).
QUIET_LEAF = True


def _quiet_leaf(p: Prog) -> None:
    """R0 the slot's buffer -> R6 1 if its 32 |samples| are all under MNM_QUIET_LEVEL, else 0. Clobbers R0, R7, R12, R13, I4."""
    def leaf():
        p.seti(4, 0)
        p.iconst(13, 0x7FFFFFFF)
        p.iconst(12, 0x37800000)               # MNM_QUIET_LEVEL's bits (2^-16)
        p.iconst(6, 0)

        def group(k: int):
            p.iconst(7, 0)
            for _ in range(8):
                p.ldpost(0, 4)
                p.iop(0, 0, "AND", 13)
                p.iop(7, 7, "MAX", 0)
            p.if_(7, "LT", 12, (lambda: group(k + 1)) if k < 3 else (lambda: p.iconst(6, 1)), kind="i")
        group(0)
    p.call("quiet", leaf)


def quiet_rest(p, quiet: int | None, slot_word, rest) -> None:
    """RIFT v0.41 (the owner, 2026-12-01: "cant we just cut the note off after it's silent?"): a
    voice that never ends by itself (ORGAN, CONTOUR, SPALL; STRATA at DETH 127) rests, REST(), once its track's buffer
    has stayed under MNM_QUIET_LEVEL after the AMP for RIFT_QUIET_BLOCKS blocks (1 s since F18; 64 until v0.56) since its note: the
    count mnm_ages keeps for every slot of ours (RESTS_OFF, QUIET; a note sets it to 0, so a note
    this block always plays). SLOT_WORD(base): I1 = base + 4 t. QUIET None (a bench): nothing read.
    RIFT v0.41 (the release review's Q-B1, Q-B2): only a RELEASED voice rests (mnm_ages's RELS word: its
    note-off came and no note since), as SILT's rule: a held SPALL note goes on through the silences between
    its events, and a held note whose level is brought down and up again comes back. Clobbers R0, R12, I1."""
    if quiet is None:
        return
    slot_word(quiet + (RELS_OFF - RESTS_OFF))

    def held_or_quiet():
        slot_word(quiet)
        p.ldi(0, 0, 1)
        if QUIET_REST_64:
            p.iconst(12, RIFT_QUIET_BLOCKS)
        else:
            from . import guard as _Gq
            p.ld(12, _Gq.QUIET_N)              # (F21: the walk sets it each block: 1,500, or 64 on a full frame)
        p.if_(0, "GE", 12, rest, kind="i")
    p.ldi(0, 0, 1)
    p.ifz(0, "NE", held_or_quiet)
MNM_SCRATCH = 0x200A4000                   # dsp.MNM_SCRATCH_L2 (v0.32: L2; test_waverider_dsp holds them equal)
ORDER = MNM_SCRATCH + ORDER_OFF
MNM_AGE_TOP = (1 << 24) - 1                 # (2^26 until stage 2: LOCK_BIAS above the ages; 3 hours)
LOCK_BIAS = 1 << 28                        # guard.LOCK_ORDER: a held unlocked voice after the held locked ones; a released locked one last
MNM_NONE = 0x7FFFFFF0
SEED = 0x2545F491
OFF_LEVEL = 0.0002


def t146(p: Prog, d: int, t: int) -> None:
    """Rd = 146 Rt. Clobbers R12, R13."""
    p.lsh(12, t, 7)
    p.lsh(13, t, 4)
    p.iop(12, 12, "+", 13)
    p.lsh(13, t, 1)
    p.iop(d, 12, "+", 13)


def half(p: Prog, d: int, off: int, k146: int) -> None:
    """Rd = the frame copy's 16-bit word at offset OFF for this slot (Rk146 = 146 t).
    Clobbers R0, R1, R12, I1 (and I12 where it is a leaf: RIFT v0.50, HALF_LEAF below)."""
    p.iconst(12, M.FRAME + off)
    p.iop(0, 12, "+", k146)
    if getattr(p, "HALF_LEAF", False) and not p.in_sub:
        # RIFT v0.50 (fascia.asm at its L2 span's end): the read as one leaf for the whole program, called
        # with the word's address in R0 and answering in R0 (the same instructions, so the same clobbers,
        # bit for bit): 6 instructions a read, not 12
        def leaf():
            was, p.scr_on = getattr(p, "scr_on", False), False    # its constants never from FASCIA's pool (I5)
            _half_body(p, 0)
            p.scr_on = was
        p.call("half", leaf)
        if d != 0:
            p.ipass(d, 0)
        return
    _half_body(p, d)


KNOBS_FAST = True       # 2026-12-23: the engines' knobs read by knobs_fast; False: each engine's own loop over its records in the DDR


def knobs_fast(p: Prog, recs: list, eff: int, k146: int, t_word: int, unit: float = 0.0, ints: tuple = (), fine: tuple = ()) -> None:
    """The knobs of the slot whose number is at T_WORD (Rk146 = 146 t) to EFF, EFF + 4, ... as floats: RECS, one [frame offset, top, options, scale's
    bits] a knob (the engines' _krec), are in the code, not read from the DDR on every block (10 cycles a word: 128 words for 32 knobs). The values are
    the loops', bit for bit. UNIT: each knob times it (FASCIA 2's 1/127); INTS: the knobs (by index) kept as whole numbers.
    A slot's words begin on a whole word for an even t and a half word on for an odd one. A knob at an even half word is then in the same word, its low
    half or its high one: I4 and the shift R1 (16 or 0); one at an odd half word is the word's high half or the next word's low one: I1 and the shift R5
    (0 or 16). (Two copies of the code, one for each, were 11 KB; this is a third of it.) Clobbers R0, R1, R4, R5, R6, R10, R12, R13, R14, I1, I4."""
    base = min(r[0] for r in recs) & ~3
    assert (M.FRAME + base) % 4 == 0 and 146 % 4 == 2
    p.iconst(12, M.FRAME + base)
    p.iop(0, 12, "+", k146)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(4, 0)
    p.seti(1, 0)
    p.ld(4, t_word)
    p.iconst(12, 1)
    p.iop(4, 4, "AND", 12)
    p.iconst(1, 16)
    p.iconst(5, 0)

    def odd():
        p.iconst(12, 4)
        p.iop(0, 12, "+", 0)
        p.seti(1, 0)
        p.iconst(1, 0)
        p.iconst(5, 16)
    p.ifz(4, "NE", odd)
    p.iconst(12, 0)
    p.iconst(10, 127)
    p.fconst(6, 0.502)
    if unit or fine:
        p.fconst(14, unit if unit else 1.0 / 256.0)
    # 0.62-t23: FINE, the knobs (by index) whose word's low byte is kept, a fraction of a knob step (0 but under an LFO, a slide, a p-lock's glide)
    assert not fine or (not unit and not set(fine) & set(ints) and all(recs[j][1:] == [127, 0, 0] for j in fine))
    for j, (off, top, n, scale) in enumerate(recs):
        half_ = (off - base) >> 1
        p.ldi(0, half_ >> 1, 1 if half_ & 1 else 4)
        p.lshr(0, 0, 5 if half_ & 1 else 1)
        if j in fine:
            p.lsh(4, 0, -16)
            p.iconst(13, 0x7F00)
            p.iop(4, 4, "MIN", 13)
            p.float_(4, 4, 12)
            p.fop(4, 4, "*", 14)
            p.st(eff + 4 * j, 4)
            continue
        p.lsh(4, 0, -24)
        if top != 127:
            p.iconst(13, top)
        p.iop(4, 4, "MIN", 10 if top == 127 else 13)
        if scale:
            p.float_(4, 4, 12)
            p.iconst(13, scale)
            p.fop(4, 4, "*", 13)
            p.fop(4, 4, "+", 6)
            p.trunc(4, 4)
        if n:
            p.iconst(13, n)
            p.mul_ssi(4, 4, 13)
            p.lsh(4, 4, -7)
            p.iconst(13, n - 1)
            p.iop(4, 4, "MIN", 13)
        if j not in ints:
            p.float_(4, 4, 12)
            if unit:
                p.fop(4, 4, "*", 14)
        p.st(eff + 4 * j, 4)


def fine_scaled(p: Prog, k146: int, slot: int, top: int, scale: int, to: int) -> None:
    """0.62-t23: a knob on a record of 0..TOP (SCALE its bits) with its fraction: between the two whole knobs its word lies between, in proportion; a whole
    word's value is knobs_fast's. Clobbers R0, R1, R2, R4, R5, R6, R12, R13, I1"""
    p.ipass(10, k146)
    half(p, 4, 168 + 2 * slot, 10)
    p.iconst(12, top << 8)
    p.iop(4, 4, "MIN", 12)
    p.lsh(5, 4, -8)
    p.iconst(12, 255)
    p.iop(4, 4, "AND", 12)
    p.iconst(12, 0)
    p.float_(4, 4, 12)
    p.fconst(6, 1.0 / 256.0)
    p.fop(4, 4, "*", 6)                         # the fraction
    p.float_(5, 5, 12)
    p.fconst(6, 1.0)
    p.fop(6, 5, "+", 6)
    p.iconst(13, scale)
    p.fop(5, 5, "*", 13)
    p.fop(6, 6, "*", 13)
    p.fconst(13, 0.502)
    p.fop(5, 5, "+", 13)
    p.fop(6, 6, "+", 13)
    p.trunc(5, 5)
    p.trunc(6, 6)
    p.float_(5, 5, 12)
    p.float_(6, 6, 12)
    p.fop(6, 6, "-", 5)
    p.fop(4, 4, "*", 6)
    p.fop(4, 5, "+", 4)
    p.st(to, 4)


def _half_body(p: Prog, d: int) -> None:
    """half's read: R0 the word's byte address -> Rd. Clobbers R0, R1, R12, I1"""
    p.iconst(12, 2)
    p.iop(1, 0, "AND", 12)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(1, 0)
    p.ldi(d, 0, 1)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def raw_type(p: Prog, d: int) -> None:
    """Rd = this slot's machine type as the ColdFire sent it: the frame's header word at
    148 + 2 t (v0.13). The record's copy (+0x1b4) is the lookup's answer, which is 5 for
    PERC and for every sample machine (types 8..12 borrow PERC's engine slot, the one
    path through the stock code the runner and the instrument have proven), so the frame
    word tells them apart. Needs C['t'] in R9; clobbers R0, R1, R10, R12, I1."""
    p.iop(10, 9, "+", 9)
    half(p, d, 148, 10)


def mnm_ages(p: Prog, L: M.Layout) -> None:
    """v0.29: every slot's key and Monomachine cost for this block (MNM_KEYS_OFF), and the
    slots in key order (ORDER_OFF). Clobbers R0-R14, I1."""
    from ..mnm import machines as MNM
    from ..sampler import machines as SMx
    keys = L.md.mnm.scratch + MNM_KEYS_OFF
    costs = L.md.mnm.scratch + MNM_COSTS_OFF
    p.ld(3, TRIG_WORD)
    p.lsh(3, 3, -16)                           # the slots' note triggers
    from ..perc import guard as Gk
    if Gk.KEPT_FIRST:                          # the strikes kept one block only: KEPT_NOW less those counted 2 or more (C1, C2)
        p.ld(0, Gk.KEPT_C1)                    # (JTYPE borrowed: written again by every JUNCTION strike's ask before it is read)
        p.ld(1, Gk.KEPT_C2)
        p.iop(0, 0, "OR", 1)
        p.ld(1, Gk.KEPT_NOW)
        p.iop(0, 0, "AND", 1)
        p.iop(1, 1, "-", 0)
        p.st(Gk.JTYPE, 1)
    rels = L.md.mnm.scratch + RELS_OFF
    sorts = L.md.mnm.scratch + SORTS_OFF
    for u in range(16):
        # v0.11: the slot's RELEASED word: its note-off sets it, its note clears it (a note wins)
        p.ld(0, OFF_WORD)
        p.iconst(12, 1 << u)
        p.iop(0, 0, "AND", 12)
        p.ifz(0, "NE", lambda u=u: (p.iconst(0, 1), p.st(rels + 4 * u, 0)))
        p.iop(0, 3, "AND", 12)
        p.ifz(0, "NE", lambda u=u: (p.iconst(0, 0), p.st(rels + 4 * u, 0)))
        p.iconst(10, 2 * u)
        half(p, 2, 148, 10)                    # the slot's machine type, as raw_type
        p.iconst(4, 0)
        p.iconst(14, 0)                        # R14: ours (PERC, Monomachine, a sample machine)
        for typ, k in ({} if RIFT else MNM_TYPES).items():
            p.iconst(12, typ)
            p.if_(2, "EQ", 12, lambda c=MNM_COST[MNM.NAMES[k]]: (p.iconst(4, c), p.iconst(14, 1)), kind="i")
        from ..fascia import machines as FSx
        # PERC, the sample machines (v0.44: 8..13 and BOUNCE's 17), v0.45 FASCIA's 18: tested as
        # runs of consecutive types (5; 8..13; 17..18), a compare or two each, not one a type
        # (the loop is unrolled 16 times: the DSP's 1 MiB upload buffer)
        from ..organ import machines as OGx    # RIFT: ORGAN (19), in FASCIA's walk: ours too
        from ..silt import machines as SLx     # RIFT: and SILT (20)
        from ..ligature import machines as LGx  # RIFT: and LIGATURE (21)
        from ..junction import machines as DGx     # RIFT v0.43: and JUNCTION (22, DIGIDRUM's slot)
        from ..plateau import machines as PLx       # RIFT v0.17: and PLATEAU (24)
        from ..contour import machines as CTx       # RIFT v0.19: and CONTOUR (25)
        from ..spall import machines as SPx         # RIFT v0.25: and SPALL (26)
        from ..contact import machines as CNx       # RIFT: and CONTACT (27), the FX machine
        from ..chorus import machines as CHx        # RIFT v0.33: and CHORUS (28), an FX machine
        from ..strata import machines as STx        # RIFT v0.41: and STRATA (29)
        for lo, hi in _runs(((() if RIFT else (MACHINE_TYPE,)) + (*SMx.TYPES, FSx.TYPE, OGx.TYPE, SLx.TYPE, LGx.TYPE, DGx.TYPE, PLx.TYPE, CTx.TYPE, SPx.TYPE, CNx.TYPE, CHx.TYPE, STx.TYPE))):
            p.iconst(12, lo)
            if lo == hi:
                p.if_(2, "EQ", 12, lambda: p.iconst(14, 1), kind="i")
            else:
                p.if_(2, "GE", 12, lambda hi=hi: (p.iconst(12, hi),
                                                  p.if_(2, "LE", 12, lambda: p.iconst(14, 1), kind="i")), kind="i")
        p.st(costs + 4 * u, 4)

        def mnm(u=u):
            rests = L.md.mnm.scratch + RESTS_OFF
            p.iconst(12, 1 << u)
            p.iop(12, 3, "AND", 12)

            def struck():
                p.iconst(0, 0)
                p.st(rests + 4 * u, 0)
                p.st(L.md.mnm.scratch + STRIKES_OFF + 4 * u, 0)    # v0.36: a new note, no strikes

            def listen():                      # the block the chain left in its buffer
                p.ld(0, BUFFERS + 4 * u)
                if QUIET_LEAF:
                    _quiet_leaf(p)
                    p.ld(0, rests + 4 * u)
                    p.ifz(6, "NE", lambda: (p.iconst(12, 1), p.iop(0, 12, "+", 0)), lambda: p.iconst(0, 0))
                    p.st(rests + 4 * u, 0)
                    return
                p.seti(4, 0)
                p.fconst(7, 0.0)

                def peak():
                    p.ldpost(6, 4)
                    p.fop(7, 7, "MAX", 6)
                    p.fconst(13, 0.0)
                    p.fop(6, 13, "-", 6)
                    p.fop(7, 7, "MAX", 6)
                p.loop(L.md.mnm.scratch + RANK_N, 32, peak)
                p.ld(0, rests + 4 * u)
                p.fconst(12, MNM_QUIET_LEVEL)
                p.if_(7, "LT", 12, lambda: (p.iconst(12, 1), p.iop(0, 12, "+", 0)), lambda: p.iconst(0, 0))
                p.st(rests + 4 * u, 0)
            p.ifz(12, "NE", struck, listen)
            p.ld(0, rests + 4 * u)
            p.iconst(12, MNM_QUIET_BLOCKS)
            p.if_(0, "GE", 12, lambda: (p.iconst(4, 0), p.st(costs + 4 * u, 4)), kind="i")   # resting: free
            p.ld(13, keys + 4 * u)
            p.lsh(13, 13, -4)                  # its age last block
            p.iconst(12, MNM_AGE_TOP)
            p.if_(13, "LT", 12, lambda: (p.iconst(12, 1), p.iop(13, 13, "+", 12)), kind="i")
            p.iconst(12, 1 << u)
            p.iop(12, 3, "AND", 12)
            # RIFT v0.48 (the owner's crushed JUNCTION hits; the runner's dcrush): on a JUNCTION or SILT slot a note
            # struck again only because it was kept (left out on its block: KEPT_NOW) is not the newest: it ranks as
            # struck when it first was, so hits struck together play in the order they started and the overflow
            # waits, instead of each kept one outranking (and starving) the ones already sounding. FASCIA's held
            # chord notes keep v0.42's way (kept: the newest)
            from ..perc import guard as G_
            from ..junction import machines as DGk
            from ..silt import machines as SLk

            def unkept(u=u):
                p.ld(0, G_.JTYPE if G_.KEPT_FIRST else G_.KEPT_NOW)
                p.iconst(1, 1 << u)
                p.iop(0, 0, "AND", 1)

                p.ifz(0, "NE", lambda: p.iconst(12, 0))
            # (the review's G-C2: the same two machines as guard.SHORT_STAMPS, by type here, by stamp there)
            assert G_.SHORT_STAMPS == ((5,) if G_.SILT_RESTS else (3, 5)), "JUNCTION's stamp (and SILT's: its rank here stays): change this list with them"
            for ty_ in (DGk.TYPE, SLk.TYPE):
                p.iconst(1, ty_)
                p.if_(2, "EQ", 1, unkept, kind="i")
            p.ifz(12, "NE", lambda: p.iconst(13, 0))    # a note this block: the newest
            p.lsh(13, 13, 4)
            p.iconst(12, u)
            p.iop(13, 13, "OR", 12)
            p.st(keys + 4 * u, 13)
            # v0.11: ORDER sorts a copy: a released voice's key + RELEASED_BIAS (the key itself
            # keeps the age for the next block)
            p.ld(0, rels + 4 * u)
            p.ifz(0, "NE", lambda: (p.iconst(12, RELEASED_BIAS), p.iop(13, 13, "+", 12)))
            p.st(sorts + 4 * u, 13)

        def none(u=u):
            p.iconst(5, MNM_NONE | u)
            p.st(keys + 4 * u, 5)
            p.st(sorts + 4 * u, 5)
        p.ifz(14, "NE", mnm, none)
    from . import guard as _G0   # noqa: PLC0415
    if _G0.FAIR_TURNS:   # (RIFT v0.35: off, the owner's choice; perc.guard.FAIR_TURNS)
        # RIFT v0.34 (fair turns): a held voice left out last block with sound to make goes just behind this
        # block's new notes (its sort key age 1), so it is tried early, on its real cost, and the voices left out
        # take turns; a released one keeps its place. One loop over the slots (R9 u, R10 its bit, R11 the mask, R13 scratch)
        from . import guard as _G   # noqa: PLC0415
        p.iconst(9, 0)
        p.iconst(10, 1)
        p.ld(11, _G.LASTSKIP)

        def turn():
            p.iop(0, 11, "AND", 10)

            def held():
                p.lsh(12, 9, 2)
                p.iconst(13, rels)
                p.iop(12, 13, "+", 12)
                p.seti(1, 12)
                p.ldi(0, 0, 1)

                def put():
                    p.lsh(12, 9, 2)
                    p.iconst(13, sorts)
                    p.iop(12, 13, "+", 12)
                    p.seti(1, 12)
                    p.iconst(0, 1 << 4)
                    p.iop(0, 9, "OR", 0)
                    p.sti(0, 1, 0)
                    # (the v0.34 review's B1: and in its kept key, so it ages from there: it stays ahead of the
                    # voices that have not waited, and the turn goes round them all, not between the last two)
                    p.lsh(12, 9, 2)
                    p.iconst(13, keys)
                    p.iop(12, 13, "+", 12)
                    p.seti(1, 12)
                    p.sti(0, 1, 0)
                p.ifz(0, "EQ", put)
            p.ifz(0, "NE", held)
            p.iconst(12, 1)
            p.iop(9, 9, "+", 12)
            p.iop(10, 10, "+", 10)
        # (the review's saving: nothing left out last block, no loop)
        p.ifz(11, "NE", lambda: p.loop(L.md.mnm.scratch + RANK_N, 16, turn))
    if RIFT:
        # RIFT v0.41 (QA's deep read of v0.39, B4): the FX machines (CONTACT 27, CHORUS 28) walked first. They sit on
        # one long note, so by age they were always last in the order and the first left out on a short block, their
        # output zeroed for that block and back the next: a click on the effect, on the heaviest projects. Their cost
        # is steady and known; their sort key gets its top bit set (the order's compare is signed), so every FX slot
        # comes before every synth voice and the FX slots keep their own order by age among themselves (the newest
        # note of an FX track is walked first and owns the track's block, CONTACT's one-voice rule). One loop over
        # the slots (not unrolled: the DSP's upload room). R9 u; R2 its type (half() clobbers R0, R1, R12, I1).
        from ..contact import machines as _CN
        from ..chorus import machines as _CH
        assert _CH.TYPE == _CN.TYPE + 1
        p.iconst(0, 0)
        p.st(L.md.mnm.scratch + RANK_U, 0)
        lock_order = Gk.LOCK_ORDER
        if lock_order:                         # R14: the locked voices, bit u (the settings' second word, high half; no magic: none)
            from ..waverider import dsp as _D
            p.iconst(12, _D.SMP_POOL_DDR + SMx.SETS_AREA)
            p.seti(1, 12)
            p.ldi(0, 0, 1)
            p.ldi(14, 1, 1)
            p.iconst(12, SMx.SETS_MAGIC)
            p.if_(0, "NE", 12, lambda: p.iconst(14, 0), kind="i")
            p.lsh(14, 14, -16)
            if Gk.NEWEST_KEPT:
                p.ld(15, Gk.LASTBITS)

        def fx_first():
            p.ld(9, L.md.mnm.scratch + RANK_U)
            p.iop(10, 9, "+", 9)               # 2 u
            half(p, 2, 148, 10)                # the slot's type
            p.iconst(12, -_CN.TYPE)
            p.iop(12, 12, "+", 2)
            p.lsh(12, 12, -1)                  # 0 for CONTACT or CHORUS (type - 27 is 0 or 1); not 0 otherwise

            def put():
                p.lsh(13, 9, 2)
                p.iconst(11, sorts)
                p.iop(13, 11, "+", 13)
                p.seti(1, 13)
                p.ldi(10, 0, 1)
                p.iconst(12, MNM_NONE)

                def first():
                    p.iconst(12, -0x80000000)
                    p.iop(10, 10, "OR", 12)
                    p.sti(0, 1, 10)            # SORTS[u] |= 1 << 31: first, in age order
                p.if_(10, "LT", 12, first, kind="i")   # (an empty slot, MNM_NONE, stays last)

            def lock():                        # stage 2: + LOCK_BIAS where RELEASED (bit 30 of the key) and locked agree
                p.lsh(13, 9, 2)
                p.iconst(11, sorts)
                p.iop(13, 11, "+", 13)
                p.seti(1, 13)
                p.ldi(10, 0, 1)
                p.iconst(12, MNM_NONE)

                def ours():
                    def aged():                # (struck this block: first, whatever it is)
                        p.lsh(11, 10, -30)     # 1 released
                        p.iop(11, 11, "+", 14)
                        p.iconst(12, 1)
                        p.iop(11, 11, "AND", 12)     # 0 where they agree
                        p.iconst(12, LOCK_BIAS)
                        p.ifz(11, "EQ", lambda: (p.iop(10, 10, "+", 12), p.sti(0, 1, 10)))

                    def not_newest():                # (guard.NEWEST_KEPT)
                        p.iconst(12, 16)
                        p.if_(10, "GE", 12, aged, kind="i")
                    if Gk.NEWEST_KEPT:
                        p.iconst(12, 1)
                        p.iop(12, 15, "AND", 12)
                        p.ifz(12, "EQ", not_newest, lambda: (p.lsh(11, 10, -30), p.ifz(11, "NE", not_newest)))   # (released: its class, as ever)
                    else:
                        not_newest()
                p.if_(10, "LT", 12, ours, kind="i")    # (an empty slot stays last)
            if lock_order:
                p.ifz(12, "EQ", put, lock)
                p.lsh(14, 14, -1)
                if Gk.NEWEST_KEPT:
                    p.lsh(15, 15, -1)
            else:
                p.ifz(12, "EQ", put)
            p.iconst(12, 1)
            p.iop(9, 9, "+", 12)
            p.st(L.md.mnm.scratch + RANK_U, 9)
        p.loop(L.md.mnm.scratch + RANK_N, 16, fx_first)
    # the slots in key order: slot u goes to place (how many keys are smaller)
    order = L.md.mnm.scratch + ORDER_OFF
    p.iconst(0, 0)
    p.st(L.md.mnm.scratch + RANK_U, 0)

    def place():
        p.ld(9, L.md.mnm.scratch + RANK_U)
        p.lsh(12, 9, 2)
        p.iconst(11, sorts)                    # v0.11: the sort keys (keys + the released bias)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(6, 0, 1)                         # slot u's key
        p.iconst(8, 0)
        for v in range(16):
            p.ld(7, sorts + 4 * v)
            p.if_(7, "LT", 6, lambda: (p.iconst(12, 1), p.iop(8, 8, "+", 12)), kind="i")
        p.lsh(12, 8, 2)
        p.iconst(11, order)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.sti(0, 1, 9)                         # ORDER[place] = u
        p.iconst(12, 1)
        p.iop(9, 9, "+", 12)
        p.st(L.md.mnm.scratch + RANK_U, 9)
    p.loop(L.md.mnm.scratch + RANK_N, 16, place)
    from . import guard as _G   # noqa: PLC0415
    if _G.FAIR_TURNS:
        p.iconst(0, 0)
        p.st(_G.LASTSKIP, 0)                   # RIFT v0.34: this block's left-out voices, from here on


def _runs(types) -> list[tuple[int, int]]:
    """the sorted distinct TYPES as runs of consecutive numbers: [(lo, hi), ...]"""
    out = []
    for t in sorted(set(types)):
        if out and t == out[-1][1] + 1:
            out[-1] = (out[-1][0], t)
        else:
            out.append((t, t))
    return out


def order_slot(p: Prog, idx: int) -> None:
    """v0.29: C['t'] (the caller's) = ORDER[the index word IDX]; R9 = it. Clobbers R0, R12, I1."""
    p.ld(0, idx)
    p.lsh(12, 0, 2)
    p.iconst(9, ORDER)
    p.iop(12, 9, "+", 12)
    p.seti(1, 12)
    p.ldi(9, 0, 1)


def voice(p: Prog, L: M.Layout, t: int | None = None) -> None:
    """One slot's block. In run mode T is the slot (also stored at C['t']); in emit mode
    the slot is read from C['t']."""
    C = L.C
    if p.run:
        p.iconst(9, t)
        p.st(C["t"], 9)
    # v0.26: which Monomachine machine (index + 1), 0 for PERC, from the frame's type word
    p.ld(9, C["t"], "t")
    raw_type(p, 2)
    p.iconst(0, 0)
    for typ, k in MNM_TYPES.items():
        p.iconst(12, typ)
        p.if_(2, "EQ", 12, lambda k=k: p.iconst(0, k + 1), kind="i")
    p.st(C["mnm"], 0)
    p.ld(9, C["t"], "t")
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12, "this slot's state")
    p.st(C["sbase"], 12)
    # the trigger
    p.ld(0, TRIG_WORD)
    p.lsh(0, 0, -16)
    p.iconst(1, 1)
    p.ld(9, C["t"])
    _shift_by(p, 1, 9)
    p.iop(0, 0, "AND", 1)
    p.st(C["trig"], 0)
    # TYPE and the eight parameters from the frame
    p.ld(9, C["t"])
    t146(p, 10, 9)
    half(p, 4, M.frame_offset(M.TYPE_REC[1]), 10)
    p.lsh(4, 4, -8)
    p.iconst(12, 127)
    p.iop(4, 4, "MIN", 12)
    p.iconst(12, 0)
    p.float_(4, 4, 12)
    p.fconst(12, MDV.N / 128.0)               # 0..127 over the machines (v0.17)
    p.fop(4, 4, "*", 12)
    p.trunc(4, 4)
    p.ld(5, C["mnm"])                         # v0.26: a Monomachine machine's type picks it
    p.ifz(5, "NE", lambda: (p.iconst(12, MDV.N - 1), p.iop(4, 12, "+", 5)))
    p.st(C["type"], 4)
    for k, (_rid, slot, lo, top) in enumerate(M.PARAMS + M.FX_PARAMS):
        half(p, 4, M.frame_offset(slot), 10)
        p.lsh(4, 4, -8)
        p.iconst(12, -lo)
        p.iop(4, 12, "+", 4)
        p.iconst(12, 0)
        p.iop(4, 4, "MAX", 12)
        p.iconst(12, top)
        p.iop(4, 4, "MIN", 12)
        p.iconst(12, 0)
        p.float_(5, 4, 12)
        p.fconst(12, 1.0 / top)
        p.fop(5, 5, "*", 12)
        p.st(C[f"p{k}" if k < 8 else f"q{k - 8}"], 5)
    # the Machinedrum machine (v0.17, docs/md.md): its slot's words at I3
    p.ld(9, C["t"])
    p.lsh(12, 9, 10)
    p.iconst(11, L.md.state)
    p.iop(12, 11, "+", 12)
    p.seti(3, 12, "this slot's Machinedrum words")
    p.st(L.md.C["mdb"], 12)
    # the slot's buffer
    p.ld(9, C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, BUFFERS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, 0, 1)
    p.seti(4, 0, "the slot's buffer")
    p.st(C["buf"], 0)
    # a slot that has just become PERC starts clean, playing nothing until its first note
    M.v(p, 0, "on")

    def fresh():
        MDV.reset(p, L.md)
        p.iconst(0, 1)
        M.vs(p, "on", 0)
    p.ifz(0, "EQ", fresh)
    # the level, and for a Monomachine machine the note (float semitones, as RESONATOR reads it)
    p.fconst(0, MD_LEVEL)
    p.st(C["lev"], 0)
    p.ld(0, C["mnm"])

    def mnm_note():
        from ..mnm import core as MNC
        for k, lev in enumerate(MNM_LEVELS):    # v0.27: the machine's own level
            p.iconst(12, k + 1)
            p.if_(0, "EQ", 12, lambda lev=lev: (p.fconst(1, lev), p.st(C["lev"], 1)), kind="i")
        p.ld(9, C["t"])
        p.lsh(12, 9, 2)
        p.iconst(11, NOTE_CELLS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(8, 0, 1)
        p.lsh(12, 8, -23)
        p.iconst(13, 0xFF)
        p.iop(12, 12, "AND", 13)
        p.if_(12, "EQ", 13, lambda: p.iconst(8, 0), kind="i")    # NaN, infinite: 0
        p.ifz(8, "LT", lambda: p.iconst(8, 0))                    # negative: 0
        MNC.vws(p, "pitch", 8)
    p.ifz(0, "NE", mnm_note)
    # v0.26: a Monomachine voice only while the block's Monomachine cost fits MNM_BUDGET
    p.iconst(0, 0)
    p.st(C["mskip"], 0)
    p.ld(0, C["mnm"])

    def budget():
        # v0.29: the newer voices' costs first (mnm_ages), then this one's
        keys = L.md.mnm.scratch + MNM_KEYS_OFF
        p.ld(8, C["t"])
        p.lsh(12, 8, 2)
        p.iconst(11, keys)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(6, 0, 1)                         # this slot's key
        p.ldi(1, (MNM_COSTS_OFF - MNM_KEYS_OFF) // 4, 1)   # and its cost
        p.iconst(8, 0)
        for u in range(16):
            p.ld(7, keys + 4 * u)
            p.if_(7, "LT", 6, lambda u=u: (p.ld(5, L.md.mnm.scratch + MNM_COSTS_OFF + 4 * u),
                                           p.iop(8, 8, "+", 5)), kind="i")
        p.iop(8, 8, "+", 1)
        p.ldi(5, (RESTS_OFF - MNM_KEYS_OFF) // 4, 1)    # v0.29: resting (its sound died away)
        p.iconst(12, MNM_QUIET_BLOCKS)
        p.if_(5, "GE", 12, lambda: p.iconst(8, MNM_BUDGET + 1), kind="i")
        p.iconst(12, MNM_BUDGET)
        p.if_(8, "GT", 12, lambda: (p.iconst(0, 1), p.st(C["mskip"], 0)),
              lambda: p.st(C["mcost"], 8), kind="i")
    p.ifz(0, "NE", budget)

    def md_rest():
        # v0.31: a Machinedrum voice rests too once its sound has died away after the AMP
        # (a tester: eight PERC tracks with dynamic allocation stopped all audio; each note
        # takes another voice, and the old ones went on costing a full render each block)
        p.ld(8, C["t"])
        p.lsh(12, 8, 2)
        p.iconst(11, L.md.mnm.scratch + RESTS_OFF)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(5, 0, 1)
        p.iconst(12, MNM_QUIET_BLOCKS)
        p.if_(5, "GE", 12, lambda: (p.iconst(0, 1), p.st(C["mskip"], 0)), kind="i")
    p.ld(0, C["mnm"])
    p.ifz(0, "EQ", md_rest)

    def render():
        p.ld(2, C["trig"])
        p.ld(5, C["type"])
        MDV.block(p, L.md, [C[f"p{k}"] for k in range(8)], 2, 5, level_word=C["lev"])

    def silence():                            # past the budget: this block is silent
        p.ld(0, C["buf"])
        p.seti(4, 0)
        p.fconst(1, 0.0)
        p.loop(C["tmp"], 32, lambda: p.stpost(4, 1))
    p.ld(0, C["mskip"])
    p.ifz(0, "NE", silence, render)
    p.ld(12, C["sbase"])
    p.seti(2, 12, "this slot's state, again")
    p.ld(0, C["mnm"])
    p.ifz(0, "EQ", lambda: fx(p, L))          # the Machinedrum's track effects: PERC's only
    out_guard(p, L)


OUT_LIMIT = 8.0                                # v0.33: our voices' samples, at most (+- 18 dBFS)


def out_guard(p: Prog, L: M.Layout) -> None:
    """v0.33 (Moog, CAT: a PERC track burst into white noise, then all audio went silent until
    a restart -- the signature of a voice blowing up: a resonant filter or a feedback state
    running away to infinity, then NaN, which the stock chain carries into the delay and
    reverb, where it stays). Every sample of the block our voice wrote is held to
    +-OUT_LIMIT; and if one is not finite (infinite or NaN: its exponent all ones), the whole
    block is zeroed and the voice's state cleared (its 'on' word with it: the next block starts
    it fresh, as a new machine), so nothing non-finite ever leaves our code. Uses R0, R12,
    R13, F0, F12, I2, I4 and fxy (a flag, free after the effects)."""
    C = L.C
    p.iconst(0, 0)
    p.st(C["fxy"], 0)
    p.ld(0, C["buf"])
    p.seti(4, 0, "the slot's buffer, the guard")

    def sample():
        p.ldi(0, 0, 4)
        p.lsh(12, 0, -23)
        p.iconst(13, 0xFF)
        p.iop(12, 12, "AND", 13)
        p.if_(12, "EQ", 13, lambda: (p.iconst(13, 1), p.st(C["fxy"], 13)), kind="i")
        p.fconst(12, OUT_LIMIT)
        p.fop(0, 0, "MIN", 12)
        p.fconst(12, -OUT_LIMIT)
        p.fop(0, 0, "MAX", 12)
        p.stpost(4, 0)
    p.loop(C["tmp"], 32, sample)

    def blown():
        # v0.34: the record first (docs/timing-model.md; the owner's O13: P-I machines silent
        # on the same voices every time). Which slot and machine, and the first non-finite
        # word in the voice's P-I delay lines; none: the poison was in the voice's own state
        # (the filters', zeroed here), its input, or the effects
        from . import guard as G
        p.comment("v0.34: the guard's record: count, slot | type << 8, the mask")
        p.ld(1, G.BLOWN_COUNT)
        p.inc(1)                          # RIFT v0.56: was R12 = 1; R1 += R12
        p.st(G.BLOWN_COUNT, 1)
        p.ld(1, C["type"])
        p.lsh(1, 1, 8)
        p.ld(12, C["t"])
        p.iop(1, 1, "OR", 12)
        p.st(G.BLOWN_INFO, 1)
        p.iconst(1, 1)
        p.ld(12, C["t"])
        _shift_by(p, 1, 12)                   # 1 << t
        p.ld(12, G.BLOWN_MASK)
        p.iop(1, 1, "OR", 12)
        p.st(G.BLOWN_MASK, 1)
        p.iconst(1, G.WHERE_NONE)
        p.st(G.BLOWN_WHERE, 1)
        p.iconst(1, 0)
        p.st(C["fxy"], 1, "the scan's index")

        def scan(n: int, tag: int):
            """I5 walks N words; the first non-finite one's index | TAG and bits are kept"""
            def word():
                p.ldpost(1, 5)
                p.lsh(12, 1, -23)
                p.iconst(13, 0xFF)
                p.iop(12, 12, "AND", 13)

                def first():
                    p.ld(13, G.BLOWN_WHERE)
                    p.iconst(12, G.WHERE_NONE)

                    def keep():
                        p.st(G.BLOWN_WORD, 1)
                        p.ld(13, C["fxy"])
                        p.iconst(12, tag)
                        p.iop(13, 13, "OR", 12)
                        p.st(G.BLOWN_WHERE, 13)
                    p.if_(13, "EQ", 12, keep, kind="i")
                p.if_(12, "EQ", 13, first, kind="i")
                p.ld(13, C["fxy"])
                p.iconst(12, 1)
                p.iop(13, 12, "+", 13)
                p.st(C["fxy"], 13)
            p.loop(C["tmp"], n, word)
        # (the delay lines only: the voice's stream holds the tainted output itself, and
        # its machine words hold integers, -1 among them, whose bits are the core's NaN)
        MDK.delay_base(p, L.md, 1)
        p.seti(5, 1, "the P-I delay lines")
        scan(MDK.PI_DELAY_WORDS, G.WHERE_DELAY)
        # then the wipe: the block silent and the voice's state zeroed, so the next block
        # starts it fresh (reset: its words and delay lines cleared). v0.33 stored R0 here,
        # which loop() uses as its counter: the state got 32, 31 .. 1 instead of zeros, its
        # 'on' word with them, so the voice never reset and stayed silent until a power-on
        p.ld(0, C["buf"])
        p.seti(4, 0)
        p.fconst(1, 0.0)
        p.loop(C["tmp"], 32, lambda: p.stpost(4, 1))
        p.ld(12, C["sbase"])
        p.seti(2, 12, "this slot's state, cleared")
        p.iconst(1, 0)
        p.loop(C["tmp"], 32, lambda: p.stpost(2, 1))
    p.ld(0, C["fxy"])
    p.ifz(0, "NE", blown)


def fx(p: Prog, L: M.Layout) -> None:
    """The Machinedrum's track effects on the block the machine just wrote (rv_perc.c
    perc_render): amplitude modulation, a one-band peaking EQ, a high pass and a low pass
    (the band filter). Each runs only when its control turns it on; at the records'
    defaults none does and the block is left as it is. Linear, so run after the machine's
    trim rather than before it."""
    C = L.C
    one = 12

    def q(d, k):
        p.ld(d, C[f"q{k}"])

    # AM: depth, and the phase step a sample (0.1 Hz .. 2.3 kHz)
    q(4, 0)
    p.st(C["amd"], 4)
    p.iconst(5, 0)
    p.st(C["fxam"], 5)
    p.fconst(6, 0.0)
    p.if_(4, "GT", 6, lambda: (p.iconst(5, 1), p.st(C["fxam"], 5)))
    q(8, 1)
    p.fconst(one, 14.5)
    p.fop(8, 8, "*", one)
    M.exp2(p, L, 8, 8)
    p.fconst(one, 0.1 * M.DT)
    p.fop(8, 8, "*", one)
    p.st(C["amdt"], 8)
    # EQ: gain in dB, (EQG - 0.5) x 36: +-18, 0 at the record's default
    q(4, 3)
    p.fconst(one, 0.5)
    p.fop(4, 4, "-", one)
    p.fconst(one, 36.0)
    p.fop(4, 4, "*", one)
    p.st(C["tmp"], 4)
    p.iconst(5, 0)
    p.st(C["fxeq"], 5)

    def eq_on():
        p.iconst(5, 1)
        p.st(C["fxeq"], 5)
        p.ld(4, C["tmp"])
        p.fconst(one, 0.1661)
        p.fop(4, 4, "*", one)
        M.exp2(p, L, 9, 4)
        p.fconst(one, 1.0)
        p.fop(9, 9, "-", one)
        p.st(C["eqm"], 9)                   # 2^(eqg 0.1661) - 1
        q(8, 2)
        p.fconst(one, 8.9)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 40.0)
        p.fop(8, 8, "*", one)                # 40 .. 19 kHz
        M.svf_set(p, L, 3, 8, qc=1.2)
        p.ld(9, C["eqm"])
        p.ld(10, C["s3k"])
        p.fop(9, 9, "*", 10)
        p.st(C["eqm"], 9)                   # eq.k (2^(eqg 0.1661) - 1)
    p.fconst(one, 0.2)
    p.if_(4, "GT", one, eq_on, lambda: (p.fconst(one, -0.2), p.if_(4, "LT", one, eq_on)))
    # the band filter: base FLTF, width FLTW, q 0.5 + FLTQ^2 x 12 / 16129 (0..127 each)
    q(4, 4)
    p.fconst(one, 127.0)
    p.fop(4, 4, "*", one)
    p.st(C["y"], 4)                          # e13
    q(5, 5)
    p.fop(5, 5, "*", one)
    p.st(C["ns"], 5)                         # e14
    q(6, 6)
    p.fop(6, 6, "*", one)
    p.fop(6, 6, "*", 6)
    p.fconst(one, 12.0 / 16129.0)
    p.fop(6, 6, "*", one)
    p.fconst(one, 0.5)
    p.fop(6, 6, "+", one)
    p.st(C["tmp2"], 6)                       # fq
    p.iconst(7, 0)
    p.st(C["fxhp"], 7)
    p.st(C["fxlp"], 7)

    def hp_on():
        p.iconst(7, 1)
        p.st(C["fxhp"], 7)
        p.ld(8, C["y"])
        p.fconst(one, 10.0 / 127.0)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 20.0)
        p.fop(8, 8, "*", one)
        p.ld(6, C["tmp2"])
        M.svf_set(p, L, 4, 8, q=6)
    p.ld(4, C["y"])
    p.fconst(one, 0.5)
    p.if_(4, "GE", one, hp_on)

    def lp_on():
        p.iconst(7, 1)
        p.st(C["fxlp"], 7)
        p.ld(8, C["y"])
        p.ld(5, C["ns"])
        p.fop(8, 8, "+", 5)
        p.fconst(one, 127.0)
        p.fop(8, 8, "MIN", one)
        p.fconst(9, 0.0)
        p.fop(8, 8, "MAX", 9)
        p.fconst(one, 10.0 / 127.0)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 20.0)
        p.fop(8, 8, "*", one)
        p.ld(6, C["tmp2"])
        M.svf_set(p, L, 5, 8, q=6)
    p.ld(5, C["ns"])
    p.fconst(one, 126.5)
    p.if_(5, "LE", one, lp_on)
    # anything on? then once more through the block
    p.ld(0, C["fxam"])
    p.ld(1, C["fxeq"])
    p.iop(0, 0, "OR", 1)
    p.ld(1, C["fxhp"])
    p.iop(0, 0, "OR", 1)
    p.ld(1, C["fxlp"])
    p.iop(0, 0, "OR", 1)

    def run():
        p.ld(0, C["buf"])
        p.seti(4, 0, "the slot's buffer, again")

        def sample():
            p.ldi(0, 0, 4)
            p.st(C["fxy"], 0)

            def am():
                M.v(p, 13, "amph")
                p.ld(12, C["amdt"])
                p.fop(13, 13, "+", 12)
                M.frac(p, 13)
                M.vs(p, "amph", 13)
                M.sin_(p, L, 9, 13)
                p.fconst(12, 0.5)
                p.fop(9, 9, "*", 12)
                p.fop(9, 12, "-", 9)            # 0.5 - 0.5 sin
                p.ld(10, C["amd"])
                p.fop(9, 10, "*", 9)
                p.fconst(12, 1.0)
                p.fop(9, 12, "-", 9)
                p.ld(0, C["fxy"])
                p.fop(0, 0, "*", 9)
                p.st(C["fxy"], 0)
            p.ld(5, C["fxam"])
            p.ifz(5, "NE", am)

            def eq():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 3)
                p.ld(12, C["eqm"])
                p.fop(2, 2, "*", 12)
                p.ld(0, C["fxy"])
                p.fop(0, 0, "+", 2)
                p.st(C["fxy"], 0)
            p.ld(5, C["fxeq"])
            p.ifz(5, "NE", eq)

            def hp():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 4, hp=True)
                p.st(C["fxy"], 3)
            p.ld(5, C["fxhp"])
            p.ifz(5, "NE", hp)

            def lp():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 5)
                p.st(C["fxy"], 1)
            p.ld(5, C["fxlp"])
            p.ifz(5, "NE", lp)
            p.ld(0, C["fxy"])
            p.stpost(4, 0)
        M.samples(p, L, sample)
    p.ifz(0, "NE", run)


def _shift_by(p: Prog, d: int, s: int) -> None:
    """Rd = LSHIFT Rd BY Rs."""
    p.e(f"R{d} = LSHIFT R{d} BY R{s};")
    if p.run:
        n = p.r[s] & 0xFF
        assert n < 32
        p.setR(d, p.r[d] << n)


def program(L: M.Layout, rings_sw: int, prefix: str = "pk") -> str:
    """perc.asm: entered by the block counter's JUMP (in machine5_live's former place)."""
    p = Prog("emit", prefix=prefix)
    p.spill = L.md.C["ash"]
    p.raw("// perc.asm -- PERC, machine type 5 (docs/perc.md): the owner's Ravel PERC machines")
    p.raw("// (TRX, EFM, GND) on the DN2's DSP. GENERATED by scripts/gen_perc_asm.py from")
    p.raw("// dnfw.perc (one program for this text and its model); do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_perc.;")
    p.raw("wr_perc.:")
    for k, r in enumerate(SAVE_REGS):
        p.e(f"DM({SAVE + 4 * k:#x}) = {r};")
    if not RIFT:
        from ..md import core as MDK
        MDK.table_fill(p, L.md)                # the Machinedrum's sine and tables, 1024 words a block until whole (v0.24: zpack)
        from ..mnm import dpro as MNP
        MNP.build(p, L.md.mnm)                 # v0.26: then DENS's and DDRW's Digibank stand-in, 8 words a block
    from . import guard as G0
    G0.keep_triggers(p, TRIG_WORD)             # v0.36: a note left out on its struck block, struck again
    p.iconst(0, 0)
    p.st(L.C["mcost"], 0)                      # v0.26: no Monomachine voice rendered yet this block
    mnm_ages(p, L)                             # v0.29: the newest Monomachine voices first
    from . import guard as G
    G.entry(p)                                 # v0.27: the frame's length and the time our voices have
    from ..sampler import machines as SMx2
    from ..sampler.program import V as SV
    from ..waverider import dsp as DSPx
    G.perc_limit(p, [SMx2.TYPE_OF[n] for n in SMx2.ENGINED], DSPx.SMP_STATE_DM, DSPx.SMP_STATE_STRIDE,
                 SV["on"], TRIG_WORD, lambda p, d, k: half(p, d, 148, k))   # v0.49: the samples' time first
    if not RIFT:                               # the mod's PERC loop: every slot's Machinedrum/Monomachine voice
        p.iconst(0, 0)
        p.st(L.md.mnm.scratch + PERC_I, 0)
        top = p.label("slot")
        nxt = p.label("next")
        p.place(top)
        order_slot(p, L.md.mnm.scratch + PERC_I)   # v0.29: the newest first
        p.st(L.C["t"], 9)
        p.lsh(12, 9, 9)
        p.lsh(13, 9, 5)
        p.iop(12, 12, "+", 13)
        p.lsh(13, 9, 4)
        p.iop(12, 12, "+", 13)
        p.lsh(13, 9, 2)
        p.iop(12, 12, "+", 13)
        p.iconst(11, RECORDS)
        p.iop(12, 11, "+", 12)
        p.seti(4, 12, "record: 0x2554b8 + 0x234 t")
        raw_type(p, 2)
        for typ in MNM_TYPES:                     # v0.26: a Monomachine machine is PERC's voice too
            p.iconst(12, typ)
            p.if_(2, "EQ", 12, lambda: p.iconst(2, MACHINE_TYPE), kind="i")
        p.ipass(0, 2)
        p.iconst(12, MACHINE_TYPE)
        p.e("COMP(R0, R12);")
        other = p.label("other")
        p.jump("NE", other)
        p.ld(0, L.md.C["fill"])                   # v0.26: silent until the tables (sent by the
        p.iconst(12, MDK.Z_N)                     # ColdFire at power-on) are decoded
        p.e("COMP(R0, R12);")
        p.jump("LT", other)
        G.around(p, L.C["t"], G.COST_PERC, BUFFERS, lambda: voice(p, L),   # v0.27: if it fits in the frame
                 rests=L.md.mnm.scratch + RESTS_OFF, rest_blocks=MNM_QUIET_BLOCKS,   # v0.36: else, the second
                 strikes=L.md.mnm.scratch + STRIKES_OFF, steal_at=STEAL_STRIKES,       # time in a note, stolen
                 limit=G.LIMIT_PERC)                                                    # v0.49: after the samples' share
        p.jump("", nxt)
        # not PERC: its voice is silenced, so a track that comes back to PERC starts clean
        # (v0.12: v0.11 resumed what it had left ringing)
        p.place(other)
        p.ld(9, L.C["t"])
        p.lsh(12, 9, 7)
        p.iconst(11, L.state)
        p.iop(12, 11, "+", 12)
        p.seti(2, 12)
        p.iconst(0, 0)
        M.vs(p, "on", 0)
        p.place(nxt)
        p.ld(0, L.md.mnm.scratch + PERC_I)
        p.inc(0)                          # RIFT v0.56: was R12 = 1; R0 += R12
        p.st(L.md.mnm.scratch + PERC_I, 0)
        p.iconst(12, 16)
        p.e("COMP(R0, R12);")
        p.jump("LT", top)
    p.e(f"JUMP {rings_sw:#x};", "smp.asm's wr_smp, then PING (which restores)")
    p.emit_subs()
    p.raw(".wr_perc..end:")
    p.raw("      .type wr_perc.,STT_FUNC;")
    return p.text()


def run_voice(L: M.Layout, read, t: int, mem=None):
    """The model: one slot's block, on memory READ (and MEM's earlier writes, carried
    across blocks). -> (Prog, its memory)."""
    from .dsl import Mem
    mem = mem or Mem(read)
    p = Prog("run", mem=mem)
    p.spill = L.md.C["ash"]
    voice(p, L, t)
    return p, mem
