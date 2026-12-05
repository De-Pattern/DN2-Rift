"""RIFT v0.44, track routing on the DSP (docs/routing.md).

**The record.** The ColdFire's (csrc/waverider/route.c, after kittito's fork) at the pool's +RECORD_OFFSET
in DDR, RECORD_WORDS words, sent over the sample link when it changes and every half second: word 0
MAGIC << 16 | generation; words 1..8 the sixteen target masks (track s's in word 1 + s / 2, the even
track's in the low half); 9..12 the order; 13 the stop count; 14 the sum of words 0..13. A record that
does not check out (magic, sum) is not used: no route then.

**The FX machines (CONTACT, CHORUS).** Each block a voice of theirs that renders reads SRC[mine], the
tracks routed to its track (set by the zero routine below the block before), and adds each one's block
(SM.TRK_BUF: after its own filter, amp and pan, the block before; (L + R) / 2) to its source, before its
GAIN; and marks its track in SINK.

**The zero routine (wr_rz).** Entered by a JUMP at ZERO_SITE (the first instruction of stock's per-track
routing, sw 0x1c1f1e, which takes the voices' lanes into the tracks' main buffers; stock's FX sends have
read the lanes just before, at 0x1c3054): every voice of a track routed to a track whose FX machine ran
this block or the one before (SINK | PREV) has its two lanes zeroed, so the track is heard through its FX
track and not on its own, while it still feeds the sends (kittito's v0.642 rule). Overbridge's per-track
block (SM.TRK_BUF, made by 0x1c244d from the voices' own blocks) is not touched: it is what the FX reads.
Then SRC is made for the next block. Every register it touches is saved and restored, ASTAT and MODE1
through the status stack.
"""
from __future__ import annotations

from ..perc.dsl import Prog, s32

RECORD_OFFSET = 0xF40
from ..sampler import machines as _SMr   # noqa: E402  (the v0.44 release review's R-C4: the record's place)
assert _SMr.CMD_OFFSET + 4 * _SMr.CMD_WORDS <= RECORD_OFFSET and RECORD_OFFSET + 4 * 15 <= _SMr.DATA_OFFSET
MAGIC = 0x5254                          # "RT"
WORDS = 15
MASKS, ORDER, STOP = 1, 9, 13
ZERO_SITE, ZERO_SITE_STOCK = 0x1C1F1E, "MODIFY(I7, -16) (NW);"
ZERO_RETURN = ZERO_SITE + 3
LANES = 0x257EE8                        # voice v's L lane at + 256 v, R at + 128 (stock's scatter's)
VOICE_TRACK = 0x257898                  # s16 a voice: the track it plays (frame 0xa5a + 2 v)
SAVED = [f"R{k}" for k in range(16)] + ["I1", "I4", "M6", "L1", "L4"]
MODE1_OFF = 0x200000                    # PEYEN

# the data words (L2, after the code: dnfw.waverider.dsp.ROUTE_DATA_L2)
D_NAMES = ("sink", "prev", "valid", "zmask", "sinks", "k1", "k2", "v", "s", "m", *(f"src{t}" for t in range(16)),
           *(f"sv{k}" for k in range(len(SAVED))),
           # RIFT v0.49: CS[t] the track CHORUS on track t read through SRC this block (1 << s, set by its render,
           # cleared here); UP[t] every track t's block depends on, through routes and CHORUS SRCs (closure)
           *(f"cs{t}" for t in range(16)), *(f"up{t}" for t in range(16)))

CS_OFF = D_NAMES.index("cs0") - D_NAMES.index("src0")   # (words, from SRC[t] to CS[t] and UP[t])
UP_OFF = D_NAMES.index("up0") - D_NAMES.index("src0")


class Layout:
    def __init__(self, data: int, record: int):
        self.D = {n: data + 4 * i for i, n in enumerate(D_NAMES)}
        self.data_end = data + 4 * len(D_NAMES)
        self.record = record


def _sh(p: Prog, d: int, a: int, rn: int) -> None:
    """Rd = Ra LSHIFT by Rn (signed: a negative count shifts right)"""
    p.e(f"R{d} = LSHIFT R{a} BY R{rn};")
    if p.run:
        n = s32(p.r[rn])
        x = p.r[a]
        p.setR(d, 0 if abs(n) > 31 else (x << n) & 0xFFFFFFFF if n >= 0 else (x >> -n))


def _inc(p: Prog, word: int) -> None:
    p.ld(9, word)
    p.iconst(12, 1)
    p.iop(9, 12, "+", 9)
    p.st(word, 9)


def check(p: Prog, L: Layout) -> None:
    """D valid = 1 when the record checks out (magic, sum), else 0. Clobbers R0, R2, R10..R13, I1"""
    D = L.D
    p.iconst(12, L.record)
    p.seti(1, 12)
    p.iconst(2, 0)

    def add():
        p.ldpost(0, 1)
        p.iconst(13, 0)
        p.iop(13, 13, "+", 0)                  # (integer adds take R8..R15 first)
        p.iop(2, 13, "+", 2)
    p.loop_r(10, WORDS - 1, add, one=11)
    p.ldi(0, 0, 1)                             # the sum word
    p.iop(0, 0, "-", 2)
    p.iconst(13, 0)
    p.st(D["valid"], 13)

    def sum_ok():
        p.ld(0, L.record)
        p.lsh(0, 0, -16)
        p.iconst(12, MAGIC)
        p.iop(0, 0, "-", 12)

        def ok():
            p.iconst(13, 1)
            p.st(D["valid"], 13)
        p.ifz(0, "EQ", ok)
    p.ifz(0, "EQ", sum_ok)


def mask_of(p: Prog, L: Layout, d: int, rs: int) -> None:
    """Rd = track Rs's target mask (16 bits) from the record. Clobbers R1, R12, R13, I1"""
    p.lsh(1, rs, -1)
    p.lsh(13, 1, 2)
    p.iconst(12, L.record + 4 * MASKS)
    p.iop(13, 12, "+", 13)
    p.seti(1, 13)
    p.ldi(d, 0, 1)
    p.iconst(12, 1)
    p.iop(1, rs, "AND", 12)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


def zero(p: Prog, L: Layout) -> None:
    """the routine's work (its model in run mode): valid; zmask (the routed sources whose target's FX ran this
    block or the one before); their voices' lanes zeroed; SRC for the next block; PREV = SINK, SINK = 0"""
    D = L.D
    check(p, L)
    p.ld(8, D["sink"])
    p.ld(9, D["prev"])
    p.iop(8, 8, "OR", 9)
    p.st(D["sinks"], 8)
    p.ld(9, D["sink"])
    p.st(D["prev"], 9)
    p.iconst(9, 0)
    p.st(D["sink"], 9)
    p.st(D["zmask"], 9)
    p.iconst(12, D["src0"])
    p.seti(4, 12)
    p.iconst(0, 0)
    p.loop_r(10, 16, lambda: p.stpost(4, 0), one=11)

    def routes():
        p.iconst(0, 0)
        p.st(D["s"], 0)

        def one_source():
            p.ld(9, D["s"])
            mask_of(p, L, 2, 9)
            p.st(D["m"], 2)

            def any_():
                p.ld(9, D["sinks"])
                p.iop(9, 2, "AND", 9)

                def heard():                   # a target's FX ran: zmask |= 1 << s
                    p.ld(9, D["s"])
                    p.iconst(12, 1)
                    _sh(p, 12, 12, 9)
                    p.ld(13, D["zmask"])
                    p.iop(13, 13, "OR", 12)
                    p.st(D["zmask"], 13)
                p.ifz(9, "NE", heard)
                p.iconst(0, 0)
                p.st(D["v"], 0)

                def one_target():              # SRC[t] |= 1 << s for each target t
                    p.ld(2, D["m"])
                    p.ld(9, D["v"])
                    p.iconst(12, 0)
                    p.iop(13, 12, "-", 9)
                    _sh(p, 2, 2, 13)
                    p.iconst(12, 1)
                    p.iop(2, 2, "AND", 12)

                    def mark():
                        p.ld(9, D["v"])
                        p.lsh(13, 9, 2)
                        p.iconst(12, D["src0"])
                        p.iop(13, 12, "+", 13)
                        p.seti(4, 13)
                        p.ldi(0, 0, 4)
                        p.ld(9, D["s"])
                        p.iconst(12, 1)
                        _sh(p, 12, 12, 9)
                        p.iop(0, 0, "OR", 12)
                        p.sti(0, 4, 0)
                    p.ifz(2, "NE", mark)
                    _inc(p, D["v"])
                p.loop(D["k2"], 16, one_target)
            p.ld(2, D["m"])
            p.ifz(2, "NE", any_)
            _inc(p, D["s"])
        p.loop(D["k1"], 16, one_source)
    p.ld(0, D["valid"])
    p.ifz(0, "NE", routes)
    deps(p, L)

    def wipe_voices():
        p.iconst(0, 0)
        p.st(D["v"], 0)

        def one_voice():
            p.ld(9, D["v"])
            p.lsh(1, 9, -1)
            p.lsh(13, 1, 2)
            p.iconst(12, VOICE_TRACK)
            p.iop(13, 12, "+", 13)
            p.seti(1, 13)
            p.ldi(2, 0, 1)
            p.iconst(12, 1)
            p.iop(1, 9, "AND", 12)
            p.ifz(1, "NE", lambda: p.lsh(2, 2, -16))
            p.iconst(12, 0xFFFF)
            p.iop(2, 2, "AND", 12)              # the track it plays (0..15; anything else: none)
            p.iconst(12, 16)
            p.iop(1, 2, "-", 12)

            def in_range():
                p.iconst(12, 0)
                p.iop(13, 12, "-", 2)
                p.ld(0, D["zmask"])
                _sh(p, 0, 0, 13)
                p.iconst(12, 1)
                p.iop(0, 0, "AND", 12)

                def wipe():
                    p.ld(9, D["v"])
                    p.lsh(13, 9, 8)
                    p.iconst(12, LANES)
                    p.iop(13, 12, "+", 13)
                    p.seti(4, 13)
                    p.iconst(0, 0)
                    p.loop_r(10, 64, lambda: p.stpost(4, 0), one=11)
                p.ifz(0, "NE", wipe)
            p.ifz(1, "LT", in_range)
            _inc(p, D["v"])
        p.loop(D["k1"], 16, one_voice)
    p.ld(0, D["zmask"])
    p.ifz(0, "NE", wipe_voices)


def _addr(p: Prog, i: int, name0: str, rx: int, D) -> None:
    """I_i = &D[name0] + 4 Rx. Clobbers R12, R13"""
    p.lsh(13, rx, 2)
    p.iconst(12, D[name0])
    p.iop(13, 12, "+", 13)
    p.seti(i, 13)


def _bit(p: Prog, d: int, a: int, rx: int) -> None:
    """Rd = Ra >> Rx & 1 (D not R12). Clobbers R12"""
    assert d != 12
    p.iconst(12, 0)
    p.iop(12, 12, "-", rx)
    _sh(p, d, a, 12)
    p.iconst(12, 1)
    p.iop(d, d, "AND", 12)


def deps(p: Prog, L: Layout) -> None:
    """RIFT v0.49 (the v0.47 review's F-B5): UP[x], every track whose block track x's block depends on, for the
    next block. Track x's own inputs, when its FX machine ran this block or the one before (SINKS): the tracks
    routed to it (SRC[x], just made) and the one its CHORUS read through SRC (CS[x]); then the transitive
    closure (Warshall: for each k with inputs, every UP[i] holding k takes UP[k]). CHORUS on track t refuses
    SRC s when t is in UP[s]: a loop. A chain (t reads s, s reads a third track) is kept. CS is cleared.
    Clobbers R0, R2, R9, R12, R13, I1, I4 and the words k1, k2, v, s, m"""
    D = L.D

    def none_ran():                            # no CHORUS or CONTACT asked for a track (CS all 0): UP all 0
        p.iconst(12, D["up0"])
        p.seti(4, 12)
        p.iconst(0, 0)
        p.loop_r(10, 16, lambda: p.stpost(4, 0), one=11)
    # (v0.49, its review's R-C1 and O1: nothing asked for a track through SRC this block (CS all 0, so no FX ran
    # either way that matters): UP is 0 and the closure not run. A source first asked for on the next block is
    # read for that one block before UP has it: one block cannot run away)
    p.iconst(12, D["cs0"])
    p.seti(4, 12)
    p.iconst(2, 0)
    p.loop_r(10, 16, lambda: (p.ldpost(0, 4), p.iop(2, 2, "OR", 0)), one=11)
    p.ifz(2, "EQ", none_ran, lambda: _deps(p, L))


def _deps(p: Prog, L: Layout) -> None:
    D = L.D
    p.iconst(0, 0)
    p.st(D["v"], 0)

    def init_one():                            # UP[x] = SRC[x] | CS[x] if x in SINKS, else 0
        p.ld(9, D["v"])
        _addr(p, 1, "src0", 9, D)
        p.ldi(0, 0, 1)
        p.ldi(2, CS_OFF, 1)
        p.iop(0, 0, "OR", 2)
        p.ld(2, D["sinks"])
        _bit(p, 2, 2, 9)
        p.ifz(2, "EQ", lambda: p.iconst(0, 0))
        p.sti(UP_OFF, 1, 0)
        _inc(p, D["v"])
    p.loop(D["k1"], 16, init_one)
    p.iconst(0, 0)
    p.st(D["s"], 0)

    def per_k():
        p.ld(9, D["s"])
        _addr(p, 1, "up0", 9, D)
        p.ldi(0, 0, 1)
        p.st(D["m"], 0)

        def rows():
            p.iconst(0, 0)
            p.st(D["v"], 0)

            def per_i():
                p.ld(9, D["v"])
                _addr(p, 4, "up0", 9, D)
                p.ldi(0, 0, 4)
                p.ld(9, D["s"])
                _bit(p, 2, 0, 9)

                def take():
                    p.ld(2, D["m"])
                    p.iop(0, 0, "OR", 2)
                    p.sti(0, 4, 0)
                p.ifz(2, "NE", take)
                _inc(p, D["v"])
            p.loop(D["k2"], 16, per_i)
        p.ld(0, D["m"])
        p.ifz(0, "NE", rows)
        _inc(p, D["s"])
    p.loop(D["k1"], 16, per_k)
    p.iconst(12, D["cs0"])
    p.seti(4, 12)
    p.iconst(0, 0)
    p.loop_r(10, 16, lambda: p.stpost(4, 0), one=11)


def closure(src, cs, sinks: int) -> list[int]:
    """deps() in Python: UP[16] from SRC[16], CS[16] and SINKS"""
    if not any(cs):
        return [0] * 16
    up = [(int(src[x]) | int(cs[x])) & 0xFFFFFFFF if sinks >> x & 1 else 0 for x in range(16)]
    for k in range(16):
        if up[k]:
            uk = up[k]
            for i in range(16):
                if up[i] >> k & 1:
                    up[i] |= uk
    return up


def program(L: Layout) -> str:
    """route.asm: wr_rz, entered by the JUMP at ZERO_SITE; back to its second instruction"""
    D = L.D
    p = Prog("emit", prefix="rz")
    p.raw("// route.asm -- RIFT v0.44: routed tracks' lanes zeroed after stock's FX sends (docs/routing.md).")
    p.raw("// GENERATED by scripts/gen_mverb_asm.py from dnfw.route.program; do not edit by hand.")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw(".GLOBAL wr_rz.;")
    p.raw("wr_rz.:")
    p.e("PUSH STS;", "stock's ASTATx, ASTATy, MODE1")
    p.e(f"BIT CLR MODE1 {MODE1_OFF:#x};", "PEYEN off")
    p.e("NOP;", "a MODE1 change takes effect a cycle later")
    for k, r in enumerate(SAVED):
        p.e(f"DM({D[f'sv{k}']:#x}) = {r};")
    p.e("M6 = 1;")
    p.e("L1 = 0;")
    p.e("L4 = 0;")
    zero(p, L)
    for k, r in enumerate(SAVED):
        p.e(f"{r} = DM({D[f'sv{k}']:#x});")
    p.e("POP STS;", "stock's ASTAT and MODE1 back")
    p.e("NOP;", "its MODE1 in force before stock's own instruction")
    p.e(ZERO_SITE_STOCK, "the instruction the JUMP replaced (the routing's frame: I7 -= 16 words)")
    p.jump_abs("", ZERO_RETURN, "back: the routing's second instruction")
    p.emit_subs()
    p.raw(".wr_rz..end:")
    p.raw("      .type wr_rz.,STT_FUNC;")
    return p.text()


def run_zero(L: Layout, mem) -> Prog:
    p = Prog("run", mem=mem, prefix="rz")
    zero(p, L)
    return p


def layout():
    from ..waverider import dsp
    return Layout(dsp.ROUTE_DATA_L2, dsp.SMP_POOL_DDR + RECORD_OFFSET)


def record(masks, gen: int = 1, stops: int = 0) -> list[int]:
    """the ColdFire's record for MASKS (16 target masks), as route.c builds it (the order as its build())"""
    m = [int(x) & 0xFFFF for x in masks]
    order, done, need = [], 0, [0] * 16
    for s in range(16):
        for t in range(16):
            if s != t and m[s] >> t & 1:
                need[t] += 1
    for _ in range(16):
        pick = next((t for t in range(16) if not (done >> t & 1) and not need[t]), None)
        if pick is None:
            pick = next(t for t in range(16) if not (done >> t & 1))
        order.append(pick)
        done |= 1 << pick
        for t in range(16):
            if t != pick and m[pick] >> t & 1 and need[t]:
                need[t] -= 1
    w = [0] * WORDS
    w[0] = MAGIC << 16 | (gen & 0xFFFF)
    for t in range(16):
        w[1 + t // 2] |= m[t] << (16 * (t & 1))
    for i in range(16):
        w[9 + i // 4] |= order[i] << (8 * (i & 3))
    w[STOP] = stops
    w[WORDS - 1] = sum(w[:WORDS - 1]) & 0xFFFFFFFF
    return w


def model(masks_or_none, sink: int, prev: int, voice_track) -> tuple:
    """the routine in Python: (zmask, src[16], valid) for a record (None: not valid), this block's SINK and
    the PREV, VOICE_TRACK the track each voice plays"""
    if masks_or_none is None:
        return 0, [0] * 16, 0
    m = [int(x) & 0xFFFF for x in masks_or_none]
    sinks = sink | prev
    z = 0
    src = [0] * 16
    for s in range(16):
        if m[s] & sinks:
            z |= 1 << s
        for t in range(16):
            if m[s] >> t & 1:
                src[t] |= 1 << s
    return z, src, 1


TRK_BUF = 0x259F68                      # = dnfw.sampler.machines.TRK_BUF (track s's block, L, then R at + 0x80)
HALF = 0.5


def fx_side(p: Prog, L: Layout, mine_word: int, outp_word: int, g_word: int) -> None:
    """an FX machine's voice (CONTACT, CHORUS), after its source's 32 samples are at OUTP (out = x g): its
    track marked in SINK; then for each track s routed to it (SRC[mine], s ascending), out += ((L + R) / 2) g,
    L and R track s's block (TRK_BUF + 0x100 s). Not when g is 0 (GAIN OFF: nothing read, +0 stays).
    Uses R0..R3, R5, R7, R9..R13, I1, I4 and the words k1, v, m"""
    D = L.D
    p.ld(9, mine_word)
    p.iconst(12, 1)
    _sh(p, 12, 12, 9)
    p.ld(13, D["sink"])
    p.iop(13, 13, "OR", 12)
    p.st(D["sink"], 13)
    p.ld(9, mine_word)
    p.lsh(13, 9, 2)
    p.iconst(12, D["src0"])
    p.iop(13, 12, "+", 13)
    p.seti(1, 13)
    p.ldi(0, 0, 1)
    p.st(D["m"], 0)

    def go():
        p.iconst(0, 0)
        p.st(D["v"], 0)

        def one():
            p.ld(2, D["m"])
            p.ld(9, D["v"])
            p.iconst(12, 0)
            p.iop(13, 12, "-", 9)
            _sh(p, 2, 2, 13)
            p.iconst(12, 1)
            p.iop(2, 2, "AND", 12)

            def add():
                p.ld(9, D["v"])
                p.lsh(13, 9, 8)
                p.iconst(12, TRK_BUF)
                p.iop(13, 12, "+", 13)
                p.seti(1, 13)
                p.ld(12, outp_word)
                p.seti(4, 12)
                p.ld(7, g_word)
                p.fconst(5, HALF)

                def smp():
                    p.ldi(0, 0, 1)
                    p.ldi(1, 32, 1)
                    p.fop(0, 0, "*", 5)
                    p.fop(1, 1, "*", 5)
                    p.fop(0, 0, "+", 1)
                    p.fop(0, 0, "*", 7)
                    p.ldi(2, 0, 4)
                    p.fop(2, 2, "+", 0)
                    p.stpost(4, 2)
                    p.ldpost(3, 1)
                p.loop_r(10, 32, smp, one=11)
            p.ifz(2, "NE", add)
            _inc(p, D["v"])
        p.loop(D["k1"], 16, one)

    def g_on():
        p.ld(1, g_word)
        p.ifz(1, "NE", go, kind="f")
    p.ld(0, D["m"])
    p.ifz(0, "NE", g_on)


def fx_model(out, routed, g):
    """fx_side in Python: OUT (32 float32, x g already) += ((L + R) / 2) g for each (L, R) in ROUTED, in order"""
    import numpy as np
    F = np.float32
    o = np.array(out, F)
    if not routed or F(g) == F(0.0):
        return o
    h = F(HALF)
    for lft, rgt in routed:
        for n in range(32):
            y = F(F(F(F(lft[n]) * h) + F(F(rgt[n]) * h)) * F(g))
            o[n] = F(o[n] + y)
    return o
