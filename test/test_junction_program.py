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
