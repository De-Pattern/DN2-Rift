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
