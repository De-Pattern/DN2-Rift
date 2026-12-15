"""Render ahead (docs/stability/ahead.md, the owner 2026-12-14: "we need this to be stable without any of these voice
stealing, dropouts, glitchy bug sounds"): RIFT's walk machines heard L blocks after their frame, so a block may be
rendered in any frame from its own to L frames later. Each frame the walk runs L + 1 passes:

  pass 0   records this frame's events for every walk machine's slot (its trigger and note-off bits, its note and
           velocity) and renders each slot's DUE block (frame m - L), under the guard as today;
  emit     copies every such slot's due block into its track's buffer (what stock's tail mixes);
  pass k   renders, oldest backlog first, a slot's next block only if it fits whole under the guard's LIMIT (WHOLE, a
           quarter over; a strike at twice that, at least STRIKE_EST): never a cut block, never a block left out;
  pass 1   also runs every slot that is not a walk machine of its own (the FX machines, idle and other types), as today,
           right after the emit (so before most of the ahead work).

Each slot keeps C, its backlog: the frames received and not yet rendered (0..L+1). A block is rendered with its own
frame's events swapped into the frame copy (restored after) and its output pointed at the slot's ring (4 blocks). The
guard's kept strike and note-off of a block left out go to the slot's next frame in its history, not the next live one.

L = 0 (AHEAD_L): none of this is emitted; the objects are v0.59's byte for byte. Emit only (the walk has no run mode)."""
from __future__ import annotations

AHEAD_L = 2                                    # blocks of latency (0 = off: today's walk, bit for bit)
R = 4                                          # ring and history depth (L + 1 <= R)
assert 0 <= AHEAD_L < R

AH = 0x82780000                                # DDR: free (above SMEAR's 0x82700000 + 0x24800; docs/memmap.json)
M_ = AH + 0x00                                 # the frame count
PASS = AH + 0x04                               # the walk's pass (0..L)
IN = AH + 0x08                                 # the slot being rendered from its history, + 1 (0: none)
F_ = AH + 0x0C                                 # the frame it renders
ACT = AH + 0x10                                # the slots whose due block is emitted this frame (bit t)
SAVE = AH + 0x14                               # while a slot renders: W32, W36, BLOCKS, note word, vel word, buffer
OLDT = AH + 0x34                               # the machine a changed slot had (the walk's change block keeps it here)
MAGIC_W = AH + 0x3C
MAGIC = 0x41484431                             # "AHD1"
C = AH + 0x40                                  # each slot's backlog (16 words)
SLOTS = AH + 0x1000                            # each slot's 1 KB: its history (R entries of 8 words: W32, W36 (the slot's
SLOT = 0x400                                   # bits), the note's and velocity's words, the kept flag) at +0, its ring
HIST = SLOTS                                   # (R blocks) at +RING_OFF
RING_OFF = 0x200
RING = SLOTS + RING_OFF
END = SLOTS + 16 * SLOT
assert R * 32 <= RING_OFF and RING_OFF + R * 128 <= SLOT

DEBUG_LOG = False                              # a debug build only (no room in fascia.asm's span with DEAD_GATES on)
LOGP = AH + 0x30
LOG = AH + 0x10000
OTHER_PASS = 1                                 # the pass the walk's other slots run in, after the emit: their walk cost
                                               # out of pass 0's way (12-15: in pass 0, fsteal's new note at ENTRY 180,000
                                               # beside a held one no longer started)
FX_TYPES = (24, 27, 28)                        # PLATEAU, CONTACT, CHORUS: the FX machines run in pass 0, at their walk
                                               # place as with L 0 (12-15: after the due blocks, CONTACT was left out on
                                               # every block under load, its output gone; their sources are what they read)
STRIKE_EST = 108_000                           # a strike ahead is expected at least this (FASCIA's floor)
FRAME = 0x25C48C
TRIG_W, OFF_W = FRAME + 0x20, FRAME + 0x24       # masks 32/34 (the note) and 36/38 (the note-off); 40/42 only stock reads
NOTE_OFF, VEL_OFF = 2, 52                      # header words 2 + 2t, 52 + 2t
assert TRIG_W == 0x25C4AC and OFF_W == 0x25C4B0


def types() -> tuple[int, ...]:
    """the walk's machines that render ahead: every one with notes (the FX machines, CONTACT and CHORUS, and PLATEAU stay
    in the frame: they read other tracks' buffers)"""
    from ..organ import program as OP
    from ..silt import program as SP
    from ..ligature import program as LP
    from ..junction import program as DP
    from ..contour import program as CP
    from ..spall import program as SPP
    from ..strata import program as STP
    from . import program as FSP
    return (FSP.TYPE, OP.TYPE, SP.TYPE, LP.TYPE, DP.TYPE, CP.TYPE, SPP.TYPE, STP.TYPE)


def ring_of(t: int, f: int) -> int:
    return RING + t * SLOT + (f & (R - 1)) * 128


def _aht(p, t_word):
    """R4 = t (from T_WORD; None: R4 holds it); leaf: I4 = &C[t], R5 = C[t]"""
    if t_word is not None:
        p.ld(4, t_word)

    def body():
        p.lsh(13, 4, 2)
        p.iconst(12, C)
        p.iop(13, 13, "+", 12)
        p.seti(4, 13)
        p.ldi(5, 0, 4)
    p.call("aht", body)


def _ahh(p):
    """leaf: R0 = f (R4 = t) -> I1 = &HIST[t][f & 3]. Clobbers R13"""
    def body():
        p.iconst(12, R - 1)
        p.iop(13, 0, "AND", 12)
        p.lsh(13, 13, 5)
        p.lsh(12, 4, 10)
        p.iop(13, 13, "+", 12)
        p.iconst(12, HIST)
        p.iop(13, 13, "+", 12)
        p.seti(1, 13)
    p.call("ahh", body)


def _ahw(p, off):
    """R11 = FRAME + OFF; leaf: I2 = the aligned word holding its half for t (R4), R10 = its shift (0 or 16). Clobbers R9"""
    p.iconst(11, FRAME + off)

    def body():
        p.lsh(9, 4, 1)
        p.iop(9, 9, "+", 11)
        p.iconst(12, 2)
        p.iop(10, 9, "AND", 12)
        p.lsh(10, 10, 3)
        p.iconst(12, -4)
        p.iop(9, 9, "AND", 12)
        p.seti(2, 9)
    p.call("ahw", body)


def _is_ahead(p, ty: int, d: int) -> None:
    """Rd != 0 iff the type in R(ty) renders ahead (a bit of types() from its lowest). Clobbers R12, R13"""
    t_ = types()
    lo = min(t_)
    p.iconst(12, lo)
    p.iop(d, ty, "-", 12)
    p.iconst(12, max(t_) - lo + 1)               # (bit SPAN is 0: a type above the last clips to it)
    p.iop(d, d, "MIN", 12)                       # (a type under LO: a left shift, bit 0 clear)
    p.iconst(12, sum(1 << (x - lo) for x in t_))
    p.e(f"R13 = -R{d};")
    p.e("R12 = LSHIFT R12 BY R13;")
    p.iconst(13, 1)
    p.iop(d, 12, "AND", 13)


def _ring(p, d):
    """Rd = &RING[t][f & 3] (R0 = f, R4 = t). Clobbers R12, R13"""
    def body():
        p.iconst(12, R - 1)
        p.iop(13, 0, "AND", 12)
        p.lsh(13, 13, 7)
        p.lsh(12, 4, 10)
        p.iop(13, 13, "+", 12)
        p.iconst(12, RING)
        p.iop(13, 13, "+", 12)
    p.call("ahr", body)
    if d != 13:
        p.ipass(d, 13)


def _buf(p):
    """I2 = &BUFFERS[t] (R4 = t). Clobbers R12, R13"""
    from ..perc import program as PP

    def body():
        p.lsh(13, 4, 2)
        p.iconst(12, PP.BUFFERS)
        p.iop(13, 13, "+", 12)
        p.seti(2, 13)
    p.call("ahb", body)


def _swap_half(p, off):
    """the frame's half-word OFF + 2t: its word saved through I4 (post-modified), the slot's half from I1's history
    (post-modified) put in its place. Clobbers R8..R13, I2"""
    _ahw(p, off)

    def body():
        p.ldi(8, 0, 2)
        p.stpost(4, 8)
        p.iconst(11, 0xFFFF)
        p.e("R11 = LSHIFT R11 BY R10;")
        p.ldpost(9, 1)
        p.iop(9, 9, "AND", 11)
        p.e("R11 = NOT R11;")
        p.iop(8, 8, "AND", 11)
        p.iop(8, 8, "OR", 9)
        p.sti(0, 2, 8)
    p.call("ahs", body)


def frame_start(p) -> None:
    """once a frame, before pass 0: the frame count on, the pass 0, nothing rendering, nothing to emit; the first frame
    ever (no MAGIC) zeroes every slot's backlog, history and ring. Clobbers R0..R2, I1"""
    if not AHEAD_L:
        return
    p.ld(0, MAGIC_W)
    p.iconst(1, MAGIC)

    def init():
        p.iconst(0, AH)
        p.seti(1, 0)
        p.iconst(0, 0)
        p.loop_r(2, (END - AH) // 4, lambda: p.stpost(1, 0), one=12)
        p.st(MAGIC_W, 1)
        if DEBUG_LOG:
            p.iconst(0, LOG)
            p.st(LOGP, 0)
    p.if_(0, "NE", 1, init, kind="i")
    p.ld(0, M_)
    p.inc(0)
    p.st(M_, 0)
    p.iconst(0, 0)
    p.st(PASS, 0)
    p.st(ACT, 0)


def reset_slot(p, t_word: int) -> None:
    """the slot's machine changed: its backlog 0 (its first block is this frame's, rendered as a fresh slot's), its
    history zeroed. The old machine's blocks still to be heard (frames m - L .. m - 1, emitted this frame and the next
    L - 1) fade out over those L blocks where it rendered them (an old walk machine), else are silence: the click F11
    named (a voice cut from a sample to nothing) is gone without rendering the old voice again (the auditor's F60 and
    report 22's section 5). Clobbers R0..R13, F8, F9, F12, I1, I4 (R7: this block's flag)"""
    if not AHEAD_L:
        return
    _aht(p, t_word)                              # R4 = t, I4 = &C[t], R5 = C[t]
    p.ld(3, OLDT)
    _is_ahead(p, 3, 6)                           # R6: the old machine rendered ahead (its ring is its own)
    n = 32 * AHEAD_L
    for j in range(AHEAD_L):
        p.ld(0, M_)
        p.iconst(12, AHEAD_L - j)
        p.iop(0, 0, "-", 12)                     # f = m - L + j
        _ring(p, 13)
        p.seti(1, 13)
        p.ld(12, M_)
        p.iop(12, 12, "-", 5)
        p.dec(12)                                # the last frame it rendered: m - 1 - C
        p.ipass(7, 6)
        p.e("COMP(R0, R12);")
        p.iconst(12, 0)
        p.e("IF GT R7 = PASS R12;")              # (not rendered: silence)
        p.fconst(9, 1.0 - (32 * j + 1) / n)
        p.fconst(12, -1.0 / n)
        p.ifz(7, "EQ", lambda: (p.fconst(9, 0.0), p.fconst(12, 0.0)))

        def one():
            p.ldi(8, 0, 1)
            p.e("F8 = F8 * F9;")
            p.e("F9 = F9 + F12;")
            p.stpost(1, 8)
        p.loop_r(2, 32, one, one=13)
    p.iconst(0, 0)
    p.sti(0, 4, 0)
    _ahh(p)                                      # (f = 0: the slot's span's start: its history)
    p.loop_r(2, 32, lambda: p.stpost(1, 0), one=12)


def slot(p, t_word: int, cost: int, nxt: str) -> None:
    """at a slot, its machine type in R2: decide what this pass does with it. A walk machine's slot either renders a
    block from its history (its words swapped in, IN set) or goes to NXT; any other slot runs only in the last pass.
    Clobbers R0..R13, I1, I2, I4"""
    if not AHEAD_L:
        return
    from ..perc import guard as G
    other = p.label("ahother")
    go = p.label("ahgo")
    _is_ahead(p, 2, 3)
    p.e("R3 = PASS R3;")
    p.jump("EQ", other)
    _aht(p, t_word)
    p.ld(6, PASS)
    lat = p.label("ahlater")
    p.e("R6 = PASS R6;")
    p.jump("NE", lat)
    if True:                                 # pass 0: this frame's events into its history; C on; its due block
        p.ld(0, ACT)                             # once a frame: a slot the order names twice is taken once
        p.iconst(13, 1)
        p.e("R13 = LSHIFT R13 BY R4;")
        p.iop(12, 0, "AND", 13)
        p.jump("NE", nxt)
        p.iop(0, 0, "OR", 13)
        p.st(ACT, 0)
        p.ld(0, M_)
        _ahh(p)
        p.iconst(7, 0x10001)
        p.e("R7 = LSHIFT R7 BY R4;")
        for w in (TRIG_W, OFF_W):
            p.ld(8, w)
            p.iop(8, 8, "AND", 7)
            p.stpost(1, 8)
        for off in (NOTE_OFF, VEL_OFF):
            _ahw(p, off)
            p.ldi(8, 0, 2)                       # (the whole word: the swap takes the slot's half of it)
            p.stpost(1, 8)
        from ..perc import guard as G
        p.ld(8, G.KEPT_NOW)                      # word 4: a kept strike (keep_triggers struck it again this frame)
        p.iop(8, 8, "AND", 7)
        p.stpost(1, 8)
        p.inc(5)
        p.iconst(12, AHEAD_L + 1)
        p.iop(5, 5, "MIN", 12)
        p.sti(0, 4, 5)
        p.e("COMP(R5, R12);")
        p.jump("EQ", go)
        p.jump("", nxt)
    p.place(lat)
    if True:                                 # pass k: the next block, if its backlog is L + 1 - k and it fits whole
        p.iconst(12, AHEAD_L + 1)
        p.iop(12, 12, "-", 6)
        p.e("COMP(R5, R12);")
        p.jump("NE", nxt)
        p.ld(0, M_)                              # f = m - C + 1, and its trigger bit
        p.iop(0, 0, "-", 5)
        p.inc(0)
        _ahh(p)
        p.ldi(8, 0, 1, "its W32: the trigger bit")
        p.iconst(13, 0x10000)
        p.e("R13 = LSHIFT R13 BY R4;")
        p.iop(8, 8, "AND", 13)
        p.ipass(7, 8)                            # (R7: a strike block)
        p.lsh(13, 4, 2)                          # WHOLE, if the machine that measured it is the cost word's
        p.iconst(12, cost)
        p.iop(13, 13, "+", 12)
        p.seti(2, 13)
        p.ldi(9, 0, 2, "its cost word")
        p.ldi(10, G.WHOLE_OFF // 4, 2, "its WHOLE")
        p.lsh(9, 9, -G.STAMP_SHIFT)
        p.lsh(11, 10, -G.STAMP_SHIFT)
        p.iconst(12, G.COST_MASK)
        p.iop(10, 10, "AND", 12)
        p.lsh(12, 10, -2)
        p.iop(10, 10, "+", 12)                   # a quarter over
        # a cost no block of this machine measured (stamps differ: a machine change; or 0: never measured) is
        # expected at STRIKE_EST (report 22, section 4: the old machine's WHOLE was used for the new one's first block)
        p.iconst(12, STRIKE_EST)
        p.e("COMP(R9, R11);")
        p.e("IF NE R10 = PASS R12;")
        p.e("R11 = PASS R11;")
        p.e("IF EQ R10 = PASS R12;")
        p.ifz(8, "NE", lambda: (p.iop(10, 10, "+", 10), p.iconst(12, STRIKE_EST), p.iop(10, 10, "MAX", 12)))
        p.e("R8 = EMUCLK;")
        p.ld(9, G.MARK0)
        p.iop(8, 8, "-", 9)
        p.iop(8, 8, "+", 10)
        p.ld(9, G.HARD)
        p.ld(11, G.LIMIT)                        # (HARD is not set on the first blocks: max(HARD, LIMIT), as the guard)
        p.iop(9, 9, "MAX", 11)
        # a strike ahead only under LIMIT (12-15, fstress B: the guard tests a strike at halfway to HARD, so a strike this
        # pass admitted past that was left out by around() and spent its one kept retry: notes lost under heavy load)
        p.ifz(7, "NE", lambda: p.ipass(9, 11))
        p.e("COMP(R8, R9);")
        p.jump("GT", nxt)
        p.jump("", go)
    p.place(other)                               # not a walk machine: an FX machine in pass 0, any other in OTHER_PASS
    p.ld(6, PASS)
    p.iconst(12, OTHER_PASS)
    for fx_ in FX_TYPES:
        p.iconst(13, fx_)
        p.if_(2, "EQ", 13, lambda: p.iconst(12, 0), kind="i")
    p.e("COMP(R6, R12);")
    p.jump("NE", nxt)
    done = p.label("ahdone")
    p.jump("", done)
    p.place(go)                                  # render f = m - C + 1 from its history (R4 = t, R5 = C)
    p.ld(0, M_)
    p.iop(0, 0, "-", 5)
    p.inc(0)
    p.st(F_, 0)
    p.ld(8, G.BLOCKS)                            # the guard's block count as the block's own (f's): its gap and rest tests
    p.st(SAVE + 8, 8)                            # (AT, RUN, REST) count the slot's blocks, not the frames
    p.iop(8, 8, "-", 5)
    p.inc(8)
    p.st(G.BLOCKS, 8)
    if DEBUG_LOG:                                # (a debug build's log: M, t, f, pass, now; DEBUG_LOG words from LOG)
        p.ld(8, LOGP)
        p.seti(2, 8)
        p.ld(9, M_)
        p.stpost(2, 9)
        p.stpost(2, 4)
        p.stpost(2, 0)
        p.ld(9, PASS)
        p.stpost(2, 9)
        p.e("R9 = EMUCLK;")
        p.ld(10, G.MARK0)
        p.iop(9, 9, "-", 10)
        p.stpost(2, 9)
        p.e("R8 = I2;")
        p.st(LOGP, 8)
    p.ipass(8, 4)
    p.inc(8)
    p.st(IN, 8)                                  # (t + 1: 0 is none)
    _ahh(p)
    p.iconst(7, 0x10001)
    p.e("R7 = LSHIFT R7 BY R4;")
    p.e("R6 = NOT R7;")
    for k, w in enumerate((TRIG_W, OFF_W)):
        p.ld(8, w)
        p.st(SAVE + 4 * k, 8)
        p.iop(8, 8, "AND", 6)
        p.ldpost(9, 1)
        p.iop(8, 8, "OR", 9)
        p.st(w, 8)
    p.iconst(8, SAVE + 12)
    p.seti(4, 8)
    for off in (NOTE_OFF, VEL_OFF):
        _swap_half(p, off)
    from ..perc import guard as G
    p.ldpost(9, 1)                               # word 4: a strike the guard kept: KEPT_NOW's bit as keep_triggers sets it
    p.ld(8, G.KEPT_NOW)
    p.iop(8, 8, "AND", 6)
    p.ifz(9, "NE", lambda: p.iop(8, 8, "OR", 7))
    p.st(G.KEPT_NOW, 8)
    _buf(p)                                      # the slot's output: its ring entry for f
    p.ldi(8, 0, 2)
    p.st(SAVE + 20, 8)
    _ring(p, 8)
    p.sti(0, 2, 8)
    p.place(done)


def after(p, t_word: int) -> None:
    """at the walk's next slot: a slot that rendered from its history gets the frame's words and its buffer back; its
    backlog one less; a strike the guard kept (it left the block out) goes to the slot's next frame's history. Clobbers R0..R13, I1, I2, I4"""
    if not AHEAD_L:
        return
    from ..perc import guard as G
    p.ld(0, IN)

    def back():
        p.e("R4 = R0 - 1;", "the slot IN names (t + 1)")
        _aht(p, None)
        _buf(p)
        p.ld(8, SAVE + 20)
        p.sti(0, 2, 8)
        p.ld(8, SAVE + 8)
        p.st(G.BLOCKS, 8)
        for k, w in enumerate((TRIG_W, OFF_W)):
            p.ld(8, SAVE + 4 * k)
            p.st(w, 8)
        for k, off in enumerate((NOTE_OFF, VEL_OFF)):
            _ahw(p, off)
            p.ld(8, SAVE + 12 + 4 * k)
            p.sti(0, 2, 8)
        # the guard's kept strike (KEPT, bit t) and note-off (KEPT_OFF, bit t): to frame f + 1's history
        p.iconst(7, 1)
        p.e("R7 = LSHIFT R7 BY R4;")
        p.e("R6 = NOT R7;")
        p.ld(0, F_)
        p.inc(0)
        skip = p.label("ahkeep")
        p.ld(13, M_)                             # (f + 1 not yet recorded: the guard's words stay, for keep_triggers)
        p.e("COMP(R0, R13);")
        p.jump("GT", skip)
        _ahh(p)
        # (KEPT_OFF stays: keep_triggers gives the note-off to the next frame, heard L blocks later at most)
        for k, word, sh in ((0, G.KEPT, 16),):
            p.ld(8, word)
            p.iop(9, 8, "AND", 7)
            p.iop(8, 8, "AND", 6)
            p.st(word, 8)
            p.ldi(8, k, 1)
            if sh:
                p.lsh(9, 9, sh)
                p.ldi(10, 4, 1)                  # (word 4: a kept strike, tried as keep_triggers' KEPT_NOW; OR'd, so
                p.iop(10, 10, "OR", 9)           # pass 0's record of it stays: report 22's note)
                p.sti(4, 1, 10)
            p.iop(8, 8, "OR", 9)
            p.sti(k, 1, 8)
        p.place(skip)
        p.dec(5)                                 # C one less (at least 1 here: it rendered)
        p.sti(0, 4, 5)
        p.iconst(0, 0)
        p.st(IN, 0)
    p.ifz(0, "NE", back)


def pass_end(p, top_reset) -> None:
    """after the walk's last slot: after pass 0, every ACT slot's due block (frame m - L) into its track's buffer; then
    the next pass, until L. TOP_RESET(): set the walk's slot index to 0 and jump to its top. Clobbers R0..R13, I1, I2"""
    if not AHEAD_L:
        return
    p.ld(6, PASS)
    emit_ = p.label("ahemit")
    p.e("R6 = PASS R6;")
    p.jump("NE", emit_)
    p.iconst(4, 0)                               # pass 0 just ended: emit (R4 = t)
    et = p.label("ahet")
    p.place(et)
    p.ld(1, ACT)
    p.e("R12 = -R4;")
    p.e("R1 = LSHIFT R1 BY R12;")
    p.iconst(12, 1)
    p.iop(1, 1, "AND", 12)

    def copy():
        p.ld(0, M_)
        p.iconst(12, AHEAD_L)
        p.iop(0, 0, "-", 12)
        _ring(p, 13)
        p.seti(1, 13)
        _buf(p)
        p.ldi(13, 0, 2)
        p.seti(2, 13)
        p.loop_r(10, 32, lambda: (p.ldpost(0, 1), p.stpost(2, 0)), one=12)
    p.ifz(1, "NE", copy)
    p.inc(4)
    p.iconst(12, 16)
    p.e("COMP(R4, R12);")
    p.jump("LT", et)
    p.place(emit_)                               # (R6: the pass, on both ways here)
    p.iconst(12, AHEAD_L)
    fin = p.label("ahfin")
    p.e("COMP(R6, R12);")
    p.jump("GE", fin)
    from ..perc import guard as G
    p.iconst(12, OTHER_PASS)                     # (the auditor's F59 (i): past HARD after the other slots' pass, no more
    p.e("COMP(R6, R12);")                        # passes: nothing could fit, and their walk costs ~1,800 cycles each)
    skip_ = p.label("ahgo2")
    p.jump("LT", skip_)
    p.e("R8 = EMUCLK;")
    p.ld(9, G.MARK0)
    p.iop(8, 8, "-", 9)
    p.ld(9, G.HARD)
    p.ld(11, G.LIMIT)
    p.iop(9, 9, "MAX", 11)
    p.e("COMP(R8, R9);")
    p.jump("GT", fin)
    p.place(skip_)
    p.inc(6)
    p.st(PASS, 6)
    top_reset()
    p.place(fin)
