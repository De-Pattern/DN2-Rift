"""CHORUS (RIFT v0.33, an FX machine: the Monomachine's CHORUS, kittito's port): its DSP program's run mode bit for
bit against live.Voice (every source, GAIN, the knobs moving, TRIG, its own track silent, one voice a track),
and the chorus itself against kittito's 48 kHz build's own outputs (his sha256s, his test_mfx2's GOLD) and his
mono form against his stereo's left side."""
import hashlib
import math
import struct

import numpy as np
import pytest

from dnfw.chorus import bench as B, live as LV, machines as CM, program as P, ddr
from dnfw.mfx2 import chorus as CH
from dnfw.perc.dsl import Mem, Prog, bits, f32, flt


def _src(seed=7):
    return B.sources(np.random.default_rng(seed))


def _run(blocks, knobs_of, trig_of, src_of, own=5, slot=2):
    d = B.Dsp()
    v = LV.Voice()
    for b in range(blocks):
        knobs = knobs_of(b)
        src = src_of(b)
        f = B.Frame()
        f.ch(slot, B.knobs_words(knobs), trig_of(b), track=own)
        got = d.block(f, [slot], src)[slot]
        k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
        o = LV.option(k["SRC"], LV.NSRC)
        lr = src["in"] if o < 3 else src[o - 3]
        if b == 0 or any(trig_of(j) for j in range(b + 1)):
            want = v.block(k, lr[0], lr[1], own, trig_of(b))
        yield b, got, want


@pytest.mark.parametrize("o", (0, 1, 2, 3, 10))
@pytest.mark.parametrize("gain", (0, 96, 127))
def test_every_source_and_gain_bit_exact(o, gain):
    knobs = B.panel_knobs(SRC=B.src_knob(o), GAIN=gain)
    for b, got, want in _run(8, lambda b: knobs, lambda b: b == 0, lambda b: _src(100 + b)):
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), (o, gain, b)


def test_knobs_moving_and_trig_bit_exact():
    rng = np.random.default_rng(3)
    ks = [B.panel_knobs(SRC=B.src_knob(1), DEL=int(rng.integers(0, 128)), DEP=int(rng.integers(0, 128)),
                        SPD=int(rng.integers(0, 128)), MIX=int(rng.integers(0, 128)), FB=int(rng.integers(0, 128)),
                        LP=int(rng.integers(0, 128)), TRIG=(0, 127)[b % 2], LEV=int(rng.integers(0, 128)))
          for b in range(40)]
    for b, got, want in _run(40, lambda b: ks[b], lambda b: b % 7 == 0, lambda b: _src(200 + b)):
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b
        assert np.all(np.isfinite(got))


def test_own_track_is_silent():
    knobs = B.panel_knobs(SRC=B.src_knob(3 + 5), MIX=0)
    for b, got, want in _run(3, lambda b: knobs, lambda b: b == 0, lambda b: _src(b)):
        assert not got.any()


@pytest.mark.parametrize("loop", (True, False))
def test_a_source_in_a_loop_is_never_read(loop):
    """RIFT v0.49: SRC on track s reads nothing when the CHORUS's own track is in the route's UP[s] (s's block
    depends on it: a loop), and is read when it is not, even when s's FX ran (a chain; v0.47 refused it).
    CS[own] holds what it asked for either way"""
    from dnfw.route import program as RP
    D = RP.layout().D
    knobs = B.panel_knobs(SRC=B.src_knob(3 + 3), GAIN=127, MIX=0)
    d = B.Dsp()
    d.base[D["sink"]] = d.base[D["prev"]] = 1 << 3
    d.base[D["up3"]] = (1 << 5 if loop else 0) | 1 << 9
    deps = [0] * 16
    deps[3] = d.base[D["up3"]]
    v = LV.Voice()
    for b in range(4):
        src = _src(300 + b)
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        got = d.block(f, [2], src)[2]
        k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
        want = v.block(k, src[3][0], src[3][1], 5, b == 0, deps=deps)
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b
        assert got.any() != loop, b
        assert d.mem.get(D["cs5"]) == 1 << 3, b


def test_two_choruses_on_each_other_stay_bounded_in_the_model():
    """RIFT v0.47: the case itself, in live.Voice: A takes B, B takes A, GAIN 127, FB 127, each the other's
    last block. Without the rule it reached inf in under 100 blocks; with it (v0.49: the loop in UP) both
    read nothing"""
    from dnfw.route import program as RP
    def kn(o):
        return B.live_knobs(B.knobs_seen(B.knobs_words(B.panel_knobs(SRC=B.src_knob(3 + o), GAIN=127, FB=127, MIX=64))))
    a, b = LV.Voice(), LV.Voice()
    xa = np.full(32, 0.5, np.float32)
    xb = np.zeros(32, np.float32)
    for n in range(200):
        ran = (1 << 0) | (1 << 1) if n else 0
        cs = [1 << 1, 1 << 0] + [0] * 14
        deps = RP.closure([0] * 16, cs, ran)
        oa = a.block(kn(1), xb, xb, 0, n == 0, deps=deps)
        ob = b.block(kn(0), xa, xa, 1, n == 0, deps=deps)
        xa, xb = np.asarray(oa, np.float32), np.asarray(ob, np.float32)
        assert np.all(np.isfinite(xa)) and np.max(np.abs(xa)) < 4.0, n


def test_untriggered_is_silent():
    d = B.Dsp()
    f = B.Frame()
    f.ch(0, B.knobs_words(B.panel_knobs()), False)
    assert not d.block(f, [0], _src())[0].any()


def test_tables_are_the_committed_ones():
    assert P.tables_bytes() == ddr.tables_bytes()


# ---- the chorus itself: kittito's 48 kHz build, his own outputs ------------------------------------------
def _sig(blocks, seed=7, rate=48000.0):
    t = np.arange(blocks * 16) / rate
    rng = np.random.default_rng(seed)
    x = np.stack([0.4 * np.sin(2 * np.pi * 440 * t) + 0.1 * rng.standard_normal(len(t)),
                  0.4 * np.sin(2 * np.pi * 663 * t) + 0.05 * rng.standard_normal(len(t))], 1)
    return np.clip(x, -0.99, 0.99)


def _kittito(p, x, chans=2):
    SCR, TAB, STATE, LINES, TB = 0x100000, 0x110000, 0x102000, 0x200000, 0x300000
    mem = Mem()
    L = CH.Layout(SCR, TAB, 48000.0, chans=chans)
    for i, w in enumerate(P.lpk_words()):
        mem.put(TAB + 4 * i, w)
    mem.put(L.C["lineL"], LINES)
    mem.put(L.C["lineR"], LINES + 4 * (CH.N + 4))
    for k in range(8):
        mem.put(L.C[f"P{k}"], bits(float(p[k]) if k < 7 else 64.0))
    mem.put(STATE + 4 * CH.S["c"], bits(-1.0))
    mem.put(STATE + 4 * CH.S["x1"], bits(-1.0))
    mem.put(STATE + 4 * CH.S["base"], bits(f32(-7.75 * p[0] * (48000.0 / 44100.0))))
    pr = Prog("run", mem=mem)
    lev = CH.LEVEL
    h = hashlib.sha256()
    out = np.zeros_like(x)
    for b in range(len(x) // 16):
        for n in range(16):
            mem.put(TB + 4 * n, bits(f32(x[b * 16 + n, 0] * lev)))
            mem.put(TB + 4 * (32 + n), bits(f32(x[b * 16 + n, 1] * lev)))
        pr.i[2], pr.i[0] = STATE, TB
        CH.block(pr, L)
        for n in range(16):
            wl, wr = mem.get(TB + 4 * n), mem.get(TB + 4 * (32 + n))
            h.update(struct.pack("<II", wl, wr))
            out[b * 16 + n] = (flt(wl), flt(wr))
    return h.hexdigest(), out


GOLD = {(64, 127, 127, 127, 127, 127, 64, 64): "41bb067d34af117da765f9661818adfe6fa008ffe0201a1ce94b8bfb7f8678a3",
        (10, 30, 100, 90, 20, 100, 30, 64): "b07edb86ee9398135fc2b29acafee7d558e8df6bb17b7c7b01b29a88ef2a5420"}


@pytest.mark.parametrize("p", sorted(GOLD))
def test_the_chorus_is_kittitos_48k_build_bit_for_bit(p):
    h, _ = _kittito(list(p), _sig(300))
    assert h == GOLD[p]


def test_mono_is_his_stereo_left_with_left_equal_right():
    x = _sig(60)
    x[:, 1] = x[:, 0]
    p = [40, 90, 70, 100, 60, 127, 80, 64]
    _, st = _kittito(p, x, 2)
    _, mo = _kittito(p, x, 1)
    assert np.array_equal(st[:, 0].astype(np.float32).view(np.uint32), mo[:, 0].astype(np.float32).view(np.uint32))


def test_a_nan_in_the_source_is_not_kept():
    """RIFT v0.33 (the release review's B2): a NaN that reaches the feedback's low pass sets the room up afresh
    (the DSP and live alike, bit for bit); clean input after it, the wet comes back after the start-up fade"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6, FB=100)

    def src_of(b):
        s = _src(300 + b)
        if b == 3:
            s["in"] = (s["in"][0].copy(), s["in"][1].copy())
            s["in"][0][5] = np.float32("nan")
        return s
    late = []
    for b, got, want in _run(150, lambda b: knobs, lambda b: b == 0, src_of):
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b
        if b >= 140:
            late.append(got)
    assert all(np.all(np.isfinite(g)) for g in late) and max(float(np.max(np.abs(g))) for g in late) > 0.05


def test_two_slots_of_one_track_never_run_the_chorus_twice_in_a_block():
    """RIFT v0.35 (the v0.33 review's B1): slot 2 holds track 5, then a note on slot 3 (track 5 too), the old
    slot walked first: on that block the old slot renders and the new one is silent (the track's room says it
    was rendered), so the track's sum is one chorus, not two; then the new slot carries on alone"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6)
    d, v = B.Dsp(), LV.Voice()
    for b in range(12):
        src = _src(400 + b)
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        f.ch(3, B.knobs_words(knobs), b == 6, track=5)
        got = d.block(f, [2, 3], src)
        k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
        # (v0.36, the v0.35 review's B3: the new note's restart, owed by its silent slot, on the next block)
        want = v.block(k, src["in"][0], src["in"][1], 5, b in (0, 7))
        live_slot, other = (2, 3) if b <= 6 else (3, 2)
        assert np.array_equal(got[live_slot].view(np.uint32), want.view(np.uint32)), b
        assert not got[other].any(), b                      # one chorus a block, never two


def test_a_gap_in_rendering_clears_the_line():
    """RIFT v0.35 (the v0.33 review's B3): the voice renders, stops for 5 blocks, comes back on a note: its line
    is cleared first (live alike), so the new note never plays what the line held"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6, TRIG=0)
    d, v = B.Dsp(), LV.Voice()
    k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
    for b in range(20):
        src = _src(500 + b)
        if 6 <= b < 11:
            d.block(B.Frame(), [], src)            # nothing rendered: the counter moves on
            continue
        if b == 11:
            LV.clear_line(v)
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b in (0, 11), track=5)
        got = d.block(f, [2], src)[2]
        want = v.block(k, src["in"][0], src["in"][1], 5, b in (0, 11))
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b


def test_a_block_left_out_without_a_note_keeps_the_line():
    """RIFT v0.35 (the v0.35 review's B1): a voice the guard leaves out for one block, with no note when it comes
    back, keeps its line (live alike, never cleared): no 34 dB drop for the delay's length, no 4,100-word clear on
    the block after an overload"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6, TRIG=0)
    d, v = B.Dsp(), LV.Voice()
    k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
    for b in range(20):
        src = _src(700 + b)
        if b == 8:
            d.block(B.Frame(), [], src)            # left out: nothing rendered, the counter moves on
            continue
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        got = d.block(f, [2], src)[2]
        want = v.block(k, src["in"][0], src["in"][1], 5, b == 0)
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b


def test_the_block_counter_is_one_word_everywhere():
    """RIFT v0.35 (the v0.35 review's C3): CHORUS, CONTACT and the sampler read block_count.asm's own word"""
    import pathlib
    from dnfw.contact import program as CTP
    from dnfw.sampler import program as SPP
    from dnfw.waverider import dsp as D
    assert P.BLOCKS == CTP.BLOCKS == SPP.BLOCKS_DM == D.BLOCKS_DM
    asm = (pathlib.Path(__file__).resolve().parents[1] / "csrc/waverider/sharc/block_count.asm").read_text()
    assert f"DM({D.BLOCKS_DM:#x}) = R8;" in asm


def test_a_restart_owed_needs_trig_on():
    """RIFT v0.36 (B3's control): with TRIG OFF the silent slot's note restarts nothing, as before"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6, TRIG=0)
    d, v = B.Dsp(), LV.Voice()
    for b in range(12):
        src = _src(900 + b)
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b == 0, track=5)
        f.ch(3, B.knobs_words(knobs), b == 6, track=5)
        got = d.block(f, [2, 3], src)
        k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
        want = v.block(k, src["in"][0], src["in"][1], 5, b == 0)
        live_slot = 2 if b <= 6 else 3
        assert np.array_equal(got[live_slot].view(np.uint32), want.view(np.uint32)), b


def test_a_kept_note_after_one_block_keeps_the_line():
    """RIFT v0.33 re-cut (its review's R-B1): a note the guard left out on its struck block comes back on the next
    block (perc.guard.KEPT): a one-block gap with a note. The line is kept (live alike, never cleared); only a gap
    of two blocks or more clears it"""
    knobs = B.panel_knobs(SRC=B.src_knob(1), DEL=6, TRIG=0)
    d, v = B.Dsp(), LV.Voice()
    k = B.live_knobs(B.knobs_seen(B.knobs_words(knobs)))
    for b in range(20):
        src = _src(800 + b)
        if b == 8:
            d.block(B.Frame(), [], src)            # left out on the note's block
            continue
        f = B.Frame()
        f.ch(2, B.knobs_words(knobs), b in (0, 9), track=5)
        got = d.block(f, [2], src)[2]
        want = v.block(k, src["in"][0], src["in"][1], 5, b in (0, 9))
        assert np.array_equal(got.view(np.uint32), want.view(np.uint32)), b
