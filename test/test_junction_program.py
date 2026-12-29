"""JUNCTION's DSP program (run mode) is live.Voice bit for bit: every TYPE at its defaults with a retrigger, and
random panels over all 32 knobs (page 4's structures included), notes and velocities; the model stays bounded."""
import random

import numpy as np
import pytest

from dnfw.junction import bench as B
from dnfw.junction import live as L
from dnfw.junction import program as P


@pytest.mark.parametrize("ty", L.TYPES)
def test_program_is_live(ty):
    kn = B.panel_knobs(ty)
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 40: 48.0}, 70)
    assert first is None, first
    assert 0.3 < np.abs(b).max() <= 0.9


def test_random_panels_are_live():
    random.seed(7)
    for _ in range(12):
        ty = random.choice(L.TYPES)
        kn = [random.randint(0, 127) for _ in range(32)]
        kn[0] = L.TYPES.index(ty) * 128 // 6 + 5
        a, b, first = B.compare(lambda k: kn, {1: random.choice([36.0, 60.0, 84.0]), 25: 72.0}, 40,
                                vel=random.randint(20, 127))
        assert first is None, (ty, kn, first)


def test_knobs_moving_between_hits():
    kn0, kn1 = B.panel_knobs("SNARE"), B.panel_knobs("SNARE", WIRE=127, DEC=20, QNTY=100)
    a, b, first = B.compare(lambda k: kn0 if k < 30 else kn1, {1: 60.0, 31: 60.0}, 60)
    assert first is None, first


def test_the_comparison_sees_a_wrong_program():
    """negative control: live a semitone off is caught"""
    dsp, v = B.Dsp(), L.Voice(0)
    kn = B.panel_knobs("TOM")
    seen = None
    for k in range(8):
        f = B.Frame()
        words = B.knobs_words(kn)
        f.dd(0, words, 60.0, k == 1, 127)
        got = dsp.block(f, [0])[0]
        want = v.block(B.knobs_seen(words), k == 1, 61.0, np.float32(1.0))
        if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            seen = k
            break
    assert seen is not None


def test_the_tables_fit_their_place():
    from dnfw.waverider import dsp
    assert len(P.tables_bytes()) == 4 * P.TABLE_WORDS
    assert dsp.JUNCTION_TABLES_DDR + len(P.tables_bytes()) <= dsp.LINK_TABLES_DDR + 0x80000


def test_the_model_stays_bounded():
    """48 random panels: finite, never past -0.9 dB"""
    random.seed(11)
    for _ in range(48):
        ty = random.choice(L.TYPES)
        kn = [random.randint(0, 127) for _ in range(32)]
        kn[0] = L.TYPES.index(ty) * 128 // 6 + 5
        v = L.Voice(0)
        y = np.concatenate([v.block(kn, b == 0, random.choice([30.0, 60.0, 96.0]), np.float32(1.0)) for b in range(150)])
        assert np.isfinite(y).all() and np.abs(y).max() <= np.float32(0.9) + 1e-6


def test_the_guard_reads_the_type_as_the_voice_does():
    """guard_expect's thresholds (TYPE_FROM) against live.option over read_knobs' scaling, every record"""
    f = np.float32
    sc = f(254.0 / 240)
    for r in range(121):
        k = min(int(f(f(f(r) * sc) + f(0.502))), 127)
        want = L.option("TYPE", k)
        got = max(i for i, r0 in enumerate(P.TYPE_FROM) if r >= r0)
        assert got == want, (r, got, want)


def test_no_single_setting_silences_a_drum():
    """v0.43 review J-B1: each type's defaults with one page-3 or page-4 control at 0, 64 or 127: never silent
    (TOM with PICK FLUX was -180 dB); the drum stays within 50 dB of its default's peak"""
    names = L.SHARED + L.STRUCT
    for ty in L.TYPES:
        ref = float(np.abs(L.render(ty, 0.1)).max())
        for nm in names:
            for v in (0, 64, 127):
                pk = float(np.abs(L.render(ty, 0.1, **{nm: v})).max())
                assert pk > ref * 10 ** (-50 / 20), (ty, nm, v, 20 * np.log10(pk / ref + 1e-30))


def test_a_voice_rests_once_its_tail_is_under_the_floor():
    """v0.43 review J-B2: the default HAT, SNARE and CLAP rest within a second; nothing rings past 8 s"""
    for ty, most in (("HAT", 1.0), ("SNARE", 1.0), ("CLAP", 1.0), ("KICK", 8.0), ("TOM", 8.0), ("CYMBAL", 8.0)):
        v = L.Voice(0)
        kn = L.knobs(ty)
        n = 0
        for b in range(int(most * L.FS) // L.SUB):
            v.block(kn, b == 0, 60.0, np.float32(1.0))
            n = b
            if not v.on:
                break
        assert not v.on, (ty, n * L.SUB / L.FS)


def test_v044_metal_words_have_their_own_place():
    """the v0.44 review's M-C2: METAL's words at their fixed L1 place, past v0.45's a2f state, under the Monomachine's
    render scratch"""
    from dnfw.junction import program as JP
    assert JP._met_place_ok()


def test_v044_a_hats_network_rests_under_its_metal():
    """the v0.44 review's M-B2 (O2): the network stops being worked out once its own peak is under the floor, the
    metal rings on; a KICK has no metal and rests as before"""
    from dnfw.junction import live as L
    v = L.Voice()
    kn = L.knobs("HAT", OPEN=127)
    rested_at = None
    for b in range(3000):
        v.block(kn, trig=b == 0, note=60.0)
        if v.mnq and rested_at is None:
            rested_at = b
        if not v.on:
            break
    assert rested_at is not None and rested_at * 32 < 0.5 * 48000 and b > rested_at + 100
    k = L.Voice()
    for b in range(400):
        k.block(L.knobs("KICK"), trig=b == 0, note=36.0)
        assert not k.mnq


def test_v044_the_hats_rested_network_is_its_model():
    """the program equals live through a HAT's network coming to rest under its metal (past block 150), then a
    retrigger (the network sounds again)"""
    kn = B.panel_knobs("HAT", OPEN=20)
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 260: 64.0}, 300)
    assert first is None, first


@pytest.mark.parametrize("kw", [dict(WIRE=97), dict(WIRE=112, DEC=30), dict(WIRE=127, DEC=127)])
def test_v046_the_snares_noise_is_its_model(kw):
    """RIFT v0.46: SNARE's noise over WIRE 96 (its hold toward 127), the program bit for bit, retriggered"""
    kn = B.panel_knobs("SNARE", **kw)
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 20: 60.0}, 50)
    assert first is None, first


@pytest.mark.parametrize("kw", [dict(REBD=65, CLMP=0), dict(REBD=100, CLMP=56, TUNE=13), dict(REBD=127, CLMP=127, TAIL=127, DEC=127)])
def test_v046_the_claps_hands_are_their_model(kw):
    """RIFT v0.46: CLAP's bursts over REBD 64 (each on its sample, the tail at the last), bit for bit, retriggered"""
    kn = B.panel_knobs("CLAP", **kw)
    a, b, first = B.compare(lambda k: kn, {1: 74.0, 30: 60.0}, 60)
    assert first is None, first


def test_v046_the_layer_changes_nothing_below_its_threshold():
    """RIFT v0.46: WIRE 96 and REBD 64 and under are v0.45's snare and clap (no layer: its MON word 0)"""
    for ty, kw in (("SNARE", dict(WIRE=96)), ("CLAP", dict(REBD=64))):
        v = L.Voice(0)
        v.block(L.knobs(ty, **kw), trig=True)
        assert not v.mon


@pytest.mark.parametrize("kw", [dict(RING=97), dict(RING=112, TUNE=40, DEC=30), dict(RING=127, TUNE=127, DEC=127)])
def test_v047_the_cymbals_plunk_is_its_model(kw):
    """RIFT v0.47: CYMBAL's plunk over RING 96 (its oscillators, the tick's one burst, the band-pass at TUNE's
    pitch), the program bit for bit, retriggered; a CLAP's hands on the slot just before (stale bursts)"""
    kn = B.panel_knobs("CYMBAL", **kw)
    cl = B.panel_knobs("CLAP", REBD=127, CLMP=127)
    a, b, first = B.compare(lambda k: cl if k < 10 else kn, {1: 60.0, 10: 60.0, 40: 67.0}, 70)
    assert first is None, first


def test_v047_ring_96_and_under_is_v046s_cymbal():
    """RIFT v0.47: RING 96 and under has no layer (the cymbal as before)"""
    v = L.Voice(0)
    v.block(L.knobs("CYMBAL", RING=96), trig=True)
    assert not v.mon


@pytest.mark.parametrize("ty,kw,want", [
    ("KICK", {}, P.EXPECT["KICK"]), ("SNARE", {}, P.EXPECT["SNARE"]), ("SNARE", dict(WIRE=96), P.EXPECT["SNARE"]),
    ("SNARE", dict(WIRE=97), P.LAYER_EXPECT["SNARE"][2]), ("CLAP", dict(REBD=64), P.EXPECT["CLAP"]),
    ("CLAP", dict(REBD=65), P.LAYER_EXPECT["CLAP"][2]), ("HAT", dict(RING=127), P.EXPECT["HAT"]),
    ("CYMBAL", dict(RING=96), P.EXPECT["CYMBAL"]), ("CYMBAL", dict(RING=127), P.LAYER_EXPECT.get("CYMBAL", (0, 0, P.EXPECT["CYMBAL"]))[2]),
    ("TOM", dict(RING=127), P.EXPECT["TOM"])])
@pytest.mark.parametrize("slot", (0, 7, 15))
def test_v047_the_guard_expects_the_layer_only_where_it_sounds(ty, kw, want, slot):
    """RIFT v0.47 (the v0.46 review's F-B3): guard_expect in run mode on the slot's own frame words: the layer's
    expectation only over its knob's threshold, v0.45's below it; and nothing on a block that does not trigger"""
    assert P.LAYER_EXPECT[ty][2] > P.EXPECT[ty] if ty in P.LAYER_EXPECT else True
    from dnfw.perc.dsl import Mem, Prog
    kw = {k: v for k, v in kw.items() if k in L.OWN[ty] or k in ("TUNE", "DEC")}
    f = B.Frame()
    f.dd(slot, B.knobs_words(B.panel_knobs(ty, **kw)), 60.0, True)
    T_WORD = 0x2F0000
    for trig, exp in ((1, want), (0, 0)):
        mem = Mem(lambda a: f.w.get(a, 0))
        mem.put(T_WORD, slot)
        p = Prog("run", mem=mem)
        p.r[9], p.r[10] = 0, trig
        P.guard_expect(T_WORD)(p)
        assert p.r[9] == exp, (ty, kw, slot, trig, p.r[9])


@pytest.mark.parametrize("idx", range(8, 24))
def test_v049_hat_pages_2_and_3_bit_exact(idx):
    """RIFT v0.49 (owner, 2026-12-05): each of HAT's page 2 and 3 knobs at both ends (and the defaults beside them),
    the DSP bit for bit live.Voice: a hit, a second hit (MEM's draws, PULS's repeats, MORPH's sweep)"""
    base = [int(x) for x in L.knobs("HAT", OPEN=40)]
    for v in (0, 127):
        kn = list(base)
        kn[idx] = v
        a, b, first = B.compare(lambda k, kn=kn: kn, {1: 60.0, 20: 67.0}, 36, vel=100)
        assert first is None, (L.KNOBS[idx], v, first)


def test_v049_hat_all_pages_moved_bit_exact():
    random.seed(49)
    for _ in range(4):
        kn = [int(x) for x in L.knobs("HAT")]
        for i in range(1, 24):
            kn[i] = random.randint(0, 127)
        a, b, first = B.compare(lambda k, kn=kn: kn, {1: 60.0, 14: 48.0}, 30, vel=random.randint(20, 127))
        assert first is None, (kn, first)


@pytest.mark.parametrize("after", (("CYMBAL", dict(RING=127)), ("SNARE", dict(WIRE=127)), ("CLAP", dict(REBD=127))))
def test_v049_a_hat_s_pages_do_not_carry_into_the_next_type(after):
    """RIFT v0.49 (its review's H-B1): a HAT with its page 2 and 3 words set, then another type's layer struck on the
    same slot: bit for bit live.Voice (the words are cleared at every trig, not only HAT's)"""
    hat = [int(x) for x in L.knobs("HAT", AVAL=127, SLEW=100, CHAOS=127, MORPH=0, LAYER=127, QNTY=0, PULS=120)]
    other = [int(x) for x in L.knobs(after[0], **after[1])]
    a, b, first = B.compare(lambda k: hat if k < 20 else other, {1: 60.0, 20: 60.0}, 40)
    assert first is None, first


def test_v049_an_echo_on_a_tight_hat_is_heard():
    """RIFT v0.49 (its review's H-B2): PULS 40 (an echo) with LEAK 30: the voice waits for its three repeats instead of
    ending once the hit has gone quiet; each heard, and the DSP bit for bit live.Voice all the way"""
    kn = [int(x) for x in L.knobs("HAT", PULS=40, LEAK=30)]
    a, b, first = B.compare(lambda k: kn, {1: 60.0}, 760)
    assert first is None, first
    h = L.Hit(kn, 60.0, 1.0)
    for st in h.st[1:]:
        blk = 1 + st // L.SUB + 1
        seg = a[blk * L.SUB:(blk + 2) * L.SUB]
        assert np.max(np.abs(seg)) > 0.01, (st, float(np.max(np.abs(seg))))


@pytest.mark.parametrize("ty", L.TYPES)
def test_v049_the_fast_edge_with_junc_trans(ty):
    """RIFT v0.49 (its review's 2J-C1): page 4's JUNC at TRANS (64, the runner's JN_PANEL) on every type: the fast edge's
    TRANS path (the compiler's recip between parked registers), bit for bit live.Voice, two hits"""
    kn = [int(x) for x in L.knobs(ty, JUNC=64)]
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=110)
    assert first is None, (ty, first)


@pytest.mark.parametrize("ty,knob", [(t, k) for t in ("KICK", "SNARE", "CLAP", "TOM") for k in ("LAYER", "SLEW", "POL")])
def test_v049_layer_slew_pol_are_heard(ty, knob):
    """RIFT v0.49 (its review's 2K-B1): each of LAYER, SLEW, POL at 127 moves the drum from its default by more than
    -40 dB of the default's level (v0.52: TOM's LAYER too, its own target, pv)"""
    d = L.render(ty, 0.5)
    m = L.render(ty, 0.5, **{knob: 127})
    n = min(len(d), len(m))
    diff = float(np.sqrt(np.mean((m[:n] - d[:n]) ** 2)))
    ref = float(np.sqrt(np.mean(d ** 2)))
    assert diff > ref * 0.01, (ty, knob, diff, ref)


@pytest.mark.parametrize("ty", L.TYPES)
def test_v050_a_hit_with_the_last_hits_knobs_reuses_its_words(ty):
    """RIFT v0.50 (HIT_CACHE): the same knobs, note and velocity again (the words reused), then a knob moved, then the
    note moved, then back: bit for bit live.Voice throughout"""
    base = [int(x) for x in L.knobs(ty)]
    moved = list(base)
    moved[3] = 100

    def kn(k):
        return moved if 40 <= k < 60 else base
    a, b, first = B.compare(kn, {1: 60.0, 20: 60.0, 40: 60.0, 50: 60.0, 60: 62.0, 70: 62.0, 80: 60.0}, 90, vel=100)
    assert first is None, (ty, first)


def test_v051_random_panels_struck_again_are_live():
    """RIFT v0.51 (the v0.51 review's H-C1): HIT_CACHE over random panels (page 4's structures, WIRE, REBD and RING over
    their thresholds, HAT's pages included), each hit struck again with the same knobs, note and velocity (the cached
    path), then a knob moved and struck twice more: bit for bit live.Voice throughout"""
    random.seed(51)
    for _ in range(10):
        ty = random.choice(L.TYPES)
        kn = [random.randint(0, 127) for _ in range(32)]
        kn[0] = L.TYPES.index(ty) * 128 // 6 + 5
        kn2 = list(kn)
        kn2[random.randint(1, 31)] = random.randint(0, 127)
        note = random.choice([36.0, 60.0, 84.0])
        a, b, first = B.compare(lambda k: kn if k < 30 else kn2, {1: note, 10: note, 20: note, 30: note, 38: note}, 45,
                                vel=random.randint(20, 127))
        assert first is None, (ty, kn, kn2, first)


def test_v051_two_slots_of_different_types_struck_again():
    """RIFT v0.51 (H-C1): two JUNCTION slots of different TYPEs struck in the same blocks, each again with its own last
    knobs (the derive's shared scratch between them): each bit for bit its own live.Voice"""
    dsp = B.Dsp()
    kn = {0: B.panel_knobs("KICK"), 1: B.panel_knobs("HAT")}
    v = {s: L.Voice(s) for s in (0, 1)}
    for k in range(40):
        trig = k in (1, 8, 15, 22)
        f = B.Frame()
        for s in (0, 1):
            f.dd(s, B.knobs_words(kn[s]), 60.0 if s == 0 else 72.0, trig, 100)
        got = dsp.block(f, [0, 1])
        for s in (0, 1):
            words = B.knobs_words(kn[s])
            want = v[s].block(B.knobs_seen(words), trig, B.FB.note_seen(60.0 if s == 0 else 72.0),
                              B.F(B.F(100) * L.INV127))
            assert np.array_equal(got[s].view(np.uint32), want.view(np.uint32)), (k, s)


def _retrig_steps(type_, fade):
    """a voice struck every 31 ms (46 blocks of 32 at 48 kHz) for 0.5 s: the largest step between any two samples
    from the one before a retrigger to the fifth after it (2026-12-22: the half-rate network's history put the step
    three samples late, where only the first sample was looked at)"""
    from dnfw.junction import live as L
    was = L.RETRIG_FADE
    L.RETRIG_FADE = fade
    try:
        kn = L.knobs(type_)
        v = L.Voice()
        every = max(1, int(0.031 * L.FS) // L.SUB)
        last, worst = 0.0, 0.0
        for b in range(int(0.5 * L.FS) // L.SUB):
            blk = v.block(kn, trig=(b % every == 0), note=48.0, vel=1.0)
            if b and b % every == 0:
                worst = max(worst, float(abs(np.diff(np.r_[last, blk[:5].astype(float)])).max()))
            last = float(blk[-1])
        return worst
    finally:
        L.RETRIG_FADE = was


@pytest.mark.parametrize("ty", ["KICK", "TOM"])
def test_v052_retrig_fade_against_its_control(ty):
    """v0.52 (the v0.50 review's X-B1: RETRIG_FADE's off position run by nothing): a KICK or TOM struck again while
    it rings steps from its tail by less with the fade than without it (v0.49's cut, the control)"""
    with_fade, cut = _retrig_steps(ty, True), _retrig_steps(ty, False)
    assert cut > 0.02, f"the control must show the click it guards against ({cut:.4f})"
    assert with_fade < cut / 4, (with_fade, cut)


def test_v052_tom_layer_at_0_is_as_before():
    """RIFT v0.52: TOM's LAYER at 0 is the drum as before, sample for sample (x 1)"""
    a = L.render("TOM", 0.3)
    b = L.render("TOM", 0.3, LAYER=0)
    assert np.array_equal(a.view(np.uint32), b.view(np.uint32))


def _mid(c, n):
    """a knob in the middle of option N's span, as a unit sends it (F164: the span's lowest reaches the DSP one step down, and PICK EDGE's row ran FLUX)"""
    ks = [k for k in range(128) if L.option(c, k) == L.CHOICES[c].index(n)]
    k = ks[len(ks) // 2]
    i = 24 + L.STRUCT.index(c)
    kn = [int(x) for x in L.knobs("KICK", **{c: k})]
    assert L.option(c, int(B.knobs_seen(B.knobs_words(kn))[i])) == L.CHOICES[c].index(n), (c, n, k)
    return k


@pytest.mark.parametrize("ty,inj,behv", [("KICK", "OPPOS", "AUTO"), ("KICK", "SCATTER", "AUTO"), ("KICK", "OPPOS", "COLL"), ("TOM", "OPPOS", "AUTO"),
                                         ("TOM", "SCATTER", "AUTO"), ("TOM", "DUAL", "COLL"), ("KICK", "DUAL", "AUTO"), ("SNARE", "OPPOS", "AUTO")])
def test_v062_bus_is_never_silent(ty, inj, behv):
    """2026-12-23 (live.BUS_LEAN): PICK BUS over injections that cancel was exactly silent on KICK and TOM. Every one is heard, bit for bit live.Voice;
    one that sounded before (KICK DUAL) and another type's (SNARE) are as with BUS_LEAN off"""
    at = _mid
    kn = [int(x) for x in L.knobs(ty, INJ=at("INJ", inj), PICK=at("PICK", "BUS"), BEHV=at("BEHV", behv))]
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=110)
    assert first is None, (ty, first)
    assert float(np.max(np.abs(a))) > 0.02, (ty, inj, behv)
    if (ty, inj) in (("KICK", "DUAL"), ("SNARE", "OPPOS")):
        L.BUS_LEAN = False
        try:
            c, _, _ = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 1, vel=110)
            v = L.Voice(0)
            old = np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=1.0) for k in range(20)])
        finally:
            L.BUS_LEAN = True
        v = L.Voice(0)
        assert np.array_equal(old, np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=1.0) for k in range(20)]))


@pytest.mark.parametrize("ty,pick,behv", [("KICK", "AUTO", "COLL"), ("KICK", "EDGE", "COLL"), ("SNARE", "CURR", "COLL"), ("CLAP", "AUTO", "COLL"),
                                          ("TOM", "DIFF", "COLL"), ("KICK", "VOLT", "COLL"), ("SNARE", "AUTO", "COLL"), ("HAT", "CURR", "COLL"), ("KICK", "CURR", "AUTO")])
def test_scatter_and_coll_are_heard(ty, pick, behv):
    """2026-12-29 (live.EVEN_PUSH): INJ SCATTER with BEHV COLL pushes every node alike, and a pickup of the difference between two nodes heard nothing.
    Each is heard, bit for bit live.Voice, a second hit with another note too; a panel out of EVEN_TYPES is as with EVEN_PUSH off"""
    at = _mid
    kn = [int(x) for x in L.knobs(ty, INJ=at("INJ", "SCATTER"), PICK=at("PICK", pick), BEHV=at("BEHV", behv))]
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=110)
    assert first is None, (ty, first)
    assert float(np.max(np.abs(a))) > 0.05, (ty, pick, float(np.max(np.abs(a))))
    ren = lambda: (lambda v: np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=1.0) for k in range(20)]))(L.Voice(0))      # noqa: E731
    new, keep = ren(), L.EVEN_PUSH
    L.EVEN_PUSH = 0.0
    try:
        old = ren()
    finally:
        L.EVEN_PUSH = keep
    changed = behv == "COLL" and L.CHOICES["PICK"].index(pick) in L.EVEN_TYPES.get(ty, ())
    assert np.array_equal(old, new) != changed
    if changed:
        assert float(np.max(np.abs(old))) < 0.15 * float(np.max(np.abs(new)))


@pytest.mark.parametrize("ty,inj,pick,behv,vel", [("SNARE", "SINGLE", "EDGE", "AUTO", 110), ("TOM", "AUTO", "EDGE", "AUTO", 110), ("CLAP", "AUTO", "EDGE", "DISCH", 32),
                                                  ("SNARE", "OPPOS", "BUS", "AUTO", 110), ("SNARE", "DUAL", "BUS", "COLL", 110), ("TOM", "SCATTER", "EDGE", "COLL", 110),
                                                  ("HAT", "SINGLE", "EDGE", "AUTO", 110), ("SNARE", "SINGLE", "VOLT", "AUTO", 110)])
def test_lam_at_eco_is_heard(ty, inj, pick, behv, vel):
    """2026-12-29 (live.LAM_JOIN; the auditor's F163): TOPO LAM at QUAL ECO is two chains, and PICK EDGE (SNARE's BUS too) heard nothing of a hit into the first.
    Heard, bit for bit live.Voice; HAT and any other PICK are as with LAM_JOIN off"""
    kn = [int(x) for x in L.knobs(ty, TOPO=_mid("TOPO", "LAM"), QUAL=_mid("QUAL", "ECO"), INJ=_mid("INJ", inj), PICK=_mid("PICK", pick), BEHV=_mid("BEHV", behv))]
    a, b, first = B.compare(lambda k: kn, {1: 60.0, 18: 55.0}, 30, vel=vel)
    assert first is None, (ty, first)
    ren = lambda: (lambda v: np.concatenate([v.block(kn, trig=k == 1, note=60.0, vel=vel / 127) for k in range(20)]))(L.Voice(0))      # noqa: E731
    new, keep = ren(), L.LAM_JOIN
    L.LAM_JOIN = False
    try:
        old = ren()
    finally:
        L.LAM_JOIN = keep
    assert np.array_equal(old, new) == (ty == "HAT" or pick == "VOLT")
    assert float(np.max(np.abs(a))) > 0.01, (ty, pick, float(np.max(np.abs(a))))
    print(ty, inj, pick, behv, vel, float(np.max(np.abs(old))), float(np.max(np.abs(new))))


@pytest.mark.skipif(not P.RENOTE, reason="RENOTE is off")
@pytest.mark.parametrize("ty", ["KICK", "SNARE", "HAT", "CLAP", "TOM"])
def test_a_hit_with_the_same_knobs_and_another_note_or_velocity(ty):
    """0.62-t15 (RENOTE): the slot derives only the rates and the injection again; the output is a whole new hit's, bit for bit. The notes cross KICK's
    and TOM's half-rate line both ways; a knob moved and put back takes the whole way"""
    kn = B.panel_knobs(ty)
    moved = list(kn)
    moved[3] = (moved[3] + 17) % 128
    dsp, v = B.Dsp(), L.Voice(0)
    hits = [(48.0, 100), (55.0, 100), (55.0, 60), (96.0, 127), (36.0, 127), (36.0, 127), (43.0, 90), (48.0, 90)]
    low = set()
    for k in range(5 * len(hits)):
        note, vel = hits[k // 5]
        words = B.knobs_words(moved if k // 5 == 6 else kn)
        f = B.Frame()
        f.dd(0, words, note, k % 5 == 0, vel)
        got = dsp.block(f, [0])[0]
        want = v.block(B.knobs_seen(words), k % 5 == 0, B.FB.note_seen(note), np.float32(np.float32(vel) * L.INV127))
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), k
        low.add(v.h.low)
    assert len(low) == (2 if ty in L.LOW_TYPES else 1)



@pytest.mark.parametrize("ty", L.TYPES)
def test_back_lean(ty, monkeypatch):
    """2026-12-27, program.BACK_LEAN: with every word copied back, no word from VOICE["ea"] on changes on a block with no hit (so leaving them out
    changes nothing), over the defaults and random panels, a retrig and the tail; the hit's own block does change them (the control)"""
    monkeypatch.setattr(P, "BACK_LEAN", False)
    rnd = random.Random(91)
    at = range(P.BACK_WORDS, P.VOICE_WORDS)
    hit = 0
    for c in range(3):
        kn = B.panel_knobs(ty) if c == 0 else [rnd.randint(0, 127) for _ in range(32)]
        kn[0] = B.panel_knobs(ty)[0]
        d = B.Dsp()
        note = rnd.choice([36.0, 60.0, 84.0])
        for k in range(36):
            f = B.Frame()
            if c and k not in (1, 20):          # (REVIEW-v0.62-t18 D4: the knobs move while it rings; the type stays)
                kn = kn[:1] + [rnd.randint(0, 127) for _ in range(31)]
            f.dd(0, B.knobs_words(kn), note + (12.0 if k >= 20 else 0.0), k in (1, 20), rnd.randint(20, 127))
            was = [d.mem.get(d.L.state + 4 * i) for i in at]
            d.block(f, [0])
            now = [d.mem.get(d.L.state + 4 * i) for i in at]
            if k == 1:
                hit += was != now
            elif k not in (0, 20):          # (0: a fresh voice's words)
                assert was == now, (ty, c, k)
    assert hit or ty == "CYMBAL"            # (CYMBAL 2 keeps its own words)
