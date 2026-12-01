"""STRATA's DSP program (run mode) is live.Voice bit for bit: the materials, every mechanism on its own,
random panels, every knob moving, retrigs, velocity, and a negative control."""
import random

import numpy as np
import pytest

from dnfw.strata import bench as B
from dnfw.strata import ddr
from dnfw.strata import live as L
from dnfw.strata import program as P


def test_the_committed_tables_are_the_programs():
    assert ddr.tables_bytes() == P.tables_bytes()


def test_init_and_a_retrig():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {1: 60.0, 9: 67.0}, 14, vel=100)
    assert first is None, first
    assert np.abs(b).max() > 0.01


@pytest.mark.parametrize("scan", (0, 30, 63, 100, 127))
def test_each_material(scan):
    a, b, first = B.compare(lambda k: B.panel_knobs(SCAN=scan, SIZE=90, DENS=127), {1: 48.0}, 8)
    assert first is None, first


@pytest.mark.parametrize("kn", [dict(COHE=90), dict(RING=80), dict(BED=100), dict(BLUR=110), dict(DRV=90),
                                dict(EROD=100, DENS=127), dict(MRPH=60, FLOW=90), dict(WARP=10), dict(WARP=120, SEED=7),
                                dict(SETL=0, TURB=100), dict(SETL=127, TURB=60), dict(FORM=20), dict(FORM=110),
                                dict(SHFT=0, TUNE=100), dict(SHFT=127), dict(BRTH=60, SPRD=90), dict(DETH=0),
                                dict(DETH=127, MASS=127, VELS=127), dict(TUNE=127, SIZE=127, DENS=127, SCAN=127)])
def test_each_mechanism(kn):
    a, b, first = B.compare(lambda k: B.panel_knobs(**kn), {1: 55.0}, 10, vel=70)
    assert first is None, first


@pytest.mark.parametrize("seed", range(3))
def test_random_panels(seed):
    def kn(k):
        r = random.Random(seed * 1000 + k // 4)
        return [r.choice([0, 127, r.randrange(128)]) for _ in range(24)]
    a, b, first = B.compare(kn, {1: 40.0 + 9 * seed, 9: 72.0, 15: 60.5}, 18, vel=90)
    assert first is None, first


def test_every_knob_moving():
    base = B.panel_knobs()

    def kn(k):
        return [(base[j] + 7 * k * (j + 1)) % 128 for j in range(24)]
    a, b, first = B.compare(kn, {1: 60.0, 8: 62.0}, 14)
    assert first is None, first


def test_silent_before_a_note():
    a, b, first = B.compare(lambda k: B.panel_knobs(), {6: 60.0}, 10)
    assert first is None and not np.abs(a[:6 * 32]).any() and np.abs(a[6 * 32:]).max() > 0.001


def test_the_comparison_sees_a_wrong_program():
    """negative control: live with another knob than the frame's is caught"""
    kn = B.panel_knobs(SCAN=70)
    dsp = B.Dsp()
    v = L.Voice()
    seen = None
    for k in range(10):
        f = B.Frame()
        words = B.knobs_words(kn)
        f.dd(0, words, 60.0, k == 1)
        got = dsp.block(f, [0])[0]
        lk = B.live_knobs(B.knobs_seen(words))
        lk["TUNE"] += 1
        want = v.block(lk, B.FB.note_seen(60.0), k == 1)
        if not np.array_equal(got.view(np.uint32), want.view(np.uint32)):
            seen = k
            break
    assert seen is not None


def test_levels_are_sane():
    for kn in ({}, dict(COHE=127, RING=127, DENS=127, MASS=127), dict(BED=127, DRV=127, BLUR=127), dict(SCAN=127, DENS=127)):
        y = L.render(0.3, **kn)
        assert np.isfinite(y).all() and np.abs(y).max() < 0.95 and np.abs(y).max() > 0.01


def test_emits():
    from dnfw.fascia import program as FP_
    p = FP_.FProg("emit", prefix="stt")
    p.pool = {}
    p.spill = None
    L_ = P.Layout(FP_.layout(), B.TABLES)
    p.scr = (L_.scratch, L_.scratch_end, L_.base5)
    g = P.voice(p, L_)
    g.emit_rts()


def test_v041_a_decayed_voice_ends_and_stays_finite():
    """the release review's S-C1: DETH short with COHE on, long past its last sound: the voice ends by itself
    (its own end rule), bit for bit, and nothing is ever not finite"""
    kn = B.panel_knobs(DETH=0, COHE=64)
    a, b, first = B.compare(lambda k: kn, {1: 60.0}, 1700, stop_at_first=True)
    assert first is None, first
    assert np.isfinite(b).all() and not np.abs(a[-32 * 100:]).any()
    v = L.Voice()
    k_ = B.live_knobs(B.knobs_seen(B.knobs_words(kn)))
    for blk in range(1700):
        v.block(k_, 60.0, blk == 1)
    assert not v.on


def test_v041_form_keeps_the_level():
    """the review's S-B1: FORM at its ends no longer takes the level away (at least 0.2 of it stays)"""
    base = np.abs(L.render(0.3, FORM=64)).max()
    for f in (0, 8, 127):
        assert np.abs(L.render(0.3, FORM=f)).max() > 0.2 * base


def test_v041_garbage_state_starts_clean():
    import random
    rng = random.Random(7)
    trash = {}
    d = B.Dsp()
    base_read = d._read

    lo, hi = d.L.state, d.L.state + P.STRIDE      # power-on garbage in the slot's voice state (slot 0)

    def read(a):
        if lo <= a < hi:
            return trash.setdefault(a, rng.getrandbits(32))
        return base_read(a)
    d.mem = B.Mem(read)
    a, b, first = B.compare(lambda k: B.panel_knobs(), {3: 64.0}, 12, dsp=d)
    assert first is None, first
